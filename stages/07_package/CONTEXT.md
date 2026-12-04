# 07_package - thumbnail, copy, page data, captions, delivery

One job: everything around the media that TEB and the guest need to publish: the thumbnail, every post and description, the episode-page data, captions, and a delivery folder with the final report.

## Inputs
- Working (this run): `03_edit-plan/edit-plan.md` (titles, flags), `05_video/timeline.json` (chapters), `02_transcribe/transcript.json`, `sources/` (to check every figure)
- Reference (every run): `_shared/episode-page.md` (the page blocks), `_shared/definition-of-done.md`, `_shared/platforms.md`, `_shared/people/`, `_shared/brand/brand.md` (voice)

Do NOT load: media, other episodes' copy.

## Process
Run from the workspace root, with `E=episodes/epNNN` and `K=$E/07_package`.
1. Captions: `_tools/py _tools/captions.py --edl $E/03_edit-plan/edl.json --transcript $E/02_transcribe/transcript.json --out $K/ep{NNN}_captions_en`. It must say "longest line 42 chars" or less.
2. Thumbnail: pick an expressive frame of the guest (facing the camera, mid-sentence), crop it square into `$K/assets/thumb/guest.png`, write `$K/thumbnail.props.json` (a figure, a 3-4 word line, name, org, tag), render with `node stills_many.mjs` (comp `Thumbnail`), export 1920×1080 PNG and 1280×720 JPG. Check it at 320×180.
3. Copy (the model's judgment work): `$K/copy.md` (copy ep086's): YouTube title (≤ 100 characters), description with the exact chapters from `timeline.json`, tags, pinned comment, upload settings; the trailer and Short; Spotify; LinkedIn for TEB, the guest and the host, plus the first comment; Instagram (trailer, reel, stories); alt text; a posting plan. Every text to paste goes in a fenced box (the viewer gives each a Copy button and a character count). Every figure is either attributed to the speaker or sourced; never let our own text assert a number the speaker later corrected.
4. Page data: `$K/episode-page.json` (every block of the page format, timestamps found by phrase, never typed by hand), then `python3 -I _tools/page_md.py $K/episode-page.json` for the readable version.
5. Covers: `python3 _tools/covers.py $E` (a cover still per trailer and reel, next to the video).
6. Delivery: `_tools/py _tools/deliver.py $E` hard-links the finished files into `$E/deliver/`, measures each one and writes the report's Delivered table; fill the other `report.md` rows by hand.
7. Viewer: `_tools/py _tools/viewer.py` rebuilds `00_OPEN_ME.html` at the workspace root (every episode with a `deliver/`): watch, listen, copy texts, open folders. Open it in a browser and click through every section.
8. Hand-over: `python3 _tools/compare_stills.py $E` (raw vs final stills), write `$K/changes.json` (the raw → final highlights, every figure measured; copy ep086's), then `_tools/py _tools/package.py $E --dest /mnt/d/TEB_S2E<nn>_<Title>`. It copies finals, raw and before/after material into one folder on D: with the team version of the viewer (no internal review notes), checks every copy and every link, and must end with "N/N copies match, N/N viewer links resolve". That folder is what TEB gets.

## Outputs
`deliver/`: `ep{NNN}_youtube.mp4`, `ep{NNN}_spotify.mp3` (+ `.wav`), the trailers and reels from `06_promos/final/`, `ep{NNN}_thumbnail_youtube_1280x720.jpg`, `ep{NNN}_captions_en.srt` (+ `.vtt`), `copy.md`, `episode-page.md` (+ `.json`), `report.md`.

## Check
Captions ≤ 42 characters a line; chapters start at 00:00, at least 3, each ≥ 10 s; every number in the copy traced to the transcript or a source; flags listed for the guest. Then **TEB approves the pack**.
