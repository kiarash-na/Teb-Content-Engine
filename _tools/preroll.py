#!/usr/bin/env python3
"""Open a finished long-form with a card (a still with a music sting) and carry everything that shifts.

    _tools/py _tools/preroll.py --episode episodes/epNNN --card IMG --tag final-2 --audio AUDIO.wav \
        --audio-out OUT.wav --bed BED.wav [--seconds 6.24] [--fade-in 2.0] [--fade-out 0.3] \
        [--bed-from 0] [--lower-third LowerThirdTEB] [--only timeline audio captions copy]

Reads 05_video/timeline.json and writes 05_video/timeline.<tag>.json: the card is the first shot and
everything after it moves later by the card's length (shots, overlays, marks, chapters; the first
chapter stays at 00:00, as YouTube requires). --lower-third swaps the name-tag template. Also writes:
- OUT.wav: the YouTube audio with the sting in front. The sting is the bed from --bed-from, set to the
  loudness of the intro bed in the same master (measured on its solo part), fading in over 0.4 s and
  out over the card's last 0.5 s, so the cold open still starts on its own. True peak <= -1 dBTP.
- 07_package/ep{NNN}_captions_en_<tag>.srt and .vtt, shifted.
- 07_package/youtube-<tag>.md: copy.md's YouTube section with every chapter stamp (and any other
  stamp in it) moved, and the upload file names switched to the <tag> versions.
--only reruns some steps (e.g. `--only copy` after copy.md changed); --audio, --audio-out and --bed
are needed only for the audio step.
TEB's S2E19 (youtu.be/5W9sb2mz0VI) opens this way: about 2 s fade-in, 4 s hold, music under it.
"""
import argparse
import os
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import master as mastering  # noqa: E402
import tebkit  # noqa: E402

SR = 48000


def ebur(path, start=None, dur=None):
    cmd = ["ffmpeg", "-nostats", "-hide_banner"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}", "-t", f"{dur:.3f}"]
    cmd += ["-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    tail = r[r.rfind("Summary:"):]
    get = lambda k: float(tail.split(k)[1].split()[0])  # noqa: E731
    return {"I": get("I:"), "TP": get("Peak:")}


def shift_stamp(m, off):
    """Shift a caption timestamp match (h, m, s, ms, separator) by off seconds."""
    h, mi, s, ms, sep = int(m[1]), int(m[2]), int(m[3]), int(m[4]), m[0][8]
    t = max(0.0, h * 3600 + mi * 60 + s + ms / 1000 + off)
    h, rem = divmod(int(round(t * 1000)), 3600000)
    mi, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{mi:02d}:{s:02d}{sep}{ms:03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--card", required=True, help="the still, as a path from the workspace root")
    ap.add_argument("--tag", required=True, help="version tag for every output name, e.g. final-2")
    ap.add_argument("--audio", help="the episode's YouTube audio master")
    ap.add_argument("--audio-out")
    ap.add_argument("--bed", help="music for the sting (the podcast intro/outro bed)")
    ap.add_argument("--bed-from", type=float, default=0.0)
    ap.add_argument("--seconds", type=float, default=6.24)
    ap.add_argument("--fade-in", type=float, default=2.0)
    ap.add_argument("--fade-out", type=float, default=0.3)
    ap.add_argument("--lower-third", help="name-tag template to use instead of LowerThird")
    ap.add_argument("--only", nargs="+", choices=["timeline", "audio", "captions", "copy"], default=["timeline", "audio", "captions", "copy"])
    a = ap.parse_args()
    if "audio" in a.only and not (a.audio and a.audio_out and a.bed):
        ap.error("the audio step needs --audio, --audio-out and --bed")
    E = a.episode.rstrip("/")
    ep = os.path.basename(E)
    tl = tebkit.read_json(os.path.join(E, "05_video/timeline.json"))
    fps = tl["fps"]
    n = int(round(a.seconds * fps))
    off = n / fps                                   # exact: a whole number of frames

    # 1. timeline
    new = dict(tl)
    new["shots"] = [{"f0": 0, "f1": n, "kind": "card", "image": a.card, "fade_in": a.fade_in, "fade_out": a.fade_out}]
    new["shots"] += [dict(s, f0=s["f0"] + n, f1=s["f1"] + n) for s in tl["shots"]]
    new["overlays"] = []
    for o in tl["overlays"]:
        o = dict(o, f0=o["f0"] + n)
        if a.lower_third and o["comp"] == "LowerThird":
            o["comp"] = a.lower_third
        new["overlays"].append(o)
    new["frames"] = tl["frames"] + n
    new["duration"] = round(new["frames"] / fps, 6)
    new["marks"] = dict({k: v + off for k, v in tl["marks"].items()}, card_end=off)
    new["chapters"] = [dict(c, t=round(c["t"] + off, 2) if i else 0.0, stamp=tebkit.mmss(c["t"] + off) if i else "00:00")
                       for i, c in enumerate(tl["chapters"])]
    new["preroll"] = {"frames": n, "seconds": off, "card": a.card, "from": "timeline.json", "tag": a.tag}
    tl_out = os.path.join(E, f"05_video/timeline.{a.tag}.json")
    if "timeline" in a.only:
        tebkit.write_json(tl_out, new)
        print(f"timeline: {tl_out}: {new['frames']} frames ({tl['frames']} + {n} card), "
              f"{sum(o['comp'] == a.lower_third for o in new['overlays']) if a.lower_third else 0} name tags -> {a.lower_third}")
    if "audio" in a.only:
        sting_audio(a, tl, off)
    K = os.path.join(E, "07_package")
    if "captions" in a.only:
        shift_captions(K, ep, a.tag, off)
    if "copy" in a.only:
        youtube_copy(K, ep, a.tag, off, tl, new)


def sting_audio(a, tl, off):
    """2. audio: sting at the intro bed's loudness, then the master unchanged."""
    mk = tl["marks"]
    solo = (mk["intro_start"] + 0.2, mk["main_start"] - 0.7)          # the bed alone, before it ducks
    target = ebur(a.audio, solo[0], solo[1] - solo[0])["I"]
    bed = tebkit.load_audio(a.bed, SR, mono=False, start=a.bed_from, duration=off)
    if bed.shape[1] == 1:
        bed = np.repeat(bed, 2, axis=1)
    m = len(bed)
    want = int(round(off * SR))
    bed = np.pad(bed, ((0, max(0, want - m)), (0, 0)))[:want]
    t = np.arange(want) / SR
    env = np.clip(t / 0.4, 0, 1) * np.clip((off - t) / 0.5, 0, 1)
    work = os.path.dirname(os.path.abspath(a.audio_out))
    raw = os.path.join(work, f"sting_{a.tag}_raw.wav")
    sting = os.path.join(work, f"sting_{a.tag}.wav")
    lvl_from = (0.5, off - 0.6)                                         # the sting's full-level part
    tmp = os.path.join(work, f"sting_{a.tag}_flat.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", tmp],
                   input=bed.astype(np.float32).tobytes(), check=True)
    have = ebur(tmp, lvl_from[0], lvl_from[1] - lvl_from[0])["I"]
    gain = 10 ** ((target - have) / 20)
    x = (bed * env[:, None] * gain).astype(np.float32)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", raw],
                   input=x.tobytes(), check=True)
    lim = 10 ** (-1.3 / 20)                                             # 4x oversampled true-peak limiter, as in master.py
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                    f"aresample=192000,alimiter=limit={lim:.5f}:attack=2:release=80:level=false:latency=1,aresample={SR}",
                    "-c:a", "pcm_s24le", "-ar", str(SR), sting], check=True)
    st = ebur(sting, lvl_from[0], lvl_from[1] - lvl_from[0])
    os.remove(tmp)
    os.remove(raw)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", sting, "-i", a.audio, "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1",
                    "-c:a", "pcm_s24le", "-ar", str(SR), a.audio_out], check=True)
    dur_in = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.audio],
                                  stdout=subprocess.PIPE, text=True).stdout)
    dur_out = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.audio_out],
                                   stdout=subprocess.PIPE, text=True).stdout)
    tot = mastering.measure(a.audio_out)
    print(f"audio: {a.audio_out}: intro bed {target:.1f} LUFS, sting {st['I']:.1f} LUFS / {st['TP']:.1f} dBTP; "
          f"whole {tot['I']} LUFS / {tot['TP']} dBTP; {dur_out - dur_in:+.4f} s (card {off:.4f} s)")
    if abs((dur_out - dur_in) - off) > 0.001:
        sys.exit("audio length does not match the card: lip sync would drift")



def shift_captions(K, ep, tag, off):
    """3. captions, shifted by the card."""
    for ext in ("srt", "vtt"):
        src = os.path.join(K, f"{ep}_captions_en.{ext}")
        txt = open(src, encoding="utf-8").read()
        out = re.sub(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})", lambda mm: shift_stamp(mm, off), txt)
        open(os.path.join(K, f"{ep}_captions_en_{tag}.{ext}"), "w", encoding="utf-8").write(out)
    print(f"captions: {ep}_captions_en_{tag}.srt/.vtt shifted by {off:.2f} s")


def youtube_copy(K, ep, tag, off, tl, new):
    """4. YouTube copy: chapter stamps and file names."""
    copy = open(os.path.join(K, "copy.md"), encoding="utf-8").read()
    sec = re.search(r"^## YouTube: full episode\n.*?(?=^## )", copy, re.S | re.M).group(0)
    old_to_new = {c["stamp"]: nc["stamp"] for c, nc in zip(tl["chapters"], new["chapters"])}

    def restamp(mm):
        s = mm.group(0)
        if s in old_to_new:
            return old_to_new[s]
        mi, se = map(int, s.split(":"))
        return tebkit.mmss(mi * 60 + se + off)
    sec = re.sub(r"(?<![\d:])\d{2}:\d{2}(?![\d:])", restamp, sec)
    # the JPG: cover_fill.py keeps it under YouTube's 2 MB; a photo-filled 1920x1080 PNG usually isn't
    sec = re.sub(r"^- Thumbnail: .*$", f"- Thumbnail: `{ep}_thumbnail_youtube_{tag}_1280x720.jpg` (YouTube takes up to 2 MB; "
                 f"the 1920×1080 PNG next to it is the master).", sec, flags=re.M)
    sec = sec.replace(f"{ep}_captions_en.srt", f"{ep}_captions_en_{tag}.srt")
    label = tag.replace("-", " ")
    sec = sec.replace("## YouTube: full episode\n", f"## YouTube: full episode, {label}\n\nEverything to upload the {label} "
                      f"version. Same title and texts as the first version; every timestamp is {off:.2f} s later (the opening "
                      f"card), and the thumbnail and subtitle files are the {label} ones.\n", 1)
    out = os.path.join(K, f"youtube-{tag}.md")
    head = (f"---\ntype: copy\nepisode: {ep}\nversion: {tag}\nstatus: generated  # by _tools/preroll.py from copy.md; "
            f"edit copy.md and rerun, not this file\n---\n\n")
    open(out, "w", encoding="utf-8").write(head + sec.rstrip() + "\n")
    moved = [f"{c['stamp']}→{nc['stamp']}" for c, nc in zip(tl["chapters"], new["chapters"])][1:4]
    print(f"copy: {out} (chapters {', '.join(moved)}, ...)")


if __name__ == "__main__":
    main()
