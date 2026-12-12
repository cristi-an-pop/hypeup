from typing import List, Literal, Optional, Tuple, get_args
from pydantic import BaseModel

AccountRole = Literal["BRAND", "INFLUENCER"]
AuditStatus = Literal["PENDING", "AUDITING", "VERIFIED", "REJECTED"]
PipelineMode = Literal["TRANSCRIPT_TARGETED", "MUSIC_ONLY_FALLBACK"]
OfferStatus = Literal["PENDING", "ACCEPTED", "DECLINED"]
SocialPlatform = Literal["TIKTOK", "INSTAGRAM"]
LedgerEntryType = Literal["LOCK", "FEE", "RELEASE", "REFUND"]

# One predefined tag list shared by influencer profiles and events (Pillar III).
# PROVISIONAL contents: edit here and in types.ts together.
Tag = Literal[
    "music", "festival", "nightlife", "concerts", "lifestyle", "fashion", "beauty", "fitness",
    "sports", "food", "travel", "tech", "gaming", "comedy", "students", "family",
]
TAGS: List[str] = list(get_args(Tag))

# One key per Pillar II rule 1.1-1.9; every AuditScorecard has exactly one RuleCheckResult per key.
RuleKey = Literal[
    "metrics_views",    # 1.1 views, likes, comments + engagement ratio
    "spoken_phrase",    # 1.2 required phrase said
    "logo_visibility",  # 1.3 logo / product placement
    "brand_mentions",   # 1.4 brand mentioned n times
    "sentiment",        # 1.5 sentiment
    "disclosure",       # 1.6 says the video is for the campaign
    "brand_safety",     # 1.7 no hate / extremism / banned competitors (video + caption)
    "duration",         # 1.8 clip duration
    "hashtags",         # 1.9 required hashtags in caption
]
RULE_KEYS: List[str] = list(get_args(RuleKey))


class CampaignRules(BaseModel):
    minViews: int = 5000
    minEngagementRatio: float = 0.015
    requiredSpokenPhrase: Optional[str] = None
    targetBrandName: str
    targetProductName: Optional[str] = None  # 1.3 product to match, best effort
    minBrandMentions: int = 1
    requireLogoVisibility: bool = True
    minLogoAreaPct: float = 2.0
    requirePositiveSentiment: bool = True
    requireCampaignDisclosure: bool = True
    bannedCompetitors: List[str] = []
    blockHateSpeech: bool = True
    minDurationSec: int = 7
    maxDurationSec: int = 60
    requiredHashtags: List[str] = []
    targetAudioTrack: Optional[str] = None


class Campaign(BaseModel):
    """An event created by a brand (Pillar III). Only BRAND accounts create events."""
    id: str
    orgName: str
    logoUrl: str
    title: str
    description: str
    websiteUrl: str
    targetAudience: Optional[str] = None
    tags: List[Tag]
    budgetEur: float
    escrowRemainingEur: float
    maxVideos: int
    payoutPerVideoEur: float
    rules: CampaignRules


class Influencer(BaseModel):
    handle: str
    platform: SocialPlatform
    zone: str  # city
    tags: List[Tag]
    followers: int
    avgViews: int
    engagementRatio: float
    avatarUrl: str
    walletBalanceEur: float = 0.0  # simulated payouts received


class BlindOffer(BaseModel):
    id: str
    campaignId: str
    influencerHandle: str
    influencerZone: str
    offeredPayoutEur: float
    message: str
    status: OfferStatus
    createdAt: str


class LogoDetection(BaseModel):
    label: str
    isCompetitor: bool
    confidence: float
    box2d: Tuple[int, int, int, int]  # [ymin, xmin, ymax, xmax] in 0..1000
    screenAreaPct: float


class AuditedFrame(BaseModel):
    timestampSec: float
    imageUrl: str
    detections: List[LogoDetection]


class RuleCheckResult(BaseModel):
    ruleKey: RuleKey
    label: str
    passed: bool
    evidence: str


class VideoMetrics(BaseModel):
    views: int
    likes: int
    comments: int
    durationSec: float
    engagementRatio: float
    fraudSuspected: bool


class Submission(BaseModel):
    """What an influencer sends to a campaign (Pillar II, requirement 2)."""
    id: str
    campaignId: str
    influencerHandle: str
    videoUrl: str
    postUrl: Optional[str] = None  # public TikTok/Instagram post, used for metrics
    caption: str  # checked by rules 1.7 and 1.9
    submittedAt: str
    status: AuditStatus


class AuditScorecard(BaseModel):
    submissionId: str
    campaignId: str
    influencerHandle: str
    videoUrl: str
    caption: str
    status: AuditStatus
    pipelineMode: PipelineMode
    metrics: VideoMetrics
    transcript: str
    sentiment: Literal["POSITIVE", "NEUTRAL", "NEGATIVE"]
    ruleChecks: List[RuleCheckResult]
    auditedFrames: List[AuditedFrame]
    avgLogoAreaPct: float
    emvEur: float
    payoutReleasedEur: float
    auditCostUsd: float
    latencyMs: int


class EventClip(BaseModel):
    id: str
    campaignId: str
    title: str
    reasonTag: Literal["CROWD_PEAK", "SPONSOR_VISIBLE", "CHORUS_DROP", "FIREWORKS"]
    startSec: float
    endSec: float
    clipUrl: str


class OrganicLead(BaseModel):
    id: str
    handle: str
    platform: SocialPlatform
    videoUrl: str
    views: int
    likes: int
    comments: int
    estimatedMissedEur: float
    suggestedInviteText: str


class LedgerEntry(BaseModel):
    """Simulated held-funds ledger row (Pillar II).

    LOCK: budget held when the event is created. FEE: platform commission charged on top at creation.
    RELEASE: payout to an influencer when a submission is VERIFIED (at most one per submission).
    REFUND: unused budget returned to the brand when the event closes.
    """
    id: str
    campaignId: str
    submissionId: Optional[str] = None  # RELEASE only
    influencerHandle: Optional[str] = None  # RELEASE only
    type: LedgerEntryType
    amountEur: float
    createdAt: str
