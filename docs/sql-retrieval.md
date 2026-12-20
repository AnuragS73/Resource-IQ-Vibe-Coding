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

## T07 runtime-identity validation (2026-12-20)

The initial preflight loaded settings from the repository's ignored `.env`, but
the effective `DB_AUTH_MODE` was `WINDOWS` and `DB_USER` was empty. A live
connection was not attempted because it would use the Windows administrator
identity rather than the required `resourceiq_reader` SQL login.

Encryption was enabled and the certificate-trust exception was enabled only
for the approved local instance, consistent with SEC-EX-01. This does not
validate the runtime identity, its permissions, the SQL snapshot, or F01-F10
under that identity. Live integration checks remain blocked until the local
`.env` explicitly selects SQL authentication with `DB_USER=resourceiq_reader`
and an available non-empty password. Do not retry with Windows Authentication.

Earlier offline checks: `pytest tests\unit -q` passed (75 tests);
`pip check` passed; `git diff --check` passed. The `.env` ignore status was
reconfirmed during this follow-up.

### Follow-up preflight (2026-12-20 12:37)

The dotenv path still resolves to the repository `.env`. Its single
`DB_AUTH_MODE` entry is `WINDOWS`; its single `DB_USER` entry is
`resourceiq_reader`. The matching process-level variables are unset, and the
effective settings match the dotenv values. The password is non-empty but was
not displayed. Since the auth mode remains Windows, no live connection or
integration test was attempted; this prevents accidental validation through the
administrator identity. Set `DB_AUTH_MODE=SQL` in the local `.env`, then rerun
the runtime-identity checks.

### Final acceptance preflight (2026-12-20 12:56)

The local `.env` is still the configured dotenv file and contains exactly one
`DB_AUTH_MODE=WINDOWS` entry. `DB_USER=resourceiq_reader`,
`DB_ENCRYPT=yes`, `DB_TRUST_SERVER_CERTIFICATE=yes`, and
`DB_NAME=ResourceIQ_DB` are present once each. The effective authentication
mode matches the dotenv value; process-level `DB_AUTH_MODE` and `DB_USER`
overrides are unset. The password is non-empty and was not displayed.

Because SQL Authentication is not selected in the saved `.env`, the required
configuration gate failed. No live connection, database permission check,
employee query, F01-F10 test, or regression suite was run in this attempt.
Correct the single `DB_AUTH_MODE` entry to `SQL` and repeat validation; do not
fall back to Windows Authentication.

### SQL-auth connection attempt (2026-12-20 12:59)

The configuration gate passed: the effective mode was SQL, the configured
username was `resourceiq_reader`, a non-empty password was present, encryption
was enabled, and the SEC-EX-01 certificate exception was scoped to the approved
local instance. The SQLAlchemy engine used a SQL UID and did not request
`Trusted_Connection`.

The live connection was rejected with SQLSTATE 28000 before a session identity
could be verified. No permission, view, employee, snapshot, or F01-F10 queries
were issued, and no Windows-authentication retry was made. Runtime acceptance
and downstream tests remain blocked; verify the SQL login is enabled and that
the local password matches the provisioned `resourceiq_reader` credential.

### Final acceptance retry

The local configuration gate passed: `DB_AUTH_MODE=SQL`,
`DB_USER=resourceiq_reader`, a non-empty password, `DB_NAME=ResourceIQ_DB`,
encryption enabled, and the SEC-EX-01 certificate-trust exception enabled only
for the approved local instance. These settings establish the requested
connection configuration, not successful TLS or database-session validation.

The SQL-authenticated connection again failed with SQLSTATE 28000 before the
server login or database principal could be verified. A secret-safe comparison
confirmed that the password literal then present in the working copy of
`database/create_runtime_identity.sql` matched the local `.env` value. The
literal was not emitted and the script was restored to its committed
placeholder; the SQL script was not executed. This does not establish that the
server-side login is enabled, mapped to `ResourceIQ_DB`, or provisioned with
that password.

No Windows-authentication fallback or retry was made. Since authentication
failed, no effective permissions, view access, encryption session status,
employee count, dataset consistency, or F01-F10 results could be verified.
The live integration test and regression suites were not run in this attempt.
T07 remains blocked pending DBA verification of the SQL login and its
database mapping, followed by a successful SQL-authenticated retry. Do not
proceed to T08.

### Final acceptance and regression validation (2026-12-20 13:25 IST)

The effective configuration was loaded from the repository's ignored `.env`:
`DB_AUTH_MODE=SQL`, `DB_USER=resourceiq_reader`, a non-empty password,
`DB_NAME=ResourceIQ_DB`, the approved local SQL Server instance,
`DB_ENCRYPT=yes`, and `DB_TRUST_SERVER_CERTIFICATE=yes`. The generated ODBC
connection used SQL UID authentication, included `Encrypt=yes`, and did not
include `Trusted_Connection`. No credentials or connection string were
recorded.

The live connection succeeded. `ORIGINAL_LOGIN()` and `SUSER_SNAME()` both
returned `resourceiq_reader`; `USER_NAME()` returned `resourceiq_reader` in
`ResourceIQ_DB`. The connection used the approved SEC-EX-01 local-only
certificate-trust exception. The client explicitly required encryption and
the connection succeeded. A separate `sys.dm_exec_connections.encrypt_option`
readback was inconclusive: SQLSTATE 42000, native error 371, because this
identity lacks `VIEW SERVER PERFORMANCE STATE`. No permission was expanded;
this denial does not grant access to data or change the ODBC encryption
setting.

#### Effective permissions

| Check | Result |
|---|---|
| `SELECT` on `dbo.emp_normalized` | Granted (`HAS_PERMS_BY_NAME` = 1) |
| `INSERT`, `UPDATE`, `DELETE`, `ALTER`, `CONTROL` on `dbo.emp_normalized` | Denied (`HAS_PERMS_BY_NAME` = 0 for each) |
| Direct `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `ALTER`, `CONTROL` on the nine underlying tables | Denied (`HAS_PERMS_BY_NAME` = 0 for each object/permission check) |
| Checked privileged server roles | Not a member; all `IS_SRVROLEMEMBER` results were 0 |
| Checked privileged/database-wide roles (`db_owner`, `db_datareader`, `db_datawriter`, `db_ddladmin`, and other administrative roles) | Not a member; all `IS_ROLEMEMBER` results were 0 |
| Effective server permissions from `sys.fn_my_permissions` | `CONNECT SQL`, `VIEW ANY DATABASE`; no administrative or DDL permission listed |
| Effective database permissions from `sys.fn_my_permissions` | `CONNECT`, `VIEW ANY COLUMN ENCRYPTION KEY DEFINITION`, `VIEW ANY COLUMN MASTER KEY DEFINITION`; no database DML or DDL permission listed |
| Individual `HAS_PERMS_BY_NAME` server-scope probes | Returned `NULL` and are inconclusive; the effective permission list and role checks above were also collected |

#### Dataset and F01-F10

The view returned 100 rows and 100 distinct employee IDs. Its 13 columns
matched the approved normalized-view contract. All row hashes, dataset
version, and the aggregate snapshot matched the local approved manifest
(`RESOURCEIQ-V1-SYN-001`, SHA-256
`7dc01fd78c7161328014d9f057fc3046544f7cf9e6ac4034e707f526a42fe461`).

The live integration test passed and compared exact ID sets with the unchanged
`tests/fixtures/expected_cases.json` oracle. A separate count comparison also
matched for every case:

| Case | Expected count | Actual count | Exact ID set |
|---|---:|---:|---|
| F01 | 8 | 8 | Match |
| F02 | 63 | 63 | Match |
| F03 | 11 | 11 | Match |
| F04 | 53 | 53 | Match |
| F05 | 13 | 13 | Match |
| F06 | 64 | 64 | Match |
| F07 | 10 | 10 | Match |
| F08 | 32 | 32 | Match |
| F09 | 1 | 1 | Match |
| F10 | 0 | 0 | Match |

#### Regression and hygiene

- Complete unit suite: **75 passed**.
- Applicable integration suite: **1 passed**, including F01-F10 and snapshot validation.
- `pip check`: **passed**, no broken requirements.
- `git diff --check`: **passed**.
- `.env`: ignored and untracked.
- A secret-safe scan found no configured password literal elsewhere in the
  repository workspace. `database/create_runtime_identity.sql` retains its
  password placeholder and matches the committed version.

No database identity, permission, schema, employee data, or gold fixture was
modified. This run satisfies the T07 technical validation gates.

### Owner acceptance closure (2026-12-20 13:35 IST)

Before recording acceptance, the direct underlying-table permission check was
rerun through the live SQL-authenticated connection. The effective login and
database principal were both `resourceiq_reader` in `ResourceIQ_DB`.
`HAS_PERMS_BY_NAME(..., 'OBJECT', 'SELECT')` returned 0 for each of the nine
underlying tables: `dbo.emp_master`, `dbo.emp_projects`,
`dbo.emp_project_evidence`, `dbo.emp_skills`, `dbo.emp_domains`,
`dbo.emp_leadership`, `dbo.emp_skill_evidence`,
`dbo.emp_domain_evidence`, and `dbo.emp_leadership_evidence`. These are
confirmed effective permission denials, not metadata-visibility `NULL`
results.

The project owner accepted the SQL-side encryption DMV readback limitation
(native error 371 for missing `VIEW SERVER PERFORMANCE STATE`) for this
local-development-only configuration. No additional server permission was
granted. The project owner formally accepted T07 on 2026-12-20. T08 is marked
**READY FOR IMPLEMENTATION** by owner direction; no T08 code or tests were
executed in this closure.
