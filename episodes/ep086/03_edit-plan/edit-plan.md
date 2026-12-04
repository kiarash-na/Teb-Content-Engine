---
episode: ep086
status: draft  # written 2026-11-17 from the full transcript; Kiarash reviews later (he asked us to keep building)
---

# ep086 edit plan - The Real Price of AI

The paper edit: what goes in, what comes out, and what gets reused for promos. Every row names its in and out points by **quoting the words**, and `~at` is the approximate recorder time [mm:ss]. `_tools/resolve_plan.py` snaps each quote to exact word times and writes `edl.json`. To change the edit, edit the quotes and rerun the script. Times here are recorder time, as in `02_transcribe/transcript.md`.

## Shape of the episode (about 50 min)
1. **Cold open** (about 35 s): three soundbites, hard-cut, no music. Then
2. **Intro** (6 s): SOURWAH bed in, animated title card "The Real Price of AI" and the TEB logo. The bed ducks under the first words.
3. **Main conversation**: from Daniel's "Welcome to a new episode" to "Bye.", minus the cuts below. Pauses over 1.5 s are shortened to 0.6 s, and each pause cut is hidden by a framing change (wide ↔ speaker punch-in).
4. **Outro** (about 12 s): end card on the SOURWAH tail.

TEB publishes full conversations, so the cut is light: the main content stays intact.

## Main conversation
| id | from | to | ~at | note |
|---|---|---|---|---|
| main | Welcome to a new episode here | Ciao, ciao. Bye. | 00:16 | the pre-roll before this is a mic check that says Kiarash's full surname: never use it |

## Cuts inside the main conversation
| id | from | to | ~at | why |
|---|---|---|---|---|
| cut-sandbox | Like this sandbox is the concept or not? | but I like it. | 19:25 | side question that doesn't land; "…test it with Anthropic, OpenAI." flows straight into "And you mentioned that you are coming also from the tech part" |

## Cold open
| id | from | to | ~at | why |
|---|---|---|---|---|
| cold-1 | I estimate that the $20 subscription | 480 is covered by the investor. | 11:02 | the episode's thesis in one number |
| cold-2 | Team of roughly 12 people. | 12 people replaced for one agent. | 05:38 | the human stakes |
| cold-3 | you cannot say today it costs 20 bucks | and tomorrow is 40. | 12:48 | the twist: prices can't jump, so who pays? |

## Chapters
Used for YouTube and Spotify descriptions, the TEB page timeline, and the long-form chapter cards. The script shifts them to output time.
| id | from | to | ~at | title | one line |
|---|---|---|---|---|---|
| ch01 | Welcome to a new episode here | Welcome to a new episode here | 00:16 | The $20 question | Gmail's free gigabyte, billion-dollar losses, and who pays when the subsidy ends |
| ch02 | First of all, thank you for inviting. | First of all, thank you for inviting. | 02:37 | From 12 people to one | How Kiarash rebuilt a 12-person venture around AI agents, and why he works with SMEs |
| ch03 | Soon during this research and test phase | Soon during this research and test phase | 07:57 | The bill behind the chat | Why AI is expensive to serve, and Moonshot's waitlist when demand outran compute |
| ch04 | I estimate that the $20 subscription | I estimate that the $20 subscription | 11:02 | $20 in, $500 out | Kiarash's estimate of the real cost per subscription, and why prices can't jump overnight |
| ch05 | Because when something is free, you are the product. | Because when something is free, you are the product. | 14:53 | Free tiers and lock-in | What the free tier is for, and how to keep your data portable |
| ch06 | So physically, what happened since you click enter | So physically, what happened since you click enter | 19:45 | What happens when you press Enter | A plain-language tour of inference, probabilities and guardrails |
| ch07 | because it's interesting how the US or China | because it's interesting how the US or China | 22:03 | Regulate first or later? | US and China vs Europe, and why big AI asks for regulation |
| ch08 | And so in terms of this myth, how much does it cost one query? | And so in terms of this myth, how much does it cost one query? | 26:26 | The cost of one query | 0.3 Wh, prompting habits, and whether "please" costs money |
| ch09 | So the chain of investment is always starting | So the chain of investment is always starting | 32:49 | Who funds the losses | The investment chain from chips to model labs |
| ch10 | So yeah, going to the Japan example that you mentioned | So yeah, going to the Japan example that you mentioned | 33:52 | 1,000 TWh and smaller models | Why the future is small, specialised models on local hardware |
| ch11 | Okay, I'm in the side of the electrical grid. | Okay, I'm in the side of the electrical grid. | 37:03 | AI and the grid | Distributed compute, idle weekends and flexible demand |
| ch12 | Now we got to the last part of the interview | Now we got to the last part of the interview | 41:12 | Quick-fire: the real numbers | Real cost per plan, the most overhyped claim, one number and one date |
| ch13 | Okay, and if you would give an advice | Okay, and if you would give an advice | 48:01 | Advice: train your people | Why training, not tools, is the bottleneck |

## Highlights for reels and Shorts
`R1` is the reel we deliver now; the others are queued for later.
| id | from | to | ~at | hook on screen |
|---|---|---|---|---|
| R1 | I did a little bit of my own math. | it's couple of thousand easily. | 10:58 | What does your $20 AI plan really cost? |
| R2 | So my own example is I could optimize | A lot of the finances can be automated with AI very reliably. | 05:25 | 12 people → 1.5. Here's how. |
| R3 | there was this discussion of every time saying thank you | They don't have feelings. | 27:40 | Does saying "thank you" to AI cost money? |
| R4 | So we have for the ChatGPT Plus model, 20 bucks. | And it apparently costs 2000 bucks | 41:26 | What your AI plan really costs |
| R5 | my advice would be the bottleneck at the moment is training. | these two are my advice to any company | 48:16 | AI will replace jobs. Here's the fix. |

## Trailer soundbites
The trailer is mostly kinetic type on the Ikoliks beat map (`_shared/music/music.md`: cut 5.5-40.3 s, drop at 11.0 s). These are the short voice hits it cuts in, with the music ducked under each one.
| id | from | to | ~at | role |
|---|---|---|---|---|
| T1 | the $20 subscription is more or less $500 for the company | at the moment. | 11:05 | lands on the drop: the reveal |
| T2 | 480 is covered by the investor. | 480 is covered by the investor. | 11:15 | answers "who pays the rest?" |
| T3 | Team of roughly 12 people. | I reduced it to one and a half, | 05:38 | stakes |
| T4 | you cannot say today it costs 20 bucks | and tomorrow is 40. | 12:48 | tension before the end card |
| T5 | no please, no thank you, | no please, no thank you, | 27:52 | light moment |
| T6 | How much is the real cost of AI? | How much is the real cost of AI? | 00:49 | Daniel opens: the host asks the question over the build |
| T7 | Who pays the bill? | the storage? | 01:30 | Daniel asks who pays; T2 answers |

**Trailer script** (v2, 2026-11-17: Daniel added after review, 44 s). Timed to the beat in `06_promos/trailer.script.json`:
1. Build (3 bars): Daniel asks (T6) under "*The real cost?*" → "You pay **$20** a month. The company *pays…*"
2. **Drop** → T1 under a huge gold **$500** ("his estimate for a $20 plan", F6).
3. Daniel: "Who pays the bill?" (T7) under "**$480?**" → T2 under "*Investors.*"
4. Number roll "Why AI burns cash": OpenAI −$5 B · Anthropic $7.3 B compute · **945 TWh** by 2030 (IEA).
5. T3 under "**12 → 1.5**"
6. "*Metered* like electricity?" → T4
7. End card on the drop: **The *real* price of AI** · Daniel Schaub × Kiarash N.A. · The Energy Bridge · Full episode on YouTube & Spotify.

## Title options (series pattern)
1. **Your ChatGPT Subscription Doesn't Cost $20: Data Centers & the Grid | Kiarash N.A., 1slash | S2E17** (recommended: matches Kiarash's article)
2. The Real Price of AI: Subsidies, Tokens & 1,000 TWh | Kiarash N.A., 1slash | S2E17
3. Who Pays for Your $20 AI? Investors, Compute & Europe's Grid | Kiarash N.A., 1slash | S2E17

## Flags (Kiarash decides; defaults are what we build)
| # | ~at | what | default |
|---|---|---|---|
| F1 | 25:20 | names "Iranians and Yemeni terrorists" in the misuse anecdote: sensitive, and unverified against the cited report | **keep** in the long-form (the guest's own words); never in promos |
| F2 | 26:35 | "0.3 Wh … similar to one hour of TV": that's off by a lot | add a small info card: "For scale: one simple chatbot answer ≈ 0.3 Wh ≈ an LED bulb for ~2 min (Epoch AI)" |
| F3 | 13:08-13:20 | the numbers are hard to hear ("two, three thousand"?) | captions as heard; not used in promos |
| F4 | 41:55 | "easy user" is probably "average user" | caption as "average user" only after an ear check |
| F5 | 01:44 | OpenAI revenue said as 3.5 B (source: 3.7 B) | leave; no on-screen number for it |
| F6 | 11:02 + 41:26 | "$20 subscription is more or less $500" is Kiarash's first estimate; in the quick-fire he revises it ("a bit lower… more research-based": Plus ≈ $52 average, $150-175 heavy), matching his article (~$52 / up to ~$175) | his spoken words stay (cold open, trailer T1, reel R1); **our own on-screen text never asserts $500**: trailer subline "his estimate for a $20 plan", reel hook "What does your $20 AI plan really cost?". Alternative if he prefers: a second reel from R4 (the research-based numbers) |
