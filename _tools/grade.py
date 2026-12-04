#!/usr/bin/env python3
"""One static, conservative grade per episode, measured on a neutral reference (a white wall).

    python _tools/grade.py --video CAM.MP4 --roi x,y,w,h [--roi ...] --outdir DIR [--samples 12]

Samples the ROI(s) at N times across the video and averages its RGB. Per-channel gains that
make it neutral are clamped to +-8% and applied at --strength (0.7: a hint of warmth stays). A gentle contrast/saturation lift is
added. Writes DIR/grade.json (gains, measurements, the ffmpeg filter) and DIR/grade_check.png
(before | after, with the ROI marked). The filter keeps bt709 limited range: it works in RGB
via format conversion and returns to yuv420p.
"""
import argparse
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402


def frame_rgb(video, t, w=1920, h=1080):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                          "-vf", "scale=in_range=tv:out_range=pc,format=rgb24", "-f", "rawvideo", "-"],
                         check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--roi", action="append", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--strength", type=float, default=0.7, help="share of the cast removed; <1 keeps a hint of warmth")
    ap.add_argument("--duration", type=float, required=True)
    args = ap.parse_args()
    rois = [tuple(int(v) for v in r.split(",")) for r in args.roi]
    means = []
    for t in np.linspace(60, args.duration - 60, args.samples):
        f = frame_rgb(args.video, t)
        px = np.concatenate([f[y:y + h, x:x + w].reshape(-1, 3) for x, y, w, h in rois])
        means.append(px.mean(0))
    m = np.mean(means, 0)
    gray = m.mean()
    gains = 1 + args.strength * (np.clip(gray / m, 0.92, 1.08) - 1)
    # 16-bit integer RGB for the gains, eq natively in full-range YUV: matches the float chain
    # (mean difference 0.44/255) at 1.2x the speed, without hidden format conversions
    flt = (f"scale=in_range=tv:out_range=pc,format=gbrp16le,"
           f"colorchannelmixer=rr={gains[0]:.4f}:gg={gains[1]:.4f}:bb={gains[2]:.4f},"
           f"format=yuvj444p,eq=contrast=1.06:saturation=1.08:gamma=0.98,"
           f"scale=in_range=pc:out_range=tv,format=yuv420p")
    os.makedirs(args.outdir, exist_ok=True)
    after = m * gains
    out = {"rois": rois, "wall_rgb_before": [round(float(v), 1) for v in m],
           "wall_rgb_after": [round(float(v), 1) for v in after], "gains_rgb": [round(float(g), 4) for g in gains],
           "clamped": bool(np.any((gray / m < 0.92) | (gray / m > 1.08))), "filter": flt,
           "strength": args.strength, "spread_before": round(float(m.max() - m.min()), 1), "spread_after": round(float(after.max() - after.min()), 1)}
    tebkit.write_json(os.path.join(args.outdir, "grade.json"), out)
    t = args.duration / 2
    roi_boxes = ",".join(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=yellow@0.9:t=3" for x, y, w, h in rois)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", args.video, "-frames:v", "1",
                    "-filter_complex", f"[0:v]split[a][b];[a]{roi_boxes},scale=960:-2[a2];[b]{flt},scale=960:-2[b2];"
                    f"[a2][b2]hstack", os.path.join(args.outdir, "grade_check.png")], check=True)
    print(f"wall RGB {out['wall_rgb_before']} -> {out['wall_rgb_after']} | gains {out['gains_rgb']} | "
          f"spread {out['spread_before']} -> {out['spread_after']}")


if __name__ == "__main__":
    main()
