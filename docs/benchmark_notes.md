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
