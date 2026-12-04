#!/usr/bin/env python3
"""Combine three independent ASR passes into one speaker-labelled transcript (ROVER-style vote).

    python _tools/merge.py --words MIC1.words.json MIC2.words.json --tracks MIC1.WAV MIC2.WAV \
        --speakers daniel kiarash --mix MIX.words.json --mix2 MIX.c15.words.json \
        --sync sync.json --outdir DIR [--terms TERMS.txt] [--corrections corrections.tsv]

Passes: B = per-mic gated tracks (clean per speaker; can lose context), A = the mix with 30 s
chunks, C = the mix with 15 s chunks (fails in different places). Whisper's typical failures
(skipping a chunk, hallucinating "Thank you." in near-silence, mishearing chopped audio) rarely
hit two passes at the same spot. So B is aligned to A, and every span where they disagree is
decided by which one C supports. Ties fall back to energy evidence. Speakers come from B's track,
or for words taken from the mix, from which mic is louder over the word.

Writes DIR/transcript.json (every word: speaker, t, end, t_cam, score, src, flags),
DIR/transcript.md (compact, by turn, [mm:ss] every ~30 s: the file people and LLMs read),
DIR/qc.json (with every decision logged) and DIR/check.md (first line pass or fail: why).
--corrections applies a reviewed wrong<TAB>right list (single or multi-word) at the end.
"""
import argparse
import difflib
import os
import re
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402

SR, HOP = 16000, 0.01
HALLU = {"thank you", "thanks for watching", "thank you very much", "you", "bye", "thank"}


def norm(w):
    return re.sub(r"[^a-z0-9$%']", "", w.lower())


def fill_times(words):
    """Interpolate missing start/end (WhisperX leaves digits/symbols unaligned)."""
    for i, w in enumerate(words):
        if w.get("start") is None:
            prev_end = next((words[j]["end"] for j in range(i - 1, -1, -1) if words[j].get("end") is not None), None)
            nxt = next((words[j]["start"] for j in range(i + 1, len(words)) if words[j].get("start") is not None), None)
            if prev_end is None and nxt is None:
                continue
            a = prev_end if prev_end is not None else nxt - 0.3
            b = nxt if nxt is not None else prev_end + 0.3
            w["start"], w["end"], w["interpolated"] = a, max(a + 0.05, b), True
    return [w for w in words if w.get("start") is not None]


def load_words(path):
    out = []
    for s in tebkit.read_json(path)["segments"]:
        for w in fill_times([dict(w) for w in s["words"]]):
            out.append({"word": w["word"].strip(), "t": float(w["start"]), "end": float(w["end"]),
                        "score": w.get("score"), "interpolated": w.get("interpolated", False)})
    return [w for w in out if norm(w["word"])]


class Energy:
    def __init__(self, tracks):
        xs = [tebkit.load_audio(p, SR) for p in tracks]
        n = min(len(x) for x in xs)
        self.db = [tebkit.band_rms_db(x[:n], SR, HOP) for x in xs]
        self.p = [10 ** (d / 10) for d in self.db]
        self.floor = [float(np.percentile(d, 10)) for d in self.db]

    def span(self, i, t0, t1):
        a, b = int(t0 / HOP), max(int(t0 / HOP) + 1, int(np.ceil(t1 / HOP)))
        seg = self.p[i][a:b]
        return float(10 * np.log10(np.mean(seg) + 1e-12)) if len(seg) else -120.0

    def dominance(self, t0, t1):
        return self.span(0, t0, t1) - self.span(1, t0, t1)

    def active_s(self, i, t0, t1, over=24):
        a, b = int(t0 / HOP), int(np.ceil(t1 / HOP))
        return float(np.sum(self.db[i][a:b] > self.floor[i] + over) * HOP)


def sim(x, y):
    if not x and not y:
        return 1.0
    return difflib.SequenceMatcher(None, [norm(w["word"]) for w in x], [norm(w["word"]) for w in y],
                                   autojunk=False).ratio()


def window(words, t0, t1):
    return [w for w in words if w["end"] > t0 and w["t"] < t1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", nargs=2, required=True)
    ap.add_argument("--tracks", nargs=2, required=True)
    ap.add_argument("--speakers", nargs=2, required=True)
    ap.add_argument("--mix", required=True)
    ap.add_argument("--mix2", required=True)
    ap.add_argument("--sync", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--terms")
    ap.add_argument("--corrections")
    args = ap.parse_args()

    en = Energy(args.tracks)
    sync = tebkit.read_json(args.sync)
    spk = args.speakers

    # --- B: per-mic words, bleed removed, duplicates removed
    cand = []
    for i in range(2):
        for w in load_words(args.words[i]):
            d = en.span(i, w["t"], w["end"]) - en.span(1 - i, w["t"], w["end"])
            cand.append(dict(w, speaker=spk[i], src="mic", d_db=round(d, 1)))
    B = sorted([c for c in cand if c["d_db"] >= -6], key=lambda c: c["t"])
    dropped_bleed = len(cand) - len(B)
    rm = set()
    for a in range(len(B)):
        for b in range(a + 1, len(B)):
            if B[b]["t"] - B[a]["t"] > 0.15:
                break
            if B[a]["speaker"] != B[b]["speaker"] and norm(B[a]["word"]) == norm(B[b]["word"]):
                rm.add(b if B[a]["d_db"] >= B[b]["d_db"] else a)
    B = [w for k, w in enumerate(B) if k not in rm]

    A = load_words(args.mix)
    C = load_words(args.mix2)

    def speaker_for(w, near, prev):
        d = en.dominance(w["t"], w["end"])
        if d > 3:
            return spk[0], d
        if d < -3:
            return spk[1], d
        close = [b for b in near if abs(b["t"] - w["t"]) < 1.0]
        if close:
            return min(close, key=lambda b: abs(b["t"] - w["t"]))["speaker"], d
        return prev, d

    final, decisions = [], []
    sm = difflib.SequenceMatcher(None, [norm(w["word"]) for w in A], [norm(w["word"]) for w in B], autojunk=False)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag == "equal":
            final.extend(dict(w) for w in B[b0:b1])
            continue
        aspan, bspan = A[a0:a1], B[b0:b1]
        both = aspan + bspan
        t0, t1 = min(w["t"] for w in both), max(w["end"] for w in both)
        cspan = window(C, t0 - 0.3, t1 + 0.3)
        sa, sb = sim(aspan, cspan), sim(bspan, cspan)
        btext = " ".join(w["word"] for w in bspan).lower().strip(" .,!?")
        if sb > sa + 0.1:
            choice, why = "B", "C agrees with per-mic"
        elif sa > sb + 0.1:
            choice, why = "A", "C agrees with mix"
        elif not aspan:
            # only per-mic heard it: judge each speaker's words separately. Real if confidently
            # recognised on a mic that is not quieter than the other (overlapping backchannel),
            # or clearly loud. Whisper's near-silence "Thank you." hallucinations score < 0.15.
            keep = []
            for who in spk:
                part = [w for w in bspan if w["speaker"] == who]
                if not part:
                    continue
                txt = " ".join(w["word"] for w in part).lower().strip(" .,!?")
                act = sum(en.active_s(spk.index(who), w["t"], w["end"]) for w in part)
                dur = sum(w["end"] - w["t"] for w in part)
                med_score = float(np.median([w["score"] or 0 for w in part]))
                med_d = float(np.median([w["d_db"] for w in part]))
                if (med_score >= 0.6 and med_d >= -3) or (act >= 0.4 * dur and txt not in HALLU):
                    keep.extend(part)
            bspan = keep
            choice, why = ("B", "per-mic only, energy/confidence supports it") if keep else \
                ("none", "per-mic only, unsupported or hallucination-like")
        elif not bspan:
            choice, why = "A", "mix only; per-mic skipped"
        else:
            choice, why = "B", "tie; per-mic preferred (clean track)"
        if choice == "B":
            final.extend(dict(w) for w in bspan)
        elif choice == "A":
            prev = final[-1]["speaker"] if final else spk[0]
            for w in aspan:
                s, d = speaker_for(w, bspan, prev)
                final.append(dict(w, speaker=s, src="mix", d_db=round(d, 1)))
                prev = s
        if len(aspan) + len(bspan) >= 2:
            decisions.append({"t": round(t0, 2), "choice": choice, "why": why,
                              "A_mix": " ".join(w["word"] for w in aspan)[:240],
                              "B_mic": " ".join(f"{w['speaker'][0].upper()}:{w['word']}" for w in bspan)[:240],
                              "C_mix15": " ".join(w["word"] for w in cspan)[:240]})

    for k, w in enumerate(final):
        w["seq"] = k                      # alignment order = best estimate of spoken order
    # physics over labels: each voice is ~12 dB louder on its own mic, so a word that is > 6 dB
    # louder on one mic belongs to that mic's speaker; only true overlaps keep the ASR label
    relabelled_by_energy = 0
    word_islands = [0]
    for w in final:
        d01 = en.dominance(w["t"], w["end"])
        who = spk[0] if d01 > 6 else spk[1] if d01 < -6 else None
        if who and who != w["speaker"]:
            w["speaker"], relabelled_by_energy = who, relabelled_by_energy + 1
        w["d01"] = round(d01, 1)
    # words taken from the mix must have some own-track energy behind them
    final = [w for w in final if not (w["src"] == "mix" and
                                      en.active_s(spk.index(w["speaker"]), w["t"], w["end"], over=15) == 0)]

    # corrections (reviewed list), longest phrases first
    n_fixed = 0
    if args.corrections and os.path.exists(args.corrections):
        rules = []
        for line in open(args.corrections, encoding="utf-8"):
            if line.strip() and not line.startswith("#") and "\t" in line:
                wrong, right = line.rstrip("\n").split("\t", 1)
                rx = re.compile(r"(?<![\w$])" + re.escape(wrong.strip()) + r"(?![\w])", re.I)
                rules.append((len(wrong.split()), rx, right.strip()))
        for k, rx, right in sorted(rules, key=lambda r: -r[0]):
            i = 0
            while i <= len(final) - k:
                joined = " ".join(w["word"] for w in final[i:i + k])
                if rx.search(joined):
                    final[i] = dict(final[i], word=rx.sub(right, joined), end=final[i + k - 1]["end"])
                    del final[i + 1:i + k]
                    n_fixed += 1
                i += 1

    for w in final:
        w["t_cam"] = round(sync["a"] * w["t"] + sync["b"], 3)
        w["flags"] = []
        if abs(w.get("d_db", 99)) < 3:
            w["flags"].append("overlap?")
        if w.get("score") is not None and w["score"] < 0.3:
            w["flags"].append("low-score")
        if w.get("interpolated"):
            w["flags"].append("time-interpolated")
        w["t"], w["end"] = round(w["t"], 3), round(w["end"], 3)
        w.pop("interpolated", None)

    # phrases: each speaker's words in spoken (alignment) order, split at pauses; phrases are then
    # interleaved by start time, so crosstalk reads as whole phrases instead of shuffled words
    def build_turns(words):
        phrases = []
        for who in spk:
            mine = sorted((w for w in words if w["speaker"] == who), key=lambda w: w["seq"])
            cur = []
            for w in mine:
                if cur and (w["t"] - cur[-1]["end"] > 0.8 or
                            (re.search(r"[.?!]$", cur[-1]["word"]) and w["t"] - cur[-1]["end"] > 0.3)):
                    phrases.append(cur)
                    cur = []
                cur.append(w)
            if cur:
                phrases.append(cur)
        phrases.sort(key=lambda p: p[0]["t"])
        out = []
        for p in phrases:
            if out and out[-1]["speaker"] == p[0]["speaker"] and p[0]["t"] - out[-1]["end"] < 2.0:
                out[-1]["words"].extend(p)
                out[-1]["end"] = max(out[-1]["end"], p[-1]["end"])
            else:
                out.append({"speaker": p[0]["speaker"], "t": p[0]["t"], "end": p[-1]["end"], "words": list(p)})
        return out

    turns = build_turns(final)
    # islands: a 1-2 word turn wedged between two turns of the other speaker, with no clear
    # loudness evidence for its own speaker, belongs to the surrounding speaker
    relabelled = 0
    for k in range(1, len(turns) - 1):
        tu, a, b = turns[k], turns[k - 1], turns[k + 1]
        if (len(tu["words"]) <= 2 and a["speaker"] == b["speaker"] != tu["speaker"]
                and tu["t"] - a["end"] < 0.4 and b["t"] - tu["end"] < 0.4):
            i = spk.index(tu["speaker"])
            d = en.span(i, tu["t"], tu["end"]) - en.span(1 - i, tu["t"], tu["end"])
            if d < 6:
                for w in tu["words"]:
                    w["speaker"] = a["speaker"]
                    w["flags"].append("relabelled")
                relabelled += 1
    turns = build_turns(final)
    final = [w for tu in turns for w in tu["words"]]

    # --- QC
    toks = [norm(w["word"]) for w in final]
    agree = {name: round(difflib.SequenceMatcher(None, toks, [norm(w["word"]) for w in P], autojunk=False).ratio(), 4)
             for name, P in (("mix30", A), ("mix15", C), ("per_mic", B))}
    gaps = []
    by_time = sorted(final, key=lambda w: w["t"])
    for x, y in zip(by_time, by_time[1:]):
        if y["t"] - x["end"] > 2.0:
            act = max(en.active_s(0, x["end"] + 0.3, y["t"] - 0.3), en.active_s(1, x["end"] + 0.3, y["t"] - 0.3))
            if act > 1.0:
                gaps.append({"t": round(x["end"], 2), "gap_s": round(y["t"] - x["end"], 2),
                             "active_speech_s": round(act, 2)})
    loops = []
    for i in range(len(toks) - 9):
        if toks[i:i + 3] == toks[i + 3:i + 6] == toks[i + 6:i + 9]:
            loops.append({"t": final[i]["t"], "text": " ".join(w["word"] for w in final[i:i + 9])})
    term_hits = {}
    if args.terms:
        text = " ".join(w["word"] for w in final).lower()
        for t in open(args.terms, encoding="utf-8"):
            t = t.strip()
            if t and not t.startswith("#"):
                term_hits[t] = len(re.findall(re.escape(t.lower()), text))
    low = sum(1 for w in final if "low-score" in w["flags"])
    talk = {s: round(sum(w["end"] - w["t"] for w in final if w["speaker"] == s), 1) for s in spk}
    qc = {"words": len(final), "turns": len(turns), "talk_s_by_speaker": talk,
          "from_mix": sum(1 for w in final if w["src"] == "mix"), "dropped_as_bleed": dropped_bleed,
          "corrections_applied": n_fixed, "islands_relabelled": relabelled, "relabelled_by_energy": relabelled_by_energy, "word_islands_relabelled": word_islands[0], "agreement": agree,
          "decision_counts": dict(Counter(d["choice"] + ": " + d["why"] for d in decisions)),
          "speech_gaps_without_words": gaps, "hallucination_loops": loops,
          "low_score_pct": round(100 * low / max(1, len(final)), 2),
          "overlap_flagged": sum(1 for w in final if "overlap?" in w["flags"]),
          "term_hits": term_hits, "decisions": decisions}
    problems = []
    if min(agree["mix30"], agree["mix15"]) < 0.9:
        problems.append(f"agreement with a mix pass < 0.90 ({agree})")
    if loops:
        problems.append(f"{len(loops)} hallucination loops")
    if gaps:
        problems.append(f"{len(gaps)} gaps > 2 s with > 1 s of speech and no words")
    if qc["low_score_pct"] > 5:
        problems.append(f"{qc['low_score_pct']}% low-score words")

    os.makedirs(args.outdir, exist_ok=True)
    tebkit.write_json(os.path.join(args.outdir, "transcript.json"), {
        "time": "t/end = recorder (WAV) seconds; t_cam = camera seconds", "speakers": spk,
        "turns": [{"speaker": tu["speaker"], "t": round(tu["t"], 3), "end": round(tu["end"], 3)} for tu in turns],
        "words": [{k: v for k, v in w.items() if k != "seq"} for w in final]})
    tebkit.write_json(os.path.join(args.outdir, "qc.json"), qc)

    lines = []
    for tu in turns:
        name, chunk, chunk_t = tu["speaker"].upper(), [], tu["t"]
        for w in tu["words"]:
            if chunk and w["t"] - chunk_t > 30 and re.search(r"[.?!]$", chunk[-1]):
                lines.append(f"[{tebkit.mmss(chunk_t)}] {name}: {' '.join(chunk)}")
                chunk, chunk_t = [], w["t"]
            chunk.append(w["word"])
        if chunk:
            lines.append(f"[{tebkit.mmss(chunk_t)}] {name}: {' '.join(chunk)}")
    with open(os.path.join(args.outdir, "transcript.md"), "w", encoding="utf-8") as f:
        f.write("# Transcript\n\nRecorder time [mm:ss]; camera time = recorder time "
                f"{sync['offset_s']:+} s (drift {sync['drift_ppm']} ppm). Verbatim, fillers kept.\n\n")
        f.write("\n".join(lines) + "\n")

    verdict = "pass" if not problems else "fail: " + "; ".join(problems)
    with open(os.path.join(args.outdir, "check.md"), "w", encoding="utf-8") as f:
        f.write(verdict + "\n\n# 02_transcribe check (automatic)\n\n")
        f.write(f"- {len(final)} words in {len(turns)} turns; talk time {talk}\n")
        f.write(f"- agreement of the final transcript with each pass: {agree}\n")
        f.write(f"- disagreement spans decided: {qc['decision_counts']}\n")
        f.write(f"- gaps with speech but no words: {len(gaps)}; hallucination loops: {len(loops)}; "
                f"low-score words: {qc['low_score_pct']}%; bleed words dropped: {dropped_bleed}; "
                f"corrections applied: {n_fixed}\n")
        f.write(f"- term hits: {term_hits}\n\nDetails and every decision: qc.json.\n")
    print(verdict, "|", {k: qc[k] for k in ("words", "turns", "from_mix", "agreement", "low_score_pct")},
          "| gaps", len(gaps), "| decisions", len(decisions))


if __name__ == "__main__":
    main()
