#!/usr/bin/env python3
"""Export a cover still for every promo in 06_promos/final (Instagram/LinkedIn let you upload one).

    python _tools/covers.py episodes/epNNN

Trailers: the frame 0.6 s after the first gold headline lands (the reveal, e.g. "$500").
Reels: frame 0 (the hook is already complete on the first frame).
Writes <name>_cover.jpg next to each video, at the video's own size.
"""
import glob
import json
import os
import subprocess
import sys


def main():
    E = sys.argv[1].rstrip("/")
    P = os.path.join(E, "06_promos")
    for v in sorted(glob.glob(os.path.join(P, "final", "*.mp4"))):
        name = os.path.basename(v)[:-4]
        t = 0.0
        if "_trailer_" in name:
            fmt = next(f for f in ("9x16", "4x5", "16x9") if f"_{f}_" in name)
            p = json.load(open(os.path.join(P, f"trailer-{fmt}.props.json")))
            b = next(s["headline"]["b"] for s in p["scenes"] if s.get("headline", {}).get("style") == "gold")
            tb, i = p["beats"], int(b)
            t = tb[i] + (b - i) * (tb[i + 1] - tb[i]) + 0.6
        out = os.path.join(P, "final", f"{name.replace('_youtube', '').replace('_instagram-reels', '').replace('_instagram', '').replace('_linkedin', '')}_cover.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-q:v", "2", out], check=True)
        print(f"{os.path.basename(out)}  ({t:.2f} s)")


if __name__ == "__main__":
    main()
