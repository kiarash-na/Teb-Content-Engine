#!/usr/bin/env python3
"""Render the long-form video from timeline.json: shots, graphics, mastered audio; then verify sync.

    python _tools/longform_render.py --timeline timeline.json --video CAM.MP4 --sync sync.json \
        --grade grade.json --framing framing.json --audio youtube_audio.wav --workdir DIR/work \
        --out DIR/epNNN_youtube.mp4 [--jobs 3] [--steps gfx shots concat final verify] [--patch PATCH.mp4]

gfx:    one Remotion bundle renders the intro/outro cards (H.264) and the overlays (ProRes 4444
        with alpha) listed in the timeline.
shots:  every shot is its own ffmpeg run straight from the camera file (accurate seek, exact
        frame count): crop, Lanczos scale, the episode grade, light sharpening; cold-open clips
        dip to the brand dark. NVENC, identical settings, so they join without re-encoding.
        Finished shots are skipped on a rerun. --patch (from _tools/deflicker.py) is laid over the
        camera frame first, at the ROI in its .json, so the screen in the background stays steady
        in every shot size. A "card" shot is a still (an opening card) with fades from the dark.
concat: joins the shots (stream copy) and checks the frame count.
final:  overlays every graphic at its frame, muxes the -14 LUFS YouTube audio (AAC 320k),
        H.264 High, closed 25-frame GOP (YouTube: half the frame rate), +faststart.
verify: frame count and duration, loudness, and lip sync: at 8 points the camera's own room
        audio (through the same timeline) is cross-correlated with the final audio; every lag
        must be under 20 ms (one frame).
"""
import argparse
import concurrent.futures as cf
import json
import os
import random
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import master as mastering  # noqa: E402
import tebkit  # noqa: E402

MOTION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion")
DARK = "0x07111E"
ENC = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "15", "-b:v", "0",
       "-maxrate", "80M", "-bufsize", "160M", "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "50",
       "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-video_track_timescale", "50000"]


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode:
        raise RuntimeError(f"{' '.join(cmd[:8])}...\n{r.stderr[-1500:]}")
    return r.stdout


def nframes(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
               "stream=nb_read_packets", "-of", "csv=p=0", path])
    return int(out.strip() or 0)


def gfx(tl, a, W):
    pub = os.path.join(W, "public")
    os.makedirs(os.path.join(pub, "logo"), exist_ok=True)
    logo = os.path.join(pub, "logo", "teb-logo-white.png")
    if not os.path.exists(logo):
        run(["ffmpeg", "-v", "error", "-y", "-i", a.logo, "-vf", "scale=1200:-1:flags=lanczos", logo])
    jobs = []
    for name, c in tl["cards"].items():
        jobs.append({"comp": c["comp"], "props": c["props"], "frames": c["frames"], "alpha": False,
                     "out": os.path.abspath(os.path.join(W, "gfx", f"{name}.mp4"))})
    for i, o in enumerate(tl["overlays"]):
        jobs.append({"comp": o["comp"], "props": o["props"], "frames": o["frames"], "alpha": True,
                     "out": os.path.abspath(os.path.join(W, "gfx", f"ov{i:02d}_{o['comp']}.mov"))})
    os.makedirs(os.path.join(W, "gfx"), exist_ok=True)
    jp = os.path.abspath(os.path.join(W, "gfx", "jobs.json"))
    json.dump(jobs, open(jp, "w"), indent=1)
    r = subprocess.run(["node", "render_many.mjs", jp, os.path.abspath(pub)], cwd=MOTION, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit("gfx failed:\n" + "\n".join(ln for ln in r.stdout.splitlines() if not ln.lstrip().startswith("at "))[-2000:])
    print(f"gfx: {len(jobs)} renders ok")


def shot_cmd(s, i, tl, a, W, sync, grade, shots_def, patch=None):
    fps = tl["fps"]
    n = s["f1"] - s["f0"]
    out = os.path.join(W, "shots", f"{i:04d}.mp4")
    if s["kind"] == "card":                     # a still: cover the frame, fade in from and out to the dark
        d = n / fps
        # stills (JPEG) are full-range BT.601: convert explicitly, via RGB, to BT.709 video range
        vf = ["scale=in_range=pc:in_color_matrix=bt601", "format=gbrp",
              "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos", "crop=1920:1080",
              "scale=out_color_matrix=bt709:out_range=tv", "format=yuv420p", f"fps={fps}",
              f"fade=t=in:st=0:d={s.get('fade_in', 0.5):.3f}:color={DARK}",
              f"fade=t=out:st={d - s.get('fade_out', 0.3):.3f}:d={s.get('fade_out', 0.3):.3f}:color={DARK}", "setsar=1"]
        return out, n, ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(fps), "-i", s["image"],
                        "-frames:v", str(n), "-vf", ",".join(vf)] + ENC + [out]
    if s["kind"] == "gap":
        return out, n, ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={DARK}:s=1920x1080:r={fps}",
                        "-frames:v", str(n)] + ENC + [out]
    if s["kind"] in ("intro", "outro"):
        return out, n, ["ffmpeg", "-v", "error", "-y", "-i", os.path.join(W, "gfx", f"{s['kind']}.mp4"), "-frames:v", str(n),
                        "-vf", f"fps={fps},format=yuv420p"] + ENC + [out]
    x, y, w, h = shots_def[s["shot"]]
    vf = [] if (w, h) == (1920, 1080) else [f"crop={w}:{h}:{x}:{y}", "scale=1920:1080:flags=lanczos"]
    vf += [f"fps={fps}", grade]
    if (w, h) != (1920, 1080):
        vf.append("cas=0.2")
    if s["kind"] == "cold":
        d = n / fps
        vf += [f"fade=t=in:st=0:d=0.12:color={DARK}", f"fade=t=out:st={d - 0.12:.3f}:d=0.12:color={DARK}"]
    tc = sync["a"] * s["src0"] + sync["b"]
    if patch:                                   # deflickered screen: same frame timing as the camera
        px, py = patch["roi"][:2]
        return out, n, ["ffmpeg", "-v", "error", "-y", "-ss", f"{tc:.4f}", "-i", a.video, "-ss", f"{tc:.4f}", "-i", patch["path"],
                        "-frames:v", str(n), "-an", "-filter_complex",
                        f"[0:v][1:v]overlay={px}:{py}:eof_action=pass," + ",".join(vf + ["setsar=1"]) + "[v]", "-map", "[v]"] + ENC + [out]
    return out, n, ["ffmpeg", "-v", "error", "-y", "-ss", f"{tc:.4f}", "-i", a.video, "-frames:v", str(n), "-an",
                    "-vf", ",".join(vf + ["setsar=1"])] + ENC + [out]


def shots(tl, a, W, sync, grade, shots_def):
    os.makedirs(os.path.join(W, "shots"), exist_ok=True)
    patch = None
    if a.patch:
        patch = dict(tebkit.read_json(os.path.splitext(a.patch)[0] + ".json"), path=a.patch)
        print(f"shots: deflicker patch {os.path.basename(a.patch)} at {patch['roi']}", flush=True)
    todo = []
    for i, s in enumerate(tl["shots"]):
        out, n, cmd = shot_cmd(s, i, tl, a, W, sync, grade, shots_def, patch)
        if os.path.exists(out) and nframes(out) == n:
            continue
        if s["kind"] in ("intro", "outro") and not os.path.exists(os.path.join(W, "gfx", f"{s['kind']}.mp4")):
            print(f"  {s['kind']} waits for gfx", flush=True)
            continue
        todo.append((out, n, cmd))
    print(f"shots: {len(tl['shots']) - len(todo)} done, {len(todo)} to encode", flush=True)

    def work(t):
        out, n, cmd = t
        run(cmd)
        got = nframes(out)
        if got != n:
            raise RuntimeError(f"{out}: {got} frames, wanted {n}")
        return out

    done = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for _ in ex.map(work, todo):
            done += 1
            if done % 25 == 0:
                print(f"  {done}/{len(todo)}", flush=True)


def concat(tl, W):
    lst = os.path.join(W, "shots.txt")
    with open(lst, "w") as f:
        for i in range(len(tl["shots"])):
            f.write(f"file '{os.path.abspath(os.path.join(W, 'shots', f'{i:04d}.mp4'))}'\n")
    base = os.path.join(W, "base.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])
    got = nframes(base)
    if got != tl["frames"]:
        sys.exit(f"concat: {got} frames, timeline has {tl['frames']}")
    print(f"concat: {got} frames ok")


def final(tl, a, W):
    fps = tl["fps"]
    base = os.path.join(W, "base.mp4")
    inputs, chains = ["-i", base], []
    cur = "[0:v]"
    for i, o in enumerate(tl["overlays"]):
        inputs += ["-threads", "2", "-i", os.path.join(W, "gfx", f"ov{i:02d}_{o['comp']}.mov")]  # few decoder threads: 17 ProRes inputs at 16 threads each buffer GBs of frames (8 GB box)
        t = o["f0"] / fps
        chains.append(f"[{i + 1}:v]setpts=PTS-STARTPTS+{t:.4f}/TB[o{i}]")
        chains.append(f"{cur}[o{i}]overlay=eof_action=pass:format=auto[v{i}]")
        cur = f"[v{i}]"
    chains.append(f"{cur}format=yuv420p[vout]")
    ai = len(tl["overlays"]) + 1
    enc = [e if e != "50" else "25" for e in ENC]          # closed GOP of half the frame rate for YouTube
    enc[enc.index("-cq") + 1] = "17"
    enc[enc.index("-maxrate") + 1] = "50M"
    enc[enc.index("-bufsize") + 1] = "100M"
    run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-i", a.audio, "-filter_complex", ";".join(chains),
         "-map", "[vout]", "-map", f"{ai}:a", "-r", str(fps)] + enc +
        ["-flags", "+cgop", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", "-shortest", a.out])
    print(f"final: {a.out}")


def gcc_phat(x, y, max_lag):
    n = len(x) + len(y)
    X, Y = np.fft.rfft(x, n), np.fft.rfft(y, n)
    R = X * np.conj(Y)
    cc = np.fft.irfft(R / (np.abs(R) + 1e-12), n)
    cc = np.concatenate([cc[-max_lag:], cc[: max_lag + 1]])
    return int(np.argmax(np.abs(cc))) - max_lag


def verify(tl, a, sync):
    sr = 16000
    fps = tl["fps"]
    problems = []
    got = nframes(a.out)
    if got != tl["frames"]:
        problems.append(f"{got} frames, timeline {tl['frames']}")
    m = mastering.measure(a.out)
    if abs(m["I"] + 14) > 0.5 or m["TP"] > -0.5:
        problems.append(f"loudness {m}")
    random.seed(7)
    mains = [s for s in tl["shots"] if s["kind"] == "main" and s["f1"] - s["f0"] > 10 * fps]
    lags = []
    for s in sorted(random.sample(mains, min(8, len(mains))), key=lambda s: s["f0"]):
        t_out = s["f0"] / fps + 2.0
        src = s["src0"] + 2.0
        cam = tebkit.load_audio(a.video, sr, start=sync["a"] * src + sync["b"], duration=6.0)
        fin = tebkit.load_audio(a.out, sr, start=t_out, duration=6.0)
        lag = gcc_phat(fin, cam, int(0.25 * sr)) / sr * 1000
        lags.append(round(lag, 1))
    if any(abs(v) > 20 for v in lags):
        problems.append(f"lip sync lags {lags} ms")
    res = {"frames": got, "loudness": m, "sync_lags_ms": lags,
           "verdict": "pass" if not problems else "fail: " + "; ".join(problems)}
    tebkit.write_json(os.path.splitext(a.out)[0] + ".qc.json", res)
    print(res["verdict"], "|", json.dumps({k: res[k] for k in ("frames", "loudness", "sync_lags_ms")}))


def main():
    ap = argparse.ArgumentParser()
    for k in ("timeline", "video", "sync", "grade", "framing", "audio", "workdir", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--logo", default="_shared/brand/logo/teb-logo-white.png")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--patch", help="deflickered screen patch from _tools/deflicker.py (its .json holds the ROI)")
    ap.add_argument("--steps", nargs="+", default=["gfx", "shots", "concat", "final", "verify"])
    a = ap.parse_args()
    tl, sync = tebkit.read_json(a.timeline), tebkit.read_json(a.sync)
    grade = tebkit.read_json(a.grade)["filter"]
    shots_def = tebkit.read_json(a.framing)["shots"]
    W = a.workdir
    os.makedirs(W, exist_ok=True)
    if "gfx" in a.steps:
        gfx(tl, a, W)
    if "shots" in a.steps:
        shots(tl, a, W, sync, grade, shots_def)
    if "concat" in a.steps:
        concat(tl, W)
    if "final" in a.steps:
        final(tl, a, W)
    if "verify" in a.steps:
        verify(tl, a, sync)


if __name__ == "__main__":
    main()
