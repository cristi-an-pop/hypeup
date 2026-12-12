# Live capture tests

> [2026-12-12 13:06] [@dorianpop1512@gmail.com] First trials of capturing a TikTok or Instagram Live from its link. Experiment only: live ingest is still out of the MVP.

[2026-12-12 13:06] [@dorianpop1512@gmail.com] Results on December 12, 2026:

| Check | Result |
| --- | --- |
| TikTok Live link (yt-dlp + FFmpeg) | Captured 60 s of one 720p live with sound, in 9-12 s clips. No login or Apify. Not tested on a vertical phone live. |
| Instagram Live (Apify `memo23/instagram-live-monitor`) | **Unproven.** The actor reported all 30 accounts checked as offline, so no real live was captured. |
| DASH test streams, the format Instagram uses | FFmpeg 6.1 captured the one with a segment timeline and got no video from the one with numbered segments. |
| Deepgram on one 12 s clip | 1.5 s, 39 timed words. Accuracy not checked. |
| Gemini on the same clip | 2.6 s, about $0.0006. Summary mostly right. Logo box was wrong at the reported time and the undefined highlight score is not usable. |

[2026-12-12 13:06] [@dorianpop1512@gmail.com] Next: try single frames plus the sponsor's logo image, and ask for the `reasonTag` values instead of a score. Use lives you have permission to capture.
