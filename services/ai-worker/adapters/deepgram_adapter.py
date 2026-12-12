"""Deepgram Nova-3 speech-to-text adapter with FFmpeg audio extraction."""
from __future__ import annotations

import asyncio
import os
import subprocess
import tempfile
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import List, Optional, Tuple

import httpx

import config

DEEPGRAM_LISTEN_URL = "https://api.deepgram.com/v1/listen"
# Deepgram Nova-3 pre-recorded rates (USD / min)
_COST_PER_MIN_MULTI = 0.0052
_COST_PER_MIN_MONO = 0.0043

_DISCLOSURE_TERMS = (
    "parteneriat platit",
    "in parteneriat cu",
    "campania oficiala",
    "paid partnership",
    "sponsored by",
    "reclama",
    "publicitate",
    "sponsorizat",
    "sponsored",
    "advertisement",
    "ad",
)


@dataclass(frozen=True)
class TranscriptWord:
    word: str
    start: float
    end: float
    confidence: float


@dataclass(frozen=True)
class TranscriptResult:
    transcript: str
    words: List[TranscriptWord]
    duration_sec: float
    cost_usd: float
    has_audio: bool
    language: str


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in stripped)
    return " ".join(cleaned.split())


def _has_audio_stream(video_path: Path) -> bool:
    config.ensure_ffmpeg_on_path()
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=codec_type",
            "-of",
            "csv=p=0",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _probe_duration(video_path: Path) -> float:
    config.ensure_ffmpeg_on_path()
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        return float(proc.stdout.strip())
    return 0.0


def _extract_wav(video_path: Path, out_wav: Path) -> None:
    config.ensure_ffmpeg_on_path()
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "wav",
            str(out_wav),
        ],
        capture_output=True,
        text=True,
        timeout=45,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg audio extraction failed: {proc.stderr[-300:]}")


async def transcribe_video(
    video_path: Path,
    language: str = "multi",
    api_key: Optional[str] = None,
) -> TranscriptResult:
    """Extract audio from video_path and transcribe with Deepgram Nova-3."""
    settings = config.get_settings()
    key = (api_key or settings.deepgram_api_key).strip()
    if not key:
        raise RuntimeError("DEEPGRAM_API_KEY is not configured")
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    has_audio = await asyncio.to_thread(_has_audio_stream, video_path)
    duration_sec = await asyncio.to_thread(_probe_duration, video_path)
    if not has_audio:
        return TranscriptResult(
            transcript="",
            words=[],
            duration_sec=duration_sec,
            cost_usd=0.0,
            has_audio=False,
            language="none",
        )

    fd, tmp_name = tempfile.mkstemp(prefix="hypeup_audio_", suffix=".wav")
    os.close(fd)
    tmp_wav = Path(tmp_name)
    try:
        await asyncio.to_thread(_extract_wav, video_path, tmp_wav)
        audio_bytes = tmp_wav.read_bytes()
    finally:
        tmp_wav.unlink(missing_ok=True)

    params = {
        "model": "nova-3",
        "language": language,
        "smart_format": "true",
        "punctuate": "true",
    }
    headers = {
        "Authorization": f"Token {key}",
        "Content-Type": "audio/wav",
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            DEEPGRAM_LISTEN_URL,
            params=params,
            headers=headers,
            content=audio_bytes,
        )
        response.raise_for_status()
        payload = response.json()

    channels = payload.get("results", {}).get("channels", [])
    alt = channels[0].get("alternatives", [{}])[0] if channels else {}
    transcript = (alt.get("transcript") or "").strip()
    raw_words = alt.get("words") or []
    words = [
        TranscriptWord(
            word=str(w.get("punctuated_word") or w.get("word") or ""),
            start=float(w.get("start") or 0.0),
            end=float(w.get("end") or 0.0),
            confidence=float(w.get("confidence") or 0.0),
        )
        for w in raw_words
    ]
    meta_duration = payload.get("metadata", {}).get("duration")
    actual_duration = float(meta_duration) if meta_duration is not None else duration_sec
    rate_per_min = _COST_PER_MIN_MONO if language == "ro" else _COST_PER_MIN_MULTI
    cost_usd = round((actual_duration / 60.0) * rate_per_min, 6)

    return TranscriptResult(
        transcript=transcript,
        words=words,
        duration_sec=actual_duration,
        cost_usd=cost_usd,
        has_audio=True,
        language=language,
    )


def is_music_only(result: TranscriptResult) -> bool:
    """Return True when fewer than 5 words are transcribed (music-only fallback)."""
    return len(result.words) < 5


def find_phrase_match(
    result: TranscriptResult,
    phrase: str,
    threshold: float = 0.78,
) -> Optional[Tuple[str, float]]:
    """Fuzzy, diacritic-insensitive search for a required spoken phrase with timestamp."""
    target = _normalize(phrase)
    if not target:
        return None

    full_norm = _normalize(result.transcript)
    if not full_norm and not result.words:
        return None

    word_norms = [_normalize(w.word) for w in result.words if _normalize(w.word)]
    word_objs = [w for w in result.words if _normalize(w.word)]

    target_tokens = target.split()
    n = len(target_tokens)

    if word_objs and n > 0:
        # Exact contiguous token slice
        for i in range(max(1, len(word_norms) - n + 1)):
            window_tokens = word_norms[i : i + n]
            window_str = " ".join(window_tokens)
            if window_str == target:
                snippet = " ".join(w.word for w in word_objs[i : i + n])
                return snippet, word_objs[i].start

        # Fuzzy sliding window (allow +/- 1 word variation)
        best_ratio = 0.0
        best_match: Optional[Tuple[str, float]] = None
        for win_len in {max(1, n - 1), n, n + 1}:
            if win_len > len(word_norms):
                continue
            for i in range(len(word_norms) - win_len + 1):
                candidate = " ".join(word_norms[i : i + win_len])
                ratio = SequenceMatcher(None, target, candidate).ratio()
                if ratio > best_ratio:
                    best_ratio = ratio
                    snippet = " ".join(w.word for w in word_objs[i : i + win_len])
                    best_match = (snippet, word_objs[i].start)
        if best_ratio >= threshold and best_match is not None:
            return best_match

    if target in full_norm:
        return phrase, (word_objs[0].start if word_objs else 0.0)

    return None


def find_brand_mentions(result: TranscriptResult, brand_name: str) -> List[float]:
    """Find timestamps of spoken brand mentions (exact or space-collapsed)."""
    target = _normalize(brand_name)
    if not target:
        return []
    target_tokens = target.split()
    target_compact = "".join(target_tokens)
    n = len(target_tokens)

    word_objs = [w for w in result.words if _normalize(w.word)]
    word_norms = [_normalize(w.word) for w in word_objs]

    timestamps: List[float] = []
    i = 0
    while i < len(word_norms):
        # Single-word compact match (e.g. "redbull" == "red bull")
        if word_norms[i] == target_compact or SequenceMatcher(None, word_norms[i], target_compact).ratio() >= 0.88:
            timestamps.append(word_objs[i].start)
            i += 1
            continue
        # Multi-word match
        if n > 1 and i + n <= len(word_norms):
            window = " ".join(word_norms[i : i + n])
            if window == target or SequenceMatcher(None, window, target).ratio() >= 0.85:
                timestamps.append(word_objs[i].start)
                i += n
                continue
        i += 1

    if not timestamps and target in _normalize(result.transcript):
        timestamps.append(word_objs[0].start if word_objs else 0.0)
    return timestamps


def find_spoken_disclosure(result: TranscriptResult) -> Optional[Tuple[str, float]]:
    """Detect spoken partnership/ad disclosure phrases in the transcript."""
    norm_full = _normalize(result.transcript)
    if not norm_full:
        return None
    for term in _DISCLOSURE_TERMS:
        if f" {term} " in f" {norm_full} ":
            # Try locating timestamp from words
            first_tok = term.split()[0]
            for w in result.words:
                if _normalize(w.word) == first_tok:
                    return term, w.start
            return term, (result.words[0].start if result.words else 0.0)
    return None
