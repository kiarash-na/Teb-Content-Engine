#!/usr/bin/env python3
"""Measure screen flicker on a rendered long-form: the 05_video check after _tools/deflicker.py.

    _tools/py _tools/flicker_check.py --video OUT.mp4 --timeline timeline.json --roi X Y W H \
        [--compare OLD.mp4 --compare-timeline old_timeline.json] [--shots 6] [--seconds 10] [--json OUT.json]

Picks --shots wide shots (the camera's full frame, so the ROI needs no mapping) of at least --seconds,
spread over the episode, and measures the 10 Hz and 20 Hz amplitude of every pixel in the upper part
of the screen (the ROI's top 60 %, rarely covered by heads) over --seconds: the beat of a 60 Hz screen
against 50 fps. Prints median and 90th percentile per shot (8-bit levels). --compare measures the
same moments (same source time) in an older render, e.g. the version before the deflicker.
Pass: median <= 1 level on every shot.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
import torch


def amplitude(path, t0, n, roi, fps):
    x, y, w, h = roi
    h = int(h * 0.6) // 2 * 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t0:.4f}", "-i", path, "-frames:v", str(n),
                          "-vf", f"crop={w}:{h}:{x}:{y},format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    acc = {f: [torch.zeros(h, w, device=dev), torch.zeros(h, w, device=dev)] for f in (10, 20)}
    k = 0
    try:
        while k < n:
            b = p.stdout.read(w * h)
            if len(b) < w * h:
                break
            a = torch.from_numpy(np.frombuffer(b, np.uint8).reshape(h, w).astype(np.float32)).to(dev)
            for f in (10, 20):
                ph = 2 * np.pi * f * k / fps
                acc[f][0] += a * np.cos(ph)
                acc[f][1] += a * np.sin(ph)
            k += 1
    finally:
        p.kill()
        p.wait()
    amp = (sum(torch.sqrt(c ** 2 + s ** 2) for c, s in acc.values()) / max(k, 1) * 2).cpu().numpy()
    return round(float(np.median(amp)), 2), round(float(np.percentile(amp, 90)), 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--roi", type=int, nargs=4, required=True)
    ap.add_argument("--compare")
    ap.add_argument("--compare-timeline")
    ap.add_argument("--shots", type=int, default=6)
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--json")
    a = ap.parse_args()
    tl = json.load(open(a.timeline))
    fps = tl["fps"]
    n = int(a.seconds * fps)
    wide = [s for s in tl["shots"] if s["kind"] == "main" and s.get("shot") == "wide" and s["f1"] - s["f0"] >= n + fps]
    if not wide:
        sys.exit("no wide shot long enough")
    pick = [wide[int(i)] for i in np.linspace(0, len(wide) - 1, min(a.shots, len(wide)))]
    old = json.load(open(a.compare_timeline)) if a.compare_timeline else None
    rows = []
    for s in pick:
        t_new = s["f0"] / fps + 0.5
        r = {"src": round(s["src0"] + 0.5, 2), "at": round(t_new, 2), "after": amplitude(a.video, t_new, n, a.roi, fps)}
        if a.compare and old:
            o = next((x for x in old["shots"] if x.get("src0") == s["src0"] and x["kind"] == "main"), None)
            if o:
                r["before"] = amplitude(a.compare, o["f0"] / fps + 0.5, n, a.roi, fps)
        rows.append(r)
        print(f"  {r['at']:8.2f} s (raw {r['src']:7.2f} s): median/p90 {r['after']}" + (f"   before {r['before']}" if "before" in r else ""), flush=True)
    med_after = float(np.median([r["after"][0] for r in rows]))
    res = {"video": os.path.basename(a.video), "roi": a.roi, "seconds": a.seconds, "shots": rows, "median_after": round(med_after, 2),
           "verdict": "pass" if all(r["after"][0] <= 1.0 for r in rows) else "fail: screen still flickers"}
    if any("before" in r for r in rows):
        res["median_before"] = round(float(np.median([r["before"][0] for r in rows if "before" in r])), 2)
    print(res["verdict"], "|", json.dumps({k: res[k] for k in res if k.startswith("median")}))
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
