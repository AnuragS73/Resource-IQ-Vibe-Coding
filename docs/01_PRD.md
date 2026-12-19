# ResourceIQ AI — Product Requirements Document

| Document control | Value |
|---|---|
| Product | ResourceIQ AI |
| Version | V1.0 |
| Date | 19 December 2026 |
| Status | Revision 1.1 — business planning baseline adopted under delegation; technical and implementation gates remain |
| Document | 01_PRD.md |
| Project type | Vibe Coding mini project |
| Data source | SQL Server, `emp_normalized`, 100 synthetic employee profiles |

**Revision 1.1 — 20 December 2026:** The owner delegated planning decisions to the assistant. Adopted policies are recorded in `05_Decision_Register.md`, the frozen data contract and independent fixture plan are in `06_Data_Specification.md`, and the unresolved actual environment gates and safe execution checklist are in `07_Environment_Verification.md`. These three companion documents govern any earlier draft language. No live service, local dependency lock, DB load or application test is claimed.

This document defines business requirements, not application implementation. Targets are adopted for testing, not achieved results.

## 1. Executive summary

ResourceIQ AI is a conversational workforce decision intelligence application for analytics consulting organizations. It enables management to discover employees, shortlist candidates, compare professional and domain experience, and obtain evidence-based staffing recommendations as business priorities evolve.

V1.0 demonstrates a complete decision journey using 100 synthetic employee profiles. Structured filtering is performed against SQL Server; retrieval-augmented generation (RAG) retrieves qualitative professional evidence. An orchestration agent identifies intent and conditionally routes requests. Conversational state preserves the candidate population and evaluation context. Deterministic Python scoring ranks candidates using explicit criteria; the LLM explains results without inventing evidence or scores.

The application is advisory: management retains authority over staffing decisions. V1.0 is a local demonstration, not a production HR platform.

## 2. Business problem

Consulting managers must identify suitable resources across heterogeneous skills, domains and project histories. Manual spreadsheet or profile searches are time-consuming, difficult to reproduce and prone to overlooking relevant experience. A static search also fails when a manager changes priorities from technical delivery to domain knowledge or leadership.

| Problem | Business consequence | Product response |
|---|---|---|
| Fragmented professional information | Repeated manual searches | Unified conversational discovery |
| Keyword-only filtering | Relevant qualitative experience overlooked | SQL filtering plus evidence retrieval |
| Subjective candidate selection | Inconsistent recommendations | Explicit, reproducible ranking |
| Changing project priorities | Rework and inconsistent candidate populations | Context-aware reassessment |
| Unsupported recommendations | Low trust and poor auditability | Evidence and limitations for each recommendation |

## 3. Product vision

Enable consulting managers to move from a natural-language staffing question to an explainable, context-aware recommendation without repeatedly rebuilding searches or manually reviewing every employee profile.

**Value proposition:** discover, compare and reassess the right candidates for the current business need, with transparent evidence and human oversight.

## 4. Business objectives

| ID | Objective | Expected outcome |
|---|---|---|
| BO-01 | Reduce manual employee discovery effort | Relevant candidates returned in one conversational request |
| BO-02 | Improve decision consistency | Reproducible ranking for identical data and criteria |
| BO-03 | Enable dynamic prioritization | Reassessment without unintended shortlist changes |
| BO-04 | Increase recommendation transparency | Evidence-linked rationale and limitations |
| BO-05 | Demonstrate practical agentic RAG | Correct conditional routing and contextual follow-ups |

## 5. Target users

| Persona | Need | V1 usage |
|---|---|---|
| Delivery manager | Staff a new project | Discover, shortlist and compare |
| Resource manager | Identify suitable employees | Filter and expand candidate pools |
| Practice lead | Evaluate technical and domain alignment | Reprioritize and review evidence |
| Project sponsor | Understand recommendation rationale | Review candidate trade-offs |

Primary persona: delivery manager. These are conceptual personas; separate accounts, permissions and role-based screens are not required in V1.

## 6. Business use cases

| ID | Use case | Expected outcome |
|---|---|---|
| UC-01 | Find employees with SQL, Microsoft Fabric setup, GenAI and LLM application experience | Matching employee pool with evidence and applied filters |
| UC-02 | Identify top three project manager candidates from that pool | Up to three ranked eligible candidates with leadership evidence |
| UC-03 | Compare previous professional and domain experience | Side-by-side evidence-backed comparison of referenced candidates |
| UC-04 | Prioritize insurance domain knowledge over technical expertise | Re-ranked referenced candidates with revised rationale |
| UC-05 | Reassess when priorities change | Same candidate population, updated criteria and transparent ranking changes |
| UC-06 | Expand or reset the shortlist | Explicitly updated pool or cleared selection state |
| UC-07 | Handle insufficient evidence or no matches | Honest limitations, no fabricated candidates, optional relaxation suggestion |

Precondition: synthetic data is loaded and retrieval evidence is available or its absence is disclosed. Postcondition: the response and relevant state reflect the requested action; no staffing assignment is executed.

## 7. Functional requirements

All requirements are mandatory for V1 unless marked conditional. Requirement IDs are stable and must be reused in later specifications and tests.

| ID | Requirement | Verifiable expected behavior |
|---|---|---|
| FR-001 | Conversational interface | Accept natural-language questions and display responses and current-session history. |
| FR-002 | Employee data access | Read the 100 synthetic profiles from `emp_normalized` using stable employee identifiers; never modify source records. |
| FR-003 | Intent detection | Distinguish discovery, ranking, comparison, reprioritization, expansion, reset and clarification requests. |
| FR-004 | Conditional orchestration | Route each intent to the required structured retrieval, qualitative retrieval, scoring or state operation; avoid unnecessary steps. |
| FR-005 | Structured filtering | Apply explicit structured mandatory filters through SQL; return only matching records when all conditions are mandatory. |
| FR-006 | Qualitative evidence retrieval | Retrieve relevant professional/project/domain evidence through RAG, constrained to eligible employee IDs where applicable. |
| FR-007 | Skill interpretation | Recognize documented skill aliases; distinguish Fabric setup experience from generic Fabric familiarity, and GenAI knowledge from application delivery experience. Do not silently weaken requirements. |
| FR-008 | Discovery results | Display candidate IDs/names, matching criteria, evidence and total matching count; identify unknown evidence separately. |
| FR-009 | Candidate state | Maintain discovered pool, active shortlist, last ranked subset, referenced comparison set, active role, filters, criteria and weights in conversation state. |
| FR-010 | Contextual reference resolution | Resolve references such as 'these employees', 'top three' and 'same candidates' from state; clarify materially ambiguous references. |
| FR-011 | Role-based evaluation | Evaluate project manager suitability using documented leadership, delivery ownership, stakeholder management and relevant experience; do not infer leadership from technical skill alone. |
| FR-012 | Deterministic scoring | Compute rankings using explicit criteria, weights and evidence mapping outside the LLM; apply a documented missing-evidence and tie policy. |
| FR-013 | Top-N shortlist | Return up to requested N eligible candidates; default to three only for the specified top-three scenario; disclose fewer available or insufficiently evidenced candidates. |
| FR-014 | Candidate comparison | Compare referenced candidates by professional history, domain exposure, technical and leadership evidence, with unknowns explicitly labeled. |
| FR-015 | Dynamic business priorities | Accept revised criteria or relative priorities, translate them to disclosed evaluation weights, and clarify when necessary. |
| FR-016 | Contextual reassessment | Re-rank the referenced candidate set without broadening it; retain mandatory constraints unless explicitly changed. |
| FR-017 | Ranking change explanation | Show prior versus revised ranking where available and explain which priority changes drove differences. |
| FR-018 | Shortlist expansion | Search outside the active shortlist on explicit request, retain applicable constraints, deduplicate by employee ID and disclose additions. |
| FR-019 | Shortlist reset | Clear active candidate selections, associated ranking and comparison state on request; retain visible chat history but do not reuse cleared state implicitly. |
| FR-020 | New search | Support a fresh discovery request and replace the active pool when clearly requested; clarify if it is unclear whether to refine or replace. |
| FR-021 | Evidence traceability | Link material employee claims to source employee ID and relevant profile field or retrieved passage. |
| FR-022 | Missing evidence | Distinguish unknown evidence from documented lack of competency; do not invent experience or competency scores. |
| FR-023 | Empty results | Report no matches or insufficient evidence; suggest possible filter changes without automatically applying them. |
| FR-024 | Recommendation output | Present recommendation, criteria, weights, evidence, trade-offs and limitations; identify it as advisory. |
| FR-025 | Availability limitation (conditional) | Availability is deferred in V1. If requested, disclose that capacity cannot be verified; do not infer or filter. |
| FR-026 | Error handling | Explain retrieval, database or model failures without fabricating results or silently corrupting conversation state. |
| FR-027 | Session reset | Provide an explicit way to start a new conversation and clear all decision context. |
| FR-028 | Data consistency | Use the same employee identifiers and dataset version across SQL and RAG; flag unavailable or stale evidence rather than treating it as current. |
| FR-029 | Unsupported requests | Explain scope limitations and refuse to perform actual staffing assignments or source-data changes. |

### 7.1 Adopted decision rules

Mandatory eligibility filters are separate from weighted preferences. For example, prioritizing insurance over technical expertise does not remove an existing mandatory SQL requirement unless the user explicitly relaxes it. Qualitative matching must be backed by documented evidence, not merely semantic similarity.

Ranking uses the adopted PM-only rubric in Architecture §14 and Decision Register BD-02–04, with explicit weights, evidence coverage and exact rational tie handling. Unknown evidence is never zero; no LLM-generated competency ratings. Availability is deferred in V1: requests are disclosed as unsupported/unverified. Sized shortlist expansion follows BD-06: if requested additions are fewer than eligible additions, require an explicit supported selection rule or ask a clarification without changing state. No silent scope broadening. Illustrative scores remain examples, not measured outcomes.

## 8. Non-functional requirements

Targets below are adopted mini-project acceptance targets, not measured results or enterprise SLAs.

| ID | Category | Requirement / acceptance target |
|---|---|---|
| NFR-001 | Performance | On the documented local test environment, at least 90% of 20 representative successful requests complete within 20 seconds, excluding explicitly reported external outages. Report failures separately. |
| NFR-002 | Reliability | Identical candidate data, criteria and weights produce identical deterministic ranking across five runs. |
| NFR-003 | Data integrity | Source employee records remain unchanged; SQL and RAG employee IDs reconcile against the synthetic dataset. |
| NFR-004 | Security | Use read-only database access, parameterized or validated queries, and environment-based secrets; no credentials committed to Git. |
| NFR-005 | Privacy | Use synthetic profiles only; do not ingest real employee personal data or protected characteristics for ranking. |
| NFR-006 | Explainability | Every material employee claim in the acceptance suite has a verifiable source reference or explicit unknown label. |
| NFR-007 | Maintainability | Separate UI, orchestration, data retrieval, scoring and response responsibilities; document setup and dependencies. |
| NFR-008 | Testability | Provide Pytest coverage of deterministic filtering/scoring/state behavior and mocked external failure paths. |
| NFR-009 | Usability | A manager can complete all six core scenarios through natural language without SQL or programming knowledge. |
| NFR-010 | Observability | Record intent, route, candidate counts, timing and errors without logging secrets; use synthetic IDs where useful. |
| NFR-011 | Session isolation | Separate concurrent sessions do not share candidate or priority state. |
| NFR-012 | Resilience | Handle SQL, vector store and LLM failures with clear messages and preserve the last valid decision state. |
| NFR-013 | Scope and portability | Run locally with documented dependencies, SQL Server access and configured Groq credentials; no production deployment required. |
| NFR-014 | Responsible use | Recommendations remain advisory and use job-relevant evidence; no automated employment decisions. |

## 9. User stories

| ID | User story | Requirement trace | Acceptance reference |
|---|---|---|---|
| US-01 | As a delivery manager, I want to find employees matching a project skill set so I can create an eligible pool. | FR-002–008 | AC-01, AC-02 |
| US-02 | As a delivery manager, I want the top three PM candidates from my pool so I can focus my review. | FR-009–013 | AC-03, AC-04 |
| US-03 | As a practice lead, I want to compare professional and domain experience so I can understand trade-offs. | FR-010, FR-014, FR-021–022 | AC-05 |
| US-04 | As a sponsor, I want insurance knowledge prioritized so I can align staffing with the project need. | FR-015–017, FR-024 | AC-06 |
| US-05 | As a manager, I want to change priorities without changing candidates so I can test alternative decisions. | FR-009, FR-016–017 | AC-07 |
| US-06 | As a resource manager, I want to expand the shortlist so I can consider more eligible employees. | FR-018 | AC-08 |
| US-07 | As a manager, I want to reset the shortlist or conversation so I can start a new evaluation. | FR-019–020, FR-027 | AC-09 |
| US-08 | As a manager, I want evidence and uncertainty shown so I can trust and review recommendations. | FR-021–024 | AC-10, AC-11 |
| US-09 | As a manager, I want understandable failure messages so I can retry without losing my previous selection. | FR-026, FR-028 | AC-12 |
| US-10 | As a resource manager, I want availability considered when known so I can assess practical staffing feasibility. | FR-025 | AC-13 |
| US-11 | As a manager, I want the system to clarify ambiguous requests and respect its advisory role. | FR-003, FR-010, FR-029 | AC-14, AC-15 |

## 10. Conversational workflows

### 10.1 Core journey

The following is an illustrative conversation, not actual employee results. Symbols P and T represent candidate sets, not fabricated employees.

| Turn | User request | Processing intent | Expected response and state transition |
|---|---|---|---|
| 1 | Who can work with SQL, Microsoft Fabric setup and has GenAI and LLM application experience? | Discovery | SQL and evidence retrieval identify pool P; active shortlist initially P. |
| 2 | Who are the top three project manager candidates among these employees? | Ranking | Evaluate only P; save ranked subset T of up to three. Preserve P separately. |
| 3 | Compare their previous professional and domain experience. | Comparison | Resolve 'their' to T; compare evidence and save referenced comparison set T. |
| 4 | Insurance knowledge is more important than technical expertise. Who is suitable? | Reprioritization | Re-rank T with disclosed revised priorities; retain mandatory filters. |
| 5 | Now technical expertise is more important. Reassess the same candidates. | Reassessment | Re-rank T again; show changes relative to previous ranking. |
| 6a | Expand the shortlist to include more eligible candidates. | Expansion | Consider P outside T first; outside P only if authorized. Clarify size, scope or selection priority when material; use explicitly selected criterion or all eligible additions. Preserve constraints and disclose additions. |
| 6b | Reset the shortlist. | Reset | Clear candidate and ranking state; retain visible history and approved hard filters. |

### 10.2 Logical orchestration

```mermaid
flowchart TD
 A[User request] --> B[Intent and context resolution]
 B --> C{Action}
 C -->|Discover or expand| D[Structured SQL filtering]
 D --> E[Retrieve relevant evidence]
 C -->|Compare| E
 C -->|Rank or reassess| F[Resolve candidate set and criteria]
 F --> E
 E --> G{Ranking required?}
 G -->|Yes| H[Deterministic scoring]
 G -->|No| I[Evidence-based response]
 H --> I
 C -->|Reset| J[Clear requested state]
 C -->|Ambiguous| K[Clarifying question]
 J --> L[State update and response]
 I --> L
 K --> L
```

The diagram is a conceptual workflow, not an implementation specification. LangGraph maintains session state and supports conditional routing. SQL is authoritative for structured fields; ChromaDB retrieves qualitative evidence derived from the synthetic profiles. Groq LLM supports intent interpretation and response generation, not authoritative scoring. The retrieval and scoring stages may reuse valid evidence when appropriate.

### 10.3 Context rules

- Discovery pool, active shortlist and last displayed ranked subset are distinct concepts.
- Ranking a subset does not delete the original discovery pool.
- Comparison and reprioritization use the explicitly referenced set or the most recent unambiguous candidate set.
- Priority changes alone do not change eligibility or candidate membership.
- Reset shortlist clears candidate-related state; reset conversation clears all decision state.
- A failed request must not overwrite the last valid candidate set or weights.
- Clarification is required if no candidate set exists for a contextual follow-up, or if references conflict.

## 11. In-scope and out-of-scope features

| In scope | Out of scope |
|---|---|
| 100 synthetic employee profiles in SQL Server | Real employee records and onboarding portal |
| Conversational discovery and filtering | HRMS integration and production authentication |
| Agentic routing and qualitative RAG | Autonomous staffing assignments |
| Contextual ranking, comparison and reassessment | Predictive workforce planning |
| Dynamic criteria and evidence-based explanations | Salary optimization and compensation decisions |
| Shortlist expansion and reset | Power BI dashboard |
| Streamlit chat and session history | Cross-session durable history, multi-tenant platform |
| Local testing, documentation and Git version control | Enterprise deployment, high availability and production monitoring |

## 12. Success metrics

All targets are adopted and must be validated against an independently prepared synthetic-data answer key. They are not achieved results.

| ID | Metric | Measurement | Adopted target |
|---|---|---|---|
| SM-01 | Structured discovery correctness | Exact employee-ID set match against reference SQL for 10 filter scenarios | 100% |
| SM-02 | Core journey completion | All six core scenarios pass end-to-end | 6/6 |
| SM-03 | Context fidelity | Correct candidate membership across 10 follow-up/reset cases | 100% |
| SM-04 | Evidence grounding | Supported material employee claims / all material employee claims across acceptance suite | 100% |
| SM-05 | Ranking reproducibility | Identical ordering for repeated fixed-input tests | 100% |
| SM-06 | Priority sensitivity | Expected ranking changes or justified unchanged rankings across 5 controlled cases | 5/5 |
| SM-07 | Intent routing | Correct intent/route across 20 labeled prompts | At least 90% |
| SM-08 | Response latency | Successful requests within 20 seconds / 20 representative successful requests | At least 90% |
| SM-09 | Decision usability | Reviewer completes discovery-to-recommendation journey without manual SQL | 1 complete demonstration |

Business time savings are a desired outcome, not a claimed result. A timed manual comparison may be added if a credible baseline is available.

## 13. Acceptance criteria

| ID | Given / When | Then | Trace |
|---|---|---|---|
| AC-01 | Known fixture with matching and nonmatching employees; request all four skills | Returned IDs exactly match the approved mandatory criteria and evidence | FR-002, FR-005–008 |
| AC-02 | Fixture has generic Fabric knowledge but no setup evidence | Do not assert setup experience; distinguish unknown evidence | FR-006–008, FR-022 |
| AC-03 | Valid pool P; request top three PMs | Return up to three members of P with approved role rubric and evidence | FR-009–013 |
| AC-04 | Fewer than three eligible candidates or tied scores | Return only eligible candidates; disclose shortfall and apply approved tie rule | FR-012–013 |
| AC-05 | Ranked subset T; ask to compare their experience | Compare T only, with source references and unknown labels | FR-010, FR-014, FR-021–022 |
| AC-06 | T contains contrasting domain and technical evidence; prioritize insurance | Use approved revised weights, retain T and explain expected ranking | FR-015–017, FR-024 |
| AC-07 | Previous ranking exists; reverse priorities | Preserve T and mandatory filters; show prior/new ranks and rationale | FR-009, FR-016–017 |
| AC-08 | Eligible employees exist outside shortlist; request expansion | Add eligible unique IDs under the explicit selection policy; if sized selection is ambiguous, clarify without state mutation; preserve constraints | FR-018 |
| AC-09 | Active shortlist exists; request reset then contextual ranking | Clear shortlist and related ranking; ask for candidate scope; new conversation clears all state | FR-019–020, FR-027 |
| AC-10 | No matching employees or critical evidence missing | Report limitation, do not fabricate candidates or scores, suggest explicit next steps | FR-022–024 |
| AC-11 | Any recommendation produced | Material claims trace to profile evidence; criteria, weights, limitations and advisory status displayed | FR-021–024 |
| AC-12 | Simulate SQL, vector store or LLM failure or stale evidence | Clear failure/limitation message; preserve last valid state; no fabricated response | FR-026, FR-028 |
| AC-13 | Availability requested | Disclose that availability cannot be verified in V1; no capacity filter or inference | FR-025 |
| AC-14 | Ambiguous reference or mixed priorities | Clarify when outcome depends on interpretation; no unintended state change | FR-003–004, FR-010, FR-015 |
| AC-15 | Request to assign employee or modify source records | Explain advisory scope; no write or assignment occurs | FR-002, FR-029 |
| AC-16 | Complete a multi-turn session through Streamlit | History remains visible and contextual follow-ups work; separate sessions isolated | FR-001, FR-009, NFR-009, NFR-011 |
| AC-17 | Run 20 labeled intent prompts and repeated ranking tests | Meet SM-05 and SM-07; routes and scores reproducible where deterministic | FR-003–004, FR-012, NFR-002 |
| AC-18 | Run performance, security, setup and data checks | Meet NFR-001, NFR-003–005, NFR-007–008, NFR-010, NFR-013; evidence and advisory checks satisfy NFR-006, NFR-014 | NFR-001–014 |

Release gate: approve unresolved decisions, pass all mandatory acceptance cases, meet agreed success thresholds, document any conditional availability limitation, and complete a human-reviewed six-scenario demonstration. Test fixtures must be designed before implementation and include contrasting insurance/technical strengths, ties, missing evidence, no matches and expansion cases.

## 14. Assumptions and constraints

### 14.1 Assumptions and dependencies

- Exactly 100 synthetic employee profiles are planned, with unique stable employee IDs. The actual schema and data quality have not been verified.
- Profiles contain sufficient structured skills and qualitative project, domain and leadership evidence to support the scenarios. Dataset design must deliberately include contrasting candidates and missing evidence.
- SQL Server is the authoritative source; vector evidence is derived from the same dataset and refreshed when source profiles change.
- The approved stack is Python, SQL Server/SSMS, SQLAlchemy, pyodbc, LangChain, LangGraph, Groq LLM, Hugging Face Sentence Transformers, ChromaDB, Pandas, Streamlit, Pytest, Git and GitHub.
- Local SQL Server access, ODBC driver, model access, embedding model and compatible package versions are dependencies. Versions and model selection are deferred to technical planning.
- ChatGPT Projects supports planning; VS Code with GitHub Copilot supports implementation, testing and debugging. Implementation must be broken into independently testable tasks with acceptance criteria.
- No production authentication, real HR data or automated employment decisions. Network/API limits may affect demonstration latency.

### 14.2 Business decision closure and dependencies

BD-01–BD-15 are adopted under the user's delegated planning instruction. See the individual decisions, rationale, expansion rules, exact scoring policy and remaining environmental gates in 05_Decision_Register.md. The data design and expected fixture outcomes are in 06_Data_Specification.md. These are planning decisions, not factual employee data or a signed production deployment approval. Actual local verification remains pending (AD-09–AD-12).

## 15. Risks and mitigation strategies

| ID | Risk | Likelihood / impact (proposed) | Mitigation | Owner role |
|---|---|---|---|---|
| R-01 | Synthetic data lacks realistic distinctions | Medium / High | Design scenario-driven fixtures with independently known outcomes | Data designer |
| R-02 | Hallucinated employee claims | Medium / High | Constrain retrieval by ID, require evidence and test unsupported claims | AI developer |
| R-03 | SQL and vector index inconsistency | Medium / High | Reconcile IDs and dataset version; refresh on deliberate updates | Data developer |
| R-04 | Incorrect context or shortlist drift | Medium / High | Explicit state fields and multi-turn regression tests | AI developer |
| R-05 | Subjective or arbitrary scoring | High / High | Approve rubric, weights, missing-evidence policy and deterministic tests | Product owner |
| R-06 | Ambiguous intent or skill aliases | Medium / Medium | Labeled intent tests, documented aliases and clarification paths | Business analyst |
| R-07 | Groq rate limits or API outage | Medium / Medium | Clear retry/failure behavior, mocked tests, document demo limitations | Technical lead |
| R-08 | SQL injection or credential exposure | Medium / High | Read-only access, validated/parameterized queries, secret hygiene | Technical lead |
| R-09 | Overengineering and scope creep | High / Medium | Keep local single-dataset scope; defer enterprise features | Product owner |
| R-10 | Recommendations mistaken for decisions | Medium / High | Advisory labels, job-relevant criteria and human review | Product owner |
| R-11 | Missing evidence penalizes candidates unfairly | Medium / High | Explicit unknowns, coverage rules and no invented ratings | Business analyst |
| R-12 | Dependency incompatibility | Medium / Medium | Pin tested versions in later technical specification | Technical lead |

### Approval and next stage

Read the adopted decision register and data specification; begin T01 planning and authorized T02 verification only. After T02 passes, progress task by task against actual prerequisites; no application coding prior to applicable gates.

**End of document — ResourceIQ AI V1.0**
