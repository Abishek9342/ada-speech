---
language:
- ta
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
metrics:
- cer
- wer
---

# ADA-STT Tamil v0.1 (base, int8)

A small Tamil speech-to-text model that runs faster than real time on an ordinary laptop CPU, with no GPU.
It is OpenAI Whisper base (74M parameters) fine-tuned on about 354 hours of Tamil speech from 766 speakers,
then converted to int8 CTranslate2 (about 78 MB) for [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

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
| Common Voice ta (500) | **7.49** [6.7-8.3] | 17.90 | 29.00 |
| Kathbath, unseen speakers (500) | **5.64** [5.2-6.0] | 19.08 | 32.46 |
| Kathbath, known speakers (300) | **4.97** [4.5-5.5] | 18.53 | 32.36 |
| IISc-MILE, unseen speakers (500) | **4.98** [4.5-5.4] | 19.77 | 33.05 |
| IISc-MILE, known speakers (300) | **3.71** [3.1-4.4] | 19.75 | 30.09 |
| FLEURS ta, all (300) | **13.70** [11.2-16.7] | 30.87 | 54.09 |
| FLEURS ta, all, reference digits spelled out as Tamil words (300) | **11.24** [9.0-14.1] | (scoring) | |
| FLEURS ta, no digit clips (all 673) | **9.97** [8.3-11.8] | 28.51 | 49.76 |
| Non-speech clips, VAD on: share with any text | **0%** | 0% | 0% |

WER is much higher than CER for Tamil (for example 29.6% on Kathbath unseen): Tamil words are long, so one
wrong suffix makes the whole word wrong. Speed: real-time factor about 0.2 on a 20-thread laptop CPU
(5 seconds of audio in about 1 second).

## Training data

| Source | Licence | Use |
|---|---|---|
| Mozilla Common Voice Tamil | CC0 1.0 | train / dev / test |
| AI4Bharat Kathbath (Tamil) | CC BY 4.0 | train / dev / test |
| IISc-MILE Tamil ASR corpus (OpenSLR) | CC BY 4.0 | train / dev / test |
| Google FLEURS (Tamil) | CC BY 4.0 | test only |

Before training: every test and dev sentence was removed from train, validation speakers were kept apart
from test speakers, and every set passed an automated quality audit. Checkpoints were chosen on the
validation set only.

## Label style and known limits

- Numbers are written as Tamil words (இருபத்தி நான்கு, not 24), and there is no punctuation. FLEURS
  references write numbers as digits, so its "all" score is partly a style difference.
- English words in Latin letters are kept only for names. Pure English speech is not supported in v0.1
  (the model writes it in Tamil script); use stock Whisper for English.
- Trained on read and prompted speech recorded on phones and laptops. Expect higher error on
  telephone-quality (8 kHz) call audio, heavy background noise, overlapping speakers and strong dialects.
- Long recordings work with 15-second chunking (see "Use it"); tested on joined clips of a few minutes,
  not yet on hour-long recordings.

## Licence

Model weights: MIT (as Whisper). Please credit the training corpora above (CC BY 4.0 needs attribution).
