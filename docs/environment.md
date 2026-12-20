# ResourceIQ AI — T02 Environment Report

**Status:** Executed with SQL and Groq checks blocked

This report is redacted. It contains no passwords, API keys, connection strings or raw provider responses.

## Executed Environment

| Item | Value |
|---|---|
| Repository | Resource-IQ-Vibe-Coding |
| Python | 3.12.10 64-bit |
| Operating system | Windows 11 |
| Dependency state | Verified manifest and lock; pip check pass |
| SQL | Not configured in the local `.env`; probe blocked |
| Groq | No configured key; probe blocked |
| Embedding | Probe executed only in the approved local environment |
| Chroma | Temporary collection probe |
| LangGraph | Standalone state smoke |
| Streamlit | Import probe |

## Probe Outcomes

Actual output is written by `python scripts/check_environment.py`.

| Probe | Status | Evidence |
|---|---|---|
| Python 3.12 64-bit | PASS | Python 3.12.10, 64-bit Windows |
| ODBC Driver 18 | PASS | 64-bit ODBC Driver 18 for SQL Server detected |
| SQL Server read-only JSON | BLOCKED | DB_SERVER unavailable |
| Groq strict JSON | BLOCKED | GROQ_API_KEY unavailable |
| Hugging Face embedding | PASS | 384 dimensions, normalized, revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 |
| Temporary Chroma collection | PASS | Insert, filtered query, persist and reopen succeeded |
| LangGraph thread state | PASS | Standalone graph compiled and isolated thread state succeeded |
| Streamlit import | PASS | Streamlit 1.68.0 imported |

## Secret Safety

No credentials are stored in committed examples or documentation. `.env` is excluded by Git.
