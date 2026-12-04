#!/usr/bin/env python3
"""Find how the camera clock maps to the recorder clock: t_cam = a * t_rec + b.

    python _tools/sync.py --cam CAMERA.MP4 --rec TRACK1.WAV [TRACK2.WAV ...] --out sync.json

Coarse lag from onset-envelope cross-correlation over the whole recording, then precise lags in
9 windows spread across the recording (sub-sample GCC-PHAT cross-correlation), then a linear fit.
Writes offset, drift (ppm), per-window residuals and a pass/fail verdict (max residual < 5 ms and
the coarse peak is unambiguous). Standard tools only: numpy + ffmpeg.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

SR = 8000


def onset_env(x, sr, hop_s=0.01):
    hop = int(sr * hop_s)
    n = len(x) // hop * hop
    e = np.sqrt((x[:n].reshape(-1, hop) ** 2).mean(axis=1) + 1e-10)
    le = np.log(e)
    d = np.diff(le, prepend=le[0])
    d[d < 0] = 0
    return d - d.mean()


def xcorr_lag(a, b, max_lag, phat=False):
    """Lag L (in samples) maximising sum a[t] * b[t + L], |L| <= max_lag. Returns (L, peak_ratio).
    phat=True uses GCC-PHAT (phase transform), which gives a sharp peak for room recordings."""
    n = len(a) + len(b)
    nfft = 1 << (n - 1).bit_length()
    A = np.fft.rfft(a, nfft)
    B = np.fft.rfft(b, nfft)
    R = np.conj(A) * B
    if phat:
        R /= np.abs(R) + 1e-9
    c = np.fft.irfft(R, nfft)
    lags = np.concatenate([np.arange(0, max_lag + 1), np.arange(-max_lag, 0)])
    vals = np.concatenate([c[:max_lag + 1], c[-max_lag:]])
    i = int(np.argmax(vals))
    peak = vals[i]
    # second-best peak at least 2 ms away, for a confidence ratio
    mask = np.abs(lags - lags[i]) > max(2, int(0.002 * SR))
    second = np.max(vals[mask]) if mask.any() else 0
    # parabolic sub-sample refinement
    L = float(lags[i])
    if 0 < i < len(vals) - 1 and lags[i - 1] == lags[i] - 1 and lags[i + 1] == lags[i] + 1:
        y0, y1, y2 = vals[i - 1], vals[i], vals[i + 1]
        den = y0 - 2 * y1 + y2
        if den != 0:
            L += 0.5 * (y0 - y2) / den
    return float(L), float(peak / second) if second > 0 else float("inf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cam", required=True)
    ap.add_argument("--rec", required=True, nargs="+")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    cam = tebkit.load_audio(args.cam, SR)
    rec = sum(tebkit.load_audio(p, SR) for p in args.rec)
    dur_rec, dur_cam = len(rec) / SR, len(cam) / SR

    # 1. coarse lag (10 ms resolution), search +-120 s
    ec, er = onset_env(cam, SR), onset_env(rec, SR)
    L0, r0 = xcorr_lag(er, ec, max_lag=12000)
    coarse = L0 * 0.01  # seconds: t_cam = t_rec + coarse

    # 2. fine lags in 9 windows of 20 s
    win, search = 20.0, 0.25
    points = []
    for t in np.linspace(60, dur_rec - 60 - win, 9):
        r_seg = rec[int(t * SR): int((t + win) * SR)]
        c0 = t + coarse - search
        if c0 < 0 or c0 + win + 2 * search > dur_cam:
            continue
        c_seg = cam[int(c0 * SR): int((c0 + win + 2 * search) * SR)]
        r_pad = np.zeros(len(c_seg), dtype=np.float32)
        r_pad[:len(r_seg)] = r_seg
        L, ratio = xcorr_lag(r_pad, c_seg, max_lag=int(2 * search * SR), phat=True)
        t_cam = c0 + L / SR
        points.append({"t_rec": round(float(t), 3), "t_cam": round(float(t_cam), 5), "peak_ratio": round(ratio, 2)})

    tr = np.array([p["t_rec"] for p in points])
    tc = np.array([p["t_cam"] for p in points])
    a, b = np.polyfit(tr, tc, 1)
    res = (tc - (a * tr + b)) * 1000
    for p, r in zip(points, res):
        p["residual_ms"] = round(float(r), 2)
    max_res = float(np.max(np.abs(res)))
    weakest = min(p["peak_ratio"] for p in points)
    # PHAT peaks in a reflective room have near-equal echo peaks 2-3 ms away, so trust is judged by
    # agreement: 9 independent windows must fit one line within 5 ms (a 50p frame is 20 ms).
    ok = max_res < 5 and r0 > 3 and len(points) >= 7
    out = {
        "mapping": "t_cam = a * t_rec + b  (t_rec = recorder/WAV time, t_cam = camera/video time, seconds)",
        "a": float(a), "b": float(b),
        "offset_s": round(float(b), 4),
        "drift_ppm": round(float((a - 1) * 1e6), 2),
        "drift_over_recording_ms": round(float((a - 1) * dur_rec * 1000), 1),
        "coarse_offset_s": round(coarse, 3), "coarse_peak_ratio": round(r0, 2),
        "dur_rec_s": round(dur_rec, 3), "dur_cam_s": round(dur_cam, 3),
        "points": points,
        "max_residual_ms": round(max_res, 2),
        "verdict": "pass" if ok else f"fail: max residual {max_res:.1f} ms, coarse peak ratio {r0:.2f}, {len(points)} points",
    }
    tebkit.write_json(args.out, out)
    print(f"{out['verdict']} | offset {out['offset_s']} s | drift {out['drift_ppm']} ppm "
          f"({out['drift_over_recording_ms']} ms over the recording) | max residual {out['max_residual_ms']} ms")


if __name__ == "__main__":
    main()
