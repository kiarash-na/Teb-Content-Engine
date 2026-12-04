#!/usr/bin/env python3
"""Studio-grade voice master and the assembled episode audio (Spotify and YouTube loudness).

    python _tools/audio_master.py --tracks MIC1.WAV MIC2.WAV --names daniel kiarash \
        --activity work/activity.json --edl edl.json --bed BED.wav --outdir 04_audio \
        [--bed-intro 0] [--bed-outro-from 102]

1. De-bleed: each mic is turned down 22 dB wherever its speaker is not talking (masks from
   02_transcribe/work/activity.json, 15 ms attack / 120 ms release), which removes the other
   voice's bleed (12 dB down, a few ms late) that makes a two-mic mix sound hollow.
2. Voice chain per speaker (ffmpeg, float): gain, 80 Hz high-pass (the noise is rumble below
   63 Hz), FFT denoise, de-box EQ at 300 Hz, presence at 4.2 kHz, air shelf, de-esser and
   compressor. Then each voice is matched to the same loudness.
3. voice_master.wav: both voices summed, in recorder time (the stem video stages reuse).
4. Assembly from the EDL: cold open, intro, main segments (20 ms crossfades at every joint),
   outro. The music bed is driven by an exact volume envelope from the EDL (solo in the intro,
   ducked under the first words then out; back in under the goodbye, up after the last word).
5. Masters via _tools/master.py (linear gain + 4x-oversampled true-peak limiter, no AGC):
   spotify (-16 LUFS, -1.5 dBTP, MP3 320k and WAV) and youtube (-14 LUFS, -1 dBTP, WAV 48 kHz
   for the video mux). Then QC: loudness, true peak, LRA, bleed reduction, noise floor below
   speech, and A/B clips (raw vs mastered, same loudness) in ab/. --from-premaster redoes only 5.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tebkit  # noqa: E402
import master as mastering  # noqa: E402

SR = 48000


def ff(args, inp=None):
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y"] + args, input=inp, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def save(path, x, sr=SR, ch=1):
    ff(["-f", "f32le", "-ar", str(sr), "-ac", str(ch), "-i", "-", "-c:a", "pcm_f32le", path],
       inp=np.ascontiguousarray(x, dtype=np.float32).tobytes())


def loudness(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    tail = r[r.rfind("Summary:"):]
    get = lambda key: float(tail.split(key)[1].split()[0])  # noqa: E731
    return {"I_lufs": get("I:"), "LRA": get("LRA:"), "TP_dbtp": get("Peak:")}


def mask_gain(intervals, n, floor_db=-22.0, attack=0.015, release=0.12):
    hop = 0.005
    m = np.zeros(int(n / SR / hop) + 2, dtype=np.float32)
    for a, b in intervals:
        m[int(a / hop): int(b / hop) + 1] = 1.0
    # asymmetric smoothing: fast open, slow close
    g = np.empty_like(m)
    ka, kr = hop / attack, hop / release
    cur = 0.0
    for i, v in enumerate(m):
        cur += (v - cur) * (ka if v > cur else kr)
        g[i] = cur
    floor = 10 ** (floor_db / 20)
    g = floor + (1 - floor) * g
    return np.interp(np.arange(n) / SR, np.arange(len(g)) * hop, g).astype(np.float32)


def two_pass_loudnorm(src, dst, I, TP, extra=None):
    r = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", src, "-af",
                        f"loudnorm=I={I}:TP={TP}:LRA=11:print_format=json", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    m = json.loads(r[r.rfind("{"): r.rfind("}") + 1])
    af = (f"loudnorm=I={I}:TP={TP}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
          f"linear=true:print_format=json")
    out = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-y", "-i", src, "-af", af, "-ar", str(SR)] +
                         (extra or ["-c:a", "pcm_s24le"]) + [dst], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True).stdout
    m2 = json.loads(out[out.rfind("{"): out.rfind("}") + 1])
    return m2.get("normalization_type")


def lag_samples(a, b, t, dur=8.0, max_ms=100):
    """GCC-PHAT lag of file a against file b (or the sum of a list of files) at time t, in samples at SR (> 0: a is late)."""
    x = tebkit.load_audio(a, SR, start=t, duration=dur)
    y = sum(tebkit.load_audio(p, SR, start=t, duration=dur) for p in (b if isinstance(b, list) else [b]))
    n = min(len(x), len(y))
    x, y = x[:n], y[:n]
    N = 2 * n
    R = np.fft.rfft(x, N) * np.conj(np.fft.rfft(y, N))
    cc = np.fft.irfft(R / (np.abs(R) + 1e-12), N)
    m = int(max_ms / 1000 * SR)
    cc = np.concatenate([cc[-m:], cc[: m + 1]])
    return int(np.argmax(np.abs(cc))) - m


def chain_latency(src, out):
    """Constant delay a filter chain added (median of 3 windows), in samples."""
    d = tebkit.load_audio(src, SR).size / SR
    return int(np.median([lag_samples(out, src, d * f) for f in (0.2, 0.5, 0.8)]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracks", nargs=2, required=True)
    ap.add_argument("--names", nargs=2, required=True)
    ap.add_argument("--activity", required=True)
    ap.add_argument("--edl", required=True)
    ap.add_argument("--bed", required=True)
    ap.add_argument("--bed-intro", type=float, default=0.0, help="bed time where the intro starts")
    ap.add_argument("--bed-outro-from", type=float, default=102.0, help="bed time where the outro bed starts")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--from-premaster", action="store_true", help="reuse work/episode.premaster.wav; only re-master + QC")
    args = ap.parse_args()
    O = args.outdir
    os.makedirs(os.path.join(O, "work"), exist_ok=True)
    os.makedirs(os.path.join(O, "ab"), exist_ok=True)
    act = tebkit.read_json(args.activity)
    keys = list(act["own_speech"].keys())          # mic1, mic2 in track order
    edl = tebkit.read_json(args.edl)
    qc = {"bleed": {}}
    raw_mix = os.path.join(O, "work", "episode.premaster.wav")
    vm = os.path.join(O, "voice_master.wav")
    if args.from_premaster and os.path.exists(raw_mix):
        old = tebkit.read_json(os.path.join(O, "qc.json"))
        qc.update({k: old[k] for k in ("bleed", "voice_match_gain_db", "assembly", "chain_latency_ms", "voice_vs_raw_lag_ms") if k in old})
        return finish(args, O, qc, raw_mix, vm, act, edl)

    # 1-2. de-bleed + voice chain, one track at a time (RAM)
    chain = ("aformat=sample_fmts=flt,volume=18dB,highpass=f=80:p=2,afftdn=nr=12:nf=-62:tn=1,"
             "equalizer=f=300:t=q:w=1.1:g=-2.5,equalizer=f=4200:t=q:w=0.9:g=2,highshelf=f=9500:g=1.5,"
             "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-24dB:ratio=3:attack=6:release=140:knee=4")
    processed = []
    for i, path in enumerate(args.tracks):
        x = tebkit.load_audio(path, SR)
        other = tebkit.load_audio(args.tracks[1 - i], SR)
        n = min(len(x), len(other))
        x, other = x[:n], other[:n]
        g = mask_gain(act["own_speech"][keys[i]], n)
        # bleed before/after: this mic's level while only the other speaker talks
        go = mask_gain(act["own_speech"][keys[1 - i]], n, floor_db=-120)
        only_other = (go > 0.99) & (g < 0.2)
        own_only = (g > 0.99) & (go < 0.01)
        lvl = lambda s, m: float(10 * np.log10(np.mean(s[m] ** 2) + 1e-20))  # noqa: E731
        qc["bleed"][args.names[i]] = {
            "own_speech_db": round(lvl(x, own_only), 1),
            "bleed_before_db": round(lvl(x, only_other), 1),
            "bleed_after_db": round(lvl(x * g, only_other), 1)}
        del other, go
        deb = os.path.join(O, "work", f"{args.names[i]}.debled.wav")
        save(deb, x * g)
        del x, g
        out = os.path.join(O, "work", f"{args.names[i]}.voice.wav")
        ff(["-i", deb, "-af", chain, "-c:a", "pcm_f32le", out])
        lat = chain_latency(deb, out)                 # afftdn delays its output (25 ms): trim it, or lips run late
        if lat:
            tmp = out + ".tmp.wav"
            ff(["-i", out, "-af", f"atrim=start_sample={lat},asetpts=PTS-STARTPTS,apad=pad_len={lat}", "-c:a", "pcm_f32le", tmp])
            os.replace(tmp, out)
        qc.setdefault("chain_latency_ms", {})[args.names[i]] = round(lat / SR * 1000, 2)
        processed.append(out)

    # match the two voices to the same loudness (-20 LUFS each)
    matched = []
    for p, name in zip(processed, args.names):
        L = loudness(p)["I_lufs"]
        gain = -20.0 - L
        out = os.path.join(O, "work", f"{name}.voice.matched.wav")
        ff(["-i", p, "-af", f"volume={gain:.2f}dB", "-c:a", "pcm_f32le", out])
        matched.append(out)
        qc.setdefault("voice_match_gain_db", {})[name] = round(gain, 2)

    # 3. voice master (recorder time)
    ff(["-i", matched[0], "-i", matched[1], "-filter_complex",
        "[0:a][1:a]amix=inputs=2:normalize=0,acompressor=threshold=-18dB:ratio=2:attack=10:release=200:knee=6,"
        "alimiter=limit=0.89:level=false:latency=1", "-c:a", "pcm_f32le", vm])
    # sync check: the voice master must sit on the raw mics' timeline (camera sync was measured on them)
    qc["voice_vs_raw_lag_ms"] = [round(lag_samples(vm, args.tracks, t) / SR * 1000, 2) for t in (300.0, 1200.0, 2400.0)]
    voice = tebkit.load_audio(vm, SR)

    # 4. assemble
    xf = int(0.02 * SR)

    def cut(t0, t1):
        return voice[int(t0 * SR): int(t1 * SR)].copy()

    def join(parts):
        out = parts[0]
        ramp = np.linspace(0, 1, xf, dtype=np.float32)
        for p in parts[1:]:
            if len(out) >= xf and len(p) >= xf:
                mid = out[-xf:] * (1 - ramp) + p[:xf] * ramp
                out = np.concatenate([out[:-xf], mid, p[xf:]])
            else:
                out = np.concatenate([out, p])
        return out

    pieces, marks = [], {}
    for c in edl["cold_open"]:
        pieces.append(cut(c["src_t0"] - 0.05, c["src_t1"] + 0.15))
        pieces.append(np.zeros(int(0.3 * SR), np.float32))
    cold = join(pieces)
    marks["intro_start"] = len(cold) / SR
    intro = np.zeros(int(edl["intro_s"] * SR), np.float32)
    main_parts = [cut(s["src_t0"], s["src_t1"]) for s in edl["segments"]]
    body = join(main_parts)
    marks["main_start"] = marks["intro_start"] + len(intro) / SR
    marks["main_end"] = marks["main_start"] + len(body) / SR
    outro = np.zeros(int(edl["outro_s"] * SR), np.float32)
    ep_voice = np.concatenate([cold, intro, body, outro])
    total = len(ep_voice) / SR
    qc["assembly"] = {"total_s": round(total, 2), "edl_total_s": edl["total_s"], **{k: round(v, 2) for k, v in marks.items()}}

    # music bed with an exact envelope
    bed = tebkit.load_audio(args.bed, SR, mono=False)
    bed_L = loudness(args.bed)["I_lufs"]
    solo = 10 ** ((-21.0 - bed_L) / 20)      # music alone sits a little under the voices (-20)
    under = solo * 10 ** (-18 / 20)         # ducked bed: 18 dB under
    music = np.zeros((len(ep_voice), 2), np.float32)

    def place(bed_from, at, dur, env):
        a, n = int(at * SR), int(dur * SR)
        seg = bed[int(bed_from * SR): int(bed_from * SR) + n]
        n = min(len(seg), len(music) - a)
        t = np.arange(n) / SR
        music[a:a + n] += seg[:n] * env(t)[:, None]

    def env_intro(t):
        i0 = marks["main_start"] - marks["intro_start"]          # speech starts here (relative)
        e = np.where(t < 0.05, t / 0.05, 1.0) * solo
        duck = np.clip((t - (i0 - 0.6)) / 0.8, 0, 1)             # 0.8 s duck into the first words
        e = e * (1 - duck) + under * duck
        fade = np.clip(1 - (t - (i0 + 8)) / 4, 0, 1)             # 8 s under, 4 s fade out
        return (e * fade).astype(np.float32)

    intro_len = (marks["main_start"] - marks["intro_start"]) + 12.5
    place(args.bed_intro, marks["intro_start"], intro_len, env_intro)

    outro_start = marks["main_end"] - 20.0
    bed_len = len(bed) / SR

    def env_outro(t):
        last = marks["main_end"] - outro_start
        fade_in = np.clip(t / 3.0, 0, 1) * under
        up = np.clip((t - last) / 1.0, 0, 1)
        e = fade_in * (1 - up) + solo * up
        end = total - outro_start
        fade_out = np.clip((end - t) / 3.0, 0, 1)
        return (e * fade_out).astype(np.float32)

    outro_from = min(args.bed_outro_from, bed_len - (total - outro_start))
    place(outro_from, outro_start, total - outro_start, env_outro)

    mix = music + ep_voice[:, None]
    save(raw_mix, mix, ch=2)
    del music, mix

    return finish(args, O, qc, raw_mix, vm, act, edl)


def finish(args, O, qc, raw_mix, vm, act, edl):
    # 5. masters: linear gain + oversampled true-peak limiter (no AGC), see _tools/master.py
    sp_wav = os.path.join(O, "ep086_spotify.wav")
    qc["spotify_master"] = mastering.master(raw_mix, sp_wav, -16, -1.5, "wav")
    ff(["-i", sp_wav, "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "320k", "-id3v2_version", "3",
        "-metadata", "title=The Real Price of AI", "-metadata", "artist=The Energy Bridge",
        os.path.join(O, "ep086_spotify.mp3")])
    yt_wav = os.path.join(O, "ep086_youtube_audio.wav")
    qc["youtube_master"] = mastering.master(raw_mix, yt_wav, -14, -1.0, "wav")
    qc["spotify"] = loudness(sp_wav)
    qc["youtube"] = loudness(yt_wav)

    # noise floor below speech, measured on the voice master where both speakers are silent
    v = tebkit.load_audio(vm, SR)
    hop = int(0.05 * SR)
    n = len(v) // hop
    rms = 20 * np.log10(np.sqrt((v[: n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-12)
    talk = np.zeros(n, bool)
    for iv in act["own_speech"].values():
        for a, b in iv:
            talk[max(0, int(a / 0.05) - 6): int(b / 0.05) + 7] = True
    qc["noise_floor_below_speech_db"] = round(float(np.median(rms[talk]) - np.median(rms[~talk])), 1)
    qc["pause_frames_s"] = round(float((~talk).sum() * 0.05), 1)
    del v

    raw_sum = os.path.join(O, "work", "raw_sum.wav")
    if not os.path.exists(raw_sum):
        ff(["-i", args.tracks[0], "-i", args.tracks[1], "-filter_complex", "[0:a][1:a]amix=inputs=2:normalize=0",
            "-ar", str(SR), "-c:a", "pcm_f32le", raw_sum])
    for name, (t0, t1) in {"thesis": (edl["cold_open"][0]["src_t0"] - 1, edl["cold_open"][0]["src_t1"] + 1),
                           "crosstalk": (1659.0, 1676.0), "quiet-pauses": (655.0, 668.0)}.items():
        for tag, src in (("1_before_raw", raw_sum), ("2_after_master", vm)):
            tmp = os.path.join(O, "work", "ab_tmp.wav")
            ff(["-ss", str(t0), "-t", str(t1 - t0), "-i", src, "-c:a", "pcm_f32le", tmp])
            mastering.master(tmp, os.path.join(O, "ab", f"{name}_{tag}.wav"), -16, -1.5, "wav")
    os.remove(os.path.join(O, "work", "ab_tmp.wav"))

    problems = []
    if abs(qc["spotify"]["I_lufs"] + 16) > 0.5 or qc["spotify"]["TP_dbtp"] > -1.0:
        problems.append(f"spotify loudness {qc['spotify']}")
    if abs(qc["youtube"]["I_lufs"] + 14) > 0.5 or qc["youtube"]["TP_dbtp"] > -0.5:
        problems.append(f"youtube loudness {qc['youtube']}")
    if "assembly" in qc and abs(qc["assembly"]["total_s"] - edl["total_s"]) > 1.0:
        problems.append(f"assembled length {qc['assembly']['total_s']} s vs EDL {edl['total_s']} s")
    for name, b in qc["bleed"].items():
        if b["bleed_before_db"] - b["bleed_after_db"] < 15:
            problems.append(f"bleed reduction on {name} only {b['bleed_before_db'] - b['bleed_after_db']:.1f} dB")
    if qc["noise_floor_below_speech_db"] < 40:
        problems.append(f"noise floor only {qc['noise_floor_below_speech_db']} dB below speech")
    if any(abs(v) > 2 for v in qc.get("voice_vs_raw_lag_ms", [])):
        problems.append(f"voice master off the raw mics' timeline by {qc['voice_vs_raw_lag_ms']} ms (lip sync)")
    qc["verdict"] = "pass" if not problems else "fail: " + "; ".join(problems)
    tebkit.write_json(os.path.join(O, "qc.json"), qc)
    print(qc["verdict"], "|", json.dumps({k: qc.get(k) for k in ("spotify", "youtube", "bleed",
                                                                  "noise_floor_below_speech_db", "assembly")}))

if __name__ == "__main__":
    main()
