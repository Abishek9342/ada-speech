# ADA status (live, overnight 30 Nov to 1 Dec 2026)

Last updated 2026-11-30 18:55 IST by the status agent. Same table as "Progress by language (live)" in the
strategy doc (https://claude.ai/artifact/UHADYTuvunfxr1Pe16f24a). Filled from logs/, C:\ada-data\raw logs and git.

| Language | Step | Status | Numbers / notes | Updated |
| --- | --- | --- | --- | --- |
| Tamil | Run 4b scoring: 7 fixed lists + non-speech | Running | 6 of 8 done. CER: CV 7.49, KB unseen 5.64, KB known 4.97, MILE unseen 4.98, MILE known 3.71, FLEURS all 13.70. FLEURS no-digits running since 18:00, then non-speech | 30 Nov 18:55 |
| Tamil | Run 4b vs run 3 verdict | Waiting (on scoring) | 4b vs run 3: CV 7.49 vs 7.40, KB unseen 5.64 vs 5.48, KB known 4.97 vs 4.77, MILE unseen 4.98 vs 4.90, MILE known 3.71 vs 3.75, FLEURS all 13.70 vs 13.89. All inside the CIs; run 3 ahead on 4 of 6, 4b on 2 | 30 Nov 18:25 |
| Tamil | Release-bar check (beat stock small on every list, FLEURS no-digits CER <= 12%, non-speech halluc <= 5% VAD on, RTF <= 0.3) | Waiting (on stock small FLEURS lists + idle RTF) | Run 3: FLEURS no-digits 10.24 (pass), non-speech 0% (pass). Stock small CER: CV 17.9, KB unseen 19.1, KB known 18.5, MILE known 19.75; Tamil models far ahead on all 5 scored. RTF measured under load (4b FLEURS RTF 1.12), re-check idle | 30 Nov 18:25 |
| Kannada | Kathbath kn prep + audit | Done | Train 55,443 clips / 119.0 h / 43 speakers; leak PASS | 30 Nov 16:50 |
| Kannada | FLEURS kn + fixed lists | Done | FLEURS kn 838 clips (673 no digits); evals/kn_* (2cb6a03) | 30 Nov 16:50 |
| Kannada | Run 1 training (Kathbath only, 12k steps) | Running | Step 7,365 / 12,000 at 18:52, ETA ~20:10. Dev CER: 13.24 @1k, 9.90 @2k, 8.62 @3k, 7.89 @4k, 7.79 @5k, 7.43 @6k, 6.90 @7k | 30 Nov 18:55 |
| Kannada | Run 1 scoring vs stock base / small | Waiting (on training) | Automatic in run_kn1.ps1, to logs/kn_results.md | 30 Nov 16:50 |
| Kannada | IISc-MILE kn download + extract | Done | Train archive verified + extracted 18:48 (211,083 files under raw/mile_kn), archive deleted. Test: 21,891 clips | 30 Nov 18:55 |
| Kannada | MILE prep + audit + lists | Running | Prep started 18:49 (data/stt/mile-kn, 16 held-out speakers, log kn_mile_prep.log) | 30 Nov 18:55 |
| Kannada | Combined Kannada set (Kathbath + MILE) | Not started | | 30 Nov 16:50 |
| Telugu | Kathbath te download / prep / audit / lists | Done | kb-te leak PASS: train 59,166 clips / 119.4 h / 68 speakers; dev 8 spk, test 8 spk (4F 4M); lists te_kb_unseen_test_500, te_kb_known_300, te_fleurs_all_300, te_fleurs_nodigits_all (32f13a3) | 30 Nov 17:50 |
| Telugu | IndicVoices te download / prep / audit / lists | Running | Download OK 17:01 (33.5 GB). Prep still writing data/stt/iv-te (32 held-out speakers; log quiet since 17:39, process alive) | 30 Nov 18:55 |
| Telugu | FLEURS te | Done | data/stt/fleurs-te | 30 Nov 16:50 |
| Malayalam | Kathbath ml download / prep / audit / lists | Done | kb-ml leak PASS: train 40,258 clips / 121.1 h / only 9 speakers; test 4 unseen voices (1 man); new --holdout-from-valid; lists ml_kb_unseen_test_500, ml_kb_known_300 (9b1c6bd). Raw parquet deleted | 30 Nov 17:50 |
| Malayalam | IndicVoices ml | Waiting (on Telugu IndicVoices prep + disk) | Needed to widen the 4-voice ml test. C: 30 GB free; likely ~30 GB download | 30 Nov 18:55 |
| Malayalam | FLEURS ml | Done | ml fixed lists + chillu fix (c414e84) | 30 Nov 16:50 |
| Malayalam | SPRING-INX | Waiting (on owner access request) | | 30 Nov 16:50 |
| English | Svarah download / prep / lists | Done | 6,656 clips / 9.61 h / 115 speakers, audit PASS; evals/en_svarah_500, en_fleurs_all_300 (05a8ab9) | 30 Nov 16:50 |
| English | Stock Whisper base / small scores | Done | CER (WER): Svarah 500 base 5.70 (13.26), small 4.34 (9.85); FLEURS en 300 base 4.02 (9.12), small 2.70 (6.47). RTF not valid (shared CPU). logs/en_results.md (f4a3870) | 30 Nov 18:55 |
| English | Tamil model English-forgetting check | Done | Tamil run 3 on Svarah with --language en: CER 102.2, WER 102.0. English is fully lost (writes English phonetically in Tamil script). Combined model must mix English data, or keep stock Whisper as English fallback (f4a3870) | 30 Nov 18:55 |
| English | English training-data proposal | Done (proposal, owner to approve) | 1) Common Voice en, India/South Asia accent (CC0, 152,535 clips / 3,011 speakers in v25), first choice; 2) LibriSpeech slice (CC BY 4.0) as anchor; 3) SPIRE-SIES ~23 h optional. Nothing downloaded (f4a3870, handoff) | 30 Nov 18:55 |
| Combined | Data ready check (ta + kn + te + ml + en) | Waiting (on MILE kn prep, IndicVoices te + ml, English data decision) | Ready: Tamil combo4, kb-kn, kb-te, kb-ml. English must be mixed in (forgetting check) | 30 Nov 18:55 |
| Combined | Training run | Not started | Needs the GPU after Kannada run 1; lead/owner decision | 30 Nov 16:50 |

Disk C: 30 GB free at 18:52 (91 GB at 16:45), still falling while MILE kn and IndicVoices te prep write audio. Alert below 25 GB. IndicVoices ml (~30 GB) cannot start until space is freed (e.g. raw IndicVoices te and raw MILE kn after their preps pass).

## Since last update
- 18:55: English forgetting check DONE (f4a3870): Tamil run 3 on English Svarah = CER 102.2, English fully
  lost; English data proposal written (Common Voice en India accent first). All English steps Done.
  IISc-MILE kn train extracted 18:48 (211,083 files), MILE kn prep started 18:49. Kannada run 1 at 7,365 /
  12,000, dev CER 6.90 @7k. Disk 30 GB and falling.
- 18:25 (ecf68cb): run 4b FLEURS all 13.70; Kannada dev 7.79 @5k; English stock scores.
- 17:50 (cd6c2bf): Telugu + Malayalam Kathbath prepared, leak PASS; Kannada run 1 at 4,871.
- 17:20 (dafda1d): run 4b MILE known 3.71; IndicVoices te + Kathbath ml downloaded; disk 91 -> 44 GB.
- 16:50 (fc8ff76): first status pass.
