#!/usr/bin/env python3
"""Loudness-master an audio or video file to a target: linear gain + true-peak limiter (no AGC).

    python _tools/master.py IN OUT --lufs -16 --tp -1.5 [--mp3] [--video]

Measures integrated loudness, applies the exact linear gain to the target, and catches the few
peaks that would exceed the true-peak ceiling with a limiter run at 192 kHz (4x oversampled,
so inter-sample peaks are limited too). One correction pass trims any loudness the limiter
removed. Unlike loudnorm's dynamic mode it never rides the gain, so pauses stay quiet and the
speech keeps its natural dynamics. --video copies the video stream and re-encodes audio to AAC
320k. --mp3 writes MP3 320k at 44.1 kHz. Otherwise 24-bit WAV at 48 kHz. Prints the result.
"""
import argparse
import json
import subprocess
import sys


def measure(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    tail = r[r.rfind("Summary:"):]
    get = lambda k: float(tail.split(k)[1].split()[0])  # noqa: E731
    return {"I": get("I:"), "LRA": get("LRA:"), "TP": get("Peak:")}


def render(src, dst, gain, tp, kind):
    lim = 10 ** ((tp - 0.3) / 20)
    af = (f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={lim:.5f}:attack=2:release=80:level=false:latency=1,"
          f"aresample={'44100' if kind == 'mp3' else '48000'}")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src]
    if kind == "video":
        cmd += ["-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "320k",
                "-movflags", "+faststart"]
    elif kind == "mp3":
        cmd += ["-vn", "-af", af, "-c:a", "libmp3lame", "-b:a", "320k", "-id3v2_version", "3"]
    else:
        cmd += ["-vn", "-af", af, "-c:a", "pcm_s24le"]
    subprocess.run(cmd + [dst], check=True)


def master(src, dst, lufs, tp, kind="wav"):
    m0 = measure(src)
    gain = lufs - m0["I"]
    render(src, dst, gain, tp, kind)
    m1 = measure(dst)
    if abs(m1["I"] - lufs) > 0.2:
        gain += lufs - m1["I"]
        render(src, dst, gain, tp, kind)
        m1 = measure(dst)
    return {"input": m0, "output": m1, "gain_db": round(gain, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--lufs", type=float, required=True)
    ap.add_argument("--tp", type=float, default=-1.0)
    ap.add_argument("--mp3", action="store_true")
    ap.add_argument("--video", action="store_true")
    a = ap.parse_args()
    r = master(a.src, a.dst, a.lufs, a.tp, "video" if a.video else "mp3" if a.mp3 else "wav")
    ok = abs(r["output"]["I"] - a.lufs) <= 0.5 and r["output"]["TP"] <= a.tp + 0.3
    print(("pass" if ok else "fail") + " | " + json.dumps(r))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
