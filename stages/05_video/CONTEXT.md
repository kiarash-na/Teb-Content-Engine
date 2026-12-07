# 05_video - the YouTube long-form

One job: turn the static wide camera file into a finished, graded, tightened episode whose picture matches the mastered audio to the frame, with title card, lower thirds, chapter tags, info cards and an end screen.

## Inputs
- Working (this run): the camera file in `episodes/{epNNN}/raw/`, `02_transcribe/sync.json` and `transcript.json`, `03_edit-plan/edl.json`, `04_audio/ep{NNN}_youtube_audio.wav`
- Working (this run, written once per episode): `05_video/grade.json`, `framing.json`, `overlays.json`
- Reference (every run): `_shared/people/` (lower thirds), `_shared/brand/` (the templates import the tokens), `_shared/platforms.md`

Do NOT load: `timeline.json`, media, or the template code in `_tools/motion/` unless a template must change.

## Process
Run from the workspace root, with `E=episodes/epNNN` and `V=$E/05_video`.
1. Grade, once: `_tools/py _tools/grade.py --video <cam> --roi <white wall box> [--roi …] --outdir $V --duration <s>`. Look at `grade_check.png`.
1b. Screens in shot, once (standard since 2026-12-07): if a TV or monitor is visible, it usually beats against the frame rate (a 60 Hz screen at 50 fps: a dark band rolls down it every 5 frames). `_tools/py _tools/deflicker.py --video <cam> --roi X Y W H --out <work>/tv_patch.mp4`, with the ROI = the screen's visible area plus a few px, even numbers (ep086: `600 118 816 480`). It finds the beat period itself (refuses to run if there is none), corrects only pixels that are visible screen and still (heads in front keep their own pixels), and writes a patch with the camera's exact frame timing plus `tv_patch.json` (flicker before/after). ep086: 153k frames in 17 min on the GPU. Pass `--patch` to the render (step 6). Check: on a rendered wide shot the screen's 10 + 20 Hz amplitude, median ≤ 1 level (ep086: 8.5 → 0.09).
2. Framing, once: write `$V/framing.json` (copy ep086's): head positions, 3:4 seat crops (promos) and four 16:9 shots: `wide`, `two` (about 1.2×), `lean_<person>` (about 1.35×, never more than 1.5×: the source is 1080p). Check all four on a still.
3. Overlays, once: `$V/overlays.json` lists the info cards (fact checks, "for scale" notes) anchored to recorder time; `**x**` marks the key figure. Lower thirds and chapter tags are automatic.
4. Plan: `_tools/py _tools/longform_plan.py --edl $E/03_edit-plan/edl.json --transcript $E/02_transcribe/transcript.json --framing $V/framing.json --overlays $V/overlays.json --people _shared/people --out $V/timeline.json --tag SxEyy`. It follows the audio assembly exactly (`tebkit.assembly`), changes the shot at every edit joint and on long speaker turns, and writes the YouTube chapters.
5. QA stills of the graphics before rendering: `cd _tools/motion && node stills_many.mjs <jobs.json> <public> <outdir> 0.6`, composited on a real frame.
6. Render: `_tools/py _tools/longform_render.py --timeline $V/timeline.json --video <cam> --sync $E/02_transcribe/sync.json --grade $V/grade.json --framing $V/framing.json --audio $E/04_audio/ep{NNN}_youtube_audio.wav --workdir $V/work --out $V/ep{NNN}_youtube.mp4 --jobs 5 [--patch <work>/tv_patch.mp4]`. About 75 min on this machine, mostly the shots (CPU-bound); a rerun skips finished shots. `--steps` runs part of it. Heavy files go on D: (the WSL disk sits on a nearly full C:), and the run goes in a memory-capped scope: `systemd-run --user --scope -p MemoryHigh=6G -p MemoryMax=7G --quiet _tools/py ...`. A timeline shot of kind `card` is a still (an opening card) with fades; overlays can name another template, such as `LowerThirdTEB` (TEB's own name-tag look, used for ep086 final 2).

## Outputs
- `ep{NNN}_youtube.mp4`: 1920×1080 50p, H.264 High, closed 25-frame GOP, AAC 320k, −14 LUFS
- `ep{NNN}_youtube.qc.json`, `timeline.json` (shots, overlays, chapters), `work/` (shots, graphics, base; delete after delivery)

## Check
`longform_render.py` prints `pass`: frame count equals the timeline, loudness −14 ±0.5 LUFS and ≤ −0.5 dBTP, and lip sync under 20 ms at 8 random points (the camera's room audio cross-correlated with the final audio). Then a person watches the full cut at 1.5×.
