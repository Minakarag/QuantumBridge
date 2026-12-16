# QuantumBridge roadmap

This file lists **planned** engineering milestones. **None of the items below is implemented** unless it is
explicitly marked as done. The current prototype's capabilities are listed in [README.md](README.md#implemented-vs-planned).

Guiding constraints for all milestones:

- Synthetic data only. No scanning of external networks and no attacks.
- Deterministic and reproducible by default (explicit seeds, versioned rule sets).
- No custom cryptographic primitives. Benchmarking must use established, maintained libraries.
- Illustrative results must stay clearly labelled as such.

## Milestone 0: Prototype foundation ✅ (done)

Templates, cryptographic inventory, purpose-aware classification, dependency graph, rule-based assessment, migration
validation and simulation, SQLite persistence, dashboard, JSON export/import, example datasets, tests.

## Milestone 1: Platform hardening

- Alembic schema migrations to replace `create_all`.
- Browser end-to-end tests (Playwright) in CI, and a CI workflow for backend and frontend tests.
- Linting and formatting (ruff, ESLint/Prettier), and type checking (mypy/pyright).
- Pagination and filtering in the API for large inventories.

## Milestone 2: Advanced dependency-aware risk propagation

- A versioned propagation rule set. For example, an asset that depends on a key-management service using vulnerable
  signatures inherits part of that exposure.
- Different propagation semantics per edge type (authentication, data flow, key supply).
- Attack-path and blast-radius visualisation. Explanations for every propagated contribution.

## Milestone 3: Configurable quantum threat scenarios

- User-defined scenarios that change classification exposure, status factors and the importance of data-confidentiality
  lifetime ("harvest now, decrypt later").
- Scenarios are explicitly hypothetical. There will be no built-in predictions of real-world quantum capability
  timelines.

## Milestone 4: Deterministic simulation engine

- A discrete, seeded, time-stepped simulation of migration programmes under a scenario.
- Explicit simulation state, event log and reproducible outcomes.

## Milestone 5: Migration scheduling and optimisation under budget constraints

- Cost, effort and dependency-ordering models per migration item.
- Optimised schedules (e.g. integer programming or heuristics) that maximise readiness gain per budget period.
- Comparison of alternative strategies.

## Milestone 6: Cryptographic repository inventory scanner

- A local, opt-in scanner for source repositories and configuration files that detects cryptographic API usage and
  algorithm parameters, and produces inventory entries.
- Runs only on paths the user supplies. Performs no network activity.

## Milestone 7: Local PQC benchmarking

- An adapter over established libraries (for example, liboqs bindings or pyca/cryptography where PQC support exists).
- CPU time, memory, latency, key-size, ciphertext-size and signature-size comparisons on the local machine.
- Results are stored with hardware and environment metadata and labelled as local measurements.

## Milestone 8: Hybrid cryptographic migration strategies

- Modelling of hybrid classical + PQC configurations (e.g. X25519+ML-KEM key exchange, dual signatures).
- Migration paths that go through hybrid states, with compatibility constraints.

## Milestone 9: Large-scale synthetic infrastructure generation

- A seeded generator for organisations with thousands of assets, with realistic topologies and parameter
  distributions.
- Performance-aware graph algorithms and storage.

## Milestone 10: Failure simulation and crash recovery

- Simulated component failures during migration, such as rollbacks and partial deployments.
- Durable simulation checkpoints, and recovery of interrupted simulations.

## Milestone 11: Simulation history and reproducible replay

- Persisted simulation runs that record inputs, seeds, rule-set versions and outputs.
- Replay that verifies identical results, and diffs between runs.

## Milestone 12: JSONL dataset generation

- Export of synthetic organisations, assessments and simulation traces as JSONL datasets with documented schemas.

## Milestone 13: Telecommunications and IoT infrastructure templates

- Richer telecom templates (core network functions, signalling, SIM/eSIM provisioning, roaming).
- IoT fleets with long device lifetimes and constrained-device algorithm options.

## Milestone 14: Advanced reporting and performance testing

- Printable and exportable reports (PDF/HTML) with methodology appendices.
- Load and performance tests for the API, the engine and graph operations on large synthetic datasets.
