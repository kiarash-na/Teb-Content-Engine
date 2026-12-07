#!/usr/bin/env python3
"""Fill a designed cover template (photo circle + speech bubble) and export the YouTube thumbnail.

    _tools/py _tools/cover_fill.py --props episodes/epNNN/07_package/cover-<tag>.props.json \
        [--extract-from CAM.MP4 [--patch PATCH.mp4]]

The props file (paths from the workspace root) names the template, the measured circle and bubble,
the name and role lines, the photo (a square PNG kept next to the props) and where it came from.
--extract-from (re)cuts that photo from the camera: the frame at photo_source.at, the episode grade,
the deflicker patch if given, cropped square and scaled to the circle with Lanczos.
Renders the Remotion comp CoverFill and writes <out>_1920x1080.png and <out>_1280x720.jpg (< 2 MB, as
YouTube asks). Check the result at 320x180 too: that is how big most people see it.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOTION = os.path.join(ROOT, "_tools", "motion")


def extract(p, props_dir, cam, patch):
    src = p["photo_source"]
    x, y, size = src["crop"]
    side = int(round(2 * p["circle"]["r"] + 3))
    grade = tebkit.read_json(os.path.join(ROOT, src["grade"]))["filter"]
    vf = f"crop={size}:{size}:{x}:{y},{grade},scale={side}:{side}:flags=lanczos,cas=0.2,format=rgb24"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{src['at']:.3f}", "-i", cam]
    if patch:
        roi = tebkit.read_json(os.path.splitext(patch)[0] + ".json")["roi"]
        cmd += ["-ss", f"{src['at']:.3f}", "-i", patch, "-filter_complex", f"[0:v][1:v]overlay={roi[0]}:{roi[1]},{vf}[v]", "-map", "[v]"]
    else:
        cmd += ["-vf", vf]
    out = os.path.join(props_dir, p["photo"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(cmd + ["-frames:v", "1", out], check=True)
    print(f"photo: {out} ({side}x{side}) from {os.path.basename(cam)} at {src['at']} s" + (" with the deflicker patch" if patch else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--props", required=True)
    ap.add_argument("--extract-from", help="camera file to cut the photo from")
    ap.add_argument("--patch", help="deflicker patch for that camera file")
    a = ap.parse_args()
    p = tebkit.read_json(a.props)
    props_dir = os.path.dirname(os.path.abspath(a.props))
    if a.extract_from:
        extract(p, props_dir, a.extract_from, a.patch)
    with tempfile.TemporaryDirectory() as tmp:
        pub = os.path.join(tmp, "public")
        os.makedirs(pub)
        shutil.copy(os.path.join(ROOT, p["template"]), os.path.join(pub, "template.png"))
        shutil.copy(os.path.join(props_dir, p["photo"]), os.path.join(pub, "photo.png"))
        props = {k: p[k] for k in ("circle", "wipe", "text", "name", "role", "nameSize", "roleSize")}
        props.update(template="template.png", photo="photo.png")
        jobs = os.path.join(tmp, "jobs.json")
        json.dump([{"comp": "CoverFill", "props": props, "frames": 1}], open(jobs, "w"))
        r = subprocess.run(["node", "stills_many.mjs", jobs, pub, tmp, "0"], cwd=MOTION, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if r.returncode:
            sys.exit("render failed:\n" + r.stdout[-2000:])
        png = os.path.join(tmp, "00_CoverFill.png")
        out = os.path.join(ROOT, p["out"])
        shutil.copy(png, out + "_1920x1080.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-vf", "scale=1280:720:flags=lanczos", "-q:v", "2",
                        out + "_1280x720.jpg"], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-vf", "scale=320:180:flags=lanczos", "-q:v", "3",
                        os.path.join(tmp, "small.jpg")], check=True)
        check = os.path.join(props_dir, os.path.dirname(p["photo"]), "check_320x180.jpg")
        shutil.copy(os.path.join(tmp, "small.jpg"), check)
    for suffix in ("_1920x1080.png", "_1280x720.jpg"):
        print(f"{out}{suffix}: {os.path.getsize(out + suffix) / 1e6:.2f} MB")
    if os.path.getsize(out + "_1280x720.jpg") > 2e6:
        sys.exit("the JPG is over YouTube's 2 MB limit")


if __name__ == "__main__":
    main()
