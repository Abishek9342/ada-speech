# ADA status (live, overnight 30 Nov to 1 Dec 2026)

Last updated 2026-11-30 17:20 IST by the status agent. Same table as "Progress by language (live)" in the
strategy doc (https://claude.ai/artifact/UHADYTuvunfxr1Pe16f24a). Filled from logs/, C:\ada-data\raw logs and git.

| Language | Step | Status | Numbers / notes | Updated |
| --- | --- | --- | --- | --- |
| Tamil | Run 4b scoring: 7 fixed lists + non-speech | Running | 5 of 8 done. CER: CV 7.49, KB unseen 5.64, KB known 4.97, MILE unseen 4.98, MILE known 3.71. Left: FLEURS all, FLEURS no-digits, non-speech | 30 Nov 17:20 |
| Tamil | Run 4b vs run 3 verdict | Waiting (on scoring) | 4b vs run 3: CV 7.49 vs 7.40, KB unseen 5.64 vs 5.48, KB known 4.97 vs 4.77, MILE unseen 4.98 vs 4.90, MILE known 3.71 vs 3.75. All inside the CIs; run 3 ahead on 4 of 5 | 30 Nov 17:20 |
| Tamil | Release-bar check (beat stock small on every list, FLEURS no-digits CER <= 12%, non-speech halluc <= 5% VAD on, RTF <= 0.3) | Waiting (on stock small scores + idle RTF) | Run 3: FLEURS no-digits 10.24 (pass), non-speech 0% (pass). Stock small CER so far: CV 17.9, KB unseen 19.1, KB known 18.5, MILE unseen done 17:12; Tamil models far ahead. RTF was measured under load, re-check idle | 30 Nov 17:20 |
| Kannada | Kathbath kn prep + audit | Done | Train 55,443 clips / 119.0 h / 43 speakers; leak PASS | 30 Nov 16:50 |
| Kannada | FLEURS kn + fixed lists | Done | FLEURS kn 838 clips (673 no digits); evals/kn_* (2cb6a03) | 30 Nov 16:50 |
| Kannada | Run 1 training (Kathbath only, 12k steps) | Running | Step 3,509 / 12,000 at 17:16; ~1.1 s/step, ETA ~20:00 | 30 Nov 17:20 |
| Kannada | Run 1 scoring vs stock base / small | Waiting (on training) | Automatic in run_kn1.ps1, to logs/kn_results.md | 30 Nov 16:50 |
| Kannada | IISc-MILE kn download + extract | Running | Test extracted (21,891 clips). Train archive 17.3 of 22.6 GB at 17:16 (moving again after a 16:59 timeout; switched mirror) | 30 Nov 17:20 |
| Kannada | MILE prep + audit + lists | Waiting (on MILE train download) | | 30 Nov 16:50 |
| Kannada | Combined Kannada set (Kathbath + MILE) | Not started | | 30 Nov 16:50 |
| Telugu | Kathbath te download / prep / audit / lists | Running | Download OK 16:33 (17.1 GB); prep running (parquet read by 16:43, writing data/stt/kb-te) | 30 Nov 17:20 |
| Telugu | IndicVoices te download / prep / audit / lists | Running | Download OK 17:01 (62 files, 33.5 GB); prep not started yet | 30 Nov 17:20 |
| Telugu | FLEURS te | Done | data/stt/fleurs-te | 30 Nov 16:50 |
| Malayalam | Kathbath ml download / prep / audit / lists | Running | Download OK 16:49 (35 files, 16.5 GB); prep running (parquet read by 16:56, writing data/stt/kb-ml) | 30 Nov 17:20 |
| Malayalam | IndicVoices ml | Waiting (on disk space check) | Telugu's download done; ml is likely ~30 GB and C: has 44 GB free | 30 Nov 17:20 |
| Malayalam | FLEURS ml | Done | ml fixed lists + chillu fix (c414e84) | 30 Nov 16:50 |
| Malayalam | SPRING-INX | Waiting (on owner access request) | | 30 Nov 16:50 |
| English | Svarah download / prep / lists | Done | 6,656 clips / 9.61 h / 115 speakers, audit PASS; evals/en_svarah_500, en_fleurs_all_300 (05a8ab9) | 30 Nov 16:50 |
| English | Stock Whisper base / small scores | Running | Svarah 500, stock base: WER 13.26, CER 5.70 [4.9-6.5], RTF 0.24. Small + FLEURS en next | 30 Nov 17:20 |
| English | Tamil model English-forgetting check | Not started | | 30 Nov 16:50 |
| English | English training-data proposal | Not started | | 30 Nov 16:50 |
| Combined | Data ready check (ta + kn + te + ml + en) | Waiting (on te/ml prep, MILE kn) | | 30 Nov 16:50 |
| Combined | Training run | Not started | Needs the GPU after Kannada run 1; lead/owner decision | 30 Nov 16:50 |

Disk C: 44 GB free at 17:16 (was 91 GB at 16:45). Alert below 25 GB: IndicVoices ml should wait until raw te/ml parquet is cleared after prep or space is freed.

## Since last update
- 17:20: Tamil run 4b MILE known 3.71 (run 3: 3.75), 5 of 8 lists done. Kannada run 1 at 3,509 / 12,000.
  MILE kn train 17.3 GB (moving again). Kathbath ml downloaded, ml + te prep running. IndicVoices te
  downloaded (33.5 GB). English stock base on Svarah: CER 5.70. Disk C: 91 -> 44 GB free (watch).
- 16:50 (fc8ff76): first status pass. Recent commits: 05a8ab9 English Svarah + lists, ae89414 IndicVoices
  format, c414e84 Malayalam chillu + FLEURS ml lists, f07700c te/ml Kathbath download, 2cb6a03 Kannada run 1.
