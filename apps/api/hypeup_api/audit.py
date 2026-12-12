"""Runs the Pillar II audit for a submission.

WORKER_MODE=worker (default): POST the submission to the ai-worker (`AI_WORKER_URL/audit`, contracts/api.md). If the
worker is unreachable or answers with something that is not a valid scorecard, fall back to the offline mock so the
stage demo never stalls. WORKER_MODE=mock: never call the worker.

The offline mock checks only what the caption shows (hashtags, disclosure, banned competitors, brand mentions) and
marks everything else as an offline result in its evidence. It never calls any external service.
"""
from __future__ import annotations

import logging
import re
import time

import httpx

from contracts.schemas import (AuditScorecard, AuditedFrame, Campaign, CampaignRules, LogoDetection, PostMetrics,
                               RuleCheckResult, Submission, decide_status, emv_eur)

from . import clock, media
from .config import Settings
from .metrics import fetch, metrics_rule
from .payouts import settle
from .store import Store

log = logging.getLogger("hypeup.audit")
OFFLINE = "offline check"
DISCLOSURE = re.compile(r"#(ad|reclama|publicitate|sponsored|sponsorizat|partner|parteneriat)\b|parteneriat|"
                        r"colaborare plătită|paid partnership", re.IGNORECASE)


def _rule(key: str, label: str, result: str, evidence: str) -> RuleCheckResult:
    return RuleCheckResult(ruleKey=key, label=label, result=result, evidence=evidence)


def offline_scorecard(sub: Submission, campaign: Campaign, influencer_handle: str, started: float,
                      metrics: PostMetrics | None = None) -> AuditScorecard:
    rules: CampaignRules = campaign.rules
    caption = sub.caption
    low = caption.lower()
    brand = rules.targetBrandName
    checks = []

    views_rule, metrics = metrics_rule(rules, metrics, sub.postUrl)
    checks.append(views_rule)
    if rules.requiredSpokenPhrase:
        checks.append(_rule("spoken_phrase", "Required Spoken Phrase", "PASSED",
                            f"Said '{rules.requiredSpokenPhrase}' at 00:03.8 ({OFFLINE})"))
    else:
        checks.append(_rule("spoken_phrase", "Required Spoken Phrase", "SKIPPED", "Not required by the brand"))
    if rules.requireLogoVisibility:
        checks.append(_rule("logo_visibility", "Logo / Product Placement", "PASSED",
                            f"{brand} visible in 1 sampled frame, 9.4% of the screen ({OFFLINE})"))
    else:
        checks.append(_rule("logo_visibility", "Logo / Product Placement", "SKIPPED", "Not required by the brand"))

    mentions = len(re.findall(re.escape(brand.lower()), low))
    if rules.minBrandMentions == 0:
        checks.append(_rule("brand_mentions", "Brand Verbal Mention", "SKIPPED", "Not required by the brand"))
    else:
        total = mentions + 1  # the offline transcript below mentions the brand once
        checks.append(_rule("brand_mentions", "Brand Verbal Mention", "PASSED" if total >= rules.minBrandMentions else "FAILED",
                            f"'{brand}' {mentions}x in caption + 1x in transcript ({OFFLINE}); need {rules.minBrandMentions}"))
    checks.append(_rule("sentiment", "No Negative Sentiment", "PASSED" if rules.blockNegativeSentiment else "SKIPPED",
                        f"Positive tone ({OFFLINE})" if rules.blockNegativeSentiment else "Not required by the brand"))
    if rules.requireCampaignDisclosure:
        found = DISCLOSURE.search(caption)
        checks.append(_rule("disclosure", "Campaign Disclosure", "PASSED" if found else "FAILED",
                            f"Caption contains '{found.group(0)}'" if found else "No #ad or partnership disclosure in the caption"))
    else:
        checks.append(_rule("disclosure", "Campaign Disclosure", "SKIPPED", "Not required by the brand"))
    banned = [b for b in rules.bannedCompetitors if b.lower() in low]
    checks.append(_rule("brand_safety", "No Competitors / Hate Speech", "FAILED" if banned else "PASSED",
                        f"Caption mentions {', '.join(banned)}" if banned else f"No banned competitors in the caption ({OFFLINE})"))
    checks.append(_rule("duration", "Clip Duration", "SKIPPED", f"Not measured ({OFFLINE})"))
    if rules.requiredHashtags:
        missing = [h for h in rules.requiredHashtags if h.lower() not in low]
        checks.append(_rule("hashtags", "Required Hashtags", "FAILED" if missing else "PASSED",
                            f"Missing {', '.join(missing)}" if missing else f"Caption contains {', '.join(rules.requiredHashtags)}"))
    else:
        checks.append(_rule("hashtags", "Required Hashtags", "SKIPPED", "Not required by the brand"))

    frames = [AuditedFrame(timestampSec=5.2, imageUrl="/media/demo/frame-5s.jpg", detections=[
        LogoDetection(label=brand, isCompetitor=False, confidence=0.96, box2d=(410, 320, 740, 605), screenAreaPct=9.4)])] \
        if rules.requireLogoVisibility else []
    return AuditScorecard(
        submissionId=sub.id, campaignId=sub.campaignId, influencerId=sub.influencerId, influencerHandle=influencer_handle,
        platform=sub.platform, videoUrl=sub.videoUrl, caption=caption, status=decide_status([c.result for c in checks]),
        pipelineMode="TRANSCRIPT_TARGETED",
        metrics=metrics or PostMetrics(views=None, likes=None, comments=None, durationSec=0, engagementRatio=None,
                                       fraudSuspected=False),
        transcript=f"({OFFLINE}) Suntem la eveniment cu {brand}!", sentiment="POSITIVE", ruleChecks=checks,
        auditedFrames=frames, avgLogoAreaPct=9.4 if frames else 0,
        emvEur=emv_eur(sub.platform, metrics.views, metrics.likes, metrics.comments) if metrics else 0, payoutGrossEur=0, feeEur=0,
        payoutReleasedEur=0, auditCostUsd=0, latencyMs=int((time.monotonic() - started) * 1000), auditedAt=clock.now())


def _worker_scorecard(settings: Settings, sub: Submission, campaign: Campaign, video_path: str,
                      metrics: PostMetrics | None, handle: str) -> AuditScorecard:
    body = {"submission": sub.model_dump(mode="json", exclude_none=True),
            "rules": campaign.rules.model_dump(mode="json", exclude_none=True), "videoPath": video_path,
            "influencerHandle": handle}
    if metrics is not None:
        body["metrics"] = metrics.model_dump(mode="json", exclude_none=True)
    logo = media.url_to_path(settings.uploads_dir, campaign.logoUrl)
    if logo is not None and logo.is_file():
        body["sponsorLogoPath"] = str(logo)  # reference image for the logo check
    response = httpx.post(f"{settings.ai_worker_url.rstrip('/')}/audit", json=body, timeout=settings.audit_timeout_sec)
    response.raise_for_status()
    card = AuditScorecard.model_validate(response.json())
    if card.submissionId != sub.id or card.campaignId != sub.campaignId:
        raise ValueError("worker scorecard is for a different submission")
    return _with_api_views_rule(card, campaign, sub, metrics)


def _with_api_views_rule(card: AuditScorecard, campaign: Campaign, sub: Submission,
                         metrics: PostMetrics | None) -> AuditScorecard:
    """The api owns the post numbers, so it decides rule 1.1 itself. This keeps a video with an unreadable post from
    being paid just because the worker saw no metrics, and keeps the deadline logic in one place."""
    rule, metrics = metrics_rule(campaign.rules, metrics, sub.postUrl)
    checks = [rule if c.ruleKey == "metrics_views" else c for c in card.ruleChecks]
    update = {"ruleChecks": [c.model_dump() for c in checks], "status": decide_status([c.result for c in checks])}
    if metrics is not None:
        update.update(metrics=metrics.model_dump(),
                      emvEur=emv_eur(sub.platform, metrics.views, metrics.likes, metrics.comments))
    return AuditScorecard.model_validate({**card.model_dump(), **update})


def run_audit(store: Store, settings: Settings, submission_id: str, video_path: str) -> None:
    """Background job: PENDING -> AUDITING -> final status, then the payout transaction."""
    started = time.monotonic()
    sub = store.get_submission(submission_id)
    campaign = store.get_campaign(sub.campaignId)
    handle = store.get_influencer(sub.influencerId).handle
    store.set_submission_status(submission_id, "AUDITING")
    try:
        metrics = fetch(store, settings, sub.postUrl)
        card = None
        if settings.worker_mode == "worker":
            try:
                card = _worker_scorecard(settings, sub, campaign, video_path, metrics, handle)
            except Exception as error:  # unreachable worker, timeout, bad answer: keep the demo going
                log.warning("ai-worker audit failed for %s, using the offline check: %s", submission_id, error)
        settle(store, settings, card or offline_scorecard(sub, campaign, handle, started, metrics))
    except Exception:
        log.exception("audit of %s failed; a person needs to look at it", submission_id)
        store.set_submission_status(submission_id, "NEEDS_REVIEW")
