# ResourceIQ V1.0 — Generate and load synthetic data

## What is delivered

A standalone reference bundle for the approved hybrid physical design. It does not modify the user's existing Resource-IQ-Vibe-Coding repository or baseline docs. Read docs/06A_Hybrid_Data_Model_Addendum.md before integration. Preserve existing .env, requirements/lock files and checked T01/T02 work.

- Generator: scripts/generate_synthetic_data.py (stdlib; fixed seed, evidence, strict validation, JSON/CSV and hashes).
- Loader: scripts/load_employee_data.py (SQLAlchemy + pyodbc + python-dotenv).
- database/schema.sql and create_view.sql: all nine tables and view; loader executes them atomically, not manually beforehand.
- database/reference_queries.sql: independent exact filter-ID SQL using OPENJSON on the public view.
- database/validate_data.sql: SSMS inspection; permissions.example.sql: DBA guidance.
- data/synthetic/: ready-to-use canonical JSON export, manifest, and nine relational CSVs.
- tests/fixtures/: reference filter, scoring, context and retrieval probes; tests/unit/: offline checks.
- config/skill_taxonomy.json: aliases and frozen enums. config/loader.env.example: loader-specific example configuration.

## Step 1 — Inspect and reproduce offline

Open the extracted bundle in VS Code (or merge only the reviewed files into your repo).
In PowerShell, from the bundle/project root with Python 3.12:

    python scripts/generate_synthetic_data.py
    python -m unittest discover -s tests/unit -v

In the existing ResourceIQ venv, pytest may also discover these unittest tests:

    python -m pytest tests/unit/test_synthetic_data.py -q

Generation regenerates ONLY the named synthetic output files. To compare without overwriting:

    python scripts/generate_synthetic_data.py --output-dir data/check_copy

The default directory data/synthetic contains employees.json (native nested arrays), manifest.json and nine UTF-8 CSVs. Null values are empty CSV cells, not text 'NULL'. The manifest/JSON, not manually edited CSVs, is the loader source. The generator validates 100 unique IDs and all scenario controls. Review the fictional project/evidence statements and independently transcribed gold before local T05 acceptance.

## Step 2 — Verify the environment, DBA authorization and dependency gates

- Complete/accept local T02 and T03 before formal T04–T06 implementation acceptance. Use the established locked environment; no new packages beyond the SQLAlchemy/pyodbc/python-dotenv stack are needed.
- Verify SQL Server 2017+ (2019 target is fine), compatibility level >=130, installed Microsoft ODBC driver, trusted server certificate, loader credentials and a separate runtime principal.
- The loader creates ResourceIQ_DB only when it is absent, using the configured Windows-authenticated connection to master. Database creation is separately committed by SQL Server; subsequent schema and data changes are one transaction. Never target a real HR or production DB.
- The first-load command refuses if any of the 10 expected ResourceIQ objects already exist. It does not auto-migrate an older emp_normalized table, drop, truncate, replace or delete data. Do not run schema.sql/create_view.sql separately before the loader.
- Review loader account grants with DBA; it needs CREATE TABLE, CREATE VIEW and dbo schema rights for first load. A read-only runtime account must not use the loader credentials.

## Step 3 — Configure database connection

The loader uses the existing `src/resourceiq/settings.py` module and these existing `.env` keys: `DB_SERVER`, `DB_NAME`, `DB_SCHEMA`, `DB_AUTH_MODE`, `DB_USER`, `DB_PASSWORD`, `ODBC_DRIVER_NAME`, `DB_ENCRYPT` and `DB_TRUST_SERVER_CERTIFICATE`. No loader-specific ODBC variable is used.

For Windows Authentication, `Trusted_Connection=yes` is constructed from `DB_AUTH_MODE=WINDOWS`; `DB_USER` and `DB_PASSWORD` are not required. Use the server, driver and TLS settings already verified for this machine. SQL authentication requires `DB_USER` and `DB_PASSWORD` only in the ignored local `.env`. Do not disable certificate verification to bypass TLS failures. Never commit `.env`, disclose credentials or send them to ChatGPT. The loader checks DB_NAME() before DDL and redacts connection exceptions.

## Step 4 — Test rollback, then load

From the root of the bundle, using the approved .venv:

    python scripts/load_employee_data.py --confirm-db ResourceIQ_DB --rollback-probe

This intentionally performs the first-load transaction, reconciles the view, then raises a rollback probe and checks that no ResourceIQ objects remain. Only run against the dedicated empty database with runtime paused.

If the probe passes, perform the real first load:

    python scripts/load_employee_data.py --confirm-db ResourceIQ_DB

Loader steps: validate input and manifest, verify DB/schema safety, acquire transaction-owned application lock, create tables/view, parameterized inserts in foreign-key order, compare each physical table count, read all view rows, parse four arrays, validate exact canonical hashes and ten independent SQL filter sets, commit. An exception rolls back transaction. Successful re-runs of the write mode are explicitly rejected because schema already exists. To verify the existing load without writing:

    python scripts/load_employee_data.py --verify-only

No automatic replace flag is offered. Deliberate future snapshot refresh requires a new dataset version/hash/owner-approved migration plan and Chroma rebuild.

## Step 5 — Inspect in SSMS

Run the following in the approved database:

    SELECT COUNT(*) AS employees, COUNT(DISTINCT employee_id) AS unique_employees
    FROM dbo.emp_normalized;

Expected: both values 100. Run database/validate_data.sql and database/reference_queries.sql. F01 should return EMP001 to EMP008; F10 intentionally returns no rows. The exact expected ID sets are in tests/fixtures/expected_cases.json.

Physical row counts in the provided exports:
    
    emp_master                   100
    emp_projects                 177
    emp_project_evidence         573
    emp_skills                   366
    emp_domains                   11
    emp_leadership                24
    emp_skill_evidence           364
    emp_domain_evidence           10
    emp_leadership_evidence       23
    dbo.emp_normalized           100 (view rows, expected)

## Step 6 — Verify separate read-only access

DBA: adapt database/permissions.example.sql for the actual mapped runtime user. Grant only SELECT on dbo.emp_normalized; no broad data-reader/writer, DDL, admin or base-table grants. With Windows integrated authentication, run `--verify-runtime` as the distinct approved OS identity; a connection string setting does not change the Windows account. Do not claim runtime permissions are verified if this command ran under the loader's privileged identity.

    python scripts/load_employee_data.py --verify-runtime

This tests SELECT plus the SQL reconciliation and effective object/schema/database permission checks. Hidden object permission queries may return NULL; DBA must inspect grants/inherited roles and perform safe authorized rollback DML/DDL denial tests on the disposable DB if required for T06. Do not claim full T06 proof from the Python-only tests.

## Local execution status

Actual in the artifact-building environment: Python 3.12.16, all 22 offline unittest tests passed; two independently generated directories and the packaged dataset were identical byte-for-byte. Snapshot SHA-256: 7dc01fd78c7161328014d9f057fc3046544f7cf9e6ac4034e707f526a42fe461.

Not executed: SQL Server/ODBC/TLS connectivity, T-SQL DDL/view compilation, SQL insert/rollback, actual readback and runtime permission checks, pytest in the Windows environment, Chroma ingestion or end-to-end application. An installed SQL Server is not available in this artifact-building session. The SQL load is code ready for authorized local execution, not an already populated database. Reconcile with the local repository's T03 contracts under review before marking tasks accepted.
