# Suggested tags, suggested influencers and audience checks

> [2026-12-12 12:15] [@david] Research snapshot. Prices checked December 12, 2026. No model is locked: providers are configuration. [P3 requirements](../pillar-3-marketplace.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

Requirement 3 asks for suggested tags and influencer profiles when a brand creates an event. Requirement 2 asks to check the influencer's audience if possible. **Suggest tags with one constrained model call into the predefined `TAGS` list, with an offline fallback. Suggest influencers with filters plus a transparent sort, as established marketplaces do. Show audience data only as seeded or creator-authorised data during the hackathon.**

## Suggested tags from the event description

About 300 input and 30 output tokens per call, excluding schema overhead.

| Option | What it gives | List price | About per call | Caveat |
| --- | --- | --- | --- | --- |
| Gemini Flash-Lite with a JSON schema: array of enum | Several tags, each guaranteed to come from `TAGS` | 2.5 Flash-Lite $0.10 in / $0.40 out per 1M; 3.1 Flash-Lite $0.25 / $1.50 | $0.00004–0.00012 | `text/x.enum` returns one value only; use `application/json` with an array of enum. Google advises moving off 2.5 models. [Pricing](https://aistudio.google.com/docs/pricing) · [Structured output](https://firebase.google.com/docs/ai-logic/generate-structured-output) |
| Claude Haiku with strict tool use | Same, grammar-constrained to the JSON schema | $0.10 / $0.50 per 1M (Haiku 5.5) | $0.00005 | Enum guarantee not explicitly confirmed in the docs. [Haiku](https://www.anthropic.com/claude/haiku) · [Strict tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use) |
| OpenAI small model with Structured Outputs | Same, schema enforced | Unverified on OpenAI's own table | Low, plus reasoning tokens | [Model page](https://developers.openai.com/api/docs/models/gpt-5-nano) |
| Embeddings: similarity between the description and each tag | A score per tag; keep the top few above a threshold | `text-embedding-3-small` $0.02/1M (unverified); `gemini-embedding-001` $0.15/1M | under $0.0001 | Threshold needs tuning. Misses implied meaning, for example "DJ set until 5am" → nightlife. [Gemini pricing](https://aistudio.google.com/docs/pricing) |
| Local multilingual embeddings (`multilingual-e5-small`) | Same, offline and deterministic | Compute only | $0 | Lists Romanian. Needs `query:` / `passage:` prefixes. [Model card](https://huggingface.co/intfloat/multilingual-e5-small) |

The brand edits the suggestions (requirement 3), so a wrong tag costs a click, not a bad match. For the stage, keep a keyword or local-embedding fallback so suggestions appear without a network.

## Suggested influencers

| Platform | How it finds creators | Source |
| --- | --- | --- |
| TikTok One | Filters on creator region, followers, language, audience country, age, gender, median views, engagement; sort by followers, engagement or recency | [Find creators](https://ads.tiktok.com/help/article/how-to-find-creators-in-tiktok-one) |
| Upfluence | Keyword and hashtag search plus engagement and audience filters; an assistant turns a request into filters | [Search](https://help.upfluence.co/en/articles/6997455-how-to-use-the-search-app-to-find-influencers) |
| HypeAuditor | Audience location, age, gender, size; Audience Quality Score filter (help centre suggests ≥ 60) | [Discovery](https://help.hypeauditor.com/en/articles/6281089-influencer-discovery) |
| Modash | Audience demographics, lookalikes, credibility score | [Discovery API](https://www.modash.io/influencer-marketing-api/discovery) |

These products **filter, then sort**; none publishes a single opaque score. A first approach for HYPEUP (a proposal, not from a source):

1. Filter: at least one shared tag with the event.
2. Sort by tag overlap (shared tags / all tags of both), then same city, then engagement ratio compared within similar follower counts, since engagement falls as accounts grow.
3. Show the reason on each card, for example "3 of 4 tags · Bucharest · 6.1% engagement".

A new influencer has no history. Rank them on tags and city, and treat their engagement as the average for their follower size until real numbers arrive.

## Checking the audience

| Option | Returns | Price | Data origin |
| --- | --- | --- | --- |
| Modash Discovery API | Audience country and city, age, gender, fake-follower share, lookalikes | From $16,200/year for 3,000 credits/month; one audience report = 1 credit | **Estimated** from public data and a follower sample. [Pricing](https://modash.io/influencer-marketing-api/pricing) · [Fake followers](https://help.modash.io/en/articles/5649607-fake-followers-101) |
| HypeAuditor API | Demographics, geography, Audience Quality Score | Quote only; free sandbox | **Estimated**. [Reports API](https://hypeauditor.com/api-integration/influencer-reports-api/) |
| InsightIQ (Phyllo) | Demographics, engagement, content | Quote only | Mainly **creator-authorised** (the creator connects the account). [Pricing](https://www.getphyllo.com/pricing) · [Demographics API](https://www.getphyllo.com/post/creator-audience-demographics-api) |
| Instagram `follower_demographics` | Real audience by city, country, age, gender | Free API | Requires the creator to sign in with a professional account. Not allowed in the hackathon (`AGENTS.md`). [User insights](https://developers.facebook.com/docs/instagram-platform/api-reference/instagram-user/insights) |

Third-party audience data is expensive at this stage and estimated. For the demo, show seeded audience numbers labelled as such; after the hackathon, ask creators to connect Instagram. See also [Pillar II zonal popularity](../pillar-2/metrics-and-scraping.md#zonal-popularity).

## Questions for the next investigator

- On ten real Romanian event descriptions, does the constrained model call pick the tags a person would? How often does the local fallback agree?
- Do brands trust a ranking they can read ("3 of 4 tags · Bucharest") more than one they cannot?
- How many seeded influencers make the suggestions look realistic on stage?
