"""Tests for Pillar I clipping, 9:16 reframing, and hook burn-in (Agent B)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

WORKER_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = WORKER_DIR.parents[1]
for _p in (str(REPO_ROOT), str(WORKER_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config
from adapters import yamnet_adapter
from contracts.schemas import EventClip
from main import app
from pipelines import clips as clips_pipeline
from pipelines import reframe as reframe_pipeline
from pipelines import render as render_pipeline

FIXTURE_MP4 = REPO_ROOT / "uploads" / "demo" / "festival-fixture.mp4"


def _ffprobe_info(path: Path) -> dict:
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
            str(path),
        ],
        text=True,
        timeout=15,
    )
    return json.loads(out)


def test_reframe_plan_selection_and_fallbacks():
    # 16:9 640x360 -> 9:16 crop width is 202px
    plan_center = reframe_pipeline.choose_reframe_plan(640, 360, aspect_ratio="9:16", mode="HIGHLIGHTS")
    assert plan_center.method == "CENTER_CROP"
    assert plan_center.dst_w == 720 and plan_center.dst_h == 1280
    assert plan_center.crop_box_px == (219, 0, 202, 360)

    # VOLT left-side logo [541, 14, 715, 237] fits inside 202px crop at x=0
    plan_logo = reframe_pipeline.choose_reframe_plan(
        640, 360, aspect_ratio="9:16", mode="SPONSOR", logo_box=(541, 14, 715, 237)
    )
    assert plan_logo.method == "LOGO_AWARE_CROP"
    assert plan_logo.crop_box_px is not None
    assert plan_logo.crop_box_px[0] == 0

    # Wide logo [200, 100, 600, 750] (416px wide > 202px) falls back to FIT_BLUR_PAD
    plan_blur = reframe_pipeline.choose_reframe_plan(
        640, 360, aspect_ratio="9:16", mode="SPONSOR", logo_box=(200, 100, 600, 750)
    )
    assert plan_blur.method == "FIT_BLUR_PAD"
    assert plan_blur.uses_filter_complex is True

    # Subject crop in HIGHLIGHTS mode
    plan_subj = reframe_pipeline.choose_reframe_plan(
        640, 360, aspect_ratio="9:16", mode="HIGHLIGHTS", subject_box=(100, 700, 900, 950)
    )
    assert plan_subj.method == "SUBJECT_CROP"
    assert plan_subj.crop_box_px is not None
    assert plan_subj.crop_box_px[0] > 219


def test_fit_with_blur_and_hook_render_paths(tmp_path):
    clean_out = tmp_path / "blur_clean.mp4"
    plan_blur = reframe_pipeline.choose_reframe_plan(
        640, 360, aspect_ratio="9:16", mode="SPONSOR", logo_box=(200, 100, 600, 750)
    )
    reframe_pipeline.render_reframed_clip_sync(
        footage_path=FIXTURE_MP4,
        start_sec=18.0,
        end_sec=26.0,
        out_clean_path=clean_out,
        plan=plan_blur,
        has_audio=True,
    )
    info = _ffprobe_info(clean_out)
    v_stream = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert v_stream["width"] == 720 and v_stream["height"] == 1280
    assert 7.5 <= float(info["format"]["duration"]) <= 8.5

    # Test drawtext with Romanian diacritics
    hook_dt = tmp_path / "hook_drawtext.mp4"
    render_pipeline.burn_hook_overlay_sync(
        clean_clip_path=clean_out,
        out_path=hook_dt,
        hook_text="Energie maximă cu VOLT!",
        force_pillow=False,
    )
    assert hook_dt.exists() and hook_dt.stat().st_size > 1000

    # Test Pillow RGBA PNG overlay fallback directly
    hook_pil = tmp_path / "hook_pillow.mp4"
    render_pipeline.burn_hook_overlay_sync(
        clean_clip_path=clean_out,
        out_path=hook_pil,
        hook_text="Energie maximă cu VOLT! ăâîșț",
        force_pillow=True,
    )
    assert hook_pil.exists() and hook_pil.stat().st_size > 1000


def test_clips_and_render_endpoints_mock_mode(monkeypatch):
    monkeypatch.setenv("MOCK_AI", "true")
    client = TestClient(app)

    for mode in ("HIGHLIGHTS", "SPONSOR"):
        resp = client.post(
            "/clips",
            json={
                "footage": {
                    "id": f"foot_test_{mode.lower()}",
                    "campaignId": "camp_volt",
                    "videoUrl": "/media/demo/festival-fixture.mp4",
                    "durationSec": 48.0,
                    "uploadedAt": "2026-12-12T13:55:00Z",
                },
                "footagePath": "uploads/demo/festival-fixture.mp4",
                "mode": mode,
                "aspectRatio": "9:16",
                "maxClips": 3,
                "sponsorLogoPath": "uploads/demo/volt.png",
                "brandName": "VOLT",
            },
        )
        assert resp.status_code == 200, resp.text
        clips = [EventClip.model_validate(item) for item in resp.json()]
        assert len(clips) == 3

        # Verify non-overlapping, 7-15s, 720x1280 playable files
        sorted_clips = sorted(clips, key=lambda c: c.startSec)
        for idx, c in enumerate(sorted_clips):
            dur = c.endSec - c.startSec
            assert 7.0 <= dur <= 15.0
            if idx > 0:
                assert sorted_clips[idx - 1].endSec <= c.startSec + 0.05
            disk_path = config.resolve_media_path(c.clipUrl)
            assert disk_path.exists()
            info = _ffprobe_info(disk_path)
            v_stream = next(s for s in info["streams"] if s["codec_type"] == "video")
            assert v_stream["codec_name"] == "h264"
            assert v_stream["width"] == 720 and v_stream["height"] == 1280
            assert 6.9 <= float(info["format"]["duration"]) <= 15.1

        if mode == "SPONSOR":
            assert any(c.reasonTag == "SPONSOR_VISIBLE" for c in clips)

    # Test /render-clip with edited Romanian hook produces a fresh file without double burn
    edited_clip = clips[0].model_copy(update={"hookText": "Energie maximă cu VOLT!"})
    r1 = client.post(
        "/render-clip",
        json={
            "clip": edited_clip.model_dump(mode="json"),
            "footagePath": "uploads/demo/festival-fixture.mp4",
        },
    )
    assert r1.status_code == 200, r1.text
    out1 = EventClip.model_validate(r1.json())
    assert out1.clipUrl != clips[0].clipUrl
    assert out1.clipUrl.startswith("/media/clips/")
    assert config.resolve_media_path(out1.clipUrl).exists()


def test_clips_short_phrase_window_preserved_uncut(monkeypatch, tmp_path):
    monkeypatch.setenv("MOCK_AI", "true")
    config.ensure_ffmpeg_on_path()
    short_mp4 = tmp_path / "phrase_12_5s.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            "0",
            "-i",
            str(FIXTURE_MP4),
            "-t",
            "12.5",
            "-c",
            "copy",
            str(short_mp4),
        ],
        check=True,
        capture_output=True,
        timeout=30,
    )

    client = TestClient(app)
    resp = client.post(
        "/clips",
        json={
            "footage": {
                "id": "foot_phrase_12_5s",
                "campaignId": "camp_volt",
                "videoUrl": str(short_mp4),
                "durationSec": 12.5,
                "uploadedAt": "2026-12-12T15:36:00Z",
            },
            "footagePath": str(short_mp4),
            "mode": "HIGHLIGHTS",
            "aspectRatio": "9:16",
            "maxClips": 1,
        },
    )
    assert resp.status_code == 200, resp.text
    clips = [EventClip.model_validate(item) for item in resp.json()]
    actual_dur = round(clips_pipeline.probe_footage_sync(short_mp4).duration_sec, 2)
    assert len(clips) == 1
    assert clips[0].startSec == 0.0
    assert clips[0].endSec == actual_dur


def _clips_request(mode: str, footage_id: str) -> dict:
    return {
        "footage": {"id": footage_id, "campaignId": "camp_volt", "videoUrl": "/media/demo/festival-fixture.mp4",
                    "durationSec": 48.0, "uploadedAt": "2026-12-12T15:50:00Z"},
        "footagePath": "uploads/demo/festival-fixture.mp4", "mode": mode, "aspectRatio": "9:16", "maxClips": 3, "brandName": "VOLT",
    }


def test_clips_without_ai_have_no_text_and_plain_titles(monkeypatch):
    monkeypatch.setenv("MOCK_AI", "true")
    for mode in ("HIGHLIGHTS", "SPONSOR"):
        clips = TestClient(app).post("/clips", json=_clips_request(mode, f"foot_no_hook_{mode.lower()}")).json()
        assert clips and all(c.get("hookText") is None for c in clips)
        assert all(re.search(r" at \d+:\d\d$", c["title"]) or c["title"].startswith("VOLT logo") for c in clips)


def test_titles_come_from_the_words_spoken_in_each_moment(monkeypatch):
    """Both paid services are replaced, so this makes no calls."""
    from adapters import deepgram_adapter, gemini_adapter

    monkeypatch.setenv("MOCK_AI", "false")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("DEEPGRAM_API_KEY", "test")
    transcriptions, sent = [], []

    async def transcribe(video_path, language="multi", api_key=None):
        transcriptions.append(video_path)
        words = [deepgram_adapter.TranscriptWord(f"w{second}", second, second + 0.5, 1.0) for second in range(48)]
        return deepgram_adapter.TranscriptResult("", words, 48.0, 0.0, True, language)

    async def classify(candidates, **_):
        sent.extend(candidates)
        return [{"windowId": c["windowId"], "reasonTag": "ARTIST_SPEECH", "title": c["transcript"].split()[1]} for c in candidates]

    async def no_logo(**_):
        return gemini_adapter.FrameAuditResult([], False, "", "", 0.0, 0, 0)

    async def cannot_watch(*_):
        raise RuntimeError("Gemini is busy")

    monkeypatch.setattr(gemini_adapter, "find_moments", cannot_watch)
    monkeypatch.setattr(deepgram_adapter, "transcribe_video", transcribe)
    monkeypatch.setattr(gemini_adapter, "classify_clip_candidates", classify)
    monkeypatch.setattr(gemini_adapter, "audit_single_frame", no_logo)
    for mode in ("HIGHLIGHTS", "SPONSOR"):
        resp = TestClient(app).post("/clips", json=_clips_request(mode, "foot_spoken"))
        assert resp.status_code == 200, resp.text
        for clip in resp.json():
            assert clip.get("hookText") is None  # no text on the video unless the user adds it
            if mode == "HIGHLIGHTS":
                assert clip["startSec"] - 0.5 <= int(clip["title"][1:]) <= clip["endSec"]
    assert len(transcriptions) == 1  # Sponsor clips are named after the logo, so they need no transcript
    assert all(c["transcript"] and c["signal"] and "sound" in c for c in sent)


def test_loudness_is_measured():
    assert clips_pipeline.detect_loudness_peaks_sync(FIXTURE_MP4, True)


def test_cheering_beats_louder_talking():
    from pipelines import sound

    quiet = {name: 0.0 for name in (*sound.SPECIAL, *sound.COMMON)}
    heard = [(s / 2, {**quiet, "Talking": 0.9, "Cheering": 0.8 if 30 <= s / 2 <= 34 else 0.0}) for s in range(96)]
    assert sound.main_sound(heard, 0, 10) == "Talking"
    assert sound.main_sound(heard, 27, 37) == "Cheering"
    assert sound.main_sound([(1.0, quiet)], 0, 10) is None
    moments = sound.special_moments(heard)
    assert moments and all(30 <= second <= 34 for second, _ in moments)

    windows = clips_pipeline.build_candidate_windows(48.0, [(8.0, -5.0)], [], sound_moments=moments)
    for window in windows:
        window.heard = sound.main_sound(heard, window.start_sec, window.end_sec)
    best = clips_pipeline.select_non_overlapping(windows, 1, 48.0, "HIGHLIGHTS")[0]
    assert best.heard == "Cheering"


def test_clips_still_work_without_the_sound_model(monkeypatch):
    from pipelines import sound

    monkeypatch.setattr(sound, "MODEL", Path("missing.tflite"))
    assert sound.listen(FIXTURE_MP4) == []
    assert sound.special_moments([]) == [] and sound.main_sound([], 0, 10) is None


def _watching(monkeypatch, moments):
    """Gemini's answer is replaced, so this makes no calls."""
    from adapters import gemini_adapter

    monkeypatch.setenv("MOCK_AI", "false")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("DEEPGRAM_API_KEY", "")
    sent = []

    async def find(video, duration_sec, sounds, max_moments):
        sent.append(video)
        return moments

    monkeypatch.setattr(gemini_adapter, "find_moments", find)
    return sent


def test_gemini_picks_the_moments_and_says_why(monkeypatch):
    moment = {"reasonTag": "HUMAN_CONNECTION", "title": "The hug", "reason": "Two friends meet again."}
    sent = _watching(monkeypatch, [{**moment, "startSec": 20.0, "endSec": 23.0}, {**moment, "startSec": 21.0, "endSec": 30.0},
                                   {**moment, "startSec": 30.0, "endSec": 47.9}])
    clips = TestClient(app).post("/clips", json=_clips_request("HIGHLIGHTS", "foot_watched")).json()
    assert [(c["startSec"], c["endSec"]) for c in clips] == [(18.0, 25.0), (30.0, 45.0)]
    assert clips[0]["reason"] == "Two friends meet again." and clips[0]["title"] == "The hug" and clips[0]["hookText"] is None
    assert 1000 < len(sent[0]) < FIXTURE_MP4.stat().st_size * 2


def test_no_clips_when_nothing_stands_out(monkeypatch):
    _watching(monkeypatch, [])
    resp = TestClient(app).post("/clips", json=_clips_request("HIGHLIGHTS", "foot_boring"))
    assert resp.status_code == 200 and resp.json() == []


def test_plain_talking_gives_no_clips_without_ai(monkeypatch):
    from pipelines import sound

    quiet = {name: 0.0 for name in (*sound.SPECIAL, *sound.COMMON)}
    talk = [(s / 2, {**quiet, "Talking": 0.9}) for s in range(96)]
    monkeypatch.setenv("MOCK_AI", "true")
    monkeypatch.setattr(sound, "listen", lambda _: talk)
    assert TestClient(app).post("/clips", json=_clips_request("HIGHLIGHTS", "foot_talk")).json() == []

    cheer = [(s, {**scores, "Cheering": 0.8 if 30 <= s <= 34 else 0.0}) for s, scores in talk]
    monkeypatch.setattr(sound, "listen", lambda _: cheer)
    clips = TestClient(app).post("/clips", json=_clips_request("HIGHLIGHTS", "foot_cheer")).json()
    assert clips and all(c["reason"] == "Cheering can be heard here." for c in clips)


def test_cuts_land_between_sentences():
    from adapters.deepgram_adapter import TranscriptWord as Word

    words = [Word("Salut.", 0.0, 0.5, 1), Word("Azi", 1.4, 1.8, 1), Word("am", 1.9, 2.0, 1), Word("câștigat!", 9.0, 9.6, 1), Word("Deci", 9.8, 10.1, 1)]
    start, end = clips_pipeline.snap_to_sentences(2.0, 10.0, words, 10.3)
    assert (round(start, 2), round(end, 2)) == (1.25, 9.85)
    assert clips_pipeline.snap_to_sentences(5.0, 15.0, [], 20.0) == (5.0, 15.0)


def test_yamnet_category_mapping_and_summary():
    assert yamnet_adapter.map_label_to_category("Cheering") == "CROWD_PEAK"
    assert yamnet_adapter.map_label_to_category("Fireworks") == "FIREWORKS"
    assert yamnet_adapter.map_label_to_category("Speech") == "ARTIST_SPEECH"
    assert yamnet_adapter.map_label_to_category("Singing") == "MUSIC_DROP"
    assert yamnet_adapter.map_label_to_category("Silence") is None

    cats_music_only = yamnet_adapter.score_frame_categories({"Music": 0.90, "Speech": 0.15})
    assert "ARTIST_SPEECH" not in cats_music_only
    assert cats_music_only["MUSIC_DROP"] == 0.90

    cats_speech_dom = yamnet_adapter.score_frame_categories({"Music": 0.40, "Speech": 0.85, "Cheering": 0.72})
    assert cats_speech_dom["ARTIST_SPEECH"] == 0.85
    assert cats_speech_dom["CROWD_PEAK"] == 0.72

    fake_events = {
        "available": True,
        "peaks": {"CROWD_PEAK": [(12.0, 0.84)], "FIREWORKS": [], "ARTIST_SPEECH": [], "MUSIC_DROP": []},
        "timeline": [
            {"time_sec": 10.0, "labels": {"Cheering": 0.84, "Crowd": 0.76, "Music": 0.62}},
            {"time_sec": 14.0, "labels": {"Cheering": 0.50}},
        ],
    }
    summary = yamnet_adapter.summarize_window_audio(fake_events, 9.0, 19.0)
    assert summary == "Cheering (0.84), Crowd (0.76), Music (0.62)"


def test_yamnet_graceful_fallback_when_unavailable(monkeypatch, tmp_path):
    monkeypatch.setenv("MOCK_AI", "false")
    monkeypatch.setenv("GEMINI_API_KEY", "")

    with patch.object(yamnet_adapter, "MODEL_PATH", tmp_path / "missing_yamnet.tflite"):
        ev = yamnet_adapter.detect_audio_events_sync(FIXTURE_MP4)
        assert ev["available"] is False
        assert ev["timeline"] == []

        client = TestClient(app)
        resp = client.post(
            "/clips",
            json={
                "footage": {
                    "id": "foot_yamnet_fallback",
                    "campaignId": "camp_volt",
                    "videoUrl": "/media/demo/festival-fixture.mp4",
                    "durationSec": 48.0,
                    "uploadedAt": "2026-12-12T15:56:00Z",
                },
                "footagePath": "uploads/demo/festival-fixture.mp4",
                "mode": "HIGHLIGHTS",
                "aspectRatio": "9:16",
                "maxClips": 3,
            },
        )
        assert resp.status_code == 200, resp.text
        clips = [EventClip.model_validate(item) for item in resp.json()]
        assert len(clips) == 3
