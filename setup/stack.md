---
type: decision
status: proposed  # researched 2026-11-17 (versions verified that day); becomes "installed" after step 0 of the roadmap
---

# Stack - tools, versions, access and why

Code-first and agent-driven. Claude Code runs scripts in `_tools/`. The long-form goes through **ffmpeg**, and everything animated goes through **Remotion**. The LLM only makes judgment calls. Everything runs locally on this machine (WSL2, RTX 3080 10 GB, 8 GB RAM).

**Policy (Kiarash, 2026-11-17): free and open source only.** No paid services. Where a free tool is missing, find an open-source equivalent or build it in `_tools/`. Artlist and Higgsfield are available through Kiarash's existing accounts, used only per the brand rule.

## The picks
| Job | Pick | Why this, not the alternatives | Notes |
|---|---|---|---|
| Transcript + word timings | **WhisperX 3.8.6** (faster-whisper 1.2.1, large-v3 fp16, wav2vec2 alignment), run on **each iso track separately**, no diarization | fits 10 GB; forced-aligned word times; no HF token needed. Parakeet is faster but needs NeMo; 30B+ models don't fit | ~3 min per track. If GPU init fails, pin ctranslate2 4.8.x |
| Who said what | own script: per-word energy dominance between the two tracks | the iso tracks make it exact. Bleed shows up as ±12 dB clusters, near-ties are flagged as overlap, and duplicate "ghost words" from bleed get dropped | numpy/scipy/soundfile |
| Sync camera ↔ mics | own script: cross-correlation of envelopes at start and end gives offset + drift | no clap needed | |
| Voice cleanup (local) | own **bleed mask** script → **DeepFilterNet3** `deep-filter` 0.5.6 static binary (`-a 12..18` caps attenuation, a built-in wet/dry) → ffmpeg EQ, de-ess, compressor, per-turn leveling | no Python/torch needed for denoise. Generative enhancers risk a synthetic voice | the bleed mask is our design, so A/B it against the paid fallback |
| Voice cleanup (if the bleed mask isn't enough) | open-source only: reference-based spectral subtraction of the other mic (our script), then speech-enhancement models to A/B (e.g. ClearerVoice/MossFormer2, Sidon) | paid tools (Auphonic) are ruled out by policy | A/B by ear, loudness-matched |
| Loudness | ffmpeg `loudnorm` two-pass `linear=true`; pyloudnorm 0.2.0 for QC | tested here: −15.96 LUFS / −1.21 dBTP | Spotify/RSS −16; YouTube and social −14; all ≤ −1 dBTP |
| Music bed | ffmpeg: fade in 1.5 s, `sidechaincompress` duck under voice, fade out 4 s | recipe tested on this ffmpeg build | bed 18-25 dB under speech, release 0.8-1.5 s |
| Beat maps | **Beat This! 1.1.0** (beats, downbeats; MIT) + **librosa ≥0.11** (tempo, energy, sections, drops) | modern, no nvcc; allin1/madmom/BeatNet are stale or non-commercial | JSON stored in seconds; frame = round(t × fps). Feed WAV, not MP3 |
| Long-form edit | **ffmpeg from an EDL JSON**, in ~5-min chunks, NVENC, stream-copy concat | Remotion would push 153k frames through Chrome (hours) | static per-episode grade; punch-ins ≤1.3× |
| Colour | one static grade per episode: white-wall ROI gains (clamped ±8%) → `colorchannelmixer`, `eq`, gentle `colortemperature` | per-frame auto-correct flickers | verified with `signalstats` before/after plus waveform/vectorscope PNGs |
| Reframe (punch-ins, vertical) | **YuNet** face detector (OpenCV, MIT) at 1 fps → median x per seated person → crop path from speaker timing (≥2 s dwell, 0.7 s ease) | no maintained tool takes external speaker timing. YOLO-face is AGPL; InsightFace weights are non-commercial | |
| Upscale vertical crops | Lanczos (`scale_cuda`) + CAS sharpen 0.3 + light grain. Optional Real-ESRGAN blend 30-40% if an A/B wins | only 1.78× (9:16) or 1.25× (4:5); AI upscalers make 120 px faces plastic | no Vulkan in WSL, so skip ncnn tools |
| Motion graphics | **Remotion 4.0.544**, every `@remotion/*` pinned to one version; official agent skills (`npx create-video@latest --skills`) | props-JSON templates: per episode we write data, not code | render with `--concurrency=3 --disallow-parallel-encoding`; 25 or 50 fps, never 30 |
| Captions | Remotion `createTikTokStyleCaptions` (2-4 words per page, active word in `highlight`, spring pop); `serializeSrt` for YouTube/LinkedIn | word timings come straight from WhisperX | long-form gets an SRT upload, not burned-in captions |
| Thumbnail | Remotion still + best face frame (YuNet + sharpness) | same tokens and fonts as the video | |
| Screen flicker | own `_tools/deflicker.py` (torch on the GPU): each visible, still screen pixel takes its mean over one beat period | a 60 Hz TV filmed at 50 fps beats at 10 Hz. One gain per area over-corrects the bright lines (the camera's highlight roll-off); the period mean is exact at any brightness | ep086: 51 min of 1080p50 in 17 min; flicker median 8.5 → 0.09 levels |
| Reference videos | **yt-dlp** 2026.12.6 (`uv tool install yt-dlp`), `--download-sections "*0-240"` for just the minutes needed | to measure TEB's own graphics (name tag, opening card) on their uploads | YouTube asks for a JS runtime for some formats; the 1080p H.264 DASH stream works without |
| Generated media | **Artlist** and **Higgsfield** MCP (project `.mcp.json`) | only per the rule in [brand](../_shared/brand/brand.md) | Higgsfield CLI (`npm i -g @higgsfield/cli`) only if we script batches |
| Resolve hand-off (optional) | OpenTimelineIO / EDL export | only if a human finish is wanted; Resolve runs on Windows | adapters are old, so test a round trip first |

## Install plan (roadmap step 0)
1. Python: `uv venv -p 3.12 .venv`, then `uv pip install -r requirements.txt` (the exact versions ep086 ran on). The direct picks, if starting fresh: `uv pip install whisperx==3.8.6 "nvidia-cudnn-cu12==9.*" beat-this==1.1.0 "librosa>=0.11" opencv-python-headless numpy scipy soundfile pyloudnorm==0.2.0 markdown`. About 4-5 GB with CUDA torch. Models download on first run (large-v3 about 3 GB).
2. Denoise binary: `deep-filter-0.5.6-x86_64-unknown-linux-musl` from the DeepFilterNet GitHub release → `_tools/bin/deep-filter`.
3. Motion project: `_tools/motion/`, scaffolded with `npx create-video@latest --skills`, pinned to 4.0.544, plus captions, google-fonts (Inter, JetBrains Mono), transitions, media-utils, layout-utils and shapes.
4. Access: sign in to Artlist and Higgsfield via `/mcp` (one-time, browser).

## Access status
| Service | How | Status |
|---|---|---|
| Artlist MCP | `https://mcp.artlist.io/mcp` (HTTP, OAuth) in `.mcp.json` | **connected** 2026-11-17. It can also search Artlist's music/SFX catalogue |
| Higgsfield MCP | `https://mcp.higgsfield.ai/mcp` (HTTP, OAuth) in `.mcp.json` | **connected** 2026-11-17 |

## Licences to respect
- Remotion: free tier. Kiarash is a team of 1 (confirmed 2026-11-17). Re-check if the team reaches 4.
- Fine for commercial use: YuNet (MIT), Beat This! (MIT), WhisperX (BSD-2), DeepFilterNet (MIT/Apache).
- Avoided on purpose: YOLO-face (AGPL), InsightFace weights (non-commercial), madmom models (CC BY-NC-SA).
- Music: see [music](../_shared/music/music.md).

## Gotchas
- 8 GB RAM in WSL: keep Remotion concurrency at about 3, set the offthread video cache to 1 GB, and render long-form in chunks.
- Bleed makes Whisper hear "ghost words" on the wrong track. The speaker script removes them.
- 50p source: export 25 or 50 fps only, because 50 → 30 judders. LinkedIn gets 25.
- NVENC and `scale_cuda` work in this WSL; Vulkan/libplacebo do not.
- The safe zones for Reels/LinkedIn are community consensus, not official. Check in the app before locking templates.
- Never use ffmpeg `loudnorm` in its default (dynamic) mode for masters: it rides the gain and lifts the noise in every pause. `_tools/master.py` does linear gain + a 4x-oversampled true-peak limiter instead.
- The grade must not run in float RGB (`gbrpf32le`): `eq` only takes YUV, so ffmpeg hides two conversions around it and the chain drops to 27 fps. `grade.py` writes the equivalent fast chain (16-bit RGB gains, `eq` in full-range YUV): same picture to 0.44/255.
- Long-form shots are CPU-bound (crop + Lanczos + grade + sharpen at about 25 fps per process; 5 in parallel saturate 16 cores, about 55 min for a 50 min episode). Next to try: `-hwaccel cuda` decode to free the CPU from H.264 decoding.
- Remotion's bundler does not follow symlinks in the public dir: stage media as hard links or copies.
- Remotion 4.0.544 renamed `Audio` to `Html5Audio` and `startFrom` to `trimBefore`; overlays with alpha render as ProRes 4444 (`yuva444p10le`).
- A Remotion `OffthreadVideo` plays on its parent Sequence's clock: one placed mid-composition must sit in `<Sequence from={start}>`, or it starts at frame 0 and shows a frozen last frame by the time it appears (ep086 trailer v1). Check: frame difference inside the card between two times must be > 0.
- Filters can delay audio: `afftdn` adds 25 ms and `alimiter` adds its attack time (5 ms by default) unless `latency=1`. Uncompensated, picture and sound drift apart (ep086 v1 ran 33 ms late). `audio_master.py` measures and trims the chain's delay and checks the voice master against the raw mics; `clips.py` and `longform_render.py verify` check lip sync against the camera's own audio.
- Never `pkill -f` a pattern that also appears in your own command line: it kills the shell running it (exit 144).

Sources: the research reports of 2026-11-17 cite whisperX, faster-whisper, DeepFilterNet, Auphonic multitrack and pricing, CPJKU/beat_this, the Remotion docs (license, skills, hardware acceleration, captions, transparent video), opencv_zoo (YuNet), Real-ESRGAN, and the platform help pages listed in [platforms](../_shared/platforms.md).
