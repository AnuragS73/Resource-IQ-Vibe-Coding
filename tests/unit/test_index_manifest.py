"""Focused validation for versioned index manifests and fail-closed freshness."""

from __future__ import annotations

import copy
import hashlib
import json

import pytest

from resourceiq.data.document_builder import (
    EXPECTED_EMPLOYEE_IDS,
    ChunkSource,
    DocumentBuildResult,
    DocumentBuilderConfig,
)
from resourceiq.data.embeddings import EmbeddingConfig
from resourceiq.data.embeddings import EmbeddingAdapter, EmbeddingError
from resourceiq.settings import ResourceIQSettings
from resourceiq.data.vector_index import (
    IndexManifestError,
    StaleIndexError,
    activate_manifest,
    create_index_manifest,
    load_active_manifest,
    validate_index_manifest,
    validate_manifest_for_snapshot,
)


def _fixture() -> tuple[DocumentBuildResult, dict[str, str], EmbeddingConfig]:
    row_hashes = {
        employee_id: hashlib.sha256(employee_id.encode("ascii")).hexdigest()
        for employee_id in EXPECTED_EMPLOYEE_IDS
    }
    inventory = tuple(
        ChunkSource(
            chunk_id=hashlib.sha256(f"chunk-{employee_id}".encode()).hexdigest(),
            source_document_id=f"PROFILE:{employee_id}",
            employee_id=employee_id,
            document_type="PROFILE",
            project_id="PROFILE",
            source_locator=("FIELD:employee_name",),
            source_start=0,
            source_end=10,
            source_token_start=0,
            source_token_end=10,
            overlap_tokens=0,
            token_count=12,
            row_hash=row_hashes[employee_id],
            content_hash=hashlib.sha256(f"content-{employee_id}".encode()).hexdigest(),
        )
        for employee_id in EXPECTED_EMPLOYEE_IDS
    )
    config = EmbeddingConfig(
        model_id="sentence-transformers/all-MiniLM-L6-v2",
        revision="1" * 40,
        device="cpu",
        dimension=384,
        max_sequence_length=256,
        tokenizer_class="BertTokenizer",
        tokenizer_is_fast=True,
        tokenizer_do_lower_case=True,
        text_normalization="NFC",
        add_special_tokens=True,
        normalize_embeddings=True,
        precision="float32",
        metric="cosine",
        sentence_transformers_version="6.3.0",
        transformers_version="5.27.1",
    )
    index_version = DocumentBuilderConfig(
        model_id=config.model_id,
        model_revision=config.revision,
        max_sequence_length=config.max_sequence_length,
    ).index_version
    documents = DocumentBuildResult(
        documents=(),
        inventory=inventory,
        source_employee_count=100,
        profile_document_count=100,
        project_document_count=0,
        training_document_count=0,
        dataset_version="RESOURCEIQ-V1-SYN-001",
        snapshot_sha256="a" * 64,
        index_version=index_version,
    )
    return documents, row_hashes, config


def _manifest() -> tuple[dict[str, object], dict[str, str]]:
    documents, row_hashes, config = _fixture()
    manifest = create_index_manifest(
        dataset_version=documents.dataset_version,
        snapshot_sha256="a" * 64,
        row_hashes=row_hashes,
        documents=documents,
        embedding_config=config,
        collection_name="riq_stage_aaaaaaaaaaaa_af3b622a_12345678",
        probe_results=[
            {
                "employee_id": entry.employee_id,
                "query": "synthetic evidence",
                "source_ref": "FIELD:employee_name",
                "hit": True,
                "top_k_chunk_ids": [entry.chunk_id],
            }
            for entry in documents.inventory[:10]
        ],
    )
    return manifest, row_hashes


def test_manifest_round_trip_and_integrity_check(tmp_path):
    manifest, row_hashes = _manifest()
    validate_index_manifest(manifest)
    path = tmp_path / "active_manifest.json"

    activate_manifest(manifest, path)

    loaded = load_active_manifest(path)
    assert loaded == manifest
    validate_manifest_for_snapshot(
        loaded,
        dataset_version="RESOURCEIQ-V1-SYN-001",
        snapshot_sha256="a" * 64,
        row_hashes=row_hashes,
    )


def test_tampered_or_incomplete_manifest_is_not_activated(tmp_path):
    manifest, _ = _manifest()
    path = tmp_path / "active_manifest.json"
    path.write_text('{"previous":"active"}\n', encoding="utf-8")
    previous_contents = path.read_text(encoding="utf-8")
    altered = copy.deepcopy(manifest)
    altered["chunk_ids"] = altered["chunk_ids"][:-1]

    with pytest.raises(IndexManifestError, match="integrity check failed"):
        activate_manifest(altered, path)

    assert path.read_text(encoding="utf-8") == previous_contents


def test_changed_source_snapshot_is_marked_stale():
    manifest, row_hashes = _manifest()
    changed_row_hashes = dict(row_hashes)
    changed_row_hashes["EMP001"] = "b" * 64

    with pytest.raises(StaleIndexError, match="does not match"):
        validate_manifest_for_snapshot(
            manifest,
            dataset_version="RESOURCEIQ-V1-SYN-001",
            snapshot_sha256="c" * 64,
            row_hashes=changed_row_hashes,
        )


def test_manifest_records_no_credentials():
    manifest, _ = _manifest()
    serialized = json.dumps(manifest, sort_keys=True).casefold()

    for forbidden in ('"password"', '"api_key"', '"hf_token"', '"connection_string"'):
        assert forbidden not in serialized


def test_manifest_requires_exact_employee_and_chunk_membership():
    manifest, _ = _manifest()
    altered = copy.deepcopy(manifest)
    altered["employee_ids"] = altered["employee_ids"][:-1]
    payload = {
        key: value for key, value in altered.items() if key != "manifest_sha256"
    }
    altered["manifest_sha256"] = hashlib.sha256(
        json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()

    with pytest.raises(IndexManifestError, match="employee membership"):
        validate_index_manifest(altered)


class _FakeTokenizer:
    is_fast = True
    model_max_length = 512
    do_lower_case = True

    def encode(
        self,
        text: str,
        *,
        add_special_tokens: bool = True,
        truncation: bool = False,
    ) -> list[int]:
        assert truncation is False
        token_count = 260 if text == "oversized" else 3
        return [1] * (token_count + (2 if add_special_tokens else 0))


class _FakeMatrix:
    shape = (1, 384)

    def __init__(self, vector: list[float]) -> None:
        self._vector = vector

    def tolist(self) -> list[list[float]]:
        return [self._vector]


class _FakeEncoder:
    tokenizer = _FakeTokenizer()
    max_seq_length = 256

    def __init__(self, vector: list[float] | None = None) -> None:
        self.vector = vector or [1.0] + [0.0] * 383
        self.encode_calls: list[dict[str, object]] = []

    def get_embedding_dimension(self) -> int:
        return 384

    def encode(
        self,
        inputs,
        *,
        batch_size,
        convert_to_numpy,
        normalize_embeddings,
        precision,
        show_progress_bar,
    ) -> _FakeMatrix:
        self.encode_calls.append(
            {
                "inputs": list(inputs),
                "batch_size": batch_size,
                "convert_to_numpy": convert_to_numpy,
                "normalize_embeddings": normalize_embeddings,
                "precision": precision,
                "show_progress_bar": show_progress_bar,
            }
        )
        return _FakeMatrix(self.vector)


def _embedding_settings() -> ResourceIQSettings:
    return ResourceIQSettings(
        _env_file=None,
        hf_embedding_model_id="sentence-transformers/all-MiniLM-L6-v2",
        hf_embedding_revision="1" * 40,
    )


def test_embedding_adapter_uses_one_normalized_configuration_for_text():
    encoder = _FakeEncoder()
    adapter = EmbeddingAdapter(_embedding_settings(), encoder=encoder)

    vectors = adapter.embed_texts(["Café evidence"])

    assert len(vectors) == 1
    assert len(vectors[0]) == 384
    assert encoder.encode_calls[0]["inputs"] == ["Café evidence"]
    assert encoder.encode_calls[0]["normalize_embeddings"] is True
    assert encoder.encode_calls[0]["precision"] == "float32"
    assert encoder.encode_calls[0]["show_progress_bar"] is False
    assert adapter.config.metric == "cosine"


def test_embedding_adapter_rejects_truncation_and_invalid_norms():
    encoder = _FakeEncoder()
    adapter = EmbeddingAdapter(_embedding_settings(), encoder=encoder)

    with pytest.raises(EmbeddingError, match="truncation is disabled"):
        adapter.embed_texts(["oversized"])
    assert not encoder.encode_calls

    unnormalized = EmbeddingAdapter(
        _embedding_settings(),
        encoder=_FakeEncoder([2.0] + [0.0] * 383),
    )
    with pytest.raises(EmbeddingError, match="non-normalized"):
        unnormalized.embed_texts(["valid short query"])
