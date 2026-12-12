export type AccountRole = 'BRAND' | 'INFLUENCER';
export type AuditStatus = 'PENDING' | 'AUDITING' | 'VERIFIED' | 'REJECTED';
export type PipelineMode = 'TRANSCRIPT_TARGETED' | 'MUSIC_ONLY_FALLBACK';
export type OfferStatus = 'PENDING' | 'ACCEPTED' | 'DECLINED';
export type SocialPlatform = 'TIKTOK' | 'INSTAGRAM';
export type LedgerEntryType = 'LOCK' | 'FEE' | 'RELEASE' | 'REFUND';

// One predefined tag list shared by influencer profiles and events (Pillar III).
// PROVISIONAL contents: edit here and in schemas.py together.
export const TAGS = [
  'music', 'festival', 'nightlife', 'concerts', 'lifestyle', 'fashion', 'beauty', 'fitness',
  'sports', 'food', 'travel', 'tech', 'gaming', 'comedy', 'students', 'family',
] as const;
export type Tag = (typeof TAGS)[number];

// One key per Pillar II rule 1.1–1.9; every AuditScorecard has exactly one RuleCheckResult per key.
export const RULE_KEYS = [
  'metrics_views',   // 1.1 views, likes, comments + engagement ratio
  'spoken_phrase',   // 1.2 required phrase said
  'logo_visibility', // 1.3 logo / product placement
  'brand_mentions',  // 1.4 brand mentioned n times
  'sentiment',       // 1.5 sentiment
  'disclosure',      // 1.6 says the video is for the campaign
  'brand_safety',    // 1.7 no hate / extremism / banned competitors (video + caption)
  'duration',        // 1.8 clip duration
  'hashtags',        // 1.9 required hashtags in caption
] as const;
export type RuleKey = (typeof RULE_KEYS)[number];

export interface CampaignRules {
  minViews: number;
  minEngagementRatio: number; // (likes + comments) / views anti-fraud floor
  requiredSpokenPhrase?: string;
  targetBrandName: string;
  targetProductName?: string; // 1.3 product to match, best effort
  minBrandMentions: number;
  requireLogoVisibility: boolean;
  minLogoAreaPct: number;
  requirePositiveSentiment: boolean;
  requireCampaignDisclosure: boolean;
  bannedCompetitors: string[];
  blockHateSpeech: boolean;
  minDurationSec: number;
  maxDurationSec: number;
  requiredHashtags: string[];
  targetAudioTrack?: string;
}

// An event created by a brand (Pillar III). Only BRAND accounts create events.
export interface Campaign {
  id: string;
  orgName: string;
  logoUrl: string;
  title: string;
  description: string;
  websiteUrl: string;
  targetAudience?: string; // optional
  tags: Tag[];
  budgetEur: number;
  escrowRemainingEur: number;
  maxVideos: number;
  payoutPerVideoEur: number;
  rules: CampaignRules;
}

export interface Influencer {
  handle: string;
  platform: SocialPlatform;
  zone: string; // city
  tags: Tag[];
  followers: number;
  avgViews: number;
  engagementRatio: number;
  avatarUrl: string;
  walletBalanceEur: number; // simulated payouts received
}

export interface BlindOffer {
  id: string;
  campaignId: string;
  influencerHandle: string;
  influencerZone: string;
  offeredPayoutEur: number;
  message: string;
  status: OfferStatus;
  createdAt: string;
}

export interface LogoDetection {
  label: string;
  isCompetitor: boolean;
  confidence: number;
  box2d: [number, number, number, number]; // [ymin, xmin, ymax, xmax] normalized 0..1000
  screenAreaPct: number;
}

export interface AuditedFrame {
  timestampSec: number;
  imageUrl: string;
  detections: LogoDetection[];
}

export interface RuleCheckResult {
  ruleKey: RuleKey;
  label: string;
  passed: boolean;
  evidence: string;
}

// What an influencer sends to a campaign (Pillar II, requirement 2).
export interface Submission {
  id: string;
  campaignId: string;
  influencerHandle: string;
  videoUrl: string;
  postUrl?: string; // public TikTok/Instagram post, used for metrics
  caption: string; // checked by rules 1.7 and 1.9
  submittedAt: string;
  status: AuditStatus;
}

export interface AuditScorecard {
  submissionId: string;
  campaignId: string;
  influencerHandle: string;
  videoUrl: string;
  caption: string;
  status: AuditStatus;
  pipelineMode: PipelineMode;
  metrics: {
    views: number;
    likes: number;
    comments: number;
    durationSec: number;
    engagementRatio: number;
    fraudSuspected: boolean;
  };
  transcript: string;
  sentiment: 'POSITIVE' | 'NEUTRAL' | 'NEGATIVE';
  ruleChecks: RuleCheckResult[];
  auditedFrames: AuditedFrame[];
  avgLogoAreaPct: number;
  emvEur: number;
  payoutReleasedEur: number;
  auditCostUsd: number;
  latencyMs: number;
}

export interface EventClip {
  id: string;
  campaignId: string;
  title: string;
  reasonTag: 'CROWD_PEAK' | 'SPONSOR_VISIBLE' | 'CHORUS_DROP' | 'FIREWORKS';
  startSec: number;
  endSec: number;
  clipUrl: string;
}

export interface OrganicLead {
  id: string;
  handle: string;
  platform: SocialPlatform;
  videoUrl: string;
  views: number;
  likes: number;
  comments: number;
  estimatedMissedEur: number;
  suggestedInviteText: string;
}

// Simulated held-funds ledger (Pillar II). One row per money movement; shown in the UI transactions table.
// LOCK: budget held when the event is created. FEE: platform commission charged on top at creation.
// RELEASE: payout to an influencer when a submission is VERIFIED (at most one per submission).
// REFUND: unused budget returned to the brand when the event closes.
export interface LedgerEntry {
  id: string;
  campaignId: string;
  submissionId?: string; // RELEASE only
  influencerHandle?: string; // RELEASE only
  type: LedgerEntryType;
  amountEur: number;
  createdAt: string;
}
