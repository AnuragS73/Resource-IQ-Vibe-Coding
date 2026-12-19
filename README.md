# ResourceIQ AI

ResourceIQ AI is a local conversational workforce decision-intelligence mini project
using synthetic employee profiles. This repository is currently in the
implementation planning and initialization phase.

## Scope

- Synthetic employee data only
- Advisory recommendations for human review
- No automatic staffing decisions
- No production database or live employee data
- Local-only demonstration and session state

## Repository workflow

Implementation tasks are executed sequentially and reviewed individually. T01
creates only the repository and test layout. Application modules, database
connections, synthetic data, dependencies and environment configuration are
deferred to later approved tasks.

## Repository layout

- `docs/` — approved planning and implementation documents
- `config/` — future configuration artifacts
- `database/` — future schema and reference-query artifacts
- `scripts/` — future offline maintenance scripts
- `src/resourceiq/` — future application package
- `tests/` — unit, integration and end-to-end tests
- `data/synthetic/` — future approved synthetic fixtures
- `data/chroma/` — ignored local derived vector index