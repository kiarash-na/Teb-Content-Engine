#!/usr/bin/env python3
"""Build 00_OPEN_ME.html at the workspace root: one branded page to watch, read and copy every deliverable.

    _tools/py _tools/viewer.py [episodes/epNNN ...]      (default: every episode with a deliver/ folder)

Media play from each episode's deliver/ folder (relative links, so the page works from Windows via
\\\\wsl.localhost\\... or anywhere the folder is copied with it). Copy, report, episode page and the
edit-plan flags are rendered from their markdown; every fenced box in copy.md gets a Copy button.
The page is self-contained apart from Google Fonts (falls back to system fonts offline).
"""
import base64
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime

import markdown

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deliver  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "00_OPEN_ME.html")


def md(text):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)          # front matter
    parts = text.split("```")
    for i in range(0, len(parts), 2):                                     # outside fenced boxes only:
        parts[i] = re.sub(r"(?m)^((?![ \t]*([-*]|\d+\.) )[^\n|].*)\n(?=[ \t]*([-*]|\d+\.) )", r"\1\n\n", parts[i])  # a list needs a blank line before it
    return markdown.markdown("```".join(parts), extensions=["fenced_code", "tables", "sane_lists"])


def read(path, default=""):
    return open(path, encoding="utf-8").read() if os.path.exists(path) else default


def front(path):
    m = re.match(r"---\n(.*?)\n---", read(path), re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.split("  #")[0].strip().strip("'\"")
    return out


def person(slug):
    m = re.search(r"\*\*Lower third:\*\*\s*([^,\n]+),\s*(.+)", read(os.path.join(ROOT, "_shared/people", f"{slug}.md")))
    return {"name": m.group(1).strip(), "role": m.group(2).strip()} if m else {"name": slug, "role": ""}


def kind(name):
    name = name.lower()
    if name.endswith(".mp4"):
        return "video"
    if name.endswith((".mp3", ".wav")):
        return "audio"
    if name.endswith((".jpg", ".png")):
        return "image"
    return "text"


def version(name):
    """'final-2' for the files of a later version (ep086_youtube_final-2.mp4, youtube-final-2.md, ...), else None."""
    m = re.search(r"(?:_|^youtube-)(final-\d+)", name)
    return m.group(1) if m else None


def group(name):
    if version(name):
        return "final"
    if re.search(r"^ep\d+_(youtube\.mp4|spotify\.(mp3|wav))$", name):
        return "episode"
    if name.endswith("_cover.jpg") or "thumbnail" in name:
        return "images"
    if "_trailer_" in name:
        return "trailers"
    if "_reel-" in name:
        return "reels"
    if "captions" in name:
        return "subtitles"
    return "docs"


def specs(report):
    """File -> measured spec, from the report's Delivered table (written by deliver.py)."""
    out = {}
    for m in re.finditer(r"^\| `([^`]+)` \| [^|]* \| ([^|]+) \|$", report, re.M):
        out[m.group(1)] = m.group(2).strip()
    return out


def rel(path):
    """Workspace mode: links relative to the workspace root. Media linked in from D: (_tools/media_links.py)
    resolve to their real place, so Windows opens them through wsl.localhost/<distro>/mnt/d/..."""
    return os.path.relpath(os.path.realpath(path), ROOT).replace(os.sep, "/")


def raw_files(E, loc):
    """The raw inventory: every file in raw/, described by the card's inventory table, specs from file headers only."""
    inv = {}
    for m in re.finditer(r"^\| `([^`]+)` \| ([^|]+) \| ([^|]+) \|$", read(os.path.join(E, "CONTEXT.md")), re.M):
        inv[os.path.basename(m.group(1))] = (m.group(2).strip(), m.group(3).strip().replace("**", ""))
    out = []
    for d, _, fs in sorted(os.walk(os.path.join(E, "raw"))):
        for f in sorted(fs):
            p = os.path.join(d, f)
            what, use = inv.get(f, ("", ""))
            dur = ""
            if f.lower().endswith((".mp4", ".wav")):
                r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                   stdout=subprocess.PIPE, text=True).stdout.strip()
                if r:
                    mm, ss = divmod(float(r), 60)
                    dur = f"{int(mm)}:{ss:04.1f}"
            out.append({"name": f, "path": loc(p), "what": what, "use": use, "dur": dur, "bytes": os.path.getsize(p),
                        "kind": kind(f)})
    rank = {"video": 0, "audio": 1, "image": 2, "text": 3}
    return sorted(out, key=lambda r: (rank[r["kind"]], "both" in r["name"], r["name"]))


def episode(E, loc=rel):
    ep = os.path.basename(E)
    card = front(os.path.join(E, "CONTEXT.md"))
    page = json.loads(read(os.path.join(E, "07_package/episode-page.json"), "{}"))
    report = read(os.path.join(E, "report.md"))
    sp = specs(report)
    files = []
    for rel in deliver.wanted(E):
        name = os.path.basename(rel)
        src = os.path.join(E, rel)
        dl = os.path.join(E, "deliver", name)
        path = dl if os.path.exists(dl) else src            # deliver/ once deliver.py has run
        if not os.path.exists(path):
            continue
        fmt = next((f for f in ("9x16", "4x5", "16x9") if f"_{f}" in name), "16x9" if name.endswith("_youtube.mp4") else "")
        files.append({"name": name, "path": loc(path), "kind": kind(name),
                      "group": group(name), "platform": deliver.platform(rel), "spec": sp.get(name, ""),
                      "fmt": fmt, "bytes": os.path.getsize(path)})
    plan = read(os.path.join(E, "03_edit-plan/edit-plan.md"))
    flags = re.search(r"^## Flags.*?(?=^## |\Z)", plan, re.S | re.M)
    ab = []
    for b in sorted(glob.glob(os.path.join(E, "04_audio/ab/*_1_before_raw.wav"))):
        a = b.replace("_1_before_raw.wav", "_2_after_master.wav")
        if os.path.exists(a):
            ab.append({"label": os.path.basename(b).split("_1_")[0].replace("-", " "),
                       "before": loc(b), "after": loc(a)})
    checks = []                                             # measured results, shown on the overview
    aq = json.loads(read(os.path.join(E, "04_audio/qc.json"), "{}"))
    if aq:
        checks.append({"ok": aq.get("verdict") == "pass", "what": "Audio master",
                       "res": f"Spotify {aq['spotify']['I_lufs']} LUFS · YouTube {aq['youtube']['I_lufs']} LUFS · noise floor "
                              f"{aq.get('noise_floor_below_speech_db')} dB below speech"})
    vq = json.loads(read(os.path.join(E, "05_video", f"{ep}_youtube.qc.json"), "{}"))
    if vq:
        checks.append({"ok": vq.get("verdict") == "pass", "what": "Full episode",
                       "res": f"{vq['frames']:,} frames · {vq['loudness']['I']} LUFS, {vq['loudness']['TP']} dBTP · "
                              f"lip sync ≤ {max(abs(v) for v in vq['sync_lags_ms'])} ms at {len(vq['sync_lags_ms'])} points"})
    lags = [json.loads(read(f)).get("sync_lag_ms") for f in glob.glob(os.path.join(E, "06_promos/assets/clips/T*.json"))]
    lags = [v for v in lags if v is not None]
    if lags:
        checks.append({"ok": max(abs(v) for v in lags) <= 5, "what": "Promo clips",
                       "res": f"lip sync within ±{max(abs(v) for v in lags):.1f} ms ({len(lags)} clips; a frame is 20 ms)"})
    versions = []                                           # later versions of the full episode (final 2, ...)
    for tag in sorted({version(f["name"]) for f in files if version(f["name"])}, key=lambda t: int(t.split("-")[1])):
        mine = [f for f in files if version(f["name"]) == tag]
        tl = json.loads(read(os.path.join(E, f"05_video/timeline.{tag}.json"), "{}"))
        off = tl.get("preroll", {}).get("seconds", 0.0)
        def later(t, off=off):                              # page timeline stamps on the new timeline
            if t in ("00:00", "0:00"):
                return t
            m, sec = map(int, t.split(":")[-2:])
            v = round(m * 60 + sec + off)
            return f"{v // 60:02d}:{v % 60:02d}"
        q = json.loads(read(os.path.join(E, "05_video", f"{ep}_youtube_{tag}.qc.json"), "{}"))
        vchecks = []
        if q:
            vchecks.append({"ok": q.get("verdict") == "pass", "what": f"Full episode, {tag.replace('-', ' ')}",
                            "res": f"{q['frames']:,} frames · {q['loudness']['I']} LUFS, {q['loudness']['TP']} dBTP · "
                                   f"lip sync ≤ {max(abs(v) for v in q['sync_lags_ms'])} ms at {len(q['sync_lags_ms'])} points"})
        ch = json.loads(read(os.path.join(E, f"07_package/changes-{tag}.json"), "{}"))
        if ch.get("flicker"):
            fl = ch["flicker"]
            vchecks.append({"ok": fl["after"] <= 1.0, "what": "Screen flicker",
                            "res": f"{fl['before']} → {fl['after']} levels (median, 10 + 20 Hz) on the screen behind: {fl['note']}"})
        versions.append({"tag": tag, "label": tag.replace("-", " ").capitalize(), "files": mine,
                         "chapters": [dict(c, t=tl["chapters"][i]["stamp"] if len(tl.get("chapters", [])) == len(page.get("timeline", []))
                                           else later(c["t"])) for i, c in enumerate(page.get("timeline", []))],   # the stamps YouTube gets
                         "copyHtml": md(read(os.path.join(E, f"07_package/youtube-{tag}.md"))),
                         "vtt": read(os.path.join(E, "07_package", f"{ep}_captions_en_{tag}.vtt")),
                         "changes": ch.get("changes", []), "summary": ch.get("summary", ""), "checks": vchecks})
    checks = checks + [c for v in versions for c in v["checks"]]
    copy = read(os.path.join(E, "07_package/copy.md"))
    vtt = read(os.path.join(E, "07_package", f"{ep}_captions_en.vtt"))
    srt = read(os.path.join(E, "07_package", f"{ep}_captions_en.srt"))
    return {
        "id": ep, "code": card.get("teb_number", ""), "title": card.get("title", ep),
        "longTitle": page.get("title", ""), "guest": person(card.get("guest", "")), "host": person(card.get("host", "")),
        "recorded": card.get("recorded", ""), "duration": page.get("stats", {}).get("duration", ""),
        "tldr": page.get("tldr", ""), "chapters": page.get("timeline", []), "metrics": page.get("metrics", []),
        "folder": loc(os.path.join(E, "deliver")).rstrip("/") + "/",
        "raw": raw_files(E, loc), "rawFolder": loc(os.path.join(E, "raw")).rstrip("/") + "/",
        "compare": [dict(c, before=loc(os.path.join(E, "07_package/compare", c["before"])),
                         after=loc(os.path.join(E, "07_package/compare", c["after"])))
                    for c in json.loads(read(os.path.join(E, "07_package/compare/compare.json"), "[]"))],
        "changes": json.loads(read(os.path.join(E, "07_package/changes.json"), "{}")).get("changes", []),
        "files": files, "vtt": vtt, "srt": "\n\n".join(srt.strip().split("\n\n")[:40]),
        "copyHtml": md(copy), "pageHtml": md(read(os.path.join(E, "07_package/episode-page.md"))),
        "reportHtml": md(report), "flagsHtml": md(flags.group(0)) if flags else "", "ab": ab,
        "placeholders": len(re.findall(r"<link[^>]*>", copy)), "checks": checks, "versions": versions,
    }


def logo_b64():
    png = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "_shared/brand/logo/teb-logo-white.png"),
                          "-vf", "scale=240:-1:flags=lanczos", "-f", "image2pipe", "-vcodec", "png", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    return "data:image/png;base64," + base64.b64encode(png).decode()


def build(eps, out, loc=rel, team=False):
    """Write the viewer for episode folders `eps` to `out`; `loc` maps a file's absolute path to its link.
    team=True is the hand-over version: internal review items (edit flags) are left out."""
    data = {"episodes": [episode(os.path.abspath(e).rstrip("/"), loc) for e in eps], "team": team,
            "built": datetime.now().strftime("%Y-%m-%d %H:%M")}
    if team:
        for e in data["episodes"]:
            e["flagsHtml"] = ""
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewer.template.html"), encoding="utf-8").read()
    html = html.replace("%%LOGO%%", logo_b64()).replace("%%DATA%%", blob)
    open(out, "w", encoding="utf-8").write(html)
    n = sum(len(e["files"]) + len(e["raw"]) for e in data["episodes"])
    print(f"{out}: {len(data['episodes'])} episode(s), {n} files, {len(html) / 1e3:.0f} kB")
    return data


def main():
    eps = sys.argv[1:] or sorted(d for d in glob.glob(os.path.join(ROOT, "episodes", "ep*"))
                                 if os.path.isdir(os.path.join(d, "06_promos")))
    build(eps, OUT)


if __name__ == "__main__":
    main()
