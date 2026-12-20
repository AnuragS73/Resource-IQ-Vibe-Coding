# ResourceIQ AI V1.0 — Implementation Task Specification

| Document control | Value |
|---|---|
| Document | 03_Implementation_Specification.md |
| Product | ResourceIQ AI — Conversational Agentic RAG for Workforce Decision Intelligence |
| Version | V1.0 |
| Date | 19 December 2026 |
| Status | Revision 1.1 — planning decisions adopted; actual environment and task execution gates pending |
| Methodology | Vibe Coding: ChatGPT Projects for planning; VS Code + GitHub Copilot for execution |
| Scope | Local mini project, 100 synthetic employees, 8 phases, 27 independently reviewable tasks |
| Source of truth | 01_PRD.md; 02_System_Architecture.md; project instructions |

## 1. Purpose and source review

This document converts the approved product and architecture scope into a sequenced, testable implementation backlog. **No application implementation task, database operation, model-provider call, application test or application build has been executed in preparing this specification.** All acceptance criteria are future gates, not observed results.

**Revision 1.1 — 20 December 2026:** The owner delegated planning decisions to the assistant. Adopted policies are recorded in `05_Decision_Register.md`, the frozen data contract and independent fixture plan are in `06_Data_Specification.md`, and the unresolved actual environment gates and safe execution checklist are in `07_Environment_Verification.md`. These three companion documents govern any earlier draft language. No live service, local dependency lock, DB load or application test is claimed.

The separate data contract is docs/06_Data_Specification.md (T04 validates and implements it, T05 generates/finalizes the actual synthetic fixture). The three primary baseline filenames remain unchanged. Keep docs/05_Decision_Register.md and docs/07_Environment_Verification.md alongside them; historical assessment is not a coding specification.

### 1.1 System boundaries

- SQL Server is authoritative; `emp_normalized` holds exactly 100 synthetic profiles and a common immutable dataset version. SSMS is an administration tool, not the SQL engine.
- Structured SQL predicates decide mandatory eligibility; semantic retrieval is constrained to those employee IDs, not a competency score or a replacement for SQL.
- LangGraph owns decision state with session-only in-memory checkpointing and explicit conditional routes. Only orchestration and optional bounded grounded synthesis require the one Groq LLM. Discovery, comparison, evaluation, scoring, evidence retrieval, validation and final publishing are deterministic.
- Recommendations explain job-relevant evidence, uncertainty, weights and trade-offs; they are advisory for human review. No ranking on personal/protected attributes, names, demographics, inferred personality, salary or predicted job performance.
- Use a single local Streamlit app, SQLAlchemy/pyodbc, LangChain, Sentence Transformers (local embeddings), ChromaDB (derived local index), pandas where useful for offline checks/tables, pytest, Git/GitHub. No production HRMS, onboarding, authentication, Power BI, predictive workforce planning, salary optimization, automatic staffing, persistent cross-session history or extra cloud services.

### 1.2 Core decision journey and invariant

| Turn | User example | Expected scope and operation |
|---|---|---|
| 1 | Find employees with SQL, Microsoft Fabric setup, GenAI and LLM application experience. | SQL ALL (approved floors), derive eligible P, S=P, evidence scoped to P, R=P. |
| 2 | Who are the top three PM candidates among these employees? | Evaluate P with PM gates/rubric, return up to 3 ranked T; preserve P and S; R=T. |
| 3 | Compare their previous professional and domain experience. | C=T, R=C; compare evidence only; no reranking. |
| 4 | Insurance knowledge is more important than technical expertise. | Re-evaluate C, approved new weights and target domain; do not change hard filters or membership. |
| 5 | Now prioritize technical expertise; reassess the same candidates. | Re-evaluate all C, retain insurance target unless changed; disclose scenario rank changes. |
| 6 | Expand the shortlist to include more eligible candidates. | Explicit target/size; P outside target first, outside P only if authorized; deduplicate and disclose additions. |
| Additional mandatory case | Reset shortlist; then ask to rank; then new conversation. | Clear candidate-related state; ask scope before ranking; shortlist reset retains chat/approved filters; full reset clears conversation. |

P = discovered pool; S = working shortlist; T = displayed top-N; C = comparison scope; R = most recent unambiguous typed reference. Keep latest evaluated scope separate from T. Reassessment retains the entire resolved set even if some cannot be scored. A successful explicit new-search EMPTY may commit an empty scope; errors, stale data and clarification preserve last valid decision snapshot.

## 2. How to execute tasks using GitHub Copilot

1. Start from the local repository `Resource-IQ-Vibe-Coding`. Copy the three revised baseline Markdown documents and 05_Decision_Register.md, 06_Data_Specification.md, and 07_Environment_Verification.md into docs/ and keep them unchanged unless the owner approves a revision.
2. Work on **one task** at a time, in the order shown. Check its dependencies and decision gate; if not ready, record BLOCKED, not PASS. Use a feature branch or task-local changes; do not ask Copilot to build all phases at once.
3. Open Copilot Chat in VS Code, select Plan Mode where supported. Attach the three source docs, companion decision/data/environment specs and current task section. Paste the task's Plan Mode prompt. Require read-only planning, proposed file diff/interface/test approach and any questions. If the installed Copilot client lacks a named Plan Mode, use its planning/read-only chat workflow with the same restrictions.
4. Review/approve the plan manually. Then select Agent Mode, paste the task's Agent Mode prompt, and grant only necessary actions. Do not authorize installing unrelated dependencies, changing approved requirements, connecting to unapproved databases, retrieving credentials, or editing outside the task without review.
5. Review changed files, inspect diff, run task-specific tests and any impacted previous tests; for DB/live-provider checks explicitly use approved local synthetic environment. Record actual command output, evidence, status and blockers. No mock-only test substitutes for a required live integration gate.
6. Commit manually with the suggested commit message after review. Never let a prompt silently commit/push or write secret values. Move on only after dependencies are accepted. Unrelated task work goes in a separate change.

### 2.1 Shared definitions

**Definition of Ready (per task):** dependencies accepted; relevant BD/AD decisions signed off; files and interfaces agreed; fixtures/expected results available; necessary credentials/configured environment verified locally; tests and review method understood.

**Definition of Done (per task):** code limited to task ownership; requirements and acceptance criteria satisfied with recorded evidence; task tests + impacted regressions pass; external tests either pass or explicitly block readiness; no secrets, real data or unrelated changes; diff reviewed; approved commit created. Until then task is NOT STARTED, IN PROGRESS, BLOCKED or FAILED, not ACCEPTED.

**Test command convention:** commands below are prospective examples for the specified repo layout/marker setup. Run in the chosen project venv from repo root, using configured local test services. T01 establishes pytest discovery/import/markers. T02 verifies actual dependency versions and platform; commands and flags must be documented in runbook, not assumed to work. A fixture/test double is permitted for isolated tests, not a fake production fallback. All changes, including SQL DDL/load and actual API calls, are for future Copilot execution with owner authorization.

**Standard prompt guardrail (applies to both modes):** read the source docs and exact task before action; never add real employee data, secrets, arbitrary model-generated SQL, production infrastructure, automated staffing actions or LLM-generated scores. Preserve previously accepted behavior, do not duplicate modules, and do not silently resolve pending owner decisions.

## 3. Decision and environment gates

| Gate | Decisions/dependencies (source register) | Confirm before |
|---|---|---|
| G1 Scope | AD-14; BD-10 advisory use; delegated planning closure; owner authorization for local actions and final release | T01, final release |
| G2 Technology | AD-09 Python, packages/lock/OS; AD-10 SQL instance/DB/schema/runtime vs loader auth, ODBC/TLS/compatibility; AD-11 Groq model/key quota/structured output; AD-12 embedding ID/revision/license/dimension/tokenizer/Chroma path | T02 and dependent live checks |
| G3 Data/taxonomy | AD-01 / BD-01, BD-11: canonical roles/domains/skills/levels/aliases, ALL vs ANY; AD-04 / BD-07 capacity deferred / unavailable in V1 | T04 |
| G4 Scoring | AD-02 / BD-02, BD-03, BD-04: adopted PM gates, rubric, technical/domain scope, weights, coverage, ties, priority mappings | T04 level anchors, T05 fixture design and T18–T21 |
| G5 Data fixture | AD-13: deterministic seed, cohort sizes/IDs, gold answer key independently reviewed; AD-08 / BD-15 refresh and version/hash rules | T05–T09 |
| G6 Context | AD-03 / BD-05, BD-06, BD-12, BD-13 reference precedence, expansion size/authorization, clarification/shortlist reset; AD-06 / BD-09 session-only history | T15–T17 |
| G7 Evidence/UX | AD-05 / BD-08, BD-10 citation contract, advisory semantics and human review | T11, T22–T23 |
| G8 Evaluation | AD-07 / BD-14 success thresholds adopted, gold plan and local environment/live provider verification | T05/T17 labeled fixture construction; T25–T27 execution |

**Configuration register: target values in 07_Environment_Verification.md; actual environment values remain unverified.** Python minor/patch and OS, all compatible direct/transitive package versions, SQL Server engine/edition/instance and DB compatibility >=130, database/schema, driver and encryption/certificate settings, runtime SELECT principal and offline loader principal, approved auth mode and conditional user/password, Groq key/model/settings, public local HF model ID/revision/license (HF token only if required), embedding dimension/max token length/normalization/metric, Chroma path and active manifest, rubric/taxonomy/dataset versions, budgets/timeouts/log level. No API key is needed for local embeddings or Chroma unless access to a gated model requires an HF token. Keep secrets only in local environment; never prompt with or commit them.

## 4. Phase summary and dependency gates

Tasks listed below are implementation work packages; each is small enough for a focused plan, diff and acceptance review. Parallel work is optional only when dependencies and file ownership permit; the recommended approach is sequential.

| Phase | Tasks | Count | Exit gate |
|---|---|---:|---|
| 1. Project initialization and environment setup | T01–T03 | 3 | Repository, environment checks, compatible lock and typed contracts accepted. |
| 2. SQL Server schema and synthetic employee data | T04–T07 | 4 | 100 valid synthetic profiles, independently reviewed gold answers, authorized load and exact SQL sets verified. |
| 3. RAG ingestion, embeddings and retrieval | T08–T10 | 3 | Deterministic evidence documents, reconciled persistent index and scoped retrieval verified. |
| 4. Specialized agents and deterministic tools | T11–T14 | 4 | Evidence, discovery, comparison and bounded model adapter independently tested. |
| 5. LangGraph orchestration and conversation memory | T15–T17 | 3 | Deterministic state transitions, contextual reference resolution and conditional routes proven using test ports only. |
| 6. Dynamic scoring, candidate comparison and recommendations | T18–T22 | 5 | Approved deterministic rubric, weights, scoring, fixed-population reassessment and real validated publication wired. |
| 7. Streamlit frontend and end-to-end integration | T23–T24 | 2 | Local Streamlit frontend, production-handler composition, session safety and runtime smoke accepted. |
| 8. Testing, evaluation and documentation | T25–T27 | 3 | Mandatory tests, measured evaluation, human-reviewed demonstration and runbook accepted; release decision recorded. |
| **Total** | **T01–T27** | **27** | Required exit condition: all tasks reviewed; no unresolved mandatory blocker. |

### Task navigation index

| Task | Work package |
|---|---|
| [T01](#t01--initialize-the-repository-and-development-workflow) | Initialize the repository and development workflow |
| [T02](#t02--verify-stack-compatibility-and-configure-local-environment) | Verify stack compatibility and configure local environment |
| [T03](#t03--define-shared-typed-contracts-and-status-vocabulary) | Define shared typed contracts and status vocabulary |
| [T04](#t04--freeze-employee-schema-and-canonical-taxonomy) | Freeze employee schema and canonical taxonomy |
| [T05](#t05--generate-exactly-100-controlled-synthetic-profiles-and-independent-answer-keys) | Generate exactly 100 controlled synthetic profiles and independent answer keys |
| [T06](#t06--load-and-reconcile-the-sql-server-snapshot-offline) | Load and reconcile the SQL Server snapshot offline |
| [T07](#t07--implement-read-only-sql-connectivity-and-exact-structured-filtering) | Implement read-only SQL connectivity and exact structured filtering |
| [T08](#t08--build-deterministic-sql-derived-langchain-documents-and-chunks) | Build deterministic SQL-derived LangChain documents and chunks |
| [T09](#t09--implement-local-embeddings-and-reconciled-chroma-index-build) | Implement local embeddings and reconciled Chroma index build |
| [T10](#t10--implement-scoped-semantic-evidence-retrieval) | Implement scoped semantic evidence retrieval |
| [T11](#t11--implement-the-canonical-evidence-ledger) | Implement the canonical evidence ledger |
| [T12](#t12--build-the-employee-discovery-agent-as-a-deterministic-handler) | Build the Employee Discovery Agent as a deterministic handler |
| [T13](#t13--build-the-comparison-agent) | Build the Comparison Agent |
| [T14](#t14--add-the-bounded-shared-groq-model-adapter) | Add the bounded shared Groq model adapter |
| [T15](#t15--implement-the-committed-conversation-state-and-transition-rules) | Implement the committed conversation state and transition rules |
| [T16](#t16--implement-contextual-scope-resolution-and-shortlist-operations) | Implement contextual scope resolution and shortlist operations |
| [T17](#t17--build-the-orchestration-agent-and-langgraph-conditional-skeleton) | Build the Orchestration Agent and LangGraph conditional skeleton |
| [T18](#t18--implement-approved-pm-evidence-rubric-and-role-gates) | Implement approved PM evidence rubric and role gates |
| [T19](#t19--implement-priority-interpretation-and-deterministic-weight-normalization) | Implement priority interpretation and deterministic weight normalization |
| [T20](#t20--implement-pure-deterministic-scoring-and-top-n-evaluation) | Implement pure deterministic scoring and top-N evaluation |
| [T21](#t21--implement-fixed-population-reassessment-and-ranking-change-explanation) | Implement fixed-population reassessment and ranking change explanation |
| [T22](#t22--compose-grounded-advisory-responses-validate-and-commit-real-graph-routes) | Compose grounded advisory responses, validate and commit real graph routes |
| [T23](#t23--build-streamlit-session-chat-and-result-presentation) | Build Streamlit session chat and result presentation |
| [T24](#t24--assemble-local-application-runtime-and-diagnostics) | Assemble local application runtime and diagnostics |
| [T25](#t25--build-the-cross-component-regression-and-end-to-end-acceptance-suite) | Build the cross-component regression and end-to-end acceptance suite |
| [T26](#t26--evaluate-routing-retrieval-grounding-ranking-and-latency) | Evaluate routing, retrieval, grounding, ranking and latency |
| [T27](#t27--finalize-developer-runbook-demonstration-and-release-gate) | Finalize developer runbook, demonstration and release gate |

## 5. Detailed implementation tasks

All tasks start as **NOT STARTED**. The tests and prompts are intended for future execution in VS Code, not operations performed in this document.

## Phase 1: Project initialization and environment setup

**Phase exit gate:** Repository, environment checks, compatible lock and typed contracts accepted.

### T01 — Initialize the repository and development workflow

- **Task ID:** T01
- **Task name:** Initialize the repository and development workflow
- **Objective:** Create a clean, reviewable Git repository and modular Python layout for the local mini project.
- **Related PRD requirement IDs:** NFR-004, NFR-007, NFR-013
- **Dependencies:** None; owner confirms local repository and docs location.
- **Files to create or modify:**
  - `docs/01_PRD.md` (copy unchanged)
  - `docs/02_System_Architecture.md` (copy unchanged)
  - `docs/03_Implementation_Specification.md` (copy unchanged)
  - `.gitignore`
  - `README.md` (initial scaffold)
  - `pyproject.toml` (package/test discovery)
  - `src/resourceiq/__init__.py`
  - `tests/conftest.py`
  - `tests/unit/test_project_layout.py`

**Detailed implementation requirements**

- Apply SEC-EX-01 only to the designated local `ANURAGSC-73\SQLEXPRESS01` instance. Preserve encryption and secure defaults outside that opt-in.
- Inspect the existing repository first; do not overwrite existing work.
- Use the architecture's src/resourceiq package, config, database, scripts, data/synthetic, tests/unit, tests/integration, tests/end_to_end and docs/evaluation directories.
- Establish a supported local install/import layout and pytest markers for unit, integration, real_provider, and e2e.
- Ignore virtual environments, .env, local secrets, caches, logs, Chroma, generated runtime files and database artifacts; retain synthetic fixtures and approved docs.
- Record a one-task-per-review workflow, manual commits, and the local-only V1 scope.
- Do not implement runtime components.

**Expected output:** Repository skeleton, baseline documents, importable package, and test discovery.

**Acceptance criteria**

- [ ] Approved documents unchanged.
- [ ] imports and test discovery succeed from repo root.
- [ ] secret/derived paths ignored.
- [ ] no existing files lost.
- [ ] no application behavior or credentials introduced.

**Testing instructions**

Run git status --short, git diff --check and git check-ignore .env data/chroma/index logs/app.log. For the T01 layout test, use an owner-approved available Python/pytest bootstrap environment (temporary; not a compatibility pin) and python -m pytest tests/unit/test_project_layout.py -q. Verify a clean clone can locate the docs and package. T02 selects and locks the final environment and reruns the layout test.

**GitHub Copilot Plan Mode prompt**

```text
Plan T01 only — Initialize the repository and development workflow. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T01 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (None; owner confirms local repository and docs location.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Create a clean, reviewable Git repository and modular Python layout for the local mini project. Explain how to test these acceptance conditions: Approved documents unchanged; imports and test discovery succeed from repo root; secret/derived paths ignored; no existing files lost; no application behavior or credentials introduced. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T01 — Initialize the repository and development workflow using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: docs/01_PRD.md (copy unchanged), docs/02_System_Architecture.md (copy unchanged), docs/03_Implementation_Specification.md (copy unchanged), .gitignore, README.md (initial scaffold), pyproject.toml (package/test discovery), src/resourceiq/__init__.py, tests/conftest.py, tests/unit/test_project_layout.py. Deliver: Repository skeleton, baseline documents, importable package, and test discovery. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run git status --short, git diff --check and git check-ignore .env data/chroma/index logs/app.log. For the T01 layout test, use an owner-approved available Python/pytest bootstrap environment (temporary; not a compatibility pin) and python -m pytest tests/unit/test_project_layout.py -q. Verify a clean clone can locate the docs and package. T02 selects and locks the final environment and reruns the layout test. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `chore: initialize ResourceIQ repository and review workflow`

---

### T02 — Verify stack compatibility and configure local environment

- **Task ID:** T02
- **Task name:** Verify stack compatibility and configure local environment
- **Objective:** Select a reproducible compatible runtime and supply validated, secret-safe settings.
- **Related PRD requirement IDs:** FR-026, NFR-004, NFR-007, NFR-012, NFR-013
- **Dependencies:** T01; AD-09–AD-12 environment selections, owner supplies local service access without sharing secrets in chat.
- **Files to create or modify:**
  - `requirements.txt`
  - `requirements-lock.txt`
  - `.env.example`
  - `config/settings.example.json`
  - `src/resourceiq/settings.py`
  - `src/resourceiq/errors.py`
  - `scripts/check_environment.py`
  - `docs/environment.md`
  - `tests/unit/test_settings.py`

**Detailed implementation requirements**

- In a new 64-bit venv, resolve the complete stack together: SQLAlchemy/pyodbc, LangChain integrations and core, LangGraph/checkpoint support, langchain-groq, langchain-huggingface/sentence-transformers, langchain-chroma/chromadb, pandas, Streamlit, pytest and their transitive dependencies.
- Record actual Python/OS, resolved pins, model availability/license/revision, CPU dimension/token limit, SQL Server engine/compatibility >=130 and supported ODBC/TLS configuration.
- Configure DB server/database/schema/auth/driver, Groq key/model, embedding ID/revision, local Chroma/manifest paths, timeout/retry/context/recursion budgets and logging.
- No placeholders treated as usable credentials.
- Verify basic import, SQL connection/OPENJSON, Groq structured output, local embeddings, scoped temporary Chroma round trip, LangGraph thread persistence and Streamlit availability using disposable synthetic probes only; detailed feature tests belong to their owning tasks.
- Use a common sanitized error vocabulary and never expose secrets.

**Expected output:** Tested dependency/configuration matrix, pinned direct requirements and resolved lock, typed settings, safe environment diagnostics.

**Acceptance criteria**

- [ ] pip check succeeds.
- [ ] missing/malformed settings fail clearly.
- [ ] local secret values absent from examples/logs.
- [ ] each probe recorded PASS/FAIL/BLOCKED with environment version.
- [ ] unresolved external probes block dependent tasks, not silently pass.

**Testing instructions**

Run python -m pip check; python scripts/check_environment.py; python -m pytest tests/unit/test_settings.py -q; inspect generated environment report and secret diff. Re-create the venv with the lock, repeat import checks and rerun T01 layout tests. Only make provider calls with configured credentials and explicit developer approval.

**GitHub Copilot Plan Mode prompt**

```text
Plan T02 only — Verify stack compatibility and configure local environment. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T02 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T01; AD-09–AD-12 environment selections, owner supplies local service access without sharing secrets in chat.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Select a reproducible compatible runtime and supply validated, secret-safe settings. Explain how to test these acceptance conditions: pip check succeeds; missing/malformed settings fail clearly; local secret values absent from examples/logs; each probe recorded PASS/FAIL/BLOCKED with environment version; unresolved external probes block dependent tasks, not silently pass. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T02 — Verify stack compatibility and configure local environment using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: requirements.txt, requirements-lock.txt, .env.example, config/settings.example.json, src/resourceiq/settings.py, src/resourceiq/errors.py, scripts/check_environment.py, docs/environment.md, tests/unit/test_settings.py. Deliver: Tested dependency/configuration matrix, pinned direct requirements and resolved lock, typed settings, safe environment diagnostics. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pip check; python scripts/check_environment.py; python -m pytest tests/unit/test_settings.py -q; inspect generated environment report and secret diff. Re-create the venv with the lock, repeat import checks and rerun T01 layout tests. Only make provider calls with configured credentials and explicit developer approval. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `chore: verify dependencies and define validated local configuration`

---

### T03 — Define shared typed contracts and status vocabulary

- **Task ID:** T03
- **Task name:** Define shared typed contracts and status vocabulary
- **Objective:** Agree the stable interfaces that independently developed tools, graph nodes, scoring and UI will use.
- **Related PRD requirement IDs:** FR-003, FR-004, FR-005, FR-006, FR-009, FR-012, FR-021, FR-022, FR-026, FR-028, NFR-007, NFR-008
- **Dependencies:** T02; approve contract details from architecture §§9–10, 12, 15.
- **Files to create or modify:**
  - `src/resourceiq/contracts.py`
  - `tests/unit/test_contracts.py`
  - `docs/contracts.md`

**Detailed implementation requirements**

- Define typed serializable IntentResult, FilterSpec, CandidateSet, EvidenceItem, CriterionMeasure, RankingResult, ComparisonResult, ReassessmentResult, ResponseDraft, ValidatedResult and diagnostics; include request/snapshot IDs where relevant.
- Define enums for all graph intents, DOCUMENTED/DOCUMENTED_ABSENT/UNKNOWN, OK/EMPTY/INSUFFICIENT_EVIDENCE/NEED_CLARIFICATION/UNSUPPORTED/STALE/ERROR and explicit DEGRADED.
- Separate hard filters from weighted preferences and unique population from ordered rank.
- Distinguish unset scope from explicit empty.
- Enforce basic shapes, bounded N/IDs, numeric ranges, finite values and strict unknown fields; leave taxonomy validation, scoring rules and transitions to later tasks.
- Specify dependency-injected tool/handler ports (including evaluator/composer/validator) so graph may be tested before phase 6 without production stubs.
- No live connections or scoring.

**Expected output:** Versioned data contracts and example payload shapes in documentation.

**Acceptance criteria**

- [ ] Round-trip representative payloads.
- [ ] unknown enum/field, bad IDs, duplicates, NaN and invalid statuses rejected.
- [ ] null evidence level remains distinct from 0.
- [ ] mocks can implement ports without importing provider libraries.

**Testing instructions**

Run python -m pytest tests/unit/test_contracts.py -q; review examples for all statuses and consistent shape across the ports.

**GitHub Copilot Plan Mode prompt**

```text
Plan T03 only — Define shared typed contracts and status vocabulary. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T03 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T02; approve contract details from architecture §§9–10, 12, 15.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Agree the stable interfaces that independently developed tools, graph nodes, scoring and UI will use. Explain how to test these acceptance conditions: Round-trip representative payloads; unknown enum/field, bad IDs, duplicates, NaN and invalid statuses rejected; null evidence level remains distinct from 0; mocks can implement ports without importing provider libraries. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T03 — Define shared typed contracts and status vocabulary using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/contracts.py, tests/unit/test_contracts.py, docs/contracts.md. Deliver: Versioned data contracts and example payload shapes in documentation. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_contracts.py -q; review examples for all statuses and consistent shape across the ports. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: establish typed workflow and evidence contracts`

---

## Phase 2: SQL Server schema and synthetic employee data

**Phase exit gate:** 100 valid synthetic profiles, independently reviewed gold answers, authorized load and exact SQL sets verified.

### T04 — Freeze employee schema and canonical taxonomy

- **Task ID:** T04
- **Task name:** Freeze employee schema and canonical taxonomy
- **Objective:** Specify and implement the approved one-row-per-employee SQL schema, code dictionary and fixture validation rules.
- **Related PRD requirement IDs:** FR-002, FR-005, FR-007, FR-022, FR-025, FR-028, NFR-003, NFR-005
- **Dependencies:** T03; AD-01 (BD-01/11), AD-04 (BD-07), AD-02 (level anchors), AD-10.
- **Files to create or modify:**
  - `docs/06_Data_Specification.md`
  - `database/schema.sql`
  - `config/skill_taxonomy.json`
  - `src/resourceiq/data/profile_schema.py`
  - `tests/unit/test_profile_schema.py`

**Detailed implementation requirements**

- Use dbo.emp_normalized unless owner approves a different schema.
- Follow architecture §4: employee_id VARCHAR(8) PK, employee_name NVARCHAR(100), current_role_code VARCHAR(40), nullable total_experience_months SMALLINT, skills_json/projects_json/domains_json/competencies_json NVARCHAR(MAX), nullable professional_summary NVARCHAR(1500), optional available_capacity_pct TINYINT and availability_as_of DATE, dataset_version VARCHAR(40), updated_at_utc DATETIME2(0).
- Add appropriate SQL constraints for required fields, ranges, paired nulls and JSON validity; verify array roots, nested types, unique codes/project/evidence IDs, same-employee references, date/month consistency and evidence status-level consistency in offline validator.
- Implement adopted role/domain/competency/evidence type enums, alias precedence, strict locator grammar and canonical hashing from docs/06_Data_Specification.md; do not alter the planning contract without owner approval.
- UC-01 ALL: SQL>=2, FABRIC_SETUP>=2, GENAI_KNOWLEDGE>=1, LLM_APP_DELIVERY>=2; FABRIC_GENERAL and generic LLM knowledge do not qualify as setup/delivery.
- Availability is deferred in V1; both capacity columns NULL, disclose unavailable; no capacity filter.
- Use only job-relevant synthetic attributes.

**Expected output:** Approved schema/data dictionary, DDL, canonical config and pure validator.

**Acceptance criteria**

- [ ] Valid rows accepted.
- [ ] duplicate codes, dangling references, contradictory level/status, invalid dates/JSON/ranges rejected.
- [ ] no undocumented skills mapped.
- [ ] SQL constraint behavior verified on disposable development schema before loading.

**Testing instructions**

Run python -m pytest tests/unit/test_profile_schema.py -q; review DDL with SSMS on an authorized test database and test rejected inserts inside rollback transactions using loader rights. Do not modify unrelated DBs.

**GitHub Copilot Plan Mode prompt**

```text
Plan T04 only — Freeze employee schema and canonical taxonomy. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T04 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T03; AD-01 (BD-01/11), AD-04 (BD-07), AD-02 (level anchors), AD-10.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Specify and implement the approved one-row-per-employee SQL schema, code dictionary and fixture validation rules. Explain how to test these acceptance conditions: Valid rows accepted; duplicate codes, dangling references, contradictory level/status, invalid dates/JSON/ranges rejected; no undocumented skills mapped; SQL constraint behavior verified on disposable development schema before loading. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T04 — Freeze employee schema and canonical taxonomy using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: docs/06_Data_Specification.md, database/schema.sql, config/skill_taxonomy.json, src/resourceiq/data/profile_schema.py, tests/unit/test_profile_schema.py. Deliver: Approved schema/data dictionary, DDL, canonical config and pure validator. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_profile_schema.py -q; review DDL with SSMS on an authorized test database and test rejected inserts inside rollback transactions using loader rights. Do not modify unrelated DBs. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: define employee schema and evidence taxonomy`

---

### T05 — Generate exactly 100 controlled synthetic profiles and independent answer keys

- **Task ID:** T05
- **Task name:** Generate exactly 100 controlled synthetic profiles and independent answer keys
- **Objective:** Create a deterministic dataset that can demonstrate the entire decision journey instead of random-only mock data.
- **Related PRD requirement IDs:** FR-002, FR-005, FR-007, FR-011, FR-012, FR-015, FR-018, FR-022, FR-025, FR-028, NFR-003, NFR-005, NFR-008
- **Dependencies:** T04; AD-02 (approved rubric/gates/weights before constructing anchors), AD-13 seed and cohort plan.
- **Files to create or modify:**
  - `scripts/generate_synthetic_data.py`
  - `data/synthetic/employees.json`
  - `data/synthetic/manifest.json`
  - `tests/fixtures/expected_cases.json`
  - `tests/fixtures/ranking_gold.json`
  - `database/reference_queries.sql`
  - `tests/unit/test_synthetic_data.py`

**Detailed implementation requirements**

- Generate EMP001–EMP100 exactly once from docs/06_Data_Specification.md anchor table and filler cohorts, seed 20261220, fictional names, source-backed evidence and plausible histories. Independently validate the specified exact gold ID sets and scores before freezing. No real data.
- Use a fixed recorded seed, controlled load timestamp/snapshot and stable order/hashes.
- Curate several all-four matches including >=3 fully rankable PMs, generic Fabric and knowledge-only near matches, unknown vs explicitly absent evidence, below-gate and unknown-gate PMs, insurance vs technical contrast within the top-three comparison cohort, ties, scarcity, expansion both inside P and outside a deliberately narrow initial pool, no-match and availability request limitation cases.
- Include positive evidence references and explicit negative evidence; avoid real identifiers, protected attributes and invented performance metrics.
- Freeze manifest with seed/version/canonical hashes, cohort IDs, expected exact sets for 10 filter cases, expected transitions and hand-calculated scoring fixtures for at least five priority cases.
- Reference SQL and hand calculations must be independent of implementation under test; have owner review them before freezing.
- Include unchanged-ranking controls as well as rank reversals.

**Expected output:** 100-profile fixture, manifest, independently reviewed expected ID sets and scoring gold cases.

**Acceptance criteria**

- [ ] 100 unique canonical IDs, one version, schema validation on every record.
- [ ] same seed/config yields identical canonical fixture and hashes.
- [ ] every scenario cohort has meaningful independently verified expected behavior.
- [ ] no real data.
- [ ] All expected results explicitly reviewed, not generated by future retrieval/scoring functions.

**Testing instructions**

Run python scripts/generate_synthetic_data.py as the documented fixture command twice into disposable output locations and compare hashes; python -m pytest tests/unit/test_synthetic_data.py -q; independently inspect reference predicates and arithmetic. Freeze only after review.

**GitHub Copilot Plan Mode prompt**

```text
Plan T05 only — Generate exactly 100 controlled synthetic profiles and independent answer keys. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T05 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T04; AD-02 (approved rubric/gates/weights before constructing anchors), AD-13 seed and cohort plan.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Create a deterministic dataset that can demonstrate the entire decision journey instead of random-only mock data. Explain how to test these acceptance conditions: 100 unique canonical IDs, one version, schema validation on every record; same seed/config yields identical canonical fixture and hashes; every scenario cohort has meaningful independently verified expected behavior; no real data. All expected results explicitly reviewed, not generated by future retrieval/scoring functions. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T05 — Generate exactly 100 controlled synthetic profiles and independent answer keys using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: scripts/generate_synthetic_data.py, data/synthetic/employees.json, data/synthetic/manifest.json, tests/fixtures/expected_cases.json, tests/fixtures/ranking_gold.json, database/reference_queries.sql, tests/unit/test_synthetic_data.py. Deliver: 100-profile fixture, manifest, independently reviewed expected ID sets and scoring gold cases. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python scripts/generate_synthetic_data.py as the documented fixture command twice into disposable output locations and compare hashes; python -m pytest tests/unit/test_synthetic_data.py -q; independently inspect reference predicates and arithmetic. Freeze only after review. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: create reproducible synthetic workforce and gold fixtures`

---

### T06 — Load and reconcile the SQL Server snapshot offline

- **Task ID:** T06
- **Task name:** Load and reconcile the SQL Server snapshot offline
- **Objective:** Provide a controlled, atomic seed/load process and separate read-only runtime principal.
- **Related PRD requirement IDs:** FR-002, FR-026, FR-028, FR-029, NFR-003, NFR-004, NFR-005
- **Dependencies:** T02, T04, T05; owner-authorized dev database, schema and loader/runtime accounts; AD-10.
- **Files to create or modify:**
  - `scripts/load_employee_data.py`
  - `database/permissions.example.sql`
  - `docs/data_load.md`
  - `tests/integration/test_sql_snapshot.py`

**Detailed implementation requirements**

- Use approved fixture validator before loading.
- Separate loader/admin credential from runtime SELECT-only principal; never embed either credential.
- Apply schema to authorized synthetic-only test DB and load all rows in one transaction with explicit confirmation for a replace; no blanket DROP/TRUNCATE or changes to unrelated tables.
- Abort/rollback on any failure or unexpected source contents.
- Re-read approved projection and compare count, ID set, schema, dataset version and canonical row hashes; prevent partial publication.
- Document how to reproduce or deliberately refresh while runtime paused.
- Verify runtime SELECT permitted and writes/DDL prohibited using safe transaction or permission checks.

**Expected output:** Exactly 100 validated SQL records and reconciliation report; read-only runtime access proof.

**Acceptance criteria**

- [ ] DB has 100 unique matching IDs and row hashes, exact snapshot.
- [ ] forced failure produces no partial new snapshot.
- [ ] repeated intentional load is deterministic or explicitly rejected safely.
- [ ] runtime cannot INSERT/UPDATE/DELETE/DDL.

**Testing instructions**

Run the documented loader only against disposable synthetic DB using approved loader configuration; python -m pytest tests/integration/test_sql_snapshot.py -m integration -q; independently verify in SSMS count, distinct IDs, version and permissions. Check simulated bad fixture rollback.

**GitHub Copilot Plan Mode prompt**

```text
Plan T06 only — Load and reconcile the SQL Server snapshot offline. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T06 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T02, T04, T05; owner-authorized dev database, schema and loader/runtime accounts; AD-10.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Provide a controlled, atomic seed/load process and separate read-only runtime principal. Explain how to test these acceptance conditions: DB has 100 unique matching IDs and row hashes, exact snapshot; forced failure produces no partial new snapshot; repeated intentional load is deterministic or explicitly rejected safely; runtime cannot INSERT/UPDATE/DELETE/DDL. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T06 — Load and reconcile the SQL Server snapshot offline using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: scripts/load_employee_data.py, database/permissions.example.sql, docs/data_load.md, tests/integration/test_sql_snapshot.py. Deliver: Exactly 100 validated SQL records and reconciliation report; read-only runtime access proof. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run the documented loader only against disposable synthetic DB using approved loader configuration; python -m pytest tests/integration/test_sql_snapshot.py -m integration -q; independently verify in SSMS count, distinct IDs, version and permissions. Check simulated bad fixture rollback. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: add authorized atomic SQL snapshot loader`

---

### T07 — Implement read-only SQL connectivity and exact structured filtering

- **Task ID:** T07
- **Task name:** Implement read-only SQL connectivity and exact structured filtering
- **Status:** ACCEPTED by project owner on 20 December 2026 following final runtime identity and underlying-table permission validation; see [the T07 verification record](./sql-retrieval.md).
- **Objective:** Deliver the authoritative SQL Retrieval Tool with safe parameterized queries and exact membership.
- **Related PRD requirement IDs:** FR-002, FR-005, FR-007, FR-008, FR-018, FR-022, FR-023, FR-025, FR-026, FR-028, FR-029, NFR-003, NFR-004, NFR-008
- **Dependencies:** T03, T04, T06; compatible SQL/ODBC verified.
- **Files to create or modify:**
  - `src/resourceiq/data/sql_retrieval.py`
  - `tests/unit/test_sql_retrieval.py`
  - `tests/integration/test_sql_filters.py`

**Detailed implementation requirements**

- Build SQLAlchemy mssql+pyodbc engine with approved driver/auth/TLS and timeout; use bound values and allowlisted query templates/JSON paths only.
- OPENJSON typed projections enforce DOCUMENTED status and minimum levels, ALL per distinct skill by EXISTS or division; ANY only explicitly requested.
- Apply domain/role/experience/capacity and optional authorized ID scope; no LIKE or model-generated SQL; current role title only when explicitly filtered.
- Provide discovery, hydration-by-ID and exact source-ref fetch modes; return sorted distinct IDs, total count, filters, snapshot, typed facts, known unknown/exclusion indicators and safe diagnostics.
- Distinguish empty from error or stale; validate count/version and reject changed scoped records.
- Unknown or stale availability cannot qualify; unsupported availability disclosed.
- No writing or fallback to vector store.

**Expected output:** Reusable SQL retrieval service with source references and integration results.

**Acceptance criteria**

- [x] All 10 reference query ID sets equal approved gold sets.
- [x] generic Fabric/unknown/absent excluded from mandatory matches.
- [x] stable unique counts, explicit ANY, in-scope hydration, version checks, injection attempts cannot execute SQL.
- [x] exceptions typed and sanitized.

**Testing instructions**

Run python -m pytest tests/unit/test_sql_retrieval.py -q then python -m pytest tests/integration/test_sql_filters.py -m integration -q with runtime credentials. Compare reference_queries.sql independently in SSMS and test unknown/outdated capacity, no match, malformed filters, connection errors and stale snapshot.

**GitHub Copilot Plan Mode prompt**

```text
Plan T07 only — Implement read-only SQL connectivity and exact structured filtering. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T07 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T03, T04, T06; compatible SQL/ODBC verified.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Deliver the authoritative SQL Retrieval Tool with safe parameterized queries and exact membership. Explain how to test these acceptance conditions: All 10 reference query ID sets equal approved gold sets; generic Fabric/unknown/absent excluded from mandatory matches; stable unique counts, explicit ANY, in-scope hydration, version checks, injection attempts cannot execute SQL; exceptions typed and sanitized. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T07 — Implement read-only SQL connectivity and exact structured filtering using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/data/sql_retrieval.py, tests/unit/test_sql_retrieval.py, tests/integration/test_sql_filters.py. Deliver: Reusable SQL retrieval service with source references and integration results. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_sql_retrieval.py -q then python -m pytest tests/integration/test_sql_filters.py -m integration -q with runtime credentials. Compare reference_queries.sql independently in SSMS and test unknown/outdated capacity, no match, malformed filters, connection errors and stale snapshot. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: implement parameterized authoritative SQL retrieval`

---

## Phase 3: RAG ingestion, embeddings and retrieval

**Phase exit gate:** Deterministic evidence documents, reconciled persistent index and scoped retrieval verified.

### T08 — Build deterministic SQL-derived LangChain documents and chunks

- **Task ID:** T08
- **Task name:** Build deterministic SQL-derived LangChain documents and chunks
- **Status:** ACCEPTED for the T09 dependency after the authorized focused and full offline checks passed.
- **Objective:** Transform the source snapshot into traceable professional evidence documents.
- **Related PRD requirement IDs:** FR-006, FR-021, FR-022, FR-028, NFR-003, NFR-005, NFR-006
- **Dependencies:** T05, T07; AD-08 (refresh), AD-12 (tokenizer and max tokens).
- **Files to create or modify:**
  - `src/resourceiq/data/document_builder.py`
  - `tests/unit/test_document_builder.py`
  - `docs/document-builder.md`

**Detailed implementation requirements**

- Produce one profile document per employee plus one per project/internal training record.
- Chunk by evidence boundaries, deterministic order and part index; proposed target 150–220 tokens and <=20 overlap only on long text, bounded by measured embedding tokenizer max including header.
- Preserve project/evidence ID and offsets even across long splits; never combine employees or invent narratives.
- Attach stable chunk_id, employee_id, dataset_version, source_table, document_type, project_id/domain_code (reserved PROFILE/NONE as needed), source_locator, chunk_part, row_hash, content_hash, document_schema_version and index_version; scalar metadata with detailed manifest reference map.
- Require at least one profile chunk per ID, unique chunk IDs and canonical hashes.
- Make transformation independent of vector store and LLM.

**Expected output:** Deterministic document list plus chunk-to-source inventory.

**Acceptance criteria**

- [x] All 100 employees covered.
- [x] Stable IDs/hashes across runs.
- [x] Every evidence locator resolves to the correct employee/source row.
- [x] No cross-employee chunk.
- [x] Token bound met, including special tokens.
- [x] Unknown input is never manufactured.

**Verification record:** The focused T08 suite passed (10 tests); the current
offline unit suite passed (92 tests); and `pip check` found no broken
requirements. The approved snapshot produced 277 source documents and 1,551
chunks, covering 100 employee IDs with no duplicate chunk IDs. Measured chunk
lengths were 71-119 tokens, including identifiers and special tokens. The
authorized T09 prompt conditionally accepted T08 after these checks passed.
See [`document-builder.md`](document-builder.md) for the full execution record.

**Testing instructions**

Run python -m pytest tests/unit/test_document_builder.py -q with fixture plus long/non-ASCII/empty source cases; compare repeated inventory and manually inspect a project/evidence boundary.

**GitHub Copilot Plan Mode prompt**

```text
Plan T08 only — Build deterministic SQL-derived LangChain documents and chunks. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T08 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T05, T07; AD-08 (refresh), AD-12 (tokenizer and max tokens).). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Transform the source snapshot into traceable professional evidence documents. Explain how to test these acceptance conditions: All 100 employees covered; stable IDs/hashes across runs; every evidence locator resolves to correct row; no cross-employee chunk; token bound met; unknown input never manufactured. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T08 — Build deterministic SQL-derived LangChain documents and chunks using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/data/document_builder.py, tests/unit/test_document_builder.py. Deliver: Deterministic document list plus chunk-to-source inventory. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_document_builder.py -q with fixture plus long/non-ASCII/empty source cases; compare repeated inventory and manually inspect a project/evidence boundary. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: build traceable employee evidence documents`

---

### T09 — Implement local embeddings and reconciled Chroma index build

- **Task ID:** T09
- **Task name:** Implement local embeddings and reconciled Chroma index build
- **Status:** IMPLEMENTED; local acceptance checks passed; awaiting project-owner acceptance. T10 has not started.
- **Objective:** Build the derived persistent index offline using the selected embedding model and versioned activation.
- **Related PRD requirement IDs:** FR-006, FR-026, FR-028, NFR-003, NFR-005, NFR-012
- **Dependencies:** T02, T07, T08; AD-08, AD-12 resolved, approved model revision/license and local directory.
- **Files to create or modify:**
  - `src/resourceiq/data/embeddings.py`
  - `src/resourceiq/data/vector_index.py`
  - `scripts/build_vector_index.py`
  - `tests/unit/test_index_manifest.py`
  - `tests/integration/test_index_build.py`

**Detailed implementation requirements**

- Use local Sentence Transformers adapter, same model/revision/tokenizer/preprocessing/normalization for documents and queries, verified dimension and cosine metric; no hosted embedding calls.
- Build versioned Chroma collection in staging, record manifest with employee/chunk IDs, hashes, version, model config, dimension, metric and source inventory.
- Reconcile expected SQL snapshot/row hashes, full chunk IDs, counts and known retrieval probes; activate manifest only after all checks.
- Offline full rebuild with app evaluation paused; no index modification on chat.
- Failed rebuild must not serve stale index against changed SQL.
- Test persistence/reopen; ignore local index in Git.

**Expected output:** Persistent Chroma index, manifest and reconciliation report.

**Acceptance criteria**

- [x] All 100 IDs present (chunk count not necessarily 100), dimensions/model/hash/version agree, no extras, reopen works.
- [x] Bad or incomplete build is not activated.
- [x] Changed source snapshot produces stale status.
- [x] No secret/API embedding dependency.

**Verification record:** Local CPU model load at the pinned revision passed in
offline mode; vectors were finite, 384-dimensional and unit-normalized.
Persistent Chroma reconciliation passed for 100 employees and 1,551 chunks,
including exact snapshot/row/chunk hashes, cosine configuration and process
reopen. All 10 approved scoped retrieval probes matched their expected source
references at k<=5. The active manifest was verified after the build; unit,
integration, dependency and repository checks are recorded in
[`document-builder.md`](document-builder.md). No SQL connection, package
installation, model download, T10 work, commit, or push was performed.

**Testing instructions**

Run python -m pytest tests/unit/test_index_manifest.py -q; with approved data/model run python scripts/build_vector_index.py using documented configuration, then python -m pytest tests/integration/test_index_build.py -m integration -q against temporary Chroma location. Tamper with manifest and test failed activation.

**GitHub Copilot Plan Mode prompt**

```text
Plan T09 only — Implement local embeddings and reconciled Chroma index build. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T09 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T02, T07, T08; AD-08, AD-12 resolved, approved model revision/license and local directory.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Build the derived persistent index offline using the selected embedding model and versioned activation. Explain how to test these acceptance conditions: All 100 IDs present (chunk count not necessarily 100), dimensions/model/hash/version agree, no extras, reopen works; bad or incomplete build not activated; changed SQL produces stale status; no secret/API embedding dependency. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T09 — Implement local embeddings and reconciled Chroma index build using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/data/embeddings.py, src/resourceiq/data/vector_index.py, scripts/build_vector_index.py, tests/unit/test_index_manifest.py, tests/integration/test_index_build.py. Deliver: Persistent Chroma index, manifest and reconciliation report. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_index_manifest.py -q; with approved data/model run python scripts/build_vector_index.py using documented configuration, then python -m pytest tests/integration/test_index_build.py -m integration -q against temporary Chroma location. Tamper with manifest and test failed activation. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: build and reconcile persistent local vector index`

---

### T10 — Implement scoped semantic evidence retrieval

- **Task ID:** T10
- **Task name:** Implement scoped semantic evidence retrieval
- **Objective:** Return relevant qualitative passages only for authorized employees with snapshot and source metadata.
- **Related PRD requirement IDs:** FR-006, FR-021, FR-022, FR-026, FR-028, NFR-003, NFR-006, NFR-012
- **Dependencies:** T07, T08, T09
- **Files to create or modify:**
  - `src/resourceiq/data/semantic_retrieval.py`
  - `tests/unit/test_semantic_retrieval.py`
  - `tests/integration/test_scoped_retrieval.py`

**Detailed implementation requirements**

- Validate current manifest/model and requested snapshot, nonempty authorized scope, evidence query/template and budgets.
- Filter Chroma by dataset version and candidate ID before search; query per candidate or bounded groups, initially test top-k=3 per candidate/criterion; dedupe chunk IDs; independently reject any returned wrong employee/version/hash/locator.
- Return EvidenceItems with passage and optional retrieval distance, missing/partial evidence markers, elapsed time and typed statuses.
- Rehydrate canonical source statements by exact reference through T07 when verifying metadata; exact rubric evidence completeness is T11.
- Distinguish retrieval no-hit (not proof of absence and not competency unknown where exact source refs remain valid) from outage/stale, and exact source integrity failure.
- Never adjust membership or infer skill/scoring from distance.
- Bound LLM-ready excerpts without truncating eligible ID count.

**Expected output:** Scoped RAG service and annotated evidence retrieval diagnostics.

**Acceptance criteria**

- [ ] Zero out-of-scope/version leakage even with adversarial mock hits.
- [ ] no-hit unknown, wrong hash stale/error.
- [ ] retrieval reproducible under fixed index.
- [ ] relevant known evidence found and Recall@k reported.
- [ ] no auto rebuild or Chroma-only substitution.

**Testing instructions**

Run python -m pytest tests/unit/test_semantic_retrieval.py -q; python -m pytest tests/integration/test_scoped_retrieval.py -m integration -q; query paraphrases for insurance/ownership, force wrong metadata, empty set, outage, stale index; compare human-annotated hits.

**GitHub Copilot Plan Mode prompt**

```text
Plan T10 only — Implement scoped semantic evidence retrieval. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T10 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T07, T08, T09). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Return relevant qualitative passages only for authorized employees with snapshot and source metadata. Explain how to test these acceptance conditions: Zero out-of-scope/version leakage even with adversarial mock hits; no-hit unknown, wrong hash stale/error; retrieval reproducible under fixed index; relevant known evidence found and Recall@k reported; no auto rebuild or Chroma-only substitution. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T10 — Implement scoped semantic evidence retrieval using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/data/semantic_retrieval.py, tests/unit/test_semantic_retrieval.py, tests/integration/test_scoped_retrieval.py. Deliver: Scoped RAG service and annotated evidence retrieval diagnostics. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_semantic_retrieval.py -q; python -m pytest tests/integration/test_scoped_retrieval.py -m integration -q; query paraphrases for insurance/ownership, force wrong metadata, empty set, outage, stale index; compare human-annotated hits. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: retrieve semantic evidence within authorized SQL scope`

---

## Phase 4: Specialized agents and deterministic tools

**Phase exit gate:** Evidence, discovery, comparison and bounded model adapter independently tested.

### T11 — Implement the canonical evidence ledger

- **Task ID:** T11
- **Task name:** Implement the canonical evidence ledger
- **Objective:** Unify SQL facts and retrieved passages into verified, citation-ready evidence for all downstream agents.
- **Related PRD requirement IDs:** FR-006, FR-008, FR-011, FR-014, FR-021, FR-022, FR-028, NFR-003, NFR-006
- **Dependencies:** T07, T10; AD-05 evidence format.
- **Files to create or modify:**
  - `src/resourceiq/services/evidence.py`
  - `tests/unit/test_evidence_ledger.py`

**Detailed implementation requirements**

- Resolve canonical field/project/evidence locators to current SQL record and row hash; validate same employee, status, level and verbatim statement or typed fact.
- Build typed ledger with stable claim IDs, source passage, snapshot/hash, optional chunk ID, missing reasons.
- Exact lookup must include all requested mandatory and rubric anchors regardless of semantic top-k; validate source links and status (explicit absence only with corroborating source; UNKNOWN has no evidence).
- Flag contradictory/unverified claims as unknown or invalid; stale/mismatched required source fails closed.
- Treat text as data, delimit when sent to LLM.
- Do not invent numerical measures or score here.

**Expected output:** Independent reusable evidence verification service.

**Acceptance criteria**

- [ ] Verified source links trace to exact current facts.
- [ ] dangling, cross-employee, altered statement or stale source cannot be used.
- [ ] missing vs documented zero kept distinct.
- [ ] relevant anchors obtainable even when semantic retrieval omitted them.

**Testing instructions**

Run python -m pytest tests/unit/test_evidence_ledger.py -q with mocked exact fetches for positive/negative/unknown, no-hit but exact reference, and malicious evidence text.

**GitHub Copilot Plan Mode prompt**

```text
Plan T11 only — Implement the canonical evidence ledger. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T11 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T07, T10; AD-05 evidence format.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Unify SQL facts and retrieved passages into verified, citation-ready evidence for all downstream agents. Explain how to test these acceptance conditions: Verified source links trace to exact current facts; dangling, cross-employee, altered statement or stale source cannot be used; missing vs documented zero kept distinct; relevant anchors obtainable even when semantic retrieval omitted them. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T11 — Implement the canonical evidence ledger using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/services/evidence.py, tests/unit/test_evidence_ledger.py. Deliver: Independent reusable evidence verification service. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_evidence_ledger.py -q with mocked exact fetches for positive/negative/unknown, no-hit but exact reference, and malicious evidence text. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: verify canonical evidence ledger and source references`

---

### T12 — Build the Employee Discovery Agent as a deterministic handler

- **Task ID:** T12
- **Task name:** Build the Employee Discovery Agent as a deterministic handler
- **Objective:** Compose exact filtering and scoped evidence into auditable discovery results without state mutation.
- **Related PRD requirement IDs:** FR-002, FR-005, FR-006, FR-007, FR-008, FR-018, FR-020, FR-021, FR-022, FR-023, FR-025, FR-026
- **Dependencies:** T07, T10, T11, T03
- **Files to create or modify:**
  - `src/resourceiq/workflow/discovery.py`
  - `tests/unit/test_discovery.py`

**Detailed implementation requirements**

- Consume validated FilterSpec, authorized scope and operation from router port; call SQL first, return full eligible CandidateSet P, count/filters/unknown indicators and verified evidence ledger per matching employee.
- Retrieve qualitative evidence only for nonempty eligible scope; unsupported mandatory qualitative predicate without approved deterministic rule must clarify or present human-review limitation, never mark similarity as match.
- On EMPTY, return zero candidates and optional explicit relaxation suggestions; on required evidence failure return partial preview labeled nonfinal or safe error, no state commit.
- Expose candidate additions/metadata for later expansion policy, but leave membership/commit to T16 and T17.
- No LLM, direct state mutation or ranking.

**Expected output:** Typed discovery output and proposed operation payload that graph can use.

**Acceptance criteria**

- [ ] Matches exact SQL IDs (even with missing qualitative evidence disclosed), preserves full counts, no scoring or extra candidates, no vector query on empty, distinct EMPTY/STALE/ERROR, expansion query scope respected.

**Testing instructions**

Run python -m pytest tests/unit/test_discovery.py -q using stub SQL/vector/ledger; verify all-four, near matches, unknowns, empty and failed retrieval.

**GitHub Copilot Plan Mode prompt**

```text
Plan T12 only — Build the Employee Discovery Agent as a deterministic handler. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T12 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T07, T10, T11, T03). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Compose exact filtering and scoped evidence into auditable discovery results without state mutation. Explain how to test these acceptance conditions: Matches exact SQL IDs (even with missing qualitative evidence disclosed), preserves full counts, no scoring or extra candidates, no vector query on empty, distinct EMPTY/STALE/ERROR, expansion query scope respected. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T12 — Build the Employee Discovery Agent as a deterministic handler using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/workflow/discovery.py, tests/unit/test_discovery.py. Deliver: Typed discovery output and proposed operation payload that graph can use. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_discovery.py -q using stub SQL/vector/ledger; verify all-four, near matches, unknowns, empty and failed retrieval. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: compose deterministic employee discovery handler`

---

### T13 — Build the Comparison Agent

- **Task ID:** T13
- **Task name:** Build the Comparison Agent
- **Objective:** Create evidence-backed candidate comparison for a supplied, already-resolved scope without reranking.
- **Related PRD requirement IDs:** FR-010, FR-014, FR-021, FR-022, FR-024
- **Dependencies:** T07, T10, T11, T03
- **Files to create or modify:**
  - `src/resourceiq/workflow/comparison.py`
  - `tests/unit/test_comparison.py`

**Detailed implementation requirements**

- Accept exact reference IDs and prior snapshot context via typed ports.
- Hydrate only those IDs with retained mandatory constraints; use canonical ledger to build side-by-side previous roles, projects/durations, domain, technical, delivery/team/stakeholder evidence and optional prior validated rank if supplied.
- Distinguish zero documented absence from unknown; do not infer years by adding overlapping projects or derive new rankings.
- All rows and material claims are sourced; return comparison scope metadata and stageable result; graph owns reference updates.
- Handle missing record/version with safe typed failure.

**Expected output:** ComparisonResult with stable per-employee facts, source citations and explicit limitations.

**Acceptance criteria**

- [ ] Only referenced candidates appear, correct project/domain/leadership facts, unknown and overlapping dates handled honestly, no changed rankings or weights, out-of-scope and stale results rejected.

**Testing instructions**

Run python -m pytest tests/unit/test_comparison.py -q with 2–3 fixtures and missing/duplicate/stale evidence; assert prior RankingResult input unchanged and no scoring calls.

**GitHub Copilot Plan Mode prompt**

```text
Plan T13 only — Build the Comparison Agent. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T13 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T07, T10, T11, T03). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Create evidence-backed candidate comparison for a supplied, already-resolved scope without reranking. Explain how to test these acceptance conditions: Only referenced candidates appear, correct project/domain/leadership facts, unknown and overlapping dates handled honestly, no changed rankings or weights, out-of-scope and stale results rejected. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T13 — Build the Comparison Agent using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/workflow/comparison.py, tests/unit/test_comparison.py. Deliver: ComparisonResult with stable per-employee facts, source citations and explicit limitations. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_comparison.py -q with 2–3 fixtures and missing/duplicate/stale evidence; assert prior RankingResult input unchanged and no scoring calls. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: implement scoped factual candidate comparisons`

---

### T14 — Add the bounded shared Groq model adapter

- **Task ID:** T14
- **Task name:** Add the bounded shared Groq model adapter
- **Objective:** Create a single model interface for structured intent and optional grounded synthesis without granting tool access.
- **Related PRD requirement IDs:** FR-003, FR-021, FR-024, FR-026, NFR-004, NFR-005, NFR-012
- **Dependencies:** T02, T03; AD-11 Groq selection/provider entitlement.
- **Files to create or modify:**
  - `src/resourceiq/services/llm.py`
  - `tests/unit/test_llm_adapter.py`
  - `tests/integration/test_groq_smoke.py`

**Detailed implementation requirements**

- Use selected compatible LangChain Groq adapter and one configured client/model; injectable provider for deterministic tests.
- Provide strict typed structured-output interface (or validated JSON fallback) with bounded timeout/response tokens, deterministic settings where supported, at most one schema repair for invalid output or bounded transient retry within whole-turn deadline; coordinate budgets to prevent nested retries.
- Classify rate limits, network, malformed outputs, invalid credentials; no secrets in logs or prompts; disable remote tracing by default.
- Do not implement intent/business rules or recommendation composition here.
- Treat utterances and evidence as untrusted data, no arbitrary tools/SQL/employee write access.
- Send minimal synthetic context.

**Expected output:** Reusable model adapter with explicit success/error diagnostics.

**Acceptance criteria**

- [ ] Mocked valid/invalid payloads accepted/rejected correctly.
- [ ] retry cap enforced.
- [ ] error sanitized, no model can execute arbitrary tools.
- [ ] optional real structured-output smoke works or is recorded blocked.

**Testing instructions**

Run python -m pytest tests/unit/test_llm_adapter.py -q; with owner-configured Groq key run python -m pytest tests/integration/test_groq_smoke.py -m real_provider -q; simulate 429, timeout, invalid auth and malformed JSON.

**GitHub Copilot Plan Mode prompt**

```text
Plan T14 only — Add the bounded shared Groq model adapter. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T14 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T02, T03; AD-11 Groq selection/provider entitlement.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Create a single model interface for structured intent and optional grounded synthesis without granting tool access. Explain how to test these acceptance conditions: Mocked valid/invalid payloads accepted/rejected correctly; retry cap enforced; error sanitized, no model can execute arbitrary tools; optional real structured-output smoke works or is recorded blocked. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T14 — Add the bounded shared Groq model adapter using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/services/llm.py, tests/unit/test_llm_adapter.py, tests/integration/test_groq_smoke.py. Deliver: Reusable model adapter with explicit success/error diagnostics. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_llm_adapter.py -q; with owner-configured Groq key run python -m pytest tests/integration/test_groq_smoke.py -m real_provider -q; simulate 429, timeout, invalid auth and malformed JSON. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: add bounded structured Groq adapter`

---

## Phase 5: LangGraph orchestration and conversation memory

**Phase exit gate:** Deterministic state transitions, contextual reference resolution and conditional routes proven using test ports only.

### T15 — Implement the committed conversation state and transition rules

- **Task ID:** T15
- **Task name:** Implement the committed conversation state and transition rules
- **Objective:** Establish LangGraph-owned state with distinct candidate populations, safe staging and reset semantics.
- **Related PRD requirement IDs:** FR-009, FR-010, FR-016, FR-018, FR-019, FR-020, FR-026, FR-027, FR-028, NFR-011, NFR-012
- **Dependencies:** T03; AD-03 (BD-05/06/12/13), AD-06 (BD-09).
- **Files to create or modify:**
  - `src/resourceiq/workflow/state.py`
  - `tests/unit/test_state.py`

**Detailed implementation requirements**

- Define thread_id, turn_id/request_id, messages, session status, dataset/index versions, P discovered, S shortlist, evaluated_scope, T last ranked, C comparison, R last referenced typed scope, active filters/role, criteria, normalized weights, bounded ranking history, compact evidence, pending clarification, last_success committed snapshot, resettable work/staged delta and final result.
- Distinguish null vs empty; ensure S subset P and T subset evaluated scope, all IDs unique and <=100, no cross-version context.
- Implement pure stage/validate/apply transition functions: new search invalidates old dependent state; empty success clears old scope; rank retains P/S; comparison changes only scope metadata; reprioritization preserves evaluated population; membership updates invalidate old rankings; error/clarification preserve last_success (pending clarification/history may update).
- Shortlist reset clears P/S/T/C/R, evaluated scope, criteria/role/weights/history of rankings, context evidence, pending clarification and staged work, preserves visible chat and approved hard filters; session reset clears all.
- No graph wiring here.

**Expected output:** Serializable state and validated pure transitions.

**Acceptance criteria**

- [ ] Regression tests prove all state invariants, atomic staged commit vs rollback, empty/new/reset behavior, explicit stale handling and absence of mutation on failures.
- [ ] two independent instances cannot leak state.

**Testing instructions**

Run python -m pytest tests/unit/test_state.py -q with approved transition table, frozen prior snapshot and copy comparison, stale versions and separate thread IDs.

**GitHub Copilot Plan Mode prompt**

```text
Plan T15 only — Implement the committed conversation state and transition rules. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T15 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T03; AD-03 (BD-05/06/12/13), AD-06 (BD-09).). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Establish LangGraph-owned state with distinct candidate populations, safe staging and reset semantics. Explain how to test these acceptance conditions: Regression tests prove all state invariants, atomic staged commit vs rollback, empty/new/reset behavior, explicit stale handling and absence of mutation on failures; two independent instances cannot leak state. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T15 — Implement the committed conversation state and transition rules using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/workflow/state.py, tests/unit/test_state.py. Deliver: Serializable state and validated pure transitions. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_state.py -q with approved transition table, frozen prior snapshot and copy comparison, stale versions and separate thread IDs. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: define committed conversation state and safe transitions`

---

### T16 — Implement contextual scope resolution and shortlist operations

- **Task ID:** T16
- **Task name:** Implement contextual scope resolution and shortlist operations
- **Objective:** Resolve contextual references and explicit expansion without candidate drift.
- **Related PRD requirement IDs:** FR-009, FR-010, FR-013, FR-016, FR-018, FR-019, FR-020, FR-022, FR-023
- **Dependencies:** T07, T12, T15; AD-03 approved scope/size/reference policy.
- **Files to create or modify:**
  - `src/resourceiq/services/shortlist.py`
  - `tests/unit/test_shortlist.py`

**Detailed implementation requirements**

- Apply precedence: explicit exact IDs or uniquely resolved names within authorized scope; explicit named P/S/T/C; most recent unambiguous R for pronouns.
- Clarify missing/ambiguous scope or duplicate name, and forbid outside IDs unless separate explicit authorized expansion/new search.
- After discovery 'these employees' uses P; after ranking 'their' uses T; after comparison 'same candidates' uses C; reassess full evaluated reference C even if top-N changes or some cannot score.
- Resolve N positive integer capped at dataset size; default 3 only for core scenario, otherwise ask or disclosed full list.
- Implement BD-06 in docs/05_Decision_Register.md. Resolve target and count, eligible P minus target first, outside-P only if authorized; if N smaller than eligible options, clarify missing selection priority without mutation. Explicit documented criterion level/PM suitability/neutral ID order; exclude unknown selection evidence, exact ties ID asc. PM sorting is an injected port with test fixtures until T20/T22 wires real evaluator (no forward dependency, no duplicated scoring). Preserve filters; validate exact adds and scope; invalidate old dependent rankings on actual membership change.
- If P already exhaustive, report no additions without weakening.
- Stage delta for T15; not direct state writes.

**Expected output:** Deterministic resolver/expansion planner consuming supplied or requested eligible IDs.

**Acceptance criteria**

- [ ] Correct P/S/T/C/R for ten context cases.
- [ ] no silent broadening.
- [ ] duplicate/outside IDs guarded.
- [ ] expansion preserves unique eligible scope, no-additions correct; sized ambiguous selection clarifies unchanged; exact 004/005 neutral ID and 006/007 PM selection in planned fixture; ties, unknowns, overflow, authorized outside-P and exhaustive no-add cases.
- [ ] reset requires fresh scope.

**Testing instructions**

Run python -m pytest tests/unit/test_shortlist.py -q with mocked discovery/SQL; test rank-after-discovery, pronouns after compare, conflicting references, narrow-scope expansion, exhausted pool, reset, re-rank same full set.

**GitHub Copilot Plan Mode prompt**

```text
Plan T16 only — Implement contextual scope resolution and shortlist operations. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T16 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T07, T12, T15; AD-03 approved scope/size/reference policy.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Resolve contextual references and explicit expansion without candidate drift. Explain how to test these acceptance conditions: Correct P/S/T/C/R for ten context cases; no silent broadening; duplicate/outside IDs guarded; expansion preserves unique eligible scope, no-additions correct; sized expansion clarifies without mutation or returns exact independent expected IDs per BD-06; reset requires fresh scope. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T16 — Implement contextual scope resolution and shortlist operations using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/services/shortlist.py, tests/unit/test_shortlist.py. Deliver: Deterministic resolver/expansion planner consuming supplied or requested eligible IDs. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_shortlist.py -q with mocked discovery/SQL; test rank-after-discovery, pronouns after compare, conflicting references, narrow-scope expansion, exhausted pool, reset, re-rank same full set. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: resolve candidate references and explicit shortlist expansion`

---

### T17 — Build the Orchestration Agent and LangGraph conditional skeleton

- **Task ID:** T17
- **Task name:** Build the Orchestration Agent and LangGraph conditional skeleton
- **Objective:** Route each turn by typed intent with a session checkpointer and testable handler ports.
- **Related PRD requirement IDs:** FR-003, FR-004, FR-007, FR-009, FR-010, FR-015, FR-019, FR-020, FR-026, FR-027, FR-029, NFR-008, NFR-011, NFR-012
- **Dependencies:** T12, T13, T14, T15, T16; AD-03, AD-06.
- **Files to create or modify:**
  - `src/resourceiq/workflow/routing.py`
  - `src/resourceiq/workflow/graph.py`
  - `src/resourceiq/prompts/intent.txt`
  - `tests/unit/test_routing.py`
  - `tests/integration/test_graph_routes.py`
  - `tests/fixtures/intent_cases.json`

**Detailed implementation requirements**

- Interpret natural language into strict IntentResult using one bounded Groq routing call, controlled aliases/longest-specific match, allowed filter/criteria enums and deterministic scope guards.
- Map DISCOVER_NEW/REFINE, RANK, COMPARE, REPRIORITIZE/REASSESS, EXPAND, RESET_SHORTLIST, RESET_SESSION, CLARIFY, UNSUPPORTED and FAILURE/STALE to architecture §11 routes.
- Clarify new-vs-refine, material mixed priorities, unknown role/criterion, unsupported qualitative predicates; reject real assignment/source writes/prompt injection.
- Use one StateGraph, explicit conditional edges, in-memory checkpointer/thread IDs, one in-flight and deduplicated request IDs, bounded recursion/deadlines.
- Assemble using injected evaluator/decision/validation/final ports for phase-6 tasks; use test doubles ONLY in test fixtures, never expose stub recommendations.
- Stage work; pure T15 commit only after successful validated final port; reset/clarification avoid retrieval; discovery/comparison avoid scoring.
- Routing does not assign weights; later priority service owns mapping.
- Record 20 labeled intent/route prompts independently.

**Expected output:** Compiled testable workflow skeleton, router, labels and route trace tests; not a runnable production recommendation path until T22/T23.

**Acceptance criteria**

- [ ] Every intent travels expected bounded path.
- [ ] mocked provider invalid output/timeout safe.
- [ ] scope resolution and alias specificity pass.
- [ ] isolated thread state and duplicate request guard.
- [ ] no unnecessary tool calls.
- [ ] failed validation never mutates committed context.

**Testing instructions**

Run python -m pytest tests/unit/test_routing.py -q; python -m pytest tests/integration/test_graph_routes.py -m integration -q with injected fake ports; assert node visit traces, checkpoints, reset, unsupported and failed route. Do not publish app using mocked evaluator.

**GitHub Copilot Plan Mode prompt**

```text
Plan T17 only — Build the Orchestration Agent and LangGraph conditional skeleton. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T17 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T12, T13, T14, T15, T16; AD-03, AD-06.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Route each turn by typed intent with a session checkpointer and testable handler ports. Explain how to test these acceptance conditions: Every intent travels expected bounded path; mocked provider invalid output/timeout safe; scope resolution and alias specificity pass; isolated thread state and duplicate request guard; no unnecessary tool calls; failed validation never mutates committed context. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T17 — Build the Orchestration Agent and LangGraph conditional skeleton using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/workflow/routing.py, src/resourceiq/workflow/graph.py, src/resourceiq/prompts/intent.txt, tests/unit/test_routing.py, tests/integration/test_graph_routes.py, tests/fixtures/intent_cases.json. Deliver: Compiled testable workflow skeleton, router, labels and route trace tests; not a runnable production recommendation path until T22/T23. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_routing.py -q; python -m pytest tests/integration/test_graph_routes.py -m integration -q with injected fake ports; assert node visit traces, checkpoints, reset, unsupported and failed route. Do not publish app using mocked evaluator. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: add guarded intent router and conditional LangGraph workflow`

---

## Phase 6: Dynamic scoring, candidate comparison and recommendations

**Phase exit gate:** Approved deterministic rubric, weights, scoring, fixed-population reassessment and real validated publication wired.

### T18 — Implement approved PM evidence rubric and role gates

- **Task ID:** T18
- **Task name:** Implement approved PM evidence rubric and role gates
- **Objective:** Derive deterministic criterion measures and eligibility from verified facts, not from LLM estimates.
- **Related PRD requirement IDs:** FR-011, FR-012, FR-022, NFR-002, NFR-006, NFR-014
- **Dependencies:** T05, T11, T03; AD-02 / BD-02–04 signed off (including default technical scope/domain aggregation).
- **Files to create or modify:**
  - `config/scoring_rubric.json`
  - `src/resourceiq/services/rubric.py`
  - `tests/unit/test_rubric.py`

**Detailed implementation requirements**

- Version job-relevant PM rubric with TECHNICAL, DOMAIN, DELIVERY, TEAM, STAKEHOLDER.
- For proposed approved baseline require documented DELIVERY_OWNERSHIP, TEAM_LEADERSHIP and STAKEHOLDER_MANAGEMENT >=2; known below gate = not eligible, unknown = insufficient; job title alone not proof.
- Normalize verified levels /3; documented absence =0, UNKNOWN=null.
- Technical mean over the fixed four skill codes (or explicitly approved alternative allowlisted scope); unknown component makes the measure unknown.
- Initial DOMAIN highest verified approved domain; zero only if all defined domains explicitly absent, else unknown when none positive.
- Named INSURANCE uses only that verified domain.
- Evidence anchors follow architecture §14.2; each criterion preserves validated refs, level and gate reason.
- No invented scores/other role rubrics, no protected or name/title proxies.
- Do not normalize weights/rank here.

**Expected output:** Versioned scoring config and pure evidence-to-measure/gate function.

**Acceptance criteria**

- [ ] Gold rubric examples match including fixed-four mean, target-domain switch, known below gate, missing gate, documented absence and unknown.
- [ ] title-only employee not admitted.
- [ ] evidence references retained.
- [ ] unsupported role clarified.

**Testing instructions**

Run python -m pytest tests/unit/test_rubric.py -q against hand-derived gold measures, contradictory evidence and alternative-scope cases.

**GitHub Copilot Plan Mode prompt**

```text
Plan T18 only — Implement approved PM evidence rubric and role gates. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T18 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T05, T11, T03; AD-02 / BD-02–04 signed off (including default technical scope/domain aggregation).). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Derive deterministic criterion measures and eligibility from verified facts, not from LLM estimates. Explain how to test these acceptance conditions: Gold rubric examples match including fixed-four mean, target-domain switch, known below gate, missing gate, documented absence and unknown; title-only employee not admitted; evidence references retained; unsupported role clarified. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T18 — Implement approved PM evidence rubric and role gates using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: config/scoring_rubric.json, src/resourceiq/services/rubric.py, tests/unit/test_rubric.py. Deliver: Versioned scoring config and pure evidence-to-measure/gate function. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_rubric.py -q against hand-derived gold measures, contradictory evidence and alternative-scope cases. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: implement evidence-based PM criteria and eligibility gates`

---

### T19 — Implement priority interpretation and deterministic weight normalization

- **Task ID:** T19
- **Task name:** Implement priority interpretation and deterministic weight normalization
- **Objective:** Map approved explicit priorities to disclosed criteria/weights without changing membership or hard filters.
- **Related PRD requirement IDs:** FR-012, FR-015, FR-016, FR-017, FR-022, FR-026, NFR-002, NFR-008
- **Dependencies:** T18, T15, T17; AD-02/BD-03 approved.
- **Files to create or modify:**
  - `src/resourceiq/services/priorities.py`
  - `tests/unit/test_priorities.py`

**Detailed implementation requirements**

- Read versioned T18 config, including adopted default (technical/domain/delivery/team/stakeholder=25/15/30/15/15%), insurance-first=10/30/30/15/15% targeting INSURANCE, technical-first=30/10/30/15/15% retaining current target domain.
- Examples use adopted policy; arithmetic cases are illustrative, not measured outcomes.
- Preserve default combined 40% technical/domain budget and unchanged leadership weights for default journey.
- Accept explicit complete nonnegative finite percentages summing exactly 100; normalize only explicitly relative weights with positive total using exact rational arithmetic; clarify inconsistent percentages, ambiguous partial allocations or conflicts with custom weights.
- Zero weight cannot waive PM gates; reject negatives, unknown keys, NaN/infinity, all-zero.
- “Must have insurance” is hard filter/refine request, not weighting.
- Return criteria version, raw request, source and normalized weight set; no state mutation.

**Expected output:** Reusable priority-change resolver and normalized criteria result.

**Acceptance criteria**

- [ ] Approved defaults and mappings exactly match expected.
- [ ] valid ratio normalized to total 1.
- [ ] explicit technical reversal retains insurance target.
- [ ] hard filters and IDs untouched.
- [ ] malformed/ambiguous requests clarify and preserve previous decision state.

**Testing instructions**

Run python -m pytest tests/unit/test_priorities.py -q for default/custom weights, decimal precision, conflicts, invalid numeric values, zero, hard vs soft and target-domain retention.

**GitHub Copilot Plan Mode prompt**

```text
Plan T19 only — Implement priority interpretation and deterministic weight normalization. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T19 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T18, T15, T17; AD-02/BD-03 approved.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Map approved explicit priorities to disclosed criteria/weights without changing membership or hard filters. Explain how to test these acceptance conditions: Approved defaults and mappings exactly match expected; valid ratio normalized to total 1; explicit technical reversal retains insurance target; hard filters and IDs untouched; malformed/ambiguous requests clarify and preserve previous decision state. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T19 — Implement priority interpretation and deterministic weight normalization using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/services/priorities.py, tests/unit/test_priorities.py. Deliver: Reusable priority-change resolver and normalized criteria result. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_priorities.py -q for default/custom weights, decimal precision, conflicts, invalid numeric values, zero, hard vs soft and target-domain retention. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: normalize dynamic business priority scenarios`

---

### T20 — Implement pure deterministic scoring and top-N evaluation

- **Task ID:** T20
- **Task name:** Implement pure deterministic scoring and top-N evaluation
- **Objective:** Compute eligibility, coverage, contributions, order and top-N from verified criterion measures.
- **Related PRD requirement IDs:** FR-011, FR-012, FR-013, FR-022, FR-023, FR-024, NFR-002, NFR-006, NFR-008
- **Dependencies:** T18, T19; AD-02 approved tie/coverage rules.
- **Files to create or modify:**
  - `src/resourceiq/services/scoring.py`
  - `src/resourceiq/workflow/evaluation.py`
  - `tests/unit/test_scoring.py`
  - `tests/unit/test_evaluation.py`

**Detailed implementation requirements**

- Use exact rational normalized weights w and supported rational measures x from Decision Register. Complete percentages sum exactly 100; explicitly relative weight units normalized exactly. Skip zero-weight unknowns, keep gates mandatory; compare exact score, round display half-up to 2 decimals.
- Evidence coverage=100*sum(w for positively weighted known criteria); require 100% coverage and PM gates for overall rank; unknown is never zero, no per-candidate renormalization.
- Score=100*sum(w*x), contribution=100*w*x; store full precision, round display consistently only, sort unrounded descending with employee_id ascending for exact ties (disclose tie, not stronger ability).
- Distinguish not eligible vs insufficient and keep all evaluated IDs/known measures/reasons, rankable IDs and up to valid requested N; never pad.
- Evaluation handler hydrates exact authorized scope, calls canonical ledger + rubric + priority + scoring ports, and records version/criteria/domain/filters/weights/contributions/ref snapshots.
- No LLM arithmetic or global retrieval.
- Return typed RankingResult for state staging.

**Expected output:** Scoring engine and Candidate Evaluation Agent, independently runnable with gold fixtures.

**Acceptance criteria**

- [ ] Architecture symbolic cases reproduce A/B 81.67/90.00 default, 86.67/70.00 insurance-first, 80.00/83.33 technical-first under the adopted rubric.
- [ ] independent fixture calculations agree.
- [ ] 5 identical runs.
- [ ] exact ties and rounded-but-distinct tie test.
- [ ] unknown and zero-weight gates, fewer than N, no eligible and out-of-scope checked.

**Testing instructions**

Run python -m pytest tests/unit/test_scoring.py tests/unit/test_evaluation.py -q; compare hand-calculated ranking_gold.json; recompute contribution sums, coverage and stable ordering, verify no provider calls.

**GitHub Copilot Plan Mode prompt**

```text
Plan T20 only — Implement pure deterministic scoring and top-N evaluation. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T20 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T18, T19; AD-02 approved tie/coverage rules.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Compute eligibility, coverage, contributions, order and top-N from verified criterion measures. Explain how to test these acceptance conditions: Architecture symbolic cases reproduce A/B 81.67/90.00 default, 86.67/70.00 insurance-first, 80.00/83.33 technical-first under the adopted rubric; independent fixture calculations agree; 5 identical runs; exact ties and rounded-but-distinct tie test; unknown and zero-weight gates, fewer than N, no eligible and out-of-scope checked. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T20 — Implement pure deterministic scoring and top-N evaluation using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/services/scoring.py, src/resourceiq/workflow/evaluation.py, tests/unit/test_scoring.py, tests/unit/test_evaluation.py. Deliver: Scoring engine and Candidate Evaluation Agent, independently runnable with gold fixtures. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_scoring.py tests/unit/test_evaluation.py -q; compare hand-calculated ranking_gold.json; recompute contribution sums, coverage and stable ordering, verify no provider calls. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: calculate reproducible PM weighted scores and top-N`

---

### T21 — Implement fixed-population reassessment and ranking change explanation

- **Task ID:** T21
- **Task name:** Implement fixed-population reassessment and ranking change explanation
- **Objective:** Re-evaluate exactly the referenced full set with new approved priorities and explain differences quantitatively.
- **Related PRD requirement IDs:** FR-009, FR-015, FR-016, FR-017, FR-022, FR-024, FR-028, NFR-002, NFR-006
- **Dependencies:** T15, T16, T19, T20
- **Files to create or modify:**
  - `src/resourceiq/services/reassessment.py`
  - `tests/unit/test_reassessment.py`

**Detailed implementation requirements**

- Use resolved evaluated scope from T16 (not merely previously displayed top-N) and current version/hashes, rehydrate facts and call same T20 evaluator with T19 updated criteria/weights; retain membership and mandatory filters.
- Stage new rank snapshot, old/new ranks/scores/contributions and reason by criterion, preserving prior history.
- Compare directly only when dataset and evaluated population match; label changed criteria/weights as scenario change rather than performance change, preserve target-domain semantics.
- For changed sets/versions report noncomparability, require explicit rediscovery if stale.
- If rankable status changes show coverage/gate reasons rather than infer skill change.
- No duplicate scoring implementation.

**Expected output:** ReassessmentResult/delta explanation derived from existing RankingResult contracts.

**Acceptance criteria**

- [ ] Five gold priority cases pass with expected/justified unchanged ranks.
- [ ] C and hard filters unchanged even if T reorders or shrinks.
- [ ] out-of-scope and mismatched snapshots blocked or noncomparable.
- [ ] new comparison measures and deltas trace to inputs.

**Testing instructions**

Run python -m pytest tests/unit/test_reassessment.py -q for default→insurance→technical, wider evaluated scope than top-N, new unknown, equal scores and mismatched set/version.

**GitHub Copilot Plan Mode prompt**

```text
Plan T21 only — Implement fixed-population reassessment and ranking change explanation. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T21 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T15, T16, T19, T20). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Re-evaluate exactly the referenced full set with new approved priorities and explain differences quantitatively. Explain how to test these acceptance conditions: Five gold priority cases pass with expected/justified unchanged ranks; C and hard filters unchanged even if T reorders or shrinks; out-of-scope and mismatched snapshots blocked or noncomparable; new comparison measures and deltas trace to inputs. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T21 — Implement fixed-population reassessment and ranking change explanation using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/services/reassessment.py, tests/unit/test_reassessment.py. Deliver: ReassessmentResult/delta explanation derived from existing RankingResult contracts. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_reassessment.py -q for default→insurance→technical, wider evaluated scope than top-N, new unknown, equal scores and mismatched set/version. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: reassess same candidates and explain scenario rank changes`

---

### T22 — Compose grounded advisory responses, validate and commit real graph routes

- **Task ID:** T22
- **Task name:** Compose grounded advisory responses, validate and commit real graph routes
- **Objective:** Integrate all real handlers with a deterministic validation/publication boundary before UI integration.
- **Related PRD requirement IDs:** FR-004, FR-008, FR-009, FR-014, FR-017, FR-021, FR-022, FR-023, FR-024, FR-026, FR-028, FR-029, NFR-003, NFR-006, NFR-012, NFR-014
- **Dependencies:** T11–T21; AD-05 evidence and advisory policy approved.
- **Files to create or modify:**
  - `src/resourceiq/workflow/decision.py`
  - `src/resourceiq/workflow/validation.py`
  - `src/resourceiq/services/response.py`
  - `src/resourceiq/prompts/grounded_explanation.txt`
  - `src/resourceiq/workflow/graph.py` (real handler wiring only)
  - `tests/unit/test_decision_validation.py`
  - `tests/integration/test_real_graph_handlers.py`

**Detailed implementation requirements**

- Decision composer uses verified typed results and optionally one shared bounded Groq synthesis call selecting allowed claim IDs/criterion/trade-off refs only.
- No free-form factual text, scores, SQL or scope from the LLM; deterministic template on invalid/unavailable synthesis when facts are valid.
- Validator checks input/schema, current SQL/Chroma version and hash, exact claim/value/source linkage, scope/weights/gates/coverage/contributions/order/top-N via T20, and transitions using T15; no duplicate score math.
- Corrections drop unsupported claims or label unknown; required source/score/transition failures fail closed without final recommendation.
- Final response renders authoritative tables, citations (ID + field or project/evidence ID + dataset version), limitations, trade-offs, prior/new ranks, counts and human-review advisory.
- Distinct no-match, clarification, unsupported, stale and error messages; partial SQL preview is nonfinal.
- Wire T16 PM-suitability expansion port to the real T20 evaluator; no test doubles at runtime. Verify selection does not silently change criteria or gates.
- Wire production callers to real evaluation, reassessment, decision and validation ports; commit staged state only after validated response; if render/commit fails preserve last_success.
- Error branches have bounded retry, no tracebacks and no writes; synthesis-only failure may commit validated template with degradation disclosed.

**Expected output:** Real graph workflow and typed validated response payload consumed by frontend; no test stubs on runtime path.

**Acceptance criteria**

- [ ] Rejected fabricated employee/claim ID, wrong quoted passage, manipulated score, out-of-scope ID or stale version cannot publish.
- [ ] deterministic fallback safe.
- [ ] graph discovery→ranking→compare→reprioritize→reassess→expand/reset runs with approved fixture and mock model.
- [ ] required-node failure rolls back.
- [ ] advisory and traceability present.

**Testing instructions**

Run python -m pytest tests/unit/test_decision_validation.py -q; python -m pytest tests/integration/test_real_graph_handlers.py -m integration -q using deterministic fixture-backed service doubles and real handler logic. Inject bad model draft, source mismatch, invalid scoring and final-node error; inspect last_success before/after.

**GitHub Copilot Plan Mode prompt**

```text
Plan T22 only — Compose grounded advisory responses, validate and commit real graph routes. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T22 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T11–T21; AD-05 evidence and advisory policy approved.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Integrate all real handlers with a deterministic validation/publication boundary before UI integration. Explain how to test these acceptance conditions: Rejected fabricated employee/claim ID, wrong quoted passage, manipulated score, out-of-scope ID or stale version cannot publish; deterministic fallback safe; graph discovery→ranking→compare→reprioritize→reassess→expand/reset runs with approved fixture and mock model; required-node failure rolls back; advisory and traceability present. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T22 — Compose grounded advisory responses, validate and commit real graph routes using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/workflow/decision.py, src/resourceiq/workflow/validation.py, src/resourceiq/services/response.py, src/resourceiq/prompts/grounded_explanation.txt, src/resourceiq/workflow/graph.py (real handler wiring only), tests/unit/test_decision_validation.py, tests/integration/test_real_graph_handlers.py. Deliver: Real graph workflow and typed validated response payload consumed by frontend; no test stubs on runtime path. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_decision_validation.py -q; python -m pytest tests/integration/test_real_graph_handlers.py -m integration -q using deterministic fixture-backed service doubles and real handler logic. Inject bad model draft, source mismatch, invalid scoring and final-node error; inspect last_success before/after. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: validate grounded advisory responses and wire real graph handlers`

---

## Phase 7: Streamlit frontend and end-to-end integration

**Phase exit gate:** Local Streamlit frontend, production-handler composition, session safety and runtime smoke accepted.

### T23 — Build Streamlit session chat and result presentation

- **Task ID:** T23
- **Task name:** Build Streamlit session chat and result presentation
- **Objective:** Provide a simple local UI that displays only validated graph results, with explicit reset controls.
- **Related PRD requirement IDs:** FR-001, FR-008, FR-009, FR-014, FR-017, FR-019, FR-021, FR-023, FR-024, FR-026, FR-027, NFR-006, NFR-009, NFR-011, NFR-014
- **Dependencies:** T22; AD-05, AD-06 UX/session policy.
- **Files to create or modify:**
  - `app.py`
  - `src/resourceiq/ui/chat.py`
  - `tests/unit/test_ui_rendering.py`
  - `tests/end_to_end/test_streamlit_session.py`

**Detailed implementation requirements**

- Use st.chat_input/chat_message and visible session history, loading/working feedback, current applied filters and candidate scope, tables for discovery/ranking/comparison/reassessment, normalized weights, counts/unknowns, expandable source citations and advisory notice.
- Pagination/grouping must not truncate authoritative total.
- Display typed user-friendly errors/retry guidance, no secrets or stacks.
- New conversation creates fresh thread and clears chat/state; reset shortlist retains visible history and approved filters, clears decision scope.
- Preserve graph ownership of state: store/reuse only session graph/thread/reference for reruns; no independent candidate or scoring logic.
- Prevent duplicate submissions and concurrent turns; cache only safe immutable/shared resources, separate checkpointer thread IDs.
- Plain approachable local demo, no HRMS/auth/dashboard.

**Expected output:** Working chat screen with validated payload rendering and session controls.

**Acceptance criteria**

- [ ] Discovery result, evidence/unknown, ranks/weights and delta shown.
- [ ] errors readable.
- [ ] rerun keeps session/thread/history, repeat submission not duplicated, separate browser sessions isolated.
- [ ] reset semantics correct.

**Testing instructions**

Run python -m pytest tests/unit/test_ui_rendering.py -q; python -m pytest tests/end_to_end/test_streamlit_session.py -m e2e -q with injected fixture graph/validated outputs; manually verify two independent sessions and reruns using streamlit run app.py after T24.

**GitHub Copilot Plan Mode prompt**

```text
Plan T23 only — Build Streamlit session chat and result presentation. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T23 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T22; AD-05, AD-06 UX/session policy.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Provide a simple local UI that displays only validated graph results, with explicit reset controls. Explain how to test these acceptance conditions: Discovery result, evidence/unknown, ranks/weights and delta shown; errors readable; rerun keeps session/thread/history, repeat submission not duplicated, separate browser sessions isolated; reset semantics correct. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T23 — Build Streamlit session chat and result presentation using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: app.py, src/resourceiq/ui/chat.py, tests/unit/test_ui_rendering.py, tests/end_to_end/test_streamlit_session.py. Deliver: Working chat screen with validated payload rendering and session controls. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_ui_rendering.py -q; python -m pytest tests/end_to_end/test_streamlit_session.py -m e2e -q with injected fixture graph/validated outputs; manually verify two independent sessions and reruns using streamlit run app.py after T24. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: build Streamlit conversational decision interface`

---

### T24 — Assemble local application runtime and diagnostics

- **Task ID:** T24
- **Task name:** Assemble local application runtime and diagnostics
- **Objective:** Connect Streamlit to real configured SQL, embeddings, Chroma, Groq and graph; centralize operational checks.
- **Related PRD requirement IDs:** FR-001, FR-002, FR-006, FR-026, FR-028, NFR-001, NFR-004, NFR-007, NFR-010, NFR-011, NFR-012, NFR-013
- **Dependencies:** T02, T06, T09, T14, T22, T23
- **Files to create or modify:**
  - `src/resourceiq/runtime.py`
  - `src/resourceiq/logging_config.py`
  - `app.py` (bootstrap only)
  - `tests/unit/test_runtime.py`
  - `tests/integration/test_runtime_smoke.py`

**Detailed implementation requirements**

- Wire validated settings into read-only SQL, local cacheable embedding client, active Chroma manifest/read client, shared Groq adapter, real graph composition and isolated checkpointer threads.
- Startup verifies SQL snapshot/row count and matching index manifest; per-turn required source/hash checks enforced by T07/T10/T11.
- Use sanitized rotating local logs with UTC time, request/session hash, intent/route/node, counts, versions, stage/whole timing, retry/outcome and error code; no raw chat/profiles/keys/connection strings/LLM payload; disable optional external tracing.
- Bound retries and deadlines centrally; map startup/turn failure to clear UI without implicit rebuild or state mutation.
- Local binding only.
- Provide injectable services and close/reset resources appropriately.

**Expected output:** Runnable local stack with real integration, safe startup checks and logs.

**Acceptance criteria**

- [ ] Approved config can start app and complete authentic first discovery.
- [ ] missing key/SQL/vector/stale index reports explicit block/degradation without fabricated results.
- [ ] no stub handlers or hidden fallback.
- [ ] request logs include stage timing and no secret leakage.
- [ ] separate sessions still isolated.

**Testing instructions**

Run python -m pytest tests/unit/test_runtime.py -q; python -m pytest tests/integration/test_runtime_smoke.py -m integration -q using approved test providers, then streamlit run app.py with local env and inspect one real discovery and logs. Record blocked live checks if unavailable.

**GitHub Copilot Plan Mode prompt**

```text
Plan T24 only — Assemble local application runtime and diagnostics. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T24 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T02, T06, T09, T14, T22, T23). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Connect Streamlit to real configured SQL, embeddings, Chroma, Groq and graph; centralize operational checks. Explain how to test these acceptance conditions: Approved config can start app and complete authentic first discovery; missing key/SQL/vector/stale index reports explicit block/degradation without fabricated results; no stub handlers or hidden fallback; request logs include stage timing and no secret leakage; separate sessions still isolated. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T24 — Assemble local application runtime and diagnostics using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: src/resourceiq/runtime.py, src/resourceiq/logging_config.py, app.py (bootstrap only), tests/unit/test_runtime.py, tests/integration/test_runtime_smoke.py. Deliver: Runnable local stack with real integration, safe startup checks and logs. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_runtime.py -q; python -m pytest tests/integration/test_runtime_smoke.py -m integration -q using approved test providers, then streamlit run app.py with local env and inspect one real discovery and logs. Record blocked live checks if unavailable. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `feat: assemble local runtime and sanitized observability`

---

## Phase 8: Testing, evaluation and documentation

**Phase exit gate:** Mandatory tests, measured evaluation, human-reviewed demonstration and runbook accepted; release decision recorded.

### T25 — Build the cross-component regression and end-to-end acceptance suite

- **Task ID:** T25
- **Task name:** Build the cross-component regression and end-to-end acceptance suite
- **Objective:** Verify all mandatory PRD acceptance conditions using the independent fixture and controlled failures.
- **Related PRD requirement IDs:** FR-001–FR-029, NFR-002–NFR-014, AC-01–AC-18, SM-01–SM-06, SM-09
- **Dependencies:** T01–T24; approved independent answer key and AD-07 test thresholds.
- **Files to create or modify:**
  - `tests/conftest.py` (integration fixtures/markers only)
  - `tests/integration/test_acceptance_workflow.py`
  - `tests/end_to_end/test_core_journey.py`
  - `tests/end_to_end/test_failure_paths.py`
  - `docs/evaluation/acceptance_matrix.md`

**Detailed implementation requirements**

- Reuse task-level tests instead of copying implementations.
- Parameterize six core user scenarios (turns 1–5, expansion as sixth; reset separately, both required), exact 10-filter expected ID sets and 10 reference/reset cases; check prior/current snapshots, exact candidate identity, evidence citations, unrankable and tie reasons, no-match, availability deferred and disclosed, unsupported action, injection, malformed LLM, source/write/SQL/vector/provider outages, stale snapshot, session isolation and duplicate submission.
- Include deterministic mocked external failures and real SQL/index integration against authorized fixtures; add Streamlit end-to-end journey with graph-approved outputs and an explicitly opt-in real-provider end-to-end smoke.
- Matrix maps AC-01–18 to tests, owner review and result/skip reason; AC-17/18 performance/real-provider metrics T26.
- Never mark live tests passed on mocks.

**Expected output:** Reusable automated regression/e2e suite and acceptance trace matrix.

**Acceptance criteria**

- [ ] Independent pytest suite runs.
- [ ] core 6/6, exact 10/10 filters, 10/10 contexts, five ranking repeats, 5/5 priority cases and material claims traceable under approved thresholds.
- [ ] negative/failure paths preserve state.
- [ ] conditional availability documented.
- [ ] required blocked live gates visible.

**Testing instructions**

Run python -m pytest -m "not integration and not real_provider and not e2e" -q; python -m pytest -m "integration and not real_provider" -q; python -m pytest -m "e2e and not real_provider" -q; then opt-in live tests only with configured services. Capture failure/skip reason and matrix references; no acceptance claim until execution.

**GitHub Copilot Plan Mode prompt**

```text
Plan T25 only — Build the cross-component regression and end-to-end acceptance suite. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T25 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T01–T24; approved independent answer key and AD-07 test thresholds.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Verify all mandatory PRD acceptance conditions using the independent fixture and controlled failures. Explain how to test these acceptance conditions: Independent pytest suite runs; core 6/6, exact 10/10 filters, 10/10 contexts, five ranking repeats, 5/5 priority cases and material claims traceable under approved thresholds; negative/failure paths preserve state; conditional availability documented; required blocked live gates visible. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T25 — Build the cross-component regression and end-to-end acceptance suite using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: tests/conftest.py (integration fixtures/markers only), tests/integration/test_acceptance_workflow.py, tests/end_to_end/test_core_journey.py, tests/end_to_end/test_failure_paths.py, docs/evaluation/acceptance_matrix.md. Deliver: Reusable automated regression/e2e suite and acceptance trace matrix. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest -m "not integration and not real_provider and not e2e" -q; python -m pytest -m "integration and not real_provider" -q; python -m pytest -m "e2e and not real_provider" -q; then opt-in live tests only with configured services. Capture failure/skip reason and matrix references; no acceptance claim until execution. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `test: add full PRD regression and end-to-end acceptance suite`

---

### T26 — Evaluate routing, retrieval, grounding, ranking and latency

- **Task ID:** T26
- **Task name:** Evaluate routing, retrieval, grounding, ranking and latency
- **Objective:** Measure the approved success metrics and document evidence/failure gaps honestly.
- **Related PRD requirement IDs:** FR-003, FR-006, FR-012, FR-016, FR-017, FR-021, FR-026, FR-028, NFR-001, NFR-002, NFR-006, NFR-008, NFR-010, NFR-012, AC-17, AC-18, SM-01–SM-09
- **Dependencies:** T05, T24, T25; AD-07 approved targets/local environment and actual Groq access; AD-12 tuning.
- **Files to create or modify:**
  - `scripts/evaluate.py`
  - `tests/unit/test_evaluation_metrics.py`
  - `docs/evaluation/test_plan.md`
  - `docs/evaluation/results.md`
  - `docs/evaluation/results.csv`

**Detailed implementation requirements**

- Aggregate independent gold answers and task test evidence; evaluate 20 labeled natural-language intent prompts (>=18 correct route/intent), 10 exact filter scenarios (10/10), 10 context cases (10/10), 6 core scenarios (6/6), all material claims sourced (100%; unknowns separate), gold scores and five repeated fixed-input rank runs, 5 priority cases (5/5), reviewed usability demo.
- Use 10 annotated probes in data spec: >=9/10 relevant top-k hits with k<=5, report Recall@k and exact required source refs 100% plus zero ID/version leakage. Benchmark wide-scope retrieval; log all attempts and failures.
- Measure elapsed whole turn and stages on 20 representative successful requests, >=18 within 20 sec under adopted target; record attempts, failures/outages separately without cherry-picking, warm/cold and retries.
- Distinguish mock vs real provider evidence; record device, versions, dataset/rubric/model, case IDs, expected/actual, numerators/denominators, elapsed time, status and error reason.
- No real-person prediction/fairness claims, no fabricated performance.

**Expected output:** Repeatable evaluation runner/report, with pass/fail/blocked and denominators per SM-01–09.

**Acceptance criteria**

- [ ] Metrics correct on deliberately mixed pass/fail sample.
- [ ] real configured run records outcomes and gaps (not auto-pass).
- [ ] exact formulas and source evidence inspected.
- [ ] failures/outages retained.
- [ ] thresholds approved and met before release.

**Testing instructions**

Run python -m pytest tests/unit/test_evaluation_metrics.py -q; python scripts/evaluate.py with documented mock mode and separately approved live mode; inspect results.csv/results.md vs independent labels, hand calculations, logs and measured timing. Record unavailable providers as blocked.

**GitHub Copilot Plan Mode prompt**

```text
Plan T26 only — Evaluate routing, retrieval, grounding, ranking and latency. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T26 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T05, T24, T25; AD-07 approved targets/local environment and actual Groq access; AD-12 tuning.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Measure the approved success metrics and document evidence/failure gaps honestly. Explain how to test these acceptance conditions: Metrics correct on deliberately mixed pass/fail sample; real configured run records outcomes and gaps (not auto-pass); exact formulas and source evidence inspected; failures/outages retained; thresholds approved and met before release. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T26 — Evaluate routing, retrieval, grounding, ranking and latency using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: scripts/evaluate.py, tests/unit/test_evaluation_metrics.py, docs/evaluation/test_plan.md, docs/evaluation/results.md, docs/evaluation/results.csv. Deliver: Repeatable evaluation runner/report, with pass/fail/blocked and denominators per SM-01–09. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Run python -m pytest tests/unit/test_evaluation_metrics.py -q; python scripts/evaluate.py with documented mock mode and separately approved live mode; inspect results.csv/results.md vs independent labels, hand calculations, logs and measured timing. Record unavailable providers as blocked. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `test: measure and report ResourceIQ acceptance metrics`

---

### T27 — Finalize developer runbook, demonstration and release gate

- **Task ID:** T27
- **Task name:** Finalize developer runbook, demonstration and release gate
- **Objective:** Document a reproducible local workflow and human-reviewed sign-off, with outstanding decisions and limitations.
- **Related PRD requirement IDs:** FR-001, FR-024, FR-025, FR-026, FR-027, FR-028, FR-029, NFR-003–NFR-014, AC-18, SM-09
- **Dependencies:** T01–T26; owner review of all AD/BD approvals, actual tests and metrics.
- **Files to create or modify:**
  - `README.md` (complete)
  - `docs/runbook.md`
  - `docs/demo_script.md`
  - `docs/evaluation/release_checklist.md`

**Detailed implementation requirements**

- Document prerequisites (chosen Python/runtime, SSMS vs SQL Server engine, ODBC/TLS and accounts, pinned deps, local env examples), exact validated commands for venv, install lock, schema, fixture generation/load, index build/rebuild, app start, test markers, real-provider opt-in and evaluation.
- Include example natural-language core journey plus expansion/reset, expected symbolic/actual approved synthetic outcomes and human review notes; no credentials or real data.
- Troubleshoot SQL/TLS, model quota, dependency conflict, stale index, empty/unknown evidence and session reset; explain static snapshot refresh and no production deployment.
- Link PRD, architecture, data spec and task spec; document versions, limitations, conditional availability and proposed vs approved policy decisions.
- Review Git diff/test reports and sign off each gate; no release claim if required PASS missing; tag only after owner approval.

**Expected output:** Reproducible setup/runbook, reviewed six-scenario demo, documented release status.

**Acceptance criteria**

- [ ] A reviewer on clean local env follows setup without undocumented steps.
- [ ] human completes six core scenarios and reset.
- [ ] release checklist traces all AC targets, versions and decisions.
- [ ] no secret in repo.
- [ ] open blockers explicitly recorded.
- [ ] no unrelated scope.

**Testing instructions**

Walk README on clean venv/test DB using documented commands, verify python -m pip check and all required test layers/reports from T25/T26; manually confirm UI demo and clean git diff; owner approves or records blocked gate and next action.

**GitHub Copilot Plan Mode prompt**

```text
Plan T27 only — Finalize developer runbook, demonstration and release gate. Read docs/01_PRD.md, docs/02_System_Architecture.md and the T27 section of docs/03_Implementation_Specification.md. Inspect existing files and accepted dependencies (T01–T26; owner review of all AD/BD approvals, actual tests and metrics.). Do not edit files, run implementation commands, provision resources or install packages. Identify unresolved approvals and stop if blocking. Propose the smallest file-by-file approach to achieve: Document a reproducible local workflow and human-reviewed sign-off, with outstanding decisions and limitations. Explain how to test these acceptance conditions: A reviewer on clean local env follows setup without undocumented steps; human completes six core scenarios and reset; release checklist traces all AC targets, versions and decisions; no secret in repo; open blockers explicitly recorded; no unrelated scope. Identify interface contracts, failure cases, test fixtures and regression impact. Return a reviewable ordered implementation plan and questions. Wait for my approval.
```

**GitHub Copilot Agent Mode prompt**

```text
Implement only T27 — Finalize developer runbook, demonstration and release gate using my approved Plan Mode plan and the exact task section in docs/03_Implementation_Specification.md. Re-read docs/01_PRD.md and docs/02_System_Architecture.md. Verify dependencies and approvals; stop on blockers. Limit source-controlled changes to: README.md (complete), docs/runbook.md, docs/demo_script.md, docs/evaluation/release_checklist.md. Deliver: Reproducible setup/runbook, reviewed six-scenario demo, documented release status. Follow all detailed requirements in this task; do not implement later tasks, duplicate logic, add unrelated packages or expose credentials. Write/update the listed tests. Execute the approved checks: Walk README on clean venv/test DB using documented commands, verify python -m pip check and all required test layers/reports from T25/T26; manually confirm UI demo and clean git diff; owner approves or records blocked gate and next action. Use only the authorized synthetic test environment; ask before live service/DB operations. Report files changed, diff summary, actual commands/results, skipped or failed checks, and acceptance status. Preserve prior behavior. Do not commit or push; wait for review.
```

**Suggested Git commit message:** `docs: finalize local setup demo and release readiness`

---

## 6. Cross-task ownership and integration boundaries

| Responsibility | Owning task(s) | Boundary that prevents duplicate logic |
|---|---|---|
| Shared validation shapes/statuses | T03 | Basic DTO validation; domain-specific rules reside in respective services. |
| Profile rules, fixture, DB load | T04–T06 | Offline writes only; production graph never seeds or refreshes. |
| Exact employee filter/hydration/source reads | T07 | Only authoritative SQL tool constructs and binds fixed query templates. |
| Derived evidence | T08–T11 | Documents, local embedding/index, scoped query, then canonical ledger; no inference of qualification from similarity. |
| Discovery and comparison | T12–T13 | Consume existing tools; no state writes, no ranking; comparison stage builds side-by-side facts. |
| Groq interface and intent | T14, T17 | Shared bounded adapter; router interprets/validates intent; no LLM scores or autonomous loops. |
| Committed transitions and scope | T15–T16 | One state transition policy; resolver/expansion determines authorized scope; handlers return staged results only. |
| Graph | T17, T22 | T17 wiring/ports/route tests; T22 supplies real production decision, validation and scoring handlers. Test doubles are test-only. |
| Role rubric, weight changes, scores | T18–T20 | One rubric config, one priority mapping service, one pure scoring formula; evaluation composes them. |
| Same-set reassessment | T21 | Calls T20, never reimplements ranking; explains changes and maintains evaluated scope. |
| Evidence-safe publication | T22 | Validator checks ledger, existing scorer and transition policy; final node alone commits authorized result. |
| UI and runtime | T23–T24 | UI renders validated payload; runtime constructs resources, checks readiness and logs. No UI scoring/filtering. |
| Regression and release | T25–T27 | Reuse unit tests and gold fixtures; cross-component assertions, real-provider metrics and documented sign-off only. |

### 6.1 Adopted scoring control calculation (not a measured result)

Under the adopted architecture §14 parameters, a documented level 1–3 maps to level/3; documented absence is 0 and unknown is null. PM gates require documented delivery ownership, team leadership and stakeholder management at level ≥2. The score is 100 × Σ(w × x), where criteria measures x are normalized and weights w sum to 1. Ranking requires 100% coverage of positive-weight criteria and all gates. Weight=0 never bypasses gates. Use exact/consistent decimal computation and stable employee ID tie-breaker after equal unrounded score; label ties. This is a relative evidence-rubric index, not a probability.

| Criterion | Default | Insurance-first | Technical-first (insurance retained) |
|---|---:|---:|---:|
| TECHNICAL | 25% | 10% | 30% |
| DOMAIN | 15% | 30% | 10% |
| DELIVERY | 30% | 30% | 30% |
| TEAM | 15% | 15% | 15% |
| STAKEHOLDER | 15% | 15% | 15% |
| Total | 100% | 100% | 100% |

Architecture §14.6 illustrative A/B has both pass gates; A tech levels 2,2,1,3 and insurance level 3; B tech 3,3,3,3 and insurance 1. Both broad domain 3, delivery 3, team 2, stakeholder 2. Default A 81.67, B 90.00; insurance-first A 86.67, B 70.00; technical-first A 80.00, B 83.33. These symbolic arithmetic checks are not synthetic employee records or measured results. T05 must create independently verified gold fixtures; if rubric changes via approved revision, update gold before any scorer coding. The independently inspected anchor plan is in docs/06_Data_Specification.md.

### 6.2 Failure, validation and state policies (release blockers if violated)

| Failure / condition | Required behavior |
|---|---|
| SQL error | No Chroma-only substitute; sanitized failure, prior valid context unchanged. |
| Successful empty exact SQL match | Report none; optional relaxation suggestion only; explicit new search may commit empty. |
| Vector store unavailable or stale | Required hybrid operation fails closed; optional SQL-only preview must be labeled nonfinal; no hybrid ranking. |
| Retrieved evidence missing | Mark unknown, check exact refs; do not confuse no-hit with documented absence. |
| LLM routing failure | One bounded repair/retry as configured; safe clarification/error, preserve prior context. |
| LLM synthesis failure | Valid deterministic result can render template and disclose degradation; no invented factual prose. |
| Invalid claim, ranking, scope, source or transition | Reject or explicitly mark unsupported; no unvalidated recommendation; no state commit on required failure. |
| Dataset/index changes | Reconcile/rebuild offline. Existing session requires explicit new discovery/reset. |
| Clarification, unsupported request | No decision-state change; clarification record/history only. |
| Full session reset | New isolated thread; no reuse of earlier decision context. |

## 7. PRD acceptance trace and evaluation gates

The following mapping complements each task's requirement IDs; release thresholds adopted under delegated BD-14/AD-07. Use the independently frozen gold answer key, not outputs from the code under test.

| Acceptance ID | Acceptance focus | Primary implementation tasks | Verification |
|---|---|---|---|
| AC-01 | Exact four mandatory skills | T04–T07, T12 | Reference SQL, expected IDs, T25 |
| AC-02 | Generic Fabric vs setup/unknown | T04–T07, T11–T12, T17 | Near-match fixtures, T25 |
| AC-03 | Top three PMs within P | T15–T20, T22 | Gold ranking, T25 |
| AC-04 | Ties/scarcity | T18–T20 | Gold scores and gate tests, T25 |
| AC-05 | Compare T only | T11, T13, T15–T17, T22 | Exact C, source-backed table, T25 |
| AC-06 | Insurance-first | T18–T22 | Fixed C and gold scenario, T25 |
| AC-07 | Technical-first, same set | T15–T16, T19–T22 | Prior/new contribution and scope check, T25 |
| AC-08 | Explicit expansion | T07, T12, T15–T17 | Scope, unique additions, T25 |
| AC-09 | Shortlist/new conversation reset | T15–T17, T23 | Context after reset, T25 |
| AC-10 | No matches or insufficient evidence | T07, T10–T12, T18–T22 | Empty/unknown/error fixtures, T25 |
| AC-11 | Evidence, weights, limitations, advisory | T11, T18–T23 | Claim-source ledger and UI, T25/T26 |
| AC-12 | SQL/vector/LLM failures/stale | T07, T09–T11, T14–T17, T22–T24 | Injected failures, snapshots, T25 |
| AC-13 | Conditional capacity | T04–T07, T12 | Approved known/unknown/stale/no field, T25 |
| AC-14 | Ambiguity | T14–T17, T19 | Labeled prompts and no drift, T25/T26 |
| AC-15 | Unsupported writes/assignments | T06–T07, T17, T22 | Read-only permission and refusal tests, T25 |
| AC-16 | Session-based Streamlit journey | T15, T17, T23–T24 | Two isolated sessions, history, T25 |
| AC-17 | Labeled intent and repeat ranking | T17, T20, T25–T26 | SM-05, SM-07 |
| AC-18 | Security, data, logging, setup, performance, NFRs | T01–T11, T14–T27 | Review all NFR tests and reports, T26/T27 |

| Metric | Acceptance evidence / target (proposed PRD baseline) |
|---|---|
| SM-01 | Exact set match for 10 independent filter scenarios: 10/10. |
| SM-02 | Six core scenarios end-to-end: 6/6; reset additionally mandatory. |
| SM-03 | Ten contextual/reset cases: 10/10. |
| SM-04 | Supported material employee claims / all material employee claims = 100%; unknowns explicitly labeled. |
| SM-05 | Five runs with same fixed candidate data, criteria and weights: identical scores/order. |
| SM-06 | 5/5 controlled priority cases (expected change or justified unchanged rank). |
| SM-07 | At least 18/20 labeled prompts correctly routed. |
| SM-08 | At least 18/20 representative successful requests within 20 seconds; report all attempts, external outages and failures separately; document warm/cold, hardware and versions. |
| SM-09 | One human-reviewed complete journey with no manual SQL by user. |
| Retrieval diagnostics | >=9/10 labeled scoped relevant top-k hits at k<=5; report Recall@k; zero ID/version leakage; exact source verification 100% independent of top-k. |
| Rubric diagnostics | 100% agreement with independently hand-calculated controlled cases; coverage, missing evidence, gates and ties verified. |

**Release rule:** all mandatory AC-01–AC-18 and approved thresholds pass; conditional availability limitation documented; actual integration and real-provider smoke gates not replaced with mocks. If an outage or missing configuration blocks any critical gate, release status stays BLOCKED. Test reports record case ID, data/config/model/rubric versions, expected/actual, PASS/FAIL/BLOCKED, command, timing and reviewer evidence. Never present a proposed target as a measured result.

## 8. Final implementation readiness checklist

### A. Before starting the applicable implementation phase

- [x] Planning decisions closed under owner delegation (05_Decision_Register.md); local AD-12 model and Chroma checks passed during T09. AD-09–AD-11 and remaining T02 probes remain open.
- [ ] Local repo path, Git branch policy, Copilot Plan/Agent availability, and three baseline docs verified; no overwritten work.
- [ ] Python/OS architecture, resolved pins and lock confirmed by clean venv and dependency checks (T02 execution gate).
- [ ] SQL Server engine/compatibility ≥130, DB/schema, authentication mode, supported ODBC and TLS verified; separate authorized loader and read-only runtime principals arranged.
- [ ] Groq key/model configured locally and structured-output/quota/timeouts checked; no credentials in Git or prompts.
- [x] Local embedding model/revision/license/dimension/tokenizer/metric and Chroma directory/manifest confirmed for T09.
- [x] Employee schema, skill/domain taxonomy, exact minima, evidence statuses and capacity deferral adopted; T04 implementation tests remain.
- [x] PM rubric, exact rational arithmetic, gates, weights and missing/tie policy adopted; actual fixture verification remains T05.
- [x] Candidate state/precedence, deterministic expansion, reset, persistence and evidence policies adopted.
- [x] Seed, cohort IDs, snapshot and independent expected filter/score cases planned; generated fixture/hash and reference readback remain T05/T06.
- [x] PRD success thresholds and retrieval probe contract adopted; actual environment and measurements remain pending.

### B. Before marking the application implementation complete

- [ ] T01–T27 independently reviewed and accepted; all changes scoped and committed; no unapproved dependencies or secrets.
- [ ] Exactly 100 fictional source rows verified in SQL, one dataset version and matching canonical hashes; runtime writes denied.
- [ ] Exact mandatory SQL ALL/ANY behavior passes independent ID-set cases; unsupported availability honestly disclosed.
- [ ] Chroma index reconciled to SQL; scoped semantic retrieval zero ID/version leaks; source references confirmed independently.
- [ ] Orchestration only routes authorized intents through bounded paths, clarification/no-match distinguished from error, no autonomous loop.
- [ ] P/S/T/C/R and evaluated population separately preserved; expansion/reset/reassessment and error rollback verified.
- [ ] PM scoring deterministic, approved gates, normalized weights, missing evidence, ties, contribution/rank calculations and prior/new comparisons verified.
- [ ] Every material employee claim source-linked or explicitly unknown; no unvalidated recommendation; human-review advisory shown.
- [ ] Streamlit multi-turn history, rerun deduplication, evidence display, session isolation and reset tested.
- [ ] Unit, integration, failure-path and end-to-end suites pass; live smoke/evaluation recorded with no hidden skipped mandatory gate.
- [ ] SM-01–09 meet approved targets with denominators and environment recorded, not invented results.
- [ ] README/runbook reproduce full local setup/load/index/app/test/demo; no production scope creep.
- [ ] Owner signs release/demo readiness, documents any remaining nonblocking limitations and reasons.

### C. Initial readiness assessment (planning only)

| Item | Current status | Next action |
|---|---|---|
| PRD and architecture reviewed | Updated planning baseline; business/design decisions adopted | Verify remaining AD-09–AD-11/T02 environment checks and later phase gates |
| Task backlog, dependency graph and task prompts | Prepared (27 / 8 phases) | Copy specification to docs/; review T01 |
| Runtime/DB/API/model versions and credentials | Unverified / TBD | Resolve during T02 under owner-approved local setup |
| Schema, synthetic dataset and gold cases | Not implemented | T04–T06 after applicable approvals |
| RAG, graph, scoring, frontend | Not implemented | T07–T24 in order |
| Tests/metrics/release | Not executed / not assessed | T25–T27; record actual evidence |

**Recommended next action:** place revision 1.1 and companion documents in repo docs/. Begin T01 in Plan Mode; perform T02 verification in authorized local environment, then continue to dependent tasks as gates pass. No implementation has been executed.

**End of document — ResourceIQ AI V1.0**
