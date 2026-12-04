#!/usr/bin/env python3
"""Plan the long-form picture: which shot is on screen at every frame, plus every graphic.

    python _tools/longform_plan.py --edl edl.json --transcript transcript.json --framing framing.json \
        --overlays overlays.json --people _shared/people --out timeline.json [--fps 50]

The timeline follows the 04_audio assembly exactly (tebkit.assembly), so picture and sound match
to the frame. Shot rules for the main part (one static camera, so variety comes from crops):
  - every edit joint changes the shot, which hides the jump of a cut or a shortened pause;
  - a new speaker turn of >= --turn seconds leans the frame toward that speaker (if the
    current shot is >= --min-shot old);
  - no shot stays longer than --max-shot seconds: it changes at the next gap between words.
Cold-open clips lean toward their main speaker and dip to dark between clips. Graphics: intro
and outro cards, a lower third for each speaker at their first long turn and again halfway,
a chapter tag at each chapter after the first, and the info cards in overlays.json.
Also writes the YouTube chapter list (first at 00:00).
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402
from reel_props import people as read_people  # noqa: E402


def stamp(t):
    t = int(round(t))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def main():
    ap = argparse.ArgumentParser()
    for k in ("edl", "transcript", "framing", "overlays", "people", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--fps", type=int, default=50)
    ap.add_argument("--turn", type=float, default=4.0)
    ap.add_argument("--min-shot", type=float, default=4.0)
    ap.add_argument("--max-shot", type=float, default=22.0)
    ap.add_argument("--title", default="The *real* price of AI")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    fps = a.fps
    edl = tebkit.read_json(a.edl)
    fr = tebkit.read_json(a.framing)
    ov = tebkit.read_json(a.overlays)
    ppl = read_people(a.people)
    asm = tebkit.assembly(edl)
    words = sorted(tebkit.read_json(a.transcript)["words"], key=lambda w: w["t"])

    # speaker turns (recorder time) and gaps between words for clean change points
    turns = []
    for w in words:
        if turns and turns[-1]["speaker"] == w["speaker"] and w["t"] - turns[-1]["end"] < 1.0:
            turns[-1]["end"] = w["end"]
        else:
            turns.append({"speaker": w["speaker"], "start": w["t"], "end": w["end"]})
    long_turns = [t for t in turns if t["end"] - t["start"] >= a.turn]

    def speaker_at(src):
        best = min(turns, key=lambda t: 0 if t["start"] <= src <= t["end"] else min(abs(src - t["start"]), abs(src - t["end"])))
        return best["speaker"]

    def word_gap_after(src, until):
        for i in range(len(words) - 1):
            if words[i]["end"] >= src and words[i + 1]["t"] <= until and words[i + 1]["t"] - words[i]["end"] >= 0.2:
                return (words[i]["end"] + words[i + 1]["t"]) / 2
        return None

    def lean(spk):
        return f"lean_{spk}" if f"lean_{spk}" in fr["shots"] else "two"

    toggle = {"n": 0}

    def next_shot(cur, spk):
        """At a joint: lean to the speaker, or if already there, pull out (alternating wide / two)."""
        if cur != lean(spk):
            return lean(spk)
        toggle["n"] += 1
        return "wide" if toggle["n"] % 2 else "two"

    shots = []          # {f0, f1, kind, shot, src0 (recorder time at f0)}
    pieces = asm["pieces"]
    for k, p in enumerate(pieces):
        f0 = round(p["cut_t"] * fps)
        f1 = round(pieces[k + 1]["cut_t"] * fps) if k + 1 < len(pieces) else round(asm["marks"]["total"] * fps)
        if f1 <= f0:
            continue
        src_at = (lambda f, p=p: p["src_t0"] + (f / fps - p["out_t0"])) if p["src_t0"] is not None else None
        if p["kind"] in ("gap", "intro", "outro"):
            shots.append({"f0": f0, "f1": f1, "kind": p["kind"]})
            continue
        if p["kind"] == "cold":
            spk = max({t["speaker"] for t in turns}, key=lambda s: sum(
                max(0, min(t["end"], p["src_t1"]) - max(t["start"], p["src_t0"])) for t in turns if t["speaker"] == s))
            shots.append({"f0": f0, "f1": f1, "kind": "cold", "shot": lean(spk), "src0": src_at(f0)})
            continue
        # main piece: a joint at its start, then turn changes and the max-shot rule inside
        prev = shots[-1]["shot"] if shots and shots[-1].get("shot") else "wide"
        cur = next_shot(prev, speaker_at(src_at(f0) + 0.5)) if shots and shots[-1]["kind"] == "main" else "wide"
        start = f0
        changes = []
        t_src0, t_src1 = src_at(f0), src_at(f1)
        last_change = t_src0
        for tr in long_turns:
            if not (t_src0 + a.min_shot <= tr["start"] - 0.15 <= t_src1 - a.min_shot):
                continue
            # max-shot fills before this turn
            while tr["start"] - last_change > a.max_shot:
                g = word_gap_after(last_change + a.max_shot * 0.7, last_change + a.max_shot)
                if g is None or g - last_change < a.min_shot:
                    break
                changes.append((g, None))
                last_change = g
            if tr["start"] - 0.15 - last_change >= a.min_shot:
                changes.append((tr["start"] - 0.15, tr["speaker"]))
                last_change = tr["start"] - 0.15
        while t_src1 - last_change > a.max_shot + a.min_shot:
            g = word_gap_after(last_change + a.max_shot * 0.7, last_change + a.max_shot)
            if g is None or t_src1 - g < a.min_shot:
                break
            changes.append((g, None))
            last_change = g
        for t_change, spk in changes:
            fc = f0 + round((t_change - t_src0) * fps)
            shots.append({"f0": start, "f1": fc, "kind": "main", "shot": cur, "src0": src_at(start)})
            spk = spk or speaker_at(t_change + 0.5)
            cur = next_shot(cur, spk)
            start = fc
        shots.append({"f0": start, "f1": f1, "kind": "main", "shot": cur, "src0": src_at(start)})
    # merge neighbours with the same shot and contiguous source (no joint between them)
    merged = []
    for s in shots:
        m = merged[-1] if merged else None
        if m and m["kind"] == s["kind"] == "main" and m["shot"] == s["shot"] and \
                abs(m["src0"] + (s["f0"] - m["f0"]) / fps - s["src0"]) < 0.5 / fps:
            m["f1"] = s["f1"]
        else:
            merged.append(dict(s))
    for s in merged:
        if "src0" in s:
            s["src0"] = round(s["src0"], 4)

    # graphics
    overlays = []
    total_f = round(asm["marks"]["total"] * fps)
    main_s, main_e = asm["marks"]["main_start"], asm["marks"]["main_end"]
    speakers = sorted({t["speaker"] for t in turns})
    for spk in speakers:
        if spk not in ppl:
            sys.exit(f"no person card for {spk}")
    side = {s: ("left" if fr["heads"][s][0] < fr["camera"][0] / 2 else "right") for s in speakers}
    for spk in speakers:
        firsts = [t for t in long_turns if t["speaker"] == spk and tebkit.out_time(asm, t["start"]) is not None]
        if not firsts:
            continue
        t1 = tebkit.out_time(asm, firsts[0]["start"]) + 1.0
        half = next((tebkit.out_time(asm, t["start"]) for t in firsts
                     if tebkit.out_time(asm, t["start"]) > (main_s + main_e) / 2), None)
        for at in [t1] + ([half + 1.0] if half else []):
            overlays.append({"comp": "LowerThird", "f0": round(at * fps), "frames": 6 * fps,
                             "props": {"name": ppl[spk]["name"], "role": ppl[spk]["role"], "side": side[spk]}})
    chapters = []
    n_ch = len(edl["chapters"])
    for i, ch in enumerate(edl["chapters"]):
        t = 0.0 if i == 0 else tebkit.out_time(asm, ch["src_t"])
        chapters.append({"id": ch["id"], "t": round(t, 2), "stamp": stamp(t), "title": ch["title"]})
        if i > 0:
            overlays.append({"comp": "ChapterTag", "f0": round((t + 0.4) * fps), "frames": 5 * fps,
                             "props": {"index": i + 1, "count": n_ch, "title": ch["title"]}})
    for card in ov.get("info", []):
        t = tebkit.out_time(asm, card["at_src"])
        overlays.append({"comp": "InfoCard", "f0": round(t * fps), "frames": round(card["dur"] * fps),
                         "props": {k: card[k] for k in ("label", "text", "source")}})
    intro = next(s for s in merged if s["kind"] == "intro")
    outro = next(s for s in merged if s["kind"] == "outro")
    names = {s: ppl[s] for s in speakers}
    host = next((s for s in speakers if "host" in ppl[s]["role"].lower()), speakers[0])
    guest = next((s for s in speakers if s != host), host)
    title = re.findall(r"\*[^*]+\*|[^\s*]+", a.title)
    cards = {
        "intro": {"comp": "TitleCard", "frames": intro["f1"] - intro["f0"],
                  "props": {"title": title, "guest": names[guest], "host": names[host], "tag": a.tag}},
        "outro": {"comp": "EndScreen", "frames": outro["f1"] - outro["f0"],
                  "props": {"title": title, "tag": a.tag, "lines": ["Listen on Spotify", "theenergybridge.eu"]}},
    }
    out = {"fps": fps, "frames": total_f, "duration": round(total_f / fps, 3), "marks": asm["marks"],
           "shots": merged, "overlays": sorted(overlays, key=lambda o: o["f0"]), "cards": cards, "chapters": chapters}
    tebkit.write_json(a.out, out)
    lens = [(s["f1"] - s["f0"]) / fps for s in merged if s["kind"] == "main"]
    from collections import Counter
    print(f"{len(merged)} shots ({len(lens)} main: median {sorted(lens)[len(lens) // 2]:.1f} s, "
          f"min {min(lens):.1f}, max {max(lens):.1f}), mix {dict(Counter(s.get('shot') for s in merged if s['kind'] == 'main'))}, "
          f"{len(overlays)} overlays, {len(chapters)} chapters, {out['duration']} s")


if __name__ == "__main__":
    main()
