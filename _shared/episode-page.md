---
type: reference
status: draft  # read from the S2E16 page on 2026-11-17; who produces this content is still to confirm with TEB
---

# Episode page - what TEB publishes on the site for every episode

Example: [S2E16, Peter Ott, Danfoss](https://www.theenergybridge.eu/media/92zrP8PyqzQ). The page lives at `/media/<YouTube-ID>`. It looks generated from the YouTube transcript (its transcript is YouTube-style 2-3 s cues with `>>` speaker marks). So a clean transcript and an accurate SRT from us directly improve this page. TEB probably builds it from YouTube. **Decision (2026-11-17): we offer the data anyway**, since we produce it for our own work.

| Block | Content | Example size |
|---|---|---|
| Title | `Topic Hook: Keywords | Guest, Org | S2E##` | 1 line |
| Byline | `with Guest · Org · 50 m` | 1 line |
| TL;DR | the core answer in 2-3 sentences | ~60 words |
| Synopsis | what the conversation covers, with one quote | ~120 words |
| Key metrics by the numbers | figure, plus what it is, plus the timestamp where it's said | 6 |
| Topics | lowercase tags | 8 |
| Stats | duration, word count, number of questions | 3 |
| Timeline | chapter timestamp, title, and a one-line description | 10 |
| Key insights | numbered takeaway as a headline sentence plus a paragraph | 5 |
| Pull quotes | quote, speaker, timestamp | 6 |
| Transcript | timestamped cues, clickable | full |

Our engine produces every block as data in `07_package`, so they're ready whichever way TEB publishes. The timeline doubles as the YouTube/Spotify chapters. The metrics and quotes double as material for reels and the trailer.
