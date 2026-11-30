# ADA status (live, overnight 30 Nov to 1 Dec 2026)

Last updated 2026-11-30 18:25 IST by the status agent. Same table as "Progress by language (live)" in the
strategy doc (https://claude.ai/artifact/UHADYTuvunfxr1Pe16f24a). Filled from logs/, C:\ada-data\raw logs and git.

| Language | Step | Status | Numbers / notes | Updated |
| --- | --- | --- | --- | --- |
| Tamil | Run 4b scoring: 7 fixed lists + non-speech | Running | 6 of 8 done. CER: CV 7.49, KB unseen 5.64, KB known 4.97, MILE unseen 4.98, MILE known 3.71, FLEURS all 13.70. Left: FLEURS no-digits, non-speech | 30 Nov 18:25 |
| Tamil | Run 4b vs run 3 verdict | Waiting (on scoring) | 4b vs run 3: CV 7.49 vs 7.40, KB unseen 5.64 vs 5.48, KB known 4.97 vs 4.77, MILE unseen 4.98 vs 4.90, MILE known 3.71 vs 3.75, FLEURS all 13.70 vs 13.89. All inside the CIs; run 3 ahead on 4 of 6, 4b on 2 | 30 Nov 18:25 |
| Tamil | Release-bar check (beat stock small on every list, FLEURS no-digits CER <= 12%, non-speech halluc <= 5% VAD on, RTF <= 0.3) | Waiting (on stock small FLEURS lists + idle RTF) | Run 3: FLEURS no-digits 10.24 (pass), non-speech 0% (pass). Stock small CER: CV 17.9, KB unseen 19.1, KB known 18.5, MILE known 19.75; Tamil models far ahead on all 5 scored. RTF measured under load (4b FLEURS RTF 1.12), re-check idle | 30 Nov 18:25 |
| Kannada | Kathbath kn prep + audit | Done | Train 55,443 clips / 119.0 h / 43 speakers; leak PASS | 30 Nov 16:50 |
| Kannada | FLEURS kn + fixed lists | Done | FLEURS kn 838 clips (673 no digits); evals/kn_* (2cb6a03) | 30 Nov 16:50 |
| Kannada | Run 1 training (Kathbath only, 12k steps) | Running | Step 6,000 / 12,000 at 18:21, ETA ~20:15. Dev CER: 13.24 @1k, 9.90 @2k, 8.62 @3k, 7.89 @4k, 7.79 @5k | 30 Nov 18:25 |
| Kannada | Run 1 scoring vs stock base / small | Waiting (on training) | Automatic in run_kn1.ps1, to logs/kn_results.md | 30 Nov 16:50 |
| Kannada | IISc-MILE kn download + extract | Running (slow) | Test extracted (21,891 clips). Train archive 21.96 of ~22.6 GB at 18:21; then verify + auto-extract | 30 Nov 18:25 |
| Kannada | MILE prep + audit + lists | Waiting (on MILE train download) | | 30 Nov 16:50 |
| Kannada | Combined Kannada set (Kathbath + MILE) | Not started | | 30 Nov 16:50 |
| Telugu | Kathbath te download / prep / audit / lists | Done | kb-te leak PASS: train 59,166 clips / 119.4 h / 68 speakers; dev 8 spk, test 8 spk (4F 4M); lists te_kb_unseen_test_500, te_kb_known_300, te_fleurs_all_300, te_fleurs_nodigits_all (32f13a3) | 30 Nov 17:50 |
| Telugu | IndicVoices te download / prep / audit / lists | Running | Download OK 17:01 (33.5 GB). Prep running (iv_te_prep.log, all 61 train + valid parquet read by 17:39) | 30 Nov 17:50 |
| Telugu | FLEURS te | Done | data/stt/fleurs-te | 30 Nov 16:50 |
| Malayalam | Kathbath ml download / prep / audit / lists | Done | kb-ml leak PASS: train 40,258 clips / 121.1 h / only 9 speakers; test 4 unseen voices (1 man); new --holdout-from-valid; lists ml_kb_unseen_test_500, ml_kb_known_300 (9b1c6bd). Raw parquet deleted | 30 Nov 17:50 |
| Malayalam | IndicVoices ml | Waiting (on Telugu IndicVoices prep + disk) | Needed to widen the 4-voice ml test. C: 42 GB free; likely ~30 GB download | 30 Nov 17:50 |
| Malayalam | FLEURS ml | Done | ml fixed lists + chillu fix (c414e84) | 30 Nov 16:50 |
| Malayalam | SPRING-INX | Waiting (on owner access request) | | 30 Nov 16:50 |
| English | Svarah download / prep / lists | Done | 6,656 clips / 9.61 h / 115 speakers, audit PASS; evals/en_svarah_500, en_fleurs_all_300 (05a8ab9) | 30 Nov 16:50 |
| English | Stock Whisper base / small scores | Done | CER (WER): Svarah 500 base 5.70 (13.26), small 4.34 (9.85); FLEURS en 300 base 4.02 (9.12), small 2.70 (6.47). Results logs/en_results.jsonl, not yet committed | 30 Nov 18:25 |
| English | Tamil model English-forgetting check | Not started | | 30 Nov 16:50 |
| English | English training-data proposal | Not started | | 30 Nov 16:50 |
| Combined | Data ready check (ta + kn + te + ml + en) | Waiting (on IndicVoices te/ml, MILE kn) | Ready: Tamil combo4, kb-kn, kb-te, kb-ml | 30 Nov 17:50 |
| Combined | Training run | Not started | Needs the GPU after Kannada run 1; lead/owner decision | 30 Nov 16:50 |

Disk C: 40 GB free at 18:21 (91 GB at 16:45). Alert below 25 GB: IndicVoices ml (~30 GB) should wait until IndicVoices te raw is cleared after its prep or space is freed.

## Since last update
- 18:25: Tamil run 4b FLEURS all CER 13.70 (run 3: 13.89), 6 of 8 lists done. Stock small MILE known 19.75.
  Kannada run 1 at 6,000 / 12,000, dev CER 7.79 @5k (13.24 @1k). MILE kn train 21.96 of ~22.6 GB.
  English stock scores DONE: Svarah CER base 5.70 / small 4.34, FLEURS en base 4.02 / small 2.70. Disk 40 GB.
- 17:50 (cd6c2bf): Telugu + Malayalam Kathbath prepared, leak PASS; Kannada run 1 at 4,871.
- 17:20 (dafda1d): run 4b MILE known 3.71; IndicVoices te + Kathbath ml downloaded; disk 91 -> 44 GB.
- 16:50 (fc8ff76): first status pass.
