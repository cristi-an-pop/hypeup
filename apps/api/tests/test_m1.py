"""Milestone M1: events, submissions, the audit (offline check or a faked worker), payouts and the ledger.

No test reaches the network: WORKER_MODE is "mock", and worker-mode tests replace httpx.post with a fake.
"""
import json
import sqlite3
import struct
from datetime import timedelta
from decimal import Decimal

import httpx
import pytest
from fastapi.testclient import TestClient

from contracts.schemas import AuditScorecard
from hypeup_api import audit, clock
from hypeup_api.config import Settings
from hypeup_api.main import create_app
from hypeup_api.payouts import settle

EVENT = "cmp_sunwave_volt"
GOOD_CAPTION = "Energie toată noaptea la Sunwave cu VOLT! #VOLT #Sunwave #ad"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def mp4(seconds: float) -> bytes:
    """Smallest MP4 the api's duration reader accepts: ftyp + moov/mvhd (version 0, timescale 1000)."""
    ftyp = struct.pack(">I4s4sI4s", 20, b"ftyp", b"isom", 0, b"isom")
    mvhd_body = bytes(4) + struct.pack(">IIII", 0, 0, 1000, int(seconds * 1000)) + bytes(80)
    mvhd = struct.pack(">I4s", 8 + len(mvhd_body), b"mvhd") + mvhd_body
    moov = struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd
    return ftyp + moov


MP4 = mp4(24)


def make(tmp_path, **overrides):
    options = dict(database_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads", token_secret="test",
                   worker_mode="mock", platform_fee_pct=Decimal("10"))
    settings = Settings(**{**options, **overrides})
    app = create_app(settings)
    return TestClient(app), app


@pytest.fixture()
def client(tmp_path):
    return make(tmp_path)[0]


def auth(client, user_id):
    token = client.post("/auth/login", json={"userId": user_id}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def submit(client, user_id, caption=GOOD_CAPTION, event=EVENT, platform="TIKTOK", offer_id=None, filename="clip.mp4"):
    data = {"campaignId": event, "platform": platform, "caption": caption}
    if offer_id:
        data["offerId"] = offer_id
    return client.post("/submissions", headers=auth(client, user_id), data={"data": json.dumps(data)},
                       files={"video": (filename, MP4, "video/mp4")})


def event(client, user="usr_brand_volt", event_id=EVENT):
    return client.get(f"/campaigns/{event_id}", headers=auth(client, user)).json()


def ledger(client, user="usr_brand_volt", event_id=EVENT):
    return [(e["type"], e["amountEur"]) for e in
            client.get(f"/campaigns/{event_id}/ledger", headers=auth(client, user)).json()]


def new_event_payload(**changes):
    payload = {"title": "Nordic Brew at Jazz Nights", "description": "Coffee and jazz", "websiteUrl": "https://example.com",
               "tags": ["music", "lifestyle"], "maxVideos": 2, "payoutPerVideoEur": 50.5,
               "endsAt": clock.iso(clock.now() + timedelta(days=3)), "rules": {"targetBrandName": "Nordic Brew"}}
    return {**payload, **changes}


# ---- events
def test_brand_creates_event_with_held_budget(client):
    response = client.post("/campaigns", headers=auth(client, "usr_brand_nordic"),
                           data={"data": json.dumps(new_event_payload())}, files={"logo": ("logo.png", PNG, "image/png")})
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["budgetEur"] == 101.0 and created["escrowRemainingEur"] == 101.0 and created["committedEur"] == 0
    assert created["orgName"] == "Nordic Brew Coffee" and created["logoUrl"].startswith("/media/logos/")
    assert ledger(client, "usr_brand_nordic", created["id"]) == [("LOCK", 101.0)]
    assert client.get(created["logoUrl"]).status_code == 200


@pytest.mark.parametrize("user,changes,files,status,code", [
    ("usr_inf_andrei", {}, None, 403, "FORBIDDEN"),
    ("usr_brand_nordic", {"endsAt": "2020-01-01T00:00:00Z"}, None, 400, "BAD_REQUEST"),
    ("usr_brand_nordic", {"tags": ["not-a-tag"]}, None, 422, "VALIDATION_ERROR"),
    ("usr_brand_nordic", {"payoutPerVideoEur": 10.555}, None, 422, "VALIDATION_ERROR"),
    ("usr_brand_nordic", {}, {"logo": ("logo.svg", b"<svg/>", "image/svg+xml")}, 400, "UNSUPPORTED_FILE"),
])
def test_bad_event_requests(client, user, changes, files, status, code):
    response = client.post("/campaigns", headers=auth(client, user), data={"data": json.dumps(new_event_payload(**changes))},
                           files=files or {"logo": ("logo.png", PNG, "image/png")})
    assert response.status_code == status and response.json()["error"]["code"] == code


def test_other_brand_cannot_see_ledger(client):
    response = client.get(f"/campaigns/{EVENT}/ledger", headers=auth(client, "usr_brand_nordic"))
    assert response.status_code == 403


def test_edit_that_needs_more_money_is_refused(client):
    response = client.patch(f"/campaigns/{EVENT}", headers=auth(client, "usr_brand_volt"), json={"payoutPerVideoEur": 150})
    assert response.status_code == 409
    assert response.json()["error"] == {"code": "BUDGET_EXHAUSTED", "message": "Not enough free money for this change: top up first",
                                        "details": {"freeEur": 300.0, "neededEur": 450.0}}
    ok = client.patch(f"/campaigns/{EVENT}", headers=auth(client, "usr_brand_volt"), json={"maxVideos": 2})
    assert ok.status_code == 200 and ok.json()["maxVideos"] == 2


def test_close_refunds_and_blocks_new_videos(client):
    closed = client.post(f"/campaigns/{EVENT}/close", headers=auth(client, "usr_brand_volt")).json()
    assert closed["status"] == "CLOSED" and closed["escrowRemainingEur"] == 0
    assert ledger(client) == [("LOCK", 300.0), ("REFUND", 300.0)]
    assert submit(client, "usr_inf_andrei").json()["error"]["code"] == "EVENT_CLOSED"


def test_event_closes_itself_at_end_date(client, monkeypatch):
    later = clock.parse(event(client)["endsAt"]) + timedelta(minutes=1)
    monkeypatch.setattr(clock, "now", lambda: later)
    assert event(client)["status"] == "CLOSED"
    assert ledger(client)[-1] == ("REFUND", 300.0)


# ---- submissions and payout
def test_verified_video_is_paid_once_with_fee(client):
    response = submit(client, "usr_inf_andrei")
    assert response.status_code == 201 and response.json()["status"] == "PENDING"
    sub_id = response.json()["id"]
    sub = client.get(f"/submissions/{sub_id}", headers=auth(client, "usr_inf_andrei")).json()
    assert sub["status"] == "VERIFIED" and sub["payoutStatus"] == "PAID"
    card = client.get(f"/submissions/{sub_id}/scorecard", headers=auth(client, "usr_brand_volt")).json()
    AuditScorecard.model_validate(card)
    assert (card["payoutGrossEur"], card["feeEur"], card["payoutReleasedEur"]) == (100.0, 10.0, 90.0)
    assert ledger(client) == [("LOCK", 300.0), ("RELEASE", 90.0), ("FEE", 10.0)]
    assert event(client)["escrowRemainingEur"] == 200.0
    me = client.get("/me", headers=auth(client, "usr_inf_andrei")).json()
    assert me["influencer"]["walletBalanceEur"] == 90.0
    wallet = client.get("/influencers/me/ledger", headers=auth(client, "usr_inf_andrei")).json()
    assert [(e["type"], e["amountEur"]) for e in wallet] == [("RELEASE", 90.0)]


def test_missing_hashtag_is_rejected_without_money(client):
    sub_id = submit(client, "usr_inf_andrei", caption="Energie la Sunwave cu VOLT! #ad").json()["id"]
    sub = client.get(f"/submissions/{sub_id}", headers=auth(client, "usr_inf_andrei")).json()
    assert sub["status"] == "REJECTED" and "payoutStatus" not in sub
    card = client.get(f"/submissions/{sub_id}/scorecard", headers=auth(client, "usr_inf_andrei")).json()
    assert {c["ruleKey"]: c["result"] for c in card["ruleChecks"]}["hashtags"] == "FAILED"
    assert ledger(client) == [("LOCK", 300.0)]


def test_per_influencer_limit_and_used_up_budget(client):
    statuses = []
    for user in ["usr_inf_andrei", "usr_inf_andrei", "usr_inf_vlad", "usr_inf_maria", "usr_inf_elena"]:
        sub_id = submit(client, user).json()["id"]
        statuses.append(client.get(f"/submissions/{sub_id}", headers=auth(client, user)).json()["payoutStatus"])
    assert statuses == ["PAID", "LIMIT_REACHED", "PAID", "PAID", "AWAITING_BUDGET"]
    assert event(client)["escrowRemainingEur"] == 0
    assert [t for t, _ in ledger(client)].count("RELEASE") == 3


def test_settle_twice_pays_once(tmp_path):
    client, app = make(tmp_path)
    sub_id = submit(client, "usr_inf_andrei").json()["id"]
    store, settings = app.state.store, app.state.settings
    card = store.get_scorecard(sub_id)
    settle(store, settings, card)
    with sqlite3.connect(settings.database_path) as c:
        c.execute("UPDATE submissions SET status = 'AUDITING', payout_status = NULL WHERE id = ?", (sub_id,))  # pretend unsettled
    settle(store, settings, card)  # the scorecard row and the unique RELEASE index both stop a second payment
    assert [t for t, _ in ledger(client)].count("RELEASE") == 1
    assert event(client)["escrowRemainingEur"] == 200.0


def test_accepted_offer_pays_its_own_price(tmp_path):
    client, app = make(tmp_path)
    with sqlite3.connect(app.state.settings.database_path) as c:  # offers are sent in M2; insert one directly
        c.execute("INSERT INTO offers (id, campaign_id, influencer_id, offered_cents, message, status, created_at) "
                  "VALUES ('off_1', ?, 'inf_andrei_tiktok', 15000, 'Hi', 'ACCEPTED', '2026-12-12T10:00:00Z')", (EVENT,))
        c.execute("UPDATE campaigns SET committed_cents = 15000 WHERE id = ?", (EVENT,))
    sub_id = submit(client, "usr_inf_andrei", offer_id="off_1").json()["id"]
    card = client.get(f"/submissions/{sub_id}/scorecard", headers=auth(client, "usr_inf_andrei")).json()
    assert (card["payoutGrossEur"], card["feeEur"], card["payoutReleasedEur"]) == (150.0, 15.0, 135.0)
    after = event(client)
    assert after["escrowRemainingEur"] == 150.0 and after["committedEur"] == 0
    again = submit(client, "usr_inf_andrei", offer_id="off_1")  # the offer was for one video and it is paid
    assert again.status_code == 409 and again.json()["error"]["code"] == "OFFER_COMPLETED"
    other = submit(client, "usr_inf_vlad", offer_id="off_1")
    assert other.json()["error"]["code"] == "OFFER_NOT_ACCEPTED"


def test_waiting_for_views_sets_deadline(tmp_path):
    client, app = make(tmp_path)
    store, settings = app.state.store, app.state.settings
    sub_id = submit(client, "usr_inf_andrei").json()["id"]
    with sqlite3.connect(settings.database_path) as c:
        c.execute("DELETE FROM scorecards")
        c.execute("UPDATE submissions SET status = 'AUDITING', payout_status = NULL WHERE id = ?", (sub_id,))
        c.execute("DELETE FROM ledger_entries WHERE type != 'LOCK'")
        c.execute("UPDATE campaigns SET escrow_remaining_cents = 30000")
    base = audit.offline_scorecard(store.get_submission(sub_id), store.get_campaign(EVENT), "@andrei.vibes", 0)
    checks = [dict(c.model_dump(), result="WAITING") if c.ruleKey == "metrics_views" else c.model_dump()
              for c in base.ruleChecks]
    waiting = AuditScorecard.model_validate({**base.model_dump(), "ruleChecks": checks, "status": "AWAITING_METRICS"})
    sub = settle(store, settings, waiting)
    assert sub.status == "AWAITING_METRICS" and sub.payoutStatus is None
    expected = min(sub.submittedAt + timedelta(days=5), store.get_campaign(EVENT).endsAt)
    assert sub.metricsDeadline == expected
    assert ledger(client) == [("LOCK", 300.0)]


def test_wrong_file_type_and_privacy(client):
    bad = submit(client, "usr_inf_andrei", filename="clip.mov")
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "UNSUPPORTED_FILE"
    sub_id = submit(client, "usr_inf_andrei").json()["id"]
    assert client.get(f"/submissions/{sub_id}", headers=auth(client, "usr_inf_vlad")).status_code == 403
    assert client.get(f"/submissions/{sub_id}", headers=auth(client, "usr_brand_nordic")).status_code == 403
    assert submit(client, "usr_inf_andrei", platform="INSTAGRAM").json()["error"]["code"] == "BAD_REQUEST"


# ---- worker mode, with a fake worker (no network)
def test_unreachable_worker_sends_the_video_to_review_not_payment(tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise httpx.ConnectError("worker down")
    monkeypatch.setattr(audit.httpx, "post", refuse)
    client, _ = make(tmp_path, worker_mode="worker")
    sub_id = submit(client, "usr_inf_andrei").json()["id"]
    assert client.get(f"/submissions/{sub_id}", headers=auth(client, "usr_inf_andrei")).json()["status"] == "NEEDS_REVIEW"
    card = client.get(f"/submissions/{sub_id}/scorecard", headers=auth(client, "usr_brand_volt")).json()
    results = {c["ruleKey"]: c["result"] for c in card["ruleChecks"]}
    assert results["logo_visibility"] == "ERROR" and results["hashtags"] == "PASSED"  # caption rules still checked
    assert ledger(client) == [("LOCK", 300.0)]
    approved = client.post(f"/submissions/{sub_id}/review", headers=auth(client, "usr_brand_volt"), json={"approve": True})
    assert approved.json()["status"] == "VERIFIED" and approved.json()["payoutStatus"] == "PAID"
    assert ledger(client) == [("LOCK", 300.0), ("RELEASE", 90.0), ("FEE", 10.0)]


def test_worker_result_is_used(tmp_path, monkeypatch):
    client, app = make(tmp_path, worker_mode="worker")
    sent = {}

    def fake_worker(url, json, timeout):
        sent.update(url=url, body=json)
        sub = app.state.store.get_submission(json["submission"]["id"])
        card = audit.offline_scorecard(sub, app.state.store.get_campaign(EVENT), "@andrei.vibes", 0).model_dump()
        card["ruleChecks"] = [dict(c, result="FAILED", evidence="Red Bull can visible") if c["ruleKey"] == "brand_safety"
                              else c for c in card["ruleChecks"]]
        card["status"] = "REJECTED"
        return httpx.Response(200, json=AuditScorecard.model_validate(card).model_dump(mode="json"),
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(audit.httpx, "post", fake_worker)
    sub_id = submit(client, "usr_inf_andrei").json()["id"]
    assert sent["url"].endswith("/audit")
    assert set(sent["body"]) == {"submission", "rules", "videoPath", "influencerHandle"}  # no logo file in tests
    assert sent["body"]["influencerHandle"] == "@andrei.vibes"
    assert client.get(f"/submissions/{sub_id}", headers=auth(client, "usr_inf_andrei")).json()["status"] == "REJECTED"
    assert ledger(client) == [("LOCK", 300.0)]
