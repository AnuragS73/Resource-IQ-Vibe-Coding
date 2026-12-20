"""Offline tests for deterministic, source-traceable document construction."""

from __future__ import annotations

import copy
import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest
from transformers import AutoTokenizer

from resourceiq.data import document_builder
from resourceiq.data.document_builder import (
    APPROVED_MODEL_ID,
    DocumentBuilderConfig,
    DocumentBuildError,
    build_documents,
)
from resourceiq.data.sql_retrieval import PROFILE_FIELDS
from resourceiq.settings import ResourceIQSettings

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "synthetic"
sys.path.insert(0, str(ROOT / "scripts"))
import generate_synthetic_data as generator
import load_employee_data as fixture_loader


@pytest.fixture(scope="module")
def snapshot() -> tuple[list[dict[str, object]], dict[str, object]]:
    profiles, manifest = fixture_loader.read_fixture(DATA_DIR)
    return profiles, manifest


@pytest.fixture(scope="module")
def tokenizer_and_config() -> tuple[object, DocumentBuilderConfig]:
    settings = ResourceIQSettings()
    if settings.hf_embedding_model_id != APPROVED_MODEL_ID:
        pytest.fail("The configured embedding model differs from the approved model.")
    if not settings.hf_embedding_revision:
        pytest.fail("The immutable local embedding revision is not configured.")
    tokenizer = AutoTokenizer.from_pretrained(
        settings.hf_embedding_model_id,
        revision=settings.hf_embedding_revision,
        local_files_only=True,
        use_fast=True,
    )
    config = DocumentBuilderConfig(
        model_id=settings.hf_embedding_model_id,
        model_revision=settings.hf_embedding_revision,
        max_sequence_length=256,
    )
    return tokenizer, config


@pytest.fixture(scope="module")
def built_snapshot(snapshot, tokenizer_and_config):
    profiles, manifest = snapshot
    tokenizer, config = tokenizer_and_config
    return build_documents(profiles, manifest, tokenizer, config)


def _rehashed_snapshot(profiles: list[dict[str, object]]):
    return profiles, generator.manifest(profiles)


def test_full_snapshot_maps_deterministically(snapshot, tokenizer_and_config):
    profiles, manifest = snapshot
    tokenizer, config = tokenizer_and_config
    first = build_documents(profiles, manifest, tokenizer, config)
    second = build_documents(profiles, manifest, tokenizer, config)

    assert first.source_employee_count == 100
    assert first.snapshot_sha256 == manifest["snapshot_sha256"]
    assert first.profile_document_count == 100
    assert (
        first.project_document_count + first.training_document_count
        == sum(len(profile["projects_json"]) for profile in profiles)
        == 177
    )
    assert first.training_document_count == sum(
        1
        for profile in profiles
        for project in profile["projects_json"]
        if project["title"].casefold().startswith("internal ")
        and "training" in project["title"].casefold()
    )
    assert first.source_document_count == 277
    assert first.inventory_sha256 == second.inventory_sha256
    assert [
        (document.id, document.page_content, document.metadata)
        for document in first.documents
    ] == [
        (document.id, document.page_content, document.metadata)
        for document in second.documents
    ]
    assert first.duplicate_chunk_count == 0
    assert len(first.documents) == len(first.inventory)


def test_chunk_metadata_is_scalar_and_token_limits_include_special_tokens(
    snapshot, tokenizer_and_config, built_snapshot
):
    _, manifest = snapshot
    tokenizer, config = tokenizer_and_config
    expected_metadata = {
        "chunk_id",
        "employee_id",
        "dataset_version",
        "source_table",
        "document_type",
        "project_id",
        "domain_code",
        "source_locator",
        "chunk_part",
        "row_hash",
        "content_hash",
        "document_schema_version",
        "index_version",
    }

    for document, source in zip(
        built_snapshot.documents, built_snapshot.inventory
    ):
        assert expected_metadata <= document.metadata.keys()
        assert all(type(value) in (str, int) for value in document.metadata.values())
        assert document.metadata["document_type"] in {"PROFILE", "PROJECT", "TRAINING"}
        assert document.metadata["chunk_id"] == document.id == source.chunk_id
        assert document.metadata["row_hash"] == manifest["row_hashes"][source.employee_id]
        assert document.metadata["content_hash"] == source.content_hash
        measured = len(tokenizer.encode(document.page_content, add_special_tokens=True))
        assert measured == source.token_count
        assert measured <= config.target_max_tokens
        assert measured <= config.max_sequence_length == 256


def test_every_locator_resolves_within_its_employee(snapshot, built_snapshot):
    profiles, _ = snapshot
    by_employee = {profile["employee_id"]: profile for profile in profiles}

    for source in built_snapshot.inventory:
        profile = by_employee[source.employee_id]
        source_employee = source.source_document_id.split(":")[1]
        assert source_employee == source.employee_id
        for locator in source.source_locator:
            if locator.startswith("FIELD:"):
                field = locator.removeprefix("FIELD:")
                assert field in PROFILE_FIELDS
                if field == "projects_json":
                    assert any(
                        project["project_id"] == source.project_id
                        for project in profile["projects_json"]
                    )
                continue
            match = re.fullmatch(
                r"PROJECT:(P(?!000)\d{3})/EVIDENCE:(E(?!000)\d{3})",
                locator,
            )
            assert match is not None
            project_id, evidence_id = match.groups()
            assert source.document_type == "PROFILE" or project_id == source.project_id
            assert any(
                project["project_id"] == project_id
                and any(
                    evidence["evidence_id"] == evidence_id
                    for evidence in project["evidence_items"]
                )
                for project in profile["projects_json"]
            )


def test_unknown_evidence_is_not_manufactured(snapshot, built_snapshot):
    profiles, _ = snapshot
    unknown = next(
        (profile, fact)
        for profile in profiles
        for fact in profile["skills_json"]
        if fact["evidence_status"] == "UNKNOWN"
    )
    profile, fact = unknown
    chunks = [
        (document, source)
        for document, source in zip(
            built_snapshot.documents, built_snapshot.inventory
        )
        if source.employee_id == profile["employee_id"]
        and source.document_type == "PROFILE"
        and f"Skill {fact['skill_code']}" in document.page_content
    ]
    assert len(chunks) == 1
    document, source = chunks[0]
    assert f"status=UNKNOWN; level=not recorded." in document.page_content
    assert source.source_locator == ("FIELD:skills_json",)
    assert "evidence_refs" not in document.page_content


def test_empty_and_unicode_source_text_are_safe(snapshot, tokenizer_and_config):
    profiles = copy.deepcopy(snapshot[0])
    profiles[0]["professional_summary"] = ""
    profiles[1]["professional_summary"] = "Café 東京 — résumé"
    profiles, manifest = _rehashed_snapshot(profiles)
    tokenizer, config = tokenizer_and_config
    result = build_documents(profiles, manifest, tokenizer, config)

    profile_content: dict[str, list[str]] = defaultdict(list)
    for document, source in zip(result.documents, result.inventory):
        if source.document_type == "PROFILE":
            profile_content[source.employee_id].append(document.page_content)
    assert any("not recorded (empty)." in text for text in profile_content["EMP001"])
    assert any("Café 東京 — résumé" in text for text in profile_content["EMP002"])


def test_long_evidence_splits_at_sentence_boundaries_with_offsets(
    snapshot, tokenizer_and_config
):
    profiles = copy.deepcopy(snapshot[0])
    statement = (
        "The synthetic workstream validated the Café 東京 evidence locator "
        "and preserved the project boundary. "
    ) * 14
    assert len(statement) <= 1500
    profile = profiles[0]
    project = profile["projects_json"][0]
    evidence = project["evidence_items"][0]
    evidence["statement"] = statement
    locator = (
        f"PROJECT:{project['project_id']}/EVIDENCE:{evidence['evidence_id']}"
    )
    profiles, manifest = _rehashed_snapshot(profiles)
    tokenizer, config = tokenizer_and_config
    result = build_documents(profiles, manifest, tokenizer, config)
    chunks = sorted(
        (
            (document, source)
            for document, source in zip(result.documents, result.inventory)
            if source.employee_id == profile["employee_id"]
            and source.project_id == project["project_id"]
            and source.source_locator == (locator,)
        ),
        key=lambda item: item[1].source_token_start,
    )

    assert len(chunks) > 1
    assert chunks[0][1].source_token_start == 0
    assert chunks[0][1].source_start == 0
    assert chunks[0][1].source_end > 0
    assert statement[: chunks[0][1].source_end].rstrip().endswith(".")
    assert chunks[-1][1].source_end == len(statement)
    previous = None
    for document, source in chunks:
        assert document.page_content.endswith(
            statement[source.source_start : source.source_end]
        )
        assert source.token_count <= config.target_max_tokens
        assert source.overlap_tokens <= config.overlap_tokens
        if previous is not None:
            assert source.source_token_start < previous.source_token_end
            assert (
                previous.source_token_end - source.source_token_start
                == source.overlap_tokens
            )
        previous = source


def test_manifest_mismatch_and_unresolvable_references_fail(
    snapshot, tokenizer_and_config
):
    profiles, manifest = snapshot
    tokenizer, config = tokenizer_and_config
    changed = copy.deepcopy(profiles)
    changed[0]["employee_name"] = "Changed synthetic name"
    with pytest.raises(DocumentBuildError, match="approved row hash"):
        build_documents(changed, manifest, tokenizer, config)

    changed = copy.deepcopy(profiles)
    changed[0]["skills_json"][0]["evidence_refs"] = [
        "PROJECT:P999/EVIDENCE:E999"
    ]
    changed, changed_manifest = _rehashed_snapshot(changed)
    with pytest.raises(DocumentBuildError, match="does not resolve"):
        build_documents(changed, changed_manifest, tokenizer, config)


def test_null_optional_source_is_explicitly_not_recorded(
    snapshot, tokenizer_and_config
):
    profiles = copy.deepcopy(snapshot[0])
    profiles[0]["professional_summary"] = None
    profiles, manifest = _rehashed_snapshot(profiles)
    tokenizer, config = tokenizer_and_config
    result = build_documents(profiles, manifest, tokenizer, config)
    profile_content = [
        document.page_content
        for document, source in zip(result.documents, result.inventory)
        if source.employee_id == "EMP001" and source.document_type == "PROFILE"
    ]
    assert any("not recorded (null)." in text for text in profile_content)


def test_duplicate_chunk_identifiers_are_rejected(
    snapshot, tokenizer_and_config, monkeypatch
):
    profiles, manifest = snapshot
    tokenizer, config = tokenizer_and_config
    monkeypatch.setattr(
        document_builder, "_chunk_identifier", lambda *_: "duplicate"
    )
    with pytest.raises(DocumentBuildError, match="Duplicate chunk identifiers"):
        build_documents(profiles, manifest, tokenizer, config)


def test_invalid_chunk_configuration_is_rejected():
    with pytest.raises(DocumentBuildError):
        DocumentBuilderConfig(
            model_id=APPROVED_MODEL_ID,
            model_revision="1" * 40,
            target_min_tokens=149,
        )
