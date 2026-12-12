# Contracts

> [2026-12-12 12:30] [@david] Conventions and glossary for `types.ts`, `schemas.py` and `api.md`.
> [2026-12-12 12:51] [@david] Added the `WAITING` rule result and free budget / `BUDGET_EXHAUSTED`.

`types.ts` (web) and `schemas.py` (api, ai-worker) define the same types with the same field names. Change both in one commit and add a line to `DECISIONS.md`. `schemas.py` also enforces the rules below; send it the data before trusting it.

## Glossary

| Word | Meaning | In code |
| --- | --- | --- |
| Event | What a brand creates: logo, title, description, rules, budget, number of videos. Called "event" in the UI and the Pillar III doc. | `Campaign`, `campaignId` |
| Footage | A source recording uploaded to an event for Pillar I clipping, for example concert video. | `Footage`, `footageId` |
| Clip | A 7–15 s cut of footage suggested by Pillar I. | `EventClip` |
| Submission | A video an influencer sends to an event for verification. | `Submission` |
| Scorecard | Pillar II's verdict on a submission, one result per rule. | `AuditScorecard` |
| Blind offer | A price per video, a number of videos (default 1) and a message that a brand sends to an influencer it chose, even if they did not apply. | `BlindOffer` |
| Organic lead | An existing post that already promotes the brand, found by the popular clips check. | `OrganicLead` |
| Held funds | The event's budget, held until videos pass. Say "held", not "escrow", in the UI. | `escrowRemainingEur`, `LedgerEntry` |

## Conventions

- **Money:** EUR. JSON numbers with at most 2 decimals. In Python, `Decimal` (the `Eur` type), never `float`; round fees and payouts with `to_cents`. Store as integer cents or `NUMERIC(12,2)` in the database.
- **Dates:** ISO 8601 in UTC, for example `2026-12-12T18:30:00Z`. Python rejects dates without a timezone.
- **IDs:** strings. Influencers are referenced by `influencerId`; `handle` is for display. `(platform, handle)` is unique.
- **Boxes:** `[ymin, xmin, ymax, xmax]`, normalized 0–1000.
- **Rule results:** `PASSED`, `FAILED`, `SKIPPED` (not required or not applicable), `ERROR` (could not run), `WAITING` (views rule only: below `minViews` for now, re-checked until the deadline). Any `FAILED` → `REJECTED`; otherwise any `ERROR` → `NEEDS_REVIEW`; otherwise any `WAITING` → `AWAITING_METRICS`; otherwise `VERIFIED`.
- **Fee:** charged only on a released payout. The brand pays `budgetEur = maxVideos × payoutPerVideoEur`; from each paid video the influencer gets `price × (1 − PLATFORM_FEE_PCT/100)` and the platform the rest. Unused budget is refunded in full. Free budget = `escrowRemainingEur − committedEur` (money not yet promised to an offer); an offer or payout that does not fit returns `BUDGET_EXHAUSTED` and the brand can top up.
- **Tags:** only values from `TAGS` (provisional list).

## Helpers in `schemas.py`

- `decide_status(results)`: scorecard status from rule results.
- `emv_eur(platform, views, likes, comments)`: earned media value.
- `to_cents(value)`: round money half up to cents.
