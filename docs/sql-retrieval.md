# Read-only SQL retrieval

`resourceiq.data.sql_retrieval.SQLRetrievalService` is the authoritative structured
retrieval adapter for T07. It reads only `dbo.emp_normalized`; it does not write
to SQL Server or fall back to a vector index.

## Configuration and permissions

The service uses the existing `ResourceIQSettings` database settings:

- `DB_SERVER`, `DB_NAME=ResourceIQ_DB`, `DB_SCHEMA=dbo`
- `DB_AUTH_MODE` and the credentials appropriate to that mode
- `ODBC_DRIVER_NAME`, `DB_ENCRYPT`, `DB_TRUST_SERVER_CERTIFICATE`
- `SQL_TIMEOUT_SECONDS`

Encryption is required. Certificate trust remains disabled by default.
SEC-EX-01 permits `DB_TRUST_SERVER_CERTIFICATE=yes` only for the explicitly
approved local development instance `ANURAGSC-73\SQLEXPRESS01` and only in the
synthetic-data local environment. The settings validator rejects that opt-in
for every other server and rejects it when encryption is disabled. Never add
a remote, shared or production server to the local exception.

When a trusted server certificate is available, restore
`DB_TRUST_SERVER_CERTIFICATE=no`. Keep credentials in the local `.env` file
and do not include them in logs or source control.

Use a dedicated runtime identity that has `SELECT` permission on
`dbo.emp_normalized` and no write permission. The loader identity is not evidence
that runtime permissions are read-only. Verify the runtime identity separately
before deployment. The service itself issues fixed `SELECT` statements only,
but database grants remain the enforcement boundary.

## Supported behavior

- Skill, domain and competency facts must be `DOCUMENTED` and meet their
  requested levels. Skill aliases are resolved only through the approved
  `config/skill_taxonomy.json`.
- Skill criteria use `ALL` by default. `ANY` must be requested explicitly.
- Role, exact employee name, experience, project and employee-ID filters are
  allowlisted; values are bound parameters.
- Hydration and source-reference requests remain scoped to supplied employee
  IDs. Availability and capacity filters are unsupported in V1 because those
  fields are NULL.
- Every non-empty operation validates all 100 SQL profiles against the local
  manifest and dataset version before returning a result. An empty result is
  distinct from connection, query, filter and consistency errors.
- SQL query values and credentials are not logged. Errors exposed by the
  retrieval API are typed and sanitized.

## Verification

Run the deterministic unit tests from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\test_sql_retrieval.py -q
```

The live integration test compares F01–F10 with the independent
`tests/fixtures/expected_cases.json` oracle. It requires the authorized local
synthetic SQL Server, a trusted TLS certificate and the configured runtime
identity:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\integration\test_sql_filters.py -m integration -q
```

If connectivity or runtime permissions are unavailable, record the integration
check as blocked; do not weaken TLS or substitute the loader account.
