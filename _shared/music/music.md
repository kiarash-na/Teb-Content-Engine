---
type: reference
status: draft  # tracks supplied by the user 2026-11-17; licence details still to record
---

# Music library - licensed tracks and what each one is for

One row per track. Beat maps are generated once per track by script and reused by every episode, so no tokens are spent on re-analysis. Music files never go into git.

| Track | File | Role | Length | Format | Loudness |
|---|---|---|---|---|---|
| Ikoliks - *How Ya Feeling Out There* | `ikoliks-how-ya-feeling-out-there.wav` | **trailer bed** for the Instagram, LinkedIn and YouTube trailers. Energetic, so cuts and type land on its beats | 2:06 | WAV 44.1 kHz / 24-bit stereo | −8.5 LUFS (loud master) |
| SOURWAH feat. Fabien Darcy - *It's a Vibe* (Instrumental) | `sourwah-ft-fabien-darcy-its-a-vibe-instrumental.wav` | **podcast intro/outro bed**: fade in under the cold open and intro, duck under speech, fade out at the end | 2:14 | WAV 44.1 kHz / 24-bit stereo | −11.0 LUFS |

## Beat maps and highlights
- Each track gets `<file>.beats.json` with tempo, beats, downbeats, sections, drops and an energy curve. Remotion templates read it to put cuts and text on the beat. Command: `_tools/py _tools/beatmap.py <track>.wav --qc-dir _shared/music/qc` (writes a click-track MP3 and a plot for checking).
- The "highlights" of a track are picked once per track, not once per episode.

### Ikoliks: trailer map (90.91 BPM, 4/4, 1 bar = 2.64 s, steady: beat CV 1.6%)
| Time | What happens | Use in a trailer |
|---|---|---|
| 0.0-11.0 | ambient build, no kick | hook questions on screen, tension |
| **11.0** | first drop, full groove | **the reveal** ("It doesn't cost $20.") |
| 24.4 / 40.3 / 51.0 / 67.0 | phrase drops (every 4-6 bars) | section changes: new question, soundbite or number |
| 75.0-96.3 | breakdown (quieter) | room for a spoken soundbite |
| **96.3** | re-entry drop | second-act punch or end card |
| 118-126 | fade out | end card / logo |
Cuts: the 35 s cut is **5.5-40.3 s** (2 bars of build, drop at 5.5 s into the cut). The 50 s cut is **0-51.0 s**.

### SOURWAH: podcast bed map (about 88 BPM, loose grid)
Groove from 0 s, breakdown 32-57 s (bass out), re-entry 57.7 s, outro tail from about 126 s to the end (134 s). Intro: play from 0 under the cold open and the title card, then duck under the first words. Outro: the last 20 s (114-134 s) under the goodbye, fading out with the track's own tail.

## Licence
- Both tracks: **Artlist, royalty-free**, under Kiarash's licence. He confirms it covers this use (2026-11-17) and can add tracks when needed.
- Roles are fixed: **Ikoliks = trailers only. SOURWAH = podcast intro/outro only.** Don't swap them.
- If YouTube raises a Content ID claim, clear it through Kiarash's Artlist account.
- More tracks or SFX: search Artlist's catalogue through the Artlist MCP and add each to this table with its role.
