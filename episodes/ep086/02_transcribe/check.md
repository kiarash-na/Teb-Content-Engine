pass

# 02_transcribe check (automatic)

- 7392 words in 284 turns; talk time {'daniel': 560.8, 'kiarash': 1216.6}
- agreement of the final transcript with each pass: {'mix30': 0.974, 'mix15': 0.9702, 'per_mic': 0.9683}
- disagreement spans decided: {'A: C agrees with mix': 64, 'B: C agrees with per-mic': 31, 'B: tie; per-mic preferred (clean track)': 5, 'B: per-mic only, energy/confidence supports it': 16, 'A: mix only; per-mic skipped': 4}
- gaps with speech but no words: 0; hallucination loops: 0; low-score words: 2.54%; bleed words dropped: 70; corrections applied: 4
- term hits: {'Kiarash': 2, '1slash': 0, 'Daniel Schaub': 0, 'The Energy Bridge': 1, 'OpenAI': 10, 'ChatGPT Plus': 1, 'ChatGPT Pro': 0, 'Anthropic': 12, 'Claude Pro': 0, 'Claude Max': 2, 'Gemini': 1, 'Sam Altman': 3, 'IEA': 0, 'Epoch AI': 0, 'SemiAnalysis': 0, 'terawatt hours': 1, 'data centers': 7, 'GPUs': 0, 'SMEs': 3}

Details and every decision: qc.json.

# QA by the model (2026-11-17)

- Read the full transcript. Content and wording are right; three independent ASR passes vote (mix 30 s, mix 15 s, per-mic), which recovered a 25 s passage at 33:11 that one pass skipped and removed Whisper's "Thank you." hallucinations.
- Corrections applied (corrections.tsv): The Garden → The Guardian, more open high → more overhyped, Mom → Mm., Three them → Three of them.
- Known minor issue: ~15 single words in crosstalk carry the wrong speaker label (e.g. 08:23 "these", 11:17 "chain", 44:02 "looking"). Text and timing are right; only the speaker tag is off. Fix later with per-word speaker overrides if the transcript is published with speaker labels.
- Verify by ear before quoting on screen: 13:08-13:20 ("iTunes", "2,000 to 300": probably "two, three thousand"), 41:55 "easy user" (probably "average user"), 26:06 "it's a DNS needed", 49:22 "Kira".
- Fact flags for the edit plan (said on air vs the sources): 01:44 Daniel says OpenAI revenue 3.5 B (source: 3.7 B); 26:35 "0.3 Wh ≈ one hour of TV" (source: minutes of TV); 00:02 the pre-roll says Kiarash's full surname, so it must be cut.
