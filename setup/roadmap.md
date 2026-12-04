# Roadmap - how the whole engine gets built

The plan, written down: what ep086 tells us, the build order (quickest wins first), and how we keep tokens low once episodes repeat. Tools are chosen in [stack](stack.md). Open questions are in [questionnaire](questionnaire.md).

## 1. What ep086 tells us
| What the raw shows | What the engine has to do about it |
|---|---|
| Two isolated mic tracks (Zoom PodTrak P8) | exact speaker labels for free: they drive the transcript, the speaker-follow framing and the captions |
| Each mic hears the other person 12 dB lower | **de-bleed is the biggest audio lever**, so do it before denoise, EQ and leveling |
| Voices at −35 LUFS | +19 dB of gain is needed and noise rises with it. Order: denoise, level, then master |
| One 1080p50 wide shot, warm cast | gentle neutral grade; punch-ins ≤1.3×; vertical crops need upscaling |
| Camera scratch audio exists | automatic sync, no clap needed |
| 51 min of continuous talk on a topic with strong numbers ($20 vs real cost, 945 TWh) | the trailer and reels sell **numbers and questions**, which kinetic type does well |

## 2. Build order: quickest win first, each step ends at a check
| Step | Build | Output you review | Why at this point |
|---|---|---|---|
| 0 | set up the stack (venv, Remotion project, MCP sign-in) | `setup/stack.md` marked installed | everything below needs it |
| 1 | **beat maps** for both tracks, plus **transcript** of ep086 (GPU) | `beats.json` with the marked highlights; `02_transcribe/transcript.md` | pure scripts, no judgment, minutes of runtime |
| 2 | **edit plan**: cuts, cold open, chapters, highlight picks, trailer questions, titles | `03_edit-plan/edit-plan.md` | the one big judgment call; cheap to fix on paper |
| 3 | **audio master and Spotify edition** on the SOURWAH bed | listen to the WAV/MP3; report rows for audio | first finished deliverable; every later output reuses the mastered audio |
| 4 | **trailer** (beat-synced kinetic type, Ikoliks track) in 9:16, 4:5 and 16:9 | three MP4s | highest marketing value; needs only steps 1-3 |
| 5 | **reel** (speaker-framed, word-by-word captions) in 9:16 and 4:5 | two MP4s | reuses the captions and framing code |
| 6 | **YouTube full episode**: grade, cuts, punch-ins, lower thirds, captions, intro/outro | full MP4 plus Spotify video | longest render, so it goes last |
| 7 | **package**: thumbnail, copy, episode-page data, SRT, final report | the pack folder, ready for TEB | assembly only |

Then **ep086 review with TEB**. Their feedback finalises `_shared/` (brand, definition of done). After that, every step that ran unchanged becomes a one-line `_tools/` command, and the stage contracts are written from what actually happened.

## 3. Keeping tokens low on repeat episodes
- **Scripts do the mechanical work** (probe, sync, transcription, beat maps, audio chain, renders, measurements for the report). A script's run costs only the command and its one-line result.
- **The LLM does judgment only**: the edit plan, highlight picks, trailer questions and copy. It reads a compact `transcript.md` (sentence-level with `[mm:ss]` and speaker), never the word-level JSON.
- **Templates take props:** each Remotion composition (trailer, reel, lower third, intro/outro, thumbnail) is fixed code, and per episode we write only a small `*.props.json`.
- **Computed once, reused forever:** beat maps per track, brand tokens, fonts and the logo.
- **Cheaper models for routine text:** caption spell-checks against the term list, copy variants and report wording go to a Haiku/Sonnet subagent; the edit plan stays on the strongest model.
- **Target per new episode:** about 30-40k tokens (read the transcript, write the plan, props and copy), plus machine time.

## 4. Cheap wins at the source (for TEB's next recordings)
- Shoot 4K on the ZV-1 (or add a second angle) for real punch-ins and clean vertical crops.
- Put the mics a fist from each mouth, on-axis, and seat people a bit further apart. That means less bleed.
- Set the P8's clock. Clear the table before rolling, and frame a little tighter.

## 5. Storage and hand-off
Raw is about 21 GB per episode. pCloud (`P:\TEB`) stays the master copy; the workspace copy can be deleted after delivery. Finished packs go back to pCloud (folder TBD).
