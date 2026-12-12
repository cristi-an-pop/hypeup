"""Check whether a public Instagram Live can be captured in near real time.

    python scripts/live-capture/test_instagram_live.py USERNAME [USERNAME ...] --minutes 10
    python scripts/live-capture/test_instagram_live.py --mpd URL --minutes 1     (skip Apify, any DASH live)

Needs FFmpeg, and APIFY_API_TOKEN in the environment or the root .env.
Output goes to tmp/live-capture/instagram/, which Git ignores.
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT / ".env"
OUTPUT = ROOT / "tmp" / "live-capture" / "instagram"
ACTOR = "https://api.apify.com/v2/acts/memo23~instagram-live-monitor/run-sync-get-dataset-items?timeout=120"
SEGMENT_SECONDS = 10
STARTUP_SECONDS = 45


def setting(name):
    value = os.getenv(name)
    if not value and ENV_FILE.is_file():
        match = re.search(rf"^{name}=(\S+)", ENV_FILE.read_text(encoding="utf-8"), re.MULTILINE)
        value = match and match.group(1)
    if not value:
        raise SystemExit(f"Add {name} to {ENV_FILE}.")
    return value.strip()


def find_live(usernames):
    body = json.dumps({"usernames": usernames, "onlyLive": False, "includeStoryCount": False}).encode()
    request = urllib.request.Request(ACTOR, data=body, headers={
        "Authorization": f"Bearer {setting('APIFY_API_TOKEN')}", "Content-Type": "application/json"})
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=150) as response:
            rows = json.load(response)
    except HTTPError as error:
        detail = error.read(500).decode("utf-8", "replace")
        raise SystemExit(f"Apify returned HTTP {error.code}: {detail}") from None
    print(f"Apify answered in {time.monotonic() - started:.1f}s")
    live = None
    for row in rows:
        url = row.get("dashPlaybackUrl")
        print(f"  @{row.get('username')}: live={row.get('isLive')} viewers={row.get('viewerCount')} "
              f"stream URL={'yes' if url else 'no'}")
        if live is None and row.get("isLive") and url:
            live = row
    if live is None:
        raise SystemExit("None of these accounts is live with a stream URL right now.")
    host = urlsplit(live["dashPlaybackUrl"]).hostname or ""
    if not host.endswith((".fbcdn.net", ".cdninstagram.com")):
        raise SystemExit(f"Unexpected stream host, not opening it: {host}")
    return live["username"], live["dashPlaybackUrl"]


def inspect_manifest(url, folder):
    with urllib.request.urlopen(url, timeout=20) as response:
        text = response.read(2 << 20).decode("utf-8", "replace")
    (folder / "manifest.mpd").write_text(text, encoding="utf-8")
    timeline = "<SegmentTimeline" in text
    dynamic = 'type="dynamic"' in text
    print(f"Manifest: dynamic={dynamic} segment timeline={timeline} "
          f"representations={len(re.findall('<Representation ', text))}")
    if not timeline:
        print("  Numbered segments without a timeline: FFmpeg 6.1 hung on a test stream like this.")


def duration(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                             "-of", "json", str(path)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20)
    info = json.loads(result.stdout or "{}")
    kinds = {stream["codec_type"] for stream in info.get("streams", [])}
    return float(info.get("format", {}).get("duration", 0)), kinds


def finish(process):
    """Ask FFmpeg to stop, so the piece it is writing stays playable."""
    try:
        process.communicate(b"q", timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        pass


def capture(url, folder, seconds, stop=None):
    """Cut the live into segments, the way the analysis pipeline would consume it. `stop` is an optional threading.Event."""
    log = (folder / "ffmpeg.log").open("w", encoding="utf-8")
    started = time.monotonic()
    process = subprocess.Popen([
        "ffmpeg", "-v", "warning", "-y", "-protocol_whitelist", "https,tls,tcp,crypto",
        "-i", url, "-t", str(seconds), "-c", "copy", "-f", "segment", "-segment_time", str(SEGMENT_SECONDS),
        "-reset_timestamps", "1", str(folder / "segment-%03d.mp4"),
    ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
    arrivals = []
    reason = "finished"
    try:
        while process.poll() is None:
            elapsed = time.monotonic() - started
            if stop and stop.is_set():
                reason = "stopped"
                finish(process)
                break
            while len(list(folder.glob("segment-*.mp4"))) > len(arrivals):
                arrivals.append(elapsed)
                print(f"  segment {len(arrivals)} opened at {elapsed:.0f}s", flush=True)
            if not arrivals and elapsed > STARTUP_SECONDS:
                reason = f"no video within {STARTUP_SECONDS}s"
                break
            if arrivals and elapsed - arrivals[-1] > 60:
                reason = "stalled for 60s"
                break
            if elapsed > seconds + 120:
                reason = "ran far past the requested length"
                break
            time.sleep(0.5)
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
        log.close()
    if reason == "finished" and process.returncode:
        reason = f"FFmpeg exited with code {process.returncode}"
    return time.monotonic() - started, reason


def main():
    parser = argparse.ArgumentParser(description="Test near-real-time capture of a public Instagram Live.")
    parser.add_argument("usernames", nargs="*", help="public accounts, at most 5")
    parser.add_argument("--mpd", help="DASH manifest URL, skips Apify")
    parser.add_argument("--minutes", type=float, default=10)
    args = parser.parse_args()
    if bool(args.mpd) == bool(args.usernames):
        parser.error("Give usernames or --mpd.")
    if len(args.usernames) > 5 or not 0 < args.minutes <= 30:
        parser.error("Use at most 5 usernames and up to 30 minutes.")
    if args.mpd and urlsplit(args.mpd).scheme != "https":
        parser.error("The manifest URL must use HTTPS.")

    label, url = ("direct", args.mpd) if args.mpd else find_live(args.usernames)
    folder = OUTPUT / f"{datetime.now():%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    print(f"Capturing {label} for {args.minutes:g} min")
    inspect_manifest(url, folder)
    wanted = args.minutes * 60
    elapsed, reason = capture(url, folder, wanted)

    recorded, kinds = 0.0, set()
    for path in sorted(folder.glob("segment-*.mp4")):
        length, found = duration(path)
        recorded += length
        kinds |= found
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            reopened = response.status == 200
    except OSError:
        reopened = False
    passed = reason == "finished" and recorded >= 0.95 * wanted and {"video", "audio"} <= kinds
    print(f"\n{'PASS' if passed else 'FAIL'}: {recorded:.0f}s of {wanted:.0f}s recorded in {elapsed:.0f}s, "
          f"tracks={sorted(kinds)}, {reason}, URL still opens={reopened}")
    print(f"Files: {folder}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
