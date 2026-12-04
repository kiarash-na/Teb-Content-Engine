# 02_transcribe - sync and a speaker-labelled transcript

One job: map camera time to recorder time, and turn the two isolated mic tracks into one word-timed, speaker-labelled transcript that people and the LLM can read.

## Inputs
- Working (this run): the camera file and the two mic WAVs in `episodes/{epNNN}/raw/` (names from the card's raw inventory)
- Working (this run): `episodes/{epNNN}/CONTEXT.md` (tracks to people)
- Reference (every run): `episodes/{epNNN}/terms.txt`

Do NOT load: `*.words.json` or `transcript.json` into the model context (scripts read them), other episodes, `_shared/`.

## Process
Run from the workspace root, with `E=episodes/epNNN` and `O=$E/02_transcribe`. Scripts need no tokens beyond the command and its one-line result.
1. Sync: `_tools/py _tools/sync.py --cam $E/raw/<camera> --rec <MIC1> <MIC2> --out $O/sync.json`. It must print `pass`.
2. Gate: `_tools/py _tools/gate.py --tracks <MIC1> <MIC2> --names mic1 mic2 --outdir $O/work`. This gives the speech masks (also reused by `04_audio`) and the gated tracks.
3. Transcribe, three passes (GPU, about 3 min per file):
   `_tools/py _tools/transcribe.py --in $O/work/mic1.gated.wav $O/work/mic2.gated.wav $O/work/mix.wav --outdir $O/work --terms $E/terms.txt`, then
   `_tools/py _tools/transcribe.py --in $O/work/mix.wav --outdir $O/work --terms $E/terms.txt --chunk 15 --suffix .c15`.
   Each pass fails in different places (per-mic skips chopped audio, 30 s chunks skip whole sentences), so a third pass with other chunk boundaries breaks the ties.
4. Merge by vote and QC: `_tools/py _tools/merge.py --words $O/work/mic1.gated.words.json $O/work/mic2.gated.words.json --tracks <MIC1> <MIC2> --speakers <person on mic1> <person on mic2> --mix $O/work/mix.words.json --mix2 $O/work/mix.c15.words.json --sync $O/sync.json --outdir $O --terms $E/terms.txt --corrections $O/corrections.tsv`
5. QA by the model: read `check.md` and the flagged spans in `qc.json` (merged-only, mix-only, speech without words). Skim `transcript.md` for misheard names, numbers and jargon. Put fixes in `corrections.tsv` (`wrong<TAB>right`) and rerun step 4. Never hand-edit `transcript.json`.

## Outputs
- `sync.json`, `transcript.json` (every word: speaker, t, end, t_cam, score, flags), `transcript.md`, `qc.json`, `check.md`, `corrections.tsv`, and `work/` (gated audio and raw ASR, not for reading)

## Check
`check.md` first line `pass`: agreement with each pass ≥ 90%, no hallucination loops, no speech gap ≥ 3 s without words, low-score words ≤ 5%. The model's QA notes are appended under it. Then a person reads three random minutes of `transcript.md` against the audio.
