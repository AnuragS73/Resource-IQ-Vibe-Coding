"""Build and reconcile the approved local Chroma index offline."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import load_employee_data
from resourceiq.data.document_builder import DocumentBuilderConfig, build_documents
from resourceiq.data.embeddings import EmbeddingAdapter
from resourceiq.data.vector_index import build_and_activate_index
from resourceiq.settings import ResourceIQSettings


def main() -> int:
    settings = ResourceIQSettings()
    profiles, snapshot_manifest = load_employee_data.read_fixture(
        ROOT / "data" / "synthetic"
    )
    if settings.dataset_version != snapshot_manifest["dataset_version"]:
        raise ValueError("DATASET_VERSION does not match the approved local snapshot.")
    embedder = EmbeddingAdapter(settings)
    builder_config = DocumentBuilderConfig(
        model_id=embedder.config.model_id,
        model_revision=embedder.config.revision,
        max_sequence_length=embedder.config.max_sequence_length,
    )
    documents = build_documents(
        profiles,
        snapshot_manifest,
        embedder.tokenizer,
        builder_config,
    )
    with (ROOT / "tests" / "fixtures" / "retrieval_probes.json").open(
        "r", encoding="utf-8"
    ) as file:
        probes = json.load(file)
    if not isinstance(probes, list):
        raise ValueError("The approved retrieval probe fixture must be a JSON array.")

    persist_dir = Path(settings.chroma_persist_dir)
    if not persist_dir.is_absolute():
        persist_dir = ROOT / persist_dir
    manifest_path = Path(settings.chroma_manifest_path)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path

    manifest = build_and_activate_index(
        documents,
        snapshot_manifest,
        embedder,
        persist_dir,
        manifest_path,
        probes,
    )
    print(
        json.dumps(
            {
                "status": "active",
                "dataset_version": manifest["dataset_version"],
                "snapshot_sha256": manifest["snapshot_sha256"],
                "index_version": manifest["index_version"],
                "collection_name": manifest["collection_name"],
                "employee_count": manifest["employee_count"],
                "chunk_count": manifest["chunk_count"],
                "dimension": manifest["embedding_config"]["dimension"],
                "distance_metric": manifest["distance_metric"],
                "probe_hits": manifest["probe_hits"],
                "probe_count": len(manifest["probe_results"]),
                "manifest_sha256": manifest["manifest_sha256"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
