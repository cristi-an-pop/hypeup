# Proposed contract changes for Pillars II and III

> [2026-12-12 11:54] [@david] **Applied** to `contracts/` (see `DECISIONS.md`). Escrow ledger stays internal to `apps/api`. The `TAGS` contents are provisional.
> [2026-12-12 12:02] [@david] Updated after the two-role and tag-list decisions (see `DECISIONS.md`).
> [2026-12-12 10:59] [@david] Proposal only. `contracts/` is shared: agree at the table before anyone applies it, then add one line to `DECISIONS.md`.

Checked the handwritten P II and P III requirements against `contracts/types.ts`, `contracts/schemas.py` and `contracts/mock-audit.json`. The nine P II rules are mostly modelled. These gaps remain:

| Gap | Why it matters | Proposed change |
| --- | --- | --- |
| No submission input | Rule 1.7 checks the description and 1.9 checks hashtags, but no caption ever reaches the audit. | Add `Submission { id, campaignId, influencerHandle, videoUrl, postUrl?, caption, submittedAt, status }` and echo `caption` in `AuditScorecard`. |
| Product matching (1.3) | Only the logo can be checked. | Add optional `targetProductName` to `CampaignRules`. |
| `ruleKey` values not fixed | web, api and worker can drift. | Fix the nine keys: `metrics_views`, `spoken_phrase`, `logo_visibility`, `brand_mentions`, `sentiment`, `disclosure`, `brand_safety`, `duration`, `hashtags` (a `RuleKey` union / `Literal`). |
| `mock-audit.json` has 6 checks | `DECISIONS.md` says 9 rules. Missing `spoken_phrase`, `duration`, `hashtags`. | Add the three missing checks to the mock. |
| No influencer profile (P III 2, P II 4) | Suggestions, zonal ranking and blind offers need tags, zone and audience. | Add `Influencer { handle, platform, zone, tags, followers, avgViews, engagementRatio, avatarUrl }`. |
| No predefined tag list | Decided: influencers and events use one predefined list. | Add one shared `TAGS` constant (contents to be agreed) and type `Influencer.tags` and `Campaign.tags` against it. |
| Python lacks types | `schemas.py` has no `Campaign`, `BlindOffer` or `OrganicLead`, so the Python api can't validate them. | Mirror them in `schemas.py`. |
| Escrow ledger | Payout history is not representable. | Keep it internal to `apps/api` unless web needs a history view. |

No model names go into contracts; the provider and model stay in environment configuration.

Already applied: `EVENT` role removed (`aa0c778`), `Campaign.targetAudience` optional (`0242223`).
