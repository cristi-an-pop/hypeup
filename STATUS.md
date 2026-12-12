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
| @Cristian Andrei Pop | SWE 3 — AI Auditor & Clip Studio | `main` | [2026-12-12 13:47] [@Cristian Andrei Pop] Agent A complete (M0/M1/M3: `/health`, `/audit`, `/suggest-tags`, deterministic rules, Deepgram + Gemini adapters); awaiting Agent B (`pipelines/{clips,reframe,render}.py`) | 2026-12-12 13:47 |
| @david | SWE 2 — Backend API | `main` | [2026-12-12 13:54] [@david] M3 done: views re-check (cached numbers, deadline, fraud floor), root README; 46 api tests pass. All backend tasks for tonight are in (A1–A11 except the Apify scraper). Next: help the web and worker lanes connect to the api | 2026-12-12 13:54 |

## Blocked / Needs Sync
| Git User | Blocker | Needs From | Updated |
| :--- | :--- | :--- | :--- |
| @david | [2026-12-12 12:53] [@david] Contracts changed a lot since 10:37 (rule results, Decimal money, fee per paid video, `endsAt`, budget top-up, views re-check, 9:16 reframing, 8 reason tags). Not a blocker: read before coding. | Everyone: pull, re-read `contracts/` (incl. `api.md`, `README.md`) and `DECISIONS.md` | 2026-12-12 12:53 |

## Done
| Git User | Lane | Summary | Commit / Tag | Completed |
| :--- | :--- | :--- | :--- | :--- |
| @Cristian Andrei Pop | Setup | Added `AGENTS.md`, `STATUS.md`, `DECISIONS.md`, `contracts/`, and attribution hook | bootstrap | 2026-12-12 10:23 |
| @Cristian Andrei Pop | Docs / Pillar I | Audited Pillar I docs, cut deprecated/unverified claims, and aligned repo configs | working-tree | 2026-12-12 10:37 |
| @dorianpop1512@gmail.com | P1 demo | [2026-12-12 10:54] [@dorianpop1512@gmail.com] Paused by request. Saved the [rehearsal handoff](docs/pillar-1/STATUS.md) and generated fallback media. Coca-Cola footage validation is pending. | feat/pillar-1-demo-audit | 2026-12-12 10:54 |
| @david | Docs / Pillars II–III + contracts | [2026-12-12 12:53] [@david] P2 and P3 requirements and research folders; held-funds ledger (fee per paid video, top-up, end date); contracts reworked with validators and API routes (`contracts/api.md`); P1 reframing restored as priority; attribution script fixed | `95e7576`…`f5b5725` | 2026-12-12 12:53 |
| @dorianpop1512@gmail.com | Live capture tests | [2026-12-12 13:06] [@dorianpop1512@gmail.com] TikTok Live capture works on one live; Instagram Live unproven. See [results](scripts/live-capture/README.md) | `feat/live-capture-tests` | 2026-12-12 13:06 |
| @Cristian Andrei Pop | SWE 3 — AI Worker (Agent A) | [2026-12-12 13:47] [@Cristian Andrei Pop] Built `services/ai-worker` (port 8001): `config.py`, `main.py`, `pipelines/audit.py`, `pipelines/suggest_tags.py`, `adapters/deepgram_adapter.py`, `adapters/gemini_adapter.py`, `tests/test_worker.py` (7/7 passed); verified `/audit` on `uploads/demo/festival-fixture.mp4` (`MOCK_AI=true` & `MOCK_AI=false`, `$0.012655`, `7642ms`) | working-tree | 2026-12-12 13:47 |
