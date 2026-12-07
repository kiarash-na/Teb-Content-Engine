---
type: reference
status: draft  # updated with the user's brief 2026-11-17; becomes binding once TEB approves the ep086 pack
---

# Definition of done - what leaves the engine for each episode

One episode pack. Specs per output are in [platforms](platforms.md), and the look is in [brand](brand/brand.md).

## The pack
| # | Deliverable | What it is |
|---|---|---|
| 1 | **YouTube full episode** | 16:9 1080p50. Studio-grade audio, colour-corrected, tightened. Cold open, intro/outro on the SOURWAH bed, lower thirds, chapters, gentle speaker-follow punch-ins |
| 2 | **Spotify episode (audio only)** | the same cut as the video, with the SOURWAH intro/outro bed (fade in, ducked under speech, fade out). MP3 for upload, plus a WAV master, at −16 LUFS |
| 3 | **Trailer** | 30-45 s, **animated**: kinetic type and shapes cut to the beat of the Ikoliks track. It asks the topic's attention-grabbing questions and intercuts 2-3 punchy soundbites. Versions: Instagram 9:16, LinkedIn 4:5, YouTube 16:9 and a Short |
| 4 | **Reel** | 30-60 s highlight from the conversation, speaker-framed, with animated word-by-word captions. Instagram 9:16 1080×1920 and LinkedIn 4:5 1080×1350 |
| 5 | **Thumbnail** | YouTube 16:9 in the modern series look, plus a 3000×3000 square for Spotify if wanted |
| 6 | **Copy** | title in the series pattern, YouTube/Spotify description with chapters, and LinkedIn and Instagram post text for the episode, trailer and reel |
| 7 | **Episode-page data** | every block of [episode-page](episode-page.md): TL;DR, synopsis, metrics, topics, timeline, insights, quotes |
| 8 | **Transcript and captions** | cleaned, speaker-labelled transcript and an `.srt` with names and jargon spelled right |
| 9 | **Production report** | `report.md`: a table of what each aspect was when it came in, what we did, and the measured result |

## Quality bar (checkable)
- Loudness: Spotify/RSS −16 LUFS integrated; YouTube and social clips −14 LUFS; all ≤ −1 dBTP.
- No audible bleed, echo or room boom when only one person speaks. Voices sound close and even.
- White balance neutral on the white wall, skin natural, no clipped highlights added.
- No flicker on a screen in shot (a TV or monitor behind the guests): every screen pixel steady at the beat frequency, median ≤ 1 level (8-bit). `_tools/deflicker.py` is a standard step of 05_video since 2026-12-07 (ep086's TV beat at 10 Hz against the 50 fps camera).
- No dead air longer than about 1.5 s, with natural pauses kept. Tight, but not robotic.
- Every name, organisation, number and technical term is right, checked against the episode's term list and sources.
- No cut changes what a speaker meant. Anything sensitive gets flagged for TEB, not decided by us.
- No AI slop: generated media follows the rule in [brand](brand/brand.md).
