"""Local model and persistent Chroma reconciliation acceptance checks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from resourceiq.data.document_builder import DocumentBuilderConfig, build_documents
from resourceiq.data.embeddings import EmbeddingAdapter
from resourceiq.data.vector_index import (
    IndexManifestError,
    activate_manifest,
    build_and_activate_index,
    load_active_manifest,
)
from resourceiq.settings import ResourceIQSettings


@pytest.mark.integration
def test_local_index_reconciles_probes_and_reopens(tmp_path):
    settings = ResourceIQSettings()
    profiles = json.loads(
        (ROOT / "data" / "synthetic" / "employees.json").read_text(
            encoding="utf-8"
        )
    )
    snapshot_manifest = json.loads(
        (ROOT / "data" / "synthetic" / "manifest.json").read_text(
            encoding="utf-8"
        )
    )
    embedder = EmbeddingAdapter(settings)
    documents = build_documents(
        profiles,
        snapshot_manifest,
        embedder.tokenizer,
        DocumentBuilderConfig(
            model_id=settings.hf_embedding_model_id,
            model_revision=settings.hf_embedding_revision,
            max_sequence_length=embedder.config.max_sequence_length,
        ),
    )
    probes = json.loads(
        (ROOT / "tests" / "fixtures" / "retrieval_probes.json").read_text(
            encoding="utf-8"
        )
    )
    persist_dir = tmp_path / "chroma"
    manifest_path = tmp_path / "active_manifest.json"

    manifest = build_and_activate_index(
        documents,
        snapshot_manifest,
        embedder,
        persist_dir,
        manifest_path,
        probes,
    )

    assert manifest["employee_count"] == 100
    assert manifest["chunk_count"] == 1551
    assert len(manifest["chunk_ids"]) == 1551
    assert manifest["probe_hits"] >= 9
    assert manifest["distance_metric"] == "cosine"
    assert manifest["embedding_config"]["dimension"] == 384
    assert manifest_path.exists()

    tampered = dict(manifest)
    tampered["dataset_version"] = "RESOURCEIQ-V2-SYN-001"
    with pytest.raises(IndexManifestError, match="integrity check failed"):
        activate_manifest(tampered, manifest_path)
    assert load_active_manifest(manifest_path) == manifest

    reopen_script = r"""
import json
import os
import chromadb

with open(os.environ["RESOURCEIQ_MANIFEST_PATH"], encoding="utf-8") as file:
    manifest = json.load(file)
client = chromadb.PersistentClient(path=os.environ["RESOURCEIQ_CHROMA_PATH"])
collection = client.get_collection(name=manifest["collection_name"])
records = collection.get(include=["metadatas", "embeddings"])
assert collection.count() == manifest["chunk_count"]
assert set(records["ids"]) == set(manifest["chunk_ids"])
assert {item["employee_id"] for item in records["metadatas"]} == set(manifest["employee_ids"])
assert all(len(vector) == manifest["embedding_config"]["dimension"] for vector in records["embeddings"])
probe_vector = records["embeddings"][0]
result = collection.query(
    query_embeddings=[probe_vector],
    n_results=1,
    where={"employee_id": "EMP001"},
    include=["metadatas"],
)
assert result["ids"] and result["ids"][0]
print(json.dumps({"reopened": True, "count": collection.count(), "probe_query": True}))
"""
    environment = os.environ.copy()
    environment["HF_HUB_OFFLINE"] = "1"
    environment["TRANSFORMERS_OFFLINE"] = "1"
    environment["RESOURCEIQ_CHROMA_PATH"] = str(persist_dir)
    environment["RESOURCEIQ_MANIFEST_PATH"] = str(manifest_path)
    result = subprocess.run(
        [sys.executable, "-c", reopen_script],
        cwd=ROOT,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )
    reopened = json.loads(result.stdout.strip().splitlines()[-1])
    assert reopened == {"reopened": True, "count": 1551, "probe_query": True}
