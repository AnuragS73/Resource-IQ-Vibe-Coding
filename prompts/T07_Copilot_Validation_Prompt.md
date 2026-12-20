# GitHub Copilot execution prompt — T07 local SQL acceptance

Act as a Senior Python Developer, SQL Server Specialist and QA Engineer for ResourceIQ AI V1.0.

The project owner has explicitly approved SEC-EX-01, a local-development-only exception. Read T07_Security_Amendment.md, the existing approved specifications, prior T07 report, settings, SQL retrieval code, fixtures and tests before editing.

## Execute only T07 remediation and validation

1. Inspect the repository and identify affected specifications and configuration. Verify the target is the designated local SQL Server instance and contains only synthetic project data. Stop if this cannot be established.
2. Make the smallest necessary changes to support explicit local opt-in with Encrypt=True and TrustServerCertificate=True. Keep secure defaults (True/False respectively), reject the exception outside the local scope, and do not silently fall back. Use existing settings and connection factory. Do not expose credentials. If driver mode is incompatible, report and stop.
3. Update relevant tracked documentation and tests for the approved exception; preserve all unrelated requirements. Report exact paths and changes. Configure the ignored local settings only if necessary; never commit secrets.
4. Connect using the separate read-only runtime identity. Verify the effective configuration and encrypted session where supported. Report any verification permission limitation; do not elevate the runtime identity.
5. Verify ResourceIQ_DB, approved tables/view, schema, 100 distinct synthetic employee IDs and fixture reconciliation. If ingestion or objects are missing, stop and report the required owner action; do not create or populate them.
6. Verify effective read-only permissions using non-mutating checks, including applicable inherited permissions. Do not attempt source-data writes or grant privileges.
7. Run live F01–F10 against the existing independent gold sets. Report expected and actual employee IDs, counts, missing/extra IDs and PASS/FAIL for each. Do not alter expected results to match observed results. If gold sets are missing, report the blocker.
8. Run the complete existing unit suite, new configuration guard tests, pip check and git diff --check. Verify source data integrity against the approved snapshot or existing integrity mechanism. Check that local secrets are ignored.

## Restrictions

No T08 work, schema changes, data changes, privilege grants, dependency upgrades, unrelated refactoring, commits or pushes. Do not claim acceptance based on offline tests alone. Stop on an unmet prerequisite and report it rather than inventing results.

## Final report

Include root cause, approved exception and effective settings (redacted), local target verification, connection/encryption status, database objects and employee counts, read-only identity verification, F01–F10 expected/actual comparison, unit and configuration test results, integrity checks, changed files, commands executed, outstanding blockers and final status.

If every mandatory check passes, report T07 as READY FOR OWNER ACCEPTANCE and T08 as awaiting explicit owner acceptance. Otherwise report T07 NOT ACCEPTED and T08 NOT READY. Stop after T07.
