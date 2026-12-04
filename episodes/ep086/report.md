---
type: report
episode: ep086
status: done  # all rows filled 2026-11-18; the Delivered table is written by _tools/deliver.py
---

# ep086 - production report

What came in, what we found, what we did, and the measured result. This doubles as the "what we did" summary for TEB.

## Audio
| Aspect | What it was (measured) | What we did | Result (measured) |
|---|---|---|---|
| Voice level | both mics about −35 LUFS integrated (speech RMS −33/−35 dBFS), peaks −7/−8 dBFS: recorded quiet | +18 dB in a 32-bit float chain, each voice matched to −20 LUFS | both speakers equally loud (matching gains +7.3 / +6.8 dB) |
| Background noise | in the pauses −57.6 / −54.7 dBFS against speech at −45 / −41: only 12-13 dB of headroom. Mostly rumble at 31 Hz | 80 Hz high-pass for the rumble, FFT denoise set from the measured floor, and the de-bleed gate (below) closing each mic in its speaker's pauses | noise floor 47.5 dB below speech |
| Bleed between mics | each mic hears the other speaker only about 12 dB lower, so mixing them raw sounds roomy and phasey | each mic turned down 22 dB whenever its speaker is silent, with masks from the transcript stage (15 ms open, 120 ms close) | bleed down 21.7 dB (Daniel's mic) and 21.3 dB (Kiarash's mic) |
| Room sound / reverb | white walls and a hard table, likely reflective: to judge by ear | the de-bleed removes the second, roomier copy of each voice, which is most of the audible room | to judge by ear: `04_audio/ab/` |
| Tone (EQ) | dynamic mics on boom arms, a little off-axis for one speaker (frame at 10:00) | −2.5 dB at 300 Hz (boxiness), +2 dB at 4.2 kHz (presence), +1.5 dB air shelf at 9.5 kHz | to judge by ear: `04_audio/ab/` |
| Sibilance | not measured | gentle de-esser on each voice | to judge by ear |
| Dynamics / evenness | loudness range 15-18 LU per mic, so very uneven | 3:1 compressor per voice, light 2:1 glue on the mix | loudness range 2.6 LU: even, still natural for speech |
| Loudness master | none: raw recorder files | linear gain plus a 4×-oversampled true-peak limiter (no automatic gain riding, so pauses stay quiet) | Spotify −16.0 LUFS / −1.7 dBTP; YouTube −14.0 LUFS / −1.2 dBTP |
| Music bed (intro/outro) | none | SOURWAH "It's a Vibe" (instrumental): 6 s solo intro, ducked 18 dB under the first words, out after 12 s; back in under the last 20 s, up after the goodbye | exact envelope from the edit plan, nothing ridden by hand |

## Picture
| Aspect | What it was (measured) | What we did | Result (measured) |
|---|---|---|---|
| White balance | warm cast: the white wall reads R200 G192 B180 (R−B ≈ +20) | one static grade measured on the wall in 12 frames: 70% of the cast removed (a hint of warmth stays), contrast +6%, saturation +8% | wall R215 G213 B209 (spread 19.7 → 5.9) |
| Exposure / contrast | healthy: luma 10th-90th percentile 38-224 (of 16-235), some super-whites up to 255. No grade applied | | |
| Framing | one static wide shot, two people about 500 px wide each, cluttered table, headroom wasted | promos: a 3:4 crop per seat with lead room, cut to whoever is talking. Long-form: four framings from the one camera (wide, two-shot, a lean-in on each speaker), changing at every edit joint and on speaker turns of 4 s or more; crops at most 1.35× of the 1080p50 source | long-form: 254 shots, average 11.5 s (Kiarash lean-in 96, wide 56, two-shot 55, Daniel lean-in 50); promos: active-speaker close-ups |
| Sync audio ↔ video | camera and recorder run separately (camera about 22 s longer). Recorder clock wrong (2020) | automatic sync: GCC-PHAT cross-correlation in 9 windows, linear fit. Our own check caught a 33 ms lag in the first render (the noise reducer delays audio 25 ms, the limiters 7 ms): now measured and compensated in the chain, and every output is checked against the camera's own audio | offset −8.127 s, drift 1.3 ppm, max residual 3 ms. Final files: long-form 1.2-2.3 ms at 8 points, every promo clip within ±4 ms (a frame is 20 ms) |

## Edit and packaging
| Aspect | What it was | What we did | Result |
|---|---|---|---|
| Length / pacing | 51:04 raw, continuous talk | one digression cut (the sandbox tangent at 19:25); 62 pauses over 1.5 s shortened to 0.6 s | 49:30 (84 s of dead air removed) |
| Structure (cold open, chapters) | none | 32 s cold open from three of the strongest lines, 6 s intro on the music bed, 13 chapters, 12 s outro | chapters ready for YouTube and Spotify |
| Graphics (intro, lower thirds, end card) | none | Remotion graphics in TEB's tokens: title card, 4 lower thirds, 12 chapter tags, 1 info card (flag F2: "one chatbot answer ≈ 0.3 Wh", Epoch AI), end screen with the right half kept clear for YouTube's end-screen elements | composited in one pass over the edit; 148,491 frames, exactly the timeline |
| Captions | none | 3-pass transcription vote (per-mic + 2 mix passes), word-level timing, speaker from mic loudness | 7,392 words, 97-98% agreement between passes, 0 speech gaps, 2.5% low-confidence words |
| Trailer | none | 44 s beat-synced trailer on the Ikoliks track (cuts and type on its beat map): Daniel asks twice, Kiarash answers in four bites, a sourced number roll; music ducks 14 dB under every voice. Our own text never asserts the $500 (flag F6) | 3 formats: 16:9 1920×1080 50 fps, 9:16 1080×1920 50 fps, 4:5 1080×1350 25 fps; each −14.0 LUFS, ≤ −2.1 dBTP; voice level with the music |
| Reel | none | R1 (35 s): active-speaker cut (5 shots, both speakers), word-by-word captions with fillers and echoes left out, a hook card and an end card | 9:16 (Instagram) and 4:5 (LinkedIn, 25 fps), −14.0 LUFS |
| Thumbnail and copy | none | thumbnail in the Season 2 style (gold "$20?", guest portrait, name pill); a cover still per promo; copy for YouTube (title, description with chapters, tags, pinned comment, upload settings), the trailer and the Short, Spotify, LinkedIn (TEB, Kiarash, Daniel, first comment), Instagram (trailer, reel, stories), alt text and a posting plan; English subtitles (SRT/VTT) | YouTube title 98 of 100 characters; 23 paste-ready texts; every figure attributed or sourced; 919 caption cues, ≤ 42 characters a line |

## Delivered
All files are in `deliver/` (measured by `_tools/deliver.py`).

| File | Platform | Spec (measured) |
|---|---|---|
| `ep086_youtube.mp4` | YouTube (full episode) | 1920×1080 50 fps H264, AAC 48 kHz 319k, 49:30, -14.0 LUFS, -1.0 dBTP, 15420.0 MB |
| `ep086_spotify.mp3` | Spotify (upload) | MP3 44.1 kHz 320k, 49:30, -16.0 LUFS, -1.6 dBTP, 118.8 MB |
| `ep086_spotify.wav` | Spotify master (archive) | PCM_S24LE 48 kHz, 49:30, -16.0 LUFS, -1.7 dBTP, 855.3 MB |
| `ep086_reel-R1_4x5_cover.jpg` | post cover (upload with the video) | 1080×1350, 166 kB |
| `ep086_reel-R1_4x5_linkedin.mp4` | LinkedIn | 1080×1350 25 fps H264, AAC 48 kHz 295k, 35.2 s, -14.0 LUFS, -1.3 dBTP, 18.9 MB |
| `ep086_reel-R1_9x16_cover.jpg` | post cover (upload with the video) | 1080×1920, 223 kB |
| `ep086_reel-R1_9x16_instagram.mp4` | Instagram Reels | 1080×1920 50 fps H264, AAC 48 kHz 295k, 35.2 s, -14.0 LUFS, -1.3 dBTP, 33.5 MB |
| `ep086_trailer_16x9_cover.jpg` | post cover (upload with the video) | 1920×1080, 201 kB |
| `ep086_trailer_16x9_youtube.mp4` | YouTube (trailer) | 1920×1080 50 fps H264, AAC 48 kHz 318k, 44.3 s, -14.0 LUFS, -2.1 dBTP, 28.4 MB |
| `ep086_trailer_4x5_cover.jpg` | post cover (upload with the video) | 1080×1350, 143 kB |
| `ep086_trailer_4x5_linkedin.mp4` | LinkedIn | 1080×1350 25 fps H264, AAC 48 kHz 319k, 44.3 s, -14.0 LUFS, -2.4 dBTP, 19.2 MB |
| `ep086_trailer_9x16_cover.jpg` | post cover (upload with the video) | 1080×1920, 200 kB |
| `ep086_trailer_9x16_instagram-reels.mp4` | Instagram Reels, YouTube Shorts | 1080×1920 50 fps H264, AAC 48 kHz 318k, 44.3 s, -14.0 LUFS, -2.1 dBTP, 31.1 MB |
| `copy.md` | all: titles, descriptions, posts | 13 kB |
| `ep086_captions_en.srt` | YouTube / Spotify captions | 72 kB |
| `ep086_captions_en.vtt` | web player captions | 68 kB |
| `ep086_thumbnail_youtube_1280x720.jpg` | YouTube thumbnail | 1280×720, 177 kB |
| `ep086_thumbnail_youtube_1920x1080.png` | YouTube thumbnail | 1920×1080, 1.7 MB |
| `episode-page.json` | theenergybridge.eu episode page | 7 kB |
| `episode-page.md` | theenergybridge.eu episode page | 6 kB |
| `report.md` | TEB: what we did | 6 kB |
