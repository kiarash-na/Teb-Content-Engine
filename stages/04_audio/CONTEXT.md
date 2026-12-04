# 04_audio - studio voice and the episode masters

One job: turn the two raw mic tracks into a clean, even, studio-sounding voice, and assemble the episode audio with its music bed for Spotify and YouTube.

## Inputs
- Working (this run): the two mic WAVs in `episodes/{epNNN}/raw/`, `02_transcribe/work/activity.json` (who talks when), `03_edit-plan/edl.json`
- Reference (every run): `_shared/music/music.md` (SOURWAH is the podcast bed, intro and outro only), `_shared/platforms.md` (loudness targets)

Do NOT load: any audio or JSON into the model context. Everything here is scripts; the model reads only the one-line verdict and `qc.json`.

## Process
Run from the workspace root, with `E=episodes/epNNN`.
1. `_tools/py _tools/audio_master.py --tracks <MIC1> <MIC2> --names <person on mic1> <person on mic2> --activity $E/02_transcribe/work/activity.json --edl $E/03_edit-plan/edl.json --bed _shared/music/sourwah-ft-fabien-darcy-its-a-vibe-instrumental.wav --outdir $E/04_audio` (about 8 min, 8 GB RAM is enough). What it does:
   - de-bleed: each mic down 22 dB while its speaker is silent (masks from `activity.json`);
   - voice chain: +18 dB, 80 Hz high-pass (the room rumbles at 31 Hz), FFT denoise, −2.5 dB at 300 Hz (boxiness), +2 dB at 4.2 kHz (presence), air shelf, de-esser, 3:1 compressor; both voices matched to −20 LUFS;
   - `voice_master.wav` in recorder time (promos and the video reuse it);
   - assembly from the EDL with 20 ms crossfades; SOURWAH solo in the intro, ducked 18 dB under the first words, out after 12 s; back in under the last 20 s, up after the goodbye;
   - masters with `_tools/master.py`: linear gain plus a 4×-oversampled true-peak limiter. **Never loudnorm's dynamic mode**: it rides the gain and lifts the noise in every pause.
2. To change only the loudness or the masters, add `--from-premaster` (about 2 min).
3. Model QA: read `qc.json`. If it fails, fix the cause (a setting), never the numbers.

## Outputs
- `ep{NNN}_spotify.mp3` (320k, 44.1 kHz) and `.wav`: −16 LUFS, ≤ −1.5 dBTP, the Spotify edition
- `ep{NNN}_youtube_audio.wav`: −14 LUFS, ≤ −1 dBTP, 48 kHz, for the 05_video mux
- `voice_master.wav`, `qc.json`, `ab/` (raw vs master at equal loudness: thesis, crosstalk, quiet pauses), `work/` (not for reading)

## Check
`qc.json` verdict `pass`: Spotify −16 ±0.5 LUFS and ≤ −1 dBTP; YouTube −14 ±0.5 and ≤ −0.5 dBTP; bleed down ≥ 15 dB on both mics; noise floor ≥ 40 dB below speech; assembled length within 1 s of the EDL. Then a person listens to the three A/B pairs and to the intro and outro.
