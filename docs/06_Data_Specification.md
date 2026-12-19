# ResourceIQ AI V1.0 — Data Specification
**Planning baseline 1.1 | 20 December 2026.** Approved-by-delegation design under 05_Decision_Register.md. This is a data contract and an independent fixture plan, not loaded records, DDL or generated employee data.

## 1. Source of truth and SQL data dictionary

Target database ResourceIQ_DB (actual instance/db access pending), dbo.emp_normalized. 100 synthetic profiles, EMP001 through EMP100 inclusive; one current immutable dataset_version on every row. Single consolidated profile store with nested JSON rather than multiple relational entities. No real employee identifiers, demographics, protected or salary features.

| Field | SQL type | Null | Rules |
|---|---|---|---|
| employee_id | VARCHAR(8) | No | PK; EMP001–EMP100 exact uppercase. |
| employee_name | NVARCHAR(100) | No | Fictional label; never unique key or scoring feature. |
| current_role_code | VARCHAR(40) | No | Canonical role below. |
| total_experience_months | SMALLINT | Yes | 0–600; NULL unknown. |
| skills_json | NVARCHAR(MAX) | No | JSON array of unique canonical skill entries. |
| projects_json | NVARCHAR(MAX) | No | JSON array of project/training objects. |
| domains_json | NVARCHAR(MAX) | No | JSON array of unique domain entries. |
| competencies_json | NVARCHAR(MAX) | No | JSON array of unique competency entries. |
| professional_summary | NVARCHAR(1500) | Yes | Source-authored factual synthetic summary only. |
| available_capacity_pct | TINYINT | Yes | Retained nullable for schema continuity; always NULL in V1. |
| availability_as_of | DATE | Yes | Always NULL in V1. |
| dataset_version | VARCHAR(40) | No | e.g. RESOURCEIQ-V1-SYN-001; immutable entire snapshot. |
| updated_at_utc | DATETIME2(0) | No | UTC load timestamp, fixed for fixture reproducibility. |

PK, valid scalar bounds, nonblank essential fields, JSON validity and paired nullability enforced in SQL where possible. Offline validator checks array root, nested strict types/enums, uniqueness, cross-array references, cohort count and status consistency; reject entire fixture on error. No runtime modification. Ensure SQL engine supports OPENJSON and database compatibility >=130. Availability requests return unsupported/unverified, not SQL filter or guessed capacity.

## 2. Canonical taxonomy

| Skill code | Recognized aliases / meaning | Core floor |
|---|---|---:|
| SQL | SQL, T-SQL, SQL development | 2 |
| FABRIC_SETUP | Microsoft Fabric setup, Fabric workspace configuration, Fabric capacity setup | 2 |
| FABRIC_GENERAL | Microsoft Fabric familiarity, general Fabric | Not qualifying as setup |
| GENAI_KNOWLEDGE | GenAI knowledge, generative AI knowledge | 1 |
| LLM_APP_DELIVERY | LLM application development, LLM-based application delivery | 2 |
| PYTHON | Python development | Explicit requests |
| POWER_BI | Power BI | Explicit requests |
| DATA_MODELING | Data modelling/modeling, dimensional modeling | Explicit requests |
| RAG | Retrieval augmented generation, agentic RAG | Explicit requests |

Exact uppercase enum codes. Use specific phrases before broad aliases. Never map LLM knowledge alone to application delivery; generic AI or ambiguous Fabric asks clarification if materially consequential. Skill level 1 documented knowledge, 2 applied delivery, 3 advanced ownership. Other skill codes not supported until approved taxonomy revision.

Roles: DATA_ANALYST, BUSINESS_ANALYST, BI_DEVELOPER, DATA_ENGINEER, AI_ENGINEER, DATA_SCIENTIST, PROJECT_MANAGER, CONSULTANT. Aliases are exact display labels with underscores normalized; PM means PROJECT_MANAGER; rank for PM does not require current title PM.

Domains: INSURANCE, RETAIL, BANKING, ASSET_MANAGEMENT, GAMING, OTHER_APPROVED. A domain code must be supported by project evidence; general technical training alone cannot establish domain skill. Level 1 exposure, 2 applied domain contribution, 3 domain ownership/deep demonstrated responsibility.

Competencies: DELIVERY_OWNERSHIP, TEAM_LEADERSHIP, STAKEHOLDER_MANAGEMENT. Level anchors are architecture §14.2 and decision register. Evidence type enum: SKILL, DOMAIN, TEAM_LEADERSHIP, DELIVERY_OWNERSHIP, STAKEHOLDER, OUTCOME. No salary, protected features, names, title stereotype or predicted performance inputs.

## 3. Strict nested JSON contracts and references

| Array/object | Members and types |
|---|---|
| skills_json item | skill_code string enum; evidence_status enum; level integer or null; evidence_refs array of unique strings |
| domains_json item | domain_code string enum; evidence_status, level, evidence_refs as above |
| competencies_json item | competency_code string enum; evidence_status, level, evidence_refs as above |
| projects_json item | project_id string P001–P999 unique per employee; title string nonempty <=150; domain_code and role_code enums; start_month/end_month YYYY-MM or null; duration_months nonnegative integer or null; evidence_items nonempty array |
| evidence_items item | evidence_id string E001–E999 unique across the employee profile; evidence_type enum; statement nonempty string max 1500 Unicode characters; optional structured source fact codes prohibited in V1 (canonical anchors are parent entries plus statements) |
| evidence_refs | String grammar PROJECT:Pnnn/EVIDENCE:Ennn. Resolve within owning employee only. Claim source may additionally be FIELD:employee_id, FIELD:employee_name, FIELD:current_role_code, FIELD:total_experience_months, FIELD:professional_summary; direct scalar sources cannot prove skill/domain/competency levels. |

No extra unknown keys, empty codes, invalid dates, or dangling/cross-employee references. A JSON array of [] means no recorded entry (unknown), never explicit absence. DOCUMENTED requires integer 1–3 and nonempty source links; DOCUMENTED_ABSENT requires integer 0 with explicit, corroborated source statements; UNKNOWN requires null and empty refs. If omitted code, treat unknown. Conflicting facts unresolved mean unknown; reject inconsistent fixture before load; broken source after load is integrity failure and cannot qualify as verified evidence. Runtime vector miss is not evidence absence. Dates use inclusive months when both start/end documented; cannot invent end date; overlapping project duration must not be summed into experience. Bounds and field/member ordering must be deterministic. Each project and evidence item is sorted by IDs; code arrays sorted by code, refs ascending; row fields in dictionary order. Canonical serialization UTF-8, Unicode NFC, JSON compact with no insignificant whitespace, date/time ISO-8601 UTC seconds, integers not floats, explicit null, canonical key sort for nested objects. SHA-256 over canonical row including fixed timestamp; chunk hash SHA-256 of normalized exact text plus separate metadata/version. No DB-generated timestamp surprises in load/readback.

## 4. Synthetic fixture design and independent gold cases

Seed 20261220; snapshot RESOURCEIQ-V1-SYN-001. Generate fictional professional profiles from this controlled specification; no actual employee records or model-generated numerical competency values. Below is a planned anchor truth table (not actual loaded rows). Filler ranges must follow the exact skill levels and not introduce other core skill entries; extra optional skills may be generated using documented evidence but cannot change expected core filters. For every positive/explicit absent level, generate a matching factual project/training source statement with correct type; curate and review independently before freezing. Level U = unknown, 0 = documented absence. Domain broad max is defined by actual source-backed levels; use an additional retail entry if needed to achieve broad max.

| ID | SQL | Setup | GenAI | LLM delivery | Insurance | Broad max | Delivery | Team | Stakeholder | Special role/evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| EMP001 | 2 | 2 | 1 | 3 | 3 | 3 | 3 | 2 | 2 | CONSULTANT, insurance ownership |
| EMP002 | 3 | 3 | 3 | 3 | 1 | 3 | 3 | 2 | 2 | AI_ENGINEER, technical ownership |
| EMP003 | 3 | 2 | 2 | 2 | 2 | 3 | 3 | 3 | 3 | PROJECT_MANAGER, retail ownership and insurance delivery |
| EMP004 | 2 | 2 | 1 | 2 | 2 | 2 | U | 2 | 2 | No documented delivery gate |
| EMP005 | 2 | 2 | 1 | 2 | 2 | 2 | 1 | 2 | 2 | Below documented delivery gate |
| EMP006 | 2 | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | Complete PM eligibility |
| EMP007 | 2 | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | Exact tie with 006 |
| EMP008 | 2 | 2 | 1 | 2 | U | 1 | 2 | 2 | 2 | Broad level 1; insurance unknown |
| EMP009 | 2 | U | 1 | 2 | U | U | U | U | U | FABRIC_GENERAL level 2 only |
| EMP010 | 2 | 2 | 2 | U | U | U | U | U | U | LLM knowledge only, not app delivery |
| EMP011 | 0 | 2 | 2 | 2 | U | U | U | U | U | Documented SQL absence |
| EMP012 | 2 | 2 | U | 2 | U | U | U | U | U | GenAI unknown |
| EMP013 | 2 | U | 2 | 2 | U | U | U | U | U | Setup unknown |
| EMP014 | 2 | 1 | 2 | 2 | U | U | U | U | U | Setup training only |
| EMP015–044 | 2 | U | U | U | U | U | U | U | U | 30 filler, FABRIC_GENERAL level 1 |
| EMP045–064 | 2 | U | 1 | U | U | U | U | U | U | 20 filler |
| EMP065–084 | U | U | 1 | U | U | U | U | U | U | 20 filler, FABRIC_GENERAL level 1 |
| EMP085–100 | 1 | U | U | U | U | U | U | U | U | 16 filler |

All unspecified roles can be assigned among approved roles except where explicitly pinned. Use plausible experience months and project dates; fields cannot contradict source evidence. All 100 availability values NULL. Confirm count 14+30+20+20+16 = 100. Include exact negative statement for 011 SQL absence; 009 generic Fabric, 010 LLM knowledge and 014 training do not establish required competency. For unknown-domain filler, internal training project may use OTHER_APPROVED as project context but no domain level is inferred. Validate before loading.

### Ten reference ID sets (derived by inspection of anchor table; actual record and independent SQL readback later)

EMP shorthand denotes leading-zero ID. Ranges inclusive. Unless explicit ANY, ALL; level floors as specified.

| Case | Predicate | Expected ID set | Count |
|---|---|---|---:|
| F01 | All four core | 001–008 | 8 |
| F02 | SQL >=2 | 001–010, 012–064 | 63 |
| F03 | Setup >=2 | 001–008, 010–012 | 11 |
| F04 | GenAI >=1 | 001–011, 013–014, 045–084 | 53 |
| F05 | LLM delivery >=2 | 001–009, 011–014 | 13 |
| F06 | SQL >=2 OR Setup >=2 | 001–064 | 64 |
| F07 | SQL >=2 AND Setup >=2 | 001–008, 010, 012 | 10 |
| F08 | SQL >=2 AND GenAI >=1 | 001–010, 013–014, 045–064 | 32 |
| F09 | Core + verified Insurance >=3 | 001 | 1 |
| F10 | Core + explicit excluded set all of 001–008 | Empty | 0 |

F10 also usable as scoped fixture with authorized scope 009–014 and unchanged core hard filters. Require independent source inspection and reference SQL at T05/T06; do not generate expected IDs from application retrieval.

### Core rank and reassessment controls

Weights from 05_Decision_Register.md. Exact rational calculation, display two decimals. PM gate failures stay in evaluated P as not eligible/insufficient.

| ID | Default broad-domain score | Insurance-first (scope C) | Technical-first (C, insurance retained) |
|---|---:|---:|---:|
| EMP003 | 93.75 | 87.50 | 89.17 |
| EMP002 | 90.00 | 70.00 | 83.33 |
| EMP001 | 81.67 | 86.67 | 80.00 |
| EMP006 | 64.58 | Not in C | Not in C |
| EMP007 | 64.58 | Not in C | Not in C |
| EMP008 | 59.58 | Not in C | Not in C |
| EMP004 | Not scored (unknown gate) | Not in C | Not in C |
| EMP005 | Not eligible (level 1 delivery) | Not in C | Not in C |

Five independent priority cases: S01 default P top 3 EMP003,002,001 (comparison C=those three); S02 insurance C order 003,001,002 (no direct rank delta to P scope); S03 technical C order 003,002,001 (compare same C scenario scores); S04 scope 006,007 retains exact tie and rank order across priorities (ID presentation only); S05 scope 008 with insurance target and explicit weights 40/0/30/15/15 is rankable at 63.33; with insurance weight positive it is Not scored. This validates zero-weight unknown treatment without weakening gates. Additional controls: 008 insurance positive weight with unknown -> not scored, remains in evaluated population; zero insurance weight doesn't waive gates; 004 unknown delivery remains insufficient even if delivery weight zero; 005 remains not eligible; exact ties vs rounded distinct scores.

### Ten context cases for acceptance fixture

1. Discovery P=001–008; S=P and R=P.
2. Rank P; T=003,002,001; P/S unchanged.
3. Compare “their” C=T; R=C; no rerank.
4. Insurance-first C remains same; order 003,001,002.
5. Technical-first C remains same; order 003,002,001.
6. “Add 2 to these three” without choice: clarify, no state change.
7. “Add 2 in ID order” to C: adds 004/005; expanded shortlist, clear invalid prior rankings.
8. From same initial C, “add 2 by PM suitability”: 006/007 tied; 004/005 excluded for PM, 008 lower.
9. Shortlist reset clears scope/eval/evidence/clarification/work; history and filters retained. “Rank them” asks scope. Full reset new thread clears all.
10. Simulated SQL, vector, model intent and stale errors preserve last_success; if only synthesis unavailable, valid deterministic template may commit; another session never sees this context.

### Retrieval and source-quality probes

Ten labeled probes: SQL evidence EMP001; setup EMP002; GenAI EMP001 training; LLM app EMP002 ownership; insurance EMP001 responsibility; insurance EMP003 applied work; team leadership EMP003; stakeholder EMP003; delivery EMP006; SQL absent EMP011. Annotate exact generated source item IDs before indexing. At least 9 of 10 scoped top-k searches retrieve a labeled relevant passage at k<=5, target initial k=3; report Recall@k and all failed cases, tune with a separate regression probe set. All required rubric source refs must remain exact independently of search; no ID/version leakage. Broader-scope stress test never truncate candidate population, group display not authoritative IDs.

No current dataset hash, SQL rows, Chroma index, provider results or measured test performance are represented. T04 formalizes validator/DDL; T05 creates the actual fixture and independently reviewed gold manifest, then T06 loads only the authorized synthetic DB.
