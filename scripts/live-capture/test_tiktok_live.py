"""Check whether a public TikTok Live can be captured in near real time from its link.

    python scripts/live-capture/test_tiktok_live.py https://www.tiktok.com/@USERNAME/live --minutes 10

Needs FFmpeg and yt-dlp (pip install yt-dlp). No login or API key.
Output goes to tmp/live-capture/tiktok/, which Git ignores.
"""
import argparse
from datetime import datetime
import json
import re
import subprocess
import sys
import time

from test_instagram_live import ROOT, capture, duration

OUTPUT = ROOT / "tmp" / "live-capture" / "tiktok"
LIVE_LINK = re.compile(r"https://(?:www\.)?tiktok\.com/@([\w.-]+)/live/?(?:\?.*)?", re.ASCII)


def find_stream(username):
    started = time.monotonic()
    # stdin is closed for every helper: on Windows they hang if live_to_event.py is waiting on the same pipe.
    result = subprocess.run([
        sys.executable, "-m", "yt_dlp", "--ignore-config", "--socket-timeout", "12", "--retries", "1",
        "--dump-single-json", f"https://www.tiktok.com/@{username}/live",
    ], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=60)
    if result.returncode:
        raise SystemExit((result.stderr.strip().splitlines() or ["yt-dlp found no stream."])[-1])
    info = json.loads(result.stdout)
    print(f"yt-dlp answered in {time.monotonic() - started:.1f}s: {info.get('live_status')}, "
          f"viewers={info.get('concurrent_view_count')}")
    for row in info["formats"]:
        print(f"  {row['format_id']}: {row.get('protocol')} {row.get('ext')} {row.get('vcodec')}")
    chosen = info["url"]
    print(f"Using {info.get('format_id')} ({info.get('protocol')})")
    return chosen


def main():
    parser = argparse.ArgumentParser(description="Test near-real-time capture of a public TikTok Live.")
    parser.add_argument("link", help="https://www.tiktok.com/@USERNAME/live")
    parser.add_argument("--minutes", type=float, default=10)
    args = parser.parse_args()
    match = LIVE_LINK.fullmatch(args.link)
    if not match:
        parser.error("Give a link like https://www.tiktok.com/@USERNAME/live")
    if not 0 < args.minutes <= 30:
        parser.error("Capture up to 30 minutes.")

    url = find_stream(match.group(1))
    folder = OUTPUT / f"{datetime.now():%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    wanted = args.minutes * 60
    elapsed, reason = capture(url, folder, wanted)
    recorded, kinds = 0.0, set()
    for path in sorted(folder.glob("segment-*.mp4")):
        length, found = duration(path)
        recorded += length
        kinds |= found
    passed = reason == "finished" and recorded >= 0.95 * wanted and {"video", "audio"} <= kinds
    print(f"\n{'PASS' if passed else 'FAIL'}: {recorded:.0f}s of {wanted:.0f}s recorded in {elapsed:.0f}s, "
          f"tracks={sorted(kinds)}, {reason}")
    print(f"Files: {folder}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
