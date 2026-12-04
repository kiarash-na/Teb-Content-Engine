#!/usr/bin/env python3
"""Build Remotion trailer props (one per format) from a short beat-indexed script.

    python _tools/trailer_props.py --script trailer.script.json --beats TRACK.beats.json \
        --clips DIR/clips --public DIR --out DIR [--formats 9x16 4x5 16x9]

The script holds scenes in beat indices (beat 0 = the trailer's first downbeat), bite clip ids
and the text. This script picks the music start (the downbeat `lead_bars` bars before the first
drop at or after `drop_after_s`), converts the track's beat grid to trailer time, fills each
bite's duration and captions from DIR/clips/<id>.json, sets the music levels from the track's
loudness, and writes trailer-<format>.props.json. It also stages the public dir (logo, music).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402
from reel_props import people as read_people  # noqa: E402


def lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    return float(r[r.rfind("Summary:"):].split("I:")[1].split()[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--beats", required=True)
    ap.add_argument("--clips", required=True)
    ap.add_argument("--public", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--formats", nargs="+", default=["9x16", "4x5", "16x9"])
    ap.add_argument("--people", default="_shared/people")
    args = ap.parse_args()
    ppl = read_people(args.people)
    sc = tebkit.read_json(args.script)
    bm = tebkit.read_json(args.beats)
    beats = [b["t"] for b in bm["beats"]]
    downs = bm["downbeats"]
    drop = min((d["t"] for d in bm["drops"] if d["t"] >= sc.get("drop_after_s", 8)), default=downs[4])
    k = min(range(len(downs)), key=lambda i: abs(downs[i] - drop))
    start = downs[max(0, k - sc.get("lead_bars", 2))]
    tb = [round(b - start, 4) for b in beats if b >= start - 1e-3]
    td = [round(d - start, 4) for d in downs if d >= start - 1e-3]

    scenes = []
    for s in sc["scenes"]:
        s = dict(s)
        if s["type"] == "bite":
            meta = tebkit.read_json(os.path.join(args.clips, f"{s['clip']}.json"))
            s["duration"] = meta["duration"]
            s["words"] = [{"text": w["text"], "start": w["start"], "end": w["end"]} for w in meta["words"]]
            spk = max({w["speaker"] for w in meta["words"]}, key=lambda k: sum(w["end"] - w["start"] for w in meta["words"] if w["speaker"] == k))
            if spk in ppl:
                s["speaker"] = ppl[spk]           # shown beside the card in 16:9
        scenes.append(s)
    last_b = max(s["b1"] for s in scenes)
    dur = tb[int(last_b)] + sc.get("tail_s", 1.5)

    # stage the public dir: music + logo (downscaled once)
    os.makedirs(os.path.join(args.public, "music"), exist_ok=True)
    os.makedirs(os.path.join(args.public, "logo"), exist_ok=True)
    mdst = os.path.join(args.public, "music", "trailer.wav")
    if os.path.islink(mdst):
        os.remove(mdst)                       # Remotion's bundler does not follow symlinks
    if not os.path.exists(mdst):
        try:
            os.link(sc["music"], mdst)
        except OSError:
            shutil.copyfile(sc["music"], mdst)
    ldst = os.path.join(args.public, "logo", "teb-logo-white.png")
    if not os.path.exists(ldst):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", sc["logo"], "-vf", "scale=1200:-1:flags=lanczos", ldst], check=True)

    L = lufs(sc["music"])
    solo = 10 ** ((sc.get("music_solo_lufs", -17) - L) / 20)
    under = solo * 10 ** (-sc.get("duck_db", 14) / 20)
    os.makedirs(args.out, exist_ok=True)
    for fmt in args.formats:
        props = {"format": fmt, "fps": sc.get("fps", {}).get(fmt, 50), "duration": round(dur, 3),
                 "logo": "logo/teb-logo-white.png",
                 "music": {"src": "music/trailer.wav", "from": round(start, 4), "solo": round(solo, 4),
                           "under": round(under, 4), "fadeOut": sc.get("tail_s", 1.5) + 0.5},
                 "beats": tb[: int(last_b) + 12], "downbeats": [d for d in td if d <= dur + 3],
                 "flashBeats": sc.get("flash_beats", []), "scenes": scenes}
        tebkit.write_json(os.path.join(args.out, f"trailer-{fmt}.props.json"), props)
    print(f"music from {start:.3f} s (drop {drop:.2f} s is beat {round((drop - start) / (tb[1] - tb[0]))}), "
          f"duration {dur:.2f} s, {len(scenes)} scenes, music {L:.1f} LUFS -> solo x{solo:.3f}, under x{under:.3f}")


if __name__ == "__main__":
    main()
