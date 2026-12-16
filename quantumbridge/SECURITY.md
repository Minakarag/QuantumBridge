# Security policy

## Scope and intended use

QuantumBridge is a **local, single-user simulation tool** that works on **synthetic** data. It:

- does not scan networks, probe systems or perform attacks;
- does not execute or implement cryptographic primitives;
- does not need or store credentials, API keys or real customer data;
- makes no outbound network requests at runtime.

Its readiness scores are illustrative and must not be used as evidence of the security of real systems.

## Deployment guidance

- Bind the server to `127.0.0.1` (the default in the provided commands). The API has **no authentication or
  authorisation**, so do not expose it on a shared network or the internet.
- The SQLite database (`backend/data/quantumbridge.db` by default) is unencrypted. Do not enter real or sensitive
  information.
- Import only JSON files you trust. Imports are schema-validated and size-limited only by available memory.
- CORS is restricted to the local Vite dev server by default (`QUANTUMBRIDGE_CORS_ORIGINS`).

## Reporting a vulnerability

Please report suspected vulnerabilities privately to the project maintainers through the repository host's private
vulnerability-reporting feature, once the repository is published. Do not open a public issue. Include steps to
reproduce, the affected version or commit, and the expected impact.

## Dependencies

Dependencies are pinned through `backend/uv.lock` and `frontend/package-lock.json`. Check them periodically with
`npm audit` and a Python vulnerability scanner (e.g. `uvx pip-audit`), and update them deliberately.
