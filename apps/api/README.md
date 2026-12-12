# Backend API (SWE 2): FastAPI + SQLite + held-funds ledger (port 8000)

> [2026-12-12 13:35] [@david] Milestone M0: scaffold, database, seed from `contracts/fixtures/`, demo login, read routes. Routes follow `contracts/api.md`; plan in `docs/team-plan.md` (tasks A1–A11).

## Run

From the repo root, once:

```sh
python3 -m venv apps/api/.venv
apps/api/.venv/bin/pip install -r apps/api/requirements.txt
```

Then:

```sh
apps/api/run.sh                                                   # http://localhost:8000, reloads on change
PYTHONPATH=.:apps/api apps/api/.venv/bin/python -m hypeup_api.seed --reset   # back to the demo start state
PYTHONPATH=.:apps/api apps/api/.venv/bin/python -m pytest -q apps/api/tests  # tests, no network
```

The database is `hypeup.db` at the repo root (`DATABASE_URL`); it is created and seeded on first start. Uploaded files go to `uploads/` and are served at `/media/...`. Both are git-ignored.

## Sign in (demo accounts)

`POST /auth/login` with `{"userId": "usr_brand_volt"}` returns `{token, user}`; send `Authorization: Bearer <token>` afterwards. Accounts are in `contracts/fixtures/users.json`: `usr_brand_volt` owns the seeded event, `usr_brand_nordic` owns nothing, `usr_inf_*` are influencers. There are no passwords: this is a demo build.

## Done so far

| Route | Notes |
| --- | --- |
| `GET /health` | `{"ok": true, "service": "api"}` |
| `POST /auth/login`, `GET /me`, `GET /tags` | `/me` adds the influencer profile for influencer accounts |
| `GET /campaigns` (`?mine=true` for a brand), `GET /campaigns/{id}` | Influencers see only `OPEN` events |
| `GET /influencers` (`?tag=&zone=`), `GET /influencers/{id}` | |
| `/media/...` | Static files from `uploads/` |

Errors use `{"error": {"code", "message", "details"?}}`. Money is stored in integer cents and returned as EUR numbers; dates are ISO 8601 UTC.

## Settings

Read from the environment or the repo-root `.env`: `DATABASE_URL`, `AI_WORKER_URL`, `PLATFORM_FEE_PCT`, `METRICS_RECHECK_MAX_DAYS`, `METRICS_RECHECK_INTERVAL_HOURS`, and optionally `API_TOKEN_SECRET` (signs demo tokens), `API_CORS_ORIGINS` (default `http://localhost:3000`), `API_PORT` (default 8000). The api never needs the Gemini, Deepgram or Apify keys except Apify for the views re-check, which is not built yet.
