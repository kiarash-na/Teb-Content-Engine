---
type: reference
status: draft  # researched 2026-11-17 from official help pages; (U) = unconfirmed, re-check before relying on it
---

# Platforms - where TEB publishes and the export presets we use

Channels: [YouTube](https://www.youtube.com/@TheEnergyBridgeEU) · [Spotify](https://open.spotify.com/show/7MyqkkPdPmPg5Gtiq8OP5w) · [LinkedIn](https://www.linkedin.com/company/theenergybridge/) · Instagram.
**We deliver files; we don't post.** TEB posts on its channels and Kiarash posts on his own. **Spotify is audio only** (confirmed 2026-11-17), so the "Spotify video" row is not delivered.

## Our export presets
| Output | Size | fps | Video | Audio | Notes |
|---|---|---|---|---|---|
| YouTube full episode | 1920×1080 16:9 | 50 (source) | H.264 High, closed GOP, ≥12 Mbps (we use about 16), moov at front | AAC-LC 48 kHz 384 kbps, −14 LUFS / −1 dBTP | chapters in description: first at 00:00, ≥3 chapters, each ≥10 s |
| Spotify video episode | 1920×1080 16:9 | 50 | H.264 High, about 25 Mbps CBR | AAC-LC 48 kHz ≥192 kbps, −16 LUFS / −1 dBTP | the video's audio also goes out in the RSS feed (hence −16, Apple's spec); chapters from description timestamps |
| Spotify/RSS audio | n/a | n/a | n/a | MP3 320 kbps or WAV, −16 LUFS / −1 dBTP | intro/outro on the SOURWAH bed |
| Instagram Reel / trailer | 1080×1920 9:16 | 50 or 25 | H.264, AAC | −14 LUFS (social habit, U) | ≤3 min to be recommended to non-followers; keep text out of the top ~250 px and bottom ~340-670 px (U) |
| LinkedIn Reel / trailer | 1080×1350 4:5 | **25** (LinkedIn wants <30) | H.264, AAC | −14 LUFS | 4:5 is LinkedIn's "recommended ratio"; 9:16 1080×1920 also accepted; SRT captions can be attached (no styling) |
| YouTube Short | 1080×1920 9:16 | 50 | H.264 | −14 LUFS | ≤3 min; link the full episode as "related video" in Studio |
| YouTube thumbnail | 1920×1080 (or 3840×2160) | n/a | JPG/PNG ≤2 MB | n/a | safe for the 2 MB mobile limit |
| Spotify episode cover | 3000×3000 | n/a | JPG/PNG | n/a | (U) older Spotify page |

Why 25 fps for LinkedIn: the source is 50p, so halving it to 25 is clean (every other frame) and stays under LinkedIn's 30 fps limit.

## Platform facts (with sources)
- **Instagram:** 9:16 1080×1920. Accepts 1.91:1 to 9:16. Reels up to 3 min are eligible for recommendation. The cover shows centre 1:1 in feed and about 3:4 on the grid (U). [Help](https://help.instagram.com/1038071743007909) · [Graph API](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media)
- **LinkedIn:** 16:9, 1:1, 4:5 (recommended, up to 1080×1350), 9:16 (up to 1080×1920). Organic: 15 min / 5 GB. SRT captions. Thumbnail up to 2 MB in the video's ratio. [Ads specs](https://www.linkedin.com/help/lms/answer/a527229) · [Video help](https://www.linkedin.com/help/linkedin/answer/85306)
- **YouTube:** [encoding](https://support.google.com/youtube/answer/1722171) · [chapters](https://support.google.com/youtube/answer/9884579) · [thumbnails](https://support.google.com/youtube/answer/72431) · [Shorts related video](https://support.google.com/youtube/answer/15424877)
- **Spotify for Creators:** audio is MP3/M4A/WAV. Video is 16:9 at ≥1080p, MP4/MOV, H.264/H.265, up to 12 h. Its two spec pages disagree on audio bitrate (128 vs 192 kbps), so we use ≥192. No podcast loudness target is published, so we follow Apple's −16 LUFS. [Video specs](https://support.spotify.com/us/creators/article/video-specs/) · [Publishing videos](https://support.spotify.com/us/creators/article/publishing-videos/) · [Chapters](https://support.spotify.com/us/creators/article/episode-chapters/)
- **Apple Podcasts:** −16 LKFS ±1 dB, true peak ≤ −1 dBFS. [Audio requirements](https://podcasters.apple.com/support/893-audio-requirements)
