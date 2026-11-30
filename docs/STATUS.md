# ADA status (live, overnight 30 Nov to 1 Dec 2026)

Last updated 2026-11-30 20:15 IST by the status agent. Same table as "Progress by language (live)" in the
strategy doc (https://claude.ai/artifact/UHADYTuvunfxr1Pe16f24a). Filled from logs/, C:\ada-data\raw logs and git.

| Language | Step | Status | Numbers / notes | Updated |
| --- | --- | --- | --- | --- |
| Tamil | Run 4b scoring: 7 fixed lists + non-speech | Done | CER: CV 7.49, KB unseen 5.64, KB known 4.97, MILE unseen 4.98, MILE known 3.71, FLEURS all 13.70, FLEURS no-digits 9.97. Non-speech halluc 0% VAD on (100% off). RUN 4B DONE 19:30 | 30 Nov 19:45 |
| Tamil | Run 4b vs run 3 verdict | Done | TIE, run 3 stays best; run 5 builds on run 3. 4b better on 3 of 7 lists, worse on 4, every gap far inside the CIs; run 4 was just under-trained (dac1f43) | 30 Nov 19:45 |
| Tamil | Release-bar check (beat stock small on every list, FLEURS no-digits CER <= 12%, non-speech halluc <= 5% VAD on, RTF <= 0.3) | Waiting (on stock small FLEURS no-digits + non-speech, idle RTF) | Run 3 passes so far: FLEURS no-digits 10.24, non-speech 0%. Stock small CER: CV 17.9, KB unseen 19.1, KB known 18.5, MILE unseen 19.77, MILE known 19.75, FLEURS all 30.87 (run 3: 13.89); Tamil far ahead on all 6. RTF needs an idle machine | 30 Nov 20:15 |
| Kannada | Kathbath kn prep + audit | Done | Train 55,443 clips / 119.0 h / 43 speakers; leak PASS | 30 Nov 16:50 |
| Kannada | FLEURS kn + fixed lists | Done | FLEURS kn 838 clips (673 no digits); evals/kn_* (2cb6a03) | 30 Nov 16:50 |
| Kannada | Run 1 training (Kathbath only, 12k steps) | Running | Step 11,198 / 12,000 at 20:12, ETA ~20:30. Dev CER: 13.24 @1k, 9.90 @2k, 7.79 @5k, 6.90 @7k, 6.81 @8k, 6.76 @9k | 30 Nov 20:15 |
| Kannada | Run 1 scoring vs stock base / small | Waiting (on training) | Automatic in run_kn1.ps1 (Kathbath + FLEURS kn lists; MILE kn lists need a re-run after KN1 DONE), to logs/kn_results.md | 30 Nov 20:15 |
| Kannada | IISc-MILE kn download + extract | Done | Train archive verified + extracted 18:48 (211,083 files under raw/mile_kn), archive deleted. Test: 21,891 clips | 30 Nov 18:55 |
| Kannada | MILE prep + audit + lists | Done | mile-kn leak PASS: train 75,357 clips / 250.1 h / 707 spk; test 8 spk; official test (190 spk) is a second unseen set. Lists kn_mile_unseen_test_500, kn_mile_known_300 (723f214, 6968a4f). Raw MILE kn deleted | 30 Nov 20:15 |
| Kannada | Combined Kannada set (Kathbath + MILE) | Done | combo-kn leak PASS vs all 5 Kannada test dirs: train 128,433 clips / 364.4 h / 750 spk, dev 16.1 h (bc0dc02). Kannada ready to train; run 2 waits on the lead's GPU decision | 30 Nov 20:15 |
| Telugu | Kathbath te download / prep / audit / lists | Done | kb-te leak PASS: train 59,166 clips / 119.4 h / 68 speakers; dev 8 spk, test 8 spk (4F 4M); lists te_kb_unseen_test_500, te_kb_known_300, te_fleurs_all_300, te_fleurs_nodigits_all (32f13a3) | 30 Nov 17:50 |
| Telugu | IndicVoices te download / prep / audit / lists | Done | iv-te leak PASS: train 226,395 clips / 528.3 h / 1,892 speakers; test 16 spk, test-known 327 spk; lists te_iv_unseen_test_500, te_iv_known_300. Raw deleted, lock released (783ea8d). Telugu total ~647 h train | 30 Nov 19:45 |
| Telugu | FLEURS te | Done | data/stt/fleurs-te | 30 Nov 16:50 |
| Malayalam | Kathbath ml download / prep / audit / lists | Done | kb-ml leak PASS: train 40,258 clips / 121.1 h / only 9 speakers; test 4 unseen voices (1 man); new --holdout-from-valid; lists ml_kb_unseen_test_500, ml_kb_known_300 (9b1c6bd). Raw parquet deleted | 30 Nov 17:50 |
| Malayalam | IndicVoices ml | Running | Download started 19:56 (C: was 73.5 GB free); 35 GB on disk at 20:12. Then prep / audit / lists | 30 Nov 20:15 |
| Malayalam | FLEURS ml | Done | ml fixed lists + chillu fix (c414e84) | 30 Nov 16:50 |
| Malayalam | SPRING-INX | Waiting (on owner access request) | | 30 Nov 16:50 |
| English | Svarah download / prep / lists | Done | 6,656 clips / 9.61 h / 115 speakers, audit PASS; evals/en_svarah_500, en_fleurs_all_300 (05a8ab9) | 30 Nov 16:50 |
| English | Stock Whisper base / small scores | Done | CER (WER): Svarah 500 base 5.70 (13.26), small 4.34 (9.85); FLEURS en 300 base 4.02 (9.12), small 2.70 (6.47). RTF not valid (shared CPU). logs/en_results.md (f4a3870) | 30 Nov 18:55 |
| English | Tamil model English-forgetting check | Done | Tamil run 3 on Svarah with --language en: CER 102.2, WER 102.0. English is fully lost (writes English phonetically in Tamil script). Combined model must mix English data, or keep stock Whisper as English fallback (f4a3870) | 30 Nov 18:55 |
| English | English training-data proposal | Done (proposal, owner to approve) | 1) Common Voice en, India/South Asia accent (CC0, 152,535 clips / 3,011 speakers in v25), first choice; 2) LibriSpeech slice (CC BY 4.0) as anchor; 3) SPIRE-SIES ~23 h optional. Nothing downloaded (f4a3870, handoff) | 30 Nov 18:55 |
| Combined | Data ready check (ta + kn + te + ml + en) | Waiting (on IndicVoices ml, English data decision) | Ready: Tamil combo4, Kannada combo-kn 364 h, Telugu kb-te + iv-te ~647 h, Malayalam kb-ml 121 h. Open: cap IndicVoices hours in the mix; English must be mixed in | 30 Nov 20:15 |
| Combined | Training run | Not started | Needs the GPU after Kannada run 1; lead/owner decision | 30 Nov 16:50 |

Disk C: 41 GB free at 20:12 (IndicVoices ml downloading, 35 GB so far; raw MILE kn deleted). Alert below 25 GB.

## Since last update
- 20:15: Kannada MILE kn prepared, leak PASS, 250 h train / 707 spk (723f214), MILE lists (6968a4f), combined
  combo-kn 364 h / 750 spk, leak PASS (bc0dc02): Kannada data steps all Done. Kannada run 1 at 11,198 / 12,000.
  IndicVoices ml download running since 19:56. Stock small FLEURS all CER 30.87 (run 3: 13.89). Disk 41 GB.
- 19:45 (b74df3a): run 4b ties run 3 (run 3 stays best); Telugu IndicVoices prepared (528 h).
- 18:55 (a9ef609): English steps done, Tamil model lost English (CER 102.2); MILE kn extracted; disk 30 GB.
- 18:25 (ecf68cb): run 4b FLEURS all 13.70; Kannada dev 7.79 @5k; English stock scores.
- 17:50 (cd6c2bf): Telugu + Malayalam Kathbath prepared, leak PASS; Kannada run 1 at 4,871.
- 17:20 (dafda1d): run 4b MILE known 3.71; IndicVoices te + Kathbath ml downloaded; disk 91 -> 44 GB.
- 16:50 (fc8ff76): first status pass.
