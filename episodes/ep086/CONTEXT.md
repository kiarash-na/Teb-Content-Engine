---
id: ep086
title: The Real Price of AI  # working title; the final one comes from 07_package
teb_number: S2E17  # assumed: the site's latest is S2E16 and Kiarash said to follow the site's numbering (the raw folder says "#86")
guest: kiarash-na
host: daniel-schaub
recorded: 2026-11-16  # camera XML: 15:55 to about 16:46 CET. The P8 recorder clock wrongly says 2020-06-09
status: packaged  # 03-07 checks pass (2026-11-18); final 2 of the YouTube full episode approved by Kiarash and in the team's pCloud folder `P:\TEB\TEB_S2E17_The-Real-Price-of-AI` (2026-12-07, every copy verified); delivered once Kiarash signs off flags F1-F6 and the A/B audio. MIC1 = Daniel, MIC2 = Kiarash
source: 'P:\TEB\Teb Podcast #86\Raw'
---

# ep086 - Kiarash N.A. on the real price of AI

The pilot. Every stage gets designed on this episode. Host [Daniel Schaub](../../_shared/people/daniel-schaub.md) talks with [Kiarash N.A.](../../_shared/people/kiarash-na.md) (1slash) about why a $20 AI subscription is sold far below its real cost, who pays the difference, and what data centres mean for Europe's grid. Production report: [report.md](report.md).

## Sources
| File in `sources/` | What it is | Where it came from |
|---|---|---|
| `questionnaire-the-real-price-of-ai.md` | Kiarash's prep doc for TEB: profile, the "big question", cost tables, the questionnaire in 5 parts, references. Not every question was covered | from the user, 2026-11-17 (`TEB_EPXX_Questionnaire_Kiarash- AI costs.docx.md`) |
| `article-your-chatgpt-subscription-does-not-cost-20-dollars.md` | Kiarash's article on the same topic, published 2026-11-13 and updated 2026-11-16 | fetched 2026-11-17 from kiarash.online |
| `hosted-by-card.jpeg` | TEB's "Hosted by / Sponsored by" card (Rahul Mishra, Daniel Schaub; Tecloman, TU Wien, baligroup), 1600×891. Opens final 2 for about 6 s, as in TEB's S2E19 | from the user, 2026-12-07 (`2nd scene.jpeg`) |
| `cover-template.png` | TEB's blank YouTube/podcast cover: "THE ENERGY BRIDGE" on a bridge blueprint, an empty photo circle and speech bubble for the guest, 1920×1080. Filled in for final 2's thumbnail | from the user, 2026-12-07 (`Podcast and YT covers.png`) |

Use the documents to check every figure said on air, to supply the trailer's questions and the "key metrics", and for links in the description. Everything here is verbatim, so never edit it.

**The two images are one-off, for ep086 final 2 only.** TEB is about to rebrand (said 2026-12-07), so they are not brand standards: don't copy them into `_shared/brand/` or reuse them on another episode without asking. The reference for how they were used is TEB's S2E19 on YouTube (`youtu.be/5W9sb2mz0VI`, Lukas Renz): the card opens the video (2 s fade-in, about 4 s hold, music under it), the cover carries the guest's photo, name and "ROLE, COMPANY".

## Raw inventory
| File in `raw/` | What it is | Use it for |
|---|---|---|
| `C0249_video_ignore_sound.MP4` | Sony ZV-1, 1920×1080, 50p, H.264 High, ~49 Mbps, Rec709 limited range, 51:03.8, 20.3 GB. Camera audio: stereo PCM 48 kHz, real room sound | the picture. Camera audio is for sync only |
| `C0249M01.XML` | camera sidecar metadata | the true recording date and timecode |
| `2020_0609_2304_sound only/MIC1.WAV` | Zoom PodTrak P8, mic 1 isolated. Mono, 44.1 kHz, 16-bit, 50:41.6 | **master voice track** |
| `2020_0609_2304_sound only/MIC2.WAV` | P8, mic 2 isolated. Same format | **master voice track** |
| `2020_0609_2304_sound only/2020_0609_2304_both mics.WAV` | the P8's own mix: stereo with L = R (a mono mix of both mics) | backup only |

## Tracks to people
Confirmed by the transcript (Daniel opens and asks the questions):
- MIC1 = **Daniel** (host): 571 s of speech.
- MIC2 = **Kiarash** (guest): 1190 s of speech.
- Seats (confirmed by Kiarash, 2026-11-17): **Daniel on the left** (plaid shirt, P8 in front of him), **Kiarash on the right** (black top, glasses).

## Names and terms to spell right
The list lives in [terms.txt](terms.txt). It feeds the ASR prompt and the caption/copy QA.

## Notes for the edit (measured 2026-11-17)
- **Quiet recording.** Both voices sit at about −35 LUFS (target −16), so +19 dB of gain. Denoise before leveling. Peaks about −7 dBFS, nothing clipped.
- **Bleed.** Each mic hears the other speaker only about 12 dB lower. This is the biggest audio lever: de-bleed before mixing.
- **Picture.** Exposure is healthy: the 10th to 90th percentiles of luma sit at 38-224 of 16-235. There's a **warm cast**: the white wall reads R200 G192 B180. Saturation is moderate. A gentle neutral grade is enough.
- **Sync (measured).** t_cam = t_rec − 8.127 s; drift 1.3 ppm (4 ms over the episode). 9 windows agree within 3 ms (`02_transcribe/sync.json`).
- **Framing.** It's one static wide shot. Each person is about 500 px wide. A 9:16 crop is native 608×1080, then needs about 1.8× upscaling. Punch-ins of up to 1.2-1.3× are fine. There's clutter on the table and empty space above their heads.
- **Content.** The conversation runs continuously (about 32 s of silence in total). Fully covered topics will show up in the transcript. Compare against the questionnaire's 5 parts to see what was skipped.

## Deliverables (this episode)
Everything in [definition of done](../../_shared/definition-of-done.md). The trailer is cut to the Ikoliks track and the podcast intro/outro sits on the SOURWAH bed ([music](../../_shared/music/music.md)).

## Log
- 2026-11-17: raw copied from `P:\TEB\Teb Podcast #86\Raw`, all sizes identical to the source. Audio and picture measured. Sources added (prep doc and article). People confirmed by the user: Daniel Schaub (host) and Kiarash N.A. (guest, 1slash).
- 2026-11-17: 02_transcribe passed: 7,392 words, 3-pass vote, 97-98% agreement with each pass, 0 gaps. QA notes in `02_transcribe/check.md`. Beat maps made for both music tracks.
- 2026-11-17: 03-06 built: edit plan and EDL (49:30), audio master, grade, long-form shots and graphics, trailer and reel, thumbnail, copy, page data, captions. WSL crashed during the long-form final pass (C: full: the WSL disk lives on C:), see setup/stack.md.
- 2026-11-18: after review: the trailer's card videos were frozen (an OffthreadVideo outside its Sequence) and Daniel was missing. Fixed: trailer v2 (44 s) with two Daniel bites, all formats re-rendered.
- 2026-11-18: the long-form's own check failed lip sync (sound 33 ms late: noise reducer 25 ms + limiters 7 ms). Chain now compensates and is checked; audio re-mastered, long-form re-muxed (1.2-2.3 ms), promo clips re-cut (within ±4 ms) and re-rendered.
- 2026-11-18: copy extended (Shorts, trailer upload, Daniel's post, stories, alt text, posting plan; YouTube title cut to 98 characters), covers exported, `deliver/` filled, viewer `00_OPEN_ME.html` built at the workspace root.
- 2026-11-18: hand-over package copied to `D:\TEB_S2E17_The-Real-Price-of-AI` (40 files, 38 GB, all verified). Session cost for the whole pilot: $62.39 API-equivalent, see [cost](../../setup/cost.md).
- 2026-12-07: final 2 of the YouTube full episode, asked by TEB with their S2E19 as the reference (`youtu.be/5W9sb2mz0VI`). Their "Hosted by" card opens it (6.24 s, 2 s fade-in, a SOURWAH sting at the intro's loudness), their cover template is the thumbnail (Kiarash's photo, name and role), the name tags are in their style (`LowerThirdTEB`, measured on S2E19), and the TV flicker is fixed (`_tools/deflicker.py`, now a standard step: 8.5 → 0.1 levels on 6 wide shots). Subtitles, chapters and the YouTube texts moved by the card. Render passed: 148,803 frames, −14.0 LUFS / −1.0 dBTP, lip sync ≤ 2.3 ms. The first version is untouched. Packaged into `D:\TEB_S2E17_The-Real-Price-of-AI\01_finals\full-episode-final-2\` (46/46 copies, 48/48 viewer links) with a "Final 2 · YouTube" page in both viewers. Media had moved to D: (2026-11-24); `_tools/media_links.py` links it back. Next: Kiarash reviews on D:, then only the changes go to the team's pCloud folder `P:\TEB\TEB_S2E17_The-Real-Price-of-AI`.
- 2026-12-07: Kiarash approved final 2 ("solid"). Pushed to the team's pCloud folder `P:\TEB\TEB_S2E17_The-Real-Price-of-AI` with the new `_tools/pcloud_push.py`: the `01_finals/full-episode-final-2/` folder (6 files; the 14.5 GB video took 5 min 20 s), then `01_finals/texts/report.md`, then `00_OPEN_ME.html` last. Nothing else was touched, and the first version stays as delivered. Verified: every copy matches D: in size, date and content, P: holds 47/47 files of the package, and robocopy finds no difference. pCloud's cache is `D:\pcloud-cache`, so C: was not touched (34 GB free throughout). pCloud then uploaded at about 2.5 MB/s, with the report and viewer queued behind the video: about 1 h 40 min, the queue expected empty around 18:00. `python3 _tools/pcloud_push.py --wait-only` shows when it is empty; the team can download from then on.
