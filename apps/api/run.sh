#!/usr/bin/env bash
# Start the api on port 8000 from the repo root, so `contracts` and `uploads/` resolve.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY="apps/api/.venv/bin/python"; [ -x "$PY" ] || PY=python3
PYTHONPATH=".:apps/api" exec "$PY" -m uvicorn --factory hypeup_api.main:create_app --port "${API_PORT:-8000}" --reload --reload-dir apps/api --reload-dir contracts "$@"
