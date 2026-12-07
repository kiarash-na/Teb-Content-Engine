#!/usr/bin/env python3
"""Remove screen flicker from a static camera file: a TV or monitor in shot that beats against the frame rate.

    _tools/py _tools/deflicker.py --video CAM.MP4 --roi X Y W H --out PATCH.mp4 \
        [--start S] [--frames N] [--period P] [--compare CMP.mp4]

Writes PATCH.mp4 (the ROI only, W x H, corrected, same frame timing as the camera: frame n at n/fps)
and PATCH.json (flicker measured before and after). longform_render.py --patch overlays it on every
camera frame before the crop, so every shot size gets it. --compare also writes a before|after clip.

Why: a 60 Hz screen filmed at 50 fps shows a dark band rolling down the screen that repeats every
5 frames (a 10 Hz beat). ep086: the band dims the screen by up to 11 %, the rest brightens by 5 %.
Bright lines flicker less than the dark background (the camera's highlight roll-off), so no single
gain per area fixes it; the method below needs no model of the flicker at all.

Method, per frame t, on the GPU (P = the beat period in frames, found from the data):
1. M_t = mean of the P frames centred on t. Over one whole period the flicker averages out exactly,
   for every pixel and brightness, as long as the pixel is static.
2. static test: M_t must match M_{t-P} or M_{t+P} (the neighbouring periods). A head moving in front
   of the screen breaks that, so it keeps its own pixels.
3. flicker test: the pixel must actually change over the period (std over the P frames well above
   sensor noise). Wall, bezel and still people don't, so they are untouched.
4. out = raw + weight x (M_t - raw), weight = static x flicker, both pooled and smoothed over a few px.
Pick the ROI as the screen's visible area plus a few px. --period 0 refuses to run on a screen that
doesn't flicker (autocorrelation < 0.5).
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

DEV = "cuda" if torch.cuda.is_available() else "cpu"


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,nb_frames",
                          "-of", "json", path], stdout=subprocess.PIPE, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    a, b = s["r_frame_rate"].split("/")
    return int(a) / int(b), int(s.get("nb_frames") or 0)


def frames(path, roi, start, n):
    """Yield (Y, U, V) uint8 planes of the ROI, yuv420p, frame by frame."""
    x, y, w, h = roi
    cmd = ["ffmpeg", "-v", "error", "-threads", "8"]
    if start:
        cmd += ["-ss", f"{start:.4f}"]
    cmd += ["-i", path]
    if n:
        cmd += ["-frames:v", str(n)]
    cmd += ["-an", "-vf", f"crop={w}:{h}:{x}:{y}", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=w * h * 3)
    size = w * h * 3 // 2
    try:
        while True:
            b = p.stdout.read(size)
            if len(b) < size:
                break
            a = np.frombuffer(b, np.uint8)
            yield a[: w * h].reshape(h, w), a[w * h: w * h * 5 // 4].reshape(h // 2, w // 2), a[w * h * 5 // 4:].reshape(h // 2, w // 2)
    finally:
        p.kill()
        p.wait()


def encoder(path, w, h, fps, crf):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-r", f"{fps:g}", "-i", "-",
           "-c:v", "libx264", "-preset", "fast", "-crf", str(crf), "-g", str(int(fps)), "-threads", "6", "-pix_fmt", "yuv420p",
           "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-video_track_timescale", str(int(fps * 1000)), path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def find_period(means, lo=2, hi=12):
    """Beat period in frames: the lag with the strongest autocorrelation of the screen's mean brightness."""
    m = np.asarray(means, float)
    m = m - np.convolve(m, np.ones(25) / 25, mode="same")          # drop slow changes
    m = m[12:-12]
    best = max(range(lo, hi + 1), key=lambda L: np.corrcoef(m[:-L], m[L:])[0, 1])
    return best, float(np.corrcoef(m[:-best], m[best:])[0, 1])


def pool(x, k):
    return F.avg_pool2d(x[None, None], k, stride=1, padding=k // 2, count_include_pad=False)[0, 0]


def flicker_std(m):
    """Flicker of a per-frame brightness series: std after removing changes slower than 0.5 s (8-bit levels)."""
    m = np.asarray(m, float)
    hp = m - np.convolve(m, np.ones(25) / 25, mode="same")
    return round(float(hp[12:-12].std()), 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--roi", type=int, nargs=4, required=True, metavar=("X", "Y", "W", "H"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--frames", type=int, default=0, help="0 = to the end")
    ap.add_argument("--period", type=int, default=0, help="beat period in frames; 0 = find it")
    ap.add_argument("--compare", help="also write a before|after clip of the ROI here")
    ap.add_argument("--crf", type=int, default=10)
    ap.add_argument("--static", type=float, nargs=2, default=[2.0, 4.0], help="|M_t - M_t±P| (8-bit): full weight below, none above")
    ap.add_argument("--flicker", type=float, nargs=2, default=[1.0, 2.0], help="std over the period: no weight below, full above")
    a = ap.parse_args()
    x, y, w, h = a.roi
    if any(v % 2 for v in a.roi):
        sys.exit("roi values must be even (yuv420p)")
    fps, total = probe(a.video)
    t0 = time.time()

    P = a.period
    band = slice(h // 20, h // 3)                     # upper part of the screen: rarely covered by heads
    if not P:
        top = [float(Y[band].mean()) for Y, _, _ in frames(a.video, a.roi, a.start + 1.0, 300)]
        P, corr = find_period(top)
        print(f"beat period: {P} frames (autocorrelation {corr:.2f})", flush=True)
        if corr < 0.5:
            sys.exit("no periodic flicker found on this screen (autocorrelation < 0.5): nothing to fix")
    half = P // 2

    enc = encoder(a.out, w, h, fps, a.crf)
    cmp_enc = encoder(a.compare, 2 * w, h, fps, 16) if a.compare else None
    buf, M = {}, {}                                    # frame planes, window means (float32 on the GPU)
    stats = {"before": [], "after": [], "weight": []}
    n_read = n_out = 0
    s1, s2 = a.static
    f1, f2 = a.flicker

    def mean_at(i, last):
        lo = max(0, min(i - half, last - P + 1))
        idx = range(lo, lo + P)
        M[i] = tuple(torch.stack([buf[j][p] for j in idx]).mean(0) for p in range(3))
        # flicker presence: std over the period, luma only
        return idx

    stdmap = {}

    def make(i, last):
        idx = mean_at(i, last)
        Ys = torch.stack([buf[j][0] for j in idx])
        stdmap[i] = pool(Ys.var(0), 3).sqrt()

    def emit(t, last):
        Yt, Ut, Vt = buf[t]
        Mt = M[t]
        diffs = [pool((Mt[0] - M[j][0]).abs(), 3) for j in (t - P, t + P) if 0 <= j <= last and j in M]
        d = torch.minimum(*diffs) if len(diffs) == 2 else diffs[0]
        w_static = ((s2 - d) / (s2 - s1)).clamp(0, 1)
        w_flick = ((stdmap[t] - f1) / (f2 - f1)).clamp(0, 1)
        wgt = pool(w_static * w_flick, 5)
        wc = F.avg_pool2d(wgt[None, None], 2)[0, 0]
        Yo = Yt + wgt * (Mt[0] - Yt)
        Uo = Ut + wc * (Mt[1] - Ut)
        Vo = Vt + wc * (Mt[2] - Vt)
        stats["before"].append(float(Yt[band].mean()))
        stats["after"].append(float(Yo[band].mean()))
        stats["weight"].append(float(wgt.mean()))
        enc.stdin.write(torch.cat([p.round().clamp(0, 255).to(torch.uint8).flatten() for p in (Yo, Uo, Vo)]).cpu().numpy().tobytes())
        if cmp_enc:
            sbs = [torch.cat([b, o], 1) for b, o in ((Yt, Yo), (Ut, Uo), (Vt, Vo))]
            cmp_enc.stdin.write(torch.cat([p.round().clamp(0, 255).to(torch.uint8).flatten() for p in sbs]).cpu().numpy().tobytes())

    def drop(below):
        for d in (buf, M, stdmap):
            for i in [i for i in d if i < below]:
                del d[i]

    BIG = 10 ** 12
    for Yp, Up, Vp in frames(a.video, a.roi, a.start, a.frames):
        buf[n_read] = tuple(torch.from_numpy(p.astype(np.float32)).to(DEV) for p in (Yp, Up, Vp))
        n_read += 1
        i = n_read - 1 - half                       # its centred window is complete now
        if i == half:                               # the first frames share the first full window
            for k in range(half):
                make(k, BIG)
        if i >= half:
            make(i, BIG)
        t = n_read - 1 - half - P                   # M_{t+P} exists now
        if t >= 0:
            emit(t, BIG)
            n_out += 1
            drop(t - P - half)
        if n_read % 5000 == 0:
            print(f"  {n_read} frames, {n_read / (time.time() - t0):.0f} fps", flush=True)
    last = n_read - 1
    for i in range(max(0, n_read - half), n_read):  # tail: windows clamp to the last P frames
        make(i, last)
    for t in range(n_out, n_read):
        emit(t, last)
        n_out += 1
    enc.stdin.close()
    enc.wait()
    if cmp_enc:
        cmp_enc.stdin.close()
        cmp_enc.wait()

    res = {"video": a.video, "roi": a.roi, "start": a.start, "frames": n_out, "fps": fps, "period": P,
           "flicker_before": flicker_std(stats["before"]), "flicker_after": flicker_std(stats["after"]),
           "metric": "std of the screen band's mean luma (8-bit levels) after removing changes slower than 0.5 s",
           "mean_weight": round(float(np.mean(stats["weight"])), 3), "seconds": round(time.time() - t0, 1)}
    res["reduction_db"] = round(20 * np.log10(res["flicker_before"] / max(res["flicker_after"], 1e-3)), 1)
    if not a.frames and total and n_out != total:
        res["warning"] = f"{n_out} frames written, camera has {total}"
    tebkit.write_json(os.path.splitext(a.out)[0] + ".json", res)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
