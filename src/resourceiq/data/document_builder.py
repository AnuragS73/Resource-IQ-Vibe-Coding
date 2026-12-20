"""Deterministic, source-traceable LangChain documents for the approved snapshot."""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Protocol

from langchain_core.documents import Document

from resourceiq.data.sql_retrieval import PROFILE_FIELDS

APPROVED_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
EXPECTED_EMPLOYEE_IDS = tuple(f"EMP{i:03d}" for i in range(1, 101))
SOURCE_TABLE = "dbo.emp_normalized"
EVIDENCE_LOCATOR = re.compile(r"PROJECT:(P(?!000)\d{3})/EVIDENCE:(E(?!000)\d{3})\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
SKILL_FIELDS = (
    ("skills_json", "skill_code", "Skill"),
    ("domains_json", "domain_code", "Domain"),
    ("competencies_json", "competency_code", "Competency"),
)
COMPETENCY_EVIDENCE_TYPES = {
    "DELIVERY_OWNERSHIP": "DELIVERY_OWNERSHIP",
    "TEAM_LEADERSHIP": "TEAM_LEADERSHIP",
    "STAKEHOLDER_MANAGEMENT": "STAKEHOLDER",
}


class DocumentBuildError(ValueError):
    """Source snapshot or tokenizer data violates the document contract."""


class OffsetTokenizer(Protocol):
    is_fast: bool
    model_max_length: int

    def encode(
        self, text: str, *, add_special_tokens: bool = True
    ) -> Sequence[int]: ...

    def __call__(
        self,
        text: str,
        *,
        add_special_tokens: bool = False,
        return_offsets_mapping: bool = False,
    ) -> Mapping[str, object]: ...


@dataclass(frozen=True, slots=True)
class DocumentBuilderConfig:
    model_id: str
    model_revision: str
    max_sequence_length: int = 256
    target_min_tokens: int = 150
    target_max_tokens: int = 220
    overlap_tokens: int = 20
    document_schema_version: str = "resourceiq-document-v1"

    def __post_init__(self) -> None:
        if not isinstance(self.model_id, str) or self.model_id != APPROVED_MODEL_ID:
            raise DocumentBuildError("The document builder requires the approved embedding model.")
        if not isinstance(self.model_revision, str) or not re.fullmatch(
            r"[0-9a-f]{40}", self.model_revision
        ):
            raise DocumentBuildError("The approved model revision must be an immutable commit hash.")
        if (
            type(self.max_sequence_length) is not int
            or type(self.target_min_tokens) is not int
            or type(self.target_max_tokens) is not int
            or type(self.overlap_tokens) is not int
            or self.max_sequence_length != 256
            or not 150 <= self.target_min_tokens <= self.target_max_tokens <= 220
            or self.target_max_tokens > self.max_sequence_length
            or not 0 <= self.overlap_tokens <= 20
            or not isinstance(self.document_schema_version, str)
            or not self.document_schema_version.strip()
        ):
            raise DocumentBuildError("The approved tokenizer or chunking configuration is invalid.")

    @property
    def index_version(self) -> str:
        payload = {
            "document_schema_version": self.document_schema_version,
            "model_id": self.model_id,
            "model_revision": self.model_revision,
            "max_sequence_length": self.max_sequence_length,
            "target_min_tokens": self.target_min_tokens,
            "target_max_tokens": self.target_max_tokens,
            "overlap_tokens": self.overlap_tokens,
        }
        digest = _sha256(_canonical_json(payload).encode("utf-8"))[:16]
        return f"resourceiq-index-v1-{digest}"


@dataclass(frozen=True, slots=True)
class ChunkSource:
    chunk_id: str
    source_document_id: str
    employee_id: str
    document_type: str
    project_id: str
    source_locator: tuple[str, ...]
    source_start: int
    source_end: int
    source_token_start: int
    source_token_end: int
    overlap_tokens: int
    token_count: int
    row_hash: str
    content_hash: str


@dataclass(frozen=True, slots=True)
class DocumentBuildResult:
    documents: tuple[Document, ...]
    inventory: tuple[ChunkSource, ...]
    source_employee_count: int
    profile_document_count: int
    project_document_count: int
    training_document_count: int
    dataset_version: str
    snapshot_sha256: str
    index_version: str

    @property
    def source_document_count(self) -> int:
        return (
            self.profile_document_count
            + self.project_document_count
            + self.training_document_count
        )

    @property
    def duplicate_chunk_count(self) -> int:
        ids = [document.id for document in self.documents]
        return len(ids) - len(set(ids))

    @property
    def inventory_sha256(self) -> str:
        payload = [asdict(entry) for entry in self.inventory]
        return _sha256(_canonical_json(payload).encode("utf-8"))


@dataclass(frozen=True, slots=True)
class _SourceSegment:
    label: str
    text: str
    source_locator: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _SourceDocument:
    source_document_id: str
    employee_id: str
    document_type: str
    project_id: str
    domain_code: str
    row_hash: str
    segments: tuple[_SourceSegment, ...]


def build_documents(
    profiles: Sequence[Mapping[str, object]],
    manifest: Mapping[str, object],
    tokenizer: OffsetTokenizer,
    config: DocumentBuilderConfig,
) -> DocumentBuildResult:
    """Build deterministic profile/project/training chunks from a validated snapshot."""
    if not getattr(tokenizer, "is_fast", False):
        raise DocumentBuildError("A fast tokenizer with source offset support is required.")
    tokenizer_limit = getattr(tokenizer, "model_max_length", 0)
    if (
        type(tokenizer_limit) is not int
        or tokenizer_limit < config.max_sequence_length
    ):
        raise DocumentBuildError(
            "The local tokenizer limit is below the approved model sequence length."
        )

    dataset_version, snapshot_sha256, row_hashes = _validate_snapshot(
        profiles, manifest
    )
    source_documents: list[_SourceDocument] = []
    counts = {"PROFILE": 0, "PROJECT": 0, "TRAINING": 0}
    for profile in sorted(profiles, key=lambda item: str(item["employee_id"])):
        employee_id = str(profile["employee_id"])
        row_hash = str(row_hashes[employee_id])
        profile_document = _profile_document(profile, row_hash)
        source_documents.append(profile_document)
        counts["PROFILE"] += 1
        projects = profile["projects_json"]
        if not isinstance(projects, list):
            raise _invalid("Project records must be an array.")
        project_records: list[Mapping[str, object]] = []
        for project in projects:
            if not isinstance(project, Mapping):
                raise _invalid("A project record is malformed.")
            project_records.append(project)
        for project in sorted(
            project_records, key=lambda item: str(item.get("project_id", ""))
        ):
            project_document = _project_document(profile, project, row_hash)
            source_documents.append(project_document)
            counts[project_document.document_type] += 1

    source_documents.sort(
        key=lambda item: (
            item.employee_id,
            {"PROFILE": 0, "PROJECT": 1, "TRAINING": 2}[item.document_type],
            item.project_id,
            item.source_document_id,
        )
    )

    documents: list[Document] = []
    inventory: list[ChunkSource] = []
    chunk_ids: set[str] = set()
    for source_document in source_documents:
        _append_chunks(
            source_document,
            dataset_version,
            tokenizer,
            config,
            documents,
            inventory,
            chunk_ids,
        )

    expected_employees = set(EXPECTED_EMPLOYEE_IDS)
    represented = {entry.employee_id for entry in inventory}
    if represented != expected_employees:
        raise _invalid("Every approved employee must have at least one profile chunk.")

    return DocumentBuildResult(
        documents=tuple(documents),
        inventory=tuple(inventory),
        source_employee_count=len(profiles),
        profile_document_count=counts["PROFILE"],
        project_document_count=counts["PROJECT"],
        training_document_count=counts["TRAINING"],
        dataset_version=dataset_version,
        snapshot_sha256=snapshot_sha256,
        index_version=config.index_version,
    )


def _validate_snapshot(
    profiles: Sequence[Mapping[str, object]],
    manifest: Mapping[str, object],
) -> tuple[str, str, Mapping[str, object]]:
    version = manifest.get("dataset_version")
    row_hashes = manifest.get("row_hashes")
    if (
        not isinstance(version, str)
        or not version
        or not isinstance(row_hashes, Mapping)
        or manifest.get("employee_count") != len(EXPECTED_EMPLOYEE_IDS)
        or len(profiles) != len(EXPECTED_EMPLOYEE_IDS)
        or set(row_hashes) != set(EXPECTED_EMPLOYEE_IDS)
    ):
        raise _invalid("The source snapshot manifest or employee count is invalid.")

    profile_map: dict[str, Mapping[str, object]] = {}
    if any(not isinstance(profile, Mapping) for profile in profiles):
        raise _invalid("Every source employee must be a mapping.")
    for profile in profiles:
        if set(profile) != set(PROFILE_FIELDS):
            raise _invalid("A source employee does not match the T07 profile contract.")
        employee_id = profile.get("employee_id")
        if (
            not isinstance(employee_id, str)
            or employee_id not in EXPECTED_EMPLOYEE_IDS
            or employee_id in profile_map
            or profile.get("dataset_version") != version
        ):
            raise _invalid("Employee IDs or dataset versions are inconsistent.")
        row_hash = row_hashes.get(employee_id)
        if not isinstance(row_hash, str) or not HASH.fullmatch(row_hash):
            raise _invalid("The source manifest contains an invalid employee row hash.")
        canonical = _canonical_profile(profile)
        if _sha256(canonical.encode("utf-8")) != row_hash:
            raise _invalid("A source employee does not match its approved row hash.")
        profile_map[employee_id] = profile

    if set(profile_map) != set(EXPECTED_EMPLOYEE_IDS):
        raise _invalid("The source snapshot must contain EMP001 through EMP100.")
    canonical_rows = [
        _canonical_profile(profile_map[employee_id])
        for employee_id in EXPECTED_EMPLOYEE_IDS
    ]
    snapshot_hash = _sha256("\n".join(canonical_rows).encode("utf-8"))
    if snapshot_hash != manifest.get("snapshot_sha256"):
        raise _invalid("The source snapshot hash does not match its manifest.")
    return version, snapshot_hash, row_hashes


def _canonical_profile(profile: Mapping[str, object]) -> str:
    ordered = {
        field: _canonical_value(profile[field])
        for field in PROFILE_FIELDS
    }
    return _canonical_json(ordered)


def _canonical_value(value: object) -> object:
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise _invalid("Canonical source object keys must be strings.")
        return {
            key: _canonical_value(value[key])
            for key in sorted(value)
        }
    if isinstance(value, list):
        return [_canonical_value(item) for item in value]
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, float) and not math.isfinite(value):
        raise _invalid("Non-finite numbers are not valid source data.")
    return value


def _canonical_json(value: object) -> str:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=False,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError):
        raise _invalid("Source data is not canonically serializable.") from None


def _profile_document(
    profile: Mapping[str, object],
    row_hash: str,
) -> _SourceDocument:
    employee_id = str(profile["employee_id"])
    segments: list[_SourceSegment] = [
        _SourceSegment(
            "Employee name",
            _source_value(profile.get("employee_name"), "employee_name"),
            ("FIELD:employee_name",),
        ),
        _SourceSegment(
            "Current role code",
            _source_value(profile.get("current_role_code"), "current_role_code"),
            ("FIELD:current_role_code",),
        ),
        _SourceSegment(
            "Total experience months",
            _optional_value(profile.get("total_experience_months")),
            ("FIELD:total_experience_months",),
        ),
        _SourceSegment(
            "Professional summary",
            _optional_text(profile.get("professional_summary")),
            ("FIELD:professional_summary",),
        ),
    ]

    evidence_index = _evidence_index(profile)
    for field, code_field, label in SKILL_FIELDS:
        facts = profile.get(field)
        if not isinstance(facts, list):
            raise _invalid(f"{field} must be an array.")
        seen_codes: set[str] = set()
        fact_records: list[Mapping[str, object]] = []
        for fact in facts:
            if not isinstance(fact, Mapping):
                raise _invalid(f"{field} contains a malformed fact.")
            fact_records.append(fact)
        for fact in sorted(
            fact_records, key=lambda item: str(item.get(code_field, ""))
        ):
            code = fact.get(code_field)
            if not isinstance(code, str) or not code or code in seen_codes:
                raise _invalid(f"{field} contains a missing or duplicate code.")
            seen_codes.add(code)
            status, level, locators = _validate_fact(
                field, code, fact, evidence_index
            )
            level_text = "not recorded" if level is None else str(level)
            statement = f"status={status}; level={level_text}."
            segments.append(
                _SourceSegment(
                    f"{label} {code}",
                    statement,
                    tuple(sorted({f"FIELD:{field}", *locators})),
                )
            )

    return _SourceDocument(
        source_document_id=f"PROFILE:{employee_id}",
        employee_id=employee_id,
        document_type="PROFILE",
        project_id="PROFILE",
        domain_code="NONE",
        row_hash=row_hash,
        segments=tuple(segments),
    )


def _project_document(
    profile: Mapping[str, object],
    project: object,
    row_hash: str,
) -> _SourceDocument:
    if not isinstance(project, Mapping):
        raise _invalid("A project record is malformed.")
    employee_id = str(profile["employee_id"])
    project_id = project.get("project_id")
    title = project.get("title")
    domain_code = project.get("domain_code")
    if (
        not isinstance(project_id, str)
        or not re.fullmatch(r"P(?!000)\d{3}", project_id)
        or not isinstance(title, str)
        or not title.strip()
        or not isinstance(domain_code, str)
    ):
        raise _invalid("A project record lacks an approved identifier or title.")
    title = _source_text(title)
    domain_code = _source_text(domain_code)
    evidence_items = project.get("evidence_items")
    if not isinstance(evidence_items, list) or not evidence_items:
        raise _invalid("A project must retain its source evidence items.")
    evidence_records: list[Mapping[str, object]] = []
    for evidence in evidence_items:
        if not isinstance(evidence, Mapping):
            raise _invalid("A project contains a malformed evidence item.")
        evidence_records.append(evidence)
    training = title.casefold().startswith("internal ") and "training" in title.casefold()
    document_type = "TRAINING" if training else "PROJECT"
    start_month = _optional_value(project.get("start_month"))
    end_month = _optional_value(project.get("end_month"))
    duration = _optional_value(project.get("duration_months"))
    project_text = (
        f"Title: {title}; domain code: {domain_code}; "
        f"role code: {_source_value(project.get('role_code'), 'role_code')}; "
        f"start month: {start_month}; end month: {end_month}; "
        f"duration months: {duration}."
    )
    segments = [
        _SourceSegment(
            "Training record" if training else "Project record",
            project_text,
            ("FIELD:projects_json",),
        )
    ]
    evidence_ids: set[str] = set()
    for evidence in sorted(
        evidence_records, key=lambda item: str(item.get("evidence_id", ""))
    ):
        evidence_id = evidence.get("evidence_id")
        evidence_type = evidence.get("evidence_type")
        statement = evidence.get("statement")
        if (
            not isinstance(evidence_id, str)
            or not re.fullmatch(r"E(?!000)\d{3}", evidence_id)
            or evidence_id in evidence_ids
            or not isinstance(evidence_type, str)
            or not isinstance(statement, str)
            or not statement.strip()
        ):
            raise _invalid("A project contains an invalid or duplicate evidence item.")
        evidence_type = _source_text(evidence_type)
        statement = _source_text(statement)
        evidence_ids.add(evidence_id)
        locator = f"PROJECT:{project_id}/EVIDENCE:{evidence_id}"
        segments.append(
            _SourceSegment(
                evidence_type,
                statement,
                (locator,),
            )
        )
    return _SourceDocument(
        source_document_id=f"{document_type}:{employee_id}:{project_id}",
        employee_id=employee_id,
        document_type=document_type,
        project_id=project_id,
        domain_code=domain_code,
        row_hash=row_hash,
        segments=tuple(segments),
    )


def _evidence_index(
    profile: Mapping[str, object],
) -> dict[str, Mapping[str, object]]:
    projects = profile.get("projects_json")
    if not isinstance(projects, list):
        raise _invalid("Project records must be an array.")
    index: dict[str, Mapping[str, object]] = {}
    project_ids: set[str] = set()
    for project in projects:
        if not isinstance(project, Mapping):
            raise _invalid("A project record is malformed.")
        project_id = project.get("project_id")
        evidence_items = project.get("evidence_items")
        if (
            not isinstance(project_id, str)
            or not re.fullmatch(r"P(?!000)\d{3}", project_id)
            or project_id in project_ids
            or not isinstance(evidence_items, list)
        ):
            raise _invalid("Project identifiers or evidence arrays are invalid.")
        project_ids.add(project_id)
        for evidence in evidence_items:
            if not isinstance(evidence, Mapping):
                raise _invalid("A project contains a malformed evidence item.")
            evidence_id = evidence.get("evidence_id")
            if not isinstance(evidence_id, str):
                raise _invalid("An evidence item lacks an identifier.")
            locator = f"PROJECT:{project_id}/EVIDENCE:{evidence_id}"
            if locator in index:
                raise _invalid("Evidence locators must be unique within an employee.")
            index[locator] = evidence
    return index


def _validate_fact(
    field: str,
    code: str,
    fact: Mapping[str, object],
    evidence_index: Mapping[str, Mapping[str, object]],
) -> tuple[str, int | None, tuple[str, ...]]:
    status = fact.get("evidence_status")
    level = fact.get("level")
    refs = fact.get("evidence_refs")
    if (
        not isinstance(refs, list)
        or any(not isinstance(ref, str) for ref in refs)
        or len(set(refs)) != len(refs)
    ):
        raise _invalid("Fact evidence references must be a string array.")
    if status == "UNKNOWN":
        if level is not None or refs:
            raise _invalid("UNKNOWN facts must have no level or evidence references.")
    elif status == "DOCUMENTED_ABSENT":
        if type(level) is not int or level != 0 or not refs:
            raise _invalid("Documented absence requires level 0 and source evidence.")
    elif status == "DOCUMENTED":
        if type(level) is not int or not 1 <= level <= 3 or not refs:
            raise _invalid("Documented facts require a level and source evidence.")
    else:
        raise _invalid("A fact has an unsupported evidence status.")

    resolved: list[str] = []
    for ref in refs:
        if not EVIDENCE_LOCATOR.fullmatch(ref) or ref not in evidence_index:
            raise _invalid("A fact evidence reference does not resolve in its employee.")
        evidence = evidence_index[ref]
        expected_type = _expected_evidence_type(field, code)
        if evidence.get("evidence_type") != expected_type:
            raise _invalid("A fact points to evidence of the wrong type.")
        resolved.append(ref)
    return str(status), level if isinstance(level, int) else None, tuple(resolved)


def _expected_evidence_type(field: str, code: str) -> str:
    if field == "skills_json":
        return "SKILL"
    if field == "domains_json":
        return "DOMAIN"
    if field == "competencies_json":
        expected = COMPETENCY_EVIDENCE_TYPES.get(code)
        if expected is not None:
            return expected
    raise _invalid("A fact code is not part of the approved source contract.")


def _source_value(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _invalid(f"{field} must be a non-empty source string.")
    return _source_text(value)


def _optional_value(value: object) -> str:
    if value is None:
        return "not recorded"
    if not isinstance(value, (str, int)) or isinstance(value, bool):
        raise _invalid("Optional project fields must be strings, integers, or null.")
    return str(value)


def _optional_text(value: object) -> str:
    if value is None:
        return "not recorded (null)."
    if not isinstance(value, str):
        raise _invalid("Optional profile text must be a string or null.")
    if not value.strip():
        return "not recorded (empty)."
    return _source_text(value)


def _source_text(value: str) -> str:
    if unicodedata.normalize("NFC", value) != value:
        raise _invalid("Source text must use the approved NFC normalization.")
    return value


def _append_chunks(
    source_document: _SourceDocument,
    dataset_version: str,
    tokenizer: OffsetTokenizer,
    config: DocumentBuilderConfig,
    documents: list[Document],
    inventory: list[ChunkSource],
    chunk_ids: set[str],
) -> None:
    header = (
        f"ResourceIQ | employee={source_document.employee_id} | "
        f"type={source_document.document_type} | project={source_document.project_id} | "
        f"domain={source_document.domain_code} | "
        f"dataset={dataset_version} | index={config.index_version}"
    )
    part = 0
    for segment in source_document.segments:
        if not segment.text:
            continue
        source_label = ",".join(segment.source_locator)
        prefix = f"Source {source_label}; {segment.label}: "
        fixed_tokens = _token_count(tokenizer, f"{header}\n{prefix}")
        source_ids, offsets = _tokenize_with_offsets(tokenizer, segment.text)
        if not source_ids:
            continue
        full_content = f"{header}\n{prefix}{segment.text}"
        full_token_count = _token_count(tokenizer, full_content)
        if full_token_count <= config.target_max_tokens:
            _append_one_chunk(
                source_document,
                segment,
                dataset_version,
                config,
                tokenizer,
                header,
                prefix,
                segment.text,
                0,
                len(segment.text),
                0,
                len(source_ids),
                0,
                full_token_count,
                part,
                documents,
                inventory,
                chunk_ids,
            )
            part += 1
            continue

        capacity = config.target_max_tokens - fixed_tokens
        if capacity <= config.overlap_tokens:
            raise _invalid("Document headers leave no safe capacity for source text.")
        sentence_ends = _sentence_boundary_indices(segment.text, offsets)
        minimum_body_tokens = max(1, config.target_min_tokens - fixed_tokens)
        start = 0
        while start < len(source_ids):
            end = min(start + capacity, len(source_ids))
            while end > start:
                char_start = 0 if start == 0 else offsets[start][0]
                char_end = (
                    len(segment.text)
                    if end == len(source_ids)
                    else offsets[end - 1][1]
                )
                source_slice = segment.text[char_start:char_end]
                content = f"{header}\n{prefix}{source_slice}"
                token_count = _token_count(tokenizer, content)
                if token_count <= config.target_max_tokens:
                    break
                end -= 1
            if end <= start:
                raise _invalid("A source token cannot fit within the approved chunk limit.")
            if end < len(source_ids):
                sentence_end = max(
                    (
                        boundary
                        for boundary in sentence_ends
                        if start + minimum_body_tokens <= boundary <= end
                    ),
                    default=None,
                )
                if sentence_end is not None:
                    end = sentence_end
                    char_start = 0 if start == 0 else offsets[start][0]
                    char_end = (
                        len(segment.text)
                        if end == len(source_ids)
                        else offsets[end - 1][1]
                    )
                    source_slice = segment.text[char_start:char_end]
                    content = f"{header}\n{prefix}{source_slice}"
                    token_count = _token_count(tokenizer, content)
            overlap = 0 if start == 0 else max(
                0, previous_end - start
            )
            if overlap > config.overlap_tokens:
                raise _invalid("Chunk overlap exceeds the approved 20-token maximum.")
            _append_one_chunk(
                source_document,
                segment,
                dataset_version,
                config,
                tokenizer,
                header,
                prefix,
                source_slice,
                char_start,
                char_end,
                start,
                end,
                overlap,
                token_count,
                part,
                documents,
                inventory,
                chunk_ids,
            )
            part += 1
            if end == len(source_ids):
                break
            previous_end = end
            start = max(start + 1, end - config.overlap_tokens)


def _sentence_boundary_indices(
    text: str,
    offsets: tuple[tuple[int, int], ...],
) -> frozenset[int]:
    boundaries: set[int] = set()
    for token_end, (_, char_end) in enumerate(offsets, start=1):
        prefix = text[:char_end].rstrip()
        if (
            prefix
            and prefix[-1] in ".!?"
            and (char_end == len(text) or text[char_end].isspace())
        ):
            boundaries.add(token_end)
    return frozenset(boundaries)


def _append_one_chunk(
    source_document: _SourceDocument,
    segment: _SourceSegment,
    dataset_version: str,
    config: DocumentBuilderConfig,
    tokenizer: OffsetTokenizer,
    header: str,
    prefix: str,
    text_slice: str,
    source_start: int,
    source_end: int,
    token_start: int,
    token_end: int,
    overlap: int,
    token_count: int,
    part: int,
    documents: list[Document],
    inventory: list[ChunkSource],
    chunk_ids: set[str],
) -> None:
    content = f"{header}\n{prefix}{text_slice}"
    measured_tokens = _token_count(tokenizer, content)
    if (
        measured_tokens != token_count
        or measured_tokens > config.max_sequence_length
        or measured_tokens > config.target_max_tokens
    ):
        raise _invalid("A generated chunk exceeds the measured tokenizer limit.")
    content_hash = _sha256(unicodedata.normalize("NFC", content).encode("utf-8"))
    locators = tuple(sorted(set(segment.source_locator)))
    chunk_id = _chunk_identifier(
        source_document,
        dataset_version,
        config,
        locators,
        part,
        content_hash,
    )
    if chunk_id in chunk_ids:
        raise _invalid("Duplicate chunk identifiers were generated.")
    chunk_ids.add(chunk_id)
    source_locator = json.dumps(
        locators, ensure_ascii=False, separators=(",", ":")
    )
    metadata: dict[str, object] = {
        "chunk_id": chunk_id,
        "employee_id": source_document.employee_id,
        "dataset_version": dataset_version,
        "source_table": SOURCE_TABLE,
        "document_type": source_document.document_type,
        "project_id": source_document.project_id,
        "domain_code": source_document.domain_code,
        "source_locator": source_locator,
        "chunk_part": part,
        "row_hash": source_document.row_hash,
        "content_hash": content_hash,
        "document_schema_version": config.document_schema_version,
        "index_version": config.index_version,
    }
    if not all(
        isinstance(value, str) or (type(value) is int)
        for value in metadata.values()
    ):
        raise _invalid("Document metadata must contain only scalar string/integer values.")
    documents.append(Document(id=chunk_id, page_content=content, metadata=metadata))
    inventory.append(
        ChunkSource(
            chunk_id=chunk_id,
            source_document_id=source_document.source_document_id,
            employee_id=source_document.employee_id,
            document_type=source_document.document_type,
            project_id=source_document.project_id,
            source_locator=locators,
            source_start=source_start,
            source_end=source_end,
            source_token_start=token_start,
            source_token_end=token_end,
            overlap_tokens=overlap,
            token_count=measured_tokens,
            row_hash=source_document.row_hash,
            content_hash=content_hash,
        )
    )


def _chunk_identifier(
    source_document: _SourceDocument,
    dataset_version: str,
    config: DocumentBuilderConfig,
    locators: tuple[str, ...],
    part: int,
    content_hash: str,
) -> str:
    identity = {
        "dataset_version": dataset_version,
        "employee_id": source_document.employee_id,
        "document_type": source_document.document_type,
        "project_id": source_document.project_id,
        "source_document_id": source_document.source_document_id,
        "source_locator": locators,
        "chunk_part": part,
        "row_hash": source_document.row_hash,
        "content_hash": content_hash,
        "document_schema_version": config.document_schema_version,
        "index_version": config.index_version,
    }
    return _sha256(_canonical_json(identity).encode("utf-8"))


def _tokenize_with_offsets(
    tokenizer: OffsetTokenizer,
    text: str,
) -> tuple[tuple[int, ...], tuple[tuple[int, int], ...]]:
    try:
        encoded = tokenizer(
            text,
            add_special_tokens=False,
            return_offsets_mapping=True,
        )
        input_ids = encoded.get("input_ids")
        raw_offsets = encoded.get("offset_mapping")
    except (TypeError, ValueError, NotImplementedError):
        raise _invalid("The approved tokenizer could not return source offsets.") from None
    if (
        not isinstance(input_ids, Sequence)
        or isinstance(input_ids, (str, bytes))
        or not isinstance(raw_offsets, Sequence)
        or isinstance(raw_offsets, (str, bytes))
        or len(input_ids) != len(raw_offsets)
    ):
        raise _invalid("The approved tokenizer returned malformed offset data.")
    token_ids: list[int] = []
    offsets: list[tuple[int, int]] = []
    for token_id, item in zip(input_ids, raw_offsets):
        if (
            not isinstance(token_id, int)
            or not isinstance(item, Sequence)
            or len(item) != 2
            or type(item[0]) is not int
            or type(item[1]) is not int
            or item[0] < 0
            or item[1] < item[0]
            or item[1] > len(text)
        ):
            raise _invalid("The approved tokenizer returned invalid source offsets.")
        if item[1] > item[0]:
            token_ids.append(token_id)
            offsets.append((item[0], item[1]))
    return tuple(token_ids), tuple(offsets)


def _token_count(tokenizer: OffsetTokenizer, text: str) -> int:
    try:
        tokens = tokenizer.encode(text, add_special_tokens=True)
    except (TypeError, ValueError):
        raise _invalid("The approved tokenizer could not measure a document chunk.") from None
    if not isinstance(tokens, Sequence) or isinstance(tokens, (str, bytes)):
        raise _invalid("The approved tokenizer returned an invalid token sequence.")
    return len(tokens)


def _invalid(message: str) -> DocumentBuildError:
    return DocumentBuildError(message)


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()
