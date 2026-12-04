#!/usr/bin/env python3
"""Before/after stills: the raw camera frame against the finished episode at the same moment.

    python3 _tools/compare_stills.py episodes/epNNN

Writes 07_package/compare/<id>_before.jpg + <id>_after.jpg and compare.json (label, note, files).
Pairs: "colour" (the raw wide frame vs the same frame through the episode grade: same framing,
so only the colour differs) and one per framing used in the edit (raw wide vs the final frame).
Only single frames are read (fast seeks), never a whole file.
"""
import json
import os
import subprocess
import sys

LABEL = {"lean_kiarash": "Lean-in on the guest", "lean_daniel": "Lean-in on the host", "two": "Two-shot", "wide": "Wide"}


def grab(src, t, out, vf=None):
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1"]
    if vf:
        cmd += ["-vf", vf]
    subprocess.run(cmd + ["-q:v", "3", out], check=True)


def main():
    E = sys.argv[1].rstrip("/")
    ep = os.path.basename(E)
    O = os.path.join(E, "07_package", "compare")
    os.makedirs(O, exist_ok=True)
    tl = json.load(open(os.path.join(E, "05_video/timeline.json")))
    sync = json.load(open(os.path.join(E, "02_transcribe/sync.json")))
    grade = json.load(open(os.path.join(E, "05_video/grade.json")))
    cam = os.path.join(E, "raw", next(f for f in sorted(os.listdir(os.path.join(E, "raw"))) if f.lower().endswith(".mp4")))
    final = os.path.join(E, "05_video", f"{ep}_youtube.mp4")
    fps = tl["fps"]
    mains = [s for s in tl["shots"] if s["kind"] == "main" and s["f1"] - s["f0"] > 6 * fps]
    pairs = []
    # colour: a wide moment, raw vs graded (identical framing)
    w = mains[len(mains) // 3]
    tc = sync["a"] * (w["src0"] + 2.0) + sync["b"]
    grab(cam, tc, os.path.join(O, "colour_before.jpg"))
    grab(cam, tc, os.path.join(O, "colour_after.jpg"), grade["filter"])
    pairs.append({"id": "colour", "label": "Colour", "note": f"White balance and contrast: the warm cast is mostly gone "
                  f"(white wall spread {grade['spread_before']:.1f} → {grade['spread_after']:.1f}), contrast +6%, saturation +8%."})
    # one pair per framing, from the middle of the edit
    for k in ("lean_kiarash", "lean_daniel", "two"):
        cand = [s for s in mains if s.get("shot") == k]
        if not cand:
            continue
        s = cand[len(cand) // 2]
        t_out = s["f0"] / fps + 2.0
        grab(cam, sync["a"] * (s["src0"] + 2.0) + sync["b"], os.path.join(O, f"{k}_before.jpg"))
        grab(final, t_out, os.path.join(O, f"{k}_after.jpg"))
        mm, ss = divmod(int(t_out), 60)
        pairs.append({"id": k, "label": LABEL.get(k, k), "note": f"Same moment ({mm:02d}:{ss:02d} in the episode): the one static "
                      f"camera angle, reframed and graded in the edit."})
    for p in pairs:
        p["before"], p["after"] = f"{p['id']}_before.jpg", f"{p['id']}_after.jpg"
    json.dump(pairs, open(os.path.join(O, "compare.json"), "w"), indent=1)
    print(f"{len(pairs)} pairs -> {O}")


if __name__ == "__main__":
    main()
