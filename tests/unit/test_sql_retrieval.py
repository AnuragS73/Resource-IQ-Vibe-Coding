from __future__ import annotations

import json
from contextlib import contextmanager, nullcontext
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlalchemy.exc import OperationalError

from resourceiq.data.sql_retrieval import (
    FilterCriterion,
    MatchMode,
    RetrievalRequest,
    RetrievalStatus,
    SQLRetrievalService,
    _query_timeout_listener,
    create_sql_engine,
)
from resourceiq.errors import (
    DatasetConsistencyError,
    ErrorCode,
    InvalidFilterError,
    RetrievalConfigurationError,
    RetrievalConnectionError,
    RetrievalQueryError,
    UnsupportedFilterError,
)
from resourceiq.settings import ResourceIQSettings

ROOT = Path(__file__).resolve().parents[2]
PROFILE_PATH = ROOT / "data" / "synthetic" / "employees.json"
MANIFEST_PATH = ROOT / "data" / "synthetic" / "manifest.json"
TAXONOMY_PATH = ROOT / "config" / "skill_taxonomy.json"

with PROFILE_PATH.open(encoding="utf-8") as file:
    PROFILES = json.load(file)
PROFILE_BY_ID = {profile["employee_id"]: profile for profile in PROFILES}
with MANIFEST_PATH.open(encoding="utf-8") as file:
    MANIFEST = json.load(file)


def settings(**overrides: object) -> ResourceIQSettings:
    values: dict[str, object] = {
        "_env_file": None,
        "db_server": r"local-sql\SQLEXPRESS01",
        "db_name": "ResourceIQ_DB",
        "db_schema": "dbo",
        "db_auth_mode": "WINDOWS",
        "db_encrypt": True,
        "db_trust_server_certificate": False,
        "sql_timeout_seconds": 7,
    }
    values.update(overrides)
    return ResourceIQSettings(**values)


class FakeResult:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self._rows = rows

    def mappings(self) -> FakeResult:
        return self

    def all(self) -> list[dict[str, object]]:
        return self._rows


class FakeConnection:
    def __init__(self, result_rows: list[dict[str, object]]) -> None:
        self.result_rows = result_rows
        self.calls: list[tuple[str, dict[str, object]]] = []
        self.fail_search = False

    def execute(self, statement, parameters=None) -> FakeResult:
        sql = str(statement)
        params = dict(parameters or {})
        self.calls.append((sql, params))
        if "FROM dbo.emp_normalized ORDER BY [employee_id]" in sql:
            return FakeResult(PROFILES)
        if "FROM dbo.emp_normalized AS p" in sql:
            if self.fail_search:
                raise OperationalError("SELECT", params, RuntimeError("private connection detail"))
            return FakeResult(self.result_rows)
        raise AssertionError("Unexpected SQL template")


class StubSQLRetrievalService(SQLRetrievalService):
    def __init__(self, result_rows: list[dict[str, object]]) -> None:
        super().__init__(
            settings(),
            manifest_path=MANIFEST_PATH,
            taxonomy_path=TAXONOMY_PATH,
            engine=object(),  # The test subclass supplies a fake connection.
        )
        self.fake_connection = FakeConnection(result_rows)

    @contextmanager
    def _transaction(self):
        yield self.fake_connection


def skill(code: str, minimum_level: int | None = None) -> FilterCriterion:
    return FilterCriterion("skill", "has", code, minimum_level)


def _fixture_skill_matches(criteria: list[tuple[str, int]], mode: MatchMode) -> list[str]:
    matches = []
    for profile in PROFILES:
        facts = {item["skill_code"]: item for item in profile["skills_json"]}
        flags = [
            facts.get(code, {}).get("evidence_status") == "DOCUMENTED"
            and facts.get(code, {}).get("level", 0) >= minimum
            for code, minimum in criteria
        ]
        if flags and (all(flags) if mode is MatchMode.ALL else any(flags)):
            matches.append(profile["employee_id"])
    return matches


@pytest.mark.unit
def test_engine_uses_windows_auth_encryption_tls_and_timeouts() -> None:
    engine = create_sql_engine(settings())
    try:
        connection_string = engine.url.query["odbc_connect"]
        assert engine.url.drivername == "mssql+pyodbc"
        assert "Trusted_Connection=yes" in connection_string
        assert "Encrypt=yes" in connection_string
        assert "TrustServerCertificate=no" in connection_string
        assert "Connection Timeout=7" in connection_string
        assert "PWD=" not in connection_string
        assert engine.dialect.name == "mssql"
    finally:
        engine.dispose()


@pytest.mark.unit
def test_sql_auth_uses_secret_only_in_private_odbc_url() -> None:
    configured = settings(
        db_auth_mode="SQL",
        db_user="synthetic_runtime",
        db_password="unit-secret",
    )
    engine = create_sql_engine(configured)
    try:
        connection_string = engine.url.query["odbc_connect"]
        assert "UID={synthetic_runtime}" in connection_string
        assert "PWD={unit-secret}" in connection_string
        assert "unit-secret" not in repr(configured)
    finally:
        engine.dispose()


@pytest.mark.unit
def test_engine_refuses_disabled_encryption() -> None:
    with pytest.raises(RetrievalConfigurationError):
        create_sql_engine(settings(db_encrypt=False))


@pytest.mark.unit
def test_engine_rejects_certificate_exception_for_remote_instance() -> None:
    with pytest.raises((ValueError, RetrievalConfigurationError)):
        create_sql_engine(
            settings(
                db_server=r"REMOTE-SQL\PRODUCTION",
                db_trust_server_certificate=True,
            )
        )


@pytest.mark.unit
def test_query_timeout_listener_sets_cursor_timeout() -> None:
    cursor = SimpleNamespace(timeout=0)

    _query_timeout_listener(9)(None, cursor, "SELECT 1", {}, None, False)

    assert cursor.timeout == 9


@pytest.mark.unit
def test_query_timeout_listener_tolerates_pyodbc_cursor_without_timeout() -> None:
    cursor = Mock(spec=[])

    _query_timeout_listener(9)(None, cursor, "SELECT 1", {}, None, False)


@pytest.mark.unit
def test_snapshot_validation_matches_all_fixture_rows_and_hashes() -> None:
    service = StubSQLRetrievalService([])

    service._validate_snapshot_profiles(PROFILES)

    assert MANIFEST["employee_count"] == 100


@pytest.mark.unit
@pytest.mark.parametrize(
    "mutate",
    [
        lambda profiles: profiles.pop(),
        lambda profiles: profiles.append(deepcopy(profiles[0])),
        lambda profiles: profiles[0].update(dataset_version="STALE"),
        lambda profiles: profiles[0].update(employee_name="Changed employee"),
    ],
)
def test_snapshot_validation_rejects_stale_or_duplicate_data(mutate) -> None:
    profiles = deepcopy(PROFILES)
    mutate(profiles)
    service = StubSQLRetrievalService([])

    with pytest.raises(DatasetConsistencyError):
        service._validate_snapshot_profiles(profiles)


@pytest.mark.unit
def test_mandatory_all_uses_core_skill_floors_and_independent_reference_ids() -> None:
    expected = MANIFEST["expected_filter_ids"]["F01"]
    service = StubSQLRetrievalService([PROFILE_BY_ID[employee_id] for employee_id in expected])
    request = RetrievalRequest(
        filters=(
            skill("SQL"),
            skill("Microsoft Fabric setup"),
            skill("GenAI knowledge"),
            skill("LLM application development"),
        )
    )

    result = service.search(request)

    assert list(result.employee_ids) == expected
    assert result.total_unique_matches == 8
    assert result.skill_match is MatchMode.ALL
    sql, parameters = service.fake_connection.calls[-1]
    assert sql.count("FROM OPENJSON(p.[skills_json])") == 4
    assert " AND " in sql
    levels_by_code = {
        parameters[f"skill_code_{index}"]: parameters[f"skill_level_{index}"]
        for index in range(4)
    }
    assert levels_by_code == {
        "FABRIC_SETUP": 2,
        "GENAI_KNOWLEDGE": 1,
        "LLM_APP_DELIVERY": 2,
        "SQL": 2,
    }


@pytest.mark.unit
def test_any_matching_is_explicit_and_uses_or_predicates() -> None:
    expected = _fixture_skill_matches(
        [("SQL", 2), ("PYTHON", 1)], MatchMode.ANY
    )
    service = StubSQLRetrievalService([PROFILE_BY_ID[employee_id] for employee_id in expected])

    result = service.search(
        RetrievalRequest(
            filters=(skill("SQL", 2), skill("Python development")),
            skill_match="ANY",
        )
    )

    assert list(result.employee_ids) == expected
    sql, _ = service.fake_connection.calls[-1]
    assert " OR " in sql


@pytest.mark.unit
def test_multiple_filters_are_bound_and_combined() -> None:
    expected = [
        profile["employee_id"]
        for profile in PROFILES
        if profile["current_role_code"] == "CONSULTANT"
        and profile["total_experience_months"] >= 120
    ]
    service = StubSQLRetrievalService([PROFILE_BY_ID[employee_id] for employee_id in expected])

    result = service.search(
        RetrievalRequest(
            filters=(
                FilterCriterion("designation", "eq", "Consultant"),
                FilterCriterion("total_experience_months", "gte", 120),
            )
        )
    )

    assert list(result.employee_ids) == expected
    sql, params = service.fake_connection.calls[-1]
    assert "p.[current_role_code] = :scalar_value_0" in sql
    assert "p.[total_experience_months] >= :scalar_value_1" in sql
    assert params == {
        "scalar_value_0": "CONSULTANT",
        "scalar_value_1": 120,
    }


@pytest.mark.unit
def test_project_filters_must_match_the_same_project() -> None:
    service = StubSQLRetrievalService([PROFILE_BY_ID["EMP001"]])
    service.search(
        RetrievalRequest(
            filters=(
                FilterCriterion("project_domain", "eq", "INSURANCE"),
                FilterCriterion("project_duration_months", "gte", 12),
            )
        )
    )

    sql, parameters = service.fake_connection.calls[-1]
    assert sql.count("FROM OPENJSON(p.[projects_json])") == 1
    assert "pr.domain_code = :project_value_0" in sql
    assert "pr.duration_months >= :project_value_1" in sql
    assert parameters == {"project_value_0": "INSURANCE", "project_value_1": 12}


@pytest.mark.unit
def test_aliases_preserve_fabric_setup_and_generic_fabric_distinction() -> None:
    service = StubSQLRetrievalService([])
    service.search(RetrievalRequest(filters=(skill("Microsoft Fabric familiarity"),)))

    sql, parameters = service.fake_connection.calls[-1]
    assert "skill_code_0" in parameters
    assert parameters["skill_code_0"] == "FABRIC_GENERAL"
    assert parameters["skill_level_0"] == 1
    assert "OPENJSON(p.[skills_json])" in sql


@pytest.mark.unit
def test_unsupported_availability_and_unknown_skill_are_explicit_errors() -> None:
    service = StubSQLRetrievalService([])

    with pytest.raises(UnsupportedFilterError):
        service.search(
            RetrievalRequest(
                filters=(FilterCriterion("available_capacity_pct", "gte", 50),)
            )
        )
    with pytest.raises(UnsupportedFilterError):
        service.search(RetrievalRequest(filters=(skill("generic AI experience"),)))
    assert service.fake_connection.calls == []


@pytest.mark.unit
def test_invalid_operators_values_and_empty_discovery_are_rejected() -> None:
    service = StubSQLRetrievalService([])

    with pytest.raises(InvalidFilterError):
        service.search(
            RetrievalRequest(
                filters=(FilterCriterion("employee_name", "contains", "Arjun"),)
            )
        )
    with pytest.raises(InvalidFilterError):
        service.search(
            RetrievalRequest(
                filters=(FilterCriterion("total_experience_months", "gte", True),)
            )
        )
    with pytest.raises(InvalidFilterError):
        service.search(RetrievalRequest())
    with pytest.raises(InvalidFilterError):
        service.search(
            RetrievalRequest(
                filters=(FilterCriterion("employee_name", "eq", "x"),),
                skill_match="ANY",
            )
        )
    assert service.fake_connection.calls == []


@pytest.mark.unit
def test_injection_text_is_bound_and_never_added_to_sql() -> None:
    injected = "x' OR 1=1; DROP TABLE dbo.emp_master;--"
    service = StubSQLRetrievalService([])

    result = service.search(
        RetrievalRequest(
            filters=(FilterCriterion("employee_name", "eq", injected),)
        )
    )

    sql, parameters = service.fake_connection.calls[-1]
    assert result.status is RetrievalStatus.EMPTY
    assert injected not in sql
    assert "DROP TABLE" not in sql.upper()
    assert parameters["scalar_value_0"] == injected
    assert sql.lstrip().upper().startswith("SELECT")


@pytest.mark.unit
def test_hydration_deduplicates_sorts_and_never_expands_scope() -> None:
    service = StubSQLRetrievalService(
        [PROFILE_BY_ID["EMP002"], PROFILE_BY_ID["EMP001"]]
    )

    result = service.hydrate(["EMP002", "emp001", "EMP002", "EMP999"])

    assert result.employee_ids == ("EMP001", "EMP002")
    assert result.missing_employee_ids == ("EMP999",)
    assert result.total_unique_matches == 2
    sql, params = service.fake_connection.calls[-1]
    assert "p.[employee_id] IN (__[POSTCOMPILE_scope_ids])" in sql
    assert params["scope_ids"] == ["EMP001", "EMP002", "EMP999"]


@pytest.mark.unit
def test_empty_hydration_does_not_open_a_connection() -> None:
    service = StubSQLRetrievalService([])

    result = service.hydrate([])

    assert result.status is RetrievalStatus.EMPTY
    assert result.employee_ids == ()
    assert service.fake_connection.calls == []


@pytest.mark.unit
def test_nonexistent_hydration_id_is_reported_without_other_profiles() -> None:
    service = StubSQLRetrievalService([])

    result = service.hydrate(["EMP999"])

    assert result.status is RetrievalStatus.EMPTY
    assert result.employee_ids == ()
    assert result.missing_employee_ids == ("EMP999",)


@pytest.mark.unit
def test_unknown_and_documented_absence_are_reported_separately() -> None:
    unknown_service = StubSQLRetrievalService([PROFILE_BY_ID["EMP012"]])
    unknown = unknown_service.search(
        RetrievalRequest(
            filters=(skill("SQL", 2), skill("GenAI knowledge", 1)),
            skill_match="ANY",
        )
    )
    profile = unknown.profiles[0]
    assert "skills_json:GENAI_KNOWLEDGE" in profile.missing_evidence
    assert "skills_json:GENAI_KNOWLEDGE" not in profile.documented_absences

    absent_service = StubSQLRetrievalService([PROFILE_BY_ID["EMP011"]])
    absent = absent_service.search(
        RetrievalRequest(
            filters=(skill("SQL", 2), skill("GenAI knowledge", 1)),
            skill_match="ANY",
        )
    )
    absent_profile = absent.profiles[0]
    assert "skills_json:SQL" in absent_profile.documented_absences
    assert "skills_json:SQL" not in absent_profile.missing_evidence


@pytest.mark.unit
def test_qualitative_criteria_are_marked_pending_for_downstream_rag() -> None:
    service = StubSQLRetrievalService(
        [PROFILE_BY_ID["EMP001"], PROFILE_BY_ID["EMP002"]]
    )

    result = service.search(
        RetrievalRequest(
            filters=(skill("SQL", 2),),
            qualitative_criteria=("Owned stakeholder trade-offs",),
        )
    )

    assert result.qualitative_verification_required == (
        "Owned stakeholder trade-offs",
    )


@pytest.mark.unit
def test_source_reference_fetch_resolves_only_requested_employee_and_locators() -> None:
    service = StubSQLRetrievalService(
        [PROFILE_BY_ID["EMP001"], PROFILE_BY_ID["EMP002"]]
    )

    result = service.fetch_source_references(
        ["EMP001", "EMP002"],
        ["PROJECT:P001/EVIDENCE:E001", "FIELD:employee_name"],
    )

    assert result.missing_employee_ids == ()
    assert result.employee_ids == ("EMP001", "EMP002")
    assert {
        source.source_record_reference for source in result.source_references
    } == {"PROJECT:P001/EVIDENCE:E001", "FIELD:employee_name"}
    project_source = next(
        source
        for source in result.source_references
        if source.source_record_reference == "PROJECT:P001/EVIDENCE:E001"
    )
    assert project_source.statement == "Built and validated SQL queries for the workstream."


@pytest.mark.unit
def test_malformed_source_locator_is_rejected() -> None:
    service = StubSQLRetrievalService([])

    with pytest.raises(InvalidFilterError):
        service.fetch_source_references(["EMP001"], ["PROJECT:P001; DROP TABLE"])


@pytest.mark.unit
def test_empty_search_result_is_distinct_from_database_failure() -> None:
    service = StubSQLRetrievalService([])

    result = service.search(
        RetrievalRequest(
            filters=(FilterCriterion("employee_id", "eq", "EMP999"),)
        )
    )

    assert result.status is RetrievalStatus.EMPTY
    assert result.total_unique_matches == 0


@pytest.mark.unit
def test_employee_id_in_filter_is_parameterized_and_deduplicated() -> None:
    service = StubSQLRetrievalService([PROFILE_BY_ID["EMP001"]])

    service.search(
        RetrievalRequest(
            filters=(FilterCriterion("employee_id", "in", ["EMP001", "EMP001"]),)
        )
    )

    sql, params = service.fake_connection.calls[-1]
    assert "p.[employee_id] IN (__[POSTCOMPILE_employee_id_0])" in sql
    assert params["employee_id_0"] == ["EMP001"]
    assert "EMP001" not in sql


@pytest.mark.unit
def test_connection_error_is_typed_sanitized_and_engine_is_disposed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    engine = Mock()
    engine.connect.side_effect = OperationalError(
        "SELECT", {}, RuntimeError("08001", "server=private;password=hidden")
    )
    service = SQLRetrievalService(
        settings(),
        manifest_path=MANIFEST_PATH,
        taxonomy_path=TAXONOMY_PATH,
        engine=engine,
    )

    with pytest.raises(RetrievalConnectionError) as error:
        service.validate_snapshot()

    assert error.value.code is ErrorCode.SQL_CONNECTION
    assert "SQLSTATE 08001" in str(error.value)
    assert "hidden" not in str(error.value)
    assert "private" not in str(error.value)
    assert any(
        getattr(record, "sqlstate", None) == "08001"
        for record in caplog.records
    )
    assert "hidden" not in caplog.text
    service.close()
    engine.dispose.assert_not_called()


@pytest.mark.unit
def test_injected_engine_connection_is_released_without_disposing_external_engine() -> None:
    connection = Mock()
    connection.execution_options.return_value = connection
    connection.begin.return_value = nullcontext()
    engine = Mock()
    engine.connect.return_value = connection
    service = SQLRetrievalService(
        settings(),
        manifest_path=MANIFEST_PATH,
        taxonomy_path=TAXONOMY_PATH,
        engine=engine,
    )

    with service._transaction():
        pass
    service.close()

    connection.close.assert_called_once()
    engine.dispose.assert_not_called()


@pytest.mark.unit
def test_service_disposes_its_owned_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = Mock()
    monkeypatch.setattr("resourceiq.data.sql_retrieval.create_sql_engine", lambda _settings: engine)
    service = SQLRetrievalService(
        settings(),
        manifest_path=MANIFEST_PATH,
        taxonomy_path=TAXONOMY_PATH,
    )

    service.close()

    engine.dispose.assert_called_once()


@pytest.mark.unit
def test_query_execution_error_is_typed_and_sanitized() -> None:
    service = StubSQLRetrievalService([])
    service.fake_connection.fail_search = True

    with pytest.raises(RetrievalQueryError) as error:
        service.search(
            RetrievalRequest(
                filters=(FilterCriterion("employee_name", "eq", "Arjun Sen"),)
            )
        )

    assert error.value.code is ErrorCode.SQL_QUERY
    assert "private connection detail" not in str(error.value)


@pytest.mark.unit
def test_empty_scope_does_not_execute_sql_or_expand_candidate_population() -> None:
    service = StubSQLRetrievalService([])

    result = service.search(
        RetrievalRequest(
            filters=(skill("SQL", 2),),
            scope_ids=(),
        )
    )

    assert result.status is RetrievalStatus.EMPTY
    assert result.employee_ids == ()
    assert service.fake_connection.calls == []


@pytest.mark.unit
def test_project_and_role_aliases_remain_allowlisted() -> None:
    service = StubSQLRetrievalService([])

    with pytest.raises(UnsupportedFilterError):
        service.search(
            RetrievalRequest(
                filters=(FilterCriterion("current_role_code", "eq", "unapproved-role"),)
            )
        )
