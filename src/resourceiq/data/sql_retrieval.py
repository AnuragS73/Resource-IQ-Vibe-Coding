"""Read-only, manifest-validated SQL retrieval for the synthetic employee view."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Generator, Mapping, Sequence

from sqlalchemy import bindparam, create_engine, event, text
from sqlalchemy.engine import Connection, Engine, URL
from sqlalchemy.exc import SQLAlchemyError

from resourceiq.errors import (
    DatasetConsistencyError,
    ErrorCode,
    InvalidFilterError,
    RetrievalConfigurationError,
    RetrievalConnectionError,
    RetrievalQueryError,
    UnsupportedFilterError,
)
from resourceiq.settings import REPOSITORY_ROOT, ResourceIQSettings
from resourceiq.settings import LOCAL_DEVELOPMENT_SQL_SERVER

logger = logging.getLogger(__name__)

VIEW_NAME = "dbo.emp_normalized"
PROFILE_FIELDS = (
    "employee_id",
    "employee_name",
    "current_role_code",
    "total_experience_months",
    "skills_json",
    "projects_json",
    "domains_json",
    "competencies_json",
    "professional_summary",
    "available_capacity_pct",
    "availability_as_of",
    "dataset_version",
    "updated_at_utc",
)
JSON_FIELDS = ("skills_json", "projects_json", "domains_json", "competencies_json")
ARRAY_FACTS = (
    ("skills_json", "skill_code"),
    ("domains_json", "domain_code"),
    ("competencies_json", "competency_code"),
)
PROJECT_REFERENCE = re.compile(r"PROJECT:(P(?!000)\d{3})/EVIDENCE:(E(?!000)\d{3})\Z")
EMPLOYEE_ID = re.compile(r"EMP\d{3}\Z")
SQLSTATE = re.compile(r"(?<![A-Z0-9])[0-9A-Z]{5}(?![A-Z0-9])")
BRACKETED_SQLSTATE = re.compile(r"\[([0-9A-Z]{5})\]")
FIELD_REFERENCES = frozenset(
    {
        "employee_id",
        "employee_name",
        "current_role_code",
        "total_experience_months",
        "professional_summary",
    }
)


class MatchMode(str, Enum):
    ALL = "ALL"
    ANY = "ANY"


class RetrievalStatus(str, Enum):
    OK = "OK"
    EMPTY = "EMPTY"


@dataclass(frozen=True, slots=True)
class FilterCriterion:
    field: str
    operator: str
    value: object
    minimum_level: int | None = None


@dataclass(frozen=True, slots=True)
class RetrievalRequest:
    filters: tuple[FilterCriterion, ...] = ()
    skill_match: MatchMode | str = MatchMode.ALL
    scope_ids: tuple[str, ...] | None = None
    qualitative_criteria: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AppliedFilter:
    field: str
    operator: str
    value: object
    minimum_level: int | None = None


@dataclass(frozen=True, slots=True)
class EvidenceIndicator:
    attribute_code: str
    source_field: str
    evidence_status: str
    level: int | None
    meets_requested_level: bool


@dataclass(frozen=True, slots=True)
class SourceReference:
    employee_id: str
    source_field: str
    source_record_reference: str
    attribute_code: str | None
    evidence_status: str | None
    level: int | None
    dataset_version: str
    statement: str | None


@dataclass(frozen=True, slots=True)
class EmployeeProfile:
    record: Mapping[str, object]
    evidence_indicators: tuple[EvidenceIndicator, ...]
    missing_evidence: tuple[str, ...]
    documented_absences: tuple[str, ...]
    source_references: tuple[SourceReference, ...]


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    status: RetrievalStatus
    employee_ids: tuple[str, ...]
    profiles: tuple[EmployeeProfile, ...]
    total_unique_matches: int
    applied_filters: tuple[AppliedFilter, ...]
    skill_match: MatchMode
    dataset_version: str
    snapshot_sha256: str
    source_references: tuple[SourceReference, ...] = ()
    qualitative_verification_required: tuple[str, ...] = ()
    missing_employee_ids: tuple[str, ...] = ()
    missing_source_references: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class _NormalizedFilter:
    field: str
    operator: str
    value: object
    minimum_level: int | None = None


def _normalize_alias(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).strip().casefold()
    value = value.replace("_", " ").replace("-", " ")
    return " ".join(value.split())


def _odbc_value(value: str) -> str:
    return "{" + value.replace("}", "}}") + "}"


def _safe_sqlstate(error: SQLAlchemyError) -> str | None:
    original = getattr(error, "orig", None)
    for argument in getattr(original, "args", ()):
        if isinstance(argument, str):
            value = argument.strip().upper()
            if SQLSTATE.fullmatch(value):
                return value
            match = BRACKETED_SQLSTATE.search(value)
            if match:
                return match.group(1)
    return None


def _query_timeout_listener(timeout_seconds: int):
    def set_cursor_timeout(_connection, cursor, _statement, _parameters, _context, _executemany):
        if hasattr(cursor, "timeout"):
            cursor.timeout = timeout_seconds

    return set_cursor_timeout


def create_sql_engine(settings: ResourceIQSettings) -> Engine:
    """Build the configured mssql+pyodbc engine without connecting or logging secrets."""
    if not settings.db_server.strip():
        raise RetrievalConfigurationError(
            ErrorCode.SQL_CONFIG, "DB_SERVER is not configured."
        )
    if settings.db_name != "ResourceIQ_DB" or settings.db_schema != "dbo":
        raise RetrievalConfigurationError(
            ErrorCode.SQL_CONFIG, "T07 requires ResourceIQ_DB and schema dbo."
        )
    if not settings.db_encrypt:
        raise RetrievalConfigurationError(
            ErrorCode.SQL_CONFIG, "SQL encryption must remain enabled for retrieval."
        )
    if settings.db_trust_server_certificate:
        if settings.db_server.casefold() != LOCAL_DEVELOPMENT_SQL_SERVER.casefold():
            raise RetrievalConfigurationError(
                ErrorCode.SQL_CONFIG,
                "The local certificate exception is restricted to the approved "
                "ANURAGSC-73\\SQLEXPRESS01 instance.",
            )

    options = [
        f"DRIVER={_odbc_value(settings.odbc_driver_name)}",
        f"SERVER={_odbc_value(settings.db_server)}",
        f"DATABASE={_odbc_value(settings.db_name)}",
    ]
    if settings.db_auth_mode == "WINDOWS":
        options.append("Trusted_Connection=yes")
    else:
        if not settings.db_user.strip() or settings.db_password is None:
            raise RetrievalConfigurationError(
                ErrorCode.SQL_CONFIG, "SQL authentication configuration is incomplete."
            )
        options.extend(
            (
                f"UID={_odbc_value(settings.db_user)}",
                f"PWD={_odbc_value(settings.db_password.get_secret_value())}",
            )
        )
    options.extend(
        (
            f"Encrypt=yes",
            f"TrustServerCertificate={'yes' if settings.db_trust_server_certificate else 'no'}",
            f"Connection Timeout={settings.sql_timeout_seconds}",
        )
    )
    url = URL.create(
        "mssql+pyodbc",
        query={"odbc_connect": ";".join(options) + ";"},
    )
    try:
        engine = create_engine(
            url,
            echo=False,
            hide_parameters=True,
            pool_pre_ping=True,
            connect_args={"timeout": settings.sql_timeout_seconds},
        )
    except SQLAlchemyError:
        raise RetrievalConfigurationError(
            ErrorCode.SQL_CONFIG, "Unable to initialize the SQL retrieval engine."
        ) from None
    event.listen(
        engine,
        "before_cursor_execute",
        _query_timeout_listener(settings.sql_timeout_seconds),
    )
    return engine


class SQLRetrievalService:
    """Query the approved SQL view using fixed SELECT templates and bound values."""

    def __init__(
        self,
        settings: ResourceIQSettings,
        *,
        manifest_path: Path | None = None,
        taxonomy_path: Path | None = None,
        engine: Engine | None = None,
    ) -> None:
        self._settings = settings
        self._owns_engine = engine is None
        self._engine = engine or create_sql_engine(settings)
        self._manifest_path = manifest_path or (
            REPOSITORY_ROOT / "data" / "synthetic" / "manifest.json"
        )
        self._taxonomy_path = taxonomy_path or (
            REPOSITORY_ROOT / "config" / "skill_taxonomy.json"
        )
        self._manifest = self._load_json(self._manifest_path, "snapshot manifest")
        self._taxonomy = self._load_json(self._taxonomy_path, "skill taxonomy")
        self._validate_manifest()
        self._skill_aliases = self._build_aliases()

    def __enter__(self) -> SQLRetrievalService:
        return self

    def __exit__(self, _exc_type, _exc, _traceback) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_engine:
            self._engine.dispose()

    @staticmethod
    def _load_json(path: Path, description: str) -> dict[str, object]:
        try:
            with path.open(encoding="utf-8") as file:
                value = json.load(file)
        except (OSError, json.JSONDecodeError):
            raise RetrievalConfigurationError(
                ErrorCode.SQL_CONFIG, f"Unable to load the approved {description}."
            ) from None
        if not isinstance(value, dict):
            raise RetrievalConfigurationError(
                ErrorCode.SQL_CONFIG, f"The approved {description} is malformed."
            )
        return value

    def _validate_manifest(self) -> None:
        manifest = self._manifest
        row_hashes = manifest.get("row_hashes")
        version = manifest.get("dataset_version")
        if (
            not isinstance(row_hashes, dict)
            or manifest.get("employee_count") != 100
            or len(row_hashes) != 100
            or not isinstance(version, str)
            or version != self._settings.dataset_version
            or not re.fullmatch(r"[0-9a-f]{64}", str(manifest.get("snapshot_sha256", "")))
            or any(
                not isinstance(employee_id, str)
                or not EMPLOYEE_ID.fullmatch(employee_id)
                or not isinstance(row_hash, str)
                or not re.fullmatch(r"[0-9a-f]{64}", row_hash)
                for employee_id, row_hash in row_hashes.items()
            )
        ):
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The approved local snapshot manifest is inconsistent with settings.",
            )
        expected_ids = tuple(f"EMP{i:03d}" for i in range(1, 101))
        if tuple(sorted(row_hashes)) != expected_ids:
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The approved snapshot manifest does not contain EMP001 through EMP100.",
            )

    def _build_aliases(self) -> dict[str, str]:
        skills = self._taxonomy.get("skills")
        aliases = self._taxonomy.get("aliases")
        if not isinstance(skills, list) or not isinstance(aliases, dict):
            raise RetrievalConfigurationError(
                ErrorCode.SQL_CONFIG, "The approved skill taxonomy is malformed."
            )
        result: dict[str, str] = {}
        for skill in skills:
            if not isinstance(skill, str):
                raise RetrievalConfigurationError(
                    ErrorCode.SQL_CONFIG, "The approved skill taxonomy is malformed."
                )
            result[_normalize_alias(skill)] = skill
        for code, values in aliases.items():
            if code not in skills or not isinstance(values, list):
                raise RetrievalConfigurationError(
                    ErrorCode.SQL_CONFIG, "The approved skill aliases are malformed."
                )
            for value in values:
                if not isinstance(value, str):
                    raise RetrievalConfigurationError(
                        ErrorCode.SQL_CONFIG, "The approved skill aliases are malformed."
                    )
                alias = _normalize_alias(value)
                existing = result.get(alias)
                if existing is not None and existing != code:
                    raise RetrievalConfigurationError(
                        ErrorCode.SQL_CONFIG, "The approved skill aliases are ambiguous."
                    )
                result[alias] = code
        return result

    @contextmanager
    def _transaction(self) -> Generator[Connection, None, None]:
        connection: Connection | None = None
        try:
            try:
                connection = self._engine.connect()
            except SQLAlchemyError as exc:
                sqlstate = _safe_sqlstate(exc)
                logger.warning(
                    "SQL retrieval connection failed",
                    extra={
                        "failure_type": type(exc).__name__,
                        "sqlstate": sqlstate,
                    },
                )
                raise RetrievalConnectionError(
                    ErrorCode.SQL_CONNECTION,
                    "SQL retrieval connection failed"
                    + (f" (SQLSTATE {sqlstate})." if sqlstate else "."),
                ) from None
            serializable = connection.execution_options(isolation_level="SERIALIZABLE")
            with serializable.begin():
                yield serializable
        except (RetrievalConfigurationError, RetrievalConnectionError,
                RetrievalQueryError, DatasetConsistencyError, InvalidFilterError,
                UnsupportedFilterError):
            raise
        except SQLAlchemyError as exc:
            logger.warning(
                "SQL retrieval query failed",
                extra={"failure_type": type(exc).__name__},
            )
            raise RetrievalQueryError(
                ErrorCode.SQL_QUERY, "SQL retrieval query failed."
            ) from None
        finally:
            if connection is not None:
                connection.close()

    def _read_profiles(self, connection: Connection) -> list[dict[str, object]]:
        columns = ", ".join(f"[{field}]" for field in PROFILE_FIELDS)
        statement = text(
            f"SELECT {columns} FROM {VIEW_NAME} ORDER BY [employee_id]"
        )
        try:
            rows = connection.execute(statement).mappings().all()
        except SQLAlchemyError:
            raise RetrievalQueryError(
                ErrorCode.SQL_QUERY, "Unable to read the approved employee view."
            ) from None
        profiles = [self._normalize_profile(row) for row in rows]
        self._validate_snapshot_profiles(profiles)
        return profiles

    @staticmethod
    def _normalize_profile(row: Mapping[str, object]) -> dict[str, object]:
        if tuple(row.keys()) != PROFILE_FIELDS:
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The employee view does not match the approved 13-field contract.",
            )
        profile = dict(row)
        for field in JSON_FIELDS:
            value = profile[field]
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    raise DatasetConsistencyError(
                        ErrorCode.DATASET_INCONSISTENT,
                        "The employee view contains malformed JSON.",
                    ) from None
            if not isinstance(value, list):
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT,
                    "The employee view contains a non-array JSON field.",
                )
            profile[field] = value
        updated = profile["updated_at_utc"]
        if isinstance(updated, datetime):
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=timezone.utc)
            else:
                updated = updated.astimezone(timezone.utc)
            profile["updated_at_utc"] = updated.isoformat(timespec="seconds").replace(
                "+00:00", "Z"
            )
        elif isinstance(updated, str):
            try:
                parsed = datetime.fromisoformat(updated.replace("Z", "+00:00"))
            except ValueError:
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT,
                    "The employee view contains an invalid UTC timestamp.",
                ) from None
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            profile["updated_at_utc"] = parsed.astimezone(timezone.utc).isoformat(
                timespec="seconds"
            ).replace("+00:00", "Z")
        else:
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The employee view contains an invalid UTC timestamp.",
            )
        availability = profile["availability_as_of"]
        if isinstance(availability, date):
            profile["availability_as_of"] = availability.isoformat()
        return profile

    @staticmethod
    def _ordered(value: object) -> object:
        if isinstance(value, Mapping):
            return {key: SQLRetrievalService._ordered(value[key]) for key in sorted(value)}
        if isinstance(value, list):
            return [SQLRetrievalService._ordered(item) for item in value]
        if isinstance(value, str):
            return unicodedata.normalize("NFC", value)
        return value

    @classmethod
    def _canonical_row(cls, profile: Mapping[str, object]) -> str:
        ordered = {field: cls._ordered(profile[field]) for field in PROFILE_FIELDS}
        return json.dumps(
            ordered,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )

    def _validate_snapshot_profiles(
        self, profiles: Sequence[Mapping[str, object]]
    ) -> None:
        row_hashes = self._manifest["row_hashes"]
        expected_hashes = row_hashes
        if not isinstance(expected_hashes, dict):
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT, "The approved snapshot hashes are invalid."
            )
        employee_ids = [profile.get("employee_id") for profile in profiles]
        if (
            len(profiles) != self._manifest["employee_count"]
            or any(
                not isinstance(employee_id, str)
                or not EMPLOYEE_ID.fullmatch(employee_id)
                for employee_id in employee_ids
            )
            or len(set(employee_ids)) != len(employee_ids)
            or tuple(sorted(employee_ids)) != tuple(sorted(expected_hashes))
        ):
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The SQL employee population differs from the approved snapshot.",
            )
        canonical_rows: list[str] = []
        for profile in sorted(profiles, key=lambda item: str(item["employee_id"])):
            employee_id = str(profile["employee_id"])
            if profile.get("dataset_version") != self._manifest["dataset_version"]:
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT,
                    "The SQL employee dataset version is stale or inconsistent.",
                )
            try:
                canonical = self._canonical_row(profile)
            except (KeyError, TypeError, ValueError):
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT,
                    "The SQL employee profile does not match the approved data contract.",
                ) from None
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if digest != expected_hashes.get(employee_id):
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT,
                    "A SQL employee profile hash differs from the approved snapshot.",
                )
            canonical_rows.append(canonical)
        snapshot = hashlib.sha256("\n".join(canonical_rows).encode("utf-8")).hexdigest()
        if snapshot != self._manifest["snapshot_sha256"]:
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The SQL snapshot hash differs from the approved manifest.",
            )

    def validate_snapshot(self) -> tuple[int, str]:
        started = time.perf_counter()
        with self._transaction() as connection:
            profiles = self._read_profiles(connection)
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        digest = str(self._manifest["snapshot_sha256"])
        logger.info(
            "SQL snapshot validated",
            extra={
                "employee_count": len(profiles),
                "dataset_version": self._settings.dataset_version,
                "duration_ms": duration_ms,
            },
        )
        return len(profiles), digest

    def _normalize_request(
        self, request: RetrievalRequest
    ) -> tuple[tuple[_NormalizedFilter, ...], MatchMode, tuple[str, ...] | None,
               tuple[str, ...]]:
        if not isinstance(request, RetrievalRequest):
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "A typed retrieval request is required."
            )
        if isinstance(request.skill_match, MatchMode):
            mode = request.skill_match
        elif isinstance(request.skill_match, str):
            try:
                mode = MatchMode(request.skill_match.strip().upper())
            except ValueError:
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID, "Skill matching must be ALL or ANY."
                ) from None
        else:
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "Skill matching must be ALL or ANY."
            )
        if not isinstance(request.filters, (tuple, list)):
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "Filters must be a sequence of typed criteria."
            )

        normalized: list[_NormalizedFilter] = []
        field_aliases = {
            "role": "current_role_code",
            "designation": "current_role_code",
            "employee_ids": "employee_id",
            "skill_code": "skill",
            "domain_code": "domain",
            "competency_code": "competency",
            "experience_months": "total_experience_months",
            "project_domain_code": "project_domain",
            "project_role_code": "project_role",
            "project_duration_months": "project_duration_months",
        }
        for criterion in request.filters:
            if not isinstance(criterion, FilterCriterion):
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID, "Each filter must be a typed criterion."
                )
            raw_field = criterion.field.strip().casefold()
            if raw_field in {"availability", "available_capacity_pct", "availability_as_of",
                             "capacity", "capacity_pct"}:
                raise UnsupportedFilterError(
                    ErrorCode.FILTER_UNSUPPORTED,
                    "Availability and capacity are unsupported because V1 stores them as NULL.",
                )
            field = field_aliases.get(raw_field, raw_field)
            allowed = {
                "employee_id": {"eq", "in"},
                "employee_name": {"eq"},
                "current_role_code": {"eq"},
                "skill": {"has"},
                "domain": {"has"},
                "competency": {"has"},
                "total_experience_months": {"eq", "gte", "lte"},
                "project_domain": {"eq"},
                "project_role": {"eq"},
                "project_title": {"eq"},
                "project_duration_months": {"eq", "gte", "lte"},
            }
            if field not in allowed:
                raise UnsupportedFilterError(
                    ErrorCode.FILTER_UNSUPPORTED,
                    f"Filter field {criterion.field!r} is not supported by the approved view.",
                )
            operator = criterion.operator.strip().casefold()
            if operator not in allowed[field]:
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID,
                    f"Operator {criterion.operator!r} is not allowed for {field}.",
                )

            value = criterion.value
            minimum_level = criterion.minimum_level
            if field == "employee_id":
                if operator == "eq":
                    normalized_id = self._normalize_ids((value,), allow_none=False)
                    value = normalized_id[0]
                else:
                    value = self._normalize_ids(value, allow_none=False)
            elif field == "skill":
                if not isinstance(value, str):
                    raise InvalidFilterError(
                        ErrorCode.FILTER_INVALID, "Skill filters require a text alias or code."
                    )
                code = self._skill_aliases.get(_normalize_alias(value))
                if code is None:
                    raise UnsupportedFilterError(
                        ErrorCode.FILTER_UNSUPPORTED,
                        "The requested skill is not in the approved taxonomy.",
                    )
                if minimum_level is None:
                    minimum_level = int(
                        self._taxonomy.get("core_floors", {}).get(code, 1)
                    )
                self._validate_level(minimum_level)
                value = code
            elif field in {"domain", "competency"}:
                if not isinstance(value, str):
                    raise InvalidFilterError(
                        ErrorCode.FILTER_INVALID, f"{field} filters require a canonical code."
                    )
                choices = self._taxonomy.get(
                    "domains" if field == "domain" else "competencies", []
                )
                code = value.strip().upper()
                if code not in choices:
                    raise UnsupportedFilterError(
                        ErrorCode.FILTER_UNSUPPORTED,
                        f"The requested {field} code is not approved.",
                    )
                if minimum_level is None:
                    minimum_level = 1
                self._validate_level(minimum_level)
                value = code
            elif field == "current_role_code":
                if not isinstance(value, str):
                    raise InvalidFilterError(
                        ErrorCode.FILTER_INVALID, "Role filters require a canonical role."
                    )
                code = value.strip().upper().replace("-", "_").replace(" ", "_")
                if code == "PM":
                    code = "PROJECT_MANAGER"
                if code not in self._taxonomy.get("roles", []):
                    raise UnsupportedFilterError(
                        ErrorCode.FILTER_UNSUPPORTED,
                        "The requested role is not in the approved taxonomy.",
                    )
                value = code
            elif field in {"project_domain", "project_role"}:
                if not isinstance(value, str):
                    raise InvalidFilterError(
                        ErrorCode.FILTER_INVALID, f"{field} filters require a canonical code."
                    )
                code = value.strip().upper().replace("-", "_").replace(" ", "_")
                choices = self._taxonomy.get(
                    "domains" if field == "project_domain" else "roles", []
                )
                if code not in choices:
                    raise UnsupportedFilterError(
                        ErrorCode.FILTER_UNSUPPORTED,
                        f"The requested {field} code is not approved.",
                    )
                value = code
            elif field in {"employee_name", "project_title"}:
                maximum = 100 if field == "employee_name" else 150
                if (
                    not isinstance(value, str)
                    or not value.strip()
                    or len(value.strip()) > maximum
                ):
                    raise InvalidFilterError(
                        ErrorCode.FILTER_INVALID, f"{field} requires a nonempty exact value."
                    )
                value = value.strip()
            elif field in {"total_experience_months", "project_duration_months"}:
                if type(value) is not int or not 0 <= value <= 600:
                    raise InvalidFilterError(
                        ErrorCode.FILTER_INVALID,
                        f"{field} must be an integer from 0 through 600.",
                    )
            elif minimum_level is not None:
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID,
                    f"minimum_level is not valid for {field}.",
                )

            if field not in {"skill", "domain", "competency"} and minimum_level is not None:
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID,
                    f"minimum_level is not valid for {field}.",
                )
            normalized.append(
                _NormalizedFilter(field, operator, value, minimum_level)
            )

        skills: dict[str, _NormalizedFilter] = {}
        other: dict[tuple[str, str, str], _NormalizedFilter] = {}
        for criterion in normalized:
            if criterion.field == "skill":
                code = str(criterion.value)
                existing = skills.get(code)
                if existing is None or int(criterion.minimum_level or 1) > int(
                    existing.minimum_level or 1
                ):
                    skills[code] = criterion
            else:
                key = (criterion.field, criterion.operator, repr(criterion.value))
                other[key] = criterion
        normalized = [*skills.values(), *other.values()]
        normalized.sort(
            key=lambda item: (
                item.field,
                str(item.value),
                item.operator,
                item.minimum_level or 0,
            )
        )
        if mode is MatchMode.ANY and not skills:
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "ANY matching requires at least one skill criterion."
            )

        scope_ids = self._normalize_ids(request.scope_ids, allow_none=True)
        qualitative = self._normalize_qualitative(request.qualitative_criteria)
        if not normalized and scope_ids is None:
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID,
                "Provide at least one structured filter or an explicit employee scope.",
            )
        return tuple(normalized), mode, scope_ids, qualitative

    @staticmethod
    def _validate_level(level: object) -> None:
        if type(level) is not int or level not in (1, 2, 3):
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "Minimum evidence level must be 1, 2, or 3."
            )

    @staticmethod
    def _normalize_ids(
        employee_ids: Sequence[str] | None, *, allow_none: bool
    ) -> tuple[str, ...] | None:
        if employee_ids is None:
            if allow_none:
                return None
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "Employee IDs are required."
            )
        if not isinstance(employee_ids, (tuple, list, set, frozenset)):
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "Employee IDs must be a sequence of IDs."
            )
        normalized: set[str] = set()
        for employee_id in employee_ids:
            if not isinstance(employee_id, str):
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID, "Employee IDs must be text values."
                )
            canonical = employee_id.strip().upper()
            if not EMPLOYEE_ID.fullmatch(canonical):
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID, "Employee IDs must use EMP followed by three digits."
                )
            normalized.add(canonical)
        return tuple(sorted(normalized))

    @staticmethod
    def _normalize_qualitative(values: Sequence[str]) -> tuple[str, ...]:
        if not isinstance(values, (tuple, list)):
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "Qualitative criteria must be a text sequence."
            )
        normalized = set()
        for value in values:
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > 300:
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID,
                    "Qualitative criteria must be nonempty text of at most 300 characters.",
                )
            normalized.add(value.strip())
        return tuple(sorted(normalized))

    @staticmethod
    def _build_statement(
        criteria: Sequence[_NormalizedFilter],
        skill_match: MatchMode,
        scope_ids: tuple[str, ...] | None,
    ):
        clauses: list[str] = []
        parameters: dict[str, object] = {}
        skill_predicates: list[str] = []
        domain_index = 0
        competency_index = 0
        scalar_index = 0
        project_filters: list[str] = []

        for criterion in criteria:
            if criterion.field == "skill":
                index = len(skill_predicates)
                skill_predicates.append(
                    "EXISTS (SELECT 1 FROM OPENJSON(p.[skills_json]) WITH "
                    "(skill_code VARCHAR(40) '$.skill_code', "
                    "evidence_status VARCHAR(20) '$.evidence_status', "
                    "level INT '$.level') AS s "
                    f"WHERE s.skill_code = :skill_code_{index} "
                    "AND s.evidence_status = 'DOCUMENTED' "
                    f"AND s.level >= :skill_level_{index})"
                )
                parameters[f"skill_code_{index}"] = criterion.value
                parameters[f"skill_level_{index}"] = criterion.minimum_level
            elif criterion.field == "domain":
                index = domain_index
                domain_index += 1
                clauses.append(
                    "EXISTS (SELECT 1 FROM OPENJSON(p.[domains_json]) WITH "
                    "(domain_code VARCHAR(40) '$.domain_code', "
                    "evidence_status VARCHAR(20) '$.evidence_status', "
                    "level INT '$.level') AS d "
                    f"WHERE d.domain_code = :domain_code_{index} "
                    "AND d.evidence_status = 'DOCUMENTED' "
                    f"AND d.level >= :domain_level_{index})"
                )
                parameters[f"domain_code_{index}"] = criterion.value
                parameters[f"domain_level_{index}"] = criterion.minimum_level
            elif criterion.field == "competency":
                index = competency_index
                competency_index += 1
                clauses.append(
                    "EXISTS (SELECT 1 FROM OPENJSON(p.[competencies_json]) WITH "
                    "(competency_code VARCHAR(40) '$.competency_code', "
                    "evidence_status VARCHAR(20) '$.evidence_status', "
                    "level INT '$.level') AS c "
                    f"WHERE c.competency_code = :competency_code_{index} "
                    "AND c.evidence_status = 'DOCUMENTED' "
                    f"AND c.level >= :competency_level_{index})"
                )
                parameters[f"competency_code_{index}"] = criterion.value
                parameters[f"competency_level_{index}"] = criterion.minimum_level
            elif criterion.field.startswith("project_"):
                field_info = {
                    "project_domain": "domain_code",
                    "project_role": "role_code",
                    "project_title": "title",
                    "project_duration_months": "duration_months",
                }
                json_field = field_info[criterion.field]
                index = len(project_filters)
                parameter = f"project_value_{index}"
                operator_sql = {"eq": "=", "gte": ">=", "lte": "<="}[criterion.operator]
                project_filters.append(
                    f"pr.{json_field} {operator_sql} :{parameter}"
                )
                parameters[parameter] = criterion.value
            elif criterion.field == "employee_id":
                index = scalar_index
                scalar_index += 1
                parameter = f"employee_id_{index}"
                if criterion.operator == "in":
                    clauses.append(f"p.[employee_id] IN :{parameter}")
                    parameters[parameter] = list(criterion.value)
                else:
                    clauses.append(f"p.[employee_id] = :{parameter}")
                    parameters[parameter] = criterion.value
                if criterion.operator == "in":
                    if "expanding_parameters" not in parameters:
                        parameters["expanding_parameters"] = []
                    parameters["expanding_parameters"].append(parameter)
            else:
                column = {
                    "employee_name": "[employee_name]",
                    "current_role_code": "[current_role_code]",
                    "total_experience_months": "[total_experience_months]",
                }[criterion.field]
                index = scalar_index
                scalar_index += 1
                parameter = f"scalar_value_{index}"
                operator_sql = {"eq": "=", "gte": ">=", "lte": "<="}[criterion.operator]
                clauses.append(f"p.{column} {operator_sql} :{parameter}")
                parameters[parameter] = criterion.value

        if skill_predicates:
            joining = " OR " if skill_match is MatchMode.ANY else " AND "
            clauses.append("(" + joining.join(skill_predicates) + ")")
        if project_filters:
            clauses.append(
                "EXISTS (SELECT 1 FROM OPENJSON(p.[projects_json]) WITH "
                "(domain_code VARCHAR(40) '$.domain_code', "
                "role_code VARCHAR(40) '$.role_code', "
                "title NVARCHAR(150) '$.title', "
                "duration_months SMALLINT '$.duration_months') AS pr WHERE "
                + " AND ".join(project_filters)
                + ")"
            )
        if scope_ids is not None:
            clauses.append("p.[employee_id] IN :scope_ids")
            parameters["scope_ids"] = list(scope_ids)

        where = " AND ".join(clauses) if clauses else "1 = 1"
        sql = (
            f"SELECT {', '.join('p.[' + field + ']' for field in PROFILE_FIELDS)} "
            f"FROM {VIEW_NAME} AS p WHERE {where} ORDER BY p.[employee_id]"
        )
        statement = text(sql)
        expanding = []
        if scope_ids is not None:
            expanding.append("scope_ids")
        expanding.extend(parameters.pop("expanding_parameters", []))
        if expanding:
            statement = statement.bindparams(
                *(bindparam(name, expanding=True) for name in expanding)
            )
        return statement, parameters

    def _execute_search(
        self,
        connection: Connection,
        criteria: Sequence[_NormalizedFilter],
        mode: MatchMode,
        scope_ids: tuple[str, ...] | None,
    ) -> list[dict[str, object]]:
        statement, parameters = self._build_statement(criteria, mode, scope_ids)
        try:
            rows = connection.execute(statement, parameters).mappings().all()
        except SQLAlchemyError:
            raise RetrievalQueryError(
                ErrorCode.SQL_QUERY, "The structured employee query failed."
            ) from None
        profiles = [self._normalize_profile(row) for row in rows]
        employee_ids = [profile.get("employee_id") for profile in profiles]
        if len(set(employee_ids)) != len(employee_ids):
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The employee view returned duplicate IDs.",
            )
        if scope_ids is not None and not set(employee_ids).issubset(scope_ids):
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT,
                "The employee view returned records outside the requested scope.",
            )
        return profiles

    def search(self, request: RetrievalRequest) -> RetrievalResult:
        started = time.perf_counter()
        criteria, mode, scope_ids, qualitative = self._normalize_request(request)
        if scope_ids == ():
            return self._result(
                (),
                criteria,
                mode,
                qualitative,
                missing_employee_ids=(),
            )
        with self._transaction() as connection:
            snapshot = self._read_profiles(connection)
            profiles = self._execute_search(connection, criteria, mode, scope_ids)
        known_ids = {str(profile["employee_id"]) for profile in snapshot}
        missing_ids = (
            tuple(sorted(set(scope_ids) - known_ids))
            if scope_ids is not None
            else ()
        )
        result = self._result(
            profiles, criteria, mode, qualitative, missing_employee_ids=missing_ids
        )
        self._log_result("discovery", result, started)
        return result

    def hydrate(self, employee_ids: Sequence[str]) -> RetrievalResult:
        normalized_ids = self._normalize_ids(employee_ids, allow_none=False)
        assert normalized_ids is not None
        if not normalized_ids:
            return self._result((), (), MatchMode.ALL, (), missing_employee_ids=())
        started = time.perf_counter()
        with self._transaction() as connection:
            snapshot = self._read_profiles(connection)
            profiles = self._execute_search(connection, (), MatchMode.ALL, normalized_ids)
        expected = {str(profile["employee_id"]) for profile in snapshot}
        result = self._result(
            profiles,
            (),
            MatchMode.ALL,
            (),
            missing_employee_ids=tuple(sorted(set(normalized_ids) - expected)),
        )
        self._log_result("hydration", result, started)
        return result

    def fetch_source_references(
        self,
        employee_ids: Sequence[str],
        references: Sequence[str] | None = None,
    ) -> RetrievalResult:
        normalized_ids = self._normalize_ids(employee_ids, allow_none=False)
        assert normalized_ids is not None
        if references is None:
            return self.hydrate(normalized_ids)
        requested = self._normalize_references(references)
        result = self.hydrate(normalized_ids)
        selected: list[EmployeeProfile] = []
        found_refs: set[str] = set()
        for profile in result.profiles:
            refs_list: list[SourceReference] = []
            for reference in requested:
                if reference.startswith("FIELD:"):
                    field_name = reference.removeprefix("FIELD:")
                    value = profile.record[field_name]
                    refs_list.append(
                        SourceReference(
                            employee_id=str(profile.record["employee_id"]),
                            source_field=field_name,
                            source_record_reference=reference,
                            attribute_code=None,
                            evidence_status=None,
                            level=None,
                            dataset_version=str(profile.record["dataset_version"]),
                            statement=None if value is None else str(value),
                        )
                    )
                else:
                    refs_list.extend(
                        source
                        for source in profile.source_references
                        if source.source_record_reference == reference
                    )
            refs = tuple(refs_list)
            found_refs.update(source.source_record_reference for source in refs)
            selected.append(
                EmployeeProfile(
                    profile.record,
                    profile.evidence_indicators,
                    profile.missing_evidence,
                    profile.documented_absences,
                    refs,
                )
            )
        return self._result(
            [dict(profile.record) for profile in selected],
            (),
            MatchMode.ALL,
            (),
            missing_employee_ids=result.missing_employee_ids,
            missing_source_references=tuple(sorted(set(requested) - found_refs)),
            source_profiles=selected,
        )

    @staticmethod
    def _normalize_references(
        references: Sequence[str] | None,
    ) -> tuple[str, ...]:
        if references is None:
            return ()
        if not isinstance(references, (tuple, list, set, frozenset)):
            raise InvalidFilterError(
                ErrorCode.FILTER_INVALID, "Source references must be a sequence."
            )
        normalized: set[str] = set()
        for reference in references:
            if not isinstance(reference, str):
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID, "Source references must be text values."
                )
            reference = reference.strip()
            if reference.startswith("FIELD:"):
                field_name = reference.removeprefix("FIELD:")
                if field_name not in FIELD_REFERENCES:
                    raise UnsupportedFilterError(
                        ErrorCode.FILTER_UNSUPPORTED,
                        "The requested scalar source field is not approved.",
                    )
            elif not PROJECT_REFERENCE.fullmatch(reference):
                raise InvalidFilterError(
                    ErrorCode.FILTER_INVALID, "The source reference locator is malformed."
                )
            normalized.add(reference)
        return tuple(sorted(normalized))

    def _result(
        self,
        profiles: Sequence[Mapping[str, object]],
        criteria: Sequence[_NormalizedFilter],
        mode: MatchMode,
        qualitative: Sequence[str],
        *,
        missing_employee_ids: tuple[str, ...],
        missing_source_references: tuple[str, ...] = (),
        source_profiles: Sequence[EmployeeProfile] | None = None,
    ) -> RetrievalResult:
        profiles_by_id = {
            str(profile["employee_id"]): profile for profile in profiles
        }
        ordered_ids = tuple(sorted(profiles_by_id))
        requested_facts = {
            (criterion.field, str(criterion.value)): criterion
            for criterion in criteria
            if criterion.field in {"skill", "domain", "competency"}
        }
        if source_profiles is None:
            result_profiles = tuple(
                self._make_employee_profile(
                    profiles_by_id[employee_id], requested_facts
                )
                for employee_id in ordered_ids
            )
        else:
            result_profiles = tuple(
                sorted(source_profiles, key=lambda profile: str(profile.record["employee_id"]))
            )
        source_references = tuple(
            sorted(
                (
                    source
                    for profile in result_profiles
                    for source in profile.source_references
                ),
                key=lambda source: (
                    source.employee_id,
                    source.source_field,
                    source.source_record_reference,
                    source.attribute_code or "",
                ),
            )
        )
        applied = tuple(
            AppliedFilter(
                item.field, item.operator, item.value, item.minimum_level
            )
            for item in criteria
        )
        return RetrievalResult(
            status=RetrievalStatus.OK if ordered_ids else RetrievalStatus.EMPTY,
            employee_ids=ordered_ids,
            profiles=result_profiles,
            total_unique_matches=len(ordered_ids),
            applied_filters=applied,
            skill_match=mode,
            dataset_version=str(self._manifest["dataset_version"]),
            snapshot_sha256=str(self._manifest["snapshot_sha256"]),
            qualitative_verification_required=tuple(sorted(set(qualitative))),
            missing_employee_ids=missing_employee_ids,
            missing_source_references=missing_source_references,
            source_references=source_references,
        )

    def _make_employee_profile(
        self,
        profile: Mapping[str, object],
        requested: Mapping[tuple[str, str], _NormalizedFilter],
    ) -> EmployeeProfile:
        indicators: list[EvidenceIndicator] = []
        missing: list[str] = []
        absent: list[str] = []
        for source_field, code_field in ARRAY_FACTS:
            field_name = {
                "skills_json": "skill",
                "domains_json": "domain",
                "competencies_json": "competency",
            }[source_field]
            facts = profile[source_field]
            if not isinstance(facts, list):
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT, "A structured fact array is invalid."
                )
            for (requested_field, code), criterion in requested.items():
                if requested_field != field_name:
                    continue
                fact = next(
                    (
                        item
                        for item in facts
                        if isinstance(item, dict) and item.get(code_field) == code
                    ),
                    None,
                )
                status = (
                    str(fact.get("evidence_status"))
                    if isinstance(fact, dict)
                    else "UNKNOWN"
                )
                level = fact.get("level") if isinstance(fact, dict) else None
                if level is not None and type(level) is not int:
                    raise DatasetConsistencyError(
                        ErrorCode.DATASET_INCONSISTENT,
                        "A structured evidence level is invalid.",
                    )
                meets = (
                    status == "DOCUMENTED"
                    and level is not None
                    and level >= int(criterion.minimum_level or 1)
                )
                indicators.append(
                    EvidenceIndicator(code, source_field, status, level, meets)
                )
                label = f"{source_field}:{code}"
                if status == "UNKNOWN":
                    missing.append(label)
                elif status == "DOCUMENTED_ABSENT":
                    absent.append(label)

        sources = self._collect_source_references(profile)
        return EmployeeProfile(
            record=dict(profile),
            evidence_indicators=tuple(
                sorted(indicators, key=lambda item: (item.source_field, item.attribute_code))
            ),
            missing_evidence=tuple(sorted(set(missing))),
            documented_absences=tuple(sorted(set(absent))),
            source_references=sources,
        )

    def _collect_source_references(
        self, profile: Mapping[str, object]
    ) -> tuple[SourceReference, ...]:
        employee_id = str(profile["employee_id"])
        version = str(profile["dataset_version"])
        projects = profile["projects_json"]
        if not isinstance(projects, list):
            raise DatasetConsistencyError(
                ErrorCode.DATASET_INCONSISTENT, "Project evidence is malformed."
            )
        sources: dict[str, tuple[str, str]] = {}
        for project in projects:
            if not isinstance(project, dict):
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT, "Project evidence is malformed."
                )
            project_id = project.get("project_id")
            items = project.get("evidence_items")
            if not isinstance(project_id, str) or not isinstance(items, list):
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT, "Project evidence is malformed."
                )
            for item in items:
                if not isinstance(item, dict):
                    raise DatasetConsistencyError(
                        ErrorCode.DATASET_INCONSISTENT, "Project evidence is malformed."
                    )
                evidence_id = item.get("evidence_id")
                statement = item.get("statement")
                evidence_type = item.get("evidence_type")
                if not all(isinstance(value, str) for value in (evidence_id, statement, evidence_type)):
                    raise DatasetConsistencyError(
                        ErrorCode.DATASET_INCONSISTENT, "Project evidence is malformed."
                    )
                reference = f"PROJECT:{project_id}/EVIDENCE:{evidence_id}"
                sources[reference] = (evidence_type, statement)

        results: list[SourceReference] = []
        for source_field, code_field in ARRAY_FACTS:
            facts = profile[source_field]
            if not isinstance(facts, list):
                raise DatasetConsistencyError(
                    ErrorCode.DATASET_INCONSISTENT, "Structured evidence is malformed."
                )
            for fact in facts:
                if not isinstance(fact, dict):
                    raise DatasetConsistencyError(
                        ErrorCode.DATASET_INCONSISTENT, "Structured evidence is malformed."
                    )
                code = fact.get(code_field)
                status = fact.get("evidence_status")
                level = fact.get("level")
                references = fact.get("evidence_refs")
                if not isinstance(code, str) or not isinstance(references, list):
                    raise DatasetConsistencyError(
                        ErrorCode.DATASET_INCONSISTENT, "Structured evidence is malformed."
                    )
                for reference in references:
                    source = sources.get(reference) if isinstance(reference, str) else None
                    if source is None:
                        raise DatasetConsistencyError(
                            ErrorCode.DATASET_INCONSISTENT,
                            "An employee source reference does not resolve.",
                        )
                    results.append(
                        SourceReference(
                            employee_id=employee_id,
                            source_field=source_field,
                            source_record_reference=reference,
                            attribute_code=code,
                            evidence_status=str(status),
                            level=level if isinstance(level, int) else None,
                            dataset_version=version,
                            statement=source[1],
                        )
                    )
        return tuple(
            sorted(
                results,
                key=lambda item: (
                    item.source_field,
                    item.source_record_reference,
                    item.attribute_code or "",
                ),
            )
        )

    @staticmethod
    def _log_result(
        operation: str, result: RetrievalResult, started: float
    ) -> None:
        logger.info(
            "SQL retrieval completed",
            extra={
                "operation": operation,
                "filter_count": len(result.applied_filters),
                "skill_match": result.skill_match.value,
                "returned_employee_count": result.total_unique_matches,
                "dataset_version": result.dataset_version,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                "status": result.status.value,
            },
        )
