"""Milestone M3: views re-check from cached post numbers, deadline expiry, hidden likes, fraud floor. No network."""
import json
import sqlite3
from datetime import timedelta

import httpx

from contracts.schemas import AuditScorecard

from hypeup_api import audit, clock

from .test_m1 import EVENT, auth, ledger, make, submit

TIKTOK_POST = "https://www.tiktok.com/@andrei.vibes/video/7400000000000000001"  # 1,200 -> 6,400 -> 12,800 views
INSTAGRAM_POST = "https://www.instagram.com/reel/SUNWAVE01/"                   # likes hidden; 800 -> 7,000 views
SLOW_POST = "https://www.tiktok.com/@maria.eats/video/7400000000000000003"      # 900 -> 1,500 views
CAPTION = "Energie toată noaptea la Sunwave cu VOLT! #VOLT #Sunwave #ad"


def post(client, user, url, platform="TIKTOK"):
    data = {"campaignId": EVENT, "platform": platform, "caption": CAPTION, "postUrl": url}
    response = client.post("/submissions", headers=auth(client, user), data={"data": json.dumps(data)},
                           files={"video": ("clip.mp4", b"\x00" * 64, "video/mp4")})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def views_rule(client, sub_id, user="usr_brand_volt"):
    card = client.get(f"/submissions/{sub_id}/scorecard", headers=auth(client, user)).json()
    return next(c for c in card["ruleChecks"] if c["ruleKey"] == "metrics_views"), card


def get(client, sub_id, user="usr_brand_volt"):
    return client.get(f"/submissions/{sub_id}", headers=auth(client, user)).json()


def test_views_grow_and_the_recheck_pays(tmp_path):
    client, _ = make(tmp_path)
    sub_id = post(client, "usr_inf_andrei", TIKTOK_POST)
    waiting = get(client, sub_id)
    assert waiting["status"] == "AWAITING_METRICS" and "payoutStatus" not in waiting
    deadline = clock.parse(waiting["metricsDeadline"])
    assert deadline == clock.parse(waiting["submittedAt"]) + timedelta(days=5)
    rule, card = views_rule(client, sub_id)
    assert rule["result"] == "WAITING" and rule["evidence"].startswith("1,200 views")
    assert ledger(client) == [("LOCK", 300.0)]

    after = client.post(f"/submissions/{sub_id}/recheck-metrics", headers=auth(client, "usr_brand_volt")).json()
    assert after["status"] == "VERIFIED" and after["payoutStatus"] == "PAID" and "metricsDeadline" not in after
    rule, card = views_rule(client, sub_id)
    assert rule["result"] == "PASSED" and card["metrics"]["views"] == 6400
    assert card["emvEur"] == 6400 / 1000 * 6 + 540 * 0.1 + 31  # 123.4
    assert (card["payoutGrossEur"], card["feeEur"], card["payoutReleasedEur"]) == (100.0, 10.0, 90.0)
    assert ledger(client) == [("LOCK", 300.0), ("RELEASE", 90.0), ("FEE", 10.0)]
    again = client.post(f"/submissions/{sub_id}/recheck-metrics", headers=auth(client, "usr_brand_volt"))
    assert again.status_code == 409 and again.json()["error"]["code"] == "NOT_WAITING"


def test_instagram_hidden_likes(tmp_path):
    client, _ = make(tmp_path)
    sub_id = post(client, "usr_inf_ioana", INSTAGRAM_POST, platform="INSTAGRAM")
    rule, card = views_rule(client, sub_id)
    assert rule["result"] == "WAITING" and "likes hidden" in rule["evidence"] and card["metrics"]["likes"] is None
    client.post(f"/submissions/{sub_id}/recheck-metrics", headers=auth(client, "usr_brand_volt"))
    rule, card = views_rule(client, sub_id)
    assert rule["result"] == "PASSED" and card["metrics"]["engagementRatio"] == round(90 / 7000, 4)


def test_deadline_passes_without_enough_views(tmp_path, monkeypatch):
    client, _ = make(tmp_path)
    sub_id = post(client, "usr_inf_maria", SLOW_POST)
    deadline = clock.parse(get(client, sub_id)["metricsDeadline"])
    monkeypatch.setattr(clock, "now", lambda: deadline + timedelta(minutes=1))
    expired = get(client, sub_id, "usr_inf_maria")  # any request runs the final check
    assert expired["status"] == "REJECTED"
    rule, _ = views_rule(client, sub_id)
    assert rule["result"] == "FAILED" and "still below 5,000 at the deadline" in rule["evidence"]
    assert ledger(client) == [("LOCK", 300.0)]


def test_unreadable_post_needs_review(tmp_path):
    client, _ = make(tmp_path)
    sub_id = post(client, "usr_inf_andrei", "https://www.tiktok.com/@andrei.vibes/video/1")
    assert get(client, sub_id)["status"] == "NEEDS_REVIEW"
    assert views_rule(client, sub_id)[0]["result"] == "ERROR"


def test_engagement_floor_flags_bought_views(tmp_path):
    client, app = make(tmp_path)
    with sqlite3.connect(app.state.settings.database_path) as c:
        rules = json.loads(c.execute("SELECT rules FROM campaigns WHERE id = ?", (EVENT,)).fetchone()[0])
        c.execute("UPDATE campaigns SET rules = ? WHERE id = ?", (json.dumps({**rules, "minEngagementRatio": 0.2}), EVENT))
    sub_id = post(client, "usr_inf_andrei", TIKTOK_POST)
    rule, card = views_rule(client, sub_id)
    assert get(client, sub_id)["status"] == "REJECTED" and rule["result"] == "FAILED"
    assert card["metrics"]["fraudSuspected"] is True


def test_only_the_owner_brand_rechecks(tmp_path):
    client, _ = make(tmp_path)
    sub_id = post(client, "usr_inf_andrei", TIKTOK_POST)
    assert client.post(f"/submissions/{sub_id}/recheck-metrics", headers=auth(client, "usr_brand_nordic")).status_code == 403
    assert client.post(f"/submissions/{sub_id}/recheck-metrics", headers=auth(client, "usr_inf_andrei")).status_code == 403


def test_worker_receives_the_metrics(tmp_path, monkeypatch):
    client, app = make(tmp_path, worker_mode="worker")
    sent = {}

    def fake_worker(url, json, timeout):
        sent.update(json)
        sub = app.state.store.get_submission(json["submission"]["id"])
        from contracts.schemas import PostMetrics
        card = audit.offline_scorecard(sub, app.state.store.get_campaign(EVENT), "@andrei.vibes", 0,
                                       PostMetrics.model_validate(json["metrics"]))
        return httpx.Response(200, json=card.model_dump(mode="json"), request=httpx.Request("POST", url))
    monkeypatch.setattr(audit.httpx, "post", fake_worker)
    sub_id = post(client, "usr_inf_andrei", TIKTOK_POST)
    assert sent["metrics"]["views"] == 1200 and sent["metrics"]["measuredAt"].endswith("Z")
    assert get(client, sub_id)["status"] == "AWAITING_METRICS"


def test_api_decides_views_even_if_the_worker_skips_it(tmp_path, monkeypatch):
    """The worker sees no metrics for an unreadable post and says SKIPPED; the api must not pay without the views check."""
    client, app = make(tmp_path, worker_mode="worker")

    def fake_worker(url, json, timeout):
        sub = app.state.store.get_submission(json["submission"]["id"])
        card = audit.offline_scorecard(sub, app.state.store.get_campaign(EVENT), "@maria.eats", 0).model_dump()
        card["ruleChecks"] = [dict(c, result="SKIPPED", evidence="no metrics") if c["ruleKey"] == "metrics_views" else c
                              for c in card["ruleChecks"]]
        card["status"] = "VERIFIED"
        return httpx.Response(200, json=AuditScorecard.model_validate(card).model_dump(mode="json"),
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(audit.httpx, "post", fake_worker)
    sub_id = post(client, "usr_inf_maria", "https://www.tiktok.com/@maria.eats/video/1")
    assert get(client, sub_id)["status"] == "NEEDS_REVIEW"
    assert views_rule(client, sub_id)[0]["result"] == "ERROR"
    assert ledger(client) == [("LOCK", 300.0)]
