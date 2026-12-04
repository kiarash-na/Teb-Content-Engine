"""Shared helpers for _tools scripts: audio decoding via ffmpeg, JSON I/O, time formatting.

Import from a sibling script with:
    import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tebkit
"""
import json
import os
import subprocess

import numpy as np


def load_audio(path, sr, mono=True, start=None, duration=None, stream=None):
    """Decode any audio/video file to float32 numpy at `sr` Hz (mono by default) with ffmpeg."""
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if start is not None:
        cmd += ["-ss", f"{start:.6f}"]
    if duration is not None:
        cmd += ["-t", f"{duration:.6f}"]
    cmd += ["-i", path]
    if stream is not None:
        cmd += ["-map", stream]
    else:
        cmd += ["-vn"]
    if mono:
        cmd += ["-ac", "1"]
    cmd += ["-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout
    a = np.frombuffer(raw, dtype=np.float32)
    if not mono:
        ch = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                 "stream=channels", "-of", "csv=p=0", path],
                                check=True, stdout=subprocess.PIPE, text=True).stdout.strip())
        a = a.reshape(-1, ch)
    return a.copy()


def _np_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"not JSON serializable: {type(o)}")


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=_np_default)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def mmss(t):
    """Seconds -> m:ss or h:mm:ss."""
    t = max(0, int(round(t)))
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def band_rms_db(x, sr, hop_s, lo=100.0, hi=4000.0):
    """Frame-wise RMS in dB of x band-limited to [lo, hi] Hz (FFT brick-wall per 2^n block)."""
    hop = int(round(hop_s * sr))
    n = (len(x) // hop) * hop
    frames = x[:n].reshape(-1, hop)
    spec = np.fft.rfft(frames * np.hanning(hop)[None, :], axis=1)
    freqs = np.fft.rfftfreq(hop, 1 / sr)
    band = (freqs >= lo) & (freqs <= hi)
    p = (np.abs(spec[:, band]) ** 2).sum(axis=1) / (hop ** 2)
    return 10 * np.log10(p + 1e-12)


def assembly(edl, sr=48000, xf_s=0.02, cold_pre=0.05, cold_post=0.15, cold_gap=0.3):
    """The episode timeline exactly as 04_audio builds it, in samples, so picture and sound match.

    Cold-open clips (padded) and 0.3 s gaps, then the main segments, are joined with xf_s
    crossfades: each piece after the first starts xf_s before the previous one ends. Intro and
    outro are plain silence (music bed only). Returns {"pieces": [...], "marks": {...}} where a
    piece is {kind, src_t0, src_t1, out_t0, out_t1, cut_t} in seconds; cut_t is where a picture
    cut belongs (the middle of the crossfade).
    """
    xf = int(xf_s * sr)
    pieces, n = [], 0

    def add(kind, a, b, cross, src=True):
        nonlocal n
        length = (int(b * sr) - int(a * sr)) if src else int((b - a) * sr)
        start = n - xf if (cross and pieces) else n
        pieces.append({"kind": kind, "src_t0": a if src else None, "src_t1": b if src else None,
                       "out_t0": start / sr, "out_t1": (start + length) / sr,
                       "cut_t": (start + (xf / 2 if cross and len(pieces) else 0)) / sr})
        n = start + length

    for i, c in enumerate(edl["cold_open"]):
        add("cold", c["src_t0"] - cold_pre, c["src_t1"] + cold_post, cross=True)
        add("gap", 0, cold_gap, cross=True, src=False)
    marks = {"intro_start": n / sr}
    add("intro", 0, edl["intro_s"], cross=False, src=False)
    marks["main_start"] = n / sr
    first = True
    for s in edl["segments"]:
        add("main", s["src_t0"], s["src_t1"], cross=not first)
        first = False
    marks["main_end"] = n / sr
    add("outro", 0, edl["outro_s"], cross=False, src=False)
    marks["total"] = n / sr
    return {"pieces": pieces, "marks": marks}


def out_time(asm, src_t):
    """Episode time of a recorder time inside the main part (None if it was cut)."""
    for p in asm["pieces"]:
        if p["kind"] == "main" and p["src_t0"] <= src_t < p["src_t1"]:
            return p["out_t0"] + (src_t - p["src_t0"])
    return None
