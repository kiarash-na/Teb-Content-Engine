#!/usr/bin/env python3
"""Turn an edit plan (markdown tables with quoted in/out words) into an exact EDL.

    python _tools/resolve_plan.py --plan edit-plan.md --transcript transcript.json --out edl.json
        [--intro-s 6] [--outro-s 12] [--pause-max 1.5] [--pause-keep 0.6]

Every table row with `from`, `to` and `~at` columns is resolved: the `from` quote is matched in
the transcript within +-120 s of ~at (tolerating up to 2 interleaved words from crosstalk), and
the row gets t0 = start of the first matched word, and t1 = end of the first match of the `to`
quote after that.
Sections are keyed by their table's first column id prefix: main, cut-*, cold-*, ch*, R*, T*.

The long-form timeline = cold open + intro + main minus cuts, with pauses over --pause-max
shortened to --pause-keep. Each segment maps recorder time to output time, so chapters
come out in output time. A row that does not resolve is a fail (listed in the output).
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402


def norm(w):
    return re.sub(r"[^a-z0-9$%]", "", w.lower())


def tokens(text):
    return [t for t in (norm(x) for x in text.split()) if t]


def parse_tables(md):
    rows = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-| :]+\|$", lines[i + 1].strip()):
            hdr = [h.strip().lower() for h in lines[i].strip().strip("|").split("|")]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if len(cells) == len(hdr):
                    rows.append(dict(zip(hdr, cells)))
                i += 1
        else:
            i += 1
    return [r for r in rows if "from" in r and "to" in r and "~at" in r]


def find(words, toks_all, phrase, around, after=None):
    """Best match of phrase: nearest to `around` (within 120 s), or with after= the first match after it."""
    p = tokens(phrase)
    best = None
    for i, t in enumerate(toks_all):
        w = words[i]
        if t != p[0]:
            continue
        if after is None and abs(w["t"] - around) > 120:
            continue
        if after is not None and w["t"] < after:
            continue
        k, j, skips, idx = 1, i + 1, 0, [i]
        while k < len(p) and j < len(toks_all) and skips <= 2:
            if toks_all[j] == p[k]:
                idx.append(j)
                k += 1
            else:
                skips += 1
            j += 1
        if k == len(p):
            cand = ((w["t"] - after) if after is not None else abs(w["t"] - around), idx)
            if best is None or cand[0] < best[0]:
                best = cand
    if best is None:
        return None
    idx = best[1]
    return words[idx[0]]["t"], words[idx[-1]]["end"]


def mmss_to_s(x):
    parts = [float(p) for p in x.split(":")]
    return parts[0] * 60 + parts[1] if len(parts) == 2 else parts[0] * 3600 + parts[1] * 60 + parts[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--intro-s", type=float, default=6.0)
    ap.add_argument("--outro-s", type=float, default=12.0)
    ap.add_argument("--pause-max", type=float, default=1.5)
    ap.add_argument("--pause-keep", type=float, default=0.6)
    args = ap.parse_args()

    tr = tebkit.read_json(args.transcript)
    words = sorted(tr["words"], key=lambda w: w["t"])
    toks_all = [norm(w["word"]) for w in words]
    rows = parse_tables(open(args.plan, encoding="utf-8").read())
    resolved, failures = {}, []
    for r in rows:
        rid = r.get("id") or r[next(iter(r))]
        around = mmss_to_s(r["~at"])
        a = find(words, toks_all, r["from"], around)
        if a is None:
            failures.append(f"{rid}: from '{r['from']}' not found near {r['~at']}")
            continue
        b = find(words, toks_all, r["to"], around, after=a[0])
        if b is None:
            failures.append(f"{rid}: to '{r['to']}' not found after {r['~at']}")
            continue
        item = {k: v for k, v in r.items() if k not in ("from", "to", "~at")}
        item.update({"id": rid, "t0": round(a[0], 3), "t1": round(b[1], 3), "dur": round(b[1] - a[0], 2),
                     "text": " ".join(w["word"] for w in words if a[0] <= w["t"] and w["end"] <= b[1] + 0.01)})
        resolved[rid] = item

    main_ = resolved["main"]
    cuts = sorted([v for k, v in resolved.items() if k.startswith("cut")], key=lambda c: c["t0"])
    # main minus cuts
    segs, cur = [], main_["t0"]
    for c in cuts:
        segs.append([cur, c["t0"] - 0.05])
        cur = c["t1"] + 0.05
    segs.append([cur, main_["t1"] + 0.4])
    # shorten long pauses (between any words, any speaker)
    trimmed, pauses = [], []
    for s0, s1 in segs:
        inside = [w for w in words if s0 <= w["t"] < s1]
        piece_start = s0
        for x, y in zip(inside, inside[1:]):
            gap = y["t"] - max(x["end"], max(w["end"] for w in inside if w["t"] <= x["t"]))
            if gap > args.pause_max:
                cut_from = max(w["end"] for w in inside if w["t"] <= x["t"]) + args.pause_keep / 2
                cut_to = y["t"] - args.pause_keep / 2
                trimmed.append([piece_start, cut_from])
                pauses.append({"at": round(cut_from, 2), "removed_s": round(cut_to - cut_from, 2)})
                piece_start = cut_to
        trimmed.append([piece_start, s1])

    cold = [resolved[k] for k in sorted(resolved) if k.startswith("cold")]
    cold.sort(key=lambda c: int(re.sub(r"\D", "", c["id"]) or 0))
    out_t = sum(c["dur"] + 0.3 for c in cold) + args.intro_s
    timeline = []
    for s0, s1 in trimmed:
        timeline.append({"src_t0": round(s0, 3), "src_t1": round(s1, 3), "out_t0": round(out_t, 3)})
        out_t += s1 - s0
    total = out_t + args.outro_s

    def to_out(t):
        for seg in timeline:
            if seg["src_t0"] <= t <= seg["src_t1"]:
                return round(seg["out_t0"] + t - seg["src_t0"], 2)
        return None

    chapters = []
    for k in sorted(k for k in resolved if re.match(r"ch\d", k)):
        c = resolved[k]
        o = to_out(c["t0"])
        chapters.append({"id": k, "title": c.get("title"), "line": c.get("one line"), "src_t": c["t0"],
                         "out_t": 0.0 if k == "ch01" else o})
    edl = {
        "episode_timeline": "cold open -> intro -> main segments -> outro; src times are recorder seconds",
        "cold_open": [{"id": c["id"], "src_t0": c["t0"], "src_t1": c["t1"], "text": c["text"]} for c in cold],
        "intro_s": args.intro_s, "outro_s": args.outro_s,
        "segments": timeline, "pauses_shortened": pauses, "cuts": cuts,
        "chapters": chapters,
        "highlights": [resolved[k] for k in sorted(resolved) if re.match(r"R\d", k)],
        "trailer_bites": [resolved[k] for k in sorted(resolved) if re.match(r"T\d", k)],
        "total_s": round(total, 2), "failures": failures,
    }
    tebkit.write_json(args.out, edl)
    removed = sum(p["removed_s"] for p in pauses)
    print(("pass" if not failures else "fail: " + "; ".join(failures)) +
          f" | {len(resolved)} rows | {len(timeline)} segments | {len(pauses)} pauses shortened ({removed:.0f} s) | "
          f"total {tebkit.mmss(total)}")


if __name__ == "__main__":
    main()
