# 06_promos - the beat-synced trailer and the reels

One job: make the promos that sell the episode: an energetic trailer whose type, cuts and flashes land on the beats of the trailer track, and talking-head reels with word-by-word captions, in every platform size.

## Inputs
- Working (this run): `03_edit-plan/edl.json` (trailer bites T…, highlights R…), `edit-plan.md` (the trailer script and hooks), `04_audio/voice_master.wav`, `05_video/grade.json` and `framing.json`, `02_transcribe/transcript.json`
- Reference (every run): `_shared/brand/brand.md` and `tokens.json` (the templates import the tokens), `_shared/music/music.md` (Ikoliks is the trailer track, its drops and bars), `_shared/people/` (names and roles on screen), `_shared/platforms.md`

Do NOT load: the template code in `_tools/motion/` unless a template itself must change, props JSONs (scripts write them), media.

## Process
Run from the workspace root, with `E=episodes/epNNN` and `P=$E/06_promos`.
1. Per-episode framing, once: `_tools/py _tools/grade.py --video <cam> --roi <white wall box> --outdir $E/05_video --duration <s>` (a static grade, 70% of the cast removed); write `05_video/framing.json` with one 3:4 crop per seat (eyes about 37% from the top, lead room toward the other speaker). Check both on a still.
2. Trailer bites: `_tools/py _tools/clips.py --edl … --ids T1 T2 … --video <cam> --sync … --grade … --voice … --transcript … --crop <speaker seat> --size 840x1120 --outdir $P/assets/clips [--trim T1:t0:t1]`. Each clip's voice is normalised to −16 LUFS so it leads the music.
3. Trailer script: write `$P/trailer.script.json` (copy ep086's). Scenes are in **beat indices**: beat 0 is two bars before the first drop, 4 beats = 1 bar. Types: `kinetic` (words on beats), `bite` (clip + headline), `numbers` (count-ups with a source line), `end`. Only sourced figures; gold only on the key number. Then `_tools/py _tools/trailer_props.py --script $P/trailer.script.json --beats _shared/music/<track>.beats.json --clips $P/assets/clips --public $P/assets --out $P`.
4. Reels: `_tools/py _tools/reel_cut.py --edl … --id R1 --transcript … --video … --sync … --grade … --framing $E/05_video/framing.json --voice … --size 960x1280 --outdir $P/assets/reels` (it cuts to the active speaker and cleans the captions), then `_tools/py _tools/reel_props.py --cut $P/assets/reels/R1.json --people _shared/people --public $P/assets --out $P --kicker "THE ENERGY BRIDGE · SxEyy" --title "The *key* title" --tag "SxEyy · The Energy Bridge podcast"`.
5. QA stills before any full render (a render costs minutes, a still costs seconds): `cd _tools/motion && [COMP=Reel] node stills.mjs <props> <public> <out-prefix> <frame> …`, then look at a tiled sheet: text fits, nothing in the Instagram UI zones (top 220 px, bottom 320 px), first frame complete.
6. Render, master and verify: `_tools/py _tools/render.py --comp Trailer|Reel --props <props> --public $P/assets --out $P/final/<name>.mp4`. It must print `pass`.

## Outputs
In `final/`: `ep{NNN}_trailer_9x16_instagram-reels.mp4`, `_4x5_linkedin.mp4` (25 fps), `_16x9_youtube.mp4`, and `ep{NNN}_reel-R1_9x16_instagram.mp4`, `_4x5_linkedin.mp4`. All H.264 + AAC 320k, −14 LUFS, ≤ −1 dBTP.

## Check
`render.py` prints `pass` for every file (size, fps, duration, loudness). Then a person watches each one with sound: bites audible over the music, words on the beat, captions in sync, names spelled right.
