# ADA-STT Tamil v0.1 benchmark

CER % (lower is better) with a 95% bootstrap interval, same clips and same scoring for every model.
Bold = best in the row. Empty = not run for that model.

| Test list | **ADA-STT ta v0.1** (74M) | Whisper base (74M) | Whisper small (244M) | Whisper large-v3-turbo (809M) | Whisper large-v3 (1.55B) | vasista22 whisper-tamil-medium (769M) | AI4Bharat IndicConformer (600M) |
|---|---|---|---|---|---|---|---|
| Common Voice ta (500) | 7.05 [6.2-7.9] | 27.96 [26.6-29.4] | 17.62 [16.4-19.1] | 17.30 [15.9-18.8] | 10.98 [10.2-11.8] | 5.20 [4.6-5.8] | **4.38 [3.9-4.9]** |
| Kathbath, unseen speakers (500) | 5.12 [4.7-5.5] | 32.02 [30.7-33.3] | 19.05 [18.2-19.9] | 15.92 [15.0-16.9] | 11.33 [10.7-11.9] | **2.80 [2.5-3.1]** | 3.89 [3.6-4.2] |
| Kathbath, known speakers (300) | 4.47 [4.1-4.9] | 31.51 [29.9-33.2] | 18.51 [17.6-19.6] | 15.82 [14.7-17.2] | 11.04 [10.4-11.7] | **2.62 [2.3-3.0]** | 3.45 [3.1-3.8] |
| IISc-MILE, unseen speakers (500) | 4.54 [4.2-4.9] | 30.62 [28.8-32.5] | 19.66 [18.3-21.2] | 16.58 [15.0-18.4] | 13.79 [12.8-14.9] | **2.38 [2.1-2.7]** | 3.59 [3.3-3.9] |
| IISc-MILE, known speakers (300) | 3.13 [2.7-3.6] | 28.06 [26.0-30.4] | 18.99 [17.4-20.9] | 16.03 [14.1-18.4] | 11.47 [10.3-12.7] | **1.68 [1.4-2.0]** | 2.79 [2.4-3.2] |
| FLEURS ta, all (300) | 15.25 [11.5-19.9] | 48.35 [43.6-54.0] | 30.07 [26.1-34.6] | 28.74 [24.7-33.7] | 17.55 [14.0-22.0] | 12.76 [9.2-17.2] | **12.26 [9.0-16.3]** |
| FLEURS ta, digits spelled as words (300) | 12.76 [9.2-17.2] | 45.34 [41.2-50.2] | 30.04 [26.3-34.6] | 29.61 [25.6-34.2] | 19.79 [16.3-23.9] | 11.41 [8.0-15.5] | **9.91 [6.7-13.9]** |
| FLEURS ta, no-digit clips (673) | 10.68 [8.2-13.6] | 44.93 [41.6-48.3] | 27.49 [24.7-30.6] | 28.56 [25.4-31.5] | 16.07 [13.6-18.9] | 8.94 [6.5-11.7] | **7.83 [5.6-10.6]** |
| Kathbath unseen, phone line | 6.53 [5.9-7.2] | 35.86 [34.2-37.5] | 20.86 [19.8-21.8] | 18.32 [17.1-19.5] | 13.00 [12.2-13.8] | 4.57 [4.0-5.2] | **4.16 [3.9-4.5]** |
| Kathbath unseen, 10 dB noise | 7.52 [6.9-8.1] | 39.37 [37.7-41.1] | 24.24 [23.0-25.4] | 19.91 [18.7-21.1] | 14.19 [13.3-15.0] | **4.41 [4.0-4.8]** | 4.87 [4.5-5.3] |
| Kathbath unseen, phone + noise | 7.18 [6.6-7.7] | 39.08 [37.4-40.9] | 23.40 [22.3-24.4] | 19.64 [18.3-21.1] | 13.99 [13.2-14.7] | 5.67 [5.1-6.2] | **4.85 [4.5-5.3]** |
| IISc-MILE unseen, phone line | 4.82 [4.4-5.2] | 31.54 [29.9-33.3] | 20.22 [19.0-21.5] | 16.14 [14.9-17.5] | 14.52 [13.4-15.7] | **3.69 [3.3-4.1]** | 3.70 [3.4-4.0] |
| English: FLEURS en (300) | 12.69 [11.5-14.0] | 4.01 [3.5-4.6] | 2.87 [2.5-3.3] | 2.30 [1.9-2.6] | **2.25 [1.9-2.6]** |  |  |
| English: Svarah, Indian accents (500) | 43.50 [38.7-48.1] | 5.90 [5.2-6.8] | 4.45 [3.7-5.3] | 3.59 [3.0-4.3] | **3.39 [2.8-4.0]** |  |  |
| Non-speech: % clips with any text | **0%** | **0%** | **0%** | **0%** | **0%** | **0%** | **0%** |

## Paired difference against ADA-STT (CER points, same clips)

Negative = the other model makes fewer errors than ADA. '(=)' = the 95% interval crosses 0.

| Test list | Whisper base (74M) | Whisper small (244M) | Whisper large-v3-turbo (809M) | Whisper large-v3 (1.55B) | vasista22 whisper-tamil-medium (769M) | AI4Bharat IndicConformer (600M) |
|---|---|---|---|---|---|---|
| Common Voice ta (500) | +21.11 [+19.90, +22.26] | +10.76 [+9.86, +11.76] | +10.44 [+9.26, +11.67] | +4.12 [+3.51, +4.79] | -1.65 [-2.22, -1.13] | -2.62 [-3.22, -2.04] |
| Kathbath, unseen speakers (500) | +27.03 [+25.82, +28.22] | +14.05 [+13.29, +14.80] | +10.92 [+10.07, +11.84] | +6.33 [+5.82, +6.78] | -2.17 [-2.46, -1.89] | -1.14 [-1.44, -0.82] |
| Kathbath, known speakers (300) | +27.10 [+25.50, +28.87] | +14.09 [+13.16, +15.14] | +11.41 [+10.32, +12.64] | +6.63 [+6.00, +7.20] | -1.83 [-2.16, -1.51] | -1.10 [-1.40, -0.80] |
| IISc-MILE, unseen speakers (500) | +26.11 [+24.36, +27.99] | +15.16 [+13.80, +16.75] | +12.07 [+10.58, +13.72] | +9.29 [+8.27, +10.42] | -2.12 [-2.36, -1.88] | -0.96 [-1.19, -0.73] |
| IISc-MILE, known speakers (300) | +24.97 [+23.02, +27.19] | +15.89 [+14.35, +17.78] | +12.94 [+11.01, +15.22] | +8.37 [+7.27, +9.59] | -1.41 [-1.76, -1.08] | -0.33 [-0.68, +0.01] (=) |
| FLEURS ta, all (300) | +33.12 [+30.62, +36.07] | +14.84 [+12.45, +17.52] | +13.50 [+10.74, +16.39] | +2.32 [+0.66, +3.97] | -2.42 [-3.07, -1.85] | -2.98 [-3.99, -2.16] |
| FLEURS ta, digits spelled as words (300) | +32.61 [+30.23, +35.14] | +17.32 [+15.30, +19.58] | +16.89 [+14.06, +19.85] | +7.06 [+5.60, +8.65] | -1.25 [-1.88, -0.63] | -2.75 [-3.70, -2.02] |
| FLEURS ta, no-digit clips (673) | +34.17 [+31.91, +36.33] | +16.73 [+15.19, +18.27] | +17.80 [+15.45, +20.06] | +5.31 [+4.28, +6.39] | -1.81 [-2.19, -1.41] | -2.92 [-3.75, -2.27] |
| Kathbath unseen, phone line | +29.34 [+27.83, +30.93] | +14.33 [+13.53, +15.10] | +11.80 [+10.75, +12.89] | +6.48 [+5.99, +7.00] | -1.95 [-2.31, -1.62] | -2.38 [-3.02, -1.85] |
| Kathbath unseen, 10 dB noise | +31.81 [+30.31, +33.32] | +16.68 [+15.64, +17.67] | +12.35 [+11.30, +13.50] | +6.63 [+6.05, +7.19] | -3.12 [-3.54, -2.73] | -2.61 [-3.06, -2.17] |
| Kathbath unseen, phone + noise | +31.90 [+30.47, +33.59] | +16.22 [+15.31, +17.04] | +12.46 [+11.36, +13.68] | +6.81 [+6.26, +7.36] | -1.50 [-1.92, -1.09] | -2.37 [-2.80, -1.95] |
| IISc-MILE unseen, phone line | +26.75 [+25.23, +28.38] | +15.43 [+14.31, +16.65] | +11.35 [+10.22, +12.69] | +9.73 [+8.67, +10.88] | -1.09 [-1.35, -0.82] | -1.12 [-1.39, -0.88] |
| English: FLEURS en (300) | -8.89 [-10.14, -7.78] | -10.04 [-11.34, -8.90] | -10.60 [-11.91, -9.42] | -10.65 [-11.91, -9.46] |  |  |
| English: Svarah, Indian accents (500) | -37.49 [-41.89, -32.96] | -38.93 [-43.32, -34.40] | -39.79 [-44.35, -35.13] | -39.99 [-44.52, -35.33] |  |  |

## How to read this

- **Hardware.** ADA's column is the release model as shipped: CTranslate2 int8 on a laptop CPU (4 threads).
  Every other Whisper-family model ran on the laptop GPU in fp16 through faster-whisper, and
  IndicConformer ran on CPU through AI4Bharat's ONNX wrapper. CER does not depend on the device; int8
  costs ADA about 0.05 CER points against float32. Speed numbers in these runs are not comparable (three
  benchmark jobs shared one GPU), so speed is reported separately in `EVALUATION.md`.
- **Same decoding for every Whisper-family model:** beam 5, Silero VAD on, language forced to Tamil
  (English lists: English). Same text normalisation and scoring for all models.
- **vasista22/whisper-tamil-medium** was fine-tuned on several Indian Tamil corpora, including IISc-MILE and
  ULCA sources. Its MILE and Kathbath scores may be in-domain or partly contaminated. Common Voice and
  FLEURS are the cleanest comparison for it.
- **AI4Bharat IndicConformer-600M** was trained on data that includes Kathbath's training split, so its
  Kathbath scores are in-domain. It is decoded with RNNT, on CPU, and has no voice-activity filter
  (`vad_filter` is ignored), so the non-speech test runs on its raw output.
- **Digits.** ADA writes numbers as Tamil words. "Digits spelled as words" converts digits in references and
  hypotheses to Tamil words before scoring. Stock Whisper mixes digits and words, so it does not gain.
- **Paired differences** use the same clips for both models and 1000 bootstrap resamples. An interval that
  crosses 0 is marked (=): no real difference.
- Blank cells: the two Tamil-only specialists were not run on the English lists.

## Summary

- ADA (74M) has fewer errors than every stock Whisper model, including large-v3 (1.55B), on every Tamil
  list. The gap to large-v3 is 2.3 to 9.7 CER points, phone and noise lists included (large-v3 makes 1.2x to 3.7x as many errors), all real
  differences.
- The two Tamil specialists, 8 to 10 times larger than ADA, are better than ADA on almost every list:
  by 1.1 to 3.1 points for vasista22 and 0.3 to 3.0 points for IndicConformer (the MILE known-speakers
  gap is not a real difference). That includes the phone-line and noise conditions.
- English is ADA's weak side. Every stock Whisper model is far better on English: on FLEURS en ADA has 12.7 CER against 2.3 for large-v3, and on Indian-accented English (Svarah) 43.5 against 3.4. ADA keeps only basic English; use stock Whisper for English audio.
- ADA's case is size and cost: 78 MB, CPU only, faster than real time, MIT licence, with accuracy within
  about 1 to 3 CER points of models ten times its size.
