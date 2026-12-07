#!/usr/bin/env python3
"""Hand-over package: one clean folder with the finals, the raw files, before/after material and the viewer.

    _tools/py _tools/package.py episodes/epNNN --dest /mnt/d/TEB_S2E17_Title [--dry-run]

Layout:  00_OPEN_ME.html                    the viewer (team version: no internal review notes)
         01_finals/<full-episode|trailers|reels|thumbnail|subtitles|texts>/
         01_finals/full-episode-final-N/      a later version: video, thumbnail, subtitles, YouTube texts
         02_raw/<camera|audio>/             verbatim copies of raw/
         03_before-after/<picture|audio>/   compare stills and the A/B audio
Run deliver.py and compare_stills.py first. Copies are resumable (a file with the same size and
sample hashes is skipped) and keep the page cache small (posix_fadvise DONTNEED per chunk): streaming
tens of GB through the cache once locked this 8 GB WSL VM. Every copy is checked (size + head/middle/
tail hashes), and every link in the written viewer must resolve inside the package.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deliver  # noqa: E402
import viewer  # noqa: E402

CHUNK = 32 << 20


def finals_dir(name):
    v = re.search(r"(?:_|^youtube-)(final-\d+)", name)
    if v:                                   # a later version: video, thumbnail, subtitles and texts in one folder
        return f"full-episode-{v.group(1)}"
    if re.search(r"^ep\d+_(youtube\.mp4|spotify\.(mp3|wav))$", name):
        return "full-episode"
    if "_trailer_" in name:
        return "trailers"
    if "_reel-" in name:
        return "reels"
    if "thumbnail" in name:
        return "thumbnail"
    if "captions" in name:
        return "subtitles"
    return "texts"


def plan(E):
    """Absolute source path -> path inside the package (files), plus the directory mappings."""
    files, dirs = {}, {}
    D = os.path.join(E, "deliver")
    for rel in deliver.wanted(E):
        n = os.path.basename(rel)
        files[os.path.join(D, n)] = f"01_finals/{finals_dir(n)}/{n}"
    dirs[D] = "01_finals"
    for d, _, fs in os.walk(os.path.join(E, "raw")):
        for f in fs:
            sub = "camera" if f.lower().endswith((".mp4", ".xml")) else "audio"
            files[os.path.join(d, f)] = f"02_raw/{sub}/{f}"
    dirs[os.path.join(E, "raw")] = "02_raw"
    for p in sorted(glob.glob(os.path.join(E, "07_package/compare/*.jpg"))):
        files[p] = f"03_before-after/picture/{os.path.basename(p)}"
    for p in sorted(glob.glob(os.path.join(E, "04_audio/ab/*.wav"))):
        files[p] = f"03_before-after/audio/{os.path.basename(p)}"
    return {os.path.abspath(k): v for k, v in files.items()}, {os.path.abspath(k): v for k, v in dirs.items()}


def sample_hash(path):
    size = os.path.getsize(path)
    h = hashlib.sha256(str(size).encode())
    with open(path, "rb") as f:
        for off in sorted({0, max(0, size // 2 - (4 << 20)), max(0, size - (8 << 20))}):
            f.seek(off)
            h.update(f.read(8 << 20))
            try:
                os.posix_fadvise(f.fileno(), off, 8 << 20, os.POSIX_FADV_DONTNEED)
            except OSError:
                pass
    return h.hexdigest()


def copy(src, dst):
    tmp = dst + ".part"
    t0, done = time.time(), 0
    with open(src, "rb", buffering=0) as fi, open(tmp, "wb", buffering=0) as fo:
        while True:
            b = fi.read(CHUNK)
            if not b:
                break
            fo.write(b)
            os.posix_fadvise(fi.fileno(), done, len(b), os.POSIX_FADV_DONTNEED)
            done += len(b)
            if done % (16 * CHUNK) < CHUNK:                       # every ~512 MB: flush and drop our pages
                os.fsync(fo.fileno())
                try:
                    os.posix_fadvise(fo.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
                except OSError:
                    pass
        os.fsync(fo.fileno())
    os.replace(tmp, dst)
    return done / max(time.time() - t0, 1e-3) / 1e6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--dest", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    E = os.path.abspath(a.episode.rstrip("/"))
    files, dirs = plan(E)
    total = sum(os.path.getsize(s) for s in files)
    print(f"{len(files)} files, {total / 1e9:.1f} GB -> {a.dest}", flush=True)
    if a.dry_run:
        for s, d in sorted(files.items(), key=lambda x: x[1]):
            print(f"  {d}  ({os.path.getsize(s) / 1e6:.1f} MB)")
        return
    done = 0
    for s, d in sorted(files.items(), key=lambda x: os.path.getsize(x[0])):   # small first: the viewer works early
        dst = os.path.join(a.dest, d)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        size = os.path.getsize(s)
        if os.path.exists(dst) and os.path.getsize(dst) == size and sample_hash(dst) == sample_hash(s):
            state = "already there"
        else:
            state = f"copied at {copy(s, dst):.0f} MB/s"
        done += size
        print(f"[{100 * done / total:5.1f}%] {d}  {size / 1e6:.1f} MB  {state}", flush=True)

    def loc(path):
        p = os.path.abspath(path)
        if p in files:
            return files[p]
        if p in dirs:
            return dirs[p]
        raise KeyError(f"not in the package: {path}")

    out = os.path.join(a.dest, "00_OPEN_ME.html")
    data = viewer.build([E], out, loc=loc, team=True)
    # verify: sizes + sample hashes, and every link the viewer uses
    bad = [d for s, d in files.items() if os.path.getsize(os.path.join(a.dest, d)) != os.path.getsize(s)
           or sample_hash(os.path.join(a.dest, d)) != sample_hash(s)]
    e = data["episodes"][0]
    links = [f["path"] for f in e["files"]] + [r["path"] for r in e["raw"]] + [x for p in e["ab"] for x in (p["before"], p["after"])]
    links += [x for c in e["compare"] for x in (c["before"], c["after"])] + [e["folder"], e["rawFolder"]]
    dead = [p for p in links if not os.path.exists(os.path.join(a.dest, p))]
    stray = [os.path.relpath(os.path.join(r, f), a.dest) for r, _, fs in os.walk(a.dest) for f in fs
             if f.endswith(".part") or (os.path.relpath(os.path.join(r, f), a.dest) not in set(files.values()) | {"00_OPEN_ME.html"})]
    print(f"verify: {len(files) - len(bad)}/{len(files)} copies match, {len(links) - len(dead)}/{len(links)} viewer links resolve"
          + (f", stray files: {stray}" if stray else "") + (f", BAD: {bad}" if bad else "") + (f", DEAD: {dead}" if dead else ""))
    sys.exit(1 if bad or dead else 0)


if __name__ == "__main__":
    main()
