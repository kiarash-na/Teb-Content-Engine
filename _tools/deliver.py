#!/usr/bin/env python3
"""Gather an episode's finished files into deliver/, measure each, and write the report's Delivered table.

    python _tools/deliver.py episodes/epNNN

Files are hard-linked (no extra disk); media that lives on D: (linked in by media_links.py) is symlinked, never copied. Every media file is measured (resolution, fps, duration,
loudness, true peak, size), so the table states what was checked, not what was intended. Files over
2 GB (the full episode) take loudness from their own <name>.qc.json instead of being read again.
Missing files are listed as missing; the script exits 1 if any are.
"""
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import master as mastering  # noqa: E402

PLATFORM = [
    (r"_cover\.jpg$", "post cover (upload with the video)"),
    (r"(^|/)ep\d+_youtube\.mp4$", "YouTube (full episode)"),
    (r"(^|/)ep\d+_youtube_final-\d+\.mp4$", "YouTube (full episode · upload this version)"),
    (r"youtube-final-\d+\.md$", "YouTube texts for this version"),
    (r"_spotify\.mp3$", "Spotify (upload)"),
    (r"_spotify\.wav$", "Spotify master (archive)"),
    (r"_trailer_9x16", "Instagram Reels, YouTube Shorts"),
    (r"_trailer_4x5", "LinkedIn"),
    (r"_trailer_16x9", "YouTube (trailer)"),
    (r"_reel-.*_9x16", "Instagram Reels"),
    (r"_reel-.*_4x5", "LinkedIn"),
    (r"thumbnail.*\.(jpg|png)$", "YouTube thumbnail"),
    (r"captions.*_final-\d+\.srt$", "YouTube captions for this version"),
    (r"captions.*_final-\d+\.vtt$", "web player captions for this version"),
    (r"captions.*\.srt$", "YouTube / Spotify captions"),
    (r"captions.*\.vtt$", "web player captions"),
    (r"copy\.md$", "all: titles, descriptions, posts"),
    (r"episode-page\.(md|json)$", "theenergybridge.eu episode page"),
    (r"report\.md$", "TEB: what we did"),
]


def spec(path):
    size = os.path.getsize(path)
    s = f"{size / 1e6:.1f} MB" if size > 1e6 else f"{size / 1e3:.0f} kB"
    if not re.search(r"\.(mp4|mp3|wav)$", path):
        if path.endswith((".jpg", ".png")):
            r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "json", path],
                                          stdout=subprocess.PIPE, text=True).stdout)["streams"][0]
            return f"{r['width']}×{r['height']}, {s}"
        return s
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,"
                                    "sample_rate,bit_rate:format=duration,bit_rate", "-of", "json", path],
                                   stdout=subprocess.PIPE, text=True).stdout)
    dur = float(pr["format"]["duration"])
    qc = os.path.splitext(path)[0] + ".qc.json"
    if size > 2e9 and os.path.exists(qc):
        # never stream a multi-GB file again just to measure it: on this 8 GB WSL box that filled the page
        # cache and locked the VM (2026-11-18). Its own verify step already measured it.
        m = json.load(open(qc))["loudness"]
    else:
        m = mastering.measure(path)
    parts = []
    v = next((x for x in pr["streams"] if x["codec_type"] == "video"), None)
    a = next((x for x in pr["streams"] if x["codec_type"] == "audio"), None)
    if v:
        parts.append(f"{v['width']}×{v['height']} {eval(v['r_frame_rate']):g} fps {v['codec_name'].upper()}")
    if a:
        br = a.get("bit_rate")
        parts.append(f"{a['codec_name'].upper()} {int(a['sample_rate']) / 1000:g} kHz" + (f" {int(br) // 1000}k" if br and a["codec_name"] != "pcm_s24le" else ""))
    mm, ss = divmod(round(dur), 60)
    parts.append(f"{mm}:{ss:02d}" if dur >= 60 else f"{dur:.1f} s")
    parts.append(f"{m['I']} LUFS, {m['TP']} dBTP")
    parts.append(s)
    return ", ".join(parts)


def wanted(E):
    """Every deliverable of episode folder E, as paths relative to E (also used by viewer.py)."""
    ep = os.path.basename(E.rstrip("/"))
    want = [f"05_video/{ep}_youtube.mp4", f"04_audio/{ep}_spotify.mp3", f"04_audio/{ep}_spotify.wav"]
    want += [f"05_video/{f}" for f in sorted(os.listdir(os.path.join(E, "05_video"))) if re.match(rf"{ep}_youtube_final-\d+\.mp4$", f)]
    want += [f"06_promos/final/{f}" for f in sorted(os.listdir(os.path.join(E, "06_promos/final"))) if f.endswith((".mp4", "_cover.jpg"))]
    want += [f"07_package/{f}" for f in sorted(os.listdir(os.path.join(E, "07_package")))
             if re.search(r"(thumbnail.*\.(jpg|png)|captions.*\.(srt|vtt)|copy\.md|youtube-final-\d+\.md|episode-page\.(md|json))$", f)]
    return want + ["report.md"]


def platform(rel):
    return next((p for rx, p in PLATFORM if re.search(rx, rel)), "")


def main():
    E = sys.argv[1].rstrip("/")
    D = os.path.join(E, "deliver")
    os.makedirs(D, exist_ok=True)
    want = wanted(E)
    rows, missing = [], []
    for rel in want:
        src = os.path.join(E, rel)
        if not os.path.exists(src):
            missing.append(rel)
            continue
        dst = os.path.join(D, os.path.basename(rel))
        if os.path.lexists(dst):
            os.remove(dst)
        if os.path.islink(src) or os.path.getsize(src) > 100e6:
            # media linked in from D: (media_links.py) stays there: a hard link can't cross drives, and a
            # fallback copy of a 15 GB file would land on C:, where the WSL disk lives
            os.symlink(os.path.realpath(src), dst)
        else:
            try:
                os.link(src, dst)
            except OSError:
                shutil.copyfile(src, dst)
        rows.append((os.path.basename(rel), platform(rel), spec(src)))
    table = "| File | Platform | Spec (measured) |\n|---|---|---|\n" + "\n".join(f"| `{f}` | {p} | {s} |" for f, p, s in rows)
    rp = os.path.join(E, "report.md")
    rep = open(rp, encoding="utf-8").read()
    head = rep[: rep.index("## Delivered")]
    rep = head + "## Delivered\nAll files are in `deliver/` (measured by `_tools/deliver.py`).\n\n" + table + "\n"
    open(rp, "w", encoding="utf-8").write(rep)
    if os.path.exists(os.path.join(D, "report.md")):
        os.remove(os.path.join(D, "report.md"))
    os.link(rp, os.path.join(D, "report.md"))
    print(table)
    if missing:
        print("missing:", ", ".join(missing))
        sys.exit(1)


if __name__ == "__main__":
    main()
