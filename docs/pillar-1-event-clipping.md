# Pillar I — AI Event Clipping (Lean Event Clip Studio)

> [2026-12-12 10:37] [@Cristian Andrei Pop] Aligned Pillar I requirements with `AGENTS.md`, `DECISIONS.md`, and `contracts/EventClip`.
> [2026-12-12 12:29] [@david] Team decision: 9:16 reframing is back in the MVP, four more reason tags from the P I sheet (artist speech, artist moments, human connection, meme potential), and editable opening hooks. See `DECISIONS.md`.

HYPEUP turns uploaded `.mp4` event footage into up to **3 non-overlapping 7–15 second clips, reframed to 9:16 for TikTok and Reels**, using FFmpeg and multimodal AI, aligned with the `EventClip` contract (`contracts/types.ts`, `contracts/schemas.py`). Routes: `contracts/api.md`.

See the [implementation research](pillar-1/implementation-research.md) and [Pillar I status tracker](pillar-1/STATUS.md) for options, costs and current work.

## Requirements

## Hackathon MVP Scope (12h–24h Sprint)

1. **Two selection modes:** Let the user pick **Find Event Highlights** (`HIGHLIGHTS`) or **Find Sponsor Appearances** (`SPONSOR`) for an uploaded `.mp4` recording (`EventClip.mode`).
2. **Up to 3 timestamped FFmpeg clips (7–15s):** Export up to 3 non-overlapping `.mp4` clips (`startSec`, `endSec`, `clipUrl`) via `services/ai-worker` (`POST /clips`).
3. **Reframe to 9:16 — priority (`EventClip.aspectRatio`, `EventClip.reframe`):** Reframing is a core part of the product, not an extra: clips are for TikTok and Reels, so every clip is exported vertical by default. Build it together with slicing (requirement 2), before the extra reason tags. Use one static crop window per clip, chosen from sampled frames, so no tracking or panning is needed:
   - `SUBJECT_CROP`: center the window on the performer or main action found in the sampled frames.
   - `LOGO_AWARE_CROP` (sponsor mode): shift the window so the sponsor's detected box (`LogoDetection.box2d`) stays inside it.
   - `FIT_BLUR_PAD`: when subject and logo cannot both fit, fit the whole frame into 9:16 over a blurred copy of itself.
   - `CENTER_CROP`: fallback when nothing was detected.

   In sponsor mode, re-run logo detection on the rendered clip and keep it only if the logo is still visible: a centered crop lost the mark in the [sponsor crop experiment](pillar-1/sponsor-and-editing.md).
4. **Opening hook (`EventClip.hookText`):** The AI suggests a short text for the first seconds of the clip (for example "Wait for the drop"), burned in with FFmpeg `drawtext`. The user can edit it before export (`PATCH /clips/{id}` re-renders). Hooks help the clip keep viewers past the first seconds; the P I sheet asks for them.
5. **Signals mapped to `EventClip.reasonTag`:**

   | `reasonTag` | Signal Definition |
   | --- | --- |
   | `CROWD_PEAK` | Rolling audio loudness/energy spikes (`ebur128`/`astats`) and scene activity verified by Gemini. |
   | `SPONSOR_VISIBLE` | Target brand/logo detection via Gemini multimodal vision using normalized `0..1000` `[ymin, xmin, ymax, xmax]` bounding boxes (shared with Pillar II). |
   | `CHORUS_DROP` | High-energy musical transitions or lyric/vocal peaks from audio energy + Deepgram Nova-3 word timestamps / Gemini audio-video check. |
   | `FIREWORKS` | Striking visual peaks detected via FFmpeg scene-change scoring (`scdet`) and verified by Gemini. |
   | `ARTIST_SPEECH` | The artist talks to the crowd: speech in the transcript with word timestamps, cut on whole sentences; the model rates the remark. |
   | `ARTIST_MOMENT` | The artist enters, leaves, or an emotional moment: shot changes and crowd response nominate a window; the model compares frames before and after. |
   | `HUMAN_CONNECTION` | An interaction between people, such as the mic handed to a fan: the model reviews sampled windows, including quiet ones the loudness signal skips. |
   | `MEME_POTENTIAL` | A setup and reaction that could be shared as a meme: proposed by the model with both timestamps. Treat as a browsing tag until editors agree with it. |

   The last four rely on model review of sampled windows ([concert signal research](pillar-1/concert-signals.md)). In `MOCK_AI=true` mode they come from fixtures.

6. **Deterministic stage-demo fallback:** `MOCK_AI=true` with local FFmpeg slicing must always produce valid `EventClip[]` responses offline so the live stage demo never depends on external APIs.

## Explicit Hackathon Guardrails (Out of MVP Scope)

Per `AGENTS.md` and `DECISIONS.md`, the following are **excluded** from the 24h hackathon build:
- **No interactive timeline editor** (no waveform/trimming UI or Peaks.js integration).
- **No live event ingest** (no RTMP/HLS/MediaMTX/Mux live streaming).
- **No multi-camera footage mixing** (single uploaded `.mp4` per job).
- **No custom YOLO training** (zero-shot/multimodal detection via Gemini).
- **Cut / Not planned — "Audio proximity":** Removed because physical distance cannot be reliably inferred from a single amplified concert audio mix.

## Post-Hackathon Roadmap

- Smoothed crop tracking that pans with the performer inside a shot.
- Multi-segment footage mixing and editable timeline review.
- Live event ingest and low-latency clip suggestions.
- Image-quality filtering.
- Automated social publishing.
