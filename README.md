# HYPEUP

> [2026-12-12 13:54] [@david] First README for judges and teammates. Sections marked "in progress" are updated as each part lands.

HYPEUP is a marketplace where brands and event organizers work with influencers, with AI checking the videos. Built at Hackstage 2026 (Bucharest).

| Pillar | What it does |
| --- | --- |
| **I. Event clips** | Upload event footage; AI finds the best 7–15 s moments (crowd peaks, the drop, the sponsor on screen) and exports vertical 9:16 clips with an opening hook. |
| **II. Verification and held funds** | An influencer submits a video for an event. AI checks the brand's rules (logo on screen, phrase said, hashtags, `#ad`, no competitors, views) and shows the evidence. When it passes, the influencer is paid from the money the brand set aside; HYPEUP keeps a fee only on videos that passed. |
| **III. Marketplace** | Brands create events with a budget; HYPEUP suggests tags and matching influencers; brands send offers at their own price. |

Demo data uses a made-up brand (**VOLT**) at a fictional festival (**Sunwave 2026**). No real money moves: payments are recorded in the app's own ledger.

## Run it

Needs Python 3.11+ and, for the web app, Node 20+. FFmpeg is needed by the AI worker.

```sh
cp .env.example .env          # add keys only if you want real AI; leave MOCK_AI=true to run offline
scripts/dev.sh --reset        # starts everything that exists, with the demo data
```

| Part | Folder | Port | State |
| --- | --- | --- | --- |
| Backend API | `apps/api` | 8000 | Working: events, offers, video checks, payouts, clips, suggestions ([README](apps/api/README.md)) |
| AI worker | `services/ai-worker` | 8001 | In progress. Until it runs, the API uses its own offline check and cached demo clips |
| Web app | `apps/web` | 3000 | In progress |

Demo accounts (no passwords): brand `usr_brand_volt`, influencer `usr_inf_andrei`. More in `contracts/fixtures/users.json`.

## How it fits together

- The web app talks only to the API. The API stores everything (SQLite) and moves the money; the AI worker only analyses videos and cuts clips.
- Every part works without internet: the worker has a mock mode (`MOCK_AI=true`) and the API falls back to offline results if the worker is unreachable.
- Shared types and routes: [`contracts/`](contracts/README.md) ([routes](contracts/api.md)).

## Read more

- Requirements: [Pillar I](docs/pillar-1-event-clipping.md) · [Pillar II](docs/pillar-2-verification-escrow.md) · [Pillar III](docs/pillar-3-marketplace.md)
- Research, costs and sources: `docs/pillar-1/`, `docs/pillar-2/`, `docs/pillar-3/`
- Team plan: [docs/team-plan.md](docs/team-plan.md) · decisions: [DECISIONS.md](DECISIONS.md) · live status: [STATUS.md](STATUS.md)
