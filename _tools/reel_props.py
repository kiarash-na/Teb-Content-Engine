#!/usr/bin/env python3
"""Build Remotion reel props (9x16 for Instagram, 4x5 for LinkedIn) from a reel_cut.py output.

    python _tools/reel_props.py --cut DIR/R1.json --people _shared/people --public DIR \
        --kicker "THE ENERGY BRIDGE · S2E17" --title "The *real* price of AI" --tag S2E17 --out DIR \
        [--hook "Your $20 AI plan costs about $500 to run."] [--end-card 2.6]

Hook styling: **x** marks gold, _x_ marks the accent italic; with no marks, the largest money or
number token is gold (brand rule: gold only on the key number). The gold word pulses when it is
said in the clip. Speaker names and roles come from each person card's "Lower third:" line.
The public dir gets reels/<id>.card.mp4 and .wav (hard links) and the white logo.
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402


def people(folder):
    out = {}
    for p in glob.glob(os.path.join(folder, "*.md")):
        txt = open(p, encoding="utf-8").read()
        m = re.search(r"\*\*Lower third:\*\*\s*(.+)", txt)
        if not m:
            continue
        name, _, role = m.group(1).strip().partition(", ")
        first = os.path.basename(p).split("-")[0]
        out[first] = {"name": name, "role": role}
    return out


def hook_words(text):
    toks = re.findall(r"\*\*.+?\*\*|_.+?_|\S+", text)
    words = []
    for tk in toks:
        if tk.startswith("**"):
            words.append({"text": tk[2:-2], "style": "gold"})
        elif tk.startswith("_") and tk.endswith("_") and len(tk) > 2:
            words.append({"text": tk[1:-1], "style": "accent"})
        else:
            words.append({"text": tk})
    if not any(w.get("style") == "gold" for w in words):
        val = lambda s: float(re.sub(r"[^\d.]", "", s) or 0)  # noqa: E731
        nums = [w for w in words if re.search(r"\d", w["text"])]
        if nums:
            max(nums, key=lambda w: val(w["text"]))["style"] = "gold"
    return words


def link(src, dst):
    if os.path.abspath(src) == os.path.abspath(dst):
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.lexists(dst):
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", required=True)
    ap.add_argument("--people", required=True)
    ap.add_argument("--public", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kicker", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--hook")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--cta", default="Full episode · YouTube & Spotify")
    ap.add_argument("--logo", default="_shared/brand/logo/teb-logo-white.png")
    ap.add_argument("--end-card", type=float, default=2.6)
    a = ap.parse_args()
    cut = tebkit.read_json(a.cut)
    cid = cut["id"]
    d = os.path.dirname(a.cut)
    link(os.path.join(d, f"{cid}.card.mp4"), os.path.join(a.public, "reels", f"{cid}.card.mp4"))
    link(os.path.join(d, f"{cid}.wav"), os.path.join(a.public, "reels", f"{cid}.wav"))
    logo = os.path.join(a.public, "logo", "teb-logo-white.png")
    if not os.path.exists(logo):
        os.makedirs(os.path.dirname(logo), exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.logo, "-vf", "scale=1200:-1:flags=lanczos", logo], check=True)

    hook = hook_words(a.hook or cut["hook"])
    gold = [h["text"] for h in hook if h.get("style") == "gold"]
    digits = lambda s: re.sub(r"[^\d]", "", s)  # noqa: E731
    emphasis = []
    for g in gold:
        hit = next((w for w in cut["words"] if digits(w["text"]) and digits(w["text"]) == digits(g)), None)
        if hit:
            emphasis.append({"word": g, "t": hit["start"]})
    ppl = people(a.people)
    spk = sorted({s["speaker"] for s in cut["shots"]} | {w["speaker"] for w in cut["words"]})
    missing = [s for s in spk if s not in ppl]
    if missing:
        sys.exit(f"no person card with a 'Lower third:' line for {missing}")
    title = re.findall(r"\*[^*]+\*|[^\s*]+", a.title)
    subtitle = a.subtitle or " × ".join(ppl[s]["name"] for s in spk)
    os.makedirs(a.out, exist_ok=True)
    for fmt, fps in (("9x16", 50), ("4x5", 25)):
        props = {"format": fmt, "fps": fps, "clip": cid, "clipDuration": cut["duration"], "endCard": a.end_card,
                 "hook": hook, "kicker": a.kicker, "words": cut["words"], "shots": cut["shots"],
                 "speakers": {s: ppl[s] for s in spk}, "emphasis": emphasis,
                 "end": {"title": title, "subtitle": subtitle, "cta": a.cta, "tag": a.tag},
                 "logo": "logo/teb-logo-white.png"}
        tebkit.write_json(os.path.join(a.out, f"reel-{cid}-{fmt}.props.json"), props)
    print(f"{cid}: hook {' '.join(h['text'] + ('*' if h.get('style') else '') for h in hook)} | "
          f"emphasis {emphasis} | speakers {spk} | {cut['duration'] + a.end_card:.2f} s")


if __name__ == "__main__":
    main()
