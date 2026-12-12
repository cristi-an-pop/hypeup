# Held funds, payouts and earned media value

> [2026-12-12 11:25] [@david] Research snapshot. Prices checked December 12, 2026. Not legal or tax advice. [P2 requirements](../pillar-2-verification-escrow.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

The hackathon simulates the ledger. Afterwards, **a licensed payment provider must hold the brand's money. HYPEUP should never hold it in its own bank account.** Stripe Connect's separate charges and transfers fit the flow: the brand pays once per campaign and each verified video triggers one transfer.

## Naming: avoid "escrow"

Stripe states that escrow has a precise legal definition and that it does not provide escrow services. In the product and pitch, prefer **"held funds" or "pay on verification"**. [Stripe manual payouts](https://docs.stripe.com/connect/manual-payouts)

Under PSD2, a marketplace that collects money owed to sellers is generally doing regulated payment activity. The commercial agent exclusion covers a platform acting for only one side, and HYPEUP acts for brand and influencer. Keep the money in the provider's regulated accounts. [Stripe PSD2 guide](https://stripe.com/en-cz/guides/how-psd2-impacts-marketplaces-and-platforms) · [Adyen on PSD3/PSR](https://www.adyen.com/en_GB/knowledge-hub/psd3)

## Stripe Connect

| Topic | Finding | Source |
| --- | --- | --- |
| Fund flow | Brand pays a charge tagged `transfer_group=campaign_X`. Each verified video creates a Transfer to the influencer's connected account. One charge can fund many transfers. Romania is supported. | [Separate charges and transfers](https://docs.stripe.com/connect/separate-charges-and-transfers) |
| Commission | Transfer less than was charged; the remainder stays with the platform. `application_fee_amount` does not apply to this flow. | Same |
| Settlement | Set `source_transaction` so a transfer waits for the brand's funds. Refunds do not reverse transfers automatically. | Same |
| How long funds can wait | Manual payouts must go out within **90 days** in Romania. Hold funds only for a clear purpose with a commitment to transfer, which matches pay-on-verification. | [Manual payouts](https://docs.stripe.com/connect/manual-payouts) · [Account balances](https://docs.stripe.com/connect/account-balances) |
| Payouts in Romania | New accounts: 7 calendar days, later 3 business days. Minimum 5 RON. | [Payouts](https://docs.stripe.com/payouts) |
| Account types | Express (Stripe-hosted onboarding and dashboard) and Custom are available in Romania; Stripe now recommends Accounts v2 for new platforms. | [Connect accounts](https://docs.stripe.com/connect/accounts) |

| Fee | Price | Source |
| --- | --- | --- |
| Active connected account (paid out that month) | 10 lei/month | [Connect pricing](https://stripe.com/connect/pricing) |
| Each payout | 0.25% + 1.50 lei | Same |
| Card payment, standard EEA card | 1.5% + 1.00 RON | [Stripe Romania pricing](https://stripe.com/en-ro/pricing) |

**Unverified:** whether a Romanian private individual (not a PFA, a sole trader) can onboard, and whether payouts can be in EUR. Check both in Stripe test-mode onboarding.

## Alternatives

| Provider | Price | Note |
| --- | --- | --- |
| Mangopay | Quote only on the official page | EU-licensed e-wallets with a fees wallet. [Pricing](https://mangopay.com/pricing) · [Fees](https://docs.mangopay.com/guides/fees) |
| Adyen for Platforms | $0.13 per transaction + Interchange++ + 0.60% for Visa/Mastercard | Platform and payout fees by quote. [Pricing](https://www.adyen.com/pricing) |
| PayPal Payouts | Around 2% per payout, capped | EEA marketplace rates by quote. [Fees](https://developer.paypal.com/docs/payouts/standard/reference/fees) |
| Revolut Business | Plan-based transfer allowances | A bank account, not a marketplace licence, so it does not solve holding brand money. |

## Romanian tax notes (unverified, not advice)

- Influencers paid as a PFA on real income pay 10% income tax, 10% health contribution (CASS, capped) and 25% pension contribution (CAS) above 12 minimum salaries. ANAF published social-media income guidance in July 2026 that this research could not read. [Overview](https://contabilul.manager.ro/a/30013/ce-obligatii-fiscale-ai-ca-pfaiiif-ghid-complet-pentru-venituri-si-taxe-in-2026.html) · [ANAF coverage](https://www.capital.ro/primesti-bani-din-facebook-instagram-sau-tiktok-anaf-explica-ce-obligatii-fiscale-ai.html)
- HYPEUP's commission invoices to brands are B2B and go through RO e-Factura within 5 working days. [EU eInvoicing: Romania](https://ec.europa.eu/digital-building-blocks/sites/spaces/DIGITAL/pages/467108898/eInvoicing+in+Romania)

## Earned media value

There is no standard formula, and engagement on top of an ad CPM can double-count. One published calculator uses:

`EMV = views / 1000 × CPM + likes × $0.10 + comments × $1.00`, with CPM $6 for TikTok and $9 for Instagram. HYPEUP applies the same numbers in euros (`schemas.emv_eur`). [EMV calculator](https://www.shortsintel.com/tools/emv-calculator) · [Caveats](https://viral.app/blog/guides/earned-media-value-calculator)

Use one formula for every campaign, show it next to the number, and compare only within HYPEUP.

## Hackathon implementation

> [2026-12-12 12:01] [@david] Simple atomic ledger in the database, no payment provider. Based on the team's plan, adjusted to fit the contracts.
> [2026-12-12 12:51] [@david] Added offer commitments, the budget-exhausted warning, top-ups and the event end date.
> [2026-12-12 12:30] [@david] The fee is now taken from each paid video, not charged upfront: the brand pays a fixed budget and HYPEUP earns only on accomplished videos. Added offer prices and the per-influencer limit.

No Stripe for the demo: Connect onboarding and KYC would take hours. Money is simulated in `apps/api`'s database (SQLite now; the same SQL works on Postgres). Use Python `Decimal` and store cents or `NUMERIC(12,2)`, never floats.

### Who pays what

The brand pays a fixed budget, `maxVideos × payoutPerVideoEur`. For each video that passes, HYPEUP keeps `PLATFORM_FEE_PCT` (default 10%) of that video's price and the influencer receives the rest. Budget that is never used goes back to the brand in full, with no fee. Example: €1,000 for 10 videos at €100 → each paid video moves €100 out of the budget: €90 to the influencer, €10 to HYPEUP.

### Data

| Where | Field | Meaning |
| --- | --- | --- |
| `campaigns` | `budgetEur` | `maxVideos × payoutPerVideoEur`, paid by the brand |
| `campaigns` | `escrowRemainingEur` | Starts equal to `budgetEur`; goes down by the gross price of each paid video |
| `campaigns` | `payoutPerVideoEur` | Gross price per video, before the fee |
| `campaigns` | `committedEur` | Promised to pending or accepted offers, not yet paid. Free budget = `escrowRemainingEur − committedEur` |
| `campaigns` | `endsAt` | End date: no new offers or submissions after it; unused budget refunded |
| `campaigns` | `maxVideosPerInfluencer` | Paid videos allowed per influencer (default 1) |
| `offers` | `offeredPayoutEur` | Gross price agreed in an accepted blind offer |
| `influencers` | `walletBalanceEur` | Simulated money received, net of fee |
| `ledger_entries` | `id, campaignId, submissionId?, influencerId?, type, amountEur, createdAt` | `LOCK`, `RELEASE`, `FEE`, `REFUND` (`LedgerEntry` in `contracts/`) |

Unique index on `ledger_entries(submissionId)` where `type = 'RELEASE'`, so one submission can never be paid twice.

### Operations

1. **Create event** (`POST /campaigns`), one transaction: `escrowRemainingEur = budgetEur`, `committedEur = 0`; insert `LOCK` for `budgetEur`.
2. **Send offer** (`POST /offers`): the brand approves the price by sending it. *([2026-12-12 15:26] [@david] An offer can cover several videos: `:price` below is price per video × `videoCount`; each paid video raises the offer's `videosPaid` until it equals `videoCount`.)* `UPDATE campaigns SET committedEur = committedEur + :price WHERE id = :id AND escrowRemainingEur - committedEur >= :price`. If no row changed, return `409 BUDGET_EXHAUSTED` with the free amount: the brand tops up or lowers the price. A declined or lapsed offer subtracts its price from `committedEur` again.
3. **Submission `VERIFIED`**, one transaction:
   - Price `P` = the accepted offer's `offeredPayoutEur` if the submission has `offerId`, otherwise `payoutPerVideoEur`.
   - Offer video whose offer already has all its videos paid, or open-call video when the influencer already has `maxVideosPerInfluencer` paid open-call videos: no payment, `payoutStatus = LIMIT_REACHED`.
   - Offer video: `UPDATE campaigns SET escrowRemainingEur = escrowRemainingEur - :P, committedEur = committedEur - :P WHERE id = :id` (the money was committed when the offer was sent). Open-call video: `UPDATE campaigns SET escrowRemainingEur = escrowRemainingEur - :P WHERE id = :id AND escrowRemainingEur - committedEur >= :P`. If no row changed: no payment, `payoutStatus = AWAITING_BUDGET`, and the brand sees "a video passed but the budget is used up: top up to pay it".
   - `fee = to_cents(P × PLATFORM_FEE_PCT / 100)`, `net = P − fee`.
   - Insert `RELEASE` for `net` and `FEE` for `fee`. If the unique index rejects the `RELEASE`, the submission was already paid: roll back and return the stored result.
   - `walletBalanceEur += net`; scorecard `payoutGrossEur = P`, `feeEur = fee`, `payoutReleasedEur = net`; `payoutStatus = PAID`.
4. **Submission `AWAITING_METRICS`, `REJECTED` or `NEEDS_REVIEW`**: no money moves. When the views re-check passes, or a reviewer marks a `NEEDS_REVIEW` submission `VERIFIED`, step 3 runs.
5. **Top up** (`POST /campaigns/{id}/top-up`): add the amount to `budgetEur` and `escrowRemainingEur` (optionally raise `maxVideos`), insert another `LOCK`, then run step 3 for `AWAITING_BUDGET` submissions, oldest first, while free budget lasts.
6. **Close event** (at `endsAt`, or by the brand): decline pending offers, set `committedEur = 0`, insert `REFUND` for `escrowRemainingEur` and set it to 0. For the demo the api can check `endsAt` on each request instead of running a scheduler.

The conditional `UPDATE` plus the unique index make double payments impossible even if the auditor reports the same result twice.

### What the demo shows

- On the event: "€1,000 held for payouts" with a progress bar (avoid the word "escrow", see above).
- When an offer or a passed video doesn't fit: a "Budget used up — €X left" warning with a **Top up** button.
- Live: a clip passes the audit → the event's held amount drops (€1,000 → €900), the influencer's wallet shows +€90, and `RELEASE €90` and `FEE €10` rows appear in the transactions table.

### If 20 minutes remain at the end

Put Stripe Checkout in test mode behind a "Fund event" button and write the `LOCK` row from its success webhook. Test mode moves no real money. [Stripe Checkout](https://docs.stripe.com/payments/checkout) · [Testing](https://docs.stripe.com/testing)

After the hackathon, `LOCK` maps to the brand's charge, `RELEASE` to a Connect transfer of the net amount, and `FEE` stays on the platform account (see above).
