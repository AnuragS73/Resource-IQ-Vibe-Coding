# ResourceIQ AI — Environment and Compatibility Verification (T02 handoff)
**Date:** 20 December 2026 | **Status:** Partial verification. Local AD-12 model and Chroma checks passed during T09; other T02 probes remain NOT RUN.

This initial T02 handoff was prepared in a Linux assistant environment. T09's local model and Chroma validation was later executed in this Windows workspace; the remaining T02 probes are still open. Public documentation supports feature-level choices but does not establish installed-version compatibility, local connection permission, API entitlement or actual latency.

## Target configuration

| Item | Planning baseline | Actual verification required |
|---|---|---|
| Python | 3.12 x64 (separate venv; install latest supported patch from trusted distribution if not installed and owner authorizes). Prior project used another runtime; do not reuse its venv. | Patch, architecture, wheel resolution and import smoke |
| SQL database | ResourceIQ_DB, dbo.emp_normalized; SQL Server 2016+ feature support, compatibility >=130 | Actual engine/edition/instance, target dedicated database, compatibility, SSL trust, authorized runtime and separate loader principals |
| Driver | ODBC Driver 18 for SQL Server preferred | Installed driver, validated certificate/encryption, integrated Windows auth where supported; otherwise approved SQL auth. Do not bypass cert checks. |
| SQL libraries | SQLAlchemy, pyodbc | mssql+pyodbc connection and exact JSON probe |
| AI | LangChain, langchain-core, LangGraph, langchain-groq, Groq SDK, compatible checkpoint dependencies | Resolve jointly, Graph compile/checkpoint and structured response probe |
| LLM | openai/gpt-oss-120b; low reasoning if supported for bounded intent/synthesis; strict JSON schema where supported; nonstreaming and no provider tool use for structured calls | Key availability and permitted model, quota, schema contract/retry and timeout |
| Embedding | sentence-transformers/all-MiniLM-L6-v2, CPU, Apache 2.0, expected dimension 384 and max length 256 word pieces; local cached immutable model revision; normalize vectors | Exact revision/hash, tokenizer limit, encode smoke, CPU performance; no HF key for public ungated model unless environment requires download authentication |
| Semantic store | ChromaDB + langchain-chroma; cosine, local persistent data/chroma, separate active manifest data/chroma/active_manifest.json | Filtered query and reopen using matching embedding config |
| Remaining | langchain-huggingface, sentence-transformers, pandas, streamlit, pytest, python-dotenv, Git, compatible transitives | Clean install, package conflict check, tests, Streamlit session rerun |
| Budgets | SQL timeout 5s, model timeout 12s, total turn target 20s, one bounded retry only within remaining deadline, initial k=3 and max k=5 for relevance probe; configure/test local feasibility | Timing, memory, wide candidate set; record all failures/attempts separately |
| Secrets | Local environment/.env gitignored; no exposed credential fields; LANGSMITH_TRACING=false | Presence-only; never echo or share actual values |

Use a fresh clean virtual environment and resolve current compatible packages together rather than inventing exact releases. Direct package names above are the intended dependency set, not a requirements lock. T02 must produce actual requirements.txt + requirements-lock.txt only after installation and verified checks. No package versions are labeled tested here.

## Configuration key contract (placeholder values, not credentials)

| Key | Intended value / validation |
|---|---|
| DB_SERVER | actual server/instance in local settings |
| DB_NAME | ResourceIQ_DB |
| DB_SCHEMA | dbo |
| DB_AUTH_MODE | WINDOWS preferred; SQL conditional approved |
| DB_USER / DB_PASSWORD | only SQL mode, secrets kept local |
| ODBC_DRIVER_NAME | ODBC Driver 18 for SQL Server preferred |
| DB_ENCRYPT / DB_TRUST_SERVER_CERTIFICATE | yes / no; valid server certificate, or approved SEC-EX-01 local opt-in |
| GROQ_API_KEY | actual secret in local .env, do not share |
| GROQ_MODEL_ID | openai/gpt-oss-120b |
| HF_EMBEDDING_MODEL_ID | sentence-transformers/all-MiniLM-L6-v2 |
| HF_EMBEDDING_REVISION | actual immutable revision pinned after probe |
| CHROMA_PERSIST_DIR | data/chroma |
| CHROMA_MANIFEST_PATH | data/chroma/active_manifest.json |
| DATASET_VERSION | RESOURCEIQ-V1-SYN-001 |
| LANGSMITH_TRACING | false |
| LOG_LEVEL | INFO |
| SQL_TIMEOUT_SECONDS / LLM_TIMEOUT_SECONDS / TURN_TIMEOUT_SECONDS | 5 / 12 / 20 subject to measurement |
| RETRIEVAL_TOP_K | 3 (test up to 5, exact source lookup independent) |

## One task-level prompt for Copilot on the owner's machine

Before touching runtime code: open local Resource-IQ-Vibe-Coding repository in VS Code, place updated planning documents in docs/, run Copilot Plan Mode for T01 then T02. Ask Copilot to inventory local environment without secrets; do not access real HR/company DB or run DDL. Verify the environment using only authorized disposable synthetic probes. Provide a redacted Markdown readiness report with actual environment, commands, pass/fail, reason, and proposed next actions. Require permission before installs, model downloads, actual API calls, database connections or database creation. No environment modifications without approval. Do not write application code. Do not mark T02 accepted until actual probes pass and dependency lock has been recorded.

Suggested read-only initial PowerShell commands (no keys):
- py -0p (installed Python runtimes), python --version, python -m pip --version
- python -c "import platform; print(platform.platform(), platform.architecture())"
- Get-OdbcDriver | Where-Object { $_.Name -like '*SQL Server*' } | Select-Object Name,Platform
- git --version
- In an authorized synthetic DB connection in SSMS: SELECT @@VERSION; SELECT DB_NAME() AS db_name, compatibility_level FROM sys.databases WHERE name=DB_NAME(); SELECT * FROM OPENJSON(N'[1,2]'); (read-only, no schema or data writes)

API key presence is a boolean only (do not print its value); SQL credentials and real connection details are private; report authentication mode, safe synthetic DB existence, driver and probe outcome, not secrets.

## T02 exit checklist — evidence to return

| Check | Expected result | Current status |
|---|---|---|
| E01 | Correct project folder and clean 64-bit Python environment, version recorded | NOT RUN |
| E02 | All dependency names resolve together, imports and pip check clean, actual tested versions locked | NOT RUN |
| E03 | Dedicated synthetic SQL database authorized; engine/features/compatibility >=130; TLS connection and parameterized JSON read works | NOT RUN |
| E04 | Authorized read-only runtime and separate loader access planned/verified when table created in T06; no broad DML rights | NOT RUN |
| E05 | Groq model authorized and configured; actual strict schema response passes within quota | NOT RUN |
| E06 | Embedding download/cache and dimension/tokenizer observed; immutable revision recorded; 384 expected, normalization verified | PASS for local cached model: revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, Apache-2.0, CPU, 384 dimensions, 256-token model limit, finite unit-normalized vectors; no download performed |
| E07 | Chroma temporary collection exact ID filter, cosine, persist/reopen works with embedding | PASS: temporary cosine/filter/reopen probe passed; persistent index reopened and reconciled with 100 employees and 1,551 chunks |
| E08 | LangGraph graph compiles and isolated thread context smoke; Streamlit import/rerun smoke | NOT RUN |
| E09 | .env ignored, only placeholder .env.example, no secret output, external tracing off | NOT RUN |

These E06/E07 results are local T09 verification, not evidence that the remaining T02 checks passed. If missing Python/driver/SQL instance/key, document exact blocker and ask owner to authorize remediation. Test DB setup at T06 must remain separately authorized; T02 may use safe disposable probes only.

## Public documentation consulted
- Groq official model and structured output docs: https://console.groq.com/docs/model/openai/gpt-oss-120b and https://console.groq.com/docs/structured-outputs — model supports schema responses; structured outputs are nonstreaming and cannot simultaneously use provider tools. Verify actual account.
- Hugging Face model card: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 — model's expected 384-dimensional vectors, Apache 2.0 and default limit of 256 word pieces.
- Microsoft OPENJSON: https://learn.microsoft.com/en-us/sql/t-sql/functions/openjson-transact-sql — feature compatibility requirement.
- Microsoft Driver 18 differences: https://learn.microsoft.com/en-us/sql/connect/odbc/major-version-differences — encrypted-by-default and certificate validation; install/trust appropriate certificate rather than blindly disabling validation.
- LangChain integrations: https://docs.langchain.com/oss/python/integrations/providers/overview and https://docs.langchain.com/oss/python/integrations/vectorstores — resolve integration packages with matching tested versions.

**Remaining gate:** only T01 and authorized T02 setup/verification are GO. Environment evidence above is needed for full application implementation GO.
