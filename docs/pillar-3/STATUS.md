# Pillar III — Status

> [2026-12-12 12:28] [@david] Started the Pillar III tracker.

See [Root Status](../../STATUS.md), [Requirements](../pillar-3-marketplace.md) and [Implementation Research](implementation-research.md).

| Work | State | Notes / Next Action |
| --- | --- | --- |
| Requirements | First iteration | Only what the P III sheet, whiteboard and pillar summary state. Two roles; predefined tag list; target audience optional. |
| Contracts | Applied | `AccountRole` (Brand, Influencer), `Campaign` (event), `Influencer`, `Tag`/`TAGS` (provisional list), `BlindOffer`, `Submission`. |
| Matching and audience research | First pass complete | [Tags, ranking, audience data](matching-and-audience.md). Next: compare suggestions with people's picks on five events. |
| Accounts and storage research | First pass complete | [Auth, files, database](accounts-and-storage.md). Next: api owner records JWT claims and media URL format in `DECISIONS.md`. |
| Marketplace benchmarks | First pass complete | [Fees, offer flows, held funds](marketplace-benchmarks.md). Next: decide fee tiers and offer prepayment for the pitch. |
| `apps/web` and `apps/api` implementation | Not started | Event form, profiles, offers and seed data still to build. |

## Activity Log

- [2026-12-12 12:28] [@david] Published three research briefs from documentation only. No provider calls were made and no spend was incurred.
- [2026-12-12 12:28] [@david] Recommended MVP: seeded accounts with a role switcher, SQLite, local files; tag suggestions from one constrained model call into `TAGS` with an offline fallback (under $0.0002 per event at listed prices, unmeasured); influencers filtered by shared tags and sorted by overlap, city and engagement.
- [2026-12-12 12:28] [@david] Benchmarks: subscription plus a 5–20% fee is common for self-serve marketplaces; direct offers and held funds are standard; none verifies videos automatically, which is HYPEUP's difference.
- [2026-12-12 12:28] [@david] Open: the tag list contents, whether a blind offer is prepaid on send or on accept, counter-offers, fee tiers.
- [2026-12-12 12:30] [@david] Contracts now have `User`, event ownership (`Campaign.brandId`), influencer ids (one profile per platform account), `maxVideosPerInfluencer`, offer prices on payout, and `SuggestedInfluencer`. Routes defined in `contracts/api.md`.
- [2026-12-12 12:51] [@david] Added `Campaign.endsAt` and `committedEur`, `POST /campaigns/{id}/top-up` and `PATCH /campaigns/{id}`; `POST /offers` returns `409 BUDGET_EXHAUSTED` when the offer exceeds the free budget. See `contracts/api.md`.
