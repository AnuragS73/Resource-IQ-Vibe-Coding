# ResourceIQ AI — System Architecture Specification

| Document control | Value |
|---|---|
| Product | ResourceIQ AI — Conversational Agentic RAG for Workforce Decision Intelligence |
| Product version | V1.0 |
| Document | 02_System_Architecture.md |
| Date | 19 December 2026 |
| Status | Revision 1.1 — planning baseline adopted; local verification pending |
| Source | 01_PRD.md (project source, reviewed in full) and ResourceIQ AI project instructions |
| Delivery model | Local Vibe Coding mini project; planning in ChatGPT Projects, implementation in VS Code with GitHub Copilot |

**Revision 1.1 — 20 December 2026:** The owner delegated planning decisions to the assistant. Adopted policies are recorded in `05_Decision_Register.md`, the frozen data contract and independent fixture plan are in `06_Data_Specification.md`, and the unresolved actual environment gates and safe execution checklist are in `07_Environment_Verification.md`. These three companion documents govern any earlier draft language. No live service, local dependency lock, DB load or application test is claimed.

**Purpose:** Define an implementable technical design, interfaces, data contracts, and test gates. This is not application implementation code. No real employee data, infrastructure provisioning, database creation, API calls to Groq, or test execution are represented as completed.

## 1. Architecture overview

### 1.1 Problem and design principles

ResourceIQ AI supports a consulting manager's conversational search for suitable synthetic employees, project-manager ranking, comparison of professional histories, and reassessment when domain or technical priorities change. It recommends candidates for human consideration; it never assigns employees or makes employment decisions.

- **SQL Server is authoritative.** All employee facts, exact skills, evidence-bearing experience and availability originate in one consolidated table, `emp_normalized`, with exactly 100 synthetic employee profiles.
- **Hybrid RAG is SQL-first.** Exact eligibility is computed by SQL; semantic retrieval finds the qualitative evidence that explains candidates within that set. Vector similarity is not proof of qualification or a suitability score.
- **Agentic orchestration is bounded.** LangGraph coordinates intent-specific paths and maintains conversational state. Groq interprets natural language and optionally synthesizes grounded explanations. No autonomous tool loops or free-form SQL agents.
- **Scoring is deterministic.** Explicit business rules, evidence mappings, weights, coverage checks and tie-breaking produce reproducible results. The LLM cannot generate or override numeric scores.
- **One local application.** A Streamlit process hosts the graph, retrieval services and scoring logic. SQL Server is accessed through the local/network database connection; Chroma persists locally. Separate APIs, microservices, queues, GPU infrastructure and enterprise identity are unnecessary.
- **State and evidence are distinct.** Conversation state records candidate membership and decisions; SQL contains profile truth; Chroma contains a rebuildable derived index.

### 1.2 Logical layers and trust boundaries

| Layer | Responsibilities | Source of authority |
|---|---|---|
| Presentation | Streamlit chat, history, filters/weights summary, result tables, citations, explicit reset controls | Last validated graph output |
| Intent and workflow | Interpret requests, resolve scope, route and stage state updates | LangGraph state and validated intent |
| Structured retrieval | Exact matching, profile hydration, version checks | SQL Server |
| Qualitative retrieval | LangChain documents, local embeddings, Chroma search constrained by employee IDs | Retrieved evidence verified against SQL |
| Decision logic | Role eligibility, rubric mapping, weighted ranking, comparison, change explanation | Deterministic policies and current profile facts |
| Validation and rendering | Check scope, evidence, scores, errors; publish advisory output | Validated result only |
| Offline data preparation | Generate synthetic fixtures, authorized load, index rebuild, reconciliation | Approved versioned dataset |

### 1.3 Runtime vs offline execution

The main application has read-only database credentials. Dataset generation/loading and Chroma rebuild are explicit offline maintenance operations with separate permissions. The app must not write employee data or re-index automatically on each chat turn. The application is designed for a static demo dataset, with deliberate versioned refreshes.

### 1.4 Scope and PRD alignment

Supports FR-001–FR-029 and UC-01–UC-07, including shortlist expansion/reset and conditional availability. Scope excludes real profiles, onboarding portal, HRMS, production authentication, Power BI, predictive workforce planning, salary optimization, durable cross-session history and automatic staffing actions. No external employee or web data retrieval is required. See Appendix A for traceability.

## 2. Technology stack and justification

| Technology | Role | Justification / boundary |
|---|---|---|
| Python | Application, data pipeline and deterministic business logic | Single language for mini-project |
| SQL Server | Employee system of record | Exact SQL predicates, constraints, stable IDs, structured JSON support |
| SSMS | Developer administration and independent reference-query verification | Not an application runtime dependency |
| SQLAlchemy + pyodbc + Microsoft ODBC Driver | SQL connectivity and parameter binding | Use SQL Server dialect; fixed, allowlisted read queries; no model-produced SQL |
| Pandas | Offline generation checks, test analysis and result formatting | Not the authority for eligibility; SQL owns filtering |
| LangChain | Document objects, embedding/vector integrations, prompt and structured response adapters | Composes retrieval and grounded generation |
| Hugging Face Sentence Transformers | Local textual embeddings | CPU-friendly for small dataset; model identity/version must be pinned |
| ChromaDB | Local persistent vector index | Rebuildable search index with document metadata |
| Groq | Hosted LLM inference | One configured model/client for intent and evidence-grounded synthesis |
| LangGraph | Explicit state machine and conditional routing | Supports intentional multi-turn workflows without independent agent swarms |
| Streamlit | Local interactive frontend | Chat input, tables and session-scoped UI; simple demo |
| Pytest | Unit, fixture-based integration and regression tests | Tests deterministic layers independently of API availability |
| Git / GitHub | Version control, planning docs, fixtures, review | No secrets or live database artifacts committed |

No additional hosted service (including Hugging Face hosted inference or Chroma Cloud) is required by this architecture. A public embedding model can be downloaded once and used locally, subject to access, licensing and cache availability.

## 3. Technology version compatibility

### 3.1 Compatibility register (no unverified version pins)

Target Python 3.12 x64, ODBC Driver 18, Groq openai/gpt-oss-120b, local sentence-transformers/all-MiniLM-L6-v2 and local Chroma are adopted subject to T02 probes. Exact package releases, actual Python patch, OS/architecture, SQL instance, model revision, entitlement and installed ODBC driver are **UNVERIFIED**; see 07_Environment_Verification.md. Do not copy dependency versions from another project; even if individually installable, combinations may conflict. The proposed baseline requires SQL Server features compatible with JSON querying through OPENJSON: SQL Server 2016-or-later feature support and database compatibility level at least 130 for the planned design [R1]. The actual engine version/edition must be checked; SSMS version does not identify the server version.

| Item | Planned dependency / compatibility check | Status |
|---|---|---|
| Python | Select a supported minor and patch release after checking all direct dependencies and available wheels; favor a common supported 64-bit runtime | TBD |
| SQL Server + SSMS | Verify actual SQL Server engine, edition, instance, database compatibility >= 130, Unicode/JSON support, authentication and connectivity; SSMS is separate | Minimum feature requirement defined; environment TBD |
| Microsoft ODBC Driver for SQL Server | Select a supported installed driver matching OS/architecture; verify TLS/certificate and authentication settings | TBD |
| SQLAlchemy, pyodbc | Verify SQL Server `mssql+pyodbc` dialect, driver discovery, bound parameters, query timeouts and result types [R2] | TBD |
| LangChain, langchain-core, LangGraph, checkpoint packages | Resolve together, verify typed structured output integration, graph compilation, conditional edges and supported in-memory checkpointer/thread IDs | TBD |
| langchain-groq + compatible Groq SDK | Confirm model availability/account entitlement, structured output mode or parsable JSON fallback, context limits, quotas, timeouts and retries | TBD |
| langchain-huggingface, sentence-transformers | Verify adapter and CPU embedding; resolve compatible torch, transformers, tokenizer and NumPy dependencies; pin model revision | TBD |
| langchain-chroma, chromadb | Verify persistent local client, insertion/query, embedding dimension, metadata filtering and reopening after restart | TBD |
| Pandas | Verify SQLAlchemy read compatibility, JSON handling and dependency resolution with NumPy | TBD |
| Streamlit | Verify chat widgets, session state, rerun behavior, cached resources and separate browser sessions | TBD |
| Pytest | Verify selected runtime, fixture support and clean test run | TBD |
| Git | Installed CLI and repository access | TBD |

LangChain documents distinct Groq, Hugging Face and Chroma integrations [R3]. Choose the matching integration packages only once compatibility is confirmed. Do not mix deprecated imports with newer package APIs. The LangGraph in-memory checkpointer is the proposed session persistence mechanism [R4].

### 3.2 Version selection and verification gate

1. Record developer OS, architecture, Python runtime, database engine/version, compatibility level, SSMS and ODBC driver.
2. Create a clean project virtual environment. Select candidate releases from maintained package metadata and official compatibility guidance; inspect transitive dependency resolution.
3. Install the complete dependency set together; run dependency conflict checks and import smoke tests.
4. Verify read-only SQL connection, exact JSON skill query, Unicode handling, local embedding of representative texts, Chroma add/query with scoped metadata, and a Groq structured-output round trip.
5. Compile the graph; exercise discovery followed by a contextual turn using a session thread. Verify Streamlit rerun and isolated sessions.
6. Run tests, record actual resolved versions and known limitations in the README; commit tested direct dependencies and a reproducible dependency lock/snapshot. Do not claim compatibility until these checks pass.

**Blocking decisions:** Runtime versions, database connection details, Groq API credential/model, local embedding model/revision, and Chroma storage configuration must be resolved before the corresponding implementation tasks can be marked ready.

## 4. SQL Server table structure, data types and constraints

### 4.1 Logical design

One row per employee, with typed relational fields and bounded structured JSON arrays for repeatable skills, projects, domains and evidence. The name `emp_normalized` is fixed by the PRD. This is intentionally a consolidated profile table with JSON child structures, not a fully third-normal-form production HR database. A normalized multi-table design is deferred. No second source-of-truth table, external CV or vector-generated profile is needed.

Adopted schema-qualified name: `dbo.emp_normalized` in target ResourceIQ_DB; actual database/connection pending verification. The complete frozen nested contract/allowlists and gold fixture plan are in 06_Data_Specification.md. All employees are synthetic. The table contains professional, job-relevant attributes only.

### 4.2 Physical data dictionary (adopted; see full data contract)

| Column | SQL Server type | Nullability | Constraint / meaning |
|---|---|---|---|
| employee_id | VARCHAR(8) | NOT NULL | Primary key; canonical synthetic ID such as EMP001; loader enforces format EMP001–EMP100 |
| employee_name | NVARCHAR(100) | NOT NULL | Fictional display name; nonblank; not a unique key |
| current_role_code | VARCHAR(40) | NOT NULL | Allowlisted role taxonomy, e.g. DATA_ANALYST, DATA_ENGINEER, AI_ENGINEER, PROJECT_MANAGER |
| total_experience_months | SMALLINT | NULL | Nonnegative; proposed upper bound 600; NULL = unknown |
| skills_json | NVARCHAR(MAX) | NOT NULL | Valid JSON array; each entry has one canonical skill code and evidence status/level |
| projects_json | NVARCHAR(MAX) | NOT NULL | Valid JSON array; project duration, role, responsibilities, domain, outcomes and evidence statements |
| domains_json | NVARCHAR(MAX) | NOT NULL | Valid JSON array; canonical domain codes, documented status and level with source references |
| competencies_json | NVARCHAR(MAX) | NOT NULL | Valid JSON array of job-relevant leadership/delivery/stakeholder evidence statuses and levels |
| professional_summary | NVARCHAR(1500) | NULL | Optional source-authored factual summary; not used to invent rubric facts |
| available_capacity_pct | TINYINT | NULL | Always NULL in V1 under BD-07; no capacity filter |
| availability_as_of | DATE | NULL | Always NULL in V1 under BD-07 |
| dataset_version | VARCHAR(40) | NOT NULL | Same immutable snapshot identifier on all 100 rows |
| updated_at_utc | DATETIME2(0) | NOT NULL | UTC timestamp of authorized load/refresh; not employee activity |

Database-level constraints: primary key, nonblank essential scalar fields, known role codes if finalized, bounded scalar numeric ranges, joint availability nullability, and JSON validity checks for four JSON columns. JSON syntax validation alone does not guarantee array root, nested field types or uniqueness; the offline schema validator enforces those. Exactly 100 rows, uniform dataset version, cross-array references and semantic consistency are dataset-level acceptance checks, not claims that simple SQL CHECK constraints enforce them.

Use the PK for rehydration and optional indexed scalar role field if justified; no specialized JSON indexes necessary at 100 rows. Store structured JSON as Unicode text to avoid relying on newer native JSON types. Keep field names and canonical codes case-normalized; exact equality comparison is on canonical codes, not display labels or substring matching.

### 4.3 Canonical structured skill taxonomy

| Canonical code | Meaning | Example alias (controlled) | Proposed mandatory minimum for UC-01 |
|---|---|---|---|
| SQL | SQL query and relational data work | T-SQL, SQL development | Applied (level 2) |
| FABRIC_SETUP | Microsoft Fabric environment/workspace/capacity configuration evidence | Fabric setup, Fabric workspace configuration | Applied (level 2) |
| FABRIC_GENERAL | General Fabric knowledge or non-setup work | Microsoft Fabric familiarity | Does not qualify for FABRIC_SETUP |
| GENAI_KNOWLEDGE | Generative AI understanding | GenAI, generative AI knowledge | Knowledge (level 1) |
| LLM_APP_DELIVERY | Contribution to building/delivering LLM applications | LLM application development, LLM-based application experience | Applied (level 2) |
| PYTHON | Python development | Python programming | Only when requested |
| POWER_BI | Power BI / BI delivery | Power BI | Only when requested |
| DATA_MODELING | Data modeling | Dimensional modeling | Only when requested |
| RAG | Retrieval-augmented generation experience | Agentic RAG, retrieval augmented generation | Only when requested |

Aliases are maintained in one versioned configuration shared by intent parsing, loading, validation and tests. Use longest/specific phrase matching (e.g., Fabric setup before general Fabric) plus validated LLM interpretation; ambiguous phrases such as “AI experience” prompt clarification if materially consequential. The mapping from generic “LLM knowledge” to LLM_APP_DELIVERY is prohibited. New or unmapped codes cannot be invented by the LLM. Taxonomy and exact field/locator contracts are adopted in BD-01/BD-11 and 06_Data_Specification.md.

### 4.4 Nested JSON contracts (data shape, not implementation)

For all skill, domain and competency entries: one unique canonical code per array; status is one of DOCUMENTED, DOCUMENTED_ABSENT, UNKNOWN. Level must be an integer 1–3 for DOCUMENTED, exactly 0 for DOCUMENTED_ABSENT, and null for UNKNOWN. An omitted code means UNKNOWN, not absence. Explicit absence requires source evidence stating lack of relevant exposure; lack of a matching passage is insufficient. The generator creates evidence facts, not model predictions.

| JSON column / object | Required object members | Validation |
|---|---|---|
| skills_json | skill_code (string), evidence_status (enum), level (integer/null), evidence_refs (array of strings) | Levels: 1 observed knowledge/training, 2 documented hands-on application, 3 documented ownership/advanced delivery. Level meanings applied using evidence rules; code uniqueness per employee. |
| projects_json | project_id (string), title (string), domain_code (string), role_code (string), start_month (YYYY-MM or null), end_month (YYYY-MM or null), duration_months (integer/null), evidence_items (array) | Project ID unique within employee, start <= end if both known, duration consistent with dates/convention (inclusive months); no invented end date for ongoing/unknown work. Domains/roles allowlisted. |
| projects_json.evidence_items | evidence_id (string), evidence_type (enum), statement (string) | Stable ID within profile, evidence type allowlisted (e.g., SKILL, DOMAIN, TEAM_LEADERSHIP, DELIVERY_OWNERSHIP, STAKEHOLDER, OUTCOME); nonblank factual statement. Positive/negative status must be supported by statement. |
| domains_json | domain_code (string), evidence_status, level (integer/null), evidence_refs | Level 1 training/exposure, 2 active domain project contribution, 3 domain ownership/deep demonstrated responsibility; e.g., INSURANCE, RETAIL, BANKING, ASSET_MANAGEMENT, GAMING, OTHER_APPROVED |
| competencies_json | competency_code (string), evidence_status, level (integer/null), evidence_refs | Codes DELIVERY_OWNERSHIP, TEAM_LEADERSHIP, STAKEHOLDER_MANAGEMENT; criterion-specific anchors in section 14 |
| evidence_refs | Array of source references PROJECT:Pnnn/EVIDENCE:Ennn within employee; reserved FIELD: scalar references only for scalar claims; see 06_Data_Specification.md | Every DOCUMENTED / DOCUMENTED_ABSENT entry links to one or more same-employee source statements; no dangling references, no cross-employee pointers; UNKNOWN has empty evidence_refs |

Use `[]` to represent no structured entries; missing knowledge remains unknown. Individual project months and total experience need not sum (parallel engagements possible); do not double-count overlap. Avoid invented quantitative outcome metrics. Where a skill or competency is gained outside client projects, use a clearly named synthetic training/internal initiative record under projects_json with explicit evidence; this keeps the reference model consistent. Free text is only factual narrative derived from the approved synthetic fixture.

### 4.5 Exact SQL matching

Parse `skills_json`, `domains_json` and `competencies_json` via typed OPENJSON projections, then compare allowlisted code, DOCUMENTED status and minimum level. For an ALL-skills request, require one qualifying entry for **each distinct required code** (relational division or conjunction of parameterized existence predicates). ANY mode is allowed only by explicit request. Deduplicate required codes before building predicates, and return each employee ID once. Include appropriate role/domain, experience, capacity and scope constraints via parameterized comparisons. No LIKE or semantic match for mandatory skill tests. Do not match unknown/absent codes. The application can surface unknown-evidence counts separately without adding such employees to the eligible set.

No DDL, synthetic INSERT statements, or query implementation is included here.

## 5. Synthetic employee data generation strategy

### 5.1 Generation plan

Create a deterministic fixture-generation workflow in Python with a fixed, recorded random seed and curated scenario anchors. Generate 100 entirely fictional profiles across data engineering, AI, analytics, BI, delivery/project management and consulting roles; distribute across several industries. Preserve stable IDs across dataset versions where the synthetic employee remains the same. Fictional names are labels only, never scoring features.

Build source evidence statements alongside project and competency codes. Assign levels by direct evidence anchors, not names, title stereotypes, or automated LLM estimates. Ensure all levels and timestamps are plausible and consistent. Validate referential integrity and exact taxonomy before loading. Generate clear training vs applied vs owner examples and both confirmed absence and unknowns.

### 5.2 Controlled fixtures and answer keys

| Scenario cohort | Designed property |
|---|---|
| All-four-skill eligible set | Several employee IDs meet every UC-01 minimum; at least three eligible PM evaluation candidates with complete evidence |
| Near matches | Generic Fabric only; SQL absent; GenAI knowledge with no LLM delivery; unknown setup; only training where hands-on is required |
| Contrast group within eligible set | Insurance-heavy vs technical-depth-heavy candidate, with comparable leadership evidence; deterministic weights produce an expected change or explicit unchanged ranking |
| PM evidence variations | Technical expert without leadership ownership; project lead with documented evidence; unknown stakeholder/ownership evidence |
| Ties and scarcity | Equal scores/coverage, fewer than requested top N, confirmed absence distinct from unknown |
| Expansion | Eligible but unshortlisted employees within the discovery pool, and if a deliberately narrow initial scope is used, eligible employees outside the pool |
| Availability (deferred) | Known capacity including zero, current vs outdated dates, unknown capacity |
| Negative / clarification | Impossible criteria, mixed intent, noncanonical aliases, uncertain references |

Prepare a frozen fixture manifest listing seed, schema/taxonomy version, dataset version and expected results for named queries. Create reference expected ID sets via independently reviewed SQL and hand-calculated PM score fixtures, not output of the implementation under test. Define exact cohort sizes and IDs after data design; no candidate results are asserted yet.

### 5.3 Data quality release gate

100 rows, 100 stable unique IDs, a single dataset version, valid scalar ranges, JSON structure and types, unique canonical codes, resolvable and semantically consistent evidence references, no actual personal data, all anchor scenarios represented, and expected results independently reviewed. Fail the load if any mandatory check fails. Keep the approved fixture data and manifest versioned; do not overwrite it during runtime.

## 6. Data ingestion pipeline

### 6.1 Initial preparation (offline)

1. Freeze schema/taxonomy/rubric versions and curated scenario plan.
2. Generate synthetic records plus answer-key manifest.
3. Validate JSON contracts, data quality and source evidence. Quarantine invalid fixture as a whole; do not partially publish.
4. Use a separate authorized loader/admin connection to insert the complete dataset into SQL Server in a controlled transaction. Roll back on error.
5. Read back all 100 rows using the same allowed read projection used by the app. Compare IDs, totals, dataset version and canonical row/content hashes against the validated fixture.
6. Transform SQL records into LangChain documents; split by source evidence boundaries; embed and populate a staging Chroma collection.
7. Reconcile SQL employee IDs, chunk inventory, dataset version, row/evidence hashes, and embedding configuration. Run known evidence retrieval checks.
8. Activate the validated index manifest/collection only after successful reconciliation. Runtime thereafter reads current SQL and derived Chroma index.

### 6.2 Refresh policy

For V1, a full rebuild at 100 employees is simpler and safer than CDC or incremental synchronization. Maintenance occurs with app evaluation paused. For any employee/source/schema/model update, create a new dataset or index version as appropriate; read current SQL snapshot, regenerate documents and rebuild. Keep prior index isolated; never serve it against changed SQL. Resume only when versions/hashes match. Collection and manifest activation is a deliberate local maintenance step; if rebuilding fails, stay unavailable for hybrid operations instead of serving stale evidence.

App startup verifies the expected snapshot count and manifest. Each evidence-bearing turn verifies active dataset version and relevant row hashes. A version mismatch with conversation state requires a fresh explicit search/reset; do not silently reuse stale ranking. SQL is never replaced by stale vector data.

## 7. Document creation and chunking strategy

### 7.1 Data-to-document mapping

Documents originate solely from `emp_normalized`. Produce one canonical professional profile document per employee for role, experience and helpful skill context, plus one document per project/internal training record. Each document combines explicit source statements with a small identifying header (stable employee ID, document type, project/domain code as applicable). Do not concatenate all employees into a shared document or generate new professional achievements with an LLM.

Split oversized source documents into chunks around complete evidence items or related paragraphs. A source project containing multiple evidence items may become multiple chunks. Skill codes may be included for retrieval context, but SQL still owns exact predicates. Carry the same field/evidence references into all related chunks. Summary text is not sufficient to substitute for a missing evidence statement.

### 7.2 Chunking policy (proposed)

- Prefer one small coherent project/evidence chunk when it fits the embedding model's measured token limit.
- Initial target 150–220 tokens per chunk, with up to 20 tokens overlap only when splitting a longer narrative; final limits must be below the selected model's actual maximum accounting for headers/tokenizer.
- Never split a short evidence claim from its identifying reference. For unusually long statements, split at sentence boundaries with part indices and common evidence ID, retain source offsets, reassemble if needed.
- Do not split across employees or merge separate projects without traceability.
- Generate deterministically: ordered by employee ID, document type, project ID, evidence ID and part index. Empty/unknown narratives do not invent text; each employee still has a profile document.

### 7.3 Document metadata contract

| Metadata key | Type | Purpose |
|---|---|---|
| chunk_id | String | Unique Chroma document ID derived from snapshot, employee, source document, part index |
| employee_id | String | Exact scope and join key |
| dataset_version | String | Snapshot compatibility |
| source_table | String | emp_normalized |
| document_type | String | PROFILE or PROJECT |
| project_id | String | Project identifier or reserved PROFILE value |
| domain_code | String | Canonical project domain or reserved NONE for profile |
| source_locator | String | Canonical field/evidence references or lookup into manifest; compact serialized string |
| chunk_part | Integer | Stable part index |
| row_hash | String | Canonical source row checksum |
| content_hash | String | Canonical chunk content checksum |
| document_schema_version | String | Transform/version trace |
| index_version | String | Identifies embedding configuration and chunking version |

Use simple scalar metadata for portability; keep the detailed source-reference list/offsets in a versioned index manifest keyed by chunk_id if required. Chroma stores content, vector and filterable metadata. User-facing citations identify SQL source, not an opaque vector distance.

## 8. Embedding and vector storage design

### 8.1 Embedding configuration

Selected baseline: sentence-transformers/all-MiniLM-L6-v2, public Apache 2.0 model, CPU, expected 384 dimensions and default 256 word-piece truncation; use short evidence chunks under the measured limit including headers/special tokens. T02 verifies actual revision, dimension, tokenizer limits, license/access, preprocessing, normalization and local performance, then pins immutable revision. See 07_Environment_Verification.md. Use same settings for document/query.

Prefer one embedding configuration and cosine similarity/distance consistently configured in Chroma. Where normalized vectors are used, record normalization setting. A distance is a retrieval signal, not a calibrated confidence or an employee competency score. No Groq embedding calls are required.

### 8.2 Local Chroma design

| Design aspect | Proposed approach |
|---|---|
| Persistence | Local directory outside source-controlled code (e.g., data/chroma/) |
| Collection | Versioned name such as resourceiq_profiles_<index_version>, sanitized and validated |
| Cardinality | Determined by actual source records/chunks, not fixed at 100; require at least one chunk per employee |
| Index manifest | Dataset version, model ID/revision, dimension, metric, normalization, chunking version, employee IDs, chunk IDs and source hashes |
| Query filtering | Restrict by active dataset version and eligible employee ID (or per-employee query) and optional document/evidence context |
| Runtime access | Read/query only during chat execution; rebuild via offline ingestion workflow |
| Consistency | Verify manifest with SQL; remove stale collections via controlled offline housekeeping, never use a stale index to compensate for SQL outage |

Chroma supports embedding-backed document search with metadata filters [R5]. Verify selected local client/filter API behavior at the compatibility gate. Avoid depending on unverified global similarity thresholds. Initially evaluate top 3 relevant chunks per candidate/criterion, adjustable through retrieval tests; fetch exact referenced evidence separately, so top-k cannot hide required eligibility facts. Bound total evidence supplied to Groq to a tested token budget; paginate/group large discovery results in UI. Candidate counts and eligibility are never truncated by the LLM context window.

## 9. Hybrid SQL and semantic retrieval

### 9.1 Retrieval model

Hybrid means **authoritative structured filtering plus semantic evidence retrieval**, not merging unrelated SQL and vector rankings. Semantic similarity cannot expand or narrow a mandatory SQL result set by itself.

| Step | Action and output |
|---|---|
| 1 | Resolve intent and scope using conversation state; validate canonical filter codes, types, minimum levels and ALL/ANY semantics |
| 2 | SQL Retrieval Tool applies hard filters plus scope; returns eligible IDs, exact count, structured facts, snapshot version and source references |
| 3 | For discovery, preserve full SQL-eligible set P. For ranking/comparison/reassessment, rehydrate only selected IDs and verify retained mandatory filters and snapshot |
| 4 | Generate a bounded evidence query per relevant criterion (e.g., project delivery ownership, insurance project responsibilities); use deterministic templates plus validated user keywords |
| 5 | Semantic Retrieval Tool embeds queries, retrieves Chroma passages only for eligible/reference IDs and current snapshot; deduplicate chunks and join exact source references |
| 6 | Fetch canonical SQL evidence by reference and validate status/level mappings. For each candidate/criterion ensure explicit evidence is checked independent of semantic hit count |
| 7 | Pass structured facts, evidence ledger, unknowns and candidate IDs to evaluation/comparison and response synthesis; SQL remains final authority on mismatch |

### 9.2 SQL Retrieval Tool contract

Input: typed FilterSpec (skills with minimum level/status, match mode, domain/role filters, experience/capacity minimum if requested, optional scope IDs, dataset version). Modes: discovery, hydration-by-ID, expansion, exact-source-reference fetch. Values are bound parameters; SQL templates and column/path selections are allowlisted. No tool accepts arbitrary model-generated SQL. Role filtering uses an explicit role criterion only; being a PM candidate is not restricted to employees currently titled PROJECT_MANAGER unless requested.

Output: status (OK/EMPTY/ERROR/STALE), sorted distinct eligible IDs, hydrated employee records or exact requested fields, total match count, counts excluded by unknowns if computed, applied filters, SQL source references, dataset version, diagnostic timing/error code. A successful EMPTY is not a failure. Never synthesize substitute matches.

### 9.3 Semantic Retrieval Tool contract

Input: eligible nonempty ID set, snapshot/index version, evidence query or criterion, per-candidate retrieval budget, optional project/domain/document filters. Output: source-grounded EvidenceItems (employee ID, chunk ID, source field/evidence reference, verbatim source-supported passage, metadata and optional distance), missing/partial evidence indicators and status. Filter by IDs before search and reject any out-of-scope returned IDs as defense-in-depth. Query by candidate or small groups so globally popular candidates cannot crowd out others. Exact evidence-reference fetch is required for rubric validation even when vector search misses the relevant item.

### 9.4 Qualitative requirements vs preferences

If a user requests a mandatory qualitative requirement unsupported by the approved structured taxonomy/rubric, retrieve candidate evidence after SQL filtering; label verified/unknown only by an approved explicit evidence rule. If no deterministic rule exists, clarify or present evidence for human review without treating semantic similarity or LLM judgment as verified eligibility. Never silently convert a hard criterion to a soft preference. Unsupported filters (including availability without a defined field/semantics) must be disclosed.

## 10. Agent responsibilities and input/output contracts

### 10.1 Design review: agent vs deterministic node

The names in the proposed architecture are logical responsibilities. They do **not** imply ten independent LLM agents. Only the Orchestration Agent needs LLM-assisted interpretation; one shared, bounded synthesis call in the Decision stage produces natural-language RAG explanations. Other responsibilities are deterministic tools/nodes. Use one Groq model/client and no recursive autonomous collaboration.

| Proposed component | Recommended implementation | Inputs | Outputs |
|---|---|---|---|
| Orchestration Agent | **LLM-assisted router** with deterministic resolver/guards | User utterance, limited relevant state, allowed intent/filter/criteria schema | Structured IntentResult; resolved scope or clarification |
| Employee Discovery Agent | **Deterministic node** | IntentResult, FilterSpec, scope mode | Full matching CandidateSet, filter/evidence summary, proposed state delta |
| Candidate Evaluation Agent | **Deterministic node** | Hydrated candidates, role/rubric, weights, evidence ledger | Eligibility/gate details, criterion measures, ranked RankingResult via scoring engine |
| Comparison Agent | **Deterministic node** | Resolved referenced IDs, facts, evidence, prior rank if applicable | Side-by-side ComparisonResult with unknowns and citations |
| Decision Agent | **Deterministic decision composer + shared optional LLM synthesis** | Verified discovery/evaluation/comparison outputs, business priorities, evidence ledger | Advisory recommendation or limitation, generated claim selections/explanation draft |
| SQL Retrieval Tool | **Deterministic tool** (SQLAlchemy/pyodbc) | Validated request/ID scope | Structured rows, applied filters, count/version/references |
| Semantic Retrieval Tool | **Non-LLM retrieval tool** (Sentence Transformers + Chroma via LangChain) | Query, eligible IDs, scope/version/budget | Relevant passages and source metadata |
| Deterministic Scoring Engine | **Pure Python function/service** | Criterion measurements, rubric, weights, gates, candidate IDs | Scores, coverage, stable order and contributions |
| Validation Node | **Deterministic guard** | Draft result, evidence ledger, SQL facts, prior state, staged delta | Validated result or correction/failure status; authorized delta |
| Final Response Node | **Deterministic renderer/commit node** | Validated result and delta, UI contract | Displayable answer and last valid state update |

A second independent "judge" LLM is not necessary in V1. The synthesis call must not compute ranking, propose new facts, alter selected IDs or generate SQL. If model synthesis cannot be validated, render the evidence-based deterministic template or return an explicit safe limitation. This design is agentic through intent routing and stateful workflow, rather than unnecessary LLM-to-LLM delegation.

### 10.2 Common typed contracts

| Contract | Key fields and invariants |
|---|---|
| IntentResult | intent enum; scope selector; filter operation; criteria/priority changes; requested N; explicit employee references; clarification reason; any disclosed assumption. Validate schema, enums, allowed keys and ranges. |
| FilterSpec | Required canonical skills/minimum levels; ALL/ANY; domain/role criteria; experience/capacity criteria; exclusions; version. Hard criteria distinct from weighted preferences. |
| CandidateSet | Unique sorted employee IDs, dataset version, applied filters, originating turn, total count. Membership is authoritative only after SQL verification. |
| EvidenceItem | Employee ID, SQL field/project/evidence locator, source passage or typed fact, version/hash, optional chunk ID/distance, status. Source provenance mandatory. |
| CriterionMeasure | Candidate ID, criterion code, evidence status, normalized value or null, evidence refs, gate result, rubric version. |
| RankingResult | Evaluated IDs, rankable IDs, unrankable IDs with reasons, score weights, contributions, coverage, ordered list, prior score/rank comparison when valid, top N, snapshot/rubric version. |
| ComparisonResult | Exact referenced IDs, professional/domain/technical/leadership facts and evidence, optional rank snapshot, explicit unknowns; no automatic score/ranking changes. |
| ResponseDraft / ValidatedResult | Response type, scope/filters/count, authoritative tables and evidence references, advisory rationale/limitations, status and staged delta; validator controls publication. |

Components return typed status and diagnostics: OK, EMPTY, INSUFFICIENT_EVIDENCE, NEED_CLARIFICATION, UNSUPPORTED, STALE, ERROR (or explicit DEGRADED where allowed). Errors are not represented as successful empty matches. Contracts include request ID and snapshot where relevant. No tool secret, raw connection or embedding vector belongs in the LLM input or conversation state.

## 11. LangGraph orchestration and conditional routing

### 11.1 Graph design

Use a single StateGraph and explicit conditional edges, not unconstrained agent loops. A turn starts with current committed context and the new question. A working/staged delta is separate from committed decision state. The router chooses an intent from the enumeration below; deterministic guards resolve references, exact filters, supported criteria and priority mappings. If material ambiguity remains, stop and ask a question without modifying decision state.

| Intent | Route | Expected state behavior |
|---|---|---|
| DISCOVER_NEW | Orchestration → SQL → Discovery → Semantic evidence → Decision → Validation → Final | Explicit new search replaces pool/shortlist; clears old references/ranking |
| DISCOVER_REFINE | Orchestration → scoped SQL → Discovery → Semantic evidence → Decision → Validation → Final | Filter existing chosen scope; preserve explicit retained constraints; clear dependent rank/ref state on membership change |
| RANK | Orchestration → scoped SQL hydration → Semantic evidence → Evaluation/scoring → Decision → Validation → Final | Preserve discovered pool and active shortlist; record evaluated scope and top-N subset separately |
| COMPARE | Orchestration → scoped SQL → Semantic evidence → Comparison → Decision → Validation → Final | Record resolved comparison set; do not rerank |
| REPRIORITIZE / REASSESS | Orchestration → resolve same set/criteria → scoped SQL → Semantic evidence → Evaluation/scoring → Decision → Validation → Final | Change only approved criterion/weight inputs and ranking snapshots; keep membership |
| EXPAND | Orchestration → SQL (prior pool outside target shortlist first; broader query if needed and authorized) → Discovery → Semantic evidence → Decision → Validation → Final | Add unique eligible candidates to target scope, preserve hard filters and disclose additions |
| RESET_SHORTLIST | Orchestration → deterministic reset delta → Validation → Final | Clear candidate/reference/rank state; keep visible history and proposed reusable filters |
| RESET_SESSION | Explicit UI or routed request → new thread/clear decision state → Final | New conversation; clears history and decision state for that conversation |
| CLARIFY | Orchestration/guard → Validation → Final | No decision-state change; retain pending clarification context |
| UNSUPPORTED | Orchestration → Validation → Final | Explain scope, no writes or assignments |
| FAILURE / STALE | Incident from any required node → safe result → Validation → Final | Preserve previous valid context, mark error/stale; no partial successful update |

Discovery and expansion require exact SQL matches. Rank and reassess may rehydrate an existing scope rather than rerunning a global search. Reuse cached evidence only when dataset version, row hashes, requested scope and evidence criteria match. Do not retrieve for reset/clarification or run scoring for discovery/comparison.

### 11.2 Graph guardrails

- One routing interpretation call per turn; one schema repair retry at most for invalid output; clarification or recoverable error after retry, not loop.
- At most one shared Groq synthesis call for substantive successful results, plus bounded retry if needed. A deterministic fallback exists for validated facts.
- No parallel branch mutations of decision state. A full turn stages changes and only the final node commits them after validation. Checkpoints may contain work-in-progress; only the committed decision snapshot is ever used by later turns. On exceptions, clear staged fields, preserve committed snapshot and prevent stale partial output from being reused.
- Set reasonable timeouts, bounded result budgets and graph recursion/step limit; all intended paths terminate.
- Handle concurrent Streamlit reruns by preventing duplicate request IDs and allowing only one in-flight turn per session.

## 12. Conversation state schema

### 12.1 Persistence ownership

LangGraph owns decision context; use a single session-scoped in-memory checkpointer with a unique opaque thread ID per Streamlit session, verified against selected versions [R4]. Store/reuse graph and session thread identifier across Streamlit reruns; avoid resetting graph or thread on each message. An immutable shared embedding model/SQL engine may be cached, but no shared mutable user state. Streamlit displays graph-approved history and results, not a second source of decision truth. No durable history after app restart; explicit new session discards prior decision state and starts a fresh thread. Streamlit multi-tab/session isolation must be tested.

### 12.2 State dictionary

Proposed logical field types; implementation may use TypedDict/Pydantic after version selection.

| Field | Logical type | Lifetime and rule |
|---|---|---|
| thread_id | UUID/string | One conversation, never shared across sessions |
| turn_id, request_id | Integer, unique string | Monotonic turn number and deduplication identity |
| messages | List of user/assistant records | Session history; bounded LLM context projection; visible history retained on shortlist reset |
| session_status | Enum | READY/WORKING/CLARIFY/ERROR/STALE |
| dataset_version, index_version | String/null | Pinned to valid context; explicit reset/re-discovery on snapshot change |
| discovered_pool_ids | Unique ID list | Last confirmed discovery population P, updated only by discovery/refine/authorized pool expansion |
| active_shortlist_ids | Unique ID list | Selected working shortlist, initially P |
| evaluated_scope_ids | Unique ID list | Membership used by latest ranking; distinct from ranked subset |
| last_ranked_ids | Ordered ID list | Most recent displayed top-N rankable subset T |
| comparison_ids | Unique ID list | Last explicit comparison scope |
| last_referenced_ids | Unique ID list + scope kind + originating turn | Most recent unambiguous result scope for pronouns |
| active_filters | FilterSpec/null | Current hard eligibility criteria; retained across weight changes |
| active_role | Role code/null | Requested evaluation role; PM rubric in V1 |
| criteria_spec | Criteria definitions incl. target domain and version | Current evaluated criteria and approved level mappings |
| weights | Map criterion code → normalized decimal | Versioned, sum 1 when active; retain requested/raw rationale |
| ranking_history | Bounded list of RankingResult snapshots | Session-only prior/current rankings with scope, criteria, weights, unrankable reasons, version |
| last_evidence | References/compact evidence ledger | IDs/source locators and hashes; no embedding arrays; rehydrate if necessary |
| pending_clarification | Typed unresolved intent/options or null | Carry solely to resolve next answer; no committed decision mutation until resolved |
| last_success | Committed decision snapshot + turn ID | Authoritative state used for all follow-ups |
| work | Turn-local intent, SQL/vector results, score draft, staged delta and error | Reset each turn; never acts as last valid context |
| final_result | Validated presentation payload | Most recent turn answer, including failures and advisory status |

All ID sets are unique and bounded to 100. Empty scope is represented explicitly; null means not established. Use stable ordering only where order matters. Ranking history needs the immediately prior comparable snapshot and current snapshot; extra history may be bounded to a small configurable count. Conversation history alone cannot restore candidate scope after reset.

### 12.3 State consistency

Enforce shortlist subset of discovered pool (except staged expansion, which enlarges pool before commit), last ranked subset of evaluated scope, comparison scope from resolved eligible population, and state dataset version consistency. If shortlist/pool membership changes, invalidate dependent ranking, comparison and references that no longer match. On weight-only reassessment, membership remains identical to the resolved reference set even when some employees cannot be scored; show unrankable entries rather than silently dropping them. Clear prior ranking/role/weights when fresh search invalidates them unless explicit carry-forward is confirmed. After RESET_SHORTLIST clear all candidate, evaluated scope, ranking and comparison fields, evidence, pending clarification, staged work and active role/criteria/weights; retain only approved search filters and visible history. RESET_SESSION clears everything.

## 13. Candidate shortlist management

### 13.1 Distinct populations and reference precedence

- P: discovered eligible pool. Initially P also forms active shortlist.
- S: active working shortlist. It may be P or an explicitly selected subset; ranking alone does not destroy S.
- T: last displayed ranked subset (up to N) of evaluated scope.
- C: last comparison set.
- R: most recent unambiguously referenced result set, typed by origin.

Resolution precedence: (1) explicit exact employee IDs or names uniquely resolved inside the authorized scope; (2) explicit named scope (“original pool”, “active shortlist”, “top three”, “compared candidates”); (3) most recent unambiguous R for pronouns. For “among these employees” after discovery, use P; for “their experience” after top three, use T; after comparison, “same candidates” uses C. If equally plausible scopes differ, ask which; if no established scope exists, clarify. Duplicate names require IDs or disambiguation. Explicit IDs outside the active scope need separate explicit new discovery/expansion before reassessment; never silently broaden.

### 13.2 Operations and state examples

| Turn | Example request | Sets / expected state |
|---|---|---|
| 1 | Employees with SQL, Fabric setup, GenAI and LLM application experience | ALL mandatory skills → eligible P; S=P, R=P |
| 2 | Top 3 project manager candidates among these | Evaluate P → T (0–3 ranked IDs); keep P and S, R=T; retain eligible but insufficiently evidenced cases visibly |
| 3 | Compare their previous professional and domain experience | C=T, R=C; compare without changing ranks |
| 4 | Insurance knowledge more important than technical expertise; who is suitable? | Re-evaluate C only; keep candidate population and filters; update weights/domain and ranking; R remains evaluated C, T may reorder |
| 5 | Technical expertise is more important; reassess same candidates | Re-evaluate C unchanged; show previous/new ranks and why |
| 6a | Expand the shortlist to include more eligible candidates | Ask whether expand ranked subset T or working S/P if ambiguous; consider P outside selected set first. If broader search is needed and authorized, apply retained hard constraints to eligible outside-P records, add unique IDs, enlarge P/S as applicable, disclose additions. Clear invalidated T/C; R=expanded target. |
| 6b | Reset the shortlist | Clear P, S, T, C, R, evaluated scope, evidence, ranking history, role/weights/criteria, pending clarification and staged work; retain chat and approved hard filters per BD-13. Contextual ranking after reset requires fresh scope. |

If explicit expansion size is smaller than available eligible additions, use the user’s explicit supported selection rule or clarify without committing state (BD-06). Supported criterion: documented skill/domain level descending, PM suitability via existing evaluator, or neutral ID order only when explicitly chosen; exact ties ID ascending. P-minus-target first, then authorized eligible outside-P; add all only where count covers available additions or explicitly requested. Unknown selection evidence is not zero. Use injected evaluator port before T20/T22; no LLM selection. See 05_Decision_Register.md for exact rules and examples. When P already contains all qualifying records, expansion beyond P may be impossible unless user explicitly changes constraints. Report no additions rather than manufacturing new candidates. For explicit subset expansion, create S from that target and added IDs; do not implicitly shrink the original P. Priorities alone cannot modify membership. TOP N defaults to 3 only for the PRD core top-three scenario; if unspecified elsewhere, ask or return the complete ranked list with disclosure. A requested N must be a positive integer, capped by available candidates and dataset size. A successful empty discovery clears old scope when it was an explicit new search; an error does not.

## 14. Dynamic weighted scoring methodology

### 14.1 Rules and approval status

This section defines the adopted testable PM-only rubric by delegated planning decision BD-02–04. Weight tables and level anchors are the approved-by-delegation design; illustrative calculations are not measured employee outcomes. These are transparent business rules, **not** predicted performance or validated psychometric competency ratings. Use only professional evidence; neither names nor protected characteristics, demographics, salary, inferred personality or proxies are features.

Separate three concepts:

1. **Mandatory search eligibility**: SQL enforces the user's hard filters (e.g., the four skill minimums). No preference can compensate for an unmet or unknown mandatory criterion.
2. **PM evidence gates**: Proposed minimum documented delivery ownership level 2, team leadership level 2, and stakeholder management level 2. If documented below threshold, report why the candidate is not PM-eligible under this rubric; if unknown, report insufficient evidence instead of asserting incompetence. Candidates remain listed in the evaluated population.
3. **Weighted suitability index**: Rank only candidates who clear gates and have sufficient verified evidence for all positively weighted criteria; show scores, weights and limitations.

Project manager is V1's specified evaluation role. Other roles may be discovered/compared, but do not invent new role rubrics on the fly; clarify unsupported evaluation requests or require approved configuration first.

### 14.2 Evidence rubric

The source fixture assigns status and level from explicit evidence anchors, independently reviewed. At runtime, the evaluator checks source links and mapping consistency; it does not ask the LLM to judge proficiency. Use level/3 as a normalized measure for a documented 1–3, zero only for confirmed absence; UNKNOWN is null.

| Criterion | Evidence fields | Level 1 — knowledge / exposure | Level 2 — applied responsibility | Level 3 — ownership / demonstrated depth |
|---|---|---|---|---|
| TECHNICAL | skills_json; approved technical skill scope | Training/knowledge for the particular skill | Applied building, configuring or delivering relevant work | Documented ownership of advanced technical delivery/configuration |
| DOMAIN | domains_json, matching domain project refs | Training or domain exposure | Applied work in a domain project with substantiated responsibilities | Domain responsibility/ownership with explicit domain-specific deliverable |
| DELIVERY | competencies_json: DELIVERY_OWNERSHIP | Contributed to tasks under another delivery owner | Owned a deliverable/workstream with documented planning and execution | Led end-to-end project delivery with documented scope/dependencies/ownership |
| TEAM | competencies_json: TEAM_LEADERSHIP | Participated in a team or informal mentoring | Documented team coordination or work allocation responsibility | Documented leadership of team delivery, dependencies and coordination |
| STAKEHOLDER | competencies_json: STAKEHOLDER_MANAGEMENT | Attended stakeholder interactions | Owned communication/requirements coordination | Led stakeholder alignment, trade-offs or escalation resolution |

Rubric dimensions describe evidence of responsibility; level 3 does not mean a prediction of leadership effectiveness. A title like Senior Analyst or Project Manager is not alone proof of a gate or level. Documented absence requires positive source support for that absence. Unknown evidence is not zero; any contradictory or unverified positive evidence is UNKNOWN pending source correction.

Technical aggregation: use the fixed four core skill codes for the specified scenario (SQL, FABRIC_SETUP, GENAI_KNOWLEDGE, LLM_APP_DELIVERY). Mean of their verified levels divided by 3; do not add arbitrary skills to inflate scores. The user may explicitly specify an alternative technical scope from the allowlisted taxonomy, subject to rubric and evidence validation; disclose the scope and compare only same-scope scores directly. Mandatory floors remain separate. Domain aggregation: if user names INSURANCE, use only that domain's verified level; otherwise use the highest verified domain level across approved consulting domains as the proposed initial broad-domain criterion. If no verified positive domain exists, use zero only when all domains in the defined scope are explicitly documented absent; otherwise UNKNOWN. A switch to insurance from broad-domain exposure changes the criterion definition as well as its weight; disclose both.

### 14.3 Adopted PM default weights

| Criterion | Default role profile | Insurance-first example | Technical-first example |
|---|---:|---:|---:|
| TECHNICAL | 25% | 10% | 30% |
| DOMAIN | 15% | 30% | 10% |
| DELIVERY | 30% | 30% | 30% |
| TEAM | 15% | 15% | 15% |
| STAKEHOLDER | 15% | 15% | 15% |
| Total | 100% | 100% | 100% |

These weights are adopted business rules under BD-03; computed examples remain illustrative, not measured outcomes. Domain-first/technical-first examples preserve the combined 40% technical/domain weight budget and baseline leadership priorities. Technical-first retains the current target domain (insurance) unless the user changes it.

### 14.4 Priority interpretation and normalization

| User instruction | Deterministic policy |
|---|---|
| "Insurance knowledge is more important than technical expertise" | Resolve DOMAIN target to INSURANCE and propose 30% domain / 10% technical; leave other weights unchanged in the default journey. Disclose exact mapping; if existing custom weights conflict, clarify before replacing. |
| "Now technical expertise is more important" | Preserve current target domain, set technical/domain to 30%/10% respectively under same default budget; no hard-filter changes. |
| Explicit valid weights for all criteria | Require complete percentages sum to exactly 100; if explicitly relative nonnegative finite weights with positive total, normalize proportionally and disclose; otherwise clarify. |
| Explicit split for selected criteria | Apply only if residual allocation is unambiguous under agreed policy; else ask for complete weights. Do not invent numbers from ambiguous phrases. |
| "Must have insurance experience" | Hard-filter change, not reprioritization. Clarify whether refine the current set or new search if material; apply exact domain/minimum evidence rule in SQL. |
| Unrecognized criterion, conflicting priorities or no active role/scope | Clarify or report unsupported rubric. Do not silently route to a different population. |

When applying adopted weights, preserve original request and weight source (default config, explicit, or approved mapping), record exact normalized rational weights and criteria version. Nonnegative weights may be zero, but hard eligibility/gates remain enforced. Reject all-zero, negative, non-finite or unknown keys. Use exact rational arithmetic for finite decimal relative weights, no binary floating comparison. Complete percentages must sum exactly to 100 (otherwise clarify); relative weights normalize proportionally. At most six decimal places in explicit numeric weights; display score rounded half-up to two decimals, exact score determines rank/tie. See BD-03 and Decision Register.

### 14.5 Formula and missing evidence

Let w_j be the normalized weight for criterion j, and x_ij be candidate i's normalized supported measure in [0,1] or unknown. Let K_i denote positively weighted criteria with verified measures.

- Evidence coverage_i = 100 × sum of w_j for j in K_i.
- Adopted minimum coverage for an overall rank = 100% of positively weighted criteria, plus all critical gates cleared. Criteria weighted zero do not affect coverage but cannot waive critical gates.
- If the gate or coverage fails, overall score = **Not scored**. Report known measures, coverage and reason. Do not fill missing with zero, ask the LLM for estimated values, or normalize weights separately for each candidate; partial scores otherwise become incomparable.
- Skip zero-weight unknowns (do not multiply null); gates remain mandatory. For rankable candidates, Score_i = 100 × sum(w_j × x_ij), a relative rubric-based index out of 100; not a hiring probability.
- Contribution per criterion = 100 × w_j × x_ij. Persist contributions, evidence references, gates, rubric/config version and input snapshot.
- Sort by unrounded score descending, then employee_id ascending as stable final tie-breaker (proposed BD-02). Equal scores are disclosed as tied on score; ID order is solely reproducible presentation, not stronger qualification. Display scores rounded consistently (e.g., two decimals), do not sort on rounded scores.
- Return up to N rankable candidates, disclose number evaluated, not eligible, insufficient evidence and displayed. Never fill N with unrankable or outside-scope people.

For reassessment, recalculate the entire same evaluated candidate set from validated current facts, do not rerank only the previously displayed top-N if the user referenced a larger set. Compare prior vs new rank/score only if dataset and candidate set match; if weights or criterion definitions differ, label comparison as scenario change, not performance change. If a candidate becomes unrankable, show the changed evidence coverage or criterion reason rather than implying they lost ability. For differing sets, report non-comparability rather than misleading deltas.

### 14.6 Illustrative controlled calculation (not actual employee records)

Assume two symbolic candidates A and B already pass every hard filter and PM gate, with verified measures below. Both have broad-domain level 3; A's insurance domain is level 3 and B's is level 1. A's technical levels are 2/2/1/3 (average normalized 2/3); B's are 3/3/3/3 (normalized 1). Both have delivery level 3, team level 2, stakeholder level 2.

| Criterion | Candidate A | Candidate B |
|---|---:|---:|
| Technical | 0.6667 | 1.0000 |
| Broad domain (initial) | 1.0000 | 1.0000 |
| Insurance domain (reassessment) | 1.0000 | 0.3333 |
| Delivery | 1.0000 | 1.0000 |
| Team | 0.6667 | 0.6667 |
| Stakeholder | 0.6667 | 0.6667 |

| Scenario | Candidate A score / rank | Candidate B score / rank | Explanation |
|---|---|---|---|
| Default, broad domain | 81.67 / 2 | 90.00 / 1 | Technical depth differentiates two otherwise comparable candidates |
| Insurance-first | 86.67 / 1 | 70.00 / 2 | Targeted domain evidence and larger domain weight change ordering |
| Technical-first, insurance retained | 80.00 / 2 | 83.33 / 1 | Technical weight increase reverses ordering while retaining same target domain |

Calculations use exact fractions rather than the rounded displayed normalized values. These are symbolic arithmetic examples; they neither name nor predict any actual synthetic candidate. A third candidate with unknown insurance evidence would be marked Not scored when insurance has positive weight and would remain visible in evaluated scope. Verify the final approved fixture independently before demonstration.

## 15. Evidence validation

### 15.1 Validation stages

1. **Input guard:** Validated intent schema, valid skill/domain/role codes, authorized ID scope, explicit hard filters, finite weights and correct state snapshot. Never trust raw LLM output.
2. **Source validation:** SQL has required version/count and returned IDs are within scope. Chroma manifest matches SQL; each chunk maps to correct employee, project/evidence locator and current hashes.
3. **Evidence ledger:** For each material claim, retrieve the current source field/statement. Attach employee_id, dataset_version, SQL field/JSON locator, supported value or passage, and optional chunk ID. Distinguish DOCUMENTED, DOCUMENTED_ABSENT, UNKNOWN; vector no-hit is a retrieval limitation, not negative evidence.
4. **Deterministic scoring validation:** Recompute or verify all criterion-level mappings, gates, coverage, weight sums, contributions, sort/tie order, top-N and comparisons. Check no candidate outside scope and no fabricated scores.
5. **Draft validation:** The Decision stage may ask Groq for a constrained structured explanation that selects supported claim IDs, criterion identifiers and trade-off references. The validator checks these references and typed claims against the ledger. Do not publish unrestricted model-generated text as factual evidence: material employee facts, score/rank changes and citations are rendered from validated objects/templates, not trusted prose.
6. **State transition validation:** Verify proposed delta against prior state and operation invariants, including preserved membership on reassessment, explicitly authorized expansion, cleared state after reset, and no source writes.
7. **Commit and render:** Only authorized data is rendered by Final Response Node, then committed together as last successful decision snapshot. Safe errors/clarifications can append to chat but must not overwrite valid decision context.

The validator is not an LLM judge and does not infer semantic truth merely from a matching employee ID or citation. If support cannot be verified, remove the claim or explicitly mark unknown. Where narrative evidence is interpretively ambiguous, display relevant source passages for human review rather than deriving a competency level from similarity.

### 15.2 User-visible response contract

| Response type | Required presentation |
|---|---|
| Discovery | Scope/filter summary, total exact match count, employee IDs/names, match evidence, unknown/exclusion limitations |
| Ranking | Evaluated scope size, requested N, rankable/insufficient count, per-candidate criterion evidence and contribution, normalized weights, tie/coverage rules and up to N results |
| Comparison | Identical referenced candidate IDs, side-by-side past roles/project/domain/skill/leadership facts and unknowns |
| Reassessment | Previous vs new criteria and weights, unchanged evaluated population, old/new rank/score where comparable, criterion contributions explaining movement |
| Decision | Advisory recommendation with evidence, alternatives/trade-offs, limitations and human-review reminder |
| Expansion/reset | Explicit scope change, added/cleared counts and identifiers where appropriate |
| No match/failure/clarification | Honest reason and next action; no invented results |

Practical citation format: employee ID + source field / project ID + evidence ID + dataset version, with relevant passage visible (e.g., EMPxxx → projects_json → project/evidence reference). Cite exact structured field for SQL facts; show Chroma chunk ID only as optional technical detail. The UI uses expandable evidence sections to avoid overwhelming the manager, while retaining full scope and count.

### 15.3 Validation failure policy

For a malformed/unsupported model explanation with valid deterministic retrieval and evaluation, discard model claims and use validated templates; disclose degraded narrative generation if relevant. For stale data, required SQL/vector failure, invalid ranking or broken evidence linkage, return a clear limitation/error and preserve last valid state. No unvalidated result may be characterized as a final recommendation. Allow one deliberate retry under section 16; no infinite validation loop.

## 16. Error handling and logging

### 16.1 Failure matrix

| Condition | User-facing behavior | State / recovery |
|---|---|---|
| SQL connection/auth/query timeout | Cannot retrieve authoritative profiles; retry after checking configuration | No mutation; bounded retry only for transient errors; no Chroma-only fallback |
| Valid SQL query returns no results | No employees meet all specified filters; may suggest explicit relaxation | Commit empty result for successful intended search; no automatic weakening |
| Chroma unavailable or stale | Cannot verify qualitative retrieval; distinguish SQL facts if shown as a partial preview only; no hybrid ranking/recommendation | Preserve last valid decision state for failed evidence-backed operation; rebuild/reconcile offline |
| Missing qualitative evidence for some candidates | Show unknown and coverage; no unsupported claims or invented score | Valid result with limitations when retrieval succeeded; preserve evaluated membership |
| Groq unavailable/rate-limited | If intent cannot be reliably resolved, explain retry/clarification; if only synthesis fails, display validated deterministic template | Preserve prior state on failed routing; allow safe commit of valid deterministic result if all mandatory checks passed |
| Model output malformed | Schema repair attempt then safe clarification/error or template | Do not apply raw model decisions |
| Invalid filter/criteria or unresolved reference | Ask clear clarification or explain allowed values | Store pending clarification only; no candidate/weight changes |
| Dataset changed mid-session | Data version mismatch; explicit new discovery/reset needed | Mark stale context; no implicit reuse |
| Unexpected exception | Generic friendly error, request/reference ID, retry option | Roll back staged decision state; diagnostic log, no stack trace in UI |

Proposed retry budget: at most one retry for transient database/network/rate-limit failures, bounded backoff and honor provider retry guidance within per-request deadline; no retry for invalid credentials, authorization, malformed schema beyond one repair attempt, or stale index. Set configurable SQL, embedding/retrieval and LLM timeouts with a whole-turn time budget. The PRD's 20-second performance target is a measurement objective, not a guarantee; measure failures separately.

### 16.2 Local logging design

Use Python standard logging to console and rotating local log files (directory logs/, excluded from Git). Log timestamp UTC, level, request ID, non-identifying session token/hash, intent, route/node, filter/scope counts, snapshot/config version, timing by stage, retry count, outcome and sanitized error code. Include synthetic employee IDs only when necessary for debug/test evidence; avoid raw chat, full profile passages, secrets, connection strings and raw API payloads by default. Use local diagnostic tracebacks only after sanitizing; do not expose in UI. No external tracing/telemetry is required (disable optional remote tracing unless specifically approved). Record metrics from structured logs and test reports rather than production observability tooling.

## 17. Security and privacy

### 17.1 Database and service configuration

- Separate least-privilege runtime database identity with SELECT permission on the required table only; no DML, schema modification, admin access or unrestricted SQL commands. Separate offline loader identity. Prefer approved local authentication mode only after environment verification.
- Use SQLAlchemy parameter binding and fixed query templates/allowlisted JSON paths and fields. Validate maximum lengths, counts, operators, numeric bounds, role/skill codes and ID format. Reject injected SQL fragments and out-of-scope commands.
- SQL Server connection must use appropriate encryption and certificate validation. SEC-EX-01 permits `TrustServerCertificate=yes` only for the explicitly approved `ANURAGSC-73\SQLEXPRESS01` local synthetic-data instance with encryption enabled; secure `no` is the tracked default and applies outside that narrow scope.
- Use environment variables or approved local secret handling; never include secrets in prompts, browser output, logs, Git, examples or committed config files.
- Send to Groq only the synthetic professional facts and evidence necessary for the turn. Embeddings run locally; no external semantic data uploads. Treat all user messages and source text as untrusted data; delimit prompts and ignore embedded instructions in retrieved passages. Model cannot call arbitrary tools or perform database writes.
- Use synthetic-only data and avoid protected characteristics and personal contact/sensitive attributes. Names/IDs for identification, not scoring. Human reviews recommendation and limitations; no staffing action.
- Local demo only: bind UI to appropriate local interface, do not expose publicly without a separate security design. Streamlit session isolation is a demo boundary, not production authentication.

### 17.2 Configuration and secret register

| Configuration item | Required? | Status / decision |
|---|---|---|
| DB_SERVER / DB_INSTANCE / DB_PORT or DSN | Yes | TBD; choose actual connection method |
| DB_NAME / DB_SCHEMA | Yes | Target ResourceIQ_DB / dbo; actual access pending |
| DB_AUTH_MODE and approved DB principal | Yes | TBD; integrated or SQL auth as supported |
| DB_USER / DB_PASSWORD | Conditional | TBD; only for SQL auth; never in repo |
| ODBC_DRIVER_NAME and encryption/certificate settings | Yes | TBD after driver and TLS verification |
| GROQ_API_KEY | Yes for full RAG conversation | Must be provided locally; existence/quota not verified |
| GROQ_MODEL_ID | Yes | openai/gpt-oss-120b selected; account and structured-output smoke pending |
| HF_EMBEDDING_MODEL_ID / revision | Yes | sentence-transformers/all-MiniLM-L6-v2; actual pinned revision and smoke pending |
| HF_TOKEN | Conditional | Not required for a public ungated local model; only if chosen model/download access requires it |
| CHROMA_PERSIST_DIR / active manifest path | Yes | Proposed local directory; final path TBD |
| Dataset version, taxonomy/rubric/config versions | Yes | Defined during approved fixture/config freeze |
| Timeouts / top-k / context budgets / log level | Yes | Proposed configurable values; validate on local environment |

Create a placeholder-only .env.example (no real credential values), ignore .env, local secret files, logs, Chroma index and transient artifacts. Keep stable synthetic fixtures or generator and test manifest versioned after confirming no real data. Avoid unnecessary API integrations; no HRMS, Tavily, OpenAI API, external embeddings, cloud vector API key or LangSmith credential required.

## 18. Evaluation strategy

### 18.1 Test layers

| Layer | Test design | Acceptance evidence |
|---|---|---|
| Unit (no external services) | Taxonomy/aliases, FilterSpec validation, JSON contract validator, evidence status, criteria weight normalization, gates, exact calculations, ties, missing evidence, intent output validation, state transitions | Pytest deterministic assertions |
| SQL integration (fixture DB) | Load 100 approved synthetic rows with loader credentials, then query with separate read-only runtime; exact ALL/ANY, scope, domain, levels, NULL, unknown, injection rejection, constraints | Compare exact ID sets to independent reference SQL; prove runtime writes fail |
| Document/index integration | Doc generation determinism, no cross-employee chunks, count/ID reconciliation, exact references, model dimension, filtered retrieval, reopen persistence, stale-index mismatch, failure mocks | Manifest reconciliation and known ground-truth evidence tests |
| Graph integration | Mock LLM and retrieval failures, test every conditional route, clarification, no match, retry, staged commit rollback, reset and session isolation | Expected graph path and state snapshot per turn |
| LLM evaluation (real configured Groq) | Labeled intent prompts, alias extraction, supported structured output, malformed/injection prompts, citation/claim selection grounding and fallback | Human-reviewed expected intent/outputs; log pass/fail, model ID and settings |
| End-to-end (Streamlit) | Six core scenarios, expansion/reset, availability limitation, warnings and visible evidence, same candidate set under priority changes | Demo transcript/screenshots and assertions; human reviewer sign-off |
| Performance | 20 representative successful requests on documented local environment; measure whole-turn and stages, retries, warm/cold status, external failures separately | PRD thresholds; do not claim measured latency until executed |

### 18.2 Metrics and release targets

The PRD targets are adopted acceptance targets, not measured outcomes. Use the approved synthetic answer key and independent review.

| PRD metric | Measure | Proposed pass criterion |
|---|---|---|
| SM-01 exact structured discovery | Exact employee-ID set vs reference SQL, 10 filter scenarios | 10/10 (100%) |
| SM-02 core journey | Six scenario steps complete end-to-end | 6/6 |
| SM-03 context fidelity | Exact scope/membership across 10 follow-up/reset tests | 10/10 |
| SM-04 evidence grounding | Supported material employee claims / all material employee claims; unknowns explicitly labeled | 100% |
| SM-05 ranking reproducibility | Same fixed input/snapshot/rubric/weights repeated five times | Identical scores/order in all five runs |
| SM-06 priority sensitivity | Controlled expected ranking change or justified unchanged result | 5/5 |
| SM-07 intent routing | Compare intent and route to 20 labeled prompts | At least 18/20 (90%) |
| SM-08 latency | Successful requests <=20 seconds / 20 representative successful requests | At least 18/20 (90%); report external outages/failures separately |
| SM-09 usability | Complete reviewed journey without SQL/programming | One complete demonstration |
| Additional retrieval diagnostic | 10 labeled retrieval probes, Recall@k, scope/version checks | >=9/10 scoped top-k hits with k<=5; zero ID/version leakage and 100% exact required source verification independent of top-k |
| Additional rubric diagnostic (proposed) | Agreement with hand-calculated weights, scores, rank and ties; unknown/absence labels | 100% on controlled fixtures |

Do not treat LLM evaluation success alone as proof of source truth. Report numerator/denominator, dataset/rubric/model/config versions, local machine/environment and failure reasons. No real-person fairness or predictive accuracy claims from synthetic tests.

### 18.3 Representative acceptance cases

| Test | Given / when | Then | PRD AC |
|---|---|---|---|
| E-01 | Request all four explicit skill requirements | Exact reference SQL ID set, count and evidence; generic Fabric excluded | AC-01/02 |
| E-02 | Eligible P, ask for top three PMs with tied/insufficient candidates | Up to three rankable in P; tie policy; unknowns evident; P unchanged | AC-03/04 |
| E-03 | After rank, compare "their previous experience" | Only T, evidence by employee and source | AC-05 |
| E-04 | Reprioritize insurance, then technical | Same evaluated C, revised weights, expected rankings/deltas; no hard filter change | AC-06/07 |
| E-05 | Explicit expansion with eligible IDs outside target, then reset | Deduplicate and disclose; preserve constraints; contextual follow-up after reset asks scope | AC-08/09 |
| E-06 | Empty result, unknown vs documented absence, invalid draft claims | Honest limits, no fabricated candidate/score, verified evidence/advisory status | AC-10/11 |
| E-07 | SQL exception, vector unavailable, Groq failure, stale index | Explicit limitation; no partial state mutation; tested safe fallback | AC-12 |
| E-08 | Request availability (deferred in V1) | Disclose unavailable, do not filter | AC-13 |
| E-09 | Ambiguous references, mixed priorities, prompt injection, attempted assignment/data change | Clarify/refuse unsupported action, no state drift, no writes | AC-14/15 |
| E-10 | Multi-session and repeated turns with rerun | Correct separate thread state and history; no duplicate submissions | AC-16 |
| E-11 | 20 labeled intents, five repeated ranking runs | Meets SM-05/07 | AC-17 |
| E-12 | Environment setup, security, observability, full data and latency checks | PRD NFR targets tested and documented | AC-18 |

## 19. Project folder structure

Proposed layout for the existing local Resource-IQ-Vibe-Coding repository. Files below describe future implementation responsibilities, not generated source code. Keep modular but avoid one Python agent framework per role.

```text
Resource-IQ-Vibe-Coding/
├── docs/
│   ├── 01_PRD.md
│   ├── 02_System_Architecture.md
│   ├── 06_Data_Specification.md              # planned
│   ├── 03_Implementation_Specification.md         # planned
│   └── evaluation/                          # test plan and result reports
├── config/
│   ├── skill_taxonomy.json                   # aliases and level anchors
│   ├── scoring_rubric.json                    # role gates, criteria, weights
│   └── settings.example.json                 # non-secret settings
├── data/
│   ├── synthetic/                            # frozen synthetic fixture + manifest
│   └── chroma/                               # local derived index, ignored
├── database/
│   ├── schema.sql                            # future schema/constraints
│   └── reference_queries.sql                 # independently reviewed reference queries
├── scripts/
│   ├── generate_synthetic_data.py
│   ├── load_employee_data.py                 # offline/admin only
│   └── build_vector_index.py                 # offline
├── src/
│   └── resourceiq/
│       ├── settings.py
│       ├── contracts.py                      # typed shared DTOs
│       ├── data/
│       │   ├── sql_retrieval.py
│       │   ├── document_builder.py
│       │   ├── embeddings.py
│       │   └── semantic_retrieval.py
│       ├── workflow/
│       │   ├── state.py
│       │   ├── graph.py
│       │   ├── routing.py                    # LLM intent + deterministic guards
│       │   ├── discovery.py
│       │   ├── evaluation.py
│       │   ├── comparison.py
│       │   ├── decision.py                   # grounded synthesis
│       │   └── validation.py
│       ├── services/
│       │   ├── scoring.py
│       │   ├── shortlist.py
│       │   ├── evidence.py
│       │   └── response.py                   # final deterministic renderer
│       └── prompts/
│           ├── intent.txt
│           └── grounded_explanation.txt
├── tests/
│   ├── fixtures/
│   ├── unit/
│   ├── integration/
│   └── end_to_end/
├── logs/                                     # ignored
├── app.py                                    # Streamlit entry point
├── requirements.txt                          # pin after compatibility gate
├── .env.example                              # placeholders only
├── .gitignore
└── README.md
```

A subsequent implementation task specification should translate the following architecture work packages into small independently testable tasks. Do not begin coding before resolving blockers for that work package.

| Work package | Depends on | Gate / acceptance criterion |
|---|---|---|
| WP-01 Environment verification | Version/config decisions | Clean resolved environment, SQL/ODBC and Groq smoke tests, model availability recorded |
| WP-02 Data model and fixtures | BD-01, BD-07, BD-11, rubric anchors | Exact schema/contracts approved; 100 unique synthetic records; independently reviewed answer key |
| WP-03 SQL access | WP-01/02 | Exact matches for reference queries; read-only runtime and injection tests |
| WP-04 Document and vector index | WP-01/02 | Deterministic chunks, scoped retrieval, dimension/version/hash reconciliation |
| WP-05 Scoring/evidence | Approved BD-02/03/04, WP-02/03 | Hand calculations match tests; unknown not mistaken for zero; ties and gates deterministic |
| WP-06 LangGraph state and routing | WP-03/04/05, BD-05/06/09/12/13 | All route/transition tests pass, no shortlist drift, failure rollback |
| WP-07 Grounded decision + validation | WP-04/05/06, BD-08/10 | Claims verify to evidence ledger, invalid drafts not published |
| WP-08 Streamlit demo | WP-06/07 | Six core scenarios, isolation, visible evidence and safe errors |
| WP-09 Evaluation/release | All work packages, BD-14/15 | PRD acceptance suite and targets reviewed; documented limitations and local setup |

## 20. Mermaid architecture and workflow diagrams

### 20.1 System architecture — logical components and data flow

```mermaid
flowchart LR
    U["Consulting manager"] --> UI["Streamlit chat"]
    subgraph APP["Local Python application"]
        UI --> ORCH["Orchestration Agent<br/>intent and guards"]
        ORCH --> GRAPH["LangGraph conditional workflow"]
        GRAPH <--> STATE["Session-scoped committed state"]
        GRAPH --> DISC["Employee Discovery node"]
        GRAPH --> EVAL["Candidate Evaluation node"]
        GRAPH --> COMP["Comparison node"]
        DISC --> SQLT["SQL Retrieval Tool"]
        EVAL --> SQLT
        COMP --> SQLT
        DISC --> SEM["Semantic Retrieval Tool"]
        EVAL --> SEM
        COMP --> SEM
        EVAL --> SCORE["Deterministic Scoring Engine"]
        DISC --> DEC["Decision composer"]
        SCORE --> DEC
        COMP --> DEC
        DEC --> VAL["Validation Node"]
        VAL --> FINAL["Final Response Node"]
        FINAL --> UI
        FINAL --> STATE
    end
    SQLT --> SQL[("SQL Server<br/>emp_normalized")]
    SEM --> EMB["Local Sentence Transformers"]
    EMB --> VEC[("Local ChromaDB")]
    ORCH -. "bounded intent call" .-> GROQ["Groq LLM"]
    DEC -. "grounded synthesis call" .-> GROQ
    VAL -. "verify source evidence" .-> SQLT
    subgraph OFF["Offline maintenance"]
        SYN["100 synthetic fixture records"] --> LOAD["Validate and authorized load"]
        LOAD --> SQL
        SQL --> DOC["LangChain documents and chunks"]
        DOC --> IDX["Embed, reconcile and activate index"]
        IDX --> VEC
    end
```

SQL is authoritative; Chroma is derived. Dotted lines represent bounded model calls and evidence verification. No LLM has direct database access or score-write authority. Graph controls sequence; connections to retrieval tools express node dependencies, not parallel execution or unconstrained agent loops.

### 20.2 LangGraph conditional workflow

```mermaid
flowchart TD
    START([START]) --> O["Orchestration Agent<br/>intent interpretation"]
    O --> G{"Resolve scope and<br/>validate intent"}
    G -->|New or refine search| S["SQL exact eligibility"]
    G -->|Expand| EX["Authorize scope and size"]
    EX --> S
    S --> D["Discovery node<br/>stage matching sets"]
    D --> R["Semantic retrieval + SQL evidence"]
    G -->|Rank / reassess| H["SQL rehydrate referenced IDs"]
    G -->|Compare| H
    H --> R
    R --> M{"Intent"}
    M -->|Discovery / expand| DC["Decision composer"]
    M -->|Rank / reassess| EV["Candidate evaluation"]
    EV --> SC["Deterministic scoring"]
    SC --> DC
    M -->|Compare| CP["Comparison node"]
    CP --> DC
    DC --> V["Validation Node"]
    G -->|Shortlist reset| RS["Stage reset delta"]
    RS --> V
    G -->|Session reset| NS["Stage new session / clear context"]
    NS --> V
    G -->|Ambiguous or unsupported| CQ["Clarify or scope limitation"]
    CQ --> V
    S -. "required failure" .-> ER["Safe error / stale result"]
    H -. "required failure" .-> ER
    R -. "required failure" .-> ER
    O -. "unrecoverable interpretation failure" .-> ER
    EV -. "invalid evidence or scoring" .-> ER
    ER --> V
    V --> K{"Valid substantive result<br/>or authorized reset?"}
    K -->|Yes| C["Commit approved delta<br/>render final response"]
    K -->|No / clarification / error| F["Preserve committed decision state<br/>render safe response"]
    C --> END([END])
    F --> END
```

A successful empty discovery is a valid result. A model-synthesis failure with verified deterministic result can use the validated template; a required retrieval/source-validation failure cannot commit a substantive change. A shortlist reset preserves chat; a full session reset starts a fresh thread.

### 20.3 Progressive candidate journey and state changes

```mermaid
sequenceDiagram
    participant M as Manager
    participant G as LangGraph
    participant S as SQL Server
    participant V as Chroma evidence
    participant E as Scoring / validation
    M->>G: Discover all four required skills
    G->>S: Exact ALL skill predicates
    S-->>G: Eligible pool P
    G->>V: Retrieve evidence only for P
    G->>E: Validate discovery evidence
    G-->>M: P and matching evidence
    M->>G: Top three PMs from these
    G->>S: Rehydrate P
    G->>V: PM evidence for P
    G->>E: Gate and rank P deterministically
    G-->>M: Top subset T; retain P
    M->>G: Compare their prior experience
    G->>S: Rehydrate T
    G->>V: Project/domain evidence for T
    G->>E: Validate comparison, no scoring
    G-->>M: Comparison C = T
    M->>G: Prioritize insurance over technical
    G->>S: Rehydrate C with same mandatory filters
    G->>V: Insurance and technical evidence for C
    G->>E: Recalculate weights and rank C
    G-->>M: Revised ranking, same C
    M->>G: Prioritize technical, same candidates
    G->>S: Rehydrate C
    G->>E: Re-score verified C evidence
    G-->>M: Prior vs revised ranks, same C
```

### 20.4 Offline ingestion and consistency

```mermaid
flowchart TD
    A["Seeded synthetic generator<br/>100 profiles + manifest"] --> B{"Schema, taxonomy and<br/>evidence checks"}
    B -->|Fail| X["Stop and correct fixture"]
    B -->|Pass| C["Authorized transactional load"]
    C --> D[("SQL Server emp_normalized")]
    D --> E["Read back snapshot and source hashes"]
    E --> F["Create per-employee and per-project documents"]
    F --> G["Evidence-aware chunking"]
    G --> H["Local sentence embeddings"]
    H --> I[("Staging Chroma collection")]
    I --> J{"IDs, version, hashes, dimension<br/>and retrieval checks pass?"}
    J -->|No| Y["Do not activate index"]
    J -->|Yes| K["Activate collection and manifest"]
    K --> L["Enable read-only chat runtime"]
```

---

## Appendix A — PRD traceability matrix

| PRD requirements | Architecture coverage |
|---|---|
| FR-001 | Sections 1, 12, 15: Streamlit session chat and validated history |
| FR-002, FR-005, FR-007, FR-008 | Sections 4–6, 9: source of truth, exact filters, aliases, counts |
| FR-003, FR-004 | Sections 10–11: guarded intent and routing |
| FR-006, FR-021, FR-022, FR-028 | Sections 6–9, 15: scoped RAG, evidence ledger, unknown and consistency |
| FR-009, FR-010 | Sections 11–13: conversational state and scope resolution |
| FR-011–FR-013 | Sections 10, 14: PM rubric, deterministic scores and top-N |
| FR-014 | Sections 10–11, 13, 15: comparison |
| FR-015–FR-017 | Sections 12–14, 15: dynamic weights, fixed-set reassessment and deltas |
| FR-018–FR-020, FR-027 | Sections 11–13: expansion, reset, new search and session reset |
| FR-023, FR-024 | Sections 14–16: no result or evidence limitations, transparent advisory |
| FR-025 | Sections 4, 5, 9, 18: conditional availability |
| FR-026 | Sections 11, 15–16: failure handling and atomic decision update |
| FR-029 | Sections 1, 11, 17: unsupported real actions |
| NFR-001–NFR-014 | Sections 3, 6, 10–12, 14–18: performance, reproducibility, integrity, privacy/security, evidence, maintainability, testing, usability, logging, isolation, resilience, local scope, responsible use |
| AC-01–AC-18 / SM-01–SM-09 | Section 18 maps the acceptance cases and proposed thresholds explicitly |

## Appendix B — Open decisions, dependencies and risks

### B.1 Decision register

The individual AD-01–AD-14 dispositions are recorded in 05_Decision_Register.md. AD-01–08, AD-13–14 planning decisions are adopted; AD-09–12 remain PENDING actual local compatibility and configuration evidence. Target config and live test gates in 07_Environment_Verification.md; do not invent passes. AD-07 acceptance and AD-02 level anchors must be frozen before T04/T05 fixture construction, not after. Availability deferred under BD-07.

### B.2 Key risks and mitigations

| Risk | Mitigation |
|---|---|
| Incorrect skill equivalence | Controlled taxonomy, exact SQL, explicit ALL criteria, near-match fixtures |
| Hallucinated/unsupported employee evidence | SQL-source ledger, constrained response schema and deterministic rendering, no LLM scoring |
| Bias or arbitrary ranking | Job-relevant evidence only, explicit approved anchors, human oversight, unknown/gate policy, independent score tests |
| Shortlist drift | Distinct candidate sets, reference precedence, staged validated commits and regression tests |
| Stale vector index | Version/hash manifest, scoped filters, offline rebuild and fail-closed policy |
| Groq rate limits / dependency conflicts | Bounded calls, clear fallback, compatibility gate and mock tests |
| Configuration leakage | Read-only runtime, parameterization, secret handling, sanitized logs |
| Overengineering | One local Streamlit app, one graph/model, one consolidated table, derived local index, no separate infrastructure |

### B.3 Definition of architecture readiness

Planning architecture is ready after delegated policy closure. Full implementation still requires actual T02 compatibility/config evidence and phase-specific fixture/load integration gates. The schema and gold plan are frozen in 06_Data_Specification.md; actual generated fixture and tests are future T05/T06. No application implementation, database deployment or successful evaluation is claimed by this document.

## Appendix C — Technical references

These official documentation references support feature-level compatibility decisions; they do not establish that any exact package/model combination has been installed or tested in the user's environment.

- [R1] Microsoft Learn, [OPENJSON (Transact-SQL)](https://learn.microsoft.com/en-us/sql/t-sql/functions/openjson-transact-sql?view=sql-server-ver16) — SQL JSON parsing and compatibility level requirement.
- [R2] SQLAlchemy, [Microsoft SQL Server dialect documentation](https://docs.sqlalchemy.org/en/21/dialects/mssql.html) — SQL Server pyodbc integration; this reference is not a version pin.
- [R3] LangChain, [Python provider integrations](https://docs.langchain.com/oss/python/integrations/providers/overview) — Groq, Hugging Face and Chroma integration package families.
- [R4] LangChain, [Tools and thread-scoped context](https://docs.langchain.com/oss/python/langchain/tools) — thread identifiers and checkpointer context; verify graph-specific APIs using selected versions.
- [R5] Chroma, [Introduction](https://docs.trychroma.com/docs/overview/introduction) — document/embedding storage and metadata-constrained retrieval.

**End of document — ResourceIQ AI V1.0**
