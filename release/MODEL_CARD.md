---
language:
- ta
- en
license: mit
library_name: ctranslate2
pipeline_tag: automatic-speech-recognition
base_model: openai/whisper-base
tags:
- whisper
- tamil
- speech-recognition
- faster-whisper
- cpu
datasets:
- mozilla-foundation/common_voice
- ai4bharat/kathbath
- openslr/librispeech_asr
metrics:
- cer
- wer
---

# ADA-STT Tamil v0.1 (base, int8)

A small Tamil speech-to-text model that runs faster than real time on an ordinary laptop CPU, with no GPU.
It is OpenAI Whisper base (74M parameters) fine-tuned on about 354 hours of Tamil speech from 766 speakers
(plus about 78 hours of English so it keeps English), trained to cope with phone-line audio and background
noise, then converted to int8 CTranslate2 (about 78 MB) for [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

Code, training recipe and evaluation lists: https://github.com/Abishek9342/ada-speech

## Use it

```bash
pip install ada-speech
ada-stt recording.wav            # Tamil by default
```

```python
from faster_whisper import BatchedInferencePipeline, WhisperModel

model = BatchedInferencePipeline(WhisperModel("abishek-aiml/ada-stt-tamil-base", device="cpu", compute_type="int8"))
segments, info = model.transcribe("recording.wav", language="ta", beam_size=5, batch_size=4,
                                  chunk_length=15, without_timestamps=True)
print(" ".join(s.text.strip() for s in segments))
```

Two settings matter (both are the defaults in `ada-stt`):
- **Voice activity detection on** (the batched pipeline always uses it). Without it the model writes text
  on silence or noise.
- **Chunks of at most 15 seconds for long audio.** The model is trained on single sentences; plain
  30-second windows drop whole sentences (1-minute test: CER 40-50% vs about 4% with 15 s chunks).

## Results

Character error rate (CER %, lower is better) with a 95% bootstrap interval, on fixed, seeded clip lists
(laptop CPU, int8, beam 5, VAD on). "Unseen" lists hold speakers that never appear in training or
validation; "known" lists hold new sentences from speakers that are in training.

| Test list | ADA-STT Tamil v0.1 | Whisper small (244M) | Whisper base (74M) |
|---|---|---|---|
| Common Voice ta (500) | **7.05** [6.2-7.9] | 17.90 | 29.00 |
| Kathbath, unseen speakers (500) | **5.12** [4.7-5.6] | 19.08 | 32.46 |
| Kathbath, known speakers (300) | **4.47** [4.1-4.9] | 18.53 | 32.36 |
| IISc-MILE, unseen speakers (500) | **4.54** [4.2-4.9] | 19.77 | 33.05 |
| IISc-MILE, known speakers (300) | **3.13** [2.7-3.6] | 19.75 | 30.09 |
| FLEURS ta, all (300) | **15.25** [11.5-20.0] | 30.87* | 54.09* |
| FLEURS ta, all, reference digits spelled out as Tamil words (300) | **12.76** [9.2-17.2] | | |
| FLEURS ta, no digit clips (all 673) | **10.68** [8.2-13.6] | 28.51* | 49.76* |
| Non-speech clips, VAD on: share with any text | **0%** | 0% | 0% |

\* Stock Whisper FLEURS scores were measured before long clips (over 15 s) moved to 15-second chunking, so
they are not exactly comparable on those clips.

**Phone-line and noisy audio** (Kathbath / MILE unseen speakers, degraded with a fixed seed per clip:
8 kHz 300-3400 Hz mu-law phone line, and/or coloured noise at 10-15 dB SNR):

| Condition | CER % |
|---|---|
| Kathbath, phone line | 6.53 [5.9-7.2] |
| Kathbath, 10 dB noise | 7.52 [6.9-8.1] |
| Kathbath, phone line + noise | 7.18 [6.6-7.7] |
| IISc-MILE, phone line | 4.82 [4.4-5.2] |

These are simulated conditions, not real call recordings.

**English** (CER %): FLEURS en 12.69 [11.5-14.0], Svarah (Indian-accented English) 43.5 [38.7-48.1].

WER is much higher than CER for Tamil (for example 27.7% on Kathbath unseen): Tamil words are long, so one
wrong suffix makes the whole word wrong.

**Speed** (laptop CPU, 4 threads, int8): real-time factor 0.13 (5 seconds of audio in about 0.65 seconds),
median latency 0.74 s per clip, peak memory 256 MB. A 3-minute recording: CER 4.1%, real-time factor 0.10.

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

## Training data

| Source | Licence | Use |
|---|---|---|
| Mozilla Common Voice Tamil | CC0 1.0 | train / dev / test |
| AI4Bharat Kathbath (Tamil) | CC BY 4.0 | train / dev / test |
| IISc-MILE Tamil ASR corpus (OpenSLR 127) | CC BY 2.0 | train / dev / test |
| LibriSpeech train-clean-100 (English, OpenSLR 12) | CC BY 4.0 | train (22,000 clips) |
| Google FLEURS (Tamil, English) | CC BY 4.0 | test only |
| Svarah (Indian-accented English, AI4Bharat) | CC BY 4.0 | test only |

Before training: every test and dev sentence was removed from train, validation speakers were kept apart
from test speakers, and every set passed an automated quality audit. Checkpoints were chosen on the
validation set only. During training, 30% of clips were turned into phone-line audio and 30% had noise
added (validation clips stayed clean).

## Label style and known limits

- Numbers are written as Tamil words (இருபத்தி நான்கு, not 24), and there is no punctuation. FLEURS
  references write numbers as digits, so its "all" score is partly a style difference.
- English: pass `language="en"` for English speech. It works on clear English (FLEURS CER 12.7) but is
  weak on Indian-accented English (Svarah CER 43.5). For English audio, use stock Whisper (the `ada-stt` command
  does this for you: `--language en` loads stock Whisper base, `--english-model small` for more accuracy;
  adding Indian
  English to this model cost Tamil accuracy, and a separately fine-tuned English model only tied stock
  Whisper base).
  Mixed Tamil-English in one sentence is not yet tested.
- Trained on read and prompted speech. Phone-line and noise robustness is tested on simulated audio
  only; real call recordings, overlapping speakers and strong dialects are not yet tested.
- Long recordings work with 15-second chunking (see "Use it"); tested on joined clips of a few minutes,
  not yet on hour-long recordings.

## Licence

Model weights: MIT (as Whisper). Please credit the training corpora above (CC BY 2.0 / 4.0 need attribution).
