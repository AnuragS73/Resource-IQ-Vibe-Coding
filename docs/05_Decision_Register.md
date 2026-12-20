# ResourceIQ AI V1.0 — Business and Technical Decision Register

**Planning baseline revision:** 1.1 | **Date:** 20 December 2026  
**Authority:** The project owner delegated completion of the planning decisions to ChatGPT ("YOu will do all these for me"). The following decisions are adopted as the delegated planning baseline, not a fabricated personal signature, production approval, or evidence of successful implementation. They supersede inconsistent draft/proposed values in revision 1.0. The owner may amend them later through a documented change. Live environment access and actual implementation/test results remain separate gates.

## Business decisions

| ID | Adopted decision | Rationale | Status / gate |
|---|---|---|---|
| BD-01 | Mandatory requirements use ALL by default; explicitly requested ANY only. Core floors SQL 2, FABRIC_SETUP 2, GENAI_KNOWLEDGE 1, LLM_APP_DELIVERY 2. | Precise recruitment-style discovery, no silent weakening. | CLOSED |
| BD-02 | PM-only scoring. Mandatory gate: documented DELIVERY_OWNERSHIP, TEAM_LEADERSHIP and STAKEHOLDER_MANAGEMENT each >=2. Exact score descending; ID ascending solely for presentation of mathematical ties. | Evidence of leadership, reproducibility. | CLOSED |
| BD-03 | Default TECH/DOMAIN/DELIVERY/TEAM/STAKE = 25/15/30/15/15%; insurance-first 10/30/30/15/15; technical-first 30/10/30/15/15, target insurance retained. Explicit custom complete percentages sum to 100; otherwise clarify; relative weights explicitly labeled are normalized proportionally. | Clear scenario testing; no arbitrary LLM weighting. | CLOSED |
| BD-04 | DOCUMENTED 1–3; verified DOCUMENTED_ABSENT=0; UNKNOWN=null. Rank only with all hard filters/gates and 100% positive-weight coverage. Zero-weight unknown omitted from sum, cannot waive gates. | Honest comparable scoring. | CLOSED |
| BD-05 | P pool, S working shortlist, T displayed rank, C comparison, R latest typed reference and evaluated scope separate. Explicit IDs/named scopes precede pronouns. | No accidental population drift. | CLOSED |
| BD-06 | Expand explicitly. P\target first, outside P only with explicit authorization and same hard filters; no automatic relaxation. If a specific number is smaller than available options, ask the selection priority, unless user already provided a supported rule. See expansion contract below. | Resolves F-04 deterministically and preserves business agency. | CLOSED |
| BD-07 | Availability deferred: leave existing optional capacity columns NULL in every V1 fixture; no availability filter or inferred allocation. Explain limitation. | Mini-project scope; capacity freshness is not needed. | CLOSED |
| BD-08 | Evidence shows source employee ID, field/project/evidence locator, dataset version, source statement, and unknown/limitation where applicable. Scores show contributions. | Traceability. | CLOSED |
| BD-09 | Session-only history/checkpoint, no durable cross-session history. | Local demonstration. | CLOSED |
| BD-10 | Advisory only, human review; no automatic staffing. | Accountability. | CLOSED |
| BD-11 | Adopt the one-table typed/JSON profile contract and finite allowlists in 06_Data_Specification.md. | Feasible at 100 rows; not strict 3NF. | CLOSED |
| BD-12 | Clarify ambiguity when it changes scope, eligibility, selection, ranking or criteria; otherwise disclose safe interpretation. No state commit for clarification. | Predictable route behavior. | CLOSED |
| BD-13 | Shortlist reset clears P/S/T/C/R, evaluated scope, evidence, ranking history, role, weights, criteria, pending clarification, staged work; retain visible chat and approved hard filters. Full reset clears all and starts new thread. | No stale scope. | CLOSED |
| BD-14 | Adopt PRD SM-01–09, AC-01–18 thresholds; mandatory relevant evidence retrieval probe hit rate >=90% (9/10), zero ID/version leakage, exact source verification 100%; record all latency attempts, cold/warm and errors. | Measurable, achievable goals without implying achieved results. | CLOSED, execution later |
| BD-15 | Static dataset; versioned explicit offline full rebuild and reconciliation after deliberate changes. | Consistent SQL/RAG truth. | CLOSED |

## Architectural decisions

| ID | Resolution | Status / gate |
|---|---|---|
| AD-01 | dbo.emp_normalized; freeze dictionary, enums, locator and canonical representation in 06_Data_Specification.md. | CLOSED design; T04 implementation |
| AD-02 | PM rubric, weights, anchors, exact rational arithmetic and human-readable rounding below. | CLOSED design; T18–T21 |
| AD-03 | Context, expansion and reset policy (BD-05/06/12/13). | CLOSED design; T15–T17 |
| AD-04 | Capacity out of scope for V1; fields NULL and request disclosed unavailable. | CLOSED |
| AD-05 | SQL-source claim ledger and constrained synthesis; advisory, no LLM score. | CLOSED |
| AD-06 | Single graph/session-only in-memory checkpointer, unique thread. | CLOSED design |
| AD-07 | Adopt measurable targets and controlled gold cases; local hardware and performance measurements require execution. | CLOSED target; execution pending |
| AD-08 | Offline snapshot rebuild, manifest, fail-closed stale behavior. | CLOSED design |
| AD-09 | Target Python 3.12 64-bit clean venv; resolve/test exact direct and transitive packages on Windows, then lock versions. | PENDING T02 execution |
| AD-10 | Target dedicated ResourceIQ_DB, dbo, Windows integrated authentication where supported, Microsoft ODBC Driver 18 preferred, validated encryption and distinct loader/read identities. Actual SQL Server/instance, rights and TLS unverified; no real DB access authorized. | PENDING T02/T06 |
| AD-11 | Target existing Groq API with openai/gpt-oss-120b, structured output without streaming or provider tool calls; verify entitlement, key presence, quota, response schema in T02. | PENDING live probe |
| AD-12 | sentence-transformers/all-MiniLM-L6-v2 local CPU, expected 384 dimensions, cosine normalization, max 256 word pieces, 150–220 including identifiers and specials, local Chroma data/chroma. Record immutable model revision and verify. | VERIFIED for the approved local model/Chroma path during T09; see `document-builder.md`. Other T02 checks remain open. |
| AD-13 | Fixture seed 20261220, profile anchors, cohort IDs, filter and score gold plan in 06_Data_Specification.md. | CLOSED plan; T05 must generate, independently validate and freeze actual fixture/hash |
| AD-14 | V1 business and technical planning baseline updated under delegation. Preserve historical revision; no live checks or code represented as complete. | CLOSED planning |

## Deterministic expansion contract (F-04)

1. Resolve explicit target S, T or named/ID subset within authorized P; ambiguous target asks clarification. A bare “expand the shortlist” defaults to the working shortlist only if unambiguous from R; otherwise offer the displayed ranking versus working shortlist.
2. Resolve count to an addition count or target total; distinguish “add 2” from “increase to 5”. Strict positive integers (at most 100) and explicit “all” accepted; if no size and not all ask. Existing target IDs stay.
3. Retrieve current exact eligible additions from P minus target. If insufficient and expansion beyond P explicitly authorized, query outside P under the unchanged hard filters. Otherwise disclose exhaustion and ask if new search/refinement is desired; no silent skill relaxation.
4. If the count covers every allowed addition, add all. If the count is smaller than the eligible additions, require an explicit selection criterion, unless one was stated. Offer (a) named supported documented skill/domain level descending, (b) PM suitability under active approved rubric with rankable evidence only or (c) neutral employee ID ascending explicitly requested (not a merit recommendation). Multiple/conflicting selection priorities require clarification. Never ask Groq to choose IDs. Unknown criteria/unknown selection evidence are not silently treated as zero; if eligible for discovery but unknown on selection rule, disclose exclusions. Group priority: within-P candidates first, then authorized outside-P; within each group use selected deterministic sort, exact ties ID ascending and label them. Explicit named IDs may be selected if all pass hard filters and scope checks; if any invalid, ask before partial selection.
5. Commit only validated additions; deduplicate. Successful empty additions keep S and previous ranking. On actual membership change, establish expanded S and R, enlarge P only when authorized, invalidate T/C/evaluated-scope/ranking-history snapshots tied to the old membership, and retain approved hard filters. Preserve last_success on failure/clarification.
6. If a target of EMP001, EMP002, EMP003 is explicit and P includes EMP001–EMP008: “add 2” alone clarifies (no change); “add 2 in ID order” adds EMP004, EMP005 as neutral presentation, not PM recommendations; “add 2 by PM suitability” adds EMP006, EMP007 (both 64.58, tied), excluding 004 unknown gate, 005 below gate; 008 is rankable but lower. “add all” adds 004–008. “add 8” adds only available five if explicitly all remaining is confirmed by user, otherwise ask permission to expand outside P or accept shortfall. If exhaustive, return truthful no additions.

## Score precision and recalculation

- Keep measures as exact rational fractions (levels / 3; technical sum / [3 × scope size]). Convert finite decimal weights to exact integer ratios; allow maximum six decimal places for custom input. No binary float for comparison. For complete percentages require exact total 100; for explicitly relative weights divide by positive exact total. Reject negative, all zero, unknown criterion or nonfinite. No candidate-specific renormalization.
- Weighted contribution = 100 × weight × measure. Skip unknown at zero weight; unknown positively weighted measure means Not scored (all PM gates still mandatory). Exact unrounded rational score defines ties; display two decimal places, round half-up.
- Initial broad domain = maximum documented positive level across finite domains; no verified positive + all explicitly absent = 0; otherwise unknown. Specific domain uses only that documented level or explicit absence. Technical default scope exactly four core skills.
- A previous P-wide ranking cannot be compared directly as ranks with a C-only rank; label as different population. C insurance→C technical is comparable as scenario change, not ability change. Never shrink C because rankability changes.

## Release rule and decision scope

T01 planning can start; T02 must pass actual Windows verification before T03 onward. G4 anchor approval precedes T04, scoring rules precede T05; G8 target and labeled fixture expectations precede T05/T17. No application code generated here. Full implementation remains gated on actual local compatibility and configured provider/database access. The release decision later requires actual tests, independent gold and human demo.
