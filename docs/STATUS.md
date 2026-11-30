# ADA status (live, overnight 30 Nov to 1 Dec 2026)

Last updated 2026-11-30 16:50 IST by the status agent. Same table as "Progress by language (live)" in the
strategy doc (https://claude.ai/artifact/UHADYTuvunfxr1Pe16f24a). Filled from logs/, C:\ada-data\raw logs and git.

| Language | Step | Status | Numbers / notes | Updated |
| --- | --- | --- | --- | --- |
| Tamil | Run 4b scoring: 7 fixed lists + non-speech | Running | 4 of 8 done. CER: CV 7.49, KB unseen 5.64, KB known 4.97, MILE unseen 4.98. Left: MILE known, FLEURS all, FLEURS no-digits, non-speech | 30 Nov 16:50 |
| Tamil | Run 4b vs run 3 verdict | Waiting (on scoring) | So far 4b slightly worse than run 3 on all 4 lists (7.49 vs 7.40, 5.64 vs 5.48, 4.97 vs 4.77, 4.98 vs 4.90), inside the CIs. Dev CER 5.51 | 30 Nov 16:50 |
| Tamil | Release-bar check (beat stock small on every list, FLEURS no-digits CER <= 12%, non-speech halluc <= 5% VAD on, RTF <= 0.3) | Waiting (on stock small scores + idle RTF) | Run 3: FLEURS no-digits 10.24 (pass), non-speech 0% (pass), beats small on CV/KB lists (small 17.9 / 19.1 / 18.5). Small still scoring other lists (night2). RTF measured under load, re-check idle | 30 Nov 16:50 |
| Kannada | Kathbath kn prep + audit | Done | Train 55,443 clips / 119.0 h / 43 speakers; leak PASS | 30 Nov 16:50 |
| Kannada | FLEURS kn + fixed lists | Done | FLEURS kn 838 clips (673 no digits); evals/kn_* (2cb6a03) | 30 Nov 16:50 |
| Kannada | Run 1 training (Kathbath only, 12k steps) | Running | Step 2,289 / 12,000 at 16:45; ~1.3 s/step (CPU shared), ETA ~20:30. Battery pause 15:43 to 15:48 | 30 Nov 16:50 |
| Kannada | Run 1 scoring vs stock base / small | Waiting (on training) | Automatic in run_kn1.ps1, to logs/kn_results.md | 30 Nov 16:50 |
| Kannada | IISc-MILE kn download + extract | Running (slow) | Test extracted (21,891 clips). Train archive 15.5 of 22.6 GB, growing at 16:44 | 30 Nov 16:50 |
| Kannada | MILE prep + audit + lists | Waiting (on MILE train download) | | 30 Nov 16:50 |
| Kannada | Combined Kannada set (Kathbath + MILE) | Not started | | 30 Nov 16:50 |
| Telugu | Kathbath te download / prep / audit / lists | Running | Download OK 16:33 (35 files, 17.1 GB); prep started 16:35, train + valid parquet read by 16:45 | 30 Nov 16:50 |
| Telugu | IndicVoices te download / prep / audit / lists | Running | Download started 16:36, 7.2 GB so far; --format indicvoices added (ae89414) | 30 Nov 16:50 |
| Telugu | FLEURS te | Done | data/stt/fleurs-te | 30 Nov 16:50 |
| Malayalam | Kathbath ml download / prep / audit / lists | Running | Download started 16:33, ~11 of 16.5 GB | 30 Nov 16:50 |
| Malayalam | IndicVoices ml | Waiting (on Telugu's IndicVoices download) | One IndicVoices download at a time | 30 Nov 16:50 |
| Malayalam | FLEURS ml | Done | ml fixed lists + chillu fix (c414e84) | 30 Nov 16:50 |
| Malayalam | SPRING-INX | Waiting (on owner access request) | | 30 Nov 16:50 |
| English | Svarah download / prep / lists | Done | 6,656 clips / 9.61 h / 115 speakers, audit PASS; evals/en_svarah_500, en_fleurs_all_300 (05a8ab9) | 30 Nov 16:50 |
| English | Stock Whisper base / small scores | Running | Eval started 16:42 | 30 Nov 16:50 |
| English | Tamil model English-forgetting check | Not started | | 30 Nov 16:50 |
| English | English training-data proposal | Not started | | 30 Nov 16:50 |
| Combined | Data ready check (ta + kn + te + ml + en) | Waiting (on te/ml prep, MILE kn) | | 30 Nov 16:50 |
| Combined | Training run | Not started | Needs the GPU after Kannada run 1; lead/owner decision | 30 Nov 16:50 |

Disk C: 91 GB free at 16:45 (alert below 25 GB).

## Since last update
- 16:50 first status pass. Recent commits: 05a8ab9 English Svarah + lists, ae89414 IndicVoices format,
  c414e84 Malayalam chillu + FLEURS ml lists, f07700c te/ml Kathbath download, 2cb6a03 Kannada run 1 config.
- Run 4b: 4 of 8 evals done, trailing run 3 slightly on each.
