# ResourceIQ AI V1.0 — Hybrid data model addendum

**Revision:** 1.2 physical storage change | **Date:** 20 December 2026  
**Authority:** Project owner explicitly selected Option B and requested implementation artifacts. This addendum supersedes only the single-physical-table decision in BD-11 / AD-01 and the corresponding physical-model language in the PRD, architecture, T04–T07 and 06_Data_Specification.md. It does not change the business data/eligibility/rubric contract, authorize live database access, attest acceptance of T03, or declare Phase 2 complete.

## 1. Reconciliation against the adopted baseline

Sources reviewed: project source 01_PRD.md (FR-002, FR-005–008, FR-011–022, FR-025, FR-028, NFR-003–005); 06_Data_Specification.md planning baseline 1.1, §§1–4; 05_Decision_Register.md BD-01–04, 07, 11, 15 and AD-01, 02, 08, 10, 13; 02_System_Architecture.md §§4, 14; 03_Implementation_Specification.md T04–T06.

| Baseline | Adopted change / retained decision |
|---|---|
| Physical dbo.emp_normalized table with four JSON arrays | Replace physical table with dbo.emp_normalized read-only consumption view. The view has the identical 13 fields and employee grain. |
| 100 unique synthetic EMP001–EMP100 | Retained without change. |
| Fixed seed 20261220 and RESOURCEIQ-V1-SYN-001 | Retained. Fixed timestamp 2026-12-20T00:00:00Z chosen for reproducibility. |
| Frozen roles, skill/domain/competency/evidence enums | Retained exactly. No new unapproved catalogue values. |
| Four hard skill floors SQL 2, FABRIC_SETUP 2, GENAI_KNOWLEDGE 1, LLM_APP_DELIVERY 2 | Retained; exact eight matching employees, 001–008 (not the earlier proposed 12). |
| Project and evidence IDs, locators and status/level rules | Retained; enforced relationally by PK/FK and by offline validation. |
| Availability deferred | Both fields remain NULL; no capacity filter. |
| PM gates/weights/ties and uncertainty policy | Retained; fixture-only arithmetic cross-check, not production scoring. |
| SQL source of truth; Chroma derived from SQL view | Retained; no duplicate materialized employee profile in SQL. |
| SQL Server and ODBC compatibility | View uses STRING_AGG (SQL Server 2017+, compatibility >=130). SQL Server 2019 satisfies this target, actual engine unverified. |
| Planning versus execution gates | T04–T06 code prepared as a standalone reference bundle; local repo integration, T03 acceptance, DBA review, SQL execution and runtime proof remain pending. |

The previously suggested experience years per skill, allocations, extra domains, salary/HR fields and numeric suitability score columns are intentionally omitted to preserve the frozen logical contract. Physical names use emp_leadership for the three canonical competency codes; the public field remains competencies_json. Evidence is normalized through four extra tables rather than duplicated as arbitrary text in each skill/domain/leadership row.

## 2. Physical model and cardinalities

| Physical table | Grain / primary key | Parent / relationship |
|---|---|---|
| emp_master | employee_id | One root record per employee |
| emp_projects | employee_id, project_id | One employee to many project engagements |
| emp_project_evidence | employee_id, project_id, evidence_id | One engagement to many source statements; evidence_id unique per employee |
| emp_skills | employee_id, skill_code | One employee to many canonical skill facts |
| emp_domains | employee_id, domain_code | One employee to many canonical domain facts |
| emp_leadership | employee_id, competency_code | One employee to many canonical leadership/delivery/stakeholder facts |
| emp_skill_evidence | employee_id, skill_code, project_id, evidence_id | Many-to-many link from skill fact to evidence |
| emp_domain_evidence | employee_id, domain_code, project_id, evidence_id | Many-to-many link from domain fact to evidence |
| emp_leadership_evidence | employee_id, competency_code, project_id, evidence_id | Many-to-many link from competency fact to evidence |

The physical fact tables store canonical level and evidence_status, not PM suitability score. Every documented level has source links; UNKNOWN rows have no links; absent level 0 requires explicit negative source support. A missing code means unknown. Cross-employee references are prevented by compound foreign keys. The offline validator additionally checks source type, code, level, domain and explicit absence, ordering, duration, canonical snapshot and all anchor controls. Reference statements are deliberately templated synthetic evidence; independent owner review remains required.

Relationship sketch:

    emp_master 1 ──< emp_projects 1 ──< emp_project_evidence
         │                                      ▲
         ├──< emp_skills     1 ──< emp_skill_evidence
         ├──< emp_domains    1 ──< emp_domain_evidence
         └──< emp_leadership 1 ──< emp_leadership_evidence

    All relational sources → dbo.emp_normalized (1 row/employee)
                           → read-only SQL retrieval + SQL-derived RAG

No separate normalized skill catalogue table is required at this scale; canonical enum values are bounded by SQL checks and config taxonomy. Dates are stored as YYYY-MM for projects; experience as months (not approximate years). No domain or competency is inferred merely from being on a project. Prior engagements add comparison context, not additional undocumented levels.

## 3. Public SQL view contract (unchanged)

Field order: employee_id VARCHAR(8), employee_name NVARCHAR(100), current_role_code VARCHAR(40), total_experience_months SMALLINT, skills_json NVARCHAR(MAX), projects_json NVARCHAR(MAX), domains_json NVARCHAR(MAX), competencies_json NVARCHAR(MAX), professional_summary NVARCHAR(1500), available_capacity_pct TINYINT, availability_as_of DATE, dataset_version VARCHAR(40), updated_at_utc DATETIME2(0).

The four JSON arrays are assembled on demand by correlated subqueries, not by multiplying one-to-many joins. Empty arrays remain [] and null-valued members are retained explicitly. Only dbo.emp_normalized is granted to the runtime principal; underlying tables are for controlled offline loading and audit.

The employee view is not physically constrained with a PK, but its unique row grain follows from emp_master's primary key. Change object type checks from U (table) to V (view). SQL retrieval remains read-only SELECT and OPENJSON with the original code/status/level rules.

For canonical hashes, treat the four NVARCHAR fields as parsed native arrays (not double-encoded quoted strings), field order per dictionary, nested object keys sorted, array order deterministic, compact UTF-8 Unicode NFC and exact UTC timestamps. Manifest records per-row hashes plus SHA-256 of newline-delimited canonical rows in ID order (no trailing newline). Comparison occurs after parsing SQL JSON, so display spacing/escaping emitted by SQL Server does not alter the hash.

## 4. Generated snapshot and scenario coverage

The generator's fixed reference fixture was generated twice and checked byte-for-byte. The delivered data contains 100 employee rows, 177 engagements, 573 source evidence statements, 366 skill facts, 11 domain facts, 24 competency facts, 364 skill links, 10 domain links and 23 leadership links. These are actual offline file counts, not SQL counts.

| Control | Exact expected behavior |
|---|---|
| Core F01 | EMP001–EMP008 exactly (8) |
| Generic Fabric | EMP009 does not satisfy setup floor |
| LLM training | EMP010 does not satisfy app delivery |
| SQL absent | EMP011 documented zero, not missing |
| Unknown GenAI / setup | EMP012 / EMP013 do not qualify |
| Fabric training | EMP014 setup level 1, below required 2 |
| PM gates | EMP004 insufficient delivery evidence; EMP005 below delivery threshold |
| Default top 3 | EMP003, EMP002, EMP001 |
| Insurance-first on the same three | EMP003, EMP001, EMP002 |
| Technical-first on the same three | EMP003, EMP002, EMP001 |
| Tie control | EMP006 / EMP007 exact tie; employee ID presentation only |
| Missing insurance | EMP008 not scored with positive insurance weight; with approved zero weight, 63.33 |
| Expansion | Explicitly selected within P; no silent relaxing of eligibility |
| Availability | All NULL |

The fixture data and reference tests are not an agent or a staffing decision. Context gold cases and RAG probe labels are acceptance inputs for future tasks; RAG retrieval and conversational state have not been run.

## 5. Implementation dependencies and acceptance

| Task | Package artifacts | Acceptance |
|---|---|---|
| T04 | database/schema.sql, create_view.sql, config/skill_taxonomy.json, validator | 22 offline tests cover contract and fixture together; live SQL DDL validity and constraint rejection still need local execution. |
| T05 | scripts/generate_synthetic_data.py, data/synthetic/, tests/fixtures/, reference_queries.sql | 100 unique IDs, exact 10 reference filter sets, score fixtures, deterministic hashes, evidence references; passed offline. Owner independent source and gold review pending. |
| T06 | scripts/load_employee_data.py, permissions.example.sql, docs/data_load.md | Dedicated empty database; rollback probe and successful atomic load; compare exact UTC profile hashes and independent SQL gold IDs; verify runtime permissions. Not executed. |
| T07 onward | No implementation in this bundle | Existing logical contracts maintained; read-only app/Chroma development after preceding gates. |

Risk: expanded table count introduces a small implementation overhead; complex view is acceptable at 100 employees but should not be generalized to production. Existing repository and Windows venv have not been inspected or modified. Preserve all existing planning documents and merge this addendum into the repo via reviewed changes. Any existing physical emp_normalized table or other target object is a hard stop, not an implicit migration.

**Review note:** user selected hybrid storage; choices made here are normalized evidence-link tables, the deterministic timestamp, fictional labels and synthetic histories, parsed-array hash encoding and SQL Server 2017 minimum. These are implementation defaults, not newly authorized application features. No protected, salary or real employee data was used.
