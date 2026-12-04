#!/usr/bin/env python3
"""Beat map for a music track: tempo, beats, downbeats, bars, sections, drops, energy, highlights.

    python _tools/beatmap.py TRACK.wav [--fps 25 50] [--qc-dir DIR]

Writes TRACK.beats.json next to the track (times in seconds; f<fps> = frame index at that fps).
Beats and downbeats come from Beat This! (CPJKU, MIT); tempo, energy, low-band (kick/bass)
energy, sections and drops from librosa/numpy. "Highlights" are the best trailer windows
(30 s and 45 s): they start on a downbeat, favour starting just before a drop, and score by
energy. With --qc-dir it also writes a click preview (music + clicks: high = downbeat) and a
plot, so a person can check the grid by ear and eye.
"""
import argparse
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

SR = 22050
HOP_S = 0.05


def frame_energy(y, sr):
    hop = int(HOP_S * sr)
    n = len(y) // hop * hop
    fr = y[:n].reshape(-1, hop)
    rms = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    win = np.hanning(hop)
    spec = np.abs(np.fft.rfft(fr * win, axis=1)) ** 2
    f = np.fft.rfftfreq(hop, 1 / sr)
    low = 10 * np.log10(spec[:, (f >= 30) & (f <= 150)].sum(axis=1) + 1e-9)
    high = 10 * np.log10(spec[:, (f >= 4000) & (f <= 10000)].sum(axis=1) + 1e-9)
    return rms, low, high


def bar_stats(series, bars, dur):
    out = []
    for i, b in enumerate(bars):
        e = bars[i + 1] if i + 1 < len(bars) else dur
        a, z = int(b / HOP_S), max(int(b / HOP_S) + 1, int(e / HOP_S))
        out.append(float(np.mean(series[a:z])) if z <= len(series) else float(np.mean(series[a:])))
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("track")
    ap.add_argument("--fps", nargs="+", type=int, default=[25, 50])
    ap.add_argument("--qc-dir")
    args = ap.parse_args()

    from beat_this.inference import File2Beats
    import librosa

    f2b = File2Beats(checkpoint_path="final0", device="cuda", dbn=False)
    beats, downbeats = f2b(args.track)
    beats, downbeats = np.asarray(beats, float), np.asarray(downbeats, float)

    y = tebkit.load_audio(args.track, SR)
    dur = len(y) / SR
    rms, low, high = frame_energy(y, SR)
    ibi = np.diff(beats)
    bpm = 60 / np.median(ibi)
    lib_bpm = float(np.atleast_1d(librosa.feature.tempo(y=y, sr=SR))[0])

    # bars from downbeats; beat position within bar
    bars = downbeats
    beat_rows = []
    for t in beats:
        bi = int(np.searchsorted(bars, t + 1e-3) - 1)
        pos = int(np.sum((beats >= (bars[bi] if bi >= 0 else 0) - 1e-3) & (beats < t - 1e-3))) + 1 if bi >= 0 else 0
        row = {"t": round(float(t), 4), "bar": bi + 1, "beat": pos}
        for fps in args.fps:
            row[f"f{fps}"] = int(round(t * fps))
        beat_rows.append(row)

    # bar-level energy -> sections and drops
    b_rms, b_low = bar_stats(rms, bars, dur), bar_stats(low, bars, dur)
    z = (b_rms - b_rms.mean()) / (b_rms.std() + 1e-9) + (b_low - b_low.mean()) / (b_low.std() + 1e-9)
    drops = []
    for i in range(2, len(bars)):
        jump = b_low[i] - np.mean(b_low[max(0, i - 2):i])
        if jump > 6 and z[i] > 0:
            drops.append({"t": round(float(bars[i]), 3), "bar": i + 1, "low_jump_db": round(float(jump), 1)})
    # merge drops closer than 4 bars (keep the strongest)
    merged = []
    for d in drops:
        if merged and d["bar"] - merged[-1]["bar"] < 4:
            if d["low_jump_db"] > merged[-1]["low_jump_db"]:
                merged[-1] = d
        else:
            merged.append(d)
    drops = merged

    # sections: boundaries every 4 bars where the bar profile changes a lot
    feat = np.stack([b_rms, b_low, bar_stats(high, bars, dur)], axis=1)
    feat = (feat - feat.mean(0)) / (feat.std(0) + 1e-9)
    bounds = [0]
    for i in range(4, len(bars), 4):
        prev, cur = feat[max(0, i - 4):i].mean(0), feat[i:i + 4].mean(0)
        if np.linalg.norm(cur - prev) > 1.0:
            bounds.append(i)
    sections = []
    for k, i in enumerate(bounds):
        j = bounds[k + 1] if k + 1 < len(bounds) else len(bars)
        level = float(z[i:j].mean())
        label = "high" if level > 0.5 else "mid" if level > -0.5 else "low"
        sections.append({"t0": round(float(bars[i]), 3), "t1": round(float(bars[j]) if j < len(bars) else dur, 3),
                         "bars": [i + 1, j], "energy": label, "level": round(level, 2)})
    if sections:
        if sections[0]["energy"] != "high":
            sections[0]["label"] = "intro"
        if sections[-1]["energy"] != "high":
            sections[-1]["label"] = "outro"

    # highlights: best windows starting on a downbeat
    highlights = {}
    for length in (30, 45):
        best = []
        for i, b in enumerate(bars):
            if b + length > dur:
                break
            a, e = int(b / HOP_S), int((b + length) / HOP_S)
            score = float(np.mean(rms[a:e])) + 0.5 * float(np.mean(low[a:e]) - np.mean(low))
            near_drop = [d for d in drops if b <= d["t"] <= b + 10]
            if near_drop:
                score += 3
            best.append((score, i, b, [d["t"] for d in near_drop]))
        best.sort(reverse=True)
        picks = []
        for s, i, b, nd in best:
            if all(abs(b - p["t0"]) > 8 for p in picks):
                picks.append({"t0": round(float(b), 3), "t1": round(float(b + length), 3), "start_bar": i + 1,
                              "drops_in_first_10s": nd, "score": round(s, 2)})
            if len(picks) == 3:
                break
        highlights[f"{length}s"] = picks

    out = {
        "audio": os.path.basename(args.track), "duration": round(dur, 3),
        "bpm": round(float(bpm), 2), "bpm_librosa": round(lib_bpm, 2),
        "beat_interval_cv": round(float(np.std(ibi) / np.mean(ibi)), 4),
        "beats": beat_rows,
        "downbeats": [round(float(t), 4) for t in downbeats],
        "sections": sections, "drops": drops, "highlights": highlights,
        "energy": {"hop_s": HOP_S, "rms_db": [round(float(v), 1) for v in rms],
                   "low_db": [round(float(v), 1) for v in low]},
        "source": "beat_this final0 (beats, downbeats); librosa/numpy (tempo check, energy, sections, drops)",
    }
    beats_per_bar = np.diff(np.searchsorted(beats, downbeats - 1e-3))
    out["time_signature_beats_per_bar"] = int(np.median(beats_per_bar)) if len(beats_per_bar) else None
    out["irregular_bars"] = int(np.sum(beats_per_bar != out["time_signature_beats_per_bar"])) if len(beats_per_bar) else 0
    dst = os.path.splitext(args.track)[0] + ".beats.json"
    tebkit.write_json(dst, out)
    print(f"{os.path.basename(args.track)}: {out['bpm']} bpm (librosa {out['bpm_librosa']}), "
          f"{len(beats)} beats, {len(downbeats)} bars, {out['time_signature_beats_per_bar']}/4, irregular bars "
          f"{out['irregular_bars']}, beat CV {out['beat_interval_cv']}, {len(sections)} sections, "
          f"{len(drops)} drops -> {dst}")

    if args.qc_dir:
        os.makedirs(args.qc_dir, exist_ok=True)
        stem = os.path.splitext(os.path.basename(args.track))[0]
        clicks = np.zeros_like(y)
        tt = np.arange(int(0.04 * SR)) / SR
        for t in beats:
            hz = 1800 if np.min(np.abs(downbeats - t)) < 0.02 else 1000
            c = 0.5 * np.sin(2 * np.pi * hz * tt) * np.exp(-tt * 60)
            i = int(t * SR)
            clicks[i:i + len(c)] += c[:max(0, min(len(c), len(y) - i))]
        mixed = np.clip(0.6 * y + clicks, -1, 1).astype(np.float32)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-c:a", "libmp3lame", "-q:a", "2", os.path.join(args.qc_dir, f"{stem}.clicks.mp3")],
                       input=mixed.tobytes(), check=True)
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            t_ax = np.arange(len(rms)) * HOP_S
            fig, ax = plt.subplots(figsize=(18, 4), dpi=110)
            ax.plot(t_ax, rms, lw=0.6, color="#4A8EE0", label="RMS dB")
            ax.plot(t_ax, low - (low.max() - rms.max()), lw=0.6, color="#84BC05", label="low band (shifted)")
            for s in sections:
                ax.axvspan(s["t0"], s["t1"], alpha={"high": 0.18, "mid": 0.09, "low": 0.0}[s["energy"]], color="#FBBF24")
            for t in downbeats:
                ax.axvline(t, color="#0A1A2F", lw=0.4, alpha=0.5)
            for d in drops:
                ax.axvline(d["t"], color="#E11D48", lw=1.6)
            for p in highlights["30s"][:1] + highlights["45s"][:1]:
                ax.axvspan(p["t0"], p["t1"], ymin=0.0, ymax=0.06, color="#22D3EE")
            ax.set_xlim(0, dur)
            ax.set_xticks(np.arange(0, dur, 5))
            ax.tick_params(labelsize=7)
            ax.set_title(f"{stem}: {out['bpm']} bpm, bars (grey), high-energy sections (gold), drops (red), "
                         f"best 30 s / 45 s windows (cyan strip)", fontsize=9)
            fig.tight_layout()
            fig.savefig(os.path.join(args.qc_dir, f"{stem}.beats.png"))
        except ImportError:
            pass


if __name__ == "__main__":
    main()
