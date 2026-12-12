"""Local media helpers: MP4 duration and /media URL <-> uploads/ path. No external services."""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
from pathlib import Path


def _mvhd_duration(path: Path) -> float | None:
    """Reads the duration from the MP4 'moov/mvhd' box, without FFmpeg."""
    with path.open("rb") as f:
        size_total = path.stat().st_size

        def boxes(start: int, end: int):
            pos = start
            while pos + 8 <= end:
                f.seek(pos)
                size, kind = struct.unpack(">I4s", f.read(8))
                header = 8
                if size == 1:
                    size, header = struct.unpack(">Q", f.read(8))[0], 16
                elif size == 0:
                    size = end - pos
                if size < header:
                    return
                yield kind, pos + header, pos + size
                pos += size

        for kind, body, end in boxes(0, size_total):
            if kind != b"moov":
                continue
            for child, cbody, _ in boxes(body, end):
                if child != b"mvhd":
                    continue
                f.seek(cbody)
                version = f.read(1)[0]
                f.read(3)
                if version == 1:
                    f.read(16)
                    timescale, duration = struct.unpack(">IQ", f.read(12))
                else:
                    f.read(8)
                    timescale, duration = struct.unpack(">II", f.read(8))
                return duration / timescale if timescale else None
    return None


def duration_sec(path: Path) -> float | None:
    """Duration of a video in seconds via ffprobe if installed, otherwise from the MP4 header; None if unreadable."""
    if shutil.which("ffprobe"):
        try:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                                 capture_output=True, text=True, timeout=30)
            value = float(json.loads(out.stdout or "{}").get("format", {}).get("duration", 0))
            if value > 0:
                return value
        except (subprocess.SubprocessError, ValueError):
            pass
    try:
        value = _mvhd_duration(path)
    except (OSError, struct.error, IndexError):
        return None
    return value if value and value > 0 else None


def url_to_path(uploads_dir: Path, url: str) -> Path | None:
    """/media/x/y.mp4 -> uploads/x/y.mp4, only if it stays inside uploads/."""
    if not url.startswith("/media/"):
        return None
    path = (uploads_dir / url.removeprefix("/media/")).resolve()
    return path if path.is_relative_to(uploads_dir.resolve()) else None


def path_to_url(uploads_dir: Path, value: str) -> str:
    """Worker answers may give a disk path under uploads/; the web needs a /media URL."""
    if value.startswith("/media/") or value.startswith("http"):
        return value
    path = Path(value).resolve()
    root = uploads_dir.resolve()
    return f"/media/{path.relative_to(root).as_posix()}" if path.is_relative_to(root) else value
