# TEB Content Engine

Turns raw podcast recordings for The Energy Bridge (theenergybridge.eu) into a ready-to-post episode pack: the full episode for YouTube and Spotify, a beat-synced animated trailer, reels, a thumbnail, copy, and a production report.

Form: a record library where each record runs a pipeline. Every episode is one folder under `episodes/`, and every episode goes through the same stages ([the pipeline](CONTEXT.md)).
Status: pilot on ep086. Stack chosen in [stack](setup/stack.md); build order in [roadmap](setup/roadmap.md).

## Where things live
| Folder | What it holds |
|---|---|
| `episodes/` | one folder per episode: its card (`CONTEXT.md`, with a `status:` line), `report.md`, `sources/`, `raw/` media and stage outputs |
| `_shared/brand/` | factory: [brand guide](_shared/brand/brand.md), `tokens.json` (every colour/font value), logos, legacy covers |
| `_shared/people/` | one card per recurring person: name spelling, lower-third line, links |
| `_shared/music/` | licensed tracks, their roles and beat maps ([music](_shared/music/music.md)) |
| `_shared/` (files) | [definition of done](_shared/definition-of-done.md), [platforms](_shared/platforms.md) (export presets), [episode page](_shared/episode-page.md) (TEB's site format) |
| `_templates/episode/` | the stamp: a new episode starts as a copy of this |
| `_tools/` | scripts and the motion-template project; `links.py` checks links, `index.py` rebuilds `episodes/_index.md` |
| `setup/` | stack and access, roadmap, open questions, [cost](setup/cost.md) per episode (`_tools/usage.py`) |
| `_archive/` | dead files kept rather than deleted |

## Route by what just happened
| If | Go to | Then stop at |
|---|---|---|
| a new raw recording arrived | copy `_templates/episode/` to `episodes/epNNN/`, put the files in its `raw/` and any prep docs in `sources/` | the card's raw inventory, confirmed by a person |
| working on an episode | that episode's `CONTEXT.md`, then the current stage's contract | the check that stage names |
| making visuals or copy | [brand](_shared/brand/brand.md) and `tokens.json`, plus [people](_shared/people/) for names | |
| exporting anything | [platforms](_shared/platforms.md) | |
| asked for status | run `python3 -I _tools/index.py episodes`, then read [the index](episodes/_index.md) | report what exists |
| asked to show the outputs | `_tools/py _tools/viewer.py`, then point to `00_OPEN_ME.html` (root): every episode's deliverables, copy and review items in one branded page | |
| asked to hand an episode over to TEB | `_tools/package.py` (stage 07, step 8): one folder on D: with finals, raw, before/after and the team viewer | the package's verify line |
| choosing or installing tools, or connecting Artlist/Higgsfield | [stack](setup/stack.md) | |
| designing the engine | [roadmap](setup/roadmap.md), [open questions](setup/questionnaire.md) | |

## The rules
- `raw/` and `sources/` are verbatim. Never edit them. Media and music never go into git.
- Nothing moves to the next stage until the current stage's check passes.
- Repeat work is scripted: when a step runs the same way twice, it becomes a `_tools/` command, and the LLM only does the judgment calls.
- Write a stage contract the first time that stage really runs, not before.
- No AI slop: generated media follows the rule in the brand guide.
