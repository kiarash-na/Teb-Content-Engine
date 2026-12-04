# 01_ingest - copy, inventory and measure the raw

One job: get an episode's raw media into `episodes/epNNN/raw/` as an exact copy, and fill the card with what each file is and how it measures.

## Inputs
- Working (this run): the source folder on the drive (e.g. `P:\TEB\<folder>\Raw`) and any prep docs from the guest or host
- Reference (every run): `../../_templates/episode/CONTEXT.md`, `../../_templates/episode/report.md`

Do NOT load: other episodes, `_shared/` (not needed to ingest).

## Process
1. Copy `_templates/episode/` to `episodes/epNNN/`. Copy the raw with robocopy (see the pCloud note in the user's memory). Afterwards compare every file size with the source. Prep docs and articles go in `sources/` verbatim.
2. Probe each file (`ffprobe`): codec, rate, channels, duration. Read the camera XML for the true recording date, because recorder clocks lie.
3. Measure each voice track (loudness, peaks) and the mic dominance/bleed (`_tools/gate.py` prints it). Measure the picture (`signalstats` levels; RGB of a white-wall patch). Write the numbers into the card and the "What it was" column of `report.md`.
4. Map tracks to people (talk share and turn length suggest the host; the transcript confirms) and seats to people.

## Outputs
- `episodes/epNNN/CONTEXT.md` (card: raw inventory, sources, tracks to people, notes), `report.md` (before column), `terms.txt` (names and jargon from the sources)

## Check
A person confirms who is on which track and seat. Until then, `status: raw`.
