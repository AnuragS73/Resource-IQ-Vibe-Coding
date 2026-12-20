"""Live read-only SQL tests against the authorized synthetic database."""

import json

import pytest

from resourceiq.data.sql_retrieval import (
    FilterCriterion,
    MatchMode,
    RetrievalRequest,
    SQLRetrievalService,
)
from resourceiq.settings import REPOSITORY_ROOT, ResourceIQSettings


pytestmark = pytest.mark.integration

EXPECTED_CASES_PATH = (
    REPOSITORY_ROOT / "tests" / "fixtures" / "expected_cases.json"
)
MANIFEST_PATH = REPOSITORY_ROOT / "data" / "synthetic" / "manifest.json"


def _request(case_id: str) -> RetrievalRequest:
    core = (
        FilterCriterion("skill", "has", "SQL", 2),
        FilterCriterion("skill", "has", "Microsoft Fabric setup", 2),
        FilterCriterion("skill", "has", "GenAI knowledge", 1),
        FilterCriterion("skill", "has", "LLM application development", 2),
    )
    requests = {
        "F01": RetrievalRequest(filters=core),
        "F02": RetrievalRequest(filters=(core[0],)),
        "F03": RetrievalRequest(filters=(core[1],)),
        "F04": RetrievalRequest(filters=(core[2],)),
        "F05": RetrievalRequest(filters=(core[3],)),
        "F06": RetrievalRequest(
            filters=(core[0], core[1]), skill_match=MatchMode.ANY
        ),
        "F07": RetrievalRequest(filters=(core[0], core[1])),
        "F08": RetrievalRequest(filters=(core[0], core[2])),
        "F09": RetrievalRequest(
            filters=(*core, FilterCriterion("domain", "has", "INSURANCE", 3))
        ),
        "F10": RetrievalRequest(
            filters=core,
            scope_ids=tuple(f"EMP{i:03d}" for i in range(9, 101)),
        ),
    }
    return requests[case_id]


def test_reference_filters_match_exact_approved_ids_and_snapshot() -> None:
    with EXPECTED_CASES_PATH.open(encoding="utf-8") as file:
        expected_cases = json.load(file)
    with MANIFEST_PATH.open(encoding="utf-8") as file:
        manifest = json.load(file)

    settings = ResourceIQSettings()
    with SQLRetrievalService(settings) as service:
        employee_count, snapshot_sha256 = service.validate_snapshot()
        assert employee_count == 100
        assert snapshot_sha256 == manifest["snapshot_sha256"]

        for case_id in (f"F{i:02d}" for i in range(1, 11)):
            expected_ids = tuple(expected_cases[case_id])
            result = service.search(_request(case_id))

            assert result.employee_ids == expected_ids, case_id
            assert result.total_unique_matches == len(expected_ids), case_id
            assert len(set(result.employee_ids)) == len(result.employee_ids), case_id
