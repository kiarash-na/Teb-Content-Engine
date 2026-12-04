#!/usr/bin/env python3
"""Cut promo clips (trailer bites, reel highlights) from the episode: graded, cropped, captioned.

    python _tools/clips.py --edl edl.json --ids T1 T2 ... --video CAM.MP4 --sync sync.json \
        --grade grade.json --voice voice_master.wav --transcript transcript.json \
        --crop x,y,w,h --size WxH --fps 50 --outdir DIR [--pad 0.15] [--trim ID:t0:t1 ...]

For each id in the EDL's trailer_bites/highlights it writes DIR/<id>.mp4 (video only, CFR, the
episode grade, crop scaled to WxH with Lanczos + adaptive sharpening), DIR/<id>.wav (mastered
voice from voice_master.wav, recorder time, normalised to --lufs, -16 by default) and DIR/<id>.json (duration plus word captions
relative to the clip start, with speaker). --trim overrides a clip's in/out in recorder seconds.
Camera time comes from sync.json: t_cam = a * t_rec + b.
"""
import argparse
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402
import master as mastering  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edl", required=True)
    ap.add_argument("--ids", nargs="+", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--sync", required=True)
    ap.add_argument("--grade", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--crop", required=True)
    ap.add_argument("--size", required=True)
    ap.add_argument("--fps", type=int, default=50)
    ap.add_argument("--pad", type=float, default=0.15)
    ap.add_argument("--lufs", type=float, default=-16.0, help="each clip's loudness (voice leads a -17 LUFS music bed)")
    ap.add_argument("--trim", nargs="*", default=[])
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()
    edl, sync = tebkit.read_json(args.edl), tebkit.read_json(args.sync)
    grade = tebkit.read_json(args.grade)["filter"]
    words = sorted(tebkit.read_json(args.transcript)["words"], key=lambda w: w["t"])
    items = {x["id"]: x for x in edl.get("trailer_bites", []) + edl.get("highlights", [])}
    trims = {t.split(":")[0]: (float(t.split(":")[1]), float(t.split(":")[2])) for t in args.trim}
    x, y, w, h = (int(v) for v in args.crop.split(","))
    W, H = (int(v) for v in args.size.split("x"))
    os.makedirs(args.outdir, exist_ok=True)
    for cid in args.ids:
        t0, t1 = trims.get(cid, (items[cid]["t0"], items[cid]["t1"]))
        t0, t1 = t0 - args.pad, t1 + args.pad
        dur = t1 - t0
        tc = sync["a"] * t0 + sync["b"]
        vf = f"{grade},crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=lanczos,cas=0.35,fps={args.fps},format=yuv420p"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tc:.3f}", "-i", args.video, "-t", f"{dur:.3f}",
                        "-an", "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        os.path.join(args.outdir, f"{cid}.mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", args.voice,
                        "-af", "afade=t=in:d=0.03,afade=t=out:st=%.3f:d=0.06" % (dur - 0.06),
                        "-ar", "48000", "-c:a", "pcm_f32le", os.path.join(args.outdir, f"{cid}.raw.wav")], check=True)
        mastering.master(os.path.join(args.outdir, f"{cid}.raw.wav"), os.path.join(args.outdir, f"{cid}.wav"),
                         args.lufs, -2.0)
        os.remove(os.path.join(args.outdir, f"{cid}.raw.wav"))
        # lip sync: the clip's sound against the camera's own audio over the same picture (> 0: sound late)
        cam = tebkit.load_audio(args.video, 16000, start=tc, duration=dur)
        snd = tebkit.load_audio(os.path.join(args.outdir, f"{cid}.wav"), 16000)
        n = min(len(cam), len(snd))
        R = np.fft.rfft(snd[:n], 2 * n) * np.conj(np.fft.rfft(cam[:n], 2 * n))
        cc = np.fft.irfft(R / (np.abs(R) + 1e-12), 2 * n)
        cc = np.concatenate([cc[-1600:], cc[:1601]])
        lag_ms = round((int(np.argmax(np.abs(cc))) - 1600) / 16, 1)
        caps = [{"text": wd["word"], "start": round(wd["t"] - t0, 3), "end": round(wd["end"] - t0, 3),
                 "speaker": wd["speaker"]} for wd in words if wd["t"] >= t0 and wd["end"] <= t1 + 0.05]
        tebkit.write_json(os.path.join(args.outdir, f"{cid}.json"),
                          {"id": cid, "src_t0": round(t0, 3), "src_t1": round(t1, 3), "duration": round(dur, 3),
                           "sync_lag_ms": lag_ms, "words": caps})
        print(f"{cid}: {dur:.2f} s, {len(caps)} words, lip sync {lag_ms:+.1f} ms{'' if abs(lag_ms) <= 5 else '  FAIL (> 5 ms)'} -> {args.outdir}/{cid}.mp4")


if __name__ == "__main__":
    main()
