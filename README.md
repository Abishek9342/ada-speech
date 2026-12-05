# ADA-STT: Tamil speech-to-text that runs on a laptop CPU

**ADA-STT Tamil v0.1** is a small, open Tamil speech recognition model: OpenAI Whisper base (74M
parameters) fine-tuned on 354 hours of openly licensed Tamil speech, shipped as a **78 MB int8 model** that
transcribes **about 7 times faster than real time on 4 CPU threads**, with no GPU and no internet.

- **Accurate:** CER 3-7% on Tamil test sets with unseen speakers, about 3.5x fewer errors than stock
  Whisper small (a model 3x its size). [Full benchmark](https://github.com/Abishek9342/ada-speech/blob/main/docs/BENCHMARK.md)
  against Whisper large-v3, large-v3-turbo, a Tamil Whisper-medium and AI4Bharat IndicConformer.
- **Robust:** trained with simulated phone-line and background-noise audio (CER 6.5% on phone-line audio).
- **Honest numbers:** fixed test lists, 95% confidence intervals, paired tests, zero train/test leakage.
- **Open:** MIT licence; trained only on public CC0 / CC BY data; every result is reproducible from this repo.

## Use it

```bash
pip install ada-speech
ada-stt recording.wav                 # Tamil by default; downloads the model once (78 MB)
ada-stt talk.mp3 --language en        # English: uses stock Whisper base automatically
```

```python
from ada.stt import Transcriber

stt = Transcriber("abishek-aiml/ada-stt-tamil-base")   # CPU, int8
print(stt.transcribe("recording.wav", language="ta").text)
```

Or with plain faster-whisper:

```python
from faster_whisper import BatchedInferencePipeline, WhisperModel

model = BatchedInferencePipeline(WhisperModel("abishek-aiml/ada-stt-tamil-base", device="cpu", compute_type="int8"))
segments, _ = model.transcribe("recording.wav", language="ta", beam_size=5, batch_size=4,
                               chunk_length=15, without_timestamps=True)
print(" ".join(s.text.strip() for s in segments))
```

Keep voice activity detection on and use 15-second chunks for long audio (both are the `ada-stt` defaults):
the model is trained on single sentences.

## Results

CER % (lower is better), laptop CPU, int8, beam 5, VAD on:

| Test list | ADA-STT v0.1 (74M) | Whisper small (244M) | Whisper base (74M) |
|---|---|---|---|
| Common Voice ta | **7.05** | 17.90 | 29.00 |
| Kathbath, unseen speakers | **5.12** | 19.08 | 32.46 |
| IISc-MILE, unseen speakers | **4.54** | 19.77 | 33.05 |
| FLEURS ta, no-digit clips | **10.68** | 28.51 | 49.76 |
| Phone-line audio (Kathbath unseen) | **6.53** | | |
| Silence / noise clips with any text (VAD on) | **0%** | 0% | 0% |

Speed: real-time factor 0.13 on 4 threads (5 s of audio in about 0.65 s), 0.74 s median latency per clip,
256 MB RAM. A 3-minute recording: CER 4.1%. On the same CPU, vasista22 Tamil-medium and Whisper large-v3
run slower than real time (RTF 1.19 and 1.65); full table in the
[technical report](https://github.com/Abishek9342/ada-speech/blob/main/docs/TECHNICAL_REPORT.md#7-speed-and-footprint).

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
Adding Indian English to this model (run 4e) cut its Svarah CER from 44 to 20 but made Tamil slightly
worse, so it was not shipped. A separately fine-tuned English model (run 5) only tied stock Whisper base,
so for English audio use stock Whisper.
\* vasista22 was trained on corpora that include IISc-MILE, so these may be in-domain.
† IndicConformer's training data includes Kathbath's training split.

## Documentation

| Document | What is in it |
|---|---|
| [Model card](https://github.com/Abishek9342/ada-speech/blob/main/release/MODEL_CARD.md) | use, results, data, limits |
| [Technical report](https://github.com/Abishek9342/ada-speech/blob/main/docs/TECHNICAL_REPORT.md) | data, training, evaluation, results, speed, limitations |
| [Benchmark](https://github.com/Abishek9342/ada-speech/blob/main/docs/BENCHMARK.md) | ADA vs Whisper base / small / large-v3 / large-v3-turbo, Tamil Whisper-medium, IndicConformer |
| [Architecture](https://github.com/Abishek9342/ada-speech/blob/main/docs/ARCHITECTURE.md) | model, inference pipeline, training pipeline |
| [Datasets](https://github.com/Abishek9342/ada-speech/blob/main/docs/DATASETS.md) | sources, licences, hours, speakers, leak checks |
| [Evaluation](https://github.com/Abishek9342/ada-speech/blob/main/docs/EVALUATION.md) | test lists, decoding settings, metrics, reproduce commands |

## Train or reproduce it (GPU)

See [docs/SETUP_WINDOWS.md](https://github.com/Abishek9342/ada-speech/blob/main/docs/SETUP_WINDOWS.md).

```bash
pip install -e ".[train,export,dev]"
python scripts/stt/prepare_data.py --format commonvoice --src path/to/cv/ta --out data/stt/cv-ta
python scripts/stt/audit_data.py --data data/stt/cv-ta                      # quality + leak gate
python scripts/stt/train.py --config configs/stt/whisper-base-tamen4d-8gb.yaml
python scripts/stt/export_ct2.py --model models/ada-stt-base-tamen4d/final --out models/ada-stt-ct2
python scripts/stt/evaluate.py --list evals/kb_unseen_test_500.txt --language ta --models models/ada-stt-ct2
```

## Project

ADA is an open family of small, CPU-friendly encoder-decoder models. ADA-STT Tamil is the first release;
other South Indian languages and text-to-speech / translation models are planned.

```
src/ada/        text normalisation, Tamil numbers, STT inference, augmentation, CLI
scripts/stt/    prepare, audit, combine, train, export, evaluate, speed benchmark
evals/          fixed, seeded test clip lists
configs/stt/    one YAML per training run
release/        model card, Hugging Face Space demo
docs/           technical report, benchmark, architecture, datasets, evaluation
```

## Licence

Code and model weights: **MIT** (same as OpenAI Whisper). Training data: Mozilla Common Voice (CC0),
AI4Bharat Kathbath (CC BY 4.0), IISc-MILE Tamil (CC BY 2.0), LibriSpeech (CC BY 4.0). Please credit them.
