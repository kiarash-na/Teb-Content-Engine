#!/usr/bin/env python3
"""Render a Remotion composition from a props JSON, master its audio, and verify the file.

    python _tools/render.py --comp Trailer --props P.json --public DIR --out OUT.mp4 [--lufs -14 --tp -1]

Runs `remotion render` in _tools/motion (H.264 CRF 16, AAC 320k, full log in OUT.log), then
masters the audio with _tools/master.py (linear gain + oversampled true-peak limiter, video
stream copied, +faststart). Verifies size, frame rate and duration against the props and the
loudness against the target; prints pass/fail and deletes the intermediate render.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import master as mastering  # noqa: E402

SIZE = {"9x16": (1080, 1920), "4x5": (1080, 1350), "16x9": (1920, 1080)}
MOTION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comp", required=True)
    ap.add_argument("--props", required=True)
    ap.add_argument("--public", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--tp", type=float, default=-1.0)
    a = ap.parse_args()
    props = json.load(open(a.props))
    raw = os.path.abspath(a.out[:-4] + ".raw.mp4")
    log = os.path.abspath(a.out[:-4] + ".log")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(log, "w") as lf:
        r = subprocess.run(["npx", "remotion", "render", "src/index.ts", a.comp, raw, f"--props={os.path.abspath(a.props)}",
                            f"--public-dir={os.path.abspath(a.public)}", "--codec=h264", "--crf=16", "--audio-codec=aac",
                            "--audio-bitrate=320k", "--log=error"], cwd=MOTION, stdout=lf, stderr=subprocess.STDOUT)
    if r.returncode != 0 or not os.path.exists(raw):
        errs = [ln for ln in open(log) if "rror" in ln and not ln.lstrip().startswith("at ")]
        sys.exit(f"fail: render exited {r.returncode}: {''.join(errs[:5]) or 'see ' + log}")
    m = mastering.master(raw, os.path.abspath(a.out), a.lufs, a.tp, "video")
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                       "stream=width,height,r_frame_rate:format=duration", "-of", "json", a.out],
                                      stdout=subprocess.PIPE, text=True).stdout)
    st, dur = probe["streams"][0], float(probe["format"]["duration"])
    want_dur = props.get("duration") or props["clipDuration"] + props["endCard"]
    W, H = SIZE[props["format"]]
    fps = eval(st["r_frame_rate"])  # e.g. "50/1"
    problems = []
    if (st["width"], st["height"]) != (W, H):
        problems.append(f"size {st['width']}x{st['height']} != {W}x{H}")
    if abs(fps - props["fps"]) > 0.01:
        problems.append(f"fps {fps} != {props['fps']}")
    if abs(dur - want_dur) > 0.15:
        problems.append(f"duration {dur:.2f} != {want_dur:.2f}")
    o = m["output"]
    if abs(o["I"] - a.lufs) > 0.5 or o["TP"] > a.tp + 0.3:
        problems.append(f"loudness {o}")
    os.remove(raw)
    print(("pass" if not problems else "fail: " + "; ".join(problems)) +
          f" | {a.out} {W}x{H} {fps:g} fps {dur:.2f} s, {o['I']} LUFS, {o['TP']} dBTP")
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
