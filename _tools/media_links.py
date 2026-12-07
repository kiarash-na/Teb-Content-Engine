#!/usr/bin/env python3
"""Link an episode's media back into its folder from where it lives now (the hand-over package on D:).

    python3 _tools/media_links.py episodes/epNNN --package /mnt/d/TEB_S2E<nn>_<Title> [--dry-run]

Media never goes into git, and on this machine it lives on D: (the WSL disk sits on a nearly full C:).
After a fresh clone or a clean-up the episode folder has the cards and texts but no media, so
deliver.py, viewer.py and package.py would see the finals as missing. This makes a symlink at each
file's working place, pointing at the package copy: the full episode (and later versions) in
05_video/, the Spotify files in 04_audio/, trailers and reels in 06_promos/final/, thumbnails in
07_package/, the A/B clips in 04_audio/ab/, and the raw files in raw/ (at the path the card's raw inventory gives). It never
replaces a real file, and raw/ stays verbatim: a link is not an edit. Paths in git stay relative.
"""
import argparse
import glob
import os
import re


def card_paths(E):
    """Raw file name -> its path inside raw/, from the card's raw inventory table."""
    txt = open(os.path.join(E, "CONTEXT.md"), encoding="utf-8").read()
    return {os.path.basename(m): m for m in re.findall(r"^\| `([^`]+)` \|", txt, re.M)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--package", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    E = os.path.abspath(a.episode.rstrip("/"))
    P = os.path.abspath(a.package)
    ep = os.path.basename(E)
    inv = card_paths(E)
    plan = []
    for f in glob.glob(os.path.join(P, "01_finals", "full-episode*", "*")):
        n = os.path.basename(f)
        if re.match(rf"{ep}_youtube(_final-\d+)?\.mp4$", n):
            plan.append((f, os.path.join(E, "05_video", n)))
        elif re.match(rf"{ep}_spotify\.(mp3|wav)$", n):
            plan.append((f, os.path.join(E, "04_audio", n)))
    for f in glob.glob(os.path.join(P, "01_finals", "trailers", "*.mp4")) + glob.glob(os.path.join(P, "01_finals", "reels", "*.mp4")):
        plan.append((f, os.path.join(E, "06_promos", "final", os.path.basename(f))))
    for f in glob.glob(os.path.join(P, "01_finals", "thumbnail", "*")):           # the big PNG stays out of git
        plan.append((f, os.path.join(E, "07_package", os.path.basename(f))))
    for f in glob.glob(os.path.join(P, "03_before-after", "audio", "*.wav")):
        plan.append((f, os.path.join(E, "04_audio", "ab", os.path.basename(f))))
    for f in glob.glob(os.path.join(P, "02_raw", "*", "*")):
        n = os.path.basename(f)
        plan.append((f, os.path.join(E, "raw", inv.get(n, n))))
    made = kept = 0
    for src, dst in sorted(plan, key=lambda x: x[1]):
        if os.path.lexists(dst):
            kept += 1
            continue
        print(f"{'would link' if a.dry_run else 'link'} {os.path.relpath(dst, E)} -> {src}")
        if not a.dry_run:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.symlink(src, dst)
        made += 1
    print(f"{made} links {'to make' if a.dry_run else 'made'}, {kept} already in place ({len(plan)} media files in the package)")


if __name__ == "__main__":
    main()
