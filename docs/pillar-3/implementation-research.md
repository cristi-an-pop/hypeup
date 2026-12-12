# Implementing Pillar III

> [2026-12-12 12:25] [@david] First pass. Prices checked December 12, 2026. [Requirements](../pillar-3-marketplace.md) · [Status and handoff](STATUS.md)

Start with seeded brands and influencers, one event-creation form and one offer flow, all in `apps/api` with SQLite and files on local disk. Suggest tags with a constrained model call into `TAGS` and rank influencers with filters and a readable sort. Hand submitted videos to Pillar II and release payouts from the simulated ledger. Keep providers in configuration and every demo path working offline.

## Flows and the contracts they use

| Flow | Requirement | Contract types | Details |
| --- | --- | --- | --- |
| Sign in as Brand or Influencer | 1 | `User`, `AccountRole`; events owned via `Campaign.brandId` | [Accounts and storage](accounts-and-storage.md#sign-in-with-a-role) · routes in [`contracts/api.md`](../../contracts/api.md) |
| Influencer profile with tags, city and audience numbers | 2 | `Influencer`, `Tag`, `TAGS` | [Audience checks](matching-and-audience.md#checking-the-audience) |
| Brand creates an event: logo, title, description, link, optional target audience, rules, videos, price per video, budget | 5, 6, 7 | `Campaign`, `CampaignRules` | Logo upload: [files](accounts-and-storage.md#logo-and-video-files) |
| Suggested tags and influencers while creating the event | 3 | `Tag`, `Influencer` | [Matching](matching-and-audience.md) |
| Blind offer: brand → influencer; accept or decline | 8 | `BlindOffer`, `OfferStatus` | [How others do offers](marketplace-benchmarks.md#what-this-means-for-hypeup) |
| Influencer uploads a video to the event | 4, whiteboard | `Submission` → Pillar II `AuditScorecard` | [P2 requirements](../pillar-2-verification-escrow.md) |
| Payout after the video passes | 4 | `AuditScorecard.payoutGrossEur/feeEur/payoutReleasedEur`, `Campaign.escrowRemainingEur`, `maxVideosPerInfluencer` | [P2 held funds](../pillar-2/escrow-and-payouts.md#hackathon-implementation) |

## Three implementation paths

| Path | Best use | Cost and tradeoff |
| --- | --- | --- |
| Seeded and offline | Stage demo. Seeded accounts and role switcher, SQLite, local files, keyword or local-embedding tag suggestions, rule-based ranking. | $0 and no network. Suggestions are less smart. |
| Seeded + model suggestions | Recommended MVP. Same as above, with one constrained model call for tags and the offline path as fallback. | Under **$0.0002 per event** at Flash-Lite-class list prices. [Breakdown](matching-and-audience.md#suggested-tags-from-the-event-description) |
| Hosted services | After the hackathon: Clerk or Supabase Auth, R2 storage, Postgres, Stripe Connect, creator-authorised audience data. | Free tiers cover a pilot, except Supabase Storage's 50 MB file limit. Needs internet; Supabase Free pauses after a week idle. [Accounts and storage](accounts-and-storage.md) |

## Research leads by requirement

| Requirement | First approach | Question for the next investigator |
| --- | --- | --- |
| 1 Roles | Seeded accounts; JWT with `sub` and `role`; `require_role` in FastAPI | Which claims and media URLs do web and api agree on? |
| 2 Profiling and audience | Seeded numbers labelled as such; Instagram `follower_demographics` after the hackathon | Is estimated third-party audience data worth its price before there are paying brands? |
| 3 Suggested tags and profiles | Constrained model call into `TAGS`; filter on shared tags, sort by overlap, city, engagement | Does the brand accept most suggested tags without edits? |
| 4 Payout | Pillar II ledger release on `VERIFIED` | When is payout final if metrics keep changing after posting? |
| 5, 7 Rules, videos, budget | Brand sets number of videos and price per video; budget follows | Do brands think in total budget or price per video? |
| 6 Event form | Five fields, target audience optional, logo upload | Which fields are required for a good tag suggestion? |
| 8 Blind offers | Offer with price and message; accept or decline | Prepay on send or on accept? Allow a counter-offer, as Collabstr and TikTok do? |
| Monetization (pitch) | Subscription plus commission, as Insense and Influee charge | Which tiers and fee percentages fit €65 average Romanian UGC videos? [Benchmarks](marketplace-benchmarks.md) |

## First test with people

1. Seed about 20 influencers across the provisional tags and three cities, and five events with real-looking descriptions.
2. Ask two people to pick tags and the best three influencers for each event without seeing suggestions. Then compare with HYPEUP's suggestions.
3. Record tag agreement, overlap of the top three, and time to create an event and send an offer.
