# QuantumBridge developer commands (Linux / macOS). Requires uv and Node.js >= 22.12.
.PHONY: install install-backend install-frontend backend frontend test test-backend test-frontend typecheck build serve examples clean

install: install-backend install-frontend

install-backend:
	cd backend && uv sync

install-frontend:
	cd frontend && npm ci

backend:            ## API on http://127.0.0.1:8000 (auto-reload)
	cd backend && uv run uvicorn quantumbridge.main:app --reload --port 8000

frontend:           ## Vite dev server on http://localhost:5173 (proxies /api to :8000)
	cd frontend && npm run dev

test: test-backend test-frontend

test-backend:
	cd backend && uv run pytest

test-frontend:
	cd frontend && npm run typecheck && npm test

build:              ## Production frontend build into frontend/dist
	cd frontend && npm run build

serve: build        ## Single process: API + built UI on http://127.0.0.1:8000
	cd backend && uv run uvicorn quantumbridge.main:app --port 8000

examples:           ## Regenerate deterministic example datasets in examples/
	cd backend && uv run python scripts/generate_examples.py

clean:
	rm -rf frontend/dist backend/.pytest_cache
	find backend -name __pycache__ -type d -prune -exec rm -rf {} +
