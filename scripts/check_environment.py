"""Read-only T02 environment diagnostics. Never prints credentials."""

import json
import os
import platform
import struct
import sys
import tempfile
import time
import gc
import shutil
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SRC_DIRECTORY = REPOSITORY_ROOT / "src"
if str(SRC_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SRC_DIRECTORY))

import pyodbc
import chromadb
import streamlit
from langgraph.graph import StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import ValidationError

from resourceiq.settings import ResourceIQSettings


def probe(name: str, status: str, detail: dict | None = None) -> dict:
    return {"probe": name, "status": status, "detail": detail or {}}


def sql_probe(settings: ResourceIQSettings) -> dict:
    if not settings.db_server:
        return probe("sql", "BLOCKED", {"reason": "DB_SERVER is not configured"})

    try:
        drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
        driver = settings.odbc_driver_name
        if driver not in drivers:
            return probe("sql", "BLOCKED", {"reason": "configured ODBC driver is not installed"})

        if settings.db_auth_mode == "WINDOWS":
            connection_string = (
                f"DRIVER={{{driver}}};"
                f"SERVER={settings.db_server};"
                f"DATABASE={settings.db_name};"
                "Trusted_Connection=yes;"
                f"Encrypt={'yes' if settings.db_encrypt else 'no'};"
                f"TrustServerCertificate={'yes' if settings.db_trust_server_certificate else 'no'};"
                f"Connection Timeout={settings.sql_timeout_seconds};"
            )
        else:
            connection_string = (
                f"DRIVER={{{driver}}};"
                f"SERVER={settings.db_server};"
                f"DATABASE={settings.db_name};"
                f"UID={settings.db_user};"
                f"PWD={settings.db_password.get_secret_value() if settings.db_password else ''};"
                f"Encrypt={'yes' if settings.db_encrypt else 'no'};"
                f"TrustServerCertificate={'yes' if settings.db_trust_server_certificate else 'no'};"
                f"Connection Timeout={settings.sql_timeout_seconds};"
            )

        started = time.monotonic()
        with pyodbc.connect(connection_string, timeout=settings.sql_timeout_seconds) as connection:
            cursor = connection.cursor()
            cursor.execute("SELECT @@VERSION, DB_NAME(), compatibility_level FROM sys.databases WHERE name = DB_NAME()")
            row = cursor.fetchone()
            cursor.execute("SELECT [value] FROM OPENJSON(N'[1,2]')")
            json_values = [int(r[0]) for r in cursor.fetchall()]
        elapsed_ms = round((time.monotonic() - started) * 1000, 1)
        compatibility = int(row[2]) if row and row[2] is not None else None
        return probe(
            "sql",
            "PASS" if compatibility is not None and compatibility >= 130 else "FAIL",
            {
                "driver": driver,
                "database": settings.db_name,
                "compatibility_level": compatibility,
                "openjson_values": json_values,
                "elapsed_ms": elapsed_ms,
            },
        )
    except Exception as exc:
        return probe("sql", "BLOCKED", {"reason": "SQL probe failed", "error": type(exc).__name__})


def groq_probe(settings: ResourceIQSettings) -> dict:
    configured_key = (
        settings.groq_api_key.get_secret_value().strip()
        if settings.groq_api_key is not None
        else ""
    )
    if not configured_key:
        return probe("groq", "BLOCKED", {"reason": "GROQ_API_KEY is not configured"})

    try:
        from groq import Groq

        client = Groq(api_key=configured_key)
        response = client.chat.completions.create(
            model=settings.groq_model_id,
            messages=[
                {"role": "system", "content": "Return only valid JSON."},
                {"role": "user", "content": '{"status":"ok"}'},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "t02_probe",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {"status": {"type": "string"}},
                        "required": ["status"],
                        "additionalProperties": False,
                    },
                },
            },
            timeout=settings.llm_timeout_seconds,
            stream=False,
        )
        content = response.choices[0].message.content
        parsed = json.loads(content)
        return probe(
            "groq",
            "PASS" if parsed.get("status") == "ok" else "FAIL",
            {"model": settings.groq_model_id, "nonstreaming": True, "provider_tools": False},
        )
    except Exception as exc:
        return probe("groq", "BLOCKED", {"reason": "Groq probe failed", "error": type(exc).__name__})


def embedding_probe(settings: ResourceIQSettings) -> dict:
    try:
        from huggingface_hub import model_info
        from sentence_transformers import SentenceTransformer

        revision = settings.hf_embedding_revision
        if revision:
            model = SentenceTransformer(settings.hf_embedding_model_id, revision=revision)
        else:
            model = SentenceTransformer(settings.hf_embedding_model_id)

        vectors = model.encode(
            ["ResourceIQ synthetic evidence probe"],
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        dimension = int(model.get_embedding_dimension())
        revision_used = revision
        if revision_used is None:
            revision_used = getattr(model_info(settings.hf_embedding_model_id), "sha", "") or ""
        if not revision_used:
            first_module = getattr(model, "_first_module", lambda: None)()
            auto_model = getattr(first_module, "auto_model", None)
            revision_used = getattr(getattr(auto_model, "config", None), "_commit_hash", "") or ""

        norm = float((vectors * vectors).sum(axis=1)[0] ** 0.5)
        return probe(
            "embedding",
            "PASS" if dimension == 384 and abs(norm - 1.0) < 1e-3 else "FAIL",
            {
                "model": settings.hf_embedding_model_id,
                "revision": revision_used,
                "dimension": dimension,
                "normalized": abs(norm - 1.0) < 1e-3,
            },
        )
    except Exception as exc:
        return probe("embedding", "BLOCKED", {"reason": "Embedding probe failed", "error": type(exc).__name__})


def chroma_probe() -> dict:
    try:
        temporary_dir = tempfile.mkdtemp(prefix="resourceiq-chroma-")
        client = chromadb.PersistentClient(path=temporary_dir)
        collection = client.get_or_create_collection(
            name="t02_verification",
            metadata={"hnsw:space": "cosine"},
        )
        collection.add(
            ids=["probe-1"],
            documents=["Temporary synthetic retrieval probe"],
            embeddings=[[1.0, 0.0, 0.0]],
            metadatas=[{"employee_id": "EMP000", "dataset_version": "T02-TEMP"}],
        )
        result = collection.query(
            query_embeddings=[[1.0, 0.0, 0.0]],
            n_results=1,
            where={"dataset_version": "T02-TEMP"},
        )

        reopened = chromadb.PersistentClient(path=temporary_dir)
        reopened_collection = reopened.get_collection("t02_verification")
        reopened_count = reopened_collection.count()
        persisted = reopened_count == 1 and result["ids"][0][0] == "probe-1"

        del reopened_collection
        del reopened
        del collection
        del client
        gc.collect()
        shutil.rmtree(temporary_dir, ignore_errors=True)
        return probe(
            "chroma",
            "PASS" if persisted else "FAIL",
            {"temporary": True, "persist_reopen": True, "filtered_result": persisted},
        )
    except Exception as exc:
        return probe("chroma", "BLOCKED", {"reason": "Chroma probe failed", "error": type(exc).__name__})


def graph_probe() -> dict:
    try:
        from typing import TypedDict

        class State(TypedDict):
            count: int

        graph = StateGraph(State)
        graph.add_node("increment", lambda state: {"count": state["count"] + 1})
        graph.set_entry_point("increment")
        graph.set_finish_point("increment")
        compiled = graph.compile(checkpointer=InMemorySaver())
        config = {"configurable": {"thread_id": "t02-standalone"}}
        initial = compiled.invoke({"count": 0}, config)
        return probe(
            "langgraph",
            "PASS" if initial["count"] == 1 else "FAIL",
            {"compiled": True, "thread_state": True},
        )
    except Exception as exc:
        return probe("graph", "BLOCKED", {"reason": "LangGraph probe failed", "error": type(exc).__name__})


def main() -> int:
    results = []

    try:
        settings = ResourceIQSettings()
    except ValidationError as exc:
        print(json.dumps({"probe": "settings", "status": "FAIL", "detail": {"error": "malformed or missing settings"}}, indent=2))
        return 1

    results.append(probe(
        "python",
        "PASS" if platform.python_version().startswith("3.12") and struct.calcsize("P") * 8 == 64 else "FAIL",
        {"version": platform.python_version(), "architecture": f"{struct.calcsize('P') * 8}-bit", "os": platform.platform()},
    ))
    results.append(probe(
        "odbc",
        "PASS" if "ODBC Driver 18 for SQL Server" in pyodbc.drivers() else "BLOCKED",
        {"drivers": [d for d in pyodbc.drivers() if "SQL Server" in d]},
    ))
    results.append(probe("streamlit", "PASS", {"version": getattr(streamlit, "__version__", "unknown")}))
    results.append(sql_probe(settings))
    results.append(groq_probe(settings))
    results.append(embedding_probe(settings))
    results.append(chroma_probe())
    results.append(graph_probe())

    print(json.dumps({"results": results}, indent=2))
    return 0 if all(r["status"] == "PASS" for r in results if r["probe"] in {"python", "odbc", "streamlit", "chroma", "langgraph", "graph"}) else 2


if __name__ == "__main__":
    raise SystemExit(main())
