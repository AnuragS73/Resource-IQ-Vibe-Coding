# ResourceIQ AI V1.0 — SQL connectivity security amendment

- Proposed change identifier: SEC-EX-01
- Date: 20 December 2026
- Business authorization: Project owner explicitly approved Option B in ChatGPT.
- Implementation and verification status: Implemented and verified for the
  approved local synthetic-data environment; T07 accepted by the project owner
  on 20 December 2026. The owner accepted the SQL-side encryption DMV readback
  limitation (native error 371; no additional server permission granted).
- Scope: Local development and demonstration with synthetic data only.

## Change and rationale

Replace the strict certificate-validation requirement for the explicitly opted-in local development configuration only. Retain `Encrypt=True`; permit `TrustServerCertificate=True` for the designated local SQL Server instance. This addresses the reported untrusted certificate-chain blocker without requiring a trusted certificate for this environment. Encryption remains enabled, but server identity is not authenticated; interception or impersonation remains possible. Do not use this exception for remote, shared, production or real-employee-data environments.

## Configuration controls

- Keep `Encrypt=True` and `TrustServerCertificate=False` as secure defaults in tracked configuration examples. Permit the exception only through an explicit local configuration opt-in, restricted to the verified local instance. Fail closed outside that scope; never silently retry with weaker settings.
- Use the existing settings mechanism; do not introduce duplicate connection configuration. Confirm the effective driver options, without printing credentials or connection strings. If the driver uses strict encryption mode rather than ordinary mandatory encryption, stop and report the incompatibility rather than silently changing modes.
- Preserve separate read-only runtime credentials, parameterized queries, secret hygiene, and all existing data-integrity requirements. No schema or employee data changes are authorized by this amendment.
- Document the exception and risk in the environment and SQL retrieval documentation. Restore certificate validation when a trusted certificate becomes available or before use outside local development.

## Revised T07 acceptance gate

1. Confirm local-only target and explicit opt-in; verify encrypted live connection with the approved settings.
2. Verify required database objects, schema and exactly 100 distinct synthetic employee IDs against the approved fixture.
3. Verify the separate runtime identity and its effective read-only permissions without modifying source data.
4. Execute approved live F01–F10 scenarios and compare exact employee-ID sets and counts with existing independent gold sets; do not regenerate gold sets from actual results.
5. Run existing unit tests and new configuration guard tests; verify source integrity, secret hygiene and no unrelated changes.
6. Record actual results and outstanding failures. Project owner must explicitly confirm T07 acceptance before T08 execution.

Only the trusted-certificate prerequisite is superseded for the approved local scope. All other gates remain mandatory. No test or implementation is represented as completed by this amendment.

## Traceability

Apply this narrow exception to the existing security, environment and T07 acceptance specifications wherever strict certificate validation is required. PRD NFR-004 and other security and integrity requirements remain in force. Exact downstream document paths and revisions must be identified from the repository before editing; this standalone amendment does not claim those files have been updated.
