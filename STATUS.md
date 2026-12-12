# HYPEUP — Live Build Status

> **RULE FOR ALL HUMANS & AI AGENTS:**
> Resolve identity via `git config user.name` before editing.
> Format every row as: `| @<git_user> | Lane | Branch | Task | Updated (HH:MM) |`
> Never overwrite another user's row.

## Team Lanes
| Git User | Lane | Folder | Local Port |
| :--- | :--- | :--- | :--- |
| @Dorian-Dumitru Pop | SWE 1 — Frontend & Demo UX | `apps/web/` | `3000` |
| @david | SWE 2 — Backend, Escrow & Scraping | `apps/api/` | `8000` |
| @Cristian Andrei Pop | SWE 3 — AI Auditor & Clip Studio | `services/ai-worker/` | `8001` |

> [2026-12-12 12:59] [@david] Lanes assigned by the team: web = Dorian, api = David, ai-worker = Cristian. Work only in your lane's folder; `contracts/` changes are agreed at the table.

## In Progress
| Git User | Lane | Branch | Task | Updated |
| :--- | :--- | :--- | :--- | :--- |
| @Cristian Andrei Pop | SWE 3 — AI Auditor & Clip Studio | `main` | [2026-12-12 14:00] [@Cristian Andrei Pop] M0–M3 complete (Agent A audit + Agent B Pillar I clips, 9:16 reframe, hook render); ready for integration & rehearsal | 2026-12-12 14:00 |
| @david | SWE 2 — Backend API | `main` | [2026-12-12 13:59] [@david] M0–M3 done; checked against Cristian's worker: api now sends handle + logo to `/audit` and decides the views rule itself; 47 api tests pass. Next: support web integration | 2026-12-12 13:59 |

## Blocked / Needs Sync
| Git User | Blocker | Needs From | Updated |
| :--- | :--- | :--- | :--- |
| @david | [2026-12-12 13:59] [@david] Integration check (worker in mock mode, keys blanked): `/clips` and `/render-clip` work with the api. `/audit` crashes (500) when FFmpeg is not installed: `_extract_frame` (pipelines/audit.py:122) raises `FileNotFoundError` even with `MOCK_AI=true`; the api falls back to its offline check meanwhile. Web: nothing on `main` yet; the api, fixtures and `contracts/api.md` are ready to connect. | Cristian: make mock mode work without FFmpeg (or catch the error per rule), add `services/ai-worker/run.sh`. Dorian: start `apps/web` against `http://localhost:8000` or the fixtures. | 2026-12-12 13:59 |

## Done
| Git User | Lane | Summary | Commit / Tag | Completed |
| :--- | :--- | :--- | :--- | :--- |
| @Cristian Andrei Pop | Setup | Added `AGENTS.md`, `STATUS.md`, `DECISIONS.md`, `contracts/`, and attribution hook | bootstrap | 2026-12-12 10:23 |
| @Cristian Andrei Pop | Docs / Pillar I | Audited Pillar I docs, cut deprecated/unverified claims, and aligned repo configs | working-tree | 2026-12-12 10:37 |
| @dorianpop1512@gmail.com | P1 demo | [2026-12-12 10:54] [@dorianpop1512@gmail.com] Paused by request. Saved the [rehearsal handoff](docs/pillar-1/STATUS.md) and generated fallback media. Coca-Cola footage validation is pending. | feat/pillar-1-demo-audit | 2026-12-12 10:54 |
| @david | Docs / Pillars II–III + contracts | [2026-12-12 12:53] [@david] P2 and P3 requirements and research folders; held-funds ledger (fee per paid video, top-up, end date); contracts reworked with validators and API routes (`contracts/api.md`); P1 reframing restored as priority; attribution script fixed | `95e7576`…`f5b5725` | 2026-12-12 12:53 |
| @dorianpop1512@gmail.com | Live capture tests | [2026-12-12 13:06] [@dorianpop1512@gmail.com] TikTok Live capture works on one live; Instagram Live unproven. See [results](scripts/live-capture/README.md) | `feat/live-capture-tests` | 2026-12-12 13:06 |
| @Cristian Andrei Pop | SWE 3 — AI Worker (Agent A) | [2026-12-12 13:47] [@Cristian Andrei Pop] Built `services/ai-worker` (port 8001): `config.py`, `main.py`, `pipelines/audit.py`, `pipelines/suggest_tags.py`, `adapters/deepgram_adapter.py`, `adapters/gemini_adapter.py`, `tests/test_worker.py` (7/7 passed); verified `/audit` on `uploads/demo/festival-fixture.mp4` (`MOCK_AI=true` & `MOCK_AI=false`, `$0.012655`, `7642ms`) | working-tree | 2026-12-12 13:47 |
| @Cristian Andrei Pop | SWE 3 — AI Worker (Agent B / Pillar I) | [2026-12-12 14:00] [@Cristian Andrei Pop] Built `pipelines/clips.py`, `pipelines/reframe.py`, `pipelines/render.py`, `assets/font.ttf`, `tests/test_clips.py` (10/10 pytest passed); verified `MOCK_AI=false` `/clips` (`HIGHLIGHTS` 2987ms & `SPONSOR` 6022ms with `LOGO_AWARE_CROP` + export logo re-check) & `/render-clip` Romanian hook on `uploads/demo/festival-fixture.mp4` (all 720x1280, 10.0s, H.264/AAC) | working-tree | 2026-12-12 14:00 |
