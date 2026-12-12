#!/usr/bin/env bash
# Start HYPEUP locally: api (8000), ai-worker (8001) and web (3000), whichever exist. Ctrl-C stops all of them.
#
#   scripts/dev.sh            start
#   scripts/dev.sh --reset    restore the demo start state first (database re-seeded from contracts/fixtures)
#
# Demo media: unzips docs/pillar-1/stage-rehearsal.zip into uploads/demo/ the first time.
# Keys stay in the repo-root .env. With MOCK_AI=true the worker makes no paid calls.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

if [ ! -d uploads/demo ] && [ -f docs/pillar-1/stage-rehearsal.zip ]; then
  mkdir -p uploads/demo && unzip -q -o -j docs/pillar-1/stage-rehearsal.zip -d uploads/demo && echo "Demo media in uploads/demo/"
fi

API_PY=apps/api/.venv/bin/python
if [ ! -x "$API_PY" ]; then
  echo "api: first run, installing its packages into apps/api/.venv"
  python3 -m venv apps/api/.venv && "$API_PY" -m pip install -q -r apps/api/requirements.txt
fi
if [ "${1:-}" = "--reset" ]; then
  PYTHONPATH=.:apps/api "$API_PY" -m hypeup_api.seed --reset
fi

pids=()
trap 'kill "${pids[@]}" 2>/dev/null; wait 2>/dev/null' EXIT INT TERM

apps/api/run.sh & pids+=($!)
echo "api      http://localhost:8000"

WORKER_PY=services/ai-worker/.venv/bin/python
if [ -x services/ai-worker/run.sh ]; then
  services/ai-worker/run.sh & pids+=($!)
  echo "worker   http://localhost:8001"
elif [ -f services/ai-worker/main.py ] && [ -x "$WORKER_PY" ]; then
  (cd services/ai-worker && exec .venv/bin/python -m uvicorn main:app --port 8001) & pids+=($!)
  echo "worker   http://localhost:8001 (MOCK_AI from .env; true = no paid calls)"
else
  echo "worker   not started. Set it up once:"
  echo "         python3 -m venv services/ai-worker/.venv && services/ai-worker/.venv/bin/pip install -r services/ai-worker/requirements.txt"
  echo "         Until then the api uses its offline check and cached demo clips."
fi

if [ -f apps/web/package.json ]; then
  (cd apps/web && npm run dev) & pids+=($!)
  echo "web      http://localhost:3000"
else
  echo "web      not started (no apps/web/package.json yet)"
fi

wait
