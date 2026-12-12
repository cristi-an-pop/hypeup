# How comparable marketplaces work and charge

> [2026-12-12 12:20] [@david] Research snapshot. Checked December 12, 2026. Prices marked "reviews" come from third-party sites, not the vendor. [P3 requirements](../pillar-3-marketplace.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

HYPEUP's pitch is subscriptions plus commissions, brands sending offers to chosen influencers, and payment held until the video passes. **Self-serve marketplaces already combine a subscription with a 5–20% fee, direct offers are standard, and held funds are near-universal. None of them verifies the video automatically: the brand approves it by hand.** That is HYPEUP's difference.

## Comparison

| Platform | Model | Brand subscription | Fees | Offer flow | Source |
| --- | --- | --- | --- | --- | --- |
| Collabstr | Open marketplace; creators list packages | Free tier; paid tiers vary by source (reviews) | Brand 10% (5% on Premium); creator 15% | Brand prepays a custom offer. Creator has 3 days to accept, decline or counter; otherwise the money returns to the brand's balance. Released when the brand approves the work. | [Pricing](https://collabstr.com/pricing) · [Custom offers](https://collabstr.com/help/send-a-custom-offer-to-a-creator) · [Creators](https://collabstr.com/creator) |
| Influee (active in Romania) | Subscription + fee | Starter €199/month (10 collaborations), Basic €449, Pro €849 | 10% on top of the creator payment | Brand posts a brief; creators apply with a price within about a day; invite links exist. Payment held until the brand approves. | [Romanian pricing](https://influee.co/ro/pricing/ugc-creation) |
| Insense | Subscription + fee | Trial $650 for a month; Brand from $400–500/month; Agency from $800/month | 20% (Trial), 10% (Brand), 7% (Agency) on creator payments | Mostly creators apply with a price; direct outreach exists but is not documented. | [Pricing](https://insense.pro/en/pricing) |
| Billo | Managed UGC, per-video price | Optional from $149/month | Built into the video price | Brand posts a brief, creators take it; payout 3 days after approval. | [Pricing](https://billo.app/blog/how-billo-pricing-works) · [Payouts](https://help.billo.app/en/articles/5830098) |
| Aspire | Enterprise, annual contract | About $2,000/month (reviews) | 2% handling fee on creator budgets, +3% for card payments; no creator cut | Invites and applications | [Fees](https://aspire.io/legal/handling-and-processing-fees) |
| Upfluence | Enterprise, annual contract | About $478–1,276/month (reviews, conflicting) | Payment module separate; no fee found | Brand-led search and outreach | [G2 pricing](https://www.g2.com/products/upfluence/pricing) |
| TikTok One | Platform-native | Free | No cut of creator earnings (press) | Direct invitation, open application, or invite link. On an invite the creator sees the payment and chooses Accept or Negotiate. Links expire after 7 days. Creators need 1,000+ followers. | [Joining projects](https://ads.tiktok.com/help/article/how-creators-can-find-and-join-tiktok-one-projects) · [One Pay](https://www.tubefilter.com/2026/09/29/tiktok-one-pay-creator-brand-deal-compensation/) |
| Instagram creator marketplace | Platform-native | Free | None found | Brand sends a project with its rate to several creators; fixed offers accepted in one tap. Romania was not in the 2024 market list. | [Announcement](https://about.fb.com/news/2024/02/creator-marketplace-for-brands-and-creators-to-collaborate-on-instagram/) · [Expansion](https://business.instagram.com/blog/creatormarketplaceexpansion) |
| MOCAPP (Bucharest) | Self-service platform + agency | No current price list | 5–10% on successful campaigns (2018 deck, unverified) | Brand-led matching over an influencer database | [2018 deck](https://www.slideshare.net/floringrozea/mocapp-pitch-deck-oct-2018) |

Other Romanian players without public pricing: FameUp, 2Performant (influencer offering since 2025), AWISEE, ThinkOut. [Vendor-written overview](https://awisee.com/ro/blog/platformas-influencer-marketing-romania)

## What this means for HYPEUP

- **Monetization.** Self-serve platforms charge a subscription plus a fee added on top of the creator payment, lower on higher plans (Insense 20/10/7%). Only Collabstr also charges creators. Enterprise tools charge $500–2,300/month with little or no fee; TikTok and Instagram are free.
- **Blind offers.** Collabstr's prepaid offer with a deadline and an automatic refund on decline or expiry fits HYPEUP's held funds directly. TikTok adds a "Negotiate" option.
- **Held funds.** Collabstr and Influee hold payment until the brand approves the content, and so does TikTok One on its paid projects (press). HYPEUP replaces the manual approval with the Pillar II checks.
- **No published campaign minimum.** The effective floor is the subscription or the per-video price.

## Price per video

- Romania: Influee gives **€65** as the average 30-second UGC video. [Influee Romania](https://influee.co/ro/pricing/ugc-creation)
- US and global: Billo starts at $99 per video including usage rights; most brand-reported UGC costs are under $500. [Billo](https://billo.app/blog/how-billo-pricing-works)

## Romanian market size

MOCAPP's study reports the Romanian influencer market above €100M in 2024, about three times its size three years earlier, with about 48,000 active influencers. [Romania Insider](https://www.romania-insider.com/influencer-marketing-romania-2024)

## Questions for the next investigator

- Would Romanian brands pay a subscription, or only a per-video fee, at €65 average video prices?
- Should HYPEUP charge creators anything, given that Collabstr is the only one listed that does?
- Should a blind offer be prepaid when sent (Collabstr) or when accepted?
