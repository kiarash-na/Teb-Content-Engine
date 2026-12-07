#!/usr/bin/env python3
"""Push a hand-over package from D: to the team's pCloud folder (P:): only what changed, checked, then uploaded.

    python3 _tools/pcloud_push.py --package /mnt/d/TEB_S2E<nn>_<Title> --dest 'P:\\TEB\\TEB_S2E<nn>_<Title>' --dry-run
    python3 _tools/pcloud_push.py --package ... --dest ... [--wait]        # copy, check, then follow the upload
    python3 _tools/pcloud_push.py --package ... --dest ... --verify 01_finals/full-episode-final-2   # check only
    python3 _tools/pcloud_push.py --wait-only                              # follow pCloud's upload queue

Run it only after the user's OK on the D: package (stage 07). P: is pCloud Drive, a Windows drive that WSL
does not mount, so the work goes through Windows' own robocopy and PowerShell. The dry run lists the
difference. New files go first, smallest first; then the texts that changed (01_finals/texts/); the
viewer 00_OPEN_ME.html last, so the team's viewer only lists files that are already there. Nothing on
P: is ever deleted, and a file other than the viewer and the texts is never replaced: a change to a
delivered file is a new version (stage 07, Revisions). Every copy is then checked: size, date and
content (all bytes up to 64 MB, 16 samples of 1 MB above). pCloud writes a copy into its local cache
first (its 'fscachepath' setting; on this machine D:\\pcloud-cache) and uploads it from there, so the
cache's drive needs room for it. --wait then follows pCloud's upload queue (the fstask table, read from
a copy of pCloud's local database, never the live file) until it is empty: only then can the team
download everything.
"""
import argparse
import base64
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

WIN = "/mnt/c/Windows/System32"
CMD = shutil.which("cmd.exe") or f"{WIN}/cmd.exe"
ROBOCOPY = shutil.which("robocopy.exe") or f"{WIN}/Robocopy.exe"
PS = shutil.which("powershell.exe") or f"{WIN}/WindowsPowerShell/v1.0/powershell.exe"
VIEWER = "00_OPEN_ME.html"
REPLACEABLE = re.compile(r"^(00_OPEN_ME\.html|01_finals/texts/[^/]+)$")   # package-level texts; everything else is a delivered file

# PowerShell prints ASCII-only JSON, so the console code page can't garble a file name
PS_HEAD = r"""
$ErrorActionPreference = 'Stop'
$data = [Console]::In.ReadToEnd() | ConvertFrom-Json
function Out-Ascii($s) { [regex]::Replace($s, '[^\x00-\x7F]', { param($m) '\u{0:x4}' -f [int][char]$m.Value }) }
"""
PS_LIST = r"""
$out = @()
if (Test-Path -LiteralPath $data.root) {
  $base = (Get-Item -LiteralPath $data.root).FullName.TrimEnd('\').Length + 1
  $out = @(Get-ChildItem -LiteralPath $data.root -Recurse -File -Force | ForEach-Object {
    @{ p = $_.FullName.Substring($base).Replace('\', '/'); n = $_.Length; t = ($_.LastWriteTimeUtc - [datetime]'1970-01-01').TotalSeconds } })
}
Out-Ascii (ConvertTo-Json -InputObject $out -Compress)
"""
PS_CHECK = r"""
$md5 = [Security.Cryptography.MD5]::Create()
function Sig([string]$path, $offs, [int]$len) {
  $f = [IO.File]::Open($path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
  try {
    $buf = New-Object byte[] $len
    $parts = foreach ($o in $offs) {
      $f.Position = $o; $got = 0
      while ($got -lt $len) { $r = $f.Read($buf, $got, $len - $got); if ($r -le 0) { break }; $got += $r }
      [BitConverter]::ToString($md5.ComputeHash($buf, 0, $got))
    }
    return ($parts -join ',')
  } finally { $f.Close() }
}
$res = @(foreach ($x in $data.pairs) {
  $len = 1MB
  $n = (Get-Item -LiteralPath $x.a).Length; $m = (Get-Item -LiteralPath $x.b).Length
  if ($n -ne $m) { $ok = $false }
  else {
    if ($n -le 64MB) { $offs = @(for ($o = [long]0; $o -lt $n; $o += $len) { $o }) }
    else { $offs = @(0..15 | ForEach-Object { [long][math]::Floor(($n - $len) * $_ / 15) }) }
    $ok = (Sig $x.a $offs $len) -eq (Sig $x.b $offs $len)
  }
  @{ rel = $x.rel; ok = $ok }
})
Out-Ascii (ConvertTo-Json -InputObject $res -Compress)
"""


def ps(script, data):
    """Run a Windows PowerShell script; `data` goes in as JSON on stdin ($data), its JSON output comes back parsed."""
    enc = base64.b64encode((PS_HEAD + script).encode("utf-16-le")).decode()
    r = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-EncodedCommand", enc], cwd="/mnt/c",
                       input=json.dumps(data).encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        sys.exit("PowerShell failed: " + r.stderr.decode("utf-8", "replace")[-1500:])
    return json.loads(r.stdout.decode("ascii"))


def winpath(p):
    return subprocess.run(["wslpath", "-w", p], stdout=subprocess.PIPE, text=True, check=True).stdout.strip()


def human(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{n / 1e3:.0f} kB"


def local_files(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            st = os.stat(os.path.join(d, f))
            out[os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")] = (st.st_size, st.st_mtime)
    return out


def remote_files(dest):
    return {f["p"]: (f["n"], f["t"]) for f in ps(PS_LIST, {"root": dest})}


def win_join(root, rel):
    return root + "\\" + rel.replace("/", "\\")


def differing(pairs):
    """Rel paths whose D: and P: copies differ in content (see the docstring for how much is read)."""
    return {r["rel"] for r in ps(PS_CHECK, {"pairs": pairs}) if not r["ok"]} if pairs else set()


def pcloud_dir():
    r = subprocess.run([CMD, "/c", "echo", "%LOCALAPPDATA%"], cwd="/mnt/c", stdout=subprocess.PIPE, text=True)
    d = subprocess.run(["wslpath", "-u", r.stdout.strip()], stdout=subprocess.PIPE, text=True).stdout.strip() + "/pCloud"
    return d if os.path.exists(os.path.join(d, "data.db")) else None


def pcloud_query(sql):
    """Rows of `sql` on a copy of pCloud's local database (copying never touches the live file's locks)."""
    src = pcloud_dir()
    if not src:
        return None
    for attempt in range(3):
        d = tempfile.mkdtemp(prefix="pcloud-db-")
        try:
            for n in ("data.db", "data.db-wal", "data.db-shm"):
                if os.path.exists(os.path.join(src, n)):
                    shutil.copyfile(os.path.join(src, n), os.path.join(d, n))
            c = sqlite3.connect(f"file:{d}/data.db?mode=ro", uri=True)
            try:
                return c.execute(sql).fetchall()
            finally:
                c.close()
        except sqlite3.DatabaseError:                       # copied mid-write: take another copy
            time.sleep(5)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return None


def cache_free():
    """pCloud's cache folder (a copy to P: lands there first) and the free bytes on its drive."""
    rows = pcloud_query("select value from setting where id = 'fscachepath'")
    path = rows[0][0] if rows else subprocess.run([CMD, "/c", "echo", "%LOCALAPPDATA%\\pCloud\\Cache"], cwd="/mnt/c",
                                                  stdout=subprocess.PIPE, text=True).stdout.strip()
    drive = subprocess.run(["wslpath", "-u", path[:3]], stdout=subprocess.PIPE, text=True).stdout.strip()
    return path, shutil.disk_usage(drive).free


def wait(hours):
    """Follow pCloud's upload queue until it is empty. 0 = everything is in the cloud."""
    t0, last, shown = time.time(), None, 0
    while True:
        rows = pcloud_query("select coalesce(text1, '') from fstask order by id")
        if rows is None:
            print("pCloud's local database is not readable: check the pCloud app for the upload")
            return 1
        q = [r[0] for r in rows]
        if q != last or time.time() - shown > 600:
            names = ", ".join(sorted(set(q))[:4]) + (" …" if len(set(q)) > 4 else "")
            print(time.strftime("%H:%M"), f"pCloud upload queue: {len(q)}" + (f" ({names})" if q else ": empty, everything is in the cloud"), flush=True)
            last, shown = q, time.time()
        if not q:
            return 0
        if time.time() - t0 > hours * 3600:
            print(f"still uploading after {hours:g} h: check the pCloud app")
            return 1
        time.sleep(120)


def verify(rels, src, P, dest):
    """Size, date and content of each rel on P: against the package. Returns (rels that fail, package files not on P: at full size)."""
    dst = remote_files(dest)
    bad = {r for r in rels if r not in dst or dst[r][0] != src[r][0] or abs(dst[r][1] - src[r][1]) > 2}
    bad |= differing([{"rel": r, "a": win_join(winpath(P), r), "b": win_join(dest, r)} for r in rels if r not in bad])
    short = sorted(r for r in src if r not in dst or dst[r][0] != src[r][0])
    print(f"verify: {len(rels) - len(bad)}/{len(rels)} copies match (size, date, content); "
          f"P: has {len(src) - len(short)}/{len(src)} files of the package at full size"
          + (f"; FAILED: {', '.join(sorted(bad))}" if bad else "") + (f"; not on P: yet: {', '.join(short[:5])}" if short else ""))
    return sorted(bad), short


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--package", help="the hand-over folder on D: (WSL path)")
    ap.add_argument("--dest", help="the team's folder on P: (Windows path)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify", nargs="+", metavar="REL", help="only check these package files or folders against P:")
    ap.add_argument("--wait", action="store_true", help="after the copy, follow pCloud's upload queue until it is empty")
    ap.add_argument("--wait-only", action="store_true")
    ap.add_argument("--hours", type=float, default=8, help="give up waiting after this long")
    a = ap.parse_args()
    if a.wait_only:
        sys.exit(wait(a.hours))
    if not (a.package and a.dest and re.match(r"^[A-Za-z]:\\", a.dest)):
        ap.error("--package (WSL path) and --dest (Windows path like P:\\TEB\\...) are needed")
    P, dest = os.path.abspath(a.package), a.dest.rstrip("\\")
    src = local_files(P)
    if a.verify:
        rels = [r for r in src if any(r == v.strip("/") or r.startswith(v.strip("/") + "/") for v in a.verify)]
        sys.exit(1 if verify(rels, src, P, dest)[0] else 0)

    dst = remote_files(dest)
    new, repl, refuse, recheck, same = [], [], [], [], 0
    for rel, (n, t) in src.items():
        if rel not in dst:
            new.append(rel)
        elif n == dst[rel][0] and abs(t - dst[rel][1]) <= 2:
            same += 1
        elif n == dst[rel][0]:
            recheck.append(rel)                              # same size, other date: let the content decide
        else:
            (repl if REPLACEABLE.match(rel) and t > dst[rel][1] else refuse).append(rel)
    W = winpath(P)
    diff = differing([{"rel": r, "a": win_join(W, r), "b": win_join(dest, r)} for r in recheck])
    for rel in recheck:
        if rel not in diff:
            same += 1
        else:
            (repl if REPLACEABLE.match(rel) and src[rel][1] > dst[rel][1] else refuse).append(rel)
    extra = sorted(set(dst) - set(src))
    if refuse:
        print("refusing: these differ on P: and are delivered files (a change is a new version, stage 07 Revisions), "
              "or P: holds a newer copy:\n  " + "\n  ".join(f"{r}  (D: {human(src[r][0])}, P: {human(dst[r][0])})" for r in sorted(refuse)))
        sys.exit(1)
    order = sorted((r for r in new if r != VIEWER), key=lambda r: (src[r][0], r)) + sorted(r for r in repl if r != VIEWER)
    order += [VIEWER] if VIEWER in new + repl else []
    total = sum(src[r][0] for r in order)
    print(f"{dest}: {same} files already there, {len(order)} to copy ({human(total)}): {len(new)} new, {len(repl)} replaced"
          + (f"; {len(extra)} only on P: (kept): {', '.join(extra[:5])}" if extra else ""))
    for r in order:
        print(f"  {'new    ' if r in new else 'replace'}  {r}  {human(src[r][0])}")
    if not order:
        return
    cache, free = cache_free()
    print(f"pCloud cache: {cache} ({human(free)} free) · C: {human(shutil.disk_usage('/mnt/c').free)} free")
    if free < total + 10e9:
        sys.exit(f"not enough room for pCloud's cache: {human(total)} to copy + 10 GB margin, {human(free)} free")
    if a.dry_run:
        return

    for r in order:
        d, name = os.path.split(r)
        s, t = (W, dest) if not d else (win_join(W, d), win_join(dest, d))
        t0 = time.time()
        p = subprocess.run([ROBOCOPY, s, t, name, "/BYTES", "/NP", "/NJH", "/NJS", "/R:2", "/W:30"] + (["/J"] if src[r][0] > 100e6 else []),
                           cwd="/mnt/c", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode >= 8:
            print(p.stdout.decode("utf-8", "replace"))
            sys.exit(f"robocopy failed on {r} (exit {p.returncode}); nothing after it was copied")
        print(f"  copied {r} ({human(src[r][0])}, {time.time() - t0:.0f} s)", flush=True)
    if any(verify(order, src, P, dest)):
        sys.exit(1)
    if a.wait:
        sys.exit(wait(a.hours))


if __name__ == "__main__":
    main()
