"""Static 9:16 vertical reframing pipeline (C4) with Sponsor logo-aware crop and blur-pad fallback."""
from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence, Tuple

import config
from contracts.schemas import AspectRatio, ClipMode, ReframeMethod

logger = logging.getLogger(__name__)

_ASPECT_DIMS: dict[AspectRatio, Tuple[int, int]] = {
    "9:16": (720, 1280),
    "1:1": (720, 720),
    "16:9": (1280, 720),
}


@dataclass(frozen=True)
class ReframePlan:
    method: ReframeMethod
    filter_spec: str
    uses_filter_complex: bool
    dst_w: int
    dst_h: int
    crop_box_px: Optional[Tuple[int, int, int, int]] = None  # (x, y, w, h) in source pixels


def target_dimensions(aspect_ratio: AspectRatio) -> Tuple[int, int]:
    return _ASPECT_DIMS.get(aspect_ratio, (720, 1280))


def _even(value: int, minimum: int = 2) -> int:
    v = max(minimum, int(value))
    return v - (v % 2)


def _compute_crop_size(src_w: int, src_h: int, dst_w: int, dst_h: int) -> Tuple[int, int]:
    target_ratio = dst_w / dst_h
    src_ratio = src_w / max(1, src_h)
    if src_ratio > target_ratio:
        crop_h = _even(src_h)
        crop_w = min(_even(src_w), _even(int(round(crop_h * target_ratio))))
    else:
        crop_w = _even(src_w)
        crop_h = min(_even(src_h), _even(int(round(crop_w / target_ratio))))
    return crop_w, crop_h


def build_crop_filter(x: int, y: int, crop_w: int, crop_h: int, dst_w: int, dst_h: int) -> str:
    return f"crop={crop_w}:{crop_h}:{x}:{y},scale={dst_w}:{dst_h}:flags=lanczos,setsar=1"


def build_center_crop_filter(src_w: int, src_h: int, dst_w: int, dst_h: int) -> Tuple[str, Tuple[int, int, int, int]]:
    crop_w, crop_h = _compute_crop_size(src_w, src_h, dst_w, dst_h)
    x = max(0, (src_w - crop_w) // 2)
    y = max(0, (src_h - crop_h) // 2)
    return build_crop_filter(x, y, crop_w, crop_h, dst_w, dst_h), (x, y, crop_w, crop_h)


def build_fit_with_blur_filter(dst_w: int, dst_h: int) -> str:
    return (
        f"[0:v]split=2[bg][fg];"
        f"[bg]scale={dst_w}:{dst_h}:force_original_aspect_ratio=increase,"
        f"crop={dst_w}:{dst_h},gblur=sigma=24[bgb];"
        f"[fg]scale={dst_w}:{dst_h}:force_original_aspect_ratio=decrease[fgs];"
        f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1[vout]"
    )


def _norm_box_to_pixels(
    box2d: Sequence[int],
    src_w: int,
    src_h: int,
    pad_frac: float = 0.08,
) -> Tuple[int, int, int, int]:
    ymin, xmin, ymax, xmax = box2d
    x1 = (xmin / 1000.0) * src_w
    y1 = (ymin / 1000.0) * src_h
    x2 = (xmax / 1000.0) * src_w
    y2 = (ymax / 1000.0) * src_h
    bw = max(1.0, x2 - x1)
    bh = max(1.0, y2 - y1)
    px1 = max(0, int(round(x1 - bw * pad_frac)))
    py1 = max(0, int(round(y1 - bh * pad_frac)))
    px2 = min(src_w, int(round(x2 + bw * pad_frac)))
    py2 = min(src_h, int(round(y2 + bh * pad_frac)))
    return px1, py1, px2, py2


def choose_reframe_plan(
    src_w: int,
    src_h: int,
    aspect_ratio: AspectRatio = "9:16",
    mode: ClipMode = "HIGHLIGHTS",
    logo_box: Optional[Sequence[int]] = None,
    subject_box: Optional[Sequence[int]] = None,
) -> ReframePlan:
    """Choose static crop or fit-with-blur plan keeping target logo/subject visible."""
    dst_w, dst_h = target_dimensions(aspect_ratio)
    crop_w, crop_h = _compute_crop_size(src_w, src_h, dst_w, dst_h)

    if mode == "SPONSOR" and logo_box is not None and len(logo_box) == 4:
        lx1, ly1, lx2, ly2 = _norm_box_to_pixels(logo_box, src_w, src_h, pad_frac=0.08)
        logo_w = lx2 - lx1
        logo_h = ly2 - ly1
        if logo_w <= crop_w and logo_h <= crop_h:
            cx = (lx1 + lx2) // 2 - crop_w // 2
            cy = (ly1 + ly2) // 2 - crop_h // 2
            cx = max(0, min(src_w - crop_w, cx))
            cy = max(0, min(src_h - crop_h, cy))
            # Verify raw unpadded box is completely inside crop window
            raw_x1 = (logo_box[1] / 1000.0) * src_w
            raw_y1 = (logo_box[0] / 1000.0) * src_h
            raw_x2 = (logo_box[3] / 1000.0) * src_w
            raw_y2 = (logo_box[2] / 1000.0) * src_h
            if cx <= raw_x1 and raw_x2 <= (cx + crop_w) and cy <= raw_y1 and raw_y2 <= (cy + crop_h):
                return ReframePlan(
                    method="LOGO_AWARE_CROP",
                    filter_spec=build_crop_filter(cx, cy, crop_w, crop_h, dst_w, dst_h),
                    uses_filter_complex=False,
                    dst_w=dst_w,
                    dst_h=dst_h,
                    crop_box_px=(cx, cy, crop_w, crop_h),
                )
        # Cropping to 9:16 would clip the logo -> preserve entire frame with blurred padding
        return ReframePlan(
            method="FIT_BLUR_PAD",
            filter_spec=build_fit_with_blur_filter(dst_w, dst_h),
            uses_filter_complex=True,
            dst_w=dst_w,
            dst_h=dst_h,
            crop_box_px=None,
        )

    if subject_box is not None and len(subject_box) == 4:
        sx1, sy1, sx2, sy2 = _norm_box_to_pixels(subject_box, src_w, src_h, pad_frac=0.0)
        cx = max(0, min(src_w - crop_w, (sx1 + sx2) // 2 - crop_w // 2))
        cy = max(0, min(src_h - crop_h, (sy1 + sy2) // 2 - crop_h // 2))
        return ReframePlan(
            method="SUBJECT_CROP",
            filter_spec=build_crop_filter(cx, cy, crop_w, crop_h, dst_w, dst_h),
            uses_filter_complex=False,
            dst_w=dst_w,
            dst_h=dst_h,
            crop_box_px=(cx, cy, crop_w, crop_h),
        )

    center_vf, crop_px = build_center_crop_filter(src_w, src_h, dst_w, dst_h)
    return ReframePlan(
        method="CENTER_CROP",
        filter_spec=center_vf,
        uses_filter_complex=False,
        dst_w=dst_w,
        dst_h=dst_h,
        crop_box_px=crop_px,
    )


def render_reframed_clip_sync(
    footage_path: Path,
    start_sec: float,
    end_sec: float,
    out_clean_path: Path,
    plan: ReframePlan,
    has_audio: bool = True,
) -> Path:
    """Slice [start_sec, end_sec] and render a clean reframed H.264/AAC MP4."""
    config.ensure_ffmpeg_on_path()
    out_clean_path.parent.mkdir(parents=True, exist_ok=True)
    duration = max(0.5, float(end_sec) - float(start_sec))

    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{max(0.0, float(start_sec)):.3f}",
        "-i",
        str(footage_path),
        "-t",
        f"{duration:.3f}",
    ]

    if plan.uses_filter_complex:
        cmd.extend(["-filter_complex", plan.filter_spec, "-map", "[vout]"])
    else:
        cmd.extend(["-vf", plan.filter_spec, "-map", "0:v:0"])

    if has_audio:
        cmd.extend(["-map", "0:a?", "-c:a", "aac", "-b:a", "128k"])
    else:
        cmd.append("-an")

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_clean_path),
        ]
    )

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not out_clean_path.exists():
        raise RuntimeError(f"FFmpeg reframe failed: {proc.stderr[-500:]}")
    return out_clean_path


async def render_reframed_clip(
    footage_path: Path,
    start_sec: float,
    end_sec: float,
    out_clean_path: Path,
    plan: ReframePlan,
    has_audio: bool = True,
) -> Path:
    return await asyncio.to_thread(
        render_reframed_clip_sync,
        footage_path,
        start_sec,
        end_sec,
        out_clean_path,
        plan,
        has_audio,
    )


def _extract_mid_frame_sync(video_path: Path, out_jpg: Path, duration_sec: float) -> bool:
    config.ensure_ffmpeg_on_path()
    ts = max(0.2, duration_sec / 2.0)
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{ts:.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out_jpg),
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    return proc.returncode == 0 and out_jpg.exists() and out_jpg.stat().st_size > 0


async def recheck_exported_sponsor_logo(
    footage_path: Path,
    start_sec: float,
    end_sec: float,
    out_clean_path: Path,
    plan: ReframePlan,
    brand_name: str,
    sponsor_logo_path: Optional[Path] = None,
    has_audio: bool = True,
) -> ReframePlan:
    """In SPONSOR mode, verify the logo survived the 9:16 crop; fall back to FIT_BLUR_PAD if lost."""
    settings = config.get_settings()
    if settings.mock_ai or not settings.gemini_api_key or plan.method != "LOGO_AWARE_CROP":
        return plan

    fd, tmp_name = tempfile.mkstemp(prefix="hypeup_recheck_", suffix=".jpg")
    os.close(fd)
    tmp_jpg = Path(tmp_name)
    try:
        clip_dur = max(1.0, end_sec - start_sec)
        ok = await asyncio.to_thread(_extract_mid_frame_sync, out_clean_path, tmp_jpg, clip_dur)
        if not ok:
            return plan

        from adapters import gemini_adapter

        result = await gemini_adapter.audit_single_frame(
            frame_path=tmp_jpg,
            target_brand=brand_name,
            reference_logo_path=sponsor_logo_path,
            block_hate_speech=False,
        )
        has_target_logo = any(not d.isCompetitor for d in result.detections)
        if has_target_logo:
            return plan

        logger.info(
            "Sponsor logo '%s' lost in %s crop on %s; re-rendering with FIT_BLUR_PAD",
            brand_name,
            plan.method,
            out_clean_path.name,
        )
        fallback_plan = ReframePlan(
            method="FIT_BLUR_PAD",
            filter_spec=build_fit_with_blur_filter(plan.dst_w, plan.dst_h),
            uses_filter_complex=True,
            dst_w=plan.dst_w,
            dst_h=plan.dst_h,
            crop_box_px=None,
        )
        await render_reframed_clip(
            footage_path=footage_path,
            start_sec=start_sec,
            end_sec=end_sec,
            out_clean_path=out_clean_path,
            plan=fallback_plan,
            has_audio=has_audio,
        )
        return fallback_plan
    except Exception as exc:
        logger.warning("Sponsor logo re-check skipped due to error: %s", exc)
        return plan
    finally:
        tmp_jpg.unlink(missing_ok=True)
