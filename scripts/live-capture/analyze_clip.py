"""Send one captured clip to Deepgram and Gemini and print what comes back.

    python scripts/live-capture/analyze_clip.py tmp/live-capture/tiktok/RUN/segment-003.mp4

First trial only: see README.md for what it got wrong. Each run uses paid API calls.
Needs DEEPGRAM_API_KEY, GEMINI_API_KEY and GEMINI_MODEL in the environment or the root .env.
"""
import argparse
import base64
import json
from pathlib import Path
import time
from urllib.error import HTTPError
import urllib.request

from test_instagram_live import setting

PROMPT = ("This is one segment of a live stream. Summarize what happens in one sentence, score 0-100 how strong "
          "a social highlight it is, and list visible brand logos with one box each as [ymin,xmin,ymax,xmax] in 0..1000.")
SCHEMA = {"type": "OBJECT", "properties": {
    "summary": {"type": "STRING"},
    "highlightScore": {"type": "INTEGER"},
    "logos": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
        "label": {"type": "STRING"},
        "timestampSec": {"type": "NUMBER"},
        "box2d": {"type": "ARRAY", "items": {"type": "INTEGER"}},
    }, "required": ["label", "timestampSec", "box2d"]}},
}, "required": ["summary", "highlightScore", "logos"]}


def post(url, headers, data):
    started = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=90) as response:
            return json.load(response), time.monotonic() - started
    except HTTPError as error:
        raise SystemExit(f"HTTP {error.code}: {error.read(400).decode('utf-8', 'replace')}") from None


def main():
    parser = argparse.ArgumentParser(description="Transcribe and analyze one captured clip.")
    parser.add_argument("clip", type=Path)
    parser.add_argument("--language", default="ro", help="Deepgram language code")
    args = parser.parse_args()
    clip = args.clip.read_bytes()

    result, seconds = post(f"https://api.deepgram.com/v1/listen?model=nova-3&language={args.language}&smart_format=true",
                           {"Authorization": f"Token {setting('DEEPGRAM_API_KEY')}", "Content-Type": "video/mp4"}, clip)
    best = result["results"]["channels"][0]["alternatives"][0]
    print(f"Deepgram {seconds:.1f}s, {len(best['words'])} timed words: {best['transcript']}")

    body = {"contents": [{"parts": [
        {"inlineData": {"mimeType": "video/mp4", "data": base64.b64encode(clip).decode()}}, {"text": PROMPT},
    ]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA}}
    result, seconds = post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{setting('GEMINI_MODEL')}:generateContent",
        {"x-goog-api-key": setting("GEMINI_API_KEY"), "Content-Type": "application/json"}, json.dumps(body).encode())
    print(f"Gemini {seconds:.1f}s")
    print("".join(part.get("text", "") for part in result["candidates"][0]["content"]["parts"]))
    print(result["usageMetadata"])


if __name__ == "__main__":
    main()
