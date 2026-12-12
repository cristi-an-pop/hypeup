# HYPEUP — Architecture & Contract Decisions (Append-Only)

> **RULE:** Every entry MUST start with `- [YYYY-MM-DD HH:MM] [@<git_user>]` (from `git config user.name`).

- [2026-12-12 10:23] [@Cristian Andrei Pop] Locked monorepo ports: web=3000, api=8000, ai-worker=8001.
- [2026-12-12 10:23] [@Cristian Andrei Pop] Standardized logo bounding boxes to normalized 0..1000 [ymin, xmin, ymax, xmax].
- [2026-12-12 10:23] [@Cristian Andrei Pop] Pillar II verification consolidated into a single AuditScorecard JSON contract (9 rules + anti-fraud ratio + EMV).
- [2026-12-12 10:23] [@Cristian Andrei Pop] Pillar I scoped to lean Event Clip Studio (3 timestamped 7-15s clips via FFmpeg, no timeline editor).
- [2026-12-12 10:37] [@Cristian Andrei Pop] Aligned Pillar I docs to lean Event Clip Studio (contracts/EventClip 4 reasonTags, no timeline editor, no live ingest, no audio proximity); cut deprecated Cloud Video Intelligence API, legacy MediaPipe AutoFlip, and uncommitted prototype claims.
- [2026-12-12 10:37] [@Cristian Andrei Pop] Locked AI worker defaults: GEMINI_MODEL=gemini-3.5-flash-lite (3.1 Flash-Lite shuts down May 7, 2027), Deepgram Nova-3 primary STT (Groq Whisper Large v3 Turbo optional post-hackathon batch alternative), and MOCK_AI=true fallback.
- [2026-12-12 11:21] [@david] Two account roles only: `AccountRole = BRAND | INFLUENCER` (removed `EVENT`). Brands create events; dropped `Campaign.role` since only brands create them.
- [2026-12-12 11:49] [@david] `Campaign.targetAudience` is optional. Tags (influencer profiles and events) will come from one predefined list kept in `contracts/`; contents to be agreed.
- [2026-12-12 11:54] [@david] Applied the P2/P3 contract proposal: `Submission` (with `caption`), `AuditScorecard.caption`, `CampaignRules.targetProductName?`, fixed `RuleKey`/`RULE_KEYS` (9 rules, 1.1-1.9), `Influencer`, `SocialPlatform`, shared `TAGS`/`Tag` (PROVISIONAL list, typed on `Campaign.tags` and `Influencer.tags`); `schemas.py` now mirrors every `types.ts` interface; `mock-audit.json` has caption + 9 ruleChecks.
- [2026-12-12 12:01] [@david] Hackathon held funds = atomic DB ledger in `apps/api`, no Stripe. Added `LedgerEntry` (`LOCK`/`FEE`/`RELEASE`/`REFUND`) and `Influencer.walletBalanceEur` to contracts; new env `PLATFORM_FEE_PCT=10` (commission on top of the budget). Max one `RELEASE` per submission (unique index). Design: `docs/pillar-2/escrow-and-payouts.md#hackathon-implementation`.
