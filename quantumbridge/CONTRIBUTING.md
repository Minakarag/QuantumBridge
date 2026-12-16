# Contributing to QuantumBridge

Thank you for helping. QuantumBridge is an early prototype, so clarity and correctness matter more than feature count.

## Ground rules

- **Synthetic data only.** Do not add real organisation names, personal data, credentials, proprietary
  configurations or scanning/attack functionality.
- **No custom cryptography.** Never implement cryptographic primitives. Future benchmarking must call established
  libraries.
- **No AI/ML integrations.** This project is deliberately a deterministic, rule-based system.
- **Be honest about results.** Scores are illustrative. Do not add wording that presents them as validated
  measurements or predictions.
- **Planned vs. implemented.** Update `README.md` and `ROADMAP.md` when a milestone (or part of one) lands.

## Development setup

```bash
make install
make backend    # terminal 1
make frontend   # terminal 2
```

## Before opening a pull request

```bash
make test       # pytest + tsc + vitest
```

- Add or update tests for every behavioural change. Pure domain logic should be tested without the database or API.
- Keep the layering described in [ARCHITECTURE.md](ARCHITECTURE.md): `domain/` must not import persistence, services
  or FastAPI.
- If you change any scoring rule or weight, bump `ENGINE_VERSION` in `backend/quantumbridge/domain/assessment.py` and
  explain the change in the pull request.
- If you change templates or the export format, regenerate the examples (`make examples`) and commit them. Bump
  `SCHEMA_VERSION` for incompatible format changes.
- Use stable dependency versions. Commit changes to `backend/uv.lock` and `frontend/package-lock.json` together with
  the manifest changes.

## Commit style

Short imperative subject line (≤ 72 characters), then a body explaining *why*.
