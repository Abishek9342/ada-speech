# Datasets used by ADA-STT Tamil v0.1

All data is public and openly licensed. No private, customer or scraped audio is used anywhere.

## Training and validation

| Source | Licence | Language | Train clips | Train hours | Train speakers | Validation (dev) clips |
|---|---|---|---|---|---|---|
| [Mozilla Common Voice 27.0 Tamil](https://commonvoice.mozilla.org/) (validated clips) | CC0 1.0 | ta | 37,355 | 66.6 | 22* | 12,164 |
| [AI4Bharat Kathbath](https://huggingface.co/datasets/ai4bharat/Kathbath) (Tamil) | CC BY 4.0 | ta | 89,555 | 159.9 | 122 | 2,422 |
| [IISc-MILE Tamil ASR Corpus](https://www.openslr.org/127/) (OpenSLR 127) | CC BY 2.0 | ta | 75,175 | 127.8 | 622 | 869 |
| [LibriSpeech train-clean-100](https://www.openslr.org/12/) (OpenSLR 12) | CC BY 4.0 | en | 22,000 (sampled) | 77.5 | 251 | none |
| **Total** | | | **224,085** | **431.7** (354.3 Tamil) | **1,017** (766 Tamil) | 15,455 |

\* Common Voice speakers are capped at 5,000 clips each; a few very active volunteers record most Tamil clips.

Validation uses up to 400 clips per Tamil source (1,200 total) so no single corpus decides which checkpoint
wins. English has no validation set; it is checked on the English test sets after training.

## Test only (never used for training or checkpoint choice)

| Test set | Licence | What it measures |
|---|---|---|
| Common Voice ta test (500 clips) | CC0 1.0 | volunteer read speech, many recording setups |
| Kathbath test-unknown (500) | CC BY 4.0 | **unseen speakers** (no overlap with train or dev) |
| Kathbath test-known (300) | CC BY 4.0 | new sentences from speakers seen in training |
| IISc-MILE test, unseen speakers (500) | CC BY 2.0 | **unseen speakers** |
| IISc-MILE test, known speakers (300) | CC BY 2.0 | new sentences, known speakers |
| [Google FLEURS](https://huggingface.co/datasets/google/fleurs) `ta_in` test (300 / 673) | CC BY 4.0 | the standard public Tamil benchmark; never trained on |
| FLEURS `en_us` test (300) | CC BY 4.0 | English |
| [AI4Bharat Svarah](https://huggingface.co/datasets/ai4bharat/Svarah) (500) | CC BY 4.0 | Indian-accented English |
| Non-speech clips (`evals/nonspeech.txt`) | generated | silence, noise, hum: does the model invent text? |

Lists are fixed and seeded (`evals/*.txt`, made by `scripts/stt/make_eval_lists.py`), so every model is
scored on exactly the same clips.

## Preparation rules

- **Text:** Unicode NFC, punctuation removed, numbers written as spoken Tamil words (இருபத்தி நான்கு, not 24),
  Latin letters kept only for names. English (LibriSpeech) is lower-cased, no punctuation.
- **Filters touch train only.** Test and dev stay as published.
- **Leak gate (`audit_data.py`):** zero speaker, sentence and file overlap between train / dev and every
  test set above. Every test and dev sentence is removed from train. Final 4c/4d data: PASS, 0 overlap.
- **Quality audit:** empty or overlong clips (over 30 s), wrong-script labels, duplicates. 201,422 distinct
  Tamil sentences out of 202,094 Tamil train clips.

## Attribution

If you use ADA-STT, please also credit the corpora: Mozilla Common Voice; AI4Bharat Kathbath
(Javed et al., 2022, arXiv:2208.11761); IISc-MILE Tamil ASR Corpus (IISc MILE Lab, OpenSLR 127); LibriSpeech
(Panayotov et al., 2015); Google FLEURS (Conneau et al., 2022); AI4Bharat Svarah (Javed et al., 2023).
