---
type: reference
status: live  # measured 2026-11-18; add a row per episode
---

# Cost of running the engine

What the Claude Code sessions on this workspace cost, per episode. Measure with:

```
python3 _tools/usage.py [--since YYYY-MM-DD] [--until YYYY-MM-DD]
```

It reads Claude Code's session logs for this workspace, counts every reply once (main session and helper agents), and prices the tokens at API list rates. The prices sit in the script; re-check them when models or prices change.

**A Max plan is not billed per token.** These figures are the API-equivalent value, so episodes can be compared with each other. They are not what the subscription charged. How much of the plan's 5-hour and weekly limits a session used shows in Claude Code with `/usage`.

## Per episode
| Episode | Dates | API-equivalent | Of which | What it covered |
|---|---|---|---|---|
| ep086 (pilot) | 2026-11-17 to 2026-11-18 | **$62.39** | Opus 5.5 $59.97 (462 replies), Sonnet 5.5 helper agents $2.42, Haiku 5.5 < $0.01. By day: Nov 17 $47.82, Nov 18 $14.58 | the whole engine built on this episode (every stage contract and `_tools/` script), the full episode pack, two rounds of fixes after review (frozen trailer clips, Daniel added, 33 ms lip-sync error), two WSL crashes, and the hand-over package on D: |

## Where the pilot's cost went
| Part | Cost | Why |
|---|---|---|
| Cache reads | $25.0 | 124.8M tokens: every reply re-reads the whole conversation, and one conversation ran a day and a half |
| Cache writes | $21.2 | keeping that long history in the cache, so the re-reads stay cheap |
| Output | $15.6 | everything written: code, scripts, copy, docs, and the thinking behind them |
| Fresh input | ≈ $0 | almost everything came from the cache |

## Keeping the next episodes cheap
- **Run the scripts; keep the model for judgment.** The pilot built the engine. From ep087 on, most stages are commands. The model's work is the edit plan, the trailer script, the copy, `changes.json`, and reading the checks.
- **Start a new session per stage** (or every few stages) instead of one long conversation. Cache reads grow with every reply in a long session, and they were the biggest cost line.
- **Let the checks catch problems early.** Fixes found late (lip sync after the final render, frozen clips after review) meant re-rendering and re-checking. The checks now run where each problem starts: `audio_master.py` checks the voice against the raw mics, and `clips.py` checks sync per clip.
- **Use helper agents on cheaper models** for reading-heavy side tasks. Sonnet 5.5 cost about 4% of the pilot.
