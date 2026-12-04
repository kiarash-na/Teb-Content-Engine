#!/usr/bin/env python3
"""Captions (SRT and WebVTT) on the edited episode's timeline, from the word-timed transcript.

    python _tools/captions.py --edl edl.json --transcript transcript.json --out DIR/epNNN \
        [--max-chars 42] [--max-lines 2] [--max-dur 6] [--min-dur 1.0]

Words are mapped from recorder time to episode time through the same assembly as the audio
(tebkit.assembly), so cues stay in sync with both the YouTube video and the Spotify file.
Words that were cut are dropped. A new cue starts at an edit point, a speaker change, a pause over 0.7 s, or
when the cue is full (2 lines of <= 42 characters, <= 6 s); sentence ends are preferred breaks.
Fillers ("uh", "um") are left out. Writes OUT.srt and OUT.vtt; prints cue stats.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

FILLER = {"uh", "um", "uh-huh", "mm", "mhm", "hmm", "ah"}


def ts(t, sep=","):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}"


def wrap(words, max_chars):
    text = " ".join(words)
    if len(text) <= max_chars:
        return [text]
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) <= max_chars and len(b) <= max_chars:
            score = abs(len(a) - len(b))
            if best is None or score < best[0]:
                best = (score, [a, b])
    return best[1] if best else [text]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edl", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-chars", type=int, default=42)
    ap.add_argument("--max-lines", type=int, default=2)
    ap.add_argument("--max-dur", type=float, default=6.0)
    ap.add_argument("--min-dur", type=float, default=1.0)
    a = ap.parse_args()
    asm = tebkit.assembly(tebkit.read_json(a.edl))
    words = sorted(tebkit.read_json(a.transcript)["words"], key=lambda w: w["t"])
    mapped = []
    for p in asm["pieces"]:
        if p["src_t0"] is None:
            continue
        for w in words:
            if p["src_t0"] <= w["t"] and w["end"] <= p["src_t1"] + 0.02:
                if re.sub(r"[^\w-]", "", w["word"].lower()) in FILLER:
                    continue
                t0 = p["out_t0"] + (w["t"] - p["src_t0"])
                mapped.append({"w": w["word"], "t0": t0, "t1": p["out_t0"] + (min(w["end"], p["src_t1"]) - p["src_t0"]),
                               "spk": w["speaker"], "piece": id(p)})
    # a listener's short echo inside the other speaker's sentence does not split a cue
    for i, m in enumerate(mapped):
        j = i
        while j + 1 < len(mapped) and mapped[j + 1]["spk"] == m["spk"]:
            j += 1
        run = mapped[i:j + 1]
        m["echo"] = (0 < i and j + 1 < len(mapped) and mapped[i - 1]["spk"] == mapped[j + 1]["spk"] != m["spk"]
                     and len(run) <= 2 and run[-1]["t1"] - run[0]["t0"] < 0.6)

    def fits(ws):
        text = " ".join(ws)
        return len(text) <= a.max_chars or (a.max_lines >= 2 and len(wrap(ws, a.max_chars)) == 2
                                             and all(len(x) <= a.max_chars for x in wrap(ws, a.max_chars)))

    cues, cur = [], []
    for m in mapped:
        if cur:
            prev = cur[-1]
            spk_change = m["spk"] != prev["spk"] and not m["echo"] and not prev.get("echo")
            if spk_change or m["piece"] != prev["piece"] or m["t0"] - prev["t1"] > 0.7 or m["t1"] - cur[0]["t0"] > a.max_dur:
                cues.append(cur)
                cur = []
            elif not fits([x["w"] for x in cur + [m]]):
                # break at the last clause end in the second half of the cue, else here
                k = max((i for i, x in enumerate(cur) if re.search(r"[.,?!;:]$", x["w"]) and i >= len(cur) // 2), default=None)
                if k is not None and k < len(cur) - 1:
                    cues.append(cur[:k + 1])
                    cur = cur[k + 1:]
                else:
                    cues.append(cur)
                    cur = []
            elif re.search(r"[.?!]$", prev["w"]) and len(" ".join(x["w"] for x in cur)) > a.max_chars * 0.9:
                cues.append(cur)
                cur = []
        cur.append(m)
    if cur:
        cues.append(cur)
    srt, vtt = [], ["WEBVTT", ""]
    for i, c in enumerate(cues):
        t0 = c[0]["t0"]
        t1 = max(c[-1]["t1"], t0 + a.min_dur)
        if i + 1 < len(cues):
            t1 = min(t1, cues[i + 1][0]["t0"] - 0.04)
        lines = wrap([x["w"] for x in c], a.max_chars)
        srt += [str(i + 1), f"{ts(t0)} --> {ts(t1)}", *lines, ""]
        vtt += [f"{ts(t0, '.')} --> {ts(t1, '.')}", *lines, ""]
    open(a.out + ".srt", "w", encoding="utf-8").write("\n".join(srt))
    open(a.out + ".vtt", "w", encoding="utf-8").write("\n".join(vtt))
    longest = max(len(ln) for c in cues for ln in wrap([x["w"] for x in c], a.max_chars))
    print(f"{len(cues)} cues, {len(mapped)} words, longest line {longest} chars, "
          f"last cue ends {ts(cues[-1][-1]['t1'])} (episode {ts(asm['marks']['total'])})")


if __name__ == "__main__":
    main()
