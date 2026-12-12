# Pillar II — Status

> [2026-12-12 11:30] [@david] Started the Pillar II tracker.

See [Root Status](../../STATUS.md), [Requirements](../pillar-2-verification-escrow.md) and [Implementation Research](implementation-research.md).

| Work | State | Notes / Next Action |
| --- | --- | --- |
| Requirements | Drafted | Nine rules mapped to `CampaignRules` and fixed `ruleKey`s; submission flow, held funds, popular clips check, zonal popularity, suggest clip. Open decisions listed in the requirements. |
| Metrics and scraping research | First pass complete | [Apify actors, official APIs, zonal data](metrics-and-scraping.md). Next: confirm Instagram reel view counts and single-URL latency on real posts. |
| Content checks research | First pass complete | [Transcript, logos, sentiment, safety, cost per audit](content-checks.md). Next: test 10 labelled clips. |
| Held funds and payouts | Hackathon design agreed | [Atomic ledger](escrow-and-payouts.md#hackathon-implementation): brand pays a fixed budget, fee taken only from paid videos. Next: build in `apps/api`. Stripe Connect stays post-hackathon. |
| Contracts and routes | Applied | Rule results (`PASSED/FAILED/SKIPPED/ERROR`), `NEEDS_REVIEW`, nullable metrics, Decimal money, validators; routes in `contracts/api.md`. |
| `apps/api` and `services/ai-worker` implementation | Not started | Audit endpoint, ledger and mock fallback still to build. |

## Activity Log

- [2026-12-12 11:30] [@david] Mapped the handwritten P II sheet against `contracts/`: rules 1.1–1.9 are modelled; missing are a caption input (needed by 1.7 and 1.9), product matching, a fixed ruleKey list, three rule results in `mock-audit.json`, and Python types for `Campaign`, `BlindOffer`, `OrganicLead`.
- [2026-12-12 11:30] [@david] Published three research briefs from documentation only. No provider calls were made and no spend was incurred. Recommended MVP: deterministic checks in code, one transcript, one multimodal call; about $0.003 per 30-second audit at listed prices, unmeasured.
- [2026-12-12 11:30] [@david] Stripe says it does not provide escrow; use "held funds" or "pay on verification" in the product and pitch.
- [2026-12-12 11:54] [@david] Applied the contract fixes to `contracts/`: caption input for rules 1.7 and 1.9, product name for 1.3, the nine `RuleKey`s, and Python types for every TypeScript interface. `mock-audit.json` validates with nine rule results.
- [2026-12-12 12:01] [@david] Adopted the team's simple held-funds ledger: no payment provider, atomic DB transaction on `VERIFIED`. Adjusted: commission charged on top at creation (`FEE`, `PLATFORM_FEE_PCT`), double payment prevented by a conditional update plus a unique `RELEASE` per submission instead of a new `PAID` status, UI says "held" not "escrow".
- [2026-12-12 12:30] [@david] Review fixes applied: rule results can be skipped or errored; the views rule no longer rejects every fresh upload; fee only on paid videos (brand pays a fixed budget); offer price and per-influencer limit on payout; `blockNegativeSentiment` replaces `requirePositiveSentiment`; `targetAudioTrack` removed (not in the P II sheet, no rule); mock EMV recomputed (€1,058.20 on TikTok).
- [2026-12-12 12:30] [@david] Remember later: brand subscription plans and the Pro limit have no data; repo setup (README, package manifests, seed data, dev script) still to do.
- [2026-12-12 12:51] [@david] Added: views re-checked daily for up to 5 days or until the event ends (`AWAITING_METRICS`, `METRICS_RECHECK_MAX_DAYS`); event end date (`endsAt`); offers commit budget when sent and return `BUDGET_EXHAUSTED` when it doesn't fit; passed videos without budget wait as `AWAITING_BUDGET` until the brand tops up.
