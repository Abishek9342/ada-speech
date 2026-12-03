# ADA-STT architecture

## 1. Model

ADA-STT Tamil v0.1 keeps the OpenAI Whisper **base** architecture unchanged and only changes its weights.

| Part | Value |
|---|---|
| Type | Encoder-decoder Transformer (sequence-to-sequence) |
| Parameters | 74M |
| Input | 80-channel log-mel spectrogram, 16 kHz audio, 25 ms window / 10 ms hop, 30 s window (padded) |
| Encoder | 2 convolution layers (stride 2) + 6 Transformer blocks, width 512, 8 attention heads |
| Decoder | 6 Transformer blocks, width 512, 8 heads, cross-attention to the encoder |
| Vocabulary | Whisper multilingual byte-level BPE, 51,865 tokens (no new tokens added) |
| Task prompt | `<\|startoftranscript\|><\|ta\|><\|transcribe\|><\|notimestamps\|>` (or `<\|en\|>` for English) |
| Shipped format | CTranslate2, int8 weights (about 78 MB on disk) |

```mermaid
flowchart LR
    A[16 kHz audio] --> B[log-mel 80 x 3000]
    B --> C[Conv1d x2, stride 2]
    C --> D[6 x Transformer encoder blocks]
    D -->|cross-attention| E[6 x Transformer decoder blocks]
    P["prompt: SOT, ta, transcribe, notimestamps"] --> E
    E --> F[BPE tokens] --> G[Tamil text]
```

Why base and not small or large: the goal is real-time transcription on an ordinary laptop CPU with no
GPU. Base in int8 runs at a real-time factor of about 0.13 on 4 CPU threads using 256 MB of RAM; small is
3.3 times larger, and large-v3 (1.55B) is about 20 times larger.

## 2. Inference pipeline (what `ada-stt` does)

```mermaid
flowchart TD
    A[audio file: wav / mp3 / flac / m4a] --> B[decode + resample to 16 kHz mono]
    B --> C{longer than 15 s?}
    C -- no --> D[Silero VAD: drop silence]
    D --> E[beam search, beam 5, no timestamps, no previous-text conditioning]
    C -- yes --> F[Silero VAD: cut into speech chunks of at most 15 s]
    F --> G[batched beam search, 4 chunks at a time]
    E --> H[text]
    G --> H
```

- **Engine:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper) on CTranslate2, int8 on CPU
  (float16 on GPU also works).
- **Voice activity detection (VAD)** is always on by default. Without it, Whisper-style models write text
  on silence or noise (our non-speech test: 100% of clips get text without VAD, 0% with it).
- **15-second chunks for long audio.** The model is trained on single sentences (mostly under 15 s).
  Plain 30-second windows dropped whole sentences (1-minute test: CER 40-50%); 15-second VAD chunks
  bring long audio back to the short-clip level (3-minute test: CER 4.1%).
- **No timestamps, no conditioning on previous text:** matches how the model was trained and avoids
  repetition loops.

Code: `src/ada/stt/inference.py` (`Transcriber`), command line `src/ada/stt/cli.py` (`ada-stt`).

## 3. Training and release pipeline

```mermaid
flowchart LR
    R[raw corpora] --> P[prepare_data.py<br/>normalise, numbers to Tamil words,<br/>filters on train only]
    P --> A[audit_data.py<br/>quality + leak gate]
    A --> C[combine_data.py<br/>merge sources, cap per speaker,<br/>drop test sentences from train]
    C --> A2[audit again<br/>vs every test set]
    A2 --> T[train.py<br/>HF Seq2SeqTrainer, bf16,<br/>SpecAugment, phone/noise augmentation]
    T --> X[export_ct2.py<br/>int8 CTranslate2]
    X --> E[evaluate.py<br/>fixed lists, CI, paired tests]
    E --> B[benchmark_speed.py<br/>RTF, latency, RAM, long audio]
    B --> M[MODEL_CARD.md + publish_hf.py]
```

Nothing is trained on data that has not passed `audit_data.py` (bad transcripts, wrong script, empty or
overlong clips, and speaker / sentence / file overlap with every test set).

## 4. Training lineage

| Run | Starts from | Data | What it added |
|---|---|---|---|
| 4b | openai/whisper-base | Tamil only (CV, Kathbath, IISc-MILE), 354 h | clean retrain with zero test leakage |
| 4c | 4b | + 22,000 LibriSpeech English clips (9.8%) | per-clip language token; stops English being forgotten |
| **4d** | 4c | same as 4c | phone-line + noise augmentation on 30% / 30% of train clips |

4d is released as ADA-STT Tamil v0.1. Details: [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md).

## 5. Package layout

```
src/ada/
  text.py              normalisation + CER/WER (shared by training and evaluation)
  tamil_numbers.py     digits -> spoken Tamil number words
  stt/inference.py     Transcriber (faster-whisper, VAD, 15 s chunking)
  stt/augment.py       phone-line and noise degradation (training + test conditions)
  stt/baselines.py     non-Whisper baselines for evaluate.py (IndicConformer)
  stt/audit.py         data-quality and leak checks
  stt/cli.py           `ada-stt` command
scripts/stt/           prepare_data, audit_data, combine_data, train, export_ct2, evaluate, benchmark_speed
scripts/release/       publish_hf.py (dry run by default)
release/               MODEL_CARD.md, Hugging Face Space demo (Gradio)
evals/                 fixed, seeded test clip lists
configs/stt/           one YAML per training run
```
