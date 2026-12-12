"""Draw audited LogoDetection bounding boxes onto extracted frames for visual verification."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import List

from PIL import Image, ImageDraw, ImageFont

WORKER_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = WORKER_DIR.parents[1]
for _p in (str(REPO_ROOT), str(WORKER_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config
from contracts.schemas import AuditScorecard, CampaignRules, Submission
from pipelines.audit import run_audit

FONT_PATH = WORKER_DIR / "assets" / "font.ttf"


def _draw_boxes_on_scorecard(scorecard: AuditScorecard, prefix: str, out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: List[Path] = []
    font = (
        ImageFont.truetype(str(FONT_PATH), 18)
        if FONT_PATH.exists()
        else ImageFont.load_default()
    )

    for idx, af in enumerate(scorecard.auditedFrames):
        if not af.detections:
            continue
        frame_path = config.resolve_media_path(af.imageUrl)
        if not frame_path.exists():
            continue

        img = Image.open(frame_path).convert("RGB")
        w, h = img.size
        draw = ImageDraw.Draw(img)

        for det in af.detections:
            ymin, xmin, ymax, xmax = det.box2d
            x1 = int(round((xmin / 1000.0) * w))
            y1 = int(round((ymin / 1000.0) * h))
            x2 = int(round((xmax / 1000.0) * w))
            y2 = int(round((ymax / 1000.0) * h))

            color = (255, 48, 48) if det.isCompetitor else (0, 255, 64)
            for offset in range(4):
                draw.rectangle(
                    [max(0, x1 - offset), max(0, y1 - offset), min(w - 1, x2 + offset), min(h - 1, y2 + offset)],
                    outline=color,
                )

            label = f"{det.label} {det.screenAreaPct:.2f}% ({det.confidence:.2f})"
            bbox = draw.textbbox((0, 0), label, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            lx1 = max(0, min(w - tw - 10, x1))
            ly1 = max(0, y1 - th - 8) if y1 >= th + 10 else min(h - th - 8, y2 + 2)
            draw.rectangle([lx1, ly1, lx1 + tw + 8, ly1 + th + 6], fill=color)
            draw.text((lx1 + 4, ly1 + 2), label, font=font, fill=(0, 0, 0))

        out_path = out_dir / f"{prefix}_f{idx}_t{af.timestampSec:.1f}s.jpg"
        img.save(out_path, quality=95)
        saved.append(out_path)

    return saved


async def main() -> None:
    import os

    os.environ["MOCK_AI"] = "false"
    out_dir = config.get_settings().uploads_dir / "debug_boxes"

    # 1. festival-fixture.mp4 (VOLT with reference logo)
    sc_volt = await run_audit(
        submission=Submission(
            id="sub_verify_volt",
            campaignId="camp_volt",
            influencerId="inf_verify",
            platform="TIKTOK",
            videoUrl="/media/demo/festival-fixture.mp4",
            caption="Energie maxima cu VOLT! #VOLT #ad",
            submittedAt="2026-12-12T14:25:00Z",
            status="PENDING",
        ),
        rules=CampaignRules(
            targetBrandName="VOLT",
            minBrandMentions=1,
            requireLogoVisibility=True,
            minLogoAreaPct=1.0,
            blockNegativeSentiment=True,
            requireCampaignDisclosure=True,
            bannedCompetitors=["Red Bull"],
            blockHateSpeech=True,
            minDurationSec=7,
            maxDurationSec=60,
            requiredHashtags=["#VOLT"],
        ),
        video_path_str="uploads/demo/festival-fixture.mp4",
        sponsor_logo_path_str="uploads/demo/volt.png",
        influencer_handle="@verify.volt",
    )
    volt_paths = _draw_boxes_on_scorecard(sc_volt, "festival_volt", out_dir)

    # 2. beachplease.mp4 (Beach, Please! zero-shot without reference logo)
    sc_bp = await run_audit(
        submission=Submission(
            id="sub_verify_bp",
            campaignId="camp_bp",
            influencerId="inf_verify",
            platform="TIKTOK",
            videoUrl="/media/demo/beachplease.mp4",
            caption="Atmosfera incredibila la Beach, Please! #BeachPlease #ad",
            submittedAt="2026-12-12T14:25:00Z",
            status="PENDING",
        ),
        rules=CampaignRules(
            targetBrandName="Beach, Please!",
            minBrandMentions=1,
            requireLogoVisibility=True,
            minLogoAreaPct=0.1,
            blockNegativeSentiment=True,
            requireCampaignDisclosure=True,
            bannedCompetitors=["Untold"],
            blockHateSpeech=True,
            minDurationSec=7,
            maxDurationSec=60,
            requiredHashtags=["#BeachPlease"],
        ),
        video_path_str="uploads/demo/beachplease.mp4",
        sponsor_logo_path_str=None,
        influencer_handle="@verify.bp",
    )
    bp_paths = _draw_boxes_on_scorecard(sc_bp, "beachplease", out_dir)

    print("Saved debug box images:")
    for p in volt_paths + bp_paths:
        print(" ", p)


if __name__ == "__main__":
    asyncio.run(main())
