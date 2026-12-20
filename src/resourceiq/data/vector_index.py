"""Versioned local Chroma index construction and manifest activation."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

import chromadb
from langchain_core.documents import Document

from resourceiq.data.document_builder import (
    EXPECTED_EMPLOYEE_IDS,
    ChunkSource,
    DocumentBuildResult,
    DocumentBuilderConfig,
)
from resourceiq.data.embeddings import (
    APPROVED_MODEL_ID,
    EXPECTED_DIMENSION,
    MAX_SEQUENCE_LENGTH,
    NORMALIZATION_TOLERANCE,
    EmbeddingConfig,
)

MANIFEST_SCHEMA_VERSION = "resourceiq-index-manifest-v1"
CHROMA_BATCH_SIZE = 64
PROBE_TOP_K = 5
MINIMUM_PROBE_RECALL = 0.9
SHA256_PATTERN = re.compile(r"[0-9a-f]{64}\Z")
COLLECTION_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{1,61}[A-Za-z0-9]\Z")


class IndexBuildError(RuntimeError):
    """A local vector index could not be reconciled or activated."""


class IndexManifestError(ValueError):
    """An index manifest is invalid or has been altered."""


class StaleIndexError(IndexManifestError):
    """The active vector index does not match the current source snapshot."""


class EmbeddingProvider(Protocol):
    config: EmbeddingConfig

    def embed_texts(
        self, texts: Sequence[str]
    ) -> tuple[tuple[float, ...], ...]: ...


def build_and_activate_index(
    documents: DocumentBuildResult,
    snapshot_manifest: Mapping[str, object],
    embedder: EmbeddingProvider,
    persist_dir: Path,
    manifest_path: Path,
    retrieval_probes: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """Build a staged collection, reconcile it, then atomically activate its manifest."""
    dataset_version, snapshot_sha256, row_hashes = _validate_build_inputs(
        documents, snapshot_manifest, embedder.config
    )
    collection_name = _collection_name(
        snapshot_sha256,
        documents.index_version,
    )
    persist_dir.mkdir(parents=True, exist_ok=True)
    collection_metadata = {
        "hnsw:space": "cosine",
        "dataset_version": dataset_version,
        "index_version": documents.index_version,
        "snapshot_sha256": snapshot_sha256,
        "embedding_model_id": embedder.config.model_id,
        "embedding_revision": embedder.config.revision,
        "embedding_dimension": EXPECTED_DIMENSION,
        "normalize_embeddings": 1,
    }
    client = chromadb.PersistentClient(path=str(persist_dir))
    collection = client.create_collection(
        name=collection_name,
        metadata=collection_metadata,
        embedding_function=None,
    )

    document_by_id = {
        _document_id(document): document for document in documents.documents
    }
    for start in range(0, len(documents.documents), CHROMA_BATCH_SIZE):
        batch = documents.documents[start : start + CHROMA_BATCH_SIZE]
        vectors = embedder.embed_texts(
            [document.page_content for document in batch]
        )
        collection.add(
            ids=[_document_id(document) for document in batch],
            documents=[document.page_content for document in batch],
            embeddings=[list(vector) for vector in vectors],
            metadatas=[dict(document.metadata) for document in batch],
        )

    _reconcile_collection(
        collection,
        documents,
        document_by_id,
        row_hashes,
        collection_metadata,
    )
    probe_results = _run_retrieval_probes(
        collection,
        retrieval_probes,
        embedder,
        dataset_version,
        documents.index_version,
    )
    hits = sum(result["hit"] is True for result in probe_results)
    recall_at_5 = hits / len(probe_results)
    if recall_at_5 < MINIMUM_PROBE_RECALL:
        failed = [
            str(result["employee_id"])
            for result in probe_results
            if result["hit"] is not True
        ]
        raise IndexBuildError(
            f"Approved retrieval probes achieved {hits}/{len(probe_results)} "
            f"hits at k<=5; minimum is 90%. Failed employee scopes: {', '.join(failed)}."
        )

    manifest = create_index_manifest(
        dataset_version=dataset_version,
        snapshot_sha256=snapshot_sha256,
        row_hashes=row_hashes,
        documents=documents,
        embedding_config=embedder.config,
        collection_name=collection_name,
        probe_results=probe_results,
    )
    activate_manifest(manifest, manifest_path)
    return manifest


def create_index_manifest(
    *,
    dataset_version: str,
    snapshot_sha256: str,
    row_hashes: Mapping[str, object],
    documents: DocumentBuildResult,
    embedding_config: EmbeddingConfig,
    collection_name: str,
    probe_results: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """Create and validate a self-checking, JSON-safe active-index manifest."""
    if not probe_results:
        raise IndexManifestError("Approved retrieval probe results are required.")
    payload: dict[str, object] = {
        "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_version": dataset_version,
        "snapshot_sha256": snapshot_sha256,
        "index_version": documents.index_version,
        "collection_name": collection_name,
        "employee_count": documents.source_employee_count,
        "employee_ids": list(EXPECTED_EMPLOYEE_IDS),
        "row_hashes": dict(sorted(row_hashes.items())),
        "chunk_count": len(documents.inventory),
        "chunk_ids": sorted(entry.chunk_id for entry in documents.inventory),
        "chunk_inventory": [
            _chunk_source_dict(entry)
            for entry in documents.inventory
        ],
        "inventory_sha256": documents.inventory_sha256,
        "embedding_config": embedding_config.to_dict(),
        "distance_metric": "cosine",
        "probe_top_k": PROBE_TOP_K,
        "probe_results": [dict(result) for result in probe_results],
        "probe_hits": sum(result.get("hit") is True for result in probe_results),
        "probe_recall_at_5": sum(
            result.get("hit") is True for result in probe_results
        )
        / len(probe_results),
    }
    canonical = _canonical_json(payload)
    manifest = json.loads(canonical)
    if not isinstance(manifest, dict):
        raise IndexManifestError("The generated index manifest is malformed.")
    manifest["manifest_sha256"] = _sha256(canonical.encode("utf-8"))
    validate_index_manifest(manifest)
    return manifest


def validate_index_manifest(manifest: Mapping[str, object]) -> None:
    """Validate manifest integrity, source membership, and embedding contract."""
    if not isinstance(manifest, Mapping):
        raise IndexManifestError("The active index manifest must be an object.")
    claimed_hash = manifest.get("manifest_sha256")
    if not isinstance(claimed_hash, str) or not SHA256_PATTERN.fullmatch(claimed_hash):
        raise IndexManifestError("The index manifest has no valid integrity hash.")
    payload = {key: value for key, value in manifest.items() if key != "manifest_sha256"}
    if _sha256(_canonical_json(payload).encode("utf-8")) != claimed_hash:
        raise IndexManifestError("The index manifest integrity check failed.")

    dataset_version = manifest.get("dataset_version")
    snapshot_sha256 = manifest.get("snapshot_sha256")
    index_version = manifest.get("index_version")
    collection_name = manifest.get("collection_name")
    if (
        manifest.get("manifest_schema_version") != MANIFEST_SCHEMA_VERSION
        or not isinstance(dataset_version, str)
        or not dataset_version
        or not isinstance(snapshot_sha256, str)
        or not SHA256_PATTERN.fullmatch(snapshot_sha256)
        or not isinstance(index_version, str)
        or not index_version
        or not isinstance(collection_name, str)
        or not COLLECTION_PATTERN.fullmatch(collection_name)
    ):
        raise IndexManifestError("The index manifest version or identity is invalid.")

    employee_ids = manifest.get("employee_ids")
    row_hashes = manifest.get("row_hashes")
    if (
        employee_ids != list(EXPECTED_EMPLOYEE_IDS)
        or not isinstance(row_hashes, Mapping)
        or set(row_hashes) != set(EXPECTED_EMPLOYEE_IDS)
        or manifest.get("employee_count") != len(EXPECTED_EMPLOYEE_IDS)
    ):
        raise IndexManifestError("The manifest employee membership is incomplete.")
    if any(
        not isinstance(row_hashes[employee_id], str)
        or not SHA256_PATTERN.fullmatch(row_hashes[employee_id])
        for employee_id in EXPECTED_EMPLOYEE_IDS
    ):
        raise IndexManifestError("The manifest contains an invalid source row hash.")

    chunk_ids = manifest.get("chunk_ids")
    inventory = manifest.get("chunk_inventory")
    chunk_count = manifest.get("chunk_count")
    if (
        not isinstance(chunk_ids, list)
        or any(
            not isinstance(chunk_id, str) or not SHA256_PATTERN.fullmatch(chunk_id)
            for chunk_id in chunk_ids
        )
        or not isinstance(inventory, list)
        or type(chunk_count) is not int
        or chunk_count < len(EXPECTED_EMPLOYEE_IDS)
        or chunk_count != len(chunk_ids)
        or chunk_count != len(inventory)
        or chunk_ids != sorted(set(chunk_ids))
    ):
        raise IndexManifestError("The manifest chunk membership is incomplete or duplicated.")
    inventory_by_id: dict[str, Mapping[str, object]] = {}
    for entry in inventory:
        if not isinstance(entry, Mapping):
            raise IndexManifestError("The chunk source inventory is malformed.")
        chunk_id = entry.get("chunk_id")
        employee_id = entry.get("employee_id")
        row_hash = entry.get("row_hash")
        content_hash = entry.get("content_hash")
        locators = entry.get("source_locator")
        if (
            not isinstance(chunk_id, str)
            or chunk_id in inventory_by_id
            or not isinstance(employee_id, str)
            or employee_id not in row_hashes
            or row_hash != row_hashes[employee_id]
            or not isinstance(content_hash, str)
            or not SHA256_PATTERN.fullmatch(content_hash)
            or not isinstance(locators, list)
            or any(not isinstance(locator, str) for locator in locators)
        ):
            raise IndexManifestError("The chunk inventory contains invalid source metadata.")
        inventory_by_id[chunk_id] = entry
    if set(inventory_by_id) != set(chunk_ids):
        raise IndexManifestError("The manifest chunk IDs do not match its source inventory.")
    if manifest.get("inventory_sha256") != _source_inventory_sha256(inventory):
        raise IndexManifestError("The source inventory checksum does not match its contents.")
    represented_employees = {
        str(entry["employee_id"]) for entry in inventory_by_id.values()
    }
    if represented_employees != set(EXPECTED_EMPLOYEE_IDS):
        raise IndexManifestError("The manifest does not represent every approved employee.")

    embedding_config = manifest.get("embedding_config")
    if not isinstance(embedding_config, Mapping):
        raise IndexManifestError("The embedding configuration is missing.")
    revision = embedding_config.get("revision")
    if (
        embedding_config.get("model_id") != APPROVED_MODEL_ID
        or not isinstance(revision, str)
        or not re.fullmatch(r"[0-9a-f]{40}", revision)
        or embedding_config.get("device") != "cpu"
        or embedding_config.get("dimension") != EXPECTED_DIMENSION
        or embedding_config.get("max_sequence_length") != MAX_SEQUENCE_LENGTH
        or embedding_config.get("tokenizer_is_fast") is not True
        or embedding_config.get("tokenizer_do_lower_case") is not True
        or embedding_config.get("normalize_embeddings") is not True
        or embedding_config.get("metric") != "cosine"
        or embedding_config.get("text_normalization") != "NFC"
        or embedding_config.get("add_special_tokens") is not True
        or embedding_config.get("precision") != "float32"
        or manifest.get("distance_metric") != "cosine"
    ):
        raise IndexManifestError("The manifest embedding configuration is not approved.")
    expected_index_version = DocumentBuilderConfig(
        model_id=APPROVED_MODEL_ID,
        model_revision=revision,
        max_sequence_length=MAX_SEQUENCE_LENGTH,
    ).index_version
    if index_version != expected_index_version:
        raise IndexManifestError(
            "The manifest index version does not match its embedding configuration."
        )

    probe_results = manifest.get("probe_results")
    probe_hits = manifest.get("probe_hits")
    recall = manifest.get("probe_recall_at_5")
    if (
        not isinstance(probe_results, list)
        or len(probe_results) != 10
        or manifest.get("probe_top_k") != PROBE_TOP_K
        or type(probe_hits) is not int
        or probe_hits != sum(
            isinstance(result, Mapping) and result.get("hit") is True
            for result in probe_results
        )
        or not isinstance(recall, (int, float))
        or isinstance(recall, bool)
        or not math.isclose(recall, probe_hits / len(probe_results), abs_tol=1e-12)
        or recall < MINIMUM_PROBE_RECALL
    ):
        raise IndexManifestError("The manifest does not meet the approved retrieval probe gate.")
    for result in probe_results:
        if not isinstance(result, Mapping):
            raise IndexManifestError("A retrieval probe result is malformed.")
        employee_id = result.get("employee_id")
        query = result.get("query")
        source_ref = result.get("source_ref")
        hit = result.get("hit")
        top_k_chunk_ids = result.get("top_k_chunk_ids")
        if (
            not isinstance(employee_id, str)
            or employee_id not in EXPECTED_EMPLOYEE_IDS
            or not isinstance(query, str)
            or not query.strip()
            or not isinstance(source_ref, str)
            or type(hit) is not bool
            or not isinstance(top_k_chunk_ids, list)
            or len(top_k_chunk_ids) > PROBE_TOP_K
            or any(
                not isinstance(chunk_id, str) or chunk_id not in inventory_by_id
                for chunk_id in top_k_chunk_ids
            )
        ):
            raise IndexManifestError("A retrieval probe result is invalid or out of scope.")
        for chunk_id in top_k_chunk_ids:
            if inventory_by_id[chunk_id].get("employee_id") != employee_id:
                raise IndexManifestError("A retrieval probe returned an out-of-scope chunk.")
        actual_hit = any(
            source_ref in inventory_by_id[chunk_id].get("source_locator", [])
            for chunk_id in top_k_chunk_ids
        )
        if hit != actual_hit:
            raise IndexManifestError("A retrieval probe result does not match its source inventory.")


def validate_manifest_for_snapshot(
    manifest: Mapping[str, object],
    *,
    dataset_version: str,
    snapshot_sha256: str,
    row_hashes: Mapping[str, object],
) -> None:
    """Fail closed when an otherwise valid active manifest is stale."""
    validate_index_manifest(manifest)
    if (
        manifest.get("dataset_version") != dataset_version
        or manifest.get("snapshot_sha256") != snapshot_sha256
        or manifest.get("row_hashes") != dict(row_hashes)
    ):
        raise StaleIndexError(
            "The active vector index does not match the current source snapshot."
        )


def load_active_manifest(path: Path) -> dict[str, object]:
    """Read an active manifest without treating corrupt state as an empty index."""
    try:
        with path.open("r", encoding="utf-8") as file:
            manifest = json.load(file)
    except (OSError, ValueError) as error:
        raise IndexManifestError("The active vector index manifest could not be read.") from error
    if not isinstance(manifest, dict):
        raise IndexManifestError("The active vector index manifest must be an object.")
    validate_index_manifest(manifest)
    return manifest


def activate_manifest(manifest: Mapping[str, object], path: Path) -> None:
    """Atomically replace the active pointer only after full manifest validation."""
    validate_index_manifest(manifest)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
        text=True,
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as file:
            json.dump(manifest, file, ensure_ascii=False, sort_keys=True, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _validate_build_inputs(
    documents: DocumentBuildResult,
    snapshot_manifest: Mapping[str, object],
    embedding_config: EmbeddingConfig,
) -> tuple[str, str, dict[str, str]]:
    dataset_version = snapshot_manifest.get("dataset_version")
    snapshot_sha256 = snapshot_manifest.get("snapshot_sha256")
    row_hashes = snapshot_manifest.get("row_hashes")
    if (
        not isinstance(dataset_version, str)
        or not dataset_version
        or dataset_version != documents.dataset_version
        or not isinstance(snapshot_sha256, str)
        or not SHA256_PATTERN.fullmatch(snapshot_sha256)
        or snapshot_sha256 != documents.snapshot_sha256
        or not isinstance(row_hashes, Mapping)
        or set(row_hashes) != set(EXPECTED_EMPLOYEE_IDS)
        or snapshot_manifest.get("employee_count") != len(EXPECTED_EMPLOYEE_IDS)
    ):
        raise IndexBuildError("The approved source snapshot manifest is invalid.")
    clean_row_hashes: dict[str, str] = {}
    for employee_id in EXPECTED_EMPLOYEE_IDS:
        row_hash = row_hashes[employee_id]
        if not isinstance(row_hash, str) or not SHA256_PATTERN.fullmatch(row_hash):
            raise IndexBuildError("The approved snapshot contains invalid row hashes.")
        clean_row_hashes[employee_id] = row_hash
    expected_index_version = DocumentBuilderConfig(
        model_id=embedding_config.model_id,
        model_revision=embedding_config.revision,
        max_sequence_length=embedding_config.max_sequence_length,
    ).index_version
    if (
        documents.source_employee_count != len(EXPECTED_EMPLOYEE_IDS)
        or documents.profile_document_count != len(EXPECTED_EMPLOYEE_IDS)
        or not documents.documents
        or len(documents.documents) != len(documents.inventory)
        or documents.duplicate_chunk_count != 0
        or documents.index_version != expected_index_version
    ):
        raise IndexBuildError(
            "The document build does not match the approved snapshot and embedding configuration."
        )
    chunk_ids = [entry.chunk_id for entry in documents.inventory]
    if len(chunk_ids) != len(set(chunk_ids)):
        raise IndexBuildError("The document build contains duplicate chunk identifiers.")
    for document, source in zip(documents.documents, documents.inventory):
        if (
            document.id != source.chunk_id
            or document.metadata.get("dataset_version") != dataset_version
            or document.metadata.get("index_version") != documents.index_version
            or document.metadata.get("employee_id") != source.employee_id
            or source.row_hash != clean_row_hashes.get(source.employee_id)
            or document.metadata.get("row_hash") != source.row_hash
            or document.metadata.get("content_hash") != _sha256(
                document.page_content.encode("utf-8")
            )
        ):
            raise IndexBuildError("The document inventory does not reconcile to the snapshot.")
    if {entry.employee_id for entry in documents.inventory} != set(EXPECTED_EMPLOYEE_IDS):
        raise IndexBuildError("At least one approved employee has no index document.")
    return dataset_version, snapshot_sha256, clean_row_hashes


def _reconcile_collection(
    collection: chromadb.Collection,
    documents: DocumentBuildResult,
    document_by_id: Mapping[str, Document],
    row_hashes: Mapping[str, str],
    expected_collection_metadata: Mapping[str, object],
) -> None:
    if any(
        collection.metadata.get(key) != value
        for key, value in expected_collection_metadata.items()
    ):
        raise IndexBuildError(
            "The staged Chroma collection metadata does not match the index configuration."
        )
    if collection.count() != len(documents.documents):
        raise IndexBuildError("The staged Chroma collection has an unexpected record count.")
    stored = collection.get(include=["documents", "metadatas", "embeddings"])
    ids = stored.get("ids")
    contents = stored.get("documents")
    metadata_rows = stored.get("metadatas")
    vectors = stored.get("embeddings")
    expected_ids = set(document_by_id)
    if (
        not isinstance(ids, list)
        or set(ids) != expected_ids
        or len(ids) != len(expected_ids)
        or not isinstance(contents, list)
        or not isinstance(metadata_rows, list)
        or vectors is None
        or len(contents) != len(ids)
        or len(metadata_rows) != len(ids)
        or len(vectors) != len(ids)
    ):
        raise IndexBuildError("The staged Chroma records do not match the source inventory.")
    for index, chunk_id in enumerate(ids):
        document = document_by_id[chunk_id]
        metadata = metadata_rows[index]
        vector = vectors[index]
        if (
            contents[index] != document.page_content
            or metadata != dict(document.metadata)
            or metadata.get("row_hash") != row_hashes.get(metadata.get("employee_id"))
            or len(vector) != EXPECTED_DIMENSION
        ):
            raise IndexBuildError("A staged Chroma record failed source reconciliation.")
        numeric_vector = [float(value) for value in vector]
        if any(not math.isfinite(value) for value in numeric_vector):
            raise IndexBuildError("A staged Chroma vector contains a non-finite value.")
        norm = math.sqrt(sum(value * value for value in numeric_vector))
        if abs(norm - 1.0) > NORMALIZATION_TOLERANCE:
            raise IndexBuildError("A staged Chroma vector is not normalized.")


def _run_retrieval_probes(
    collection: chromadb.Collection,
    probes: Sequence[Mapping[str, object]],
    embedder: EmbeddingProvider,
    dataset_version: str,
    index_version: str,
) -> list[dict[str, object]]:
    if not probes:
        raise IndexBuildError("Approved retrieval probes are required before activation.")
    results: list[dict[str, object]] = []
    for probe in probes:
        employee_id = probe.get("employee_id")
        query = probe.get("query")
        reference = probe.get("source_ref")
        if (
            not isinstance(employee_id, str)
            or employee_id not in EXPECTED_EMPLOYEE_IDS
            or not isinstance(query, str)
            or not query.strip()
            or probe.get("dataset_version") != dataset_version
            or not isinstance(reference, str)
        ):
            raise IndexBuildError("An approved retrieval probe is malformed or out of scope.")
        query_vector = embedder.embed_texts([query])[0]
        where = {
            "$and": [
                {"employee_id": employee_id},
                {"dataset_version": dataset_version},
                {"index_version": index_version},
            ]
        }
        scoped_ids = collection.get(where=where, include=["metadatas"])["ids"]
        if not scoped_ids:
            raise IndexBuildError(
                f"Retrieval probe for {employee_id} has no in-scope index documents."
            )
        result = collection.query(
            query_embeddings=[list(query_vector)],
            n_results=min(PROBE_TOP_K, len(scoped_ids)),
            where=where,
            include=["metadatas"],
        )
        returned_ids = result["ids"][0]
        returned_metadata = result["metadatas"][0]
        found = False
        for metadata in returned_metadata:
            if not isinstance(metadata, Mapping):
                continue
            locators = metadata.get("source_locator")
            if not isinstance(locators, str):
                continue
            try:
                parsed_locators = json.loads(locators)
            except ValueError:
                continue
            if isinstance(parsed_locators, list) and reference in parsed_locators:
                found = True
                break
        results.append(
            {
                "employee_id": employee_id,
                "query": query,
                "source_ref": reference,
                "hit": found,
                "top_k_chunk_ids": list(returned_ids),
            }
        )
    return results


def _collection_name(snapshot_sha256: str, index_version: str) -> str:
    index_digest = index_version.rsplit("-", 1)[-1]
    name = f"riq_stage_{snapshot_sha256[:12]}_{index_digest}_{uuid.uuid4().hex[:8]}"
    if not COLLECTION_PATTERN.fullmatch(name):
        raise IndexBuildError("Unable to create a valid versioned Chroma collection name.")
    return name


def _document_id(document: Document) -> str:
    if not isinstance(document.id, str) or not document.id:
        raise IndexBuildError("A document is missing its stable chunk identifier.")
    return document.id


def _chunk_source_dict(source: ChunkSource) -> dict[str, object]:
    return {
        "chunk_id": source.chunk_id,
        "source_document_id": source.source_document_id,
        "employee_id": source.employee_id,
        "document_type": source.document_type,
        "project_id": source.project_id,
        "source_locator": list(source.source_locator),
        "source_start": source.source_start,
        "source_end": source.source_end,
        "source_token_start": source.source_token_start,
        "source_token_end": source.source_token_end,
        "overlap_tokens": source.overlap_tokens,
        "token_count": source.token_count,
        "row_hash": source.row_hash,
        "content_hash": source.content_hash,
    }


def _source_inventory_sha256(inventory: Sequence[object]) -> str:
    field_order = (
        "chunk_id",
        "source_document_id",
        "employee_id",
        "document_type",
        "project_id",
        "source_locator",
        "source_start",
        "source_end",
        "source_token_start",
        "source_token_end",
        "overlap_tokens",
        "token_count",
        "row_hash",
        "content_hash",
    )
    normalized: list[dict[str, object]] = []
    for entry in inventory:
        if not isinstance(entry, Mapping) or any(
            key not in entry for key in field_order
        ):
            raise IndexManifestError("The source inventory entry is malformed.")
        normalized.append({key: entry[key] for key in field_order})
    payload = json.dumps(
        normalized,
        ensure_ascii=False,
        sort_keys=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    return _sha256(payload.encode("utf-8"))


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()
