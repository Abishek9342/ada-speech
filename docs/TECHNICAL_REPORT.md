# ADA-STT Tamil v0.1: technical report

**ADA-STT Tamil v0.1** is a 74M-parameter Tamil speech-to-text model that runs faster than real time on
an ordinary laptop CPU (no GPU), shipped as a 78 MB int8 model. It is OpenAI Whisper base fine-tuned on
354 hours of openly licensed Tamil speech (766 speakers) plus 78 hours of English, with phone-line and
noise augmentation. Weights and code are MIT licensed.

Contents: 1 Motivation · 2 Model · 3 Data · 4 Training · 5 Evaluation · 6 Results · 7 Speed ·
8 Limitations · 9 Reproducing · 10 Licence and citation

## 1. Motivation

Tamil has about 80 million speakers, but good open Tamil speech recognition mostly means large models
(600M to 1.5B parameters) that need a GPU. Stock small Whisper models are fast but weak on Tamil (CER
18-33% on our test lists). ADA-STT targets the gap: a model small enough for a laptop CPU, phone-class
servers or offline apps, with accuracy close to much larger models, and with a transparent, reproducible
evaluation (fixed clip lists, confidence intervals, paired tests, zero test leakage).

## 2. Model

Whisper base architecture, unchanged (6 + 6 Transformer layers, width 512, 74M parameters, Whisper's
multilingual tokenizer). Exported to CTranslate2 int8 and run with faster-whisper, Silero VAD and
15-second chunking for long audio. Full diagrams: [ARCHITECTURE.md](ARCHITECTURE.md).

## 3. Data

| Source | Licence | Hours (train) | Speakers |
|---|---|---|---|
| Mozilla Common Voice 27.0 Tamil | CC0 1.0 | 66.6 | 22 (capped at 5,000 clips each) |
| AI4Bharat Kathbath (Tamil) | CC BY 4.0 | 159.9 | 122 |
| IISc-MILE Tamil ASR Corpus | CC BY 2.0 | 127.8 | 622 |
| LibriSpeech train-clean-100 (English, 22,000 clips) | CC BY 4.0 | 77.5 | 251 |
| **Total** | | **431.7** | **1,017** |

Labels: Unicode NFC, no punctuation, numbers as spoken Tamil words, Latin letters only for names. An
automated audit (`audit_data.py`) checks every set for bad labels, wrong script, empty or overlong clips,
duplicates, and speaker / sentence / file overlap with every test set; the final data passed with zero
overlap. Details: [DATASETS.md](DATASETS.md).

## 4. Training

Three stages, each continuing from the previous one (one laptop RTX 5050 8 GB, bf16, batch 16,
gradient checkpointing, SpecAugment time and frequency masking 5%):

| Stage | From | Data | LR (peak) | Steps | What it fixed / added |
|---|---|---|---|---|---|
| 4b | openai/whisper-base | Tamil 354 h | 2.5e-5 | 20,000 | clean Tamil base, no leakage |
| 4c | 4b | + 9.8% English | 1.5e-5 | 16,000 | English had been forgotten (FLEURS en CER 95 -> 12) |
| **4d** | 4c | same | 1.0e-5 | 16,000 | phone-line + noise augmentation |

- **Per-clip language token.** Each training clip is prompted with its own language (`<|ta|>` or `<|en|>`),
  so English clips teach English rather than Tamil-script English.
- **Augmentation (4d).** 30% of training clips pass through a simulated phone line (8 kHz, 300-3400 Hz,
  mu-law 8-bit) and 30% get coloured noise at 5-30 dB SNR, plus a random gain of +-6 dB. Validation clips
  stay clean so checkpoints are comparable across runs.
- **Checkpoint choice** on validation CER only (400 clips per Tamil source). 4d validation CER: 5.55 at
  2k steps to 5.19 at 14k.

Each stage was accepted only if, in a paired test on the same clips, no clean Tamil list got worse:

| Change | Phone / noise lists | Clean Tamil lists | English |
|---|---|---|---|
| 4b -> 4c | not measured | 4 better, 2 equal | FLEURS en 95.3 -> 12.0, Svarah 103 -> 41 |
| 4c -> 4d | all 4 better (-0.3 to -1.3 CER points) | 1 better, 7 equal | slightly worse (FLEURS en +0.7) |
| 4d -> 4e (rejected) | all 4 worse (+0.3 to +0.5 CER points) | 2 worse, 1 borderline, 2 equal | Svarah 44.2 -> 19.6, FLEURS en 12.7 -> 11.8 |

**Run 4e: an Indian-English experiment, not shipped.** 4e continued 4d for 16,000 steps with Indian-accented
English at about 25% of the training clips: 57,231 clips from Common Voice 26.0 English, accent group "India and
South Asia" (CC0, Mozilla's official speaker-disjoint splits, at most 400 clips per speaker), plus 11,000
LibriSpeech clips. Every English test sentence was removed from training, and the leak check passed. English
improved a lot: Svarah CER 44.2 -> 19.6, Common Voice India test 30.8 -> 10.9, FLEURS en 12.7 -> 11.8 (all
significant in the paired test). But it stayed far from stock Whisper base (Svarah 5.9, FLEURS en 4.0), and
Tamil got slightly worse: Common Voice +0.36 and IISc-MILE unseen +0.23 CER points (both significant), and
Kathbath unseen +0.18 (borderline). At 74M parameters one model trades Tamil accuracy for English. 4d stays
the release.

**Run 5: a separate English model, not shipped.** Stock Whisper base fine-tuned for 10,000 steps on the same
Indian English (57,231 CV India clips) plus all 28,539 LibriSpeech train-clean-100 clips, with the same
phone/noise augmentation (config `configs/stt/whisper-base-en5-8gb.yaml`; best validation CER 5.24 at 9k
steps). Paired against stock base on the same clips, CER %:

| Test list | Stock base | Run 5 | Clips without digits: base / run 5 |
|---|---|---|---|
| Svarah, Indian English (500) | **6.07** | 12.11 | 5.35 / 5.41 (equal) |
| FLEURS en (300) | **4.13** | 7.22 | **3.56** / 4.07 (worse) |
| Common Voice India test (500) | 6.41 | **5.25** | same (no digits) |
| Svarah, phone line | **8.52** | 13.93 | 7.87 / 7.45 (equal) |
| Svarah, 10 dB noise | **11.11** | 16.57 | 10.69 / 10.26 (equal) |
| Svarah, phone + noise | **12.92** | 17.30 | 12.53 / **11.09** (better) |

Most of the raw gap is number style, not hearing: the training text spells numbers out (LibriSpeech style,
and digit clips were dropped), so run 5 writes "seven six eight" where Svarah and FLEURS write "768", and each
digit becomes several inserted characters. On clips whose reference has no digits, run 5 ties stock base on
Svarah, is better only on Common Voice India (its own domain) and on phone + noise, and is slightly worse on
FLEURS. That is not enough to ship a second model: for English, stock Whisper base is as good. Beating it
needs English data closer to real Indian conversation than read Common Voice prompts, and digits in the
labels.

## 5. Evaluation protocol

Fixed seeded clip lists, the same normalisation for every model, CER as the main metric with 95%
bootstrap intervals, paired bootstrap tests between models, error-type and per-speaker breakdowns,
a non-speech hallucination test, simulated phone / noise conditions, and a CPU speed benchmark.
Full parameters: [EVALUATION.md](EVALUATION.md).

## 6. Results

ADA-STT Tamil v0.1, laptop CPU, int8, beam 5, VAD on. CER % [95% interval]:

| Test list | ADA-STT v0.1 | Whisper small (244M) | Whisper base (74M) |
|---|---|---|---|
| Common Voice ta (500) | **7.05** [6.2-7.9] | 17.90 | 29.00 |
| Kathbath, unseen speakers (500) | **5.12** [4.7-5.6] | 19.08 | 32.46 |
| Kathbath, known speakers (300) | **4.47** [4.1-4.9] | 18.53 | 32.36 |
| IISc-MILE, unseen speakers (500) | **4.54** [4.2-4.9] | 19.77 | 33.05 |
| IISc-MILE, known speakers (300) | **3.13** [2.7-3.6] | 19.75 | 30.09 |
| FLEURS ta, no-digit clips (673) | **10.68** [8.2-13.6] | 28.51 | 49.76 |
| FLEURS ta, digits as words (300) | **12.76** [9.2-17.2] | | |
| Phone line (Kathbath unseen) | **6.53** [5.9-7.2] | | |
| 10 dB noise (Kathbath unseen) | **7.52** [6.9-8.1] | | |
| Non-speech: clips with any text | **0%** | 0% | 0% |

**Against larger models** (same clips, same scoring; full table and paired tests in
[BENCHMARK.md](https://github.com/Abishek9342/ada-speech/blob/main/docs/BENCHMARK.md)):

| Test list (CER %) | ADA-STT v0.1 (74M) | Whisper large-v3 (1.55B) | vasista22 Tamil-medium (769M) | IndicConformer (600M) |
|---|---|---|---|---|
| Common Voice ta | 7.05 | 10.98 | 5.20 | **4.38** |
| Kathbath, unseen speakers | 5.12 | 11.33 | **2.80**\* | 3.89† |
| IISc-MILE, unseen speakers | 4.54 | 13.79 | **2.38**\* | 3.59 |
| FLEURS ta, no-digit clips | 10.68 | 16.07 | 8.94 | **7.83** |
| Kathbath, phone line | 6.53 | 13.00 | 4.57 | **4.16** |

ADA beats every stock Whisper model, large-v3 included, on every Tamil list. The two Tamil specialists,
8 to 10 times larger, are 1 to 3 CER points better than ADA almost everywhere, phone and noise included.
ADA trades those points for size: 78 MB, CPU only, faster than real time. English is weak: stock Whisper is far better there (FLEURS en 12.7 CER for ADA vs 2.3 for large-v3).
\* vasista22 was trained on corpora that include IISc-MILE, so these may be in-domain.
† IndicConformer's training data includes Kathbath's training split.

Error breakdown (CER points, substitutions / deletions / insertions): Kathbath unseen 1.99 / 1.68 / 1.45,
IISc-MILE unseen 1.87 / 1.53 / 1.14. Per speaker on Kathbath unseen: median 4.5, 90th percentile 5.8,
worst 9.7; female 3.8 vs male 6.5, a gap to watch. WER is 27.7% on Kathbath unseen: one wrong suffix makes
a whole long Tamil word wrong, so CER is the fairer Tamil metric.

## 7. Speed and footprint

Idle laptop CPU (i7-13645HX), 4 threads, int8, 200 clips:

| Measure | Value |
|---|---|
| Real-time factor | 0.13 (5 s of audio in about 0.65 s) |
| Median latency per clip | 0.74 s (p95 1.01 s) |
| Peak RAM | 256 MB |
| Model size | about 78 MB |
| 3-minute recording | CER 4.1%, RTF 0.10 |
| int8 vs float32 accuracy | 5.64 vs 5.59 CER (Kathbath unseen, 4b): 0.05 points |

**Against the comparison models on the same CPU** (4 threads, 200 Kathbath unseen clips, one process per
model, int8 where the runtime allows; `scripts/laptop/speed_compare.ps1`, `logs/speed_compare.jsonl`):

| Model | Real-time factor | Median latency | Size on disk | Peak RAM | 3-min recording CER |
|---|---|---|---|---|---|
| **ADA-STT v0.1** (74M, int8) | **0.17** | **1.0 s** | **81 MB** | **185 MB** | 4.1 |
| IndicConformer (600M) | 0.24 | 1.6 s | not measured | not measured | 3.6 |
| vasista22 Tamil-medium (769M, int8) | 1.19 | 6.7 s | 1,529 MB | 901 MB | 2.4 |
| Whisper large-v3-turbo (809M, int8) | 1.07 | 6.1 s | | 921 MB | 22.8 |
| Whisper large-v3 (1.55B, int8) | 1.65 | 10.2 s | | 1,665 MB | 9.5 |

The three large Whisper-family models run slower than real time on this CPU. IndicConformer is close to ADA
in speed; its size and memory were not captured (loaded through its own runtime). ADA's numbers here are from
the same run as the others, so they differ slightly from the idle-laptop table above.

## 8. Limitations

- Trained on read and prompted speech. Conversational speech, overlapping speakers, strong regional
  dialects and real telephone recordings are not yet tested (phone and noise results are simulated).
- Code-mixed Tamil-English in one sentence is not yet measured.
- Indian-accented English is weak (Svarah CER 43.5); clear English works (FLEURS en 12.7). Mixing more
  Indian English into this model (run 4e) cost Tamil accuracy, and a separate fine-tuned English model
  (run 5) only tied stock Whisper base. Use stock Whisper for English audio.
- Numbers are written as Tamil words; there is no punctuation or capitalisation.
- Common Voice Tamil is dominated by a few volunteer voices; per-speaker spread is reported to catch this.

## 9. Reproducing

Everything runs from this repo: data preparation and audit, training configs
(`configs/stt/whisper-base-clean4b-8gb.yaml`, `whisper-base-tamen4c-8gb.yaml`, `whisper-base-tamen4d-8gb.yaml`),
export, evaluation lists, and the scripts that produced every table (see [EVALUATION.md](EVALUATION.md) §7).
Raw run logs: [logs/RUN4C_4D_LOG.md](logs/RUN4C_4D_LOG.md).

## 10. Licence and citation

Model weights and code: **MIT** (the same licence as OpenAI Whisper). Training corpora are CC0 / CC BY 2.0 /
CC BY 4.0; please credit them (list in [DATASETS.md](DATASETS.md#attribution)).

```bibtex
@misc{ada_stt_tamil_2026,
  title  = {ADA-STT Tamil v0.1: a CPU-friendly Tamil speech recognition model},
  author = {{ADA contributors}},
  year   = {2026},
  url    = {https://github.com/Abishek9342/ada-speech}
}
```
