# T08 Document Builder

## Status and scope

T08 document construction and its offline validation are accepted as the T09
dependency under the owner's conditional T09 authorization. T09 local
embeddings and the reconciled Chroma index are also implemented and locally
validated; T09 owner acceptance remains pending. All work reads only the
approved synthetic snapshot and its manifest. It does not connect to SQL
Server, use an LLM, or call a hosted embedding service.

The builder validates the 100 employee IDs, T07 profile-field contract, each
canonical row hash, and the snapshot hash before producing documents. It returns
LangChain `Document` objects together with an in-memory, chunk-keyed source
inventory. It does not write generated chunks or inventories to disk.

## Document mapping and provenance

- One profile source document is produced for each employee.
- Every project record produces one source document. A record is typed as
  `TRAINING` only when its source title begins with `Internal ` and explicitly
  contains `training`; all other records are `PROJECT`. The approved view has no
  separate training table, so this classification does not duplicate records
  or infer training from evidence wording or domain codes.
- Source project evidence statements are retained as separate evidence-boundary
  segments. Profile facts preserve their `evidence_status` and level and include
  only resolvable source references. `UNKNOWN` stays without a level or evidence
  reference; documented absence remains level 0 with its source evidence.
- Null and empty optional summary text is labelled as not recorded. No narrative
  achievements or missing competency facts are synthesized.
- Ordering is deterministic by employee, profile/project/training type, project
  ID, evidence ID, and chunk part. Chunks never combine employees.

Each chunk has scalar metadata for the approved SQL view, employee and dataset,
document type, project/domain, source locator, part, canonical row/content
hashes, document schema, and index configuration. The returned source inventory
maps each chunk ID to employee, source document, locator, character/token
offsets, overlap, and hashes. Evidence-statement offsets refer to the exact
source statement; offsets for structured profile/project fields refer to their
deterministic rendered source segment.

## Tokenizer and chunking

The builder requires the approved
`sentence-transformers/all-MiniLM-L6-v2` model identity and an immutable
revision. It uses a fast tokenizer for offsets and measures rendered chunks with
special tokens included. The configured Sentence Transformers sequence bound
is 256 tokens; the target range is 150-220 tokens, with at most 20 tokens of
overlap for long text. Short atomic facts and evidence statements remain short
rather than being padded with unrelated content.

For the approved snapshot, the deterministic output contains 277 source
documents (100 profiles, 85 projects, and 92 explicitly titled internal
training records) and 1,551 chunks. The latest measured chunk lengths are
71-119 tokens; none need overlap. A focused long-evidence test verifies
sentence-boundary splitting, source offsets, and bounded overlap.

## Verification

Validation uses the locally cached tokenizer only; no download or package
installation was performed.

| Check | Result |
|---|---|
| Focused T08 unit suite | `10 passed` |
| Complete offline unit suite (current) | `92 passed` |
| `pip check` | No broken requirements found |
| Python compilation of builder and tests | Passed |
| Deterministic repeated build/inventory | Passed; inventory SHA-256 `3b5091f42565d284fb645f3f6a24b931df0f2de826e26bfc617641138e8dffde` |
| Employee coverage / unique chunk IDs | 100 employees; zero duplicate chunk IDs |
| Actual snapshot tokenizer range / overlap | 71-119 tokens; zero overlapping chunks |
| Long, Unicode, empty/null, bad-hash, bad-reference, and unknown cases | Covered by focused tests |
| Manual project/evidence boundary inspection | Project and training evidence locators and source-slice offsets matched the source statements |
| `git diff --check` and new-file whitespace scan | Passed |
| SQL/database, embeddings, Chroma, and integration tests | Not run; outside T08's offline scope |

The T09-authorized T08 acceptance condition is satisfied. The synthetic
manifest's older `owner_review_pending` text was not changed; the project
owner's separate T05 acceptance remains the authority for using this snapshot.

## T09 local index verification

The approved local model was loaded with network access disabled using revision
`1110a243fdf4706b3f48f1d95db1a4f5529b4d41` (Apache-2.0). The installed
versions were sentence-transformers 6.3.0, transformers 5.27.1, ChromaDB 1.5.9,
and langchain-chroma 1.2.0. CPU embeddings were finite, 384-dimensional and
unit-normalized; the model sequence bound was 256 tokens, and text was NFC
normalized with the model's fast lowercasing tokenizer. Documents and queries
use the same encoder, revision, tokenizer, preprocessing, float32 precision,
normalization and cosine metric. Inputs exceeding 256 tokens are rejected,
not truncated.

The persistent index at the ignored `data/chroma/` path is activated through
`active_manifest.json`. Its collection is
`riq_stage_7dc01fd78c71_af3b622a87482278_4fa2ab44`; the manifest SHA-256 is
`bec6d0678fcfd4c705ac874fd1d26bfdbf3c68cc2475db1c7b3b50d8e2a6368e`. It
contains 100 employee IDs and 1,551 exact chunk IDs, row/content hashes,
source locators and offsets. The recorded dataset snapshot SHA-256 is
`7dc01fd78c7161328014d9f057fc3046544f7cf9e6ac4034e707f526a42fe461`.

| T09 check | Actual result |
|---|---|
| Approved model cache, revision and license | PASS; loaded locally with HF/Transformers offline mode; no download or package installation |
| Embedding output and token contract | PASS; dimension 384, finite values, norms 0.99999998-1.00000009, model max sequence 256; oversize inputs fail closed |
| Temporary Chroma smoke | PASS; cosine collection, employee filter, and process reopen |
| Persistent source reconciliation | PASS; 100 employee IDs, 1,551/1,551 chunk IDs, row/content hashes and source snapshot agree; no extras |
| Approved retrieval probes | 10/10 expected source references found at k<=5; no cross-employee search |
| Active manifest integrity/tampering | PASS; checksum verified; altered/incomplete manifest rejected without replacing the active pointer |
| Stale snapshot behavior | PASS; changed snapshot hash/row hash raises `StaleIndexError` |
| T09 focused unit/integration suites | `7 passed`; `1 passed` |
| Full offline unit suite | `92 passed` |
| `pip check` | No broken requirements found |
| Persistent process reopen | PASS; separate process verified collection, IDs, employee membership, dimensions and filtered query |

No SQL connection, employee-data/database modification, dependency change,
T10 work, commit, or push was performed. T09 implementation checks passed;
formal T09 owner acceptance remains pending.
