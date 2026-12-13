# HYPEUP — Remaining Gaps to Max Score (HackStage 2026)

> [2026-12-12 20:40] [@davidtripon3@gmail.com] Updated audit at `HEAD` (`565d68a`) against the official HackStage 2026 judging rubric (`https://hackstage.ai/rules`: Art. 5.2, 5.5, 5.6, 6.2, 6.3, 7.7). Reflects all evening upgrades across `apps/web`, `apps/api`, and `services/ai-worker`. Legal-specific gaps remain tracked in [legal-gaps-and-proposed-fixes.md](legal-gaps-and-proposed-fixes.md).

---

## 1. Current Project Snapshot (20:40)

> [2026-12-12 20:40] [@davidtripon3@gmail.com] All three services are running, heavily upgraded, and backed by 119 automated tests.

- **`apps/api` (Port 8000 — SWE 2):** **82 passing tests.** M0–M3 complete + 16 bug fixes + `POST /submissions/{id}/review` + `GET /campaigns/{id}/footage` + `DELETE /campaigns/{id}` + multi-video offers (`videoCount`/`videosPaid`) + offer withdrawal (`POST /offers/{id}/withdraw`) + `EventClip.phrase`.
- **`services/ai-worker` (Port 8001 — SWE 3):** **37 passing tests.** Full live AI (`MOCK_AI=false`) upgraded with:
  - Local **YAMNet** audio event detection (`mediapipe` + `yamnet.tflite` 3.94 MB, zero TensorFlow),
  - **Gemini Watch** + Block-Wise WSC clip fusion with grounded **`EventClip.reason`**,
  - **Dynamic pan-and-scan 9:16 reframing** (`x(t)/y(t)` tracking) + 20fps smooth bbox overlay + export logo re-check,
  - **Deepgram Nova-3 dynamic Romanian keyterm prompting** + word-aligned compound/fuzzy matching (blocks false positives like `"bolt"`/`"revolt"` → `"VOLT"`),
  - Measured costs & speeds: `~$0.01` / `~7.5s` per audit, `$0.007–$0.015` / `~6–11s` per full watch+clip batch, `~160ms` hook burn-in.
- **`apps/web` (Port 3000 — SWE 1):** Redesigned landing page, full Brand & Influencer workflows, rule builder with live logo-size preview, **Brand `Approve / Reject` buttons on `NEEDS_REVIEW`** (with live budget check + inline top-up), **`Fix and resubmit`** for rejected creators, **detected frames sorted first** on `scorecard.tsx`, offer withdrawal, processing video cards, **Organic Creator Discovery preview** (`/brand/discovery`), and **Connect a live** (Highlights, Sponsor, and Romanian phrase `Said "…"` via TikTok link or **Camera test**).
- **Stage Script:** Updated 4-minute pitch speech + 7-question Q&A cheat sheet pushed to [docs/pitch-speech-draft.md](pitch-speech-draft.md).

---

## 2. Official HackStage Rubric vs. Current Estimated Score

> [2026-12-12 20:40] [@davidtripon3@gmail.com] Scale 1–4 per criterion; minimum weighted average 2.50 to qualify for prizes (Art. 7.7).

| Criterion | Weight | Tiebreaker | Prev (15:56) | Now (20:40) | Remaining Gaps Blocking 4.0 / 4.0 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Impact** | **30%** | 1st | ~3.1 / 4 | **~3.5 / 4** | No campaign ROI KPI strip (`brand-event.tsx`); `auditCostUsd` & `latencyMs` still hidden on `scorecard.tsx` |
| **Functionality** | **25%** | 2nd | ~3.2 / 4 | **~3.6 / 4** | Missing `GET /influencers/me/submissions`; default `minLogoAreaPct` still `2.0%`; final online+offline E2E pass on 2 owned spoken Romanian clips |
| **Originality** | **20%** | — | ~3.4 / 4 | **~3.7 / 4** | Stage execution: show PASS + FAIL + `NEEDS_REVIEW` + dynamic 9:16 pan-and-scan (`reason`) + 160ms hook (+ `Camera test` phrase clip if rehearsed) |
| **Applicability** | **15%** | — | ~2.8 / 4 | **~3.1 / 4** | `LivePanel` still defaults to `TIKTOK` (`yt-dlp`); lingering `Red Bull`/`Monster`/`Beach, Please!` in fixtures; pricing tiers still TBD in docs |
| **Presentation** *(+ Art. 5.2/5.5)* | **10%** | — | ~1.5 / 4 | **~2.2 / 4** | **Biggest remaining gap:** no pitch slides, no backup demo video, root `README.md` outdated & missing mandatory **Art. 5.2** AI/OSS disclosure |

---

## 3. Completed Since 15:56

> [2026-12-12 20:40] [@davidtripon3@gmail.com] Major gaps closed during the afternoon/evening sprint.

- [x] **Brand Human-in-the-Loop UI (`NEEDS_REVIEW` Approve / Reject):** Wired in `apps/web/components/scorecard.tsx` with live budget validation & inline Top-Up (`POST /submissions/{id}/review`), plus `Fix and resubmit` on `REJECTED`.
- [x] **Detected Frames Prioritized First:** `apps/web/components/scorecard.tsx` sorts `auditedFrames` with `detections.length > 0` first.
- [x] **Organic Creator Discovery Preview:** Built at `apps/web/app/brand/discovery/page.tsx` (filters, shortlist, match details, editable invite previews, zero scraping).
- [x] **Dynamic 9:16 Pan-and-Scan, Local YAMNet, Gemini Watch (`reason`), & Deepgram Keyterms:** All shipped and verified (`37/37` worker tests).
- [x] **Offer Withdrawal, Multi-Video Offers, Event Deletion API, & Live Phrase Labels (`Said "…"`):** Shipped (`82` API tests).
- [x] **Updated 4-Minute Stage Speech & Q&A Sheet:** Pushed to `docs/pitch-speech-draft.md`.

---

## 4. Remaining Gaps to 4.0 / 4.0 (Before Sunday 07:00 AM Freeze & 10:00 AM Cutoff)

> [2026-12-12 20:40] [@davidtripon3@gmail.com] Exact remaining work, ordered by highest score leverage.

### A. Presentation & Mandatory Submission Deliverables (10% + Art. 5.2 / 5.5 Hard Gate) — **Highest Priority**
1. **Update Root `README.md` + Add Mandatory Art. 5.2 Disclosure:**
   - Currently still marks `AI worker` and `Web app` as *"In progress"* (lines 27–28).
   - **Missing mandatory Art. 5.2 section:** Must explicitly list all libraries, open-source components, datasets/synthetic media, and AI tools used (Next.js, React, Phosphor Icons, `@ybouane/liquidglass`, FastAPI, Pydantic, SQLite, FFmpeg, MediaPipe/YAMNet, Gemini API, Deepgram Nova-3, owned `VOLT`/`Sunwave 2026` media, and AI coding assistants).
2. **Build 4–5 Pitch Slides:**
   - Slide 1: Problem & HYPEUP one-liner (tailored to festivals/labels/sponsors).
   - Slide 2: Architecture & Live Demo cue (Hybrid deterministic + YAMNet + Deepgram Nova-3 + Gemini Watch/Vision + atomic held-funds ledger).
   - Slide 3: Measured Unit Economics & Pricing (`$0.01/audit`, `$0.008/clips`, `160ms` hook, `$5.27/90-min show`; **Starter Free + 10% verified fee** / **Festival Pro €299/event + 10% fee**).
   - Slide 4: Production & Legal Path (Zero scraping → Official OAuth + native posting + Stripe Connect/Mangopay + upstream RTMP stage ingest + music rights clearance + GDPR Art. 22).
3. **Record Backup Demo Video (Art. 5.5 Required Deliverable):**
   - Clean 2.5–3 min end-to-end screen recording (VOLT PASS + FAIL + `NEEDS_REVIEW` + dynamic 9:16 clips + hook edit + blind offer top-up + Organic Discovery preview).
4. **Rehearse the 4:00 Pitch + 3:00 Q&A 3× With a Stopwatch:**
   - Incorporate every piece of feedback collected from tonight's intermediate evaluation (`20:00–22:00`).

### B. Impact (30% — 1st Tiebreaker)
1. **Add Campaign ROI Hero KPI Strip (`apps/web/components/brand-event.tsx`):**
   - Right next to `HeldFunds`, show 3–4 headline numbers: **Total EMV Generated**, **Verified Views**, **EMV / Spend Multiple**, and **€ Protected (Blocked Non-Compliant Videos)**.
2. **Display Real `latencyMs` & `auditCostUsd` on Scorecard (`apps/web/components/scorecard.tsx`):**
   - Both fields are already returned by `services/ai-worker` — render a crisp pill (e.g., `Checked in 7.4s · $0.009`) on the scorecard to prove real live AI and unit economics on screen.
3. **Connect Organic Discovery Preview (`/brand/discovery`) into the Pitch:**
   - Clearly present it as **2-Stage Organic Lead Discovery (Pro)** (pre-qualify legally on public metadata/EMV → invite creator → full video audit only after opt-in).

### C. Functionality (25% — 2nd Tiebreaker)
1. **Add `GET /influencers/me/submissions` (`apps/api` → `apps/web/components/influencer.tsx`):**
   - Removes browser `localStorage` dependency in "My videos" so submissions work cleanly across tabs/browsers (`STATUS.md` line 32).
2. **Lower Default `minLogoAreaPct` from `2.0%` to `0.5%`:**
   - Still `2.0%` in `contracts/schemas.py`, `contracts/fixtures/campaigns.json`, and `apps/web/lib/mock-seed.ts` — real festival logos averaged `0.23%` in live worker runs, so `2.0%` risks false rejections on real footage.
3. **Optional UI Wiring (`Delete event` button):** `DELETE /campaigns/{id}` is implemented in `apps/api` (`STATUS.md` line 22); wire if time allows.
4. **Full 3-Service Final Rehearsal (Online + Offline):**
   - Verify `scripts/dev.sh --reset` with 2 owned 15s spoken Romanian clips (`VOLT` PASS + competitor/no-disclosure FAIL) on `MOCK_AI=false` **and** with Wi-Fi off (`MOCK_AI=true`).

### D. Applicability (15%) & Legal Hygiene
*(Full details in [legal-gaps-and-proposed-fixes.md](legal-gaps-and-proposed-fixes.md).)*
1. **Default `LivePanel` (`apps/web/components/live.tsx:16`) to `CAMERA` instead of `TIKTOK` (`yt-dlp`):**
   - Ensures zero ToS-violating TikTok Live scraping is shown on stage (Art. 8.2).
2. **Purge Lingering Third-Party Trademarks From Fixtures:**
   - Replace `Red Bull`, `Monster`, and `Beach, Please!` in `contracts/mock-audit.json`, `contracts/fixtures/campaigns.json`, and `contracts/fixtures/example-scorecards.json` with owned `VOLT` / `ZAP` / `FIZZ`.
3. **Lock Pricing Numbers in Docs & Slides:** Replace remaining "to be defined" notes in `contracts/api.md` / slides with concrete Starter & Festival Pro tiers.

---

## 5. Overnight & Sunday Morning Countdown

> [2026-12-12 20:40] [@davidtripon3@gmail.com] Hard submission deadline per Art. 5.5 is **Sunday 10:00 AM sharp**.

- [ ] **Tonight right after Draft Demo (20 min triage):** Sort evaluator feedback into *fix overnight* vs. *answer in pitch*; pick at most 3 high-impact fixes per lane.
- [ ] **Overnight / Sunday before 07:00 AM freeze:**
  - [ ] Add `GET /influencers/me/submissions` + lower `minLogoAreaPct` default to `0.5%`.
  - [ ] Add Campaign ROI KPI strip (`brand-event.tsx`) + show `latencyMs`/`auditCostUsd` (`scorecard.tsx`) + default `LivePanel` to `CAMERA`.
  - [ ] Clean `Red Bull` / `Monster` / `Beach, Please!` from fixtures & update root `README.md` with accurate statuses + mandatory **Art. 5.2** disclosure.
- [ ] **07:00 AM:** Hard feature freeze (bug fixes only).
- [ ] **07:00 – 08:30 AM:** Build 4–5 pitch slides + record clean backup demo video + verify full online & offline runs.
- [ ] **08:30 – 09:15 AM:** Rehearse 4:00 timed pitch + 3:00 Q&A three times.
- [ ] **09:30 AM (30-min buffer before 10:00 AM Art. 5.5 cutoff):** Submit repo link (verify public/jury read access), prototype, slides, and backup video demo.
