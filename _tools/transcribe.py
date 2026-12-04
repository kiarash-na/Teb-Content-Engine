#!/usr/bin/env python3
"""Transcribe audio with WhisperX: faster-whisper large-v3 (fp16, GPU), then wav2vec2 word alignment.

    python _tools/transcribe.py --in A.wav [B.wav ...] --outdir DIR [--terms TERMS.txt]

Writes DIR/<stem>.words.json per input: {"audio", "model", "segments": [{start, end, text,
words: [{word, start, end, score}]}]}. TERMS.txt (one term per line) becomes the initial prompt,
which helps names and jargon come out spelled right. Loads the models once for all inputs.
"""
import argparse
import gc
import json
import os
import time

import torch
import whisperx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inputs", nargs="+", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--terms")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--chunk", type=int, default=30, help="VAD chunk length in s (shorter = different failure points)")
    ap.add_argument("--suffix", default="", help="added to output names, e.g. .c15")
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    prompt = None
    if args.terms:
        terms = [t.strip() for t in open(args.terms, encoding="utf-8") if t.strip() and not t.startswith("#")]
        prompt = "A podcast conversation about " + ", ".join(terms) + "."
    model = whisperx.load_model(args.model, "cuda", compute_type="float16", language="en",
                                asr_options={"initial_prompt": prompt} if prompt else None)
    align_model, meta = whisperx.load_align_model(language_code="en", device="cuda")

    for path in args.inputs:
        t0 = time.time()
        audio = whisperx.load_audio(path)
        result = model.transcribe(audio, batch_size=args.batch, language="en", chunk_size=args.chunk)
        aligned = whisperx.align(result["segments"], align_model, meta, audio, "cuda",
                                 return_char_alignments=False)
        segs = []
        for s in aligned["segments"]:
            words = [{"word": w["word"], "start": w.get("start"), "end": w.get("end"),
                      "score": w.get("score")} for w in s.get("words", [])]
            segs.append({"start": s.get("start"), "end": s.get("end"), "text": s.get("text", "").strip(),
                         "words": words})
        out = os.path.join(args.outdir, os.path.splitext(os.path.basename(path))[0] + args.suffix + ".words.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"audio": path, "model": args.model, "chunk_s": args.chunk, "prompt": prompt, "segments": segs}, f,
                      ensure_ascii=False, indent=1)
        nw = sum(len(s["words"]) for s in segs)
        print(f"{os.path.basename(path)}: {len(segs)} segments, {nw} words, {time.time() - t0:.0f} s -> {out}")
        gc.collect()
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
