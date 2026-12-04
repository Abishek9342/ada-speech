# How ADA-STT is evaluated

Everything here is implemented in `scripts/stt/evaluate.py` and `scripts/stt/benchmark_speed.py`, and every
number in the model card can be re-run from this repo.

## 1. Test lists

Fixed lists of clips (`evals/*.txt`, chosen once with a fixed seed by `scripts/stt/make_eval_lists.py`).
Every model is scored on exactly the same clips. Sources and licences: [DATASETS.md](DATASETS.md).

- **Unseen-speaker lists** (Kathbath test-unknown, IISc-MILE unseen) hold speakers that never appear in
  training or validation. This is the honest "new user" number.
- **Known-speaker lists** hold new sentences from speakers in training (a speaker-adaptation check).
- **FLEURS** is the public Tamil benchmark; reported three ways because its references write numbers as
  digits while ADA writes spoken Tamil number words: all clips; all clips with reference digits converted
  to spoken Tamil words (`--digits-to-words`, `src/ada/tamil_numbers.py`); and only clips with no digits.
- **Non-speech** clips (silence, noise, hum): the share of clips where the model writes anything.

### Why the test set is never used for decisions

Checkpoints are chosen on the validation (dev) split only, and test lists are only scored at the end.
Choosing on test would tune the model to those exact clips and make the published number better than what
users get. The leak gate in `audit_data.py` also guarantees zero speaker, sentence and file overlap between
train / dev and every test list.

## 2. Decoding settings (identical for every Whisper-family model)

| Setting | Value |
|---|---|
| Engine | faster-whisper / CTranslate2 |
| Precision | ADA model-card numbers: **CPU int8**. Large-model benchmark: GPU float16 for all models |
| Beam size | 5 |
| Voice activity detection | on (Silero VAD) |
| Timestamps | off |
| Condition on previous text | off |
| Audio over 15 s | VAD-cut 15-second chunks, batched |
| Language | forced (`ta` for Tamil lists, `en` for English lists); no auto-detect |

IndicConformer (not a Whisper model) runs through AI4Bharat's own ONNX wrapper with RNNT decoding, no VAD,
on CPU; its output goes through the same normalisation and scoring.

## 3. Text normalisation (before scoring)

`src/ada/text.py:normalize`, applied to both reference and hypothesis: Unicode NFC, zero-width / format
characters dropped, lower-case, punctuation and symbols replaced by spaces, whitespace collapsed. Vowel
signs and other combining marks are kept (Whisper's English normaliser strips them, which hides Tamil
errors). No other rewriting, so spelling and number-style differences
count as errors (except where `--digits-to-words` is stated).

## 4. Metrics

| Metric | Definition |
|---|---|
| **CER** (main) | character edit distance / reference characters, pooled over all clips |
| WER | word edit distance / reference words, pooled. Tamil words are long and agglutinative, so WER is 4-6 times CER; CER is the fairer Tamil metric |
| 95% interval | 1,000 bootstrap resamples of clips |
| Paired difference | both models on the same clips, 1,000 paired resamples; "real" only if the 95% interval excludes 0 |
| Error types | substitutions / deletions (dropped speech) / insertions (invented text), as % of reference characters |
| Per speaker | median, 90th percentile and worst speaker CER; male vs female (Kathbath file names) |
| Hallucination rate | non-speech lists only: % of clips with any output text |

## 5. Robustness conditions (`--degrade`)

Simulated with `src/ada/stt/augment.py`, seeded per clip so every model hears the identical degraded audio:

| Condition | Processing |
|---|---|
| `telephone` | resample to 8 kHz, 300-3400 Hz band-pass, G.711 mu-law 8-bit, back to 16 kHz |
| `noise10` | white, pink or brown noise (random per clip) at 10 dB SNR |
| `telephone_noise` | noise at 15 dB SNR, then the phone line |

These are simulations, not real phone recordings.

## 6. Speed (`benchmark_speed.py`)

Idle laptop CPU (Intel i7-13645HX), **4 threads** (a modest laptop), int8, 200 clips:

| Measure | Meaning |
|---|---|
| RTF | processing time / audio duration (below 1 = faster than real time) |
| Latency p50 / p95 / max | seconds per clip, including VAD and decoding |
| Peak RAM | resident memory of the process |
| Long audio | 25 test clips joined into one 3-minute file, transcribed end to end; CER and RTF |

The comparison models are measured the same way, one process per model, by `scripts/laptop/speed_compare.ps1`
(results in `logs/speed_compare.jsonl`, table in the technical report, section 7).

## 7. Reproduce

```bash
python scripts/stt/evaluate.py --list evals/kb_unseen_test_500.txt --language ta \
    --models models/ada-stt-base-tamen4d-ct2 large-v3 --json-out results.jsonl
python scripts/stt/evaluate.py --list evals/kb_unseen_test_500.txt --language ta --degrade telephone \
    --models models/ada-stt-base-tamen4d-ct2
python scripts/stt/benchmark_speed.py --list evals/kb_unseen_test_500.txt \
    --models models/ada-stt-base-tamen4d-ct2 --threads 4 --limit 200 --long-minutes 3
python scripts/stt/bench_table.py --in results.jsonl --out BENCHMARK.md
```
