"""Hook overlay burn-in and /render-clip handler (C5)."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import subprocess
import tempfile
import textwrap
import uuid
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

import config
from contracts.schemas import EventClip
from pipelines import reframe

logger = logging.getLogger(__name__)

FONT_PATH = config.WORKER_DIR / "assets" / "font.ttf"


@lru_cache(maxsize=1)
def supports_drawtext() -> bool:
    """Return True if the active FFmpeg binary supports the drawtext filter."""
    config.ensure_ffmpeg_on_path()
    try:
        out = subprocess.check_output(
            ["ffmpeg", "-hide_banner", "-filters"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
        return any(" drawtext " in line for line in out.splitlines())
    except Exception:
        return False


def _probe_video_info(video_path: Path) -> Tuple[float, int, int, bool]:
    config.ensure_ffmpeg_on_path()
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(video_path),
        ],
        text=True,
        timeout=15,
    )
    data = json.loads(out)
    dur = float(data.get("format", {}).get("duration") or 0.0)
    w, h = 720, 1280
    has_audio = False
    for st in data.get("streams", []):
        if st.get("codec_type") == "video":
            w = int(st.get("width") or w)
            h = int(st.get("height") or h)
        elif st.get("codec_type") == "audio":
            has_audio = True
    return dur, w, h, has_audio


def _wrap_hook_lines(text: str, max_chars: int = 22, max_lines: int = 3) -> List[str]:
    cleaned = " ".join((text or "").strip().split())
    if not cleaned:
        return []
    lines = textwrap.wrap(cleaned, width=max_chars, break_long_words=True)
    return lines[:max_lines]


def _escape_filter_path(path: Path) -> str:
    s = path.resolve().as_posix()
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def _burn_hook_drawtext_sync(
    clean_clip_path: Path,
    out_path: Path,
    lines: List[str],
    video_w: int,
    overlay_duration_sec: float,
) -> Path:
    config.ensure_ffmpeg_on_path()
    if not FONT_PATH.exists():
        raise FileNotFoundError(f"Bundled font missing at {FONT_PATH}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fontsize = max(24, min(52, int(round(video_w * 0.06))))

    fd, txt_name = tempfile.mkstemp(prefix="hypeup_hook_", suffix=".txt")
    os.close(fd)
    txt_path = Path(txt_name)
    try:
        txt_path.write_text("\n".join(lines), encoding="utf-8")
        vf = (
            f"drawtext=fontfile='{_escape_filter_path(FONT_PATH)}':"
            f"textfile='{_escape_filter_path(txt_path)}':"
            f"fontsize={fontsize}:fontcolor=white:"
            f"borderw=2:bordercolor=black@0.8:"
            f"box=1:boxcolor=black@0.68:boxborderw=20:"
            f"line_spacing=10:"
            f"x=(w-text_w)/2:y=h*0.15:"
            f"enable='between(t,0,{overlay_duration_sec:.2f})'"
        )
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(clean_clip_path),
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"FFmpeg drawtext failed: {proc.stderr[-400:]}")
        return out_path
    finally:
        txt_path.unlink(missing_ok=True)


def _burn_hook_pillow_overlay_sync(
    clean_clip_path: Path,
    out_path: Path,
    lines: List[str],
    video_w: int,
    video_h: int,
    overlay_duration_sec: float,
) -> Path:
    """Render wrapped UTF-8 hook onto a transparent RGBA PNG and composite via FFmpeg overlay."""
    config.ensure_ffmpeg_on_path()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fontsize = max(24, min(52, int(round(video_w * 0.06))))
    font = (
        ImageFont.truetype(str(FONT_PATH), fontsize)
        if FONT_PATH.exists()
        else ImageFont.load_default()
    )

    canvas = Image.new("RGBA", (video_w, video_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    line_heights: List[int] = []
    line_widths: List[int] = []
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=font)
        line_widths.append(bbox[2] - bbox[0])
        line_heights.append(max(fontsize, bbox[3] - bbox[1]))

    line_gap = 12
    pad_x = 28
    pad_y = 20
    text_block_w = max(line_widths) if line_widths else 100
    text_block_h = sum(line_heights) + line_gap * max(0, len(lines) - 1)
    pill_w = min(video_w - 40, text_block_w + pad_x * 2)
    pill_h = text_block_h + pad_y * 2
    pill_x1 = (video_w - pill_w) // 2
    pill_y1 = int(video_h * 0.14)
    pill_x2 = pill_x1 + pill_w
    pill_y2 = pill_y1 + pill_h

    draw.rounded_rectangle(
        [pill_x1, pill_y1, pill_x2, pill_y2],
        radius=22,
        fill=(12, 12, 16, 185),
    )

    y_cursor = pill_y1 + pad_y
    for idx, ln in enumerate(lines):
        lw = line_widths[idx]
        lh = line_heights[idx]
        tx = (video_w - lw) // 2
        draw.text((tx, y_cursor), ln, font=font, fill=(255, 255, 255, 255))
        y_cursor += lh + line_gap

    fd, png_name = tempfile.mkstemp(prefix="hypeup_overlay_", suffix=".png")
    os.close(fd)
    png_path = Path(png_name)
    try:
        canvas.save(png_path, format="PNG")
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(clean_clip_path),
                "-i",
                str(png_path),
                "-filter_complex",
                f"[0:v][1:v]overlay=0:0:enable='between(t,0,{overlay_duration_sec:.2f})'[vout]",
                "-map",
                "[vout]",
                "-map",
                "0:a?",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"FFmpeg PNG overlay failed: {proc.stderr[-400:]}")
        return out_path
    finally:
        png_path.unlink(missing_ok=True)


def burn_hook_overlay_sync(
    clean_clip_path: Path,
    out_path: Path,
    hook_text: Optional[str],
    overlay_duration_sec: float = 3.5,
    force_pillow: bool = False,
) -> Path:
    """Burn hook_text over the first 3.5s from clean_clip_path into out_path."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = _wrap_hook_lines(hook_text or "")
    if not lines:
        shutil.copy2(clean_clip_path, out_path)
        return out_path

    _, w, h, _ = _probe_video_info(clean_clip_path)
    if not force_pillow and supports_drawtext():
        try:
            return _burn_hook_drawtext_sync(clean_clip_path, out_path, lines, w, overlay_duration_sec)
        except Exception as exc:
            logger.warning("drawtext failed, falling back to Pillow PNG overlay: %s", exc)

    return _burn_hook_pillow_overlay_sync(clean_clip_path, out_path, lines, w, h, overlay_duration_sec)


async def burn_hook_overlay(
    clean_clip_path: Path,
    out_path: Path,
    hook_text: Optional[str],
    overlay_duration_sec: float = 3.5,
    force_pillow: bool = False,
) -> Path:
    return await asyncio.to_thread(
        burn_hook_overlay_sync,
        clean_clip_path,
        out_path,
        hook_text,
        overlay_duration_sec,
        force_pillow,
    )


async def render_clip(req) -> EventClip:
    """Handle POST /render-clip: re-render edited hook/trim from _clean.mp4 into a fresh file."""
    settings = config.get_settings()
    clips_dir = settings.uploads_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    clip: EventClip = req.clip
    footage_path = config.resolve_media_path(req.footagePath)
    clean_path = clips_dir / f"{clip.id}_clean.mp4"
    target_dur = float(clip.endSec) - float(clip.startSec)

    needs_clean_render = not clean_path.exists()
    if not needs_clean_render:
        try:
            existing_dur, _, _, _ = await asyncio.to_thread(_probe_video_info, clean_path)
            if abs(existing_dur - target_dur) > 0.35:
                needs_clean_render = True
        except Exception:
            needs_clean_render = True

    if needs_clean_render:
        if not footage_path.exists():
            raise FileNotFoundError(f"Source footage not found for render-clip: {footage_path}")
        _, src_w, src_h, has_audio = await asyncio.to_thread(_probe_video_info, footage_path)
        plan = reframe.choose_reframe_plan(
            src_w=src_w,
            src_h=src_h,
            aspect_ratio=clip.aspectRatio,
            mode=clip.mode,
        )
        await reframe.render_reframed_clip(
            footage_path=footage_path,
            start_sec=clip.startSec,
            end_sec=clip.endSec,
            out_clean_path=clean_path,
            plan=plan,
            has_audio=has_audio,
        )

    out_path = clips_dir / f"{clip.id}_v{uuid.uuid4().hex[:8]}.mp4"
    await burn_hook_overlay(
        clean_clip_path=clean_path,
        out_path=out_path,
        hook_text=clip.hookText,
    )
    return clip.model_copy(update={"clipUrl": config.to_media_url(out_path)})
