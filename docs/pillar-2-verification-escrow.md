# Pillar II — Clip verification, anti-fraud and escrow

> [2026-12-12 10:59] [@david] First draft from the handwritten P II sheet, the whiteboard and the pillar summary. Open decisions are listed at the end.
> [2026-12-12 12:51] [@david] Team decisions: views re-checked daily for up to 5 days or until the event ends; events have an end date; offers and payouts that don't fit the budget return a "budget exhausted" warning and the brand can top up.
> [2026-12-12 11:30] [@david] Linked the Pillar II research folder; aligned EMV and held-funds wording with it.
> [2026-12-12 12:30] [@david] Review fixes: four rule results instead of pass/fail, metrics rule skipped until a public post exists, fee taken only from paid videos, per-influencer limit, offer prices, sentiment and music-only rules, hidden Instagram likes, EMV in EUR. Routes in `contracts/api.md`.

See the [implementation research](pillar-2/implementation-research.md) and [Pillar II status tracker](pillar-2/STATUS.md). Research briefs: [metrics and scraping](pillar-2/metrics-and-scraping.md) · [content checks](pillar-2/content-checks.md) · [held funds and payouts](pillar-2/escrow-and-payouts.md).

An influencer submits a clip to an event (`Campaign` in code). HYPEUP checks it against the brand's rules and, when no rule fails, releases that video's payout from the held budget. The result is one `AuditScorecard` (`contracts/types.ts`, `contracts/schemas.py`).

AI steps are described by capability (vision, transcript, sentiment, safety). The provider and model are configuration, not requirements.

## Hackathon MVP scope

1. **Brands define rules per event** (`CampaignRules`). Each rule produces exactly one `RuleCheckResult` with a fixed `ruleKey` and a `result` of `PASSED`, `FAILED`, `SKIPPED` or `ERROR`:

   | # | Rule (P II sheet) | `ruleKey` | `CampaignRules` fields | How it is checked |
   | --- | --- | --- | --- | --- |
   | 1.1 | Views, likes, comments and the likes+comments / views ratio | `metrics_views` | `minViews?`, `minEngagementRatio?` (unset = not required) | Post metrics scraped from `postUrl`. `SKIPPED` when the brand sets no minimum or there is no public post yet. Ratio below the floor sets `fraudSuspected`. Code, not AI. |
   | 1.2 | A required phrase is said in the clip | `spoken_phrase` | `requiredSpokenPhrase` | Fuzzy match in the timestamped transcript (Romanian and English). |
   | 1.3 | Product placement: brand logo visible, try to match the product | `logo_visibility` | `requireLogoVisibility`, `minLogoAreaPct`, `targetProductName?` | Vision on sampled frames returns `LogoDetection` boxes (0..1000) and screen area. Product match is best effort. |
   | 1.4 | Brand mentioned at least n times | `brand_mentions` | `targetBrandName`, `minBrandMentions` (0 = not required) | Count in transcript and caption, with timestamps as evidence. |
   | 1.5 | Sentiment analysis | `sentiment` | `blockNegativeSentiment` | Yes/no: passes when the clip is not negative about the brand (`POSITIVE` or `NEUTRAL`). The measured `sentiment` is still shown. |
   | 1.6 | Influencer says the video is for the campaign | `disclosure` | `requireCampaignDisclosure` | Spoken disclosure in transcript or `#ad` / partnership tag in caption. |
   | 1.7 | No racism, nazi symbols or hate, in the video **and the description** | `brand_safety` | `blockHateSpeech`, `bannedCompetitors` | Safety check over transcript, frames and caption. Competitor logos also fail this rule. |
   | 1.8 | Clip duration | `duration` | `minDurationSec`, `maxDurationSec` | `ffprobe`. Code, not AI. |
   | 1.9 | Tags / hashtags | `hashtags` | `requiredHashtags` | Case-insensitive match in caption. Code, not AI. |

   Deterministic rules (1.1, 1.8, 1.9) run in code so they never depend on a model.

   **Decision.** Any `FAILED` → `REJECTED`. Otherwise any `ERROR` (a check could not run, for example a provider outage) → `NEEDS_REVIEW`, so an outage never pays out or rejects by itself. Otherwise → `VERIFIED`. A rule the brand did not require is `SKIPPED` with evidence "not required".

   **Views timing.** A video checked right after posting has almost no views, so a views minimum would reject every new video. For the hackathon, the metrics rule is `SKIPPED` when there is no public `postUrl`, and payout depends on the content rules. Brands that want a views floor set `minViews`; it is then checked on the scraped post. If the content rules pass but views are still below `minViews`, the metrics rule is `WAITING` and the submission `AWAITING_METRICS`: the post is scraped again once a day until views reach `minViews` (→ `VERIFIED`, paid) or until the deadline, whichever comes first of 5 days after submitting (`METRICS_RECHECK_MAX_DAYS`) and the event's end (→ `REJECTED`). The video's price is not taken from the budget while it waits. For the demo, a **Re-check views** button with cached numbers stands in for the daily job.

   **No speech (`MUSIC_ONLY_FALLBACK`).** When the clip has only music, nothing is said: a required phrase (1.2) fails, because it was not said. Brand mentions (1.4) and disclosure (1.6) can still pass through the caption (brand name, `#ad`, partnership tag).

   **Hidden likes and zero views.** Instagram returns likes as `-1` when the creator hides them; the contract stores `null`. The ratio then uses comments only and the evidence says "likes hidden". With 0 or unknown views the ratio is `null` and is not checked; a set `minViews` still fails on 0 views.

2. **Submission flow.** The influencer uploads an `.mp4` to an event, with the platform, the post caption and, if already posted, the post URL. If the video fulfils an accepted blind offer, it references it (`offerId`). Status moves `PENDING → AUDITING → VERIFIED | REJECTED | NEEDS_REVIEW`. The scorecard shows every rule, its evidence and the audited frames. A rejected submission lists the failed rules and can be resubmitted. Uploading a file must always work for the stage demo.

3. **Held funds and payout (simulated).** The brand pays a fixed budget (`maxVideos × payoutPerVideoEur`), held when the event is created (`LOCK`), and sets the event's end date (`endsAt`). A `VERIFIED` submission takes its price from the budget: the accepted offer's price if it references one, otherwise `payoutPerVideoEur`. The platform keeps its commission from that price (`FEE`, `PLATFORM_FEE_PCT`) and the influencer receives the rest (`RELEASE`), in one atomic transaction, at most once per submission. The fee is only charged on videos that passed; unused budget is refunded in full (`REFUND`). Each influencer is paid for at most `maxVideosPerInfluencer` videos per event. A video that passes after the influencer's limit is reached stays `VERIFIED` and unpaid (`LIMIT_REACHED`). A video that passes when the budget is used up is `AWAITING_BUDGET`: the brand sees a warning ("a video passed but the budget is used up") and can top up (`POST /campaigns/{id}/top-up`), which pays waiting videos oldest first. At the end date unused budget is refunded and pending offers lapse. Every movement is a `LedgerEntry` shown in a transactions table ([how](pillar-2/escrow-and-payouts.md#hackathon-implementation)). No real money moves. Call it "held funds" or "pay on verification" in the product: payment providers reserve "escrow" for a legal arrangement they don't offer ([why](pillar-2/escrow-and-payouts.md#naming-avoid-escrow)).

4. **Earned media value.** Each scorecard shows `emvEur` from one documented formula, shown next to the number: `views / 1000 × CPM + likes × €0.10 + comments × €1.00` (CPM €6 TikTok, €9 Instagram; the source gives dollars, we apply the same values in euros). The submission's `platform` picks the CPM. `schemas.emv_eur` implements it ([source and caveats](pillar-2/escrow-and-payouts.md#earned-media-value)).

5. **Popular clips check (Pro feature, limited).** For one event, pull popular existing posts that mention the brand or the event's hashtag, run the event's rules, and list them as `OrganicLead`s with their rule results: creators who already promoted the brand and could be invited. Limit the number of checks per plan. Use cached scraped results for the demo.

6. **Zonal popularity, best effort.** Influencer profiles carry a zone (city) and audience numbers. The demo uses seeded or scraped public data; ranking by zone feeds P III suggestions.

7. **Suggest a clip.** An influencer without footage can request event clips produced by Pillar I (`EventClip`) for the campaign's event, then post and submit one.

## Guardrails (out of MVP scope)

- No real Instagram/TikTok OAuth (see `AGENTS.md`). Profile and metrics data are seeded or scraped from public pages.
- No detailed fraud detection beyond the engagement-ratio floor.
- No real payments or payment provider.
- No custom detector training. Logos are found zero-shot.

## Post-hackathon roadmap

- Instagram OAuth first, then TikTok, to read verified metrics and audience by region.
- Detailed fraud detection (follower quality, view velocity, comment patterns).
- Product matching from a reference image.
- When the brand sets an engagement floor, tell the influencer at submission to keep likes public (or offer another way to read them, such as connecting their account); the hackathon uses comments only when likes are hidden.
- A real scheduler for the daily views re-check (the demo uses a button).
- Real held funds through a licensed provider (Stripe Connect separate charges and transfers is the first candidate).

## Open decisions

- Platform commission percentage (default 10% in `.env.example`) and which checks count as Pro. Subscription plan data does not exist yet.
- Can brands mark some rules as advisory instead of blocking?
- Should the brand be able to set its own re-check window instead of the 5-day default?
