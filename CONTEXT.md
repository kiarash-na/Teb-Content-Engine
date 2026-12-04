# TEB Content Engine - the pipeline

The flow in one line: copy the raw files, transcribe, plan the edit on paper, master the audio, cut the video, make the trailer and reels, package everything for each platform, then hand it to TEB.

| Stage | Job | Check | Built? |
|---|---|---|---|
| `01_ingest` | copy raw, inventory and measure it, map mics to people | the transcript or a person confirms who is who | done by hand on ep086 |
| `02_transcribe` | sync audio to video, word-level transcript per speaker, compact `transcript.md` | script finds the sync offset; spot-check 3 points | scripted (ep086) |
| `03_edit-plan` | paper edit: cuts, cold open, chapters, highlight picks for reels and trailer, trailer questions, title options | **a person approves the plan** (the big judgment call) | scripted resolve (ep086); plan awaits approval |
| `04_audio` | de-bleed, clean, level, master; Spotify edition on the intro/outro bed | script confirms loudness is in spec; a person listens to 3 spots | scripted (ep086) |
| `05_video` | grade, apply the cuts, punch-ins, lower thirds, intro/outro, chapter tags and info cards, giving the YouTube video | script checks frames, loudness and lip sync; a person watches the full cut at 1.5× | scripted (ep086) |
| `06_promos` | beat-synced animated trailer and highlight reel, in every platform size | script checks size, fps and loudness; a person watches each | scripted (ep086) |
| `07_package` | thumbnail, copy, episode-page data, SRT, final report | TEB approves the pack | scripted + judgment (ep086) |

**Where things go.** The method for a stage lives once in `stages/NN_name/CONTEXT.md`, written the first time the stage runs for real. Its outputs go inside the episode in `episodes/epNNN/NN_name/`. Templates (motion graphics and the like) take a small per-episode props file, so new episodes cost judgment tokens only.

**One-time factory work, not per episode:** beat maps for each music track (`_shared/music/`), the motion-template project (`_tools/`), and the brand tokens (`_shared/brand/tokens.json`).

**Status.** Each episode card has one `status:` line naming the last stage whose check passed: `raw → ingested → transcribed → planned → mastered → cut → promos → packaged → delivered`. The overview is `episodes/_index.md`, rebuilt by `_tools/index.py`. The "what we did" record is each episode's `report.md`.

Factory (stable for every episode): `_shared/brand/`, `_shared/people/`, `_shared/music/`, `_shared/platforms.md`, `_shared/episode-page.md`, `_shared/definition-of-done.md`
Product (new for each episode): everything under `episodes/epNNN/` except `raw/` and `sources/`
