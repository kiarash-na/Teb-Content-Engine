#!/usr/bin/env python3
"""Cut a reel's picture and sound: active-speaker reframing from the transcript, graded, captioned.

    python _tools/reel_cut.py --edl edl.json --id R1 --transcript transcript.json --video CAM.MP4 \
        --sync sync.json --grade grade.json --framing framing.json --voice voice_master.wav \
        --size 960x1280 --outdir DIR [--min-turn 0.6] [--min-shot 0.9] [--pad-in 0.2] [--pad-out 0.5]

Shots: each speaker turn of at least --min-turn seconds gets its seat crop (framing.json); shorter
interjections stay on the current speaker; shots under --min-shot merge into the previous one.
Cuts land 0.12 s before the first word of a turn (the eye leads the ear). One ffmpeg graph trims,
crops (Lanczos + CAS) and concatenates the shots at the camera frame rate.
Captions: the words in range relative to the clip, with speaker. Fillers ("uh-huh", "mm", "um")
are never captioned; "yeah", "okay", "oh" are left out only when they are a listener's whole
turn (a reaction, not content); a short echo (<= 2 words, < --min-turn) inside the other
speaker's sentence stays audible but is not captioned, so the sentence reads whole. Writes DIR/<id>.card.mp4, DIR/<id>.wav, DIR/<id>.json.
"""
import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

FILLER = {"uh-huh", "mm", "mhm", "mm-hmm", "hmm", "um", "uh", "ah"}          # never captioned
BACKCHANNEL = FILLER | {"oh", "yeah", "okay", "ok", "wow", "oof", "right"}   # dropped when a whole turn is only these


def norm(w):
    return re.sub(r"[^\w\-']", "", w.lower())


def main():
    ap = argparse.ArgumentParser()
    for k in ("edl", "id", "transcript", "video", "sync", "grade", "framing", "voice", "size", "outdir"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--fps", type=int, default=50)
    ap.add_argument("--min-turn", type=float, default=0.6)
    ap.add_argument("--min-shot", type=float, default=0.9)
    ap.add_argument("--pad-in", type=float, default=0.2)
    ap.add_argument("--pad-out", type=float, default=0.5)
    a = ap.parse_args()
    edl, sync = tebkit.read_json(a.edl), tebkit.read_json(a.sync)
    grade = tebkit.read_json(a.grade)["filter"]
    seats = tebkit.read_json(a.framing)["seats"]
    item = {x["id"]: x for x in edl["highlights"] + edl.get("trailer_bites", [])}[a.id]
    t0, t1 = item["t0"] - a.pad_in, item["t1"] + a.pad_out
    dur = t1 - t0
    words = [w for w in sorted(tebkit.read_json(a.transcript)["words"], key=lambda w: w["t"])
             if w["t"] >= t0 and w["end"] <= t1 + 0.05]

    # speaker turns -> shots
    turns = []
    for w in words:
        if turns and turns[-1]["speaker"] == w["speaker"] and w["t"] - turns[-1]["end"] < 1.0:
            turns[-1]["end"] = w["end"]
        else:
            turns.append({"speaker": w["speaker"], "start": w["t"], "end": w["end"]})
    shots = []
    for tr in turns:
        if tr["end"] - tr["start"] < a.min_turn and shots:
            continue
        s = max(0.0, tr["start"] - 0.12 - t0)
        if shots and shots[-1]["speaker"] == tr["speaker"]:
            continue
        shots.append({"speaker": tr["speaker"], "start": round(s * a.fps) / a.fps})
    shots[0]["start"] = 0.0
    merged = []
    for i, s in enumerate(shots):
        end = shots[i + 1]["start"] if i + 1 < len(shots) else dur
        if merged and end - s["start"] < a.min_shot:
            continue
        if merged and merged[-1]["speaker"] == s["speaker"]:
            continue
        merged.append(dict(s))
    for i, s in enumerate(merged):
        s["end"] = merged[i + 1]["start"] if i + 1 < len(merged) else round(dur * a.fps) / a.fps

    W, H = (int(v) for v in a.size.split("x"))
    tc = sync["a"] * t0 + sync["b"]
    parts, labels = [], []
    for i, s in enumerate(merged):
        x, y, w, h = seats[s["speaker"]]
        parts.append(f"[v{i}]trim=start={s['start']:.4f}:end={s['end']:.4f},setpts=PTS-STARTPTS,"
                     f"crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=lanczos,cas=0.35[s{i}]")
        labels.append(f"[s{i}]")
    graph = (f"[0:v]fps={a.fps},{grade},split={len(merged)}" + "".join(f"[v{i}]" for i in range(len(merged))) + ";" +
             ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(merged)}:v=1:a=0,format=yuv420p[out]")
    os.makedirs(a.outdir, exist_ok=True)
    out = os.path.join(a.outdir, f"{a.id}.card.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tc:.3f}", "-i", a.video, "-t", f"{dur:.3f}",
                    "-filter_complex", graph, "-map", "[out]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", a.voice,
                    "-af", f"afade=t=in:d=0.04,afade=t=out:st={dur - 0.3:.3f}:d=0.3", "-ar", "48000", "-c:a", "pcm_s16le",
                    os.path.join(a.outdir, f"{a.id}.wav")], check=True)

    # speaker runs: a run made only of backchannels is the listener reacting, not content
    run_id, r = [], 0
    for i, w in enumerate(words):
        if i and w["speaker"] != words[i - 1]["speaker"]:
            r += 1
        run_id.append(r)
    only_bc = {k: all(norm(w["word"]) in BACKCHANNEL for w, rr in zip(words, run_id) if rr == k) for k in set(run_id)}
    # an echo inside the other speaker's sentence (<= 2 words, < min-turn) stays audible, not captioned
    runs = {}
    for w, k in zip(words, run_id):
        runs.setdefault(k, []).append(w)
    echo = {k for k, ws in runs.items() if 0 < k < r and len(ws) <= 2 and ws[-1]["end"] - ws[0]["t"] < a.min_turn
            and runs[k - 1][0]["speaker"] == runs[k + 1][0]["speaker"] != ws[0]["speaker"]}
    caps = []
    for i, w in enumerate(words):
        n = norm(w["word"])
        if n in FILLER or (n in BACKCHANNEL and only_bc[run_id[i]]) or run_id[i] in echo:
            continue
        caps.append({"text": w["word"], "start": round(w["t"] - t0, 3), "end": round(w["end"] - t0, 3),
                     "speaker": w["speaker"]})
    meta = {"id": a.id, "src_t0": round(t0, 3), "src_t1": round(t1, 3), "duration": round(dur, 3),
            "hook": item.get("hook on screen", ""), "shots": merged, "words": caps,
            "dropped": [w["word"] for w in words if not any(c["start"] == round(w["t"] - t0, 3) and c["text"] == w["word"] for c in caps)]}
    tebkit.write_json(os.path.join(a.outdir, f"{a.id}.json"), meta)
    print(f"{a.id}: {dur:.2f} s, {len(merged)} shots " +
          " ".join(f"{s['speaker'][0]}@{s['start']:.2f}" for s in merged) +
          f", {len(caps)} caption words, dropped {meta['dropped']}")


if __name__ == "__main__":
    main()
