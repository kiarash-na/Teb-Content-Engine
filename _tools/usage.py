#!/usr/bin/env python3
"""What the Claude Code sessions on this workspace cost, at API list prices.

    python3 _tools/usage.py [--since 2026-11-17] [--until 2026-11-18]

Reads the session logs Claude Code keeps for this workspace (~/.claude/projects/<workspace path
with "/" as "-">/**/*.jsonl), counts each reply once, and prices its tokens: input, output, cache
reads, and cache writes (5-minute and 1-hour). A Max subscription is not billed per token; this is
the API-equivalent value, the comparable number between episodes. For how much of the plan's limits
a session used, run /usage in Claude Code.
"""
import argparse
import collections
import glob
import json
import os

# $ per million tokens: input, output, cache read, cache write 5 min, cache write 1 h.
# From the claude-api reference, cached 2026-11-03; re-check when models or prices change.
PRICE = {
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00, 8.00),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50, 4.00),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125, 0.20),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="")
    ap.add_argument("--until", default="9999")
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    logs = os.path.expanduser(f"~/.claude/projects/{root.replace('/', '-')}")
    tot = collections.defaultdict(collections.Counter)
    day = collections.defaultdict(float)
    seen, unpriced = set(), set()
    for p in glob.glob(os.path.join(logs, "**", "*.jsonl"), recursive=True):
        for line in open(p, errors="ignore"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            m = d.get("message") if isinstance(d.get("message"), dict) else None
            ts = (d.get("timestamp") or "")[:10]
            if not m or m.get("role") != "assistant" or "usage" not in m or not (a.since <= ts <= a.until):
                continue
            key = (m.get("id"), d.get("requestId"))          # a reply is logged once per content block
            if key in seen:
                continue
            seen.add(key)
            u, model = m["usage"], m.get("model", "?")
            cc = u.get("cache_creation") or {}
            w5, w1 = cc.get("ephemeral_5m_input_tokens"), cc.get("ephemeral_1h_input_tokens")
            if w5 is None and w1 is None:
                w5, w1 = u.get("cache_creation_input_tokens") or 0, 0
            v = {"in": u.get("input_tokens") or 0, "out": u.get("output_tokens") or 0,
                 "read": u.get("cache_read_input_tokens") or 0, "w5": w5 or 0, "w1": w1 or 0, "replies": 1}
            tot[model].update(v)
            if model in PRICE:
                pi, po, pr, p5, p1 = PRICE[model]
                day[ts] += (v["in"] * pi + v["out"] * po + v["read"] * pr + v["w5"] * p5 + v["w1"] * p1) / 1e6
            else:
                unpriced.add(model)
    grand = 0.0
    for model, c in sorted(tot.items()):
        if model not in PRICE:
            continue
        pi, po, pr, p5, p1 = PRICE[model]
        parts = {"output": c["out"] * po, "cache reads": c["read"] * pr, "cache writes": c["w5"] * p5 + c["w1"] * p1,
                 "input": c["in"] * pi}
        s = sum(parts.values()) / 1e6
        grand += s
        print(f"{model}: {c['replies']} replies, {c['out'] / 1e6:.2f}M output, {c['read'] / 1e6:.1f}M cache reads, "
              f"{(c['w5'] + c['w1']) / 1e6:.2f}M cache writes -> ${s:.2f} ("
              + ", ".join(f"{k} ${x / 1e6:.2f}" for k, x in parts.items()) + ")")
    print("per day: " + ", ".join(f"{k} ${x:.2f}" for k, x in sorted(day.items())))
    print(f"total (API-equivalent): ${grand:.2f}" + (f"  (no price for: {', '.join(sorted(unpriced))})" if unpriced else ""))


if __name__ == "__main__":
    main()
