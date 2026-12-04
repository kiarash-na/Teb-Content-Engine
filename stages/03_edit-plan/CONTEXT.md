# 03_edit-plan - the paper edit

One job: decide, on paper, what the episode and its promos are made of. This is the main judgment call of the pipeline. Everything after it is scripts reading the plan.

## Inputs
- Working (this run): `episodes/{epNNN}/02_transcribe/transcript.md` (the only long read of the pipeline)
- Working (this run): `episodes/{epNNN}/sources/` (to check every figure said on air, and for the trailer's questions)
- Reference (every run): `_shared/brand/brand.md` (voice), `_shared/definition-of-done.md`

Do NOT load: `transcript.json`, `edl.json` (scripts read them), other episodes' plans.

## Process
1. Read `transcript.md` once. Write `03_edit-plan/edit-plan.md` (copy ep086's as the pattern). Every in/out point is a **quoted phrase plus an approximate time**, never a number typed by hand:
   - shape: cold open (2-3 clips, about 30 s), intro length, where the main part starts and ends, outro length;
   - cuts (digressions, false starts, anything the guest asked to drop);
   - chapters (title + first words, at least 3, the first at the start of the main part);
   - highlights R1… for reels (15-60 s each, self-contained, a hook line for the screen);
   - trailer bites T1… (2-6 s each, the punchiest lines) and the trailer script;
   - title options; flags for the guest (facts to check, sensitive lines, unclear audio).
2. Resolve it to exact times: `_tools/py _tools/resolve_plan.py --plan $E/03_edit-plan/edit-plan.md --transcript $E/02_transcribe/transcript.json --out $E/03_edit-plan/edl.json`. It must print `pass`. A quote it cannot find is a typo in the plan: fix the plan, not the script. Pauses over 1.5 s are shortened to 0.6 s automatically.

## Outputs
- `edit-plan.md` (for people), `edl.json` (segments, cold open, chapters in output time, highlights, trailer bites; for scripts)

## Check
`resolve_plan.py` prints `pass` (every quote found once, chapters ≥ 10 s apart, total length sane). Then **a person approves the plan**, flags included. Promos may be built before approval; nothing is delivered before it.
