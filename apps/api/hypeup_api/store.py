"""Reads and writes contract objects. Every method opens its own connection, so it is safe across threads."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from contracts.schemas import Campaign, Influencer, LedgerEntry, User

from . import db


class Store:
    def __init__(self, path: Path):
        self.path = path
        db.init(path)

    @contextmanager
    def conn(self) -> Iterator[sqlite3.Connection]:
        conn = db.connect(self.path)
        try:
            yield conn
        finally:
            conn.close()

    # ---- users and influencers
    @staticmethod
    def _user(r: sqlite3.Row) -> User:
        return User(id=r["id"], role=r["role"], displayName=r["display_name"], email=r["email"], avatarUrl=r["avatar_url"])

    def get_user(self, user_id: str) -> User | None:
        with self.conn() as c:
            r = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._user(r) if r else None

    @staticmethod
    def _influencer(r: sqlite3.Row) -> Influencer:
        return Influencer(id=r["id"], userId=r["user_id"], handle=r["handle"], platform=r["platform"], zone=r["zone"],
                          tags=json.loads(r["tags"]), followers=r["followers"], avgViews=r["avg_views"],
                          engagementRatio=r["engagement_ratio"], avatarUrl=r["avatar_url"],
                          walletBalanceEur=db.eur(r["wallet_cents"]))

    def list_influencers(self, tag: str | None = None, zone: str | None = None) -> list[Influencer]:
        with self.conn() as c:
            found = [self._influencer(r) for r in c.execute("SELECT * FROM influencers ORDER BY followers DESC")]
        return [i for i in found if (not tag or tag in i.tags) and (not zone or i.zone.lower() == zone.lower())]

    def get_influencer(self, influencer_id: str) -> Influencer | None:
        with self.conn() as c:
            r = c.execute("SELECT * FROM influencers WHERE id = ?", (influencer_id,)).fetchone()
        return self._influencer(r) if r else None

    def influencers_of_user(self, user_id: str) -> list[Influencer]:
        with self.conn() as c:
            return [self._influencer(r) for r in c.execute("SELECT * FROM influencers WHERE user_id = ?", (user_id,))]

    # ---- campaigns ("events" in the UI)
    @staticmethod
    def _campaign(r: sqlite3.Row) -> Campaign:
        return Campaign(id=r["id"], brandId=r["brand_id"], orgName=r["org_name"], logoUrl=r["logo_url"], title=r["title"],
                        description=r["description"], websiteUrl=r["website_url"], targetAudience=r["target_audience"],
                        tags=json.loads(r["tags"]), status=r["status"], budgetEur=db.eur(r["budget_cents"]),
                        escrowRemainingEur=db.eur(r["escrow_remaining_cents"]), committedEur=db.eur(r["committed_cents"]),
                        maxVideos=r["max_videos"], maxVideosPerInfluencer=r["max_videos_per_influencer"],
                        payoutPerVideoEur=db.eur(r["payout_per_video_cents"]), rules=json.loads(r["rules"]),
                        createdAt=r["created_at"], endsAt=r["ends_at"])

    def list_campaigns(self, brand_id: str | None = None, status: str | None = None) -> list[Campaign]:
        sql, args = "SELECT * FROM campaigns WHERE 1=1", []
        if brand_id:
            sql, args = sql + " AND brand_id = ?", args + [brand_id]
        if status:
            sql, args = sql + " AND status = ?", args + [status]
        with self.conn() as c:
            return [self._campaign(r) for r in c.execute(sql + " ORDER BY created_at DESC", args)]

    def get_campaign(self, campaign_id: str) -> Campaign | None:
        with self.conn() as c:
            r = c.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,)).fetchone()
        return self._campaign(r) if r else None

    # ---- seeding
    def is_empty(self) -> bool:
        with self.conn() as c:
            return c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0

    def reset(self) -> None:
        with self.conn() as c, db.transaction(c):
            for table in ("clips", "footage", "ledger_entries", "scorecards", "submissions", "offers",
                          "campaigns", "influencers", "users"):
                c.execute(f"DELETE FROM {table}")

    def seed(self, users: list[User], influencers: list[Influencer], campaigns: list[Campaign],
             ledger: list[LedgerEntry]) -> None:
        with self.conn() as c, db.transaction(c):
            c.executemany("INSERT INTO users VALUES (?, ?, ?, ?, ?)",
                          [(u.id, u.role, u.displayName, u.email, u.avatarUrl) for u in users])
            c.executemany("INSERT INTO influencers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          [(i.id, i.userId, i.handle, i.platform, i.zone, db.dumps(i.tags), i.followers, i.avgViews,
                            i.engagementRatio, i.avatarUrl, db.cents(i.walletBalanceEur)) for i in influencers])
            c.executemany(
                "INSERT INTO campaigns VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [(k.id, k.brandId, k.orgName, k.logoUrl, k.title, k.description, k.websiteUrl, k.targetAudience,
                  db.dumps(k.tags), k.status, db.cents(k.budgetEur), db.cents(k.escrowRemainingEur),
                  db.cents(k.committedEur), k.maxVideos, k.maxVideosPerInfluencer, db.cents(k.payoutPerVideoEur),
                  k.rules.model_dump_json(), k.model_dump(mode="json")["createdAt"], k.model_dump(mode="json")["endsAt"])
                 for k in campaigns])
            c.executemany("INSERT INTO ledger_entries VALUES (?, ?, ?, ?, ?, ?, ?)",
                          [(e.id, e.campaignId, e.submissionId, e.influencerId, e.type, db.cents(e.amountEur),
                            e.model_dump(mode="json")["createdAt"]) for e in ledger])
