# QuantumBridge architecture

## Goals that shape the design

- **Deterministic, explainable logic.** The same inputs always give the same outputs. Every score can be traced back
  to a rule table that is returned alongside the result.
- **Independence from the UI and storage.** The assessment, graph and migration logic is plain Python. It can be
  reused by a CLI, by batch simulations or by future services without FastAPI or a database.
- **Local-first.** One SQLite file, no network dependencies, no secrets.

## Layers

```
 React UI (frontend/)  ──HTTP/JSON──▶  api/  ──▶  services/  ──▶  persistence/ (SQLAlchemy, SQLite)
                                                      │
                                                      ▼
                                                  domain/  (pure: catalog, assessment, graph, migration, templates)
```

| Layer | Package | Responsibilities | May import |
|---|---|---|---|
| Domain | `quantumbridge.domain` | Algorithm catalogue and classification rules, dataclass snapshots, assessment engine, NetworkX graph operations, migration validation/simulation, templates | stdlib, NetworkX |
| Persistence | `quantumbridge.persistence` | Engine/session setup, ORM tables, DB-level constraints, SQLite `PRAGMA foreign_keys=ON` | SQLAlchemy, domain enums |
| Services | `quantumbridge.services` | Use cases (CRUD, template instantiation, running and saving assessments, plans, export/import); map rows ↔ domain snapshots; raise typed errors | domain, persistence, Pydantic (exchange schema only) |
| API | `quantumbridge.api` | Routing, request validation (Pydantic), response serialisation, translating service errors to HTTP | services, domain |
| Frontend | `frontend/src` | Presentation and interaction only; all scoring comes from the API | — |

Rule: `domain/` never imports from `persistence/`, `services/` or `api/`. Services never import FastAPI.

## Data model

```
organizations 1─* assets 1─* crypto_usages
organizations 1─* dependencies (source_asset → target_asset: "source depends on target")
organizations 1─* assessments  (snapshot of an AssessmentResult as JSON + engine version)
organizations 1─* migration_plans 1─* migration_plan_items ─* crypto_usages
```

Constraints enforced by SQLite:

- foreign keys with `ON DELETE CASCADE`;
- enum columns stored as strings with CHECK constraints;
- unique organisation names, unique asset names per organisation, unique dependency pairs, unique plan names per
  organisation, unique (plan, usage) items;
- CHECK constraints: no self-dependency, non-empty names, positive key sizes, readiness between 0 and 100.

Rules that need domain knowledge are enforced in the services layer:

- algorithm/purpose/key-size compatibility;
- `migrated` status only for `post_quantum` or `quantum_resistant` configurations;
- dependencies only between assets in the same organisation;
- migration target validity.

## Assessment engine (`domain/assessment.py`)

1. Each usage is classified by `catalog.AlgorithmSpec.classify(key_size)`.
2. Usage exposure = classification exposure × migration-status factor.
3. Asset exposure combines the worst usage (weakest link) with the mean.
4. Asset impact comes from sensitivity and criticality weights.
5. Asset readiness, asset risk score and risk level follow.
6. Organisation readiness is the impact-weighted mean of asset exposure.
7. Migration progress, inventory matrix, findings, and priorities that use the transitive-dependent count from the
   graph.

The result is a tree of dataclasses (`AssessmentResult.to_dict()`). It includes `methodology`, which holds every
weight and formula, and `engine_version`, which must be bumped whenever any rule changes.

## Graph (`domain/graph.py`)

- `build_graph` produces a `networkx.DiGraph` where an edge `u → v` means *u depends on v*.
- Dependents of a node are its NetworkX **ancestors**. Their count is the "blast radius".
- `layered_layout` condenses strongly connected components, assigns layers by longest path from entry points, and
  orders each layer by name and then id. The result is deterministic and handles cycles.
- `summarize` reports cycles, entry points, foundations, isolated nodes and the most depended-on assets.

## Migration (`domain/migration.py`)

- `validate_item` checks that the target exists, supports the usage's purpose, has a valid key size, is classified
  `post_quantum` or `quantum_resistant`, and is not identical to the current configuration.
- `simulate` deep-copies the organisation snapshot, applies the items, re-assesses it, and returns before/after
  results and per-asset deltas. The input is never mutated.
- Persisted plans can be simulated or applied. Applying writes the targets to the inventory and sets the status to
  `migrated`; a plan can be applied only once.

## Export format

`format: "quantumbridge.organization"`, `schema_version: 1`. Assets are referenced by name, and usages by
`(asset name, index)`. This keeps documents portable and free of database ids. Imports are fully validated before
anything is written, and the import is rolled back if any part is invalid.

## Frontend

- `src/api` holds the typed client and response types.
- `src/lib` holds pure helpers (formatting, catalogue filtering, graph pixel layout, download). They are unit-tested
  with Vitest.
- `src/components` holds the views: Dashboard, Inventory, Dependency graph, Migration planning, Assessments & export,
  and the Sidebar.
- The graph view is a dependency-free SVG renderer that uses the backend's layered layout.

## Extension points for upcoming milestones

- **Threat scenarios** would become new domain modules that produce alternative `CLASSIFICATION_EXPOSURE` and
  `STATUS_FACTOR` tables. They should be passed into `assess_organization` rather than replacing the global tables.
- **Risk propagation** would be a graph pass after `assess_asset`, kept as a separate, versioned rule set.
- **Benchmarking** would be an optional adapter package wrapping established libraries, isolated from the domain
  layer.
- **Persistence** would add Alembic once the schema stabilises.
