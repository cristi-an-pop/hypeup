# Accounts, uploads and data

> [2026-12-12 12:10] [@david] Research snapshot. Checked December 12, 2026. [P3 requirements](../pillar-3-marketplace.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

Pillar III needs two roles (Brand, Influencer), logo uploads for events, `.mp4` uploads of up to about 100 MB, and a database for events, offers and payouts. The stage demo must work with seeded data and a weak network. **For the hackathon: seeded accounts with a role switcher, files on local disk, SQLite.** Each piece can be swapped later without changing the routes.

## Sign-in with a role

| Option | What it gives | Free tier / price | Setup | Caveat |
| --- | --- | --- | --- | --- |
| Seeded accounts + role switcher | `users` table seeded with BRAND and INFLUENCER rows; "log in as" returns a token with the user id and role | Free | About 1 h | Not real security. Works offline. |
| Auth.js Credentials | `authorize()` in Next.js returns user and role | Open source | 2–3 h | You write hashing, rate limiting and resets. Auth.js now belongs to Better Auth. [Credentials](https://authjs.dev/getting-started/authentication/credentials) |
| Clerk | Hosted sign-in; role in `publicMetadata`, exposed in the session token | Hobby: 50,000 retained users per app; custom organization roles are a $100/month add-on | About 2 h | Needs internet. Role changes appear after the token refreshes. [Pricing](https://clerk.com/pricing) · [Basic RBAC](https://clerk.com/docs/guides/secure/basic-rbac) |
| Supabase Auth | Email/password, Postgres row-level security, custom claims | Free: 50,000 MAU | About 3 h | Needs internet. The JWT `role` claim is the Postgres role, so put the app role in a separate claim. [Pricing](https://supabase.com/pricing) · [JWTs](https://supabase.com/docs/guides/auth/jwts) |
| fastapi-users | Register and login routes, JWT, SQLAlchemy user model with a role column | Open source | 2–3 h | In maintenance mode: security fixes only. [Docs](https://fastapi-users.github.io/fastapi-users/latest/) |

**Passing the role to the api.** Next.js sends `Authorization: Bearer <jwt>`. A FastAPI dependency verifies it and reads `role`, for example `require_role("BRAND")` on event creation. Seeded accounts can use a shared HS256 secret from `.env`. Clerk or Supabase tokens are verified against their JWKS instead, so the dependency is the only part that changes.

## Logo and video files

| Option | Free tier | Max upload | Caveat |
| --- | --- | --- | --- |
| Local disk served by FastAPI `StaticFiles` | Free | Disk size | Stream uploads in chunks. Not durable on serverless hosts. Works offline. [Static files](https://fastapi.tiangolo.com/tutorial/static-files/) |
| Supabase Storage | 1 GB storage, 5 GB egress | **50 MB per file on Free** | A 100 MB video does not fit. [File limits](https://supabase.com/docs/guides/storage/uploads/file-limits) |
| Cloudflare R2 | 10 GB-month, 1M Class A and 10M Class B operations; egress free | 5 GiB single PUT | S3 API with presigned uploads and bucket CORS. [Pricing](https://developers.cloudflare.com/r2/pricing/) · [Limits](https://developers.cloudflare.com/r2/platform/limits/) |
| AWS S3 presigned upload | New accounts get up to $200 credits for 6 months | 5 GB single PUT (unverified) | Most setup; egress is billed. [Free tier change](https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan) |

## Database

| Option | Limits | Caveat |
| --- | --- | --- |
| SQLite (current `DATABASE_URL` default) | One file | One writer at a time, fine for a demo. A seed script can reset it before the pitch. |
| Supabase Postgres Free | 500 MB, 2 active projects | **Pauses after a week of inactivity.** Needs internet. [Pricing](https://supabase.com/pricing) |

Moving to Postgres later is a `DATABASE_URL` change if the api uses SQLAlchemy and avoids SQLite-only SQL.

## Later: Instagram sign-in for influencers

"Instagram API with Instagram Login" works for professional accounts without a Facebook Page; the Basic Display API for personal accounts shut down on December 4, 2024. Meta does not clearly document it as a general sign-in method (unverified). It also provides the audience data described in the [Pillar II metrics brief](../pillar-2/metrics-and-scraping.md#official-apis-post-hackathon). [Instagram Login](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/) · [Basic Display shutdown](https://developers.facebook.com/blog/post/2024/09/04/update-on-instagram-basic-display-api)

## Decisions for the api owner

- JWT claims (`sub`, `role`, `exp`) and the media URL format (for example `/media/logos/…`, `/media/videos/…`) are shared between web and api. Record them in `DECISIONS.md` before both sides build on them.
