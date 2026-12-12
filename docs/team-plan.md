# Team plan: from tonight's draft demo to tomorrow's final

> [2026-12-12 13:10] [@david] Per-lane plan. Lanes: web = Dorian, api = David, ai-worker = Cristian. Two deadlines: the **draft demo tonight (20:00–22:00)** and the **final presentation tomorrow**. Includes what Dorian has already built (live capture, live call-to-action clipping, Pillar I research). Each agent reads this, `contracts/` and `DECISIONS.md` before coding.
> [2026-12-12 13:26] [@david] Dorian closed both pull requests without merging (13:25); the live-clip code and the field guide are only on his fork until the live track starts.

Every lane can work alone from the start because each one has a stand-in for the others:
- **web** runs on fixtures (`NEXT_PUBLIC_USE_MOCK=true`) until the api is up;
- **api** runs on its own seed data and a built-in mock audit when the ai-worker is not reachable;
- **ai-worker** runs with `MOCK_AI=true` until the real models are wired in.

The contracts (`contracts/types.ts`, `contracts/schemas.py`, `contracts/api.md`) are the meeting point. Changing one is said out loud at the table first, then logged in `DECISIONS.md`.

## Two deadlines

| | Draft demo, tonight 20:00–22:00 | Final presentation, tomorrow (time to confirm with the organizers) |
| --- | --- | --- |
| Goal | The core loop works on stage, online and offline. | A polished pitch with a reliable demo and one "wow" moment. |
| Must show | Demo story steps 1–6 below. | Steps 1–6, smoother, with real AI; step 7 (live clip) if it passed its test. |
| Also needed | Nothing else. | Slides, a demo script, a backup screen recording, a README to run the project. |
| Rule | Feature freeze 19:00. | Feature freeze 3 h before the slot; only fixes after it. |

## Demo story

1. **Brand** signs in, creates an event: logo, title, description, end date, 3 videos × €100, rules. Tags are suggested. The page shows "€300 held for payouts".
2. Brand sees suggested influencers and sends a blind offer. An offer above the free budget shows the "budget used up" warning with **Top up**.
3. **Influencer** signs in, accepts the offer, uploads an `.mp4` with a caption.
4. The audit runs live: the scorecard fills in rule by rule (logo boxes on frames, transcript, hashtags, disclosure).
5. Verified → held amount drops €300 → €200, influencer wallet +€90, `RELEASE €90` and `FEE €10` appear in the transactions table.
6. **Pillar I:** brand uploads event footage, picks Highlights or Sponsor, gets 3 vertical 9:16 clips with reason tags and an editable hook.
7. **Optional, live (Dorian's pilot):** a team member goes LIVE on their own TikTok, says "Intră pe linkul din bio pentru hackathonul Hackstage!", and the clip appears in HypeUp seconds later. Tonight only if the web screens are done by 18:00; for the final only if the live test (L3) passed.

Steps 1–6 must also work with no internet (`MOCK_AI=true`, cached media). Step 7 needs internet and is skipped if anything fails.

## What we already have from Dorian

| Work | Where | State | Used for |
| --- | --- | --- | --- |
| Stage rehearsal media: festival video, 3 highlight clips, hook edit, sponsor crop, made-up "VOLT" logo | `docs/pillar-1/stage-rehearsal.zip` (on `main`) | Ready | Offline fallback for step 6; safe demo brand (we own it) |
| Pillar I research: concert signals, sponsor crop experiment (centered crop loses the logo) | `docs/pillar-1/` (on `main`) | Ready | Reason tags and the logo-aware 9:16 crop (C4) |
| Live call-to-action clipping: a creator-controlled second camera/mic → Deepgram Romanian → 7–15 s clip on a local review page; synthetic voice rehearsal without keys; 21 tests pass | Dorian's fork, branch `feat/worker-account-live-pilot` (closed PR #2, **not on `main`**); target folder `services/ai-worker/account_pilot/` | Works on synthetic replay; **not yet tried on a real phone LIVE** | Step 7 |
| Live field guide: venue live pipeline, Cloudflare vs Mux costs, a 90-minute show budget, reconnect rehearsal (190/190 frames kept) | Dorian's fork, branch `feat/docs-pillar-1-field-guide` (closed PR #1, **not on `main`**) | Research, post-hackathon | Roadmap and cost slides |
| Live capture tests: TikTok Live captured from its public link (60 s, 720p, with sound); Instagram Live unproven | `scripts/live-capture/` (on `main`) | First result on one live | Feasibility evidence; only on our own or consenting lives |
| First model measurement on a live clip: Deepgram 1.5 s for 12 s of audio; Gemini 2.6 s, about $0.0006, summary mostly right, **logo box wrong, 0–100 highlight score unusable** | `scripts/live-capture/README.md` | Finding | Ask for `reasonTag` values, not scores; check logos on single frames with the sponsor's logo as reference (C6) |

**TikTok rules.** Recording a public TikTok Live with yt-dlp is not allowed by TikTok's terms. Use it only on our own or consenting lives, and present the creator-controlled second camera (PR #2) as how the product gets live footage. Official live access needs TikTok's approval and is post-hackathon.

## Timeline

| When | Milestone | Done when |
| --- | --- | --- |
| 14:00 | **M0 Skeletons** | All three services start on 3000 / 8000 / 8001; `GET /health` answers; fixtures committed. |
| 15:30 | **M1 Pillar II loop (mock)** | Steps 1, 3, 4, 5 work end to end with the mock audit. |
| 17:30 | **M2 Marketplace + clips** | Steps 2 and 6 work: suggestions, offers, budget warning, top-up; clips cut and reframed with FFmpeg. |
| 18:45 | **M3 Real AI** | Real audit and clip ranking behind `MOCK_AI=false`, falling back to mock on any error. |
| 19:00 | Feature freeze | Only fixes after this. |
| 19:00–19:45 | Rehearsal | Steps 1–6 twice: once online, once with `MOCK_AI=true` and Wi-Fi off. |
| **20:00–22:00** | **Draft demo** | Write down every question and piece of feedback from the jury and other teams. |
| Right after the demo | Triage (20 min, all three) | Feedback sorted into "fix for the final", "say it in the pitch", "roadmap". Each lane picks at most 3 fixes. Agree when to stop for the night. |
| Tomorrow morning | Build window | Fixes from triage; live track L3–L5; Pro "popular clips" list if time remains. |
| Final − 3 h | Feature freeze | Record the backup demo video; README complete. |
| Final − 3 h → − 1 h | Rehearse the pitch 3 times | Online run, offline run, run with step 7 (or without it if L3 failed). Time it. |
| Final − 30 min | Set up | Laptop charged, `.env` present, services started, demo data reset, backup video open in a tab. |

Each lane posts a one-line update in `STATUS.md` at every milestone.

## Shared setup (first 30 minutes)

| Item | Owner | Notes |
| --- | --- | --- |
| `contracts/fixtures/*.json`: users, events, influencers, offers, submissions, ledger, clips | David | Valid against `schemas.py`. The api seeds from them; the web mock reads them. Start from `mock-audit.json`. |
| Python import of contracts | David, Cristian | Run services from the repo root with `PYTHONPATH=.` and `from contracts.schemas import ...`. Each service has its own `requirements.txt`. |
| TypeScript import of contracts | Dorian | Path alias `@contracts/*` → `../../contracts/*`; Next.js needs `experimental.externalDir: true` because `TAGS` and `RULE_KEYS` are runtime values. |
| Shared media folder | David, Cristian | `uploads/` at the repo root (git-ignored). The api saves uploads there and serves them at `/media/...`; the worker reads from and writes clips into it. |
| Keys | everyone | Local `.env` at the repo root, copied from `.env.example`. Never committed. |
| Demo media | Cristian | Unzip `docs/pillar-1/stage-rehearsal.zip` into `uploads/demo/`. |
| Demo brand | all | Default: the made-up "VOLT" logo on `festival-fixture.mp4`, which we own. Fixtures and the Pillar II mock use the same brand. |

## SWE 1, web (`apps/web`, port 3000): Dorian

Stack: Next.js + Tailwind + shadcn/ui. One api client module with two implementations: real (`NEXT_PUBLIC_API_URL`) and mock (fixtures, `NEXT_PUBLIC_USE_MOCK=true`), so screens never care which one runs.

| # | Work | Milestone | Done when |
| --- | --- | --- | --- |
| W1 | Scaffold, contracts alias, api client (real + mock), role switcher login (`POST /auth/login` with seeded users) | M0 | Signing in as the brand or the influencer works on fixtures. |
| W2 | Brand: create event form (logo, title, description, website, target audience optional, tags with suggestions, videos, price per video, end date, rules with defaults) | M1 | Submits to `POST /campaigns`; shows the created event. |
| W3 | Brand: event page with "€X held for payouts" bar, submissions list, transactions table (`GET /campaigns/{id}/ledger`) | M1 | Numbers change after a payout without a reload (poll). |
| W4 | Influencer: events list, submit video form (file, platform, caption, post URL optional, offer optional), scorecard screen polling `GET /submissions/{id}` | M1 | Shows each rule with PASSED / FAILED / SKIPPED / WAITING / ERROR, logo boxes on frames, payout split. |
| W5 | Influencer: wallet (balance + `RELEASE` rows) | M1 | +€90 appears after the verified video. |
| W6 | Brand: suggested influencers, send offer; influencer: offers inbox accept/decline | M2 | `BUDGET_EXHAUSTED` shows "€X left, this needs €Y" with **Top up** (`POST /campaigns/{id}/top-up`). |
| W7 | Brand: footage upload, Highlights / Sponsor choice, 3 clip cards playing 9:16, reason tag, editable hook (`PATCH /clips/{id}`) | M2 | Plays the returned `clipUrl`s. |
| W8 | Status badges: `AWAITING_METRICS` with deadline and **Re-check views**, `AWAITING_BUDGET`, `NEEDS_REVIEW` | M3 | Each state has a readable label. |
| W9 | Polish for the stage: loading states, empty states, big numbers | 19:00 | Rehearsal runs without dead ends. |
| W10 | "Live" tab linking to the live review page (L4) | tomorrow | Opens next to the event when step 7 is shown. |

Out of scope: real OAuth, timeline editor.

## SWE 2, api (`apps/api`, port 8000): David

Stack: FastAPI + SQLite (`DATABASE_URL`), pydantic models from `contracts/schemas.py`, money as `Decimal`. Simple bearer token holding the user id.

| # | Work | Milestone | Done when |
| --- | --- | --- | --- |
| A1 | Fixtures (see shared setup), scaffold, DB tables, seed on start, `/health`, `/auth/login`, `/me`, `/tags`, `/media` static files, CORS for 3000 | M0 | Web can sign in against the real api. |
| A2 | Events: `POST /campaigns` (logo upload, `LOCK`), list, get, `PATCH`, `close` (auto at `endsAt`) | M1 | Event saved with budget, `escrowRemainingEur`, `committedEur`, `endsAt`. |
| A3 | Submissions: upload to `uploads/`, background job calls ai-worker `POST /audit`; built-in mock scorecard if the worker is down | M1 | `GET /submissions/{id}` goes `PENDING → AUDITING → VERIFIED`. |
| A4 | Ledger transaction on `VERIFIED`: price, per-influencer limit, conditional update, `RELEASE` + `FEE`, wallet, `payoutStatus`; unique index on `RELEASE.submissionId` | M1 | Same result twice never pays twice; `AWAITING_BUDGET` when budget is used up. |
| A5 | Ledger routes for the brand and the influencer | M1 | Web shows the transactions table and wallet. |
| A6 | Influencers, `suggested-influencers` (shared tags, city, engagement), `POST /suggestions/tags` (ai-worker with keyword fallback) | M2 | Brand sees ranked influencers with reasons. |
| A7 | Offers: send (budget check, `committedEur`, `409 BUDGET_EXHAUSTED` with `freeEur` / `neededEur`), accept, decline; top-up pays `AWAITING_BUDGET` oldest first | M2 | Budget warning and top-up work in the demo. |
| A8 | Footage and clips: upload footage, call ai-worker `/clips`, store `EventClip`s, `PATCH /clips/{id}` → `/render-clip` | M2 | Web plays clips from `/media`. |
| A9 | Views re-check: `AWAITING_METRICS` with `metricsDeadline`, `POST /submissions/{id}/recheck-metrics` using cached metrics (Apify only if time remains) | M3 | Demo button moves a waiting video to verified. |
| A10 | Root dev script that starts all three services; demo data reset command | M2 | One command for the rehearsal; one command to reset before going on stage. |
| A11 | README: what HYPEUP is, how to run it, mock mode, keys | tomorrow, before freeze | A judge can run it from the README. |

Out of scope: real payments (Stripe test mode only if 20 minutes remain).

## SWE 3, ai-worker (`services/ai-worker`, port 8001): Cristian

Stack: FastAPI, FFmpeg/ffprobe, Gemini (`GEMINI_MODEL` from `.env`) and Deepgram behind small adapters, so a provider can be swapped. Returns contract types only; never touches the database or money. Dorian's `account_pilot/` will be a separate subfolder once he commits it (L1); its FFmpeg and Deepgram helpers (`media.py`, `speech.py`) can be reused.

| # | Work | Milestone | Done when |
| --- | --- | --- | --- |
| C1 | Scaffold, `/health`, `MOCK_AI=true` versions of `/audit` (scorecard shaped like `mock-audit.json`, payout fields 0), `/clips` (the rehearsal clips), `/suggest-tags` (keyword match on `TAGS`) | M0 | The api gets valid contract objects from every route. |
| C2 | Audit, code-only rules: duration (ffprobe), hashtags, disclosure and brand mentions in the caption, metrics rule from given `PostMetrics` (`SKIPPED` without a post, `WAITING` below `minViews`) | M1 | Rules 1.1, 1.4 (caption part), 1.6, 1.8, 1.9 real. |
| C3 | Clips: candidate windows from loudness (`ebur128`) and scene changes (`scdet`), cut 3 non-overlapping 7–15 s clips | M2 | Clips from `festival-fixture.mp4` play. |
| C4 | **9:16 reframe (priority):** one static crop per clip: subject, logo-aware in Sponsor mode, fit with blur, center fallback; logo re-check on the export | M2 | Every clip is vertical; Sponsor clips keep the logo. |
| C5 | Hook: suggested `hookText`, burned in with `drawtext`; `/render-clip` for edits | M2 | Edited hook re-renders. |
| C6 | Audit with models: Deepgram transcript (phrase, mentions, music-only fallback); Gemini on **single sampled frames with the sponsor's logo image as reference** (logo boxes `box2d`, brand safety), sentiment; clip ranking returns `reasonTag` values, **not a score** (Dorian's live test showed both problems); any provider error → that rule `ERROR` | M3 | Real scorecard on a real video; Wi-Fi off still works through the mock. |
| C7 | The four extra reason tags (`ARTIST_SPEECH`, `ARTIST_MOMENT`, `HUMAN_CONNECTION`, `MEME_POTENTIAL`) | tomorrow | Only if C6 is solid. |

Out of scope: live ingest in the core product, custom YOLO training, smoothed crop tracking.

## Live track (step 7): Dorian, only after his web tasks

| # | Work | When | Done when |
| --- | --- | --- | --- |
| L1 | Commit the live-clip code from his fork straight to `main` in `services/ai-worker/account_pilot/` (Cristian agrees; own subfolder) and the field guide into `docs/pillar-1/live/`. No pull request. | before L2 | Both folders on `main`; the 21 tests pass there. |
| L2 | Install the live pilot on the demo laptop; run the no-key synthetic rehearsal | tonight, after W9 | The review page shows the synthetic clip. |
| L3 | **Acceptance test on a real phone LIVE** (our own account, second camera/mic): say the line once, then a near miss ("Nu intra pe linkul din bio"), stay live 30 s more | tomorrow morning | The correct clip plays within 20 s of the line ending; the near miss gives no clip. If not, step 7 is dropped from the final. |
| L4 | Open the live review page next to HypeUp during the pitch (W10). Turning live clips into `EventClip`s in the api is post-hackathon | tomorrow | One click from the event to the live clips. |
| L5 | Measure what we claim: time from line to playable clip, cost per minute (Deepgram about $0.017 per 2 min) | with L3 | Numbers ready for the slides. |

## Final presentation

| Part | What to show | Owner (proposed) | Source |
| --- | --- | --- | --- |
| Problem and idea | Brands pay influencers without proof; events produce hours of footage nobody cuts. | David | Pillar summary |
| Live demo | Demo story 1–6, then 7 if L3 passed. Backup: screen recording. | Dorian drives, Cristian narrates the AI parts | This plan |
| How it works | Three pillars on one slide; AI checks with evidence; money held until a video passes. | Cristian | Requirements docs |
| Business model | Subscription + 10% from each paid video, never from unused budget; compared with Influee, Collabstr, Insense. | David | `docs/pillar-3/marketplace-benchmarks.md`, `docs/pillar-2/escrow-and-payouts.md` |
| Unit costs | Cost per audit, per clip, per live minute, measured where possible. | Cristian, Dorian | Research briefs, L5, `scripts/live-capture/README.md` |
| Roadmap | Real held funds (Stripe Connect), Instagram/TikTok login for verified metrics, official live access, smoothed crop tracking. | David | Pillar docs, Dorian's live field guide |

Deliverables before the final freeze: slides, a one-page demo script with who clicks what, the backup recording, the README. Check the organizers' submission rules (repo link, video, form) as soon as they are known.

## Hand-offs to watch

| From → to | What | When |
| --- | --- | --- |
| David → Dorian | Fixtures, then the real api on 8000 | 13:30, then M1 |
| Cristian → David | Mock `/audit` and `/clips` on 8001 | 14:00 |
| David → Cristian | Exact request bodies the api sends (from `contracts/api.md`); any change said at the table | M0 |
| Cristian → David | Real `/audit`, `/clips` behind `MOCK_AI=false` | M3 |
| Dorian → Cristian | Live-test findings on prompts and logo checks | Now (in C6) |
| Everyone → David | Feedback from the draft demo | 22:00 triage |

## Rules for every agent

- Work only on `main`, only in your own folder, no pull requests or feature branches. Pull before every push; small commits.
- Contract change: say it at the table, update `types.ts` and `schemas.py` together, add a `DECISIONS.md` line.
- Before saying done: your lane builds or typechecks, and mock mode still works.
- Update your own `STATUS.md` row at each milestone.
- Capture live streams only from our own or consenting accounts.

## Decisions still needed from the team

- **Time of the final presentation** and the organizers' submission rules.
- **Demo brand:** confirm "VOLT" on the synthetic festival video (the Pillar II mock still says Red Bull and Pillar I's rehearsal used Coca-Cola artwork and a YouTube video).
- The tag list in `TAGS` is provisional.
- Whether step 7 goes into tonight's draft or is saved for the final.
