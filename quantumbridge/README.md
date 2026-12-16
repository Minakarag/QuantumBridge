# QuantumBridge

**Local-first post-quantum security readiness and migration simulation, using only synthetic data.**

QuantumBridge is an early-stage engineering prototype. Its long-term aim is to help organisations understand how their
digital infrastructure could be affected by future quantum computing capabilities. It does that by building an
inventory of cryptographic dependencies, showing how they connect, and letting you compare different migration
strategies before committing to any of them.

> **Important.** Every score in QuantumBridge is an *illustrative simulation score* produced by a fixed, transparent,
> rule-based model over **synthetic** data. It is **not** a validated security measurement, and it does **not**
> predict when (or whether) a quantum computer will break any algorithm.

QuantumBridge does not connect to real organisations, scan networks, perform attacks, call AI services or require real
customer data. It uses no machine-learning models and no paid or cloud services.

---

## Contents

- [Implemented vs. planned](#implemented-vs-planned)
- [Features in this prototype](#features-in-this-prototype)
- [Architecture overview](#architecture-overview)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the application](#running-the-application)
- [Testing](#testing)
- [Synthetic example data](#synthetic-example-data)
- [Assessment model](#assessment-model)
- [API overview](#api-overview)
- [Limitations](#limitations)
- [Future development](#future-development)

## Implemented vs. planned

| Area | Status |
|---|---|
| Synthetic organisations from templates (bank, hospital, technology company, telecommunications, empty) | ✅ Implemented |
| Cryptographic inventory with purpose, algorithm, key size, sensitivity, criticality and migration status | ✅ Implemented |
| Purpose-aware quantum classification (Shor-vulnerable vs. Grover-reduced-margin vs. resistant vs. PQC) | ✅ Implemented |
| Dependency graph (NetworkX), deterministic layered layout, interactive SVG view | ✅ Implemented |
| Rule-based, deterministic readiness assessment with explanations | ✅ Implemented |
| Migration planning: target validation, hypothetical before/after simulation, saved plans, apply | ✅ Implemented |
| Local SQLite persistence with constraints (create / read / update / delete) | ✅ Implemented |
| Dashboard | ✅ Implemented |
| JSON export / import, deterministic example datasets | ✅ Implemented |
| Simple dependency awareness (blast-radius count used for *prioritisation only*) | ✅ Implemented |
| Advanced dependency-aware risk propagation | 🗺️ Planned ([ROADMAP.md](ROADMAP.md)) |
| Configurable quantum threat scenarios, deterministic simulation engine, replay | 🗺️ Planned |
| Budget-constrained migration scheduling / optimisation | 🗺️ Planned |
| Repository inventory scanner | 🗺️ Planned |
| PQC benchmarking with established libraries (CPU, memory, latency, sizes) | 🗺️ Planned |
| Hybrid migration strategies, large-scale generation, failure simulation, JSONL datasets, richer telecom/IoT templates, advanced reporting, performance testing | 🗺️ Planned |

Anything not marked ✅ does **not** exist in the code yet.

## Features in this prototype

1. **Synthetic organisation creation.** Create a fictional organisation from a template. The templates contain databases,
   authentication servers, APIs, communication services, backup systems, network gateways, key management and (for
   the hospital) IoT devices. Templates are fixed definitions, so the same template always produces the same
   organisation.
2. **Cryptographic inventory.** Each asset has a data sensitivity and a business criticality, and one or more
   *cryptographic usages*. Each usage records its purpose, algorithm, key size where applicable, migration status and a
   description. The five purposes are public-key encryption, digital signatures, key establishment, symmetric
   encryption and hashing. The catalogue covers RSA, ECDSA, Ed25519, ECDH, X25519, finite-field DH, AES,
   ChaCha20-Poly1305, 3DES, MD5, SHA-1, SHA-256, SHA-384, SHA3-256, ML-KEM-512/768/1024 (FIPS 203),
   ML-DSA-44/65/87 (FIPS 204) and SLH-DSA-SHA2-128s/192s/256s (FIPS 205).
   The algorithms are **not** all treated as equally vulnerable:
   - RSA, DH and elliptic-curve schemes are `quantum_vulnerable` at every key size, because a larger key does not help
     against Shor's algorithm.
   - AES-128 is `reduced_margin` (Grover-style search). AES-192/256, ChaCha20 and SHA-2/SHA-3 are `quantum_resistant`.
   - Configurations that are already weak against classical attacks today (RSA-1024, DH-1024, 3DES, SHA-1, MD5) are
     `classically_deprecated`.
   - ML-KEM, ML-DSA and SLH-DSA are `post_quantum`.
3. **Dependency graph.** Assets and their "depends on" edges are stored and analysed with NetworkX: transitive
   dependents, cycles, entry points, foundations and isolated assets. A deterministic layered layout drives an
   interactive SVG view. Click an asset to see its cryptographic usages, risk classification and its neighbours in
   either direction.
4. **Readiness assessment.** A transparent, deterministic, rule-based engine. Every result includes the rule tables,
   the formulas, a per-usage rationale and a disclaimer.
5. **Migration planning.** Select usages and assign targets. Targets are validated against the usage's purpose: for
   example, ML-DSA cannot be used for key establishment, ML-KEM cannot be used for signatures, a target must be
   `post_quantum` or `quantum_resistant`, and key sizes must be valid for the algorithm. You can:
   - simulate a hypothetical before/after comparison, which never modifies the inventory;
   - save the selection as a plan;
   - apply a plan, which updates the inventory and marks those usages `migrated`.
6. **Local persistence.** Organisations, assets, usages, dependencies, migration plans and saved assessment snapshots
   live in a local SQLite file. CHECK, UNIQUE and foreign-key cascade constraints are enforced by the database.
7. **Dashboard.** Shows overall readiness, the cryptographic inventory by purpose and classification, the dependency
   graph, assets requiring migration (ordered by priority), migration progress, risk distribution, the before/after
   comparison and findings.
8. **Data export.** JSON export of infrastructure configurations, including plans and saved assessments. You can also
   export the current or any saved assessment result, and import an export back in. Four synthetic example datasets
   are included in `examples/`.

## Architecture overview

```
quantumbridge/
├── backend/                      Python 3.11+ · FastAPI · SQLAlchemy 2 · NetworkX · Pytest
│   ├── quantumbridge/
│   │   ├── domain/               PURE logic: no FastAPI/SQLAlchemy imports
│   │   │   ├── enums.py          purposes, classifications, statuses, …
│   │   │   ├── catalog.py        algorithm metadata + classification rules
│   │   │   ├── models.py         dataclass snapshots (Asset, CryptoUsage, …)
│   │   │   ├── assessment.py     rule-based scoring engine
│   │   │   ├── graph.py          NetworkX operations + deterministic layout
│   │   │   ├── migration.py      target validation + before/after simulation
│   │   │   └── templates.py      synthetic infrastructure templates
│   │   ├── persistence/          SQLite engine, ORM tables + constraints
│   │   ├── services/             use cases: inventory, assessments, migrations, export/import
│   │   ├── api/                  FastAPI routes, request schemas, error mapping
│   │   └── main.py               app factory (also serves the built UI if present)
│   ├── scripts/generate_examples.py
│   ├── tests/                    pytest suite
│   ├── pyproject.toml, uv.lock
├── frontend/                     React 19 · TypeScript 5.9 · Vite 8 · Vitest
│   └── src/{api,lib,components}
├── examples/                     deterministic synthetic datasets (export format)
└── README.md, ARCHITECTURE.md, ROADMAP.md, CONTRIBUTING.md, SECURITY.md
```

The assessment, graph and migration logic live entirely in `backend/quantumbridge/domain` and do not depend on the
frontend, the API or the database. See [ARCHITECTURE.md](ARCHITECTURE.md) for details.

## Requirements

- Linux or macOS
- Python **3.11+** (tested with 3.11 and 3.13)
- [uv](https://docs.astral.sh/uv/) **0.5+** for Python dependency management (it installs from `backend/uv.lock`)
- Node.js **22.12+** and npm (installs from `frontend/package-lock.json`)

No API keys, external databases, cloud services or paid services are needed.

## Installation

```bash
make install          # = (cd backend && uv sync) + (cd frontend && npm ci)
```

Without `make`:

```bash
cd backend  && uv sync
cd frontend && npm ci
```

If you prefer pip, `uv export --format requirements-txt > requirements.txt` produces a pinned requirements file from
the lockfile.

## Running the application

**Development (two terminals, hot reload):**

```bash
make backend     # API on http://127.0.0.1:8000 (OpenAPI docs at /docs)
make frontend    # UI  on http://localhost:5173 (proxies /api to :8000)
```

**Single process (production-style build):**

```bash
make serve       # builds the UI, then serves UI + API on http://127.0.0.1:8000
```

Then create an organisation from a template in the sidebar, or import a file from `examples/`.

Configuration (environment variables, all optional):

| Variable | Default | Purpose |
|---|---|---|
| `QUANTUMBRIDGE_DATABASE_URL` | `sqlite:///backend/data/quantumbridge.db` | SQLite location |
| `QUANTUMBRIDGE_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed dev origins |
| `QUANTUMBRIDGE_API_URL` | `http://127.0.0.1:8000` | Vite dev-proxy target |

The database file is created automatically and is git-ignored. Delete it to reset.

## Testing

```bash
make test            # backend + frontend
make test-backend    # cd backend && uv run pytest
make test-frontend   # tsc type-check + vitest
```

The backend suite covers:

- the catalogue and classification rules;
- the assessment engine (formulas, weighting, thresholds, determinism, findings, progress);
- graph operations (dependents, layout, cycles, edge validation);
- migration validation and simulation;
- templates;
- persistence (DB constraints, cascades, file persistence across instances, export/import round trip);
- API behaviour (CRUD, 404/409/422 handling, migration flow, example dataset import, UI serving).

The frontend tests cover the formatting and graph-layout helpers. There are no automated browser end-to-end tests in
the repository yet (see the roadmap).

## Synthetic example data

`examples/` contains `example-bank.json`, `example-hospital.json`, `example-tech-company.json` and
`example-telecom.json`. They use the export format, each contains one unapplied example migration plan, and none of
them contains personal, proprietary or company-specific information. To regenerate them:

```bash
make examples        # byte-identical output on every run
```

## Assessment model

All weights are returned by `GET /api/catalog` (field `methodology`) and are shown in the UI under
*Assessments & export*.

| Step | Formula |
|---|---|
| Usage exposure | `classification_exposure × status_factor` |
| Asset exposure | `0.7 × max(usage exposure) + 0.3 × mean(usage exposure)` |
| Asset impact | `0.5 × sensitivity_weight + 0.5 × criticality_weight` |
| Asset readiness | `100 × (1 − asset exposure)` |
| Asset risk score | `100 × asset exposure × asset impact` |
| Overall readiness | `100 × (1 − Σ impact·exposure / Σ impact)` over assets that have usages |
| Migration priority | `risk × (1 + 0.05 × min(transitive dependents, 10))` |

Classification exposure: post-quantum 0.0, quantum-resistant 0.05, reduced margin 0.35, quantum-vulnerable 1.0,
classically deprecated 1.0. Status factor: in progress 0.6, planned 0.9, others 1.0. Risk levels: critical ≥ 75,
high ≥ 50, medium ≥ 25, low > 0. These numbers are design choices made for illustration and have not been calibrated
against real-world data.

## API overview

Interactive documentation is served at `http://127.0.0.1:8000/docs`. Main routes, all under `/api`:

- `GET /health`, `GET /catalog`, `GET /templates`
- `GET|POST /organizations`, `GET|PATCH|DELETE /organizations/{id}`
- `POST /organizations/{id}/assets`, `GET|PATCH|DELETE /assets/{id}`
- `POST /assets/{id}/usages`, `PATCH|DELETE /usages/{id}`, `GET /usages/{id}/targets`
- `POST /organizations/{id}/dependencies`, `DELETE /dependencies/{id}`
- `GET /organizations/{id}/graph`, `GET /organizations/{id}/assessment`
- `GET|POST /organizations/{id}/assessments`, `GET|DELETE /assessments/{id}`
- `POST /organizations/{id}/migration/validate`, `POST /organizations/{id}/migration/simulate`
- `GET|POST /organizations/{id}/migration-plans`, `GET|DELETE /migration-plans/{id}`,
  `POST /migration-plans/{id}/simulate`, `POST /migration-plans/{id}/apply`
- `GET /organizations/{id}/export`, `POST /organizations/import?name=…`

Errors use one shape, `{"error": {"type", "message", "details"}}`, with status 404, 409 or 422. Request-schema
validation failures use FastAPI's standard 422 response.

## Limitations

- **Illustrative only.** The scoring model is a simple, hand-designed rule set. It does not model attacker
  capabilities, timelines, the lifetime of data confidentiality ("harvest now, decrypt later"), protocol details or
  implementation quality.
- **Classification is per algorithm and key size only.** Modes (e.g. AES-GCM vs. CBC), hybrid key exchange and
  protocol context are not modelled. ML-KEM used for "public-key encryption" is assumed to mean a KEM/DEM
  construction.
- **Dependency awareness is minimal.** The transitive-dependent count affects prioritisation only, not the scores.
  Risk propagation is a roadmap item.
- **No cryptography is executed.** There is no benchmarking yet, and custom primitives will never be implemented.
- **Schema migrations.** Tables are created with `create_all`; there is no Alembic history yet. A schema change in a
  future version may require deleting the local database or exporting and re-importing.
- **Single user, local only.** There is no authentication, and the server is intended for `127.0.0.1`. See
  [SECURITY.md](SECURITY.md).
- Saved assessments store the result JSON as it was computed. If the engine version changes, older snapshots are not
  recomputed.

## Future development

The planned milestones are listed in [ROADMAP.md](ROADMAP.md): advanced dependency-aware risk propagation,
configurable threat scenarios, a deterministic simulation engine, budget-constrained scheduling, a repository scanner,
PQC benchmarking with established libraries, hybrid strategies, large-scale synthetic generation, failure simulation
and crash recovery, simulation history and replay, JSONL dataset generation, telecom/IoT templates, and advanced
reporting and performance testing.

## License

No license has been chosen yet. Until one is added, all rights are reserved by the authors.
