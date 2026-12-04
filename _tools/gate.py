#!/usr/bin/env python3
"""Who is speaking when, from two isolated mic tracks with bleed. Writes gated tracks for ASR.

    python _tools/gate.py --tracks MIC1.WAV MIC2.WAV --names daniel kiarash --outdir DIR

Per 20 ms frame it measures 100-4000 Hz RMS (dB) on both tracks, smoothed over 100 ms. Dominance
d = track1 - track2 is bimodal (each voice is about 12 dB louder on its own mic). A track owns a
frame when d > +3 dB from its side, or when d is in the -3..+3 dB valley (crosstalk) and the track
is 24 dB over its noise floor (above bleed level). Runs under 140 ms are dropped. Runs closer than 150 ms merge, and each run is padded 80 ms before and
120 ms after with 30 ms ramps, so word edges survive.

Outputs in DIR:
  activity.json      per-track own-speech intervals, bleed level stats, frame size
  <name>.gated.wav   16 kHz mono, own speech kept, everything else at -60 dB, peak-normalised
  mix.wav            16 kHz mono sum of both tracks, peak-normalised (for the cross-check pass)
"""
import argparse
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

SR = 16000
HOP = 0.02


def smooth_db(d, k):
    """Energy-domain moving average of a dB series over k frames."""
    p = 10 ** (d / 10)
    return 10 * np.log10(np.convolve(p, np.ones(k) / k, mode="same") + 1e-12)


def to_intervals(mask, hop):
    d = np.diff(np.concatenate([[0], mask.astype(int), [0]]))
    return [[s * hop, e * hop] for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1))]


def tidy(iv, gap, pre, post, total):
    """Merge intervals closer than `gap`, then pad by pre/post seconds."""
    out = []
    for a, b in iv:
        if out and a - out[-1][1] < gap:
            out[-1][1] = b
        else:
            out.append([a, b])
    return [[max(0.0, a - pre), min(total, b + post)] for a, b in out]


def to_mask(iv, n, hop):
    m = np.zeros(n, dtype=bool)
    for a, b in iv:
        m[int(a / hop): int(np.ceil(b / hop))] = True
    return m


def gain_curve(mask, n_samples, ramp_s=0.03, floor_db=-60):
    hop = int(HOP * SR)
    g = np.repeat(mask.astype(np.float32), hop)[:n_samples]
    if len(g) < n_samples:
        g = np.pad(g, (0, n_samples - len(g)))
    k = int(ramp_s * SR)
    g = np.convolve(g, np.ones(k) / k, mode="same")
    floor = 10 ** (floor_db / 20)
    return floor + (1 - floor) * g


def write_wav(path, x):
    peak = np.max(np.abs(x)) + 1e-9
    y = (x * (10 ** (-1 / 20) / peak)).astype(np.float32)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s16le", path], input=y.tobytes(), check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracks", nargs=2, required=True)
    ap.add_argument("--names", nargs=2, required=True)
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    xs = [tebkit.load_audio(p, SR) for p in args.tracks]
    n = min(len(x) for x in xs)
    xs = [x[:n] for x in xs]
    db = [tebkit.band_rms_db(x, SR, HOP) for x in xs]
    sm = [smooth_db(d, 5) for d in db]                     # 100 ms
    floors = [float(np.percentile(d, 10)) for d in db]
    active = np.maximum(sm[0] - floors[0], sm[1] - floors[1]) > 12
    dom = sm[0] - sm[1]
    # measured on ep086: dominance is bimodal at about +-12 dB with a valley at -3..+3 dB.
    # Clear frames belong to one speaker; the valley (both talking, or ambiguous) goes to both.
    total = len(dom) * HOP
    own, stats = [], {}
    for i in range(2):
        d = dom if i == 0 else -dom
        # clear dominance, or the ambiguous valley when this mic is well above bleed level
        # (ep086: own speech ~31-34 dB over floor, bleed ~19-21 dB) -> threshold 24 dB
        raw_mask = (d > 3) | ((d > -3) & (sm[i] > floors[i] + 24))
        iv = [r for r in to_intervals(raw_mask, HOP) if r[1] - r[0] >= 0.14]   # drop blips
        iv = tidy(iv, gap=0.15, pre=0.08, post=0.12, total=total)
        own.append(to_mask(iv, len(dom), HOP))
    for i in range(2):
        d = dom if i == 0 else -dom
        clear_own, clear_other = active & (d > 6), active & (d < -6)
        stats[args.names[i]] = {
            "noise_floor_db": round(floors[i], 1),
            "own_level_db_median": round(float(np.median(db[i][clear_own])), 1),
            "bleed_level_db_median": round(float(np.median(db[i][clear_other])), 1),
            "clear_own_speech_s": round(float(clear_own.sum() * HOP), 1),
            "gate_open_s": round(float(own[i].sum() * HOP), 1),
        }
        s_ = stats[args.names[i]]
        s_["bleed_below_own_db"] = round(s_["own_level_db_median"] - s_["bleed_level_db_median"], 1)
    stats["ambiguous_s"] = round(float((active & (np.abs(dom) <= 3)).sum() * HOP), 1)

    for i in range(2):
        g = gain_curve(own[i], n)
        write_wav(os.path.join(args.outdir, f"{args.names[i]}.gated.wav"), xs[i] * g)
    write_wav(os.path.join(args.outdir, "mix.wav"), xs[0] + xs[1])

    both = own[0] & own[1]
    tebkit.write_json(os.path.join(args.outdir, "activity.json"), {
        "frame_s": HOP, "sr": SR, "tracks": dict(zip(args.names, args.tracks)),
        "stats": stats,
        "overlap_s": round(float(both.sum() * HOP), 1),
        "own_speech": {args.names[i]: [[round(a, 3), round(b, 3)] for a, b in to_intervals(own[i], HOP)] for i in range(2)},
        "dominance_db_frames_note": "recomputed on demand by merge.py; not stored",
    })
    print({k: v for k, v in stats.items()}, "overlap_s", round(float(both.sum() * HOP), 1))


if __name__ == "__main__":
    main()
