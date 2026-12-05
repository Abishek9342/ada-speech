# Handoff: ada-speech

## 2026-12-05 (run 5 English result: NOT shipped)

- Run 5 (stock base + CV India 57k + LibriSpeech 28.5k, 10k steps, best dev 5.24 @9k) trained 21:21-23:47;
  evals did not finish until 11:10 on 12-05. The overnight gap is probably the laptop sleeping, not checked.
  Results logs/run5_results.jsonl / .md.
- Raw CER vs stock base: Svarah 12.11 vs 6.07, FLEURS en 7.22 vs 4.13, CV India 5.25 vs 6.41, Svarah phone
  13.93 vs 8.52, noise 16.57 vs 11.11, phone+noise 17.30 vs 12.92. Error type: insertions (6.8 vs 1.9).
- Cause: number style. en5 spells digits out ("seven six eight"), Svarah/FLEURS refs use digits. Re-scored on no-digit
  clips (scratch script, saved transcripts): Svarah 5.41 vs 5.35 (tie), FLEURS 4.07 vs 3.56 (worse, p 0.01),
  CV India better (-1.17), Svarah phone/noise ties, phone+noise better (-1.44).
- Verdict: no ADA English model ships; docs say "use stock Whisper for English". 4d remains the Tamil release.
- DONE (owner said yes): `ada-stt --language en` now loads stock Whisper base unless --model is given;
  `--english-model small` overrides; `--stats` prints the model used; auto-detect stays on ADA. src/ada/stt/cli.py
  `pick_model`, 2 new tests (93 pass, ruff clean); checked end to end on a Svarah clip (base, RTF 0.11) and a
  Kathbath clip (4d). README + model card usage lines updated. dist/ wheel NOT rebuilt yet: rebuild before PyPI.
- Any future English run needs digit labels + conversational Indian English data, not read CV prompts.

## 2026-12-04 (English push: run 4e rejected, run 5 English model chained; CPU speed comparison)

- **CPU speed comparison DONE** (scripts/laptop/speed_compare.ps1, logs/speed_compare.jsonl; 4 threads, 200 kb
  unseen clips): RTF ADA 0.17 / IndicConformer 0.24 / large-v3-turbo 1.07 / vasista22 1.19 / large-v3 1.65.
  Disk ADA 81 MB, vasista22 1,529 MB; RAM ADA 185 MB, vasista22 901, turbo 921, large-v3 1,665. IndicConformer
  size/RAM NOT captured (HF cache load, psutil NaN): open. Table now in TECHNICAL_REPORT §7, README line.
- **Data:** CV 26.0 South Asian English subset (MDC, 3.83 GB, owner downloaded) -> C:\ada-data\raw\cv-en-in;
  prepare_data `commonvoice-accent` reads its train/dev/test.tsv (official speaker-disjoint splits), cap 400/speaker:
  data/stt/cv-en-in train 61,366 / dev 6,533 / test 3,864. The Downloads tar.gz can be deleted.
- **Run 4e** (4d + 57k CV India + 11k LibriSpeech, 16k steps, best dev @4k): English Svarah 44.2 -> 19.6, CV India
  30.8 -> 10.9, FLEURS en 12.7 -> 11.8 (all significant) but Tamil CV +0.36 and MILE unseen +0.23 (significant),
  kb unseen +0.18 (p 0.03). FAILS the ship rule (Svarah <= 8, FLEURS en <= 5, no Tamil worse). **4d stays v0.1.**
  Results: logs/run4e_results.jsonl / .md, all done 21:17: FLEURS ta all / no-digit / digit-words equal; phone and
  noise lists ALL worse (kb phone +0.33, noise10 +0.46, phone+noise +0.50, MILE phone +0.32, all p<0.01);
  non-speech 0%. Results mail sent 21:2x. Run 5 training started 21:21 (PID 67536).
- **Run 5** = separate English model from stock openai/whisper-base (config whisper-base-en5-8gb.yaml, lr 1e-5,
  10k steps, phone/noise aug). Data data/stt/en5 built + audited 18:35: train 85,770 (cv-en-in 57,231 +
  libri-en 28,539), dev 6,456 CV India, LEAK CHECK PASS. Chain scripts/laptop/run5.ps1 (state C:\ada-data\run5_state,
  log logs/run5.log) started 18:36, waits for "RUN 4E DONE", then train -> export models/ada-stt-base-en5-ct2 ->
  paired evals stock `base` vs en5 (Svarah, FLEURS en, CV India, Svarah phone/noise, non-speech).
  Ship rule: Svarah <= 8, FLEURS en <= 5, no English list worse than stock base.
- Docs: README, MODEL_CARD, TECHNICAL_REPORT (4e paragraph + speed table), EVALUATION updated.
- Open: run 5 verdict; IndicConformer size/RAM; owner's go for HF / PyPI (4d); OpenSLR MILE licence re-check.
  Known: en5 labels are lower-case, no punctuation (CV prep lowercases), so English output has no casing.

## 2026-12-03 (release prep for 4d; NOT published, owner said hold)

- Speed bench 4d (4 threads, 200 clips, logs/speed.jsonl): RTF 0.129, p50 0.74 s, peak 256 MB; 3-min audio
  CER 4.1, RTF 0.097.
- release/MODEL_CARD.md now = 4d: all Tamil lists, phone/noise table, English line, speed line, LibriSpeech +
  Svarah rows, FLEURS stock-Whisper footnote (scored before 15 s chunking).
- MILE licence: OpenSLR was down (connection refused). Our day-1 notes from the OpenSLR 127 page say
  **CC BY 2.0**; the card wrongly said 4.0, fixed to 2.0. Re-check https://www.openslr.org/127/ once it is up.
- scripts/release/publish_hf.py now defaults to models/ada-stt-base-tamen4d-ct2; dry run OK (8 files, 81 MB).
- Still open before publishing: owner's "go"; OpenSLR page re-check; ideally a few real (anonymised, private)
  call clips as a sanity check.

**Night 2026-12-03:** stock-Whisper GPU job DONE 19:56; BENCHMARK.md, notes, README/card/report final (English added:
  stock Whisper far better on English, ADA FLEURS en 12.7 vs large-v3 2.3, Svarah 43.5 vs 3.4). Dashboard data final.
  Benchmark COMPLETE. Only the owner's go (HF, PyPI) remains.

**Evening 2026-12-03 (18:13 launch write-up; still NOT published):**
- vasista22 and IndicConformer benchmarks DONE (16:29 / 16:23). Stock-Whisper GPU job (PID 14080) still running:
  9 of 15 lists done; 10 dB noise, phone+noise, MILE phone, English x2, non-speech left (ETA ~23:00).
- docs/BENCHMARK.md regenerated; bench_table.py got `--notes docs/benchmark_notes.md` (hardware, decoding,
  contamination, digits, summary) and no "best" bold when a row has a single value. Re-run the same command
  when the GPU job ends: `bench_table.py --in logs/bench_results.jsonl logs/run4d_results_labeled.jsonl --out
  docs/BENCHMARK.md --title "ADA-STT Tamil v0.1 benchmark" --notes docs/benchmark_notes.md`.
- README, MODEL_CARD, TECHNICAL_REPORT: added "Against larger models" table (ADA vs large-v3, vasista22,
  IndicConformer). Honest result: ADA beats all stock Whisper on every Tamil list; specialists (8-10x larger)
  beat ADA by about 1-3 CER points almost everywhere, phone/noise included.
- Benchmark dashboard (Claude artifact, private): https://claude.ai/artifact/AJCVQGCpgTCPdFjs8QV4aA; data files
  built by a scratch script from logs/bench_results.jsonl; re-upload after the GPU job ends.
- Git history rewritten (company name + company email removed), force-pushed; hourly push task removed.
- Owner's "go" still needed for: HF upload (`scripts/release/publish_hf.py`), PyPI upload (owner's own login,
  dist/ is built), OpenSLR MILE licence re-check.

**Later 2026-12-03 (owner in meetings all day; decisions: benchmark both big models, stage only, goal = open-source
release + paper/portfolio, MIT, also PyPI):**
- Benchmarks running (logs/bench_{gpu,vas,indic}.log, results logs/bench_results.jsonl, state C:\ada-data\bench_*_state):
  GPU fp16 via faster-whisper: ADA 4d vs large-v3, large-v3-turbo, small, base; parallel job ADA vs
  vasista22/whisper-tamil-medium (converted to CT2 fp16, no tokenizer.json in its repo; trained on IISc-MILE + ULCA,
  so its MILE/Kathbath numbers may be contaminated: report FLEURS / CV as the fair ones). IndicConformer-600M
  (.venv-indic, CPU, RNNT) waits for the owner to accept the gated HF terms (job retries every 20 min until 19:00).
- CUDA for CTranslate2: pip nvidia-cublas-cu12 + nvidia-cudnn-cu12 in .venv; bench scripts put their bin dirs on PATH.
- New docs: TECHNICAL_REPORT, ARCHITECTURE, DATASETS, EVALUATION; README = launch page; release/DESCRIPTION.md.
  docs/BENCHMARK.md is generated by `scripts/stt/bench_table.py --in logs/bench_results.jsonl
  logs/run4d_results_labeled.jsonl` (ADA column = CPU int8 from run 4d; paired diffs = GPU runs).
- PyPI: name ada-speech is free; wheel + sdist build, twine check PASSED (dist/). Upload = owner, own login.
- Repo is PUBLIC: neutralised company / CRM wording in current files; older commits still contain it (history
  rewrite only with owner OK).

## 2026-12-02 (laptop, morning: run 4c results, run 4d queued)

**Owner decision:** do NOT publish yet; "the model has to be more confident, make it stronger" first.

**Run 4c** (4b + ~10% LibriSpeech English, 16k steps; dev CER 5.83 -> 5.13, flattening at 14-16k).
Paired vs 4b on the same clips: Kathbath unseen -0.43, KB known -0.37, MILE unseen -0.34 (4.99 -> 4.66),
MILE known -0.27 (3.32 -> 3.04), all significant; CV -0.22 (not significant); FLEURS all +0.21 (not
significant). No Tamil list worse. English (Svarah / FLEURS en) + digitwords + nonspeech + speed: still
running when this was written (logs/run4c.log, results -> logs/run4c_results.md).
- Power cut / charger out at 01:22: laptop slept on battery until 10:00 (lost ~8.5 h). Fixed: DC standby
  and hibernate timeouts set to 0 (`powercfg /change standby-timeout-dc 0`, `hibernate-timeout-dc 0`).
- Quantization check done: kb_unseen float32 5.59 vs int8 5.64 (4b) -> int8 costs ~0.05 CER points.

**What changed (commit 6d34c34, not pushed)**
- `src/ada/stt/augment.py`: telephone (8 kHz, 300-3400 Hz, mu-law 8-bit) and colored noise.
- train.py config `augment: {p_telephone, p_noise}` degrades TRAIN clips only; dev stays clean.
- evaluate.py `--degrade telephone|noise10|telephone_noise` (seeded per clip, fair paired tests).
- 87 tests pass, ruff clean. Smoke-tested 4d training and a degraded eval.

**Run 4d (queued, `C:\ada-data\run4d.ps1`, also in the logon task):** waits for the 4c chain to end, then
continues 4c with augmentation (p 0.3 / 0.3, lr 1e-5, 16k steps, ~4.5 h), exports, and scores 4d vs 4c:
kb_unseen under telephone / noise10 / telephone_noise, mile_unseen telephone, then all clean lists +
English + nonspeech. Results -> logs/run4d_results.md. Ship rule: best of 4c/4d with no clean Tamil list
worse; the phone-condition scores count most.

**4c final (chain done 11:19):** English fixed: Svarah CER 103.0 -> 41.3, FLEURS en 95.3 -> 12.0. Nonspeech
VAD 0%. Speed (4 threads, idle): RTF 0.173, p50 latency 0.95 s, peak RAM 323 MB; 3-min long audio CER 3.86
(4b 4.67). 4d training started 12:45; run4d.ps1 runs `git push origin HEAD` at the end (owner asked).

**4d (19:16, still scoring English/FLEURS-nodigits/nonspeech):** beats 4c on every phone/noise list (KB phone
7.01 -> 6.53, noise10 8.72 -> 7.52, phone+noise 8.46 -> 7.18, MILE phone 5.16 -> 4.82, all real) and is level on
clean Tamil. Full write-up: docs/logs/RUN4C_4D_LOG.md (+ raw log snapshots in docs/logs/run4c_4d/).
**4d FINAL (chain done 20:03, pushed by the chain):** FLEURS no-digits 10.88 -> 10.68 (-0.21, real), FLEURS
digits-as-words -0.12 (n.s.), nonspeech VAD 0%. English slightly worse: FLEURS en 11.99 -> 12.69 (+0.71, real),
Svarah 41.6 -> 43.5 (+1.86, n.s.). **Decision: 4d = ADA-STT Tamil v0.1** (`models/ada-stt-base-tamen4d-ct2`):
best on every phone/noise list, no clean Tamil list worse; the small English cost is accepted (Tamil is the
product, English stays a "works, not a focus" note). TODO before launch: refresh MODEL_CARD.md numbers + speed
line for 4d (run benchmark_speed.py on 4d), point publish_hf.py at tamen4d-ct2, MILE licence, owner's "go".
**Auto push (owner asked):** Scheduled Task "ADA git push" (`C:\ada-data\git_push.ps1`, copy in scripts/laptop):
19:30, 20:30, 21:00, then hourly from 22:00, no end date. Refreshes the log snapshots, commits tracked changes +
docs/ + handoff.md, pushes; log in logs/git_push.log. Stop it: `Unregister-ScheduledTask 'ADA git push'`.

**Open:** MILE licence confirm; model card numbers/speed line to refresh for the chosen model; publish only
on owner's "go".

## 2026-12-01 (laptop, afternoon: Tamil release audit, launch target Mon 7 Dec)

**What changed**
- `src/ada/tamil_numbers.py` + `--digits-to-words` in evaluate.py (score FLEURS refs with digits spelled out,
  spoken style இருபத்தி/ஆயிரத்தி like our labels) and prepare_data.py (keep digit clips; only ~400 of 202k were
  ever dropped). evaluate.py `--compute-type` (float32 on cpu = quantization check). 81 tests pass. Commits
  66a659c, b554d15 (local, not pushed).
- Work OneDrive allowed for archives (approved): folder `ADA-data-archive` (exact path in local notes only).
  Archived + verified + local deleted: MILE Tamil raw. Queued (`C:\ada-data\archive_queue*.py`, logs next to
  them): CV ta raw, FLEURS raw, Svarah raw, then old models combo / clean4 / vasista22-hf and combo-ta metadata.
  Training data (`data/stt`) stays local.
- LibriSpeech train-clean-100 downloading to `C:\ada-data\raw\librispeech` (English anchor; needs a prep reader).

**Audit findings (Tamil)**
- Leak: run 4b train/dev share 0 speakers, 0 sentences, 0 files with every unseen list; known lists share
  speakers only (by design). **Run 3's dev contains 4 of the 8 Kathbath-unseen and 4 of the 8 MILE-unseen test
  speakers (~250 clips each)**: checkpoint selection saw test clips (impact small: it picked the last step), and
  run 3's train audio is gone (combo3-ta points at deleted kb-ta/cv-ta/mile-ta), so run 3 can't be reproduced.
  Run 3 train shares 3 sentences with MILE-unseen.
- Recommendation: **release run 4b**, not run 3 (statistical tie, clean protocol, data on disk). Run 4b dev CER
  was still falling at 20k steps (5.51), so a continued run 4c could gain more.
- Training healthy: grad norm median 2.7, max 7.5; train 0.115 vs dev loss 0.122 (no overfitting).
- FLEURS with digits spelled out: run 3 CER 13.89 -> 11.34 (4b and small still scoring: logs/digits_words.log).
- Not done for release: idle-machine RTF + p50/p99 latency, int8 vs float32 check (running:
  logs/quant_check.log), clips >30 s (FLEURS has 5, up to 60 s), model card, HF upload, PyPI, demo, licence
  check of MILE (believed CC BY 4.0), English (model lost it: CER 102).

**Later the same day: owner said do both (a) ship 4b as Tamil v0.1 Monday 7 Dec and (b) try run 4c**
- (a) Release prep, commit 23fcf8a (local): version 0.1.0; CLI defaults model `abishek-aiml/ada-stt-tamil-base`
  (owner's HF account) + `--language ta`; `release/MODEL_CARD.md` (4b numbers); `scripts/release/publish_hf.py`
  (dry run by default, `--push` uploads: run it only at launch, with the owner's OK); `release/space/` Gradio demo;
  wheel builds. **Long-audio bug found and fixed** in `inference.py`: 30 s windows dropped sentences (1-min CER
  ~50%); audio over 15 s now goes through VAD chunks of at most 15 s (3-min CER 4.67%). FLEURS clips >15 s now
  use that path too, so FLEURS numbers from now on are not strictly comparable with older ones.
  FLEURS all with digits spelled out: run 4b 11.24, run 3 11.34.
- (b) Run 4c chain `C:\ada-data\run4c.ps1` (in the logon task; log `logs/run4c.log`, state `C:\ada-data\run4c_state`):
  resume LibriSpeech download until 6,387,309,499 bytes -> extract -> prep `data/stt/libri-en` -> combine
  `data/stt/tamen4c` (combo4 sources + 22,000 English clips, test sentences of ta+en excluded) -> audit -> train
  from 4b final (lr 1.5e-5, 16k steps, `<|en|>` token on English clips, `source_languages` in config) -> export ->
  Tamil lists + Svarah/FLEURS en (4c and 4b) -> idle speed benchmark (`benchmark_speed.py`, 4 threads, p50/p95
  latency, memory, 3-min long-audio CER) -> `logs/run4c_results.md`. Ship 4c only if it is at least as good as 4b
  on every Tamil list; otherwise 4b.
- Evaluation upgraded from the owner's links (HF audio course, AssemblyAI, Soniox), commit 86b1c89:
  evaluate.py now reports sub/del/ins rates (ins = hallucination, del = dropped speech), per-speaker CER
  (median, p90, max), CER by gender (Kathbath), and a paired bootstrap of every model against the first one
  on the same clips. 4c evals run 4b first, so each list says whether 4c is really better. Smoke test, 40 KB
  clips: 4b vs run 3 = -0.03 points [-0.57, +0.47], no real difference. Still missing (need real data): a
  Tamil-English code-switch test set and a phone-call test set, and a missed-entity check (names, numbers).
- Open: model card speed line needs the idle benchmark; MILE licence to confirm; quant check (float32 vs int8)
  still running (`logs/quant_check.log`); nothing pushed since 42ec6fa.

## 2026-12-01 (laptop, morning stop)

Owner stopped all agents at 09:15 to save weekly credits (company work). Only Kannada run 1's chain is left running.
Full overnight table: `docs/STATUS.md` (last status-agent update 30 Nov 21:15) and the strategy doc's
"Progress by language (live)" table.

**Results**
- Tamil: run 4b TIES run 3 on all 7 fixed lists (inside CIs); **run 3 stays best**; run 5 (noise / non-speech)
  builds on run 3. Release bar: run 3 beats stock small on 6 of 6 scored lists, FLEURS no-digits 10.24, non-speech
  0% with VAD; stock small FLEURS no-digits + non-speech and idle-machine RTF still unscored.
- Kannada: run 1 (Kathbath only) trained, dev CER 6.41 at step 12,000, exported `models/ada-stt-base-kn1-ct2`.
  Its fixed-list scoring (kn lists + stock base/small) is running now via `C:/ada-data/run_kn1.ps1`
  (log `logs/kn1.log`, results `logs/kn_results.md`). MILE kn prepared (250 h, 707 spk) and `combo-kn` built
  (364 h, 750 spk, leak PASS): Kannada is ready for run 2 / the combined model.
- Telugu: `kb-te` (119 h) + `iv-te` (528 h) prepared, leak PASS, 6 balanced lists. Ready.
- Malayalam: `kb-ml` (121 h, only 9 train speakers, `--holdout-from-valid`) ready. **`iv-ml` is INCOMPLETE**: the
  prep was stopped at 09:15 while writing metadata; raw IndicVoices ml was already deleted by
  `--delete-src-after-read`. To finish: delete `data/stt/iv-ml`, re-download IndicVoices malayalam (41 GB, HF),
  rerun `C:/ada-data/prep_iv_ml.ps1`.
- English: Svarah test set (9.6 h, 115 spk) + lists; stock small 4.34 CER on Indian English. **Tamil run 3 has
  lost English completely** (CER 102): the combined model needs English training data (proposal: Common Voice en,
  India/South Asia accent, CC0; owner downloads it from Mozilla Data Collective).

**Stopped / changed**
- Stopped: all 6 agents, night2 (old-model Tamil evals: stock small no-digits + non-speech, run 1, vasista22
  unscored), Malayalam IndicVoices prep.
- Scheduled Task "ADA git push" disabled (since 30 Nov 16:35). "ADA night2 resume" now has ONE action
  (`run_kn1.ps1`); remove it after Kannada run 1's scoring ends
  (`Unregister-ScheduledTask -TaskName 'ADA night2 resume'`). Windows Update paused until 2026-12-05.
- C: free 48.9 GB.

**Open decisions (owner)**
1. Next GPU run: combined South Indian model (recommended) vs Kannada run 2 vs Tamil run 5.
2. Mix caps for the combined set (IndicVoices is 4x Kathbath for Telugu; cap clips per speaker and balance hours).
3. English training data (Common Voice en Indian accent) download.
4. SPRING-INX Malayalam access request.

## 2026-11-30 (laptop)

Strategy doc (single source of truth): "ADA Strategy and Decision Log" (claude.ai artifact UHADYTuvunfxr1Pe16f24a).

**What changed**
- Laptop slept 29 Nov 00:03 to 30 Nov 09:41 (charger unplugged + lid closed): night2 evals paused after
  run 3's fleurs_all_300 and resumed on wake. Run 4 itself finished 21:20 on the 28th and was fully scored.
- Finding: **run 4 is worse than run 3 on every fixed list** (CER: CV 7.78 vs 7.40, Kathbath unseen 5.98 vs
  5.48, MILE unseen 5.26 vs 4.90). Run 3's train shares 0 speakers with any unseen list (1 KB and 4 MILE test
  sentences), so the comparison is fair. Run 4 changed data AND batch (64 x 6,000 vs 16 x 20,000 updates);
  its dev CER was still falling at the last step, so it is likely under-trained.
- Run 4b started 09:45: `configs/stt/whisper-base-clean4b-8gb.yaml` (combo4 data, run 3 recipe), chain
  `C:\ada-data\run4b.ps1` (log `logs/run4b.log`): waits for AC power, heat/battery/slow pauses, export to
  `models/ada-stt-base-clean4b-ct2`, then fixed-list evals once night2's evals are done. Added to the logon task.

- Phase 0 research written into the strategy doc: speech-to-text data for te/kn/ml (Kannada easiest:
  IISc-MILE SLR126 ~350 h + Kathbath) and text-to-speech (Piper-style VITS per language on Rasa / SYSPIN,
  CC BY 4.0; licence and voice-consent traps listed). Owner chose **Kannada next**.
- IISc-MILE Kannada download started (`C:\ada-data\download_mile_kn.ps1`, log
  `C:\ada-data\raw\mile_kn_download.log`, resumable, in the logon task). Extraction needs ~29 GB more disk:
  the old Tamil prep copies (`data/stt/kb-ta`, `mile-ta`, `cv-ta`, 39 GB) and the Tamil MILE tar (12.9 GB)
  can go, but deleting them needs the owner's OK (the auto-mode check blocked it).
- Day logs and plans moved to `docs/logs/`; `logs/` keeps only live machine logs. night2/prep scripts point at
  `docs/logs/day2_prep.log` so a restart does not rerun data prep.
- Workspace regrouped into `Projects/ai`, `web`, `games`; this repo moves to `Projects/ai/ada-speech` only after
  the run 4b chain and night2 finish (the scheduled tasks and scripts use the current path).

**Open / next**
- 30 Nov 19:30 (Tamil): **run 4b scored, verdict: TIE, run 3 stays best; run 5 builds on run 3.** CER 4b vs 3
  (95% CI): CV 7.49 vs 7.40, KB unseen 5.64 vs 5.48, KB known 4.97 vs 4.77, MILE unseen 4.98 vs 4.90, MILE known
  3.71 vs 3.75, FLEURS all 13.70 vs 13.89, FLEURS no-digits 9.97 vs 10.24; WER moves the same way. 4b better on
  3 of 7, worse on 4, every gap far inside both CIs. Non-speech hallucination 0% with VAD (100% without) for
  both. Clean data with run 3's recipe changes nothing measurable; run 4 was just under-trained. 4b RTF (0.22 to
  1.1) is contaminated by parallel evals and training, not comparable.
- Old Tamil prep copies + Tamil tar deleted with the owner's OK (C: free 120 GB). `C:\ada-data\extract_mile_kn.ps1`
  waits for the verified Kannada archives, extracts to `C:\ada-data\raw\mile_kn`, then deletes the archives.
- Kannada code done (`5643604`): `audit_data.py --language kn` (script blocks for ta/kn/ml/te in
  `ada.stt.audit.SCRIPTS`), and `_mile_speaker` reads Kannada names `MILE_03_SP_0002_UTT_0000` (the old parser
  made every clip one speaker). Kannada MILE test extracted: 21,891 clips, 190 speakers x ~120 clips. Its transcripts are pure Kannada script (0 Latin,
  0 digits); 10,291 clips carry ZWNJ, which `clean_text` already drops from labels.
  Next: wait for train archive, get Kathbath kn, prepare + audit (`--language kn`), config with `language: kn`,
  train with the run 3 / 4b recipe (whichever wins).
- Kathbath Kannada download started 12:19 (`C:\ada-data\download_kathbath_kn.ps1`, 35 parquet / 17.4 GB into
  `C:\ada-data\raw\kathbath\kannada`, log `raw\kathbath_kn_download.log`, writes `kannada.ok`; in the logon task).
aw\kathbath\kannada`, log `raw\kathbath_kn_download.log`, writes `kannada.ok`; in the logon task).
- Kathbath Kannada downloaded 12:30 (35 files, 17.4 GB). Prep + audit running 14:43
  (`C:\ada-data\prep_kb_kn.ps1`, below-normal priority, log `logs/kn_prep.log`, marker `logs/kn_prep.done`,
  output `data/stt/kb-kn`, in the logon task). Kathbath kn: 59 train speakers (16 F hold 46.7k of 67.4k
  clips), only 6 F not in valid; the old picker held out all 6 (38% of train). Fix `8ba1e4a`: at most half of a
  gender's eligible speakers; Kannada holds out 3 F + 13 M (11.9k clips, 18%). Tamil split unchanged.
- Disk cleanup (owner OK, 30 Nov): C: free 65 -> 156.6 GB. Deleted Ollama + its models, pip/npm caches, crash
  dumps, FLEURS tar.gz (already extracted), old installers, Kathbath Tamil + Kannada raw parquet (prepared in
  kb2-ta / kb-kn; re-download ~10 min from HF), the CV tar.gz in Downloads (extracted copy kept), unused
  faster-whisper large-v3-turbo / medium / small.en. Kept: MILE Tamil raw, hiberfil. `raw\kathbath\kannada.ok`
  is kept so the downloader does not restart.
- Parallel language plan step 1 (strategy doc): FLEURS te/ml/en test sets prepared to `data/stt/fleurs-{te,ml,en}`;
  `audit_data.py --language en` added (ASCII letters = native).
- Kathbath Telugu + Malayalam download started 16:24 (`C:/ada-data/download_kathbath_te_ml.ps1`, 35 parquet each,
  17.1 + 16.5 GB, log `raw/kathbath_te_ml_download.log`, `<language>.ok` markers, in the logon task).
- Svarah (Indian-English test set) verified CC BY 4.0, 9.6 h, 117 speakers; gated: OWNER must accept its terms on
  Hugging Face before it can download (added to the doc checklist). Test-only.
- Run 4b fixed-list evals now run beside night2's (no longer queued; RTF re-checked idle later).
- Kannada run 1 STARTED 15:21 (`configs/stt/whisper-base-kn1-8gb.yaml`, chain `C:/ada-data/run_kn1.ps1`, log
  `logs/kn1.log`, in the logon task): Kathbath kn only, run 3/4b recipe, 12,000 steps (~3.5 epochs), ~1 step/s,
  ETA ~18:45, then export + Kannada fixed lists for kn1, stock base and small (`logs/kn_results.md`).
- Kannada fixed lists in `evals/kn_*` (FLEURS kn_in test prepared to `data/stt/fleurs-kn`, 838 clips, 673
  without digits). `make_eval_lists.py` got a `:balanced` flag (equal clips per speaker): kn_kb_unseen_test_500
  = 62-63 clips from each of 8 speakers (only 1 woman; MILE kn lists will add gender balance).
- Kathbath Kannada prep DONE 15:15, LEAK CHECK PASS: train 55,443 clips / 119.0 h / 43 speakers, dev 6,077 /
  13.1 h / 8, test 5,854 / 13.5 h / 8, test-known 2,062 / 4.8 h / 20. Only 2 audit flags. One woman holds ~43%
  of dev and of test: cap clips per speaker when drawing the fixed Kannada eval lists.
- Run 4b training finished 15:17: best = final step 20,000, dev CER 5.51 (run 4: 5.92, same dev set).
  Export + fixed-list evals follow automatically.
- MILE Kannada train download slowed to ~176 KB/s at 15:10 (OpenSLR server; new connections to the main site
  and mirrors time out, internet itself fine). 15.0 of 22.6 GB; the script resumes on its own.
- Run 4b dev CER (combo4 dev): 9.63 @2000, 7.80 @4000, 7.29 @6000.
- Night2 evals still running (combo3 rest, run 2, stock base + small, run 1, vasista22); their RTF is measured
  while run 4b trains, so re-check RTF of the comparison models later on an idle machine.
- When run 4b is scored: if it beats run 3, clean data wins and run 5 (noise) builds on 4b; else on run 3.
- English (agent): Svarah downloaded (`C:/ada-data/raw/svarah`, 3 parquet, 1.1 GB) and prepared with new
  `prepare_data.py --format svarah` to `data/stt/svarah-en/test` (TEST-ONLY): 6,656 clips, 9.61 h, 115 speakers.
  No speaker column exists (file prefixes are ~2,900 sessions), so speaker = `sv_<native language>_<hash of
  metadata>` (115 of the published 117; two metadata twins merge); per-speaker metadata in `svarah-en/speakers.csv`
  (19 native languages, 17 states). Audit PASS: 1,212 clips < 1 s (1,237 one-word replies like "Wow"), 769 with
  digits, 70 speaking-rate outliers; labels are cased with punctuation (scorer normalizes). FLEURS en re-audited:
  647 clips, 122 digits, 11 "other script" (accented names like Chişinău), no speaker ids.
  Lists: `evals/en_svarah_500` (balanced, 115 speakers x 3-5 clips, 0.74 h, 56 digit clips), `evals/en_fleurs_all_300`.
- Malayalam (agent): `clean_text` maps old-style chillu (consonant + virama + ZWJ) to the atomic chillu
  (`c414e84`); dropping only the ZWJ turned e.g. chillu N into NA + visible virama (another letter). FLEURS ml
  test had 107 such spellings in 43 clips. Lists `evals/ml_fleurs_all_300` (300), `ml_fleurs_nodigits_all` (731).
- Malayalam: Kathbath ml downloaded 16:49 (16.5 GB). Only 17 train speakers and 16 of them are in valid, so the
  old rule had 1 eligible speaker (1 clip) and could hold out nobody. New `prepare_data.py --holdout-from-valid`
  (`a61ab36`): valid speakers are eligible, their valid clips follow them into dev/test. Half-per-gender caps it
  at 8 (5 F + 3 M, the 8 smallest speakers), so `--holdout-speakers 8`; train loses 4,853 clips / 12.8 h (~10%).
  Script `C:/ada-data/prep_kb_ml.ps1` (BelowNormal, log `logs/ml_prep.log`, marker `logs/ml_prep.done`).
  `data/stt/kb-ml` LEAK CHECK PASS: train 40,258 / 121.1 h / 9 spk (5 F 80.2 h, 4 M 40.9 h), dev 3,171 / 8.1 h /
  2F+2M, test 2,565 / 7.3 h / 3F+1M (top speaker 45%), test-known 884 / 2.6 h / 8. Only 6 audit flags (speaking
  rate). Text clean: 0 invisible chars, 0 old chillu, 0 digits, 0 other script; atomic chillu in 41% of clips.
  Lists `ml_kb_unseen_test_500` (balanced), `ml_kb_known_300` (balanced). Raw `raw/kathbath/malayalam` deleted
  (`malayalam.ok` kept). Small Malayalam eval: only 4 unseen test voices, 1 man; IndicVoices ml should widen it.
- English scores (`logs/en_results.md`, CER % [95% CI] / WER %): stock base Svarah 5.70 [4.9-6.5] / 13.3, FLEURS en
  4.02 [3.5-4.6] / 9.1; small Svarah 4.34 [3.6-5.2] / 9.8, FLEURS en 2.70 [2.3-3.1] / 6.5. Indian accents cost base
  ~4 WER points over US-read FLEURS. RTF is NOT valid (Kannada training, Telugu/Malayalam prep and other evals shared the CPU).
- FORGETTING: Tamil run 3 (`ada-stt-base-combo3-ct2`) on en_svarah_500 with `--language en` = CER 102.2 [100.5-104.0],
  WER 102.0. It ignores the en token and writes English speech phonetically in Tamil script ("Stop processing the
  payment" -> "ஸ்டோக் பிரசு சிங்தி பெமெண்ட்"). English output is fully lost, so the combined model MUST mix English
  training data (and keep the language token trained for en), or keep stock Whisper as the English fallback.
- English training data to mix in (licences checked 30 Nov, suggestion only, nothing downloaded):
  1) Common Voice English (CC0-1.0; now on Mozilla Data Collective, ~2,750 h validated, ~88 GB mp3; downloaders agree
     not to identify speakers). Its `accents` column has "India and South Asia (India, Pakistan, Sri Lanka)":
     152,535 clips / 3,011 speakers in v25. Filter to that accent, keep only up/down-vote clean clips; first choice.
  2) LibriSpeech (CC BY 4.0) or a slice of it as a small "US read English" anchor so FLEURS en does not drop.
  3) SPIRE-SIES spontaneous Indian English (CC BY 4.0) has only ~23 h with open transcripts: small, optional.
  Not usable: IndicVoices (CC BY 4.0, 22 Indic languages, English not listed) and Shrutilipi (CC BY 4.0, 12 Indic
  languages, no English); NPTEL2020 (15.7k h, "Creative Commons" YouTube licence of unclear variant, noisy
  auto-subtitle labels, WER 14.5% vs its own clean set); IIT-M English benchmark is CC BY-SA 4.0. Never train on Svarah.
- TELUGU (30 Nov, parallel plan step 1). Kathbath te (`C:/ada-data/prep_kb_te.ps1`, BelowNormal, log `logs/te_prep.log`):
  `data/stt/kb-te` LEAK CHECK PASS: train 59,166 / 119.4 h / 68 spk (33 F, 35 M; women hold 41k clips), dev 5,566 /
  10.8 h / 4F+4M, test 5,941 / 11.5 h / 4F+4M, test-known 2,379 / 5.0 h / 20. Hold-out = 8 of 31 eligible F + 8 of
  33 M, train loses 22.3 of 141.7 h (16%); filters removed 0 clips. Audit: 5 flags, 0 Latin / digits / other script.
  Lists `te_kb_unseen_test_500`, `te_kb_known_300` (balanced), `te_fleurs_all_300`, `te_fleurs_nodigits_all` (367).
  Raw `raw/kathbath/telugu` deleted (`telugu.ok` kept).
- `--format indicvoices` (`ae89414`, Malayalam can reuse; restored in `32f13a3` after the svarah merge dropped it from
  the CLI, with a CLI test). Schema: FLAC 16 kHz bytes, `text` (= `normalized`, standard spelling), `verbatim`
  (pronounced/dialect spelling, differs in ~46% of clips), `unsanitized_*` (noise tags + English glosses), gender
  Female/Male/Other, speaker_id, scenario (Conversation / Extempore / Read). Choices: label = `normalized` (default;
  `--iv-text verbatim` exists); clips with any `<tag>` (only `<unintelligible>`, ~1%) dropped from EVERY split (the
  reference is incomplete). Valid goes to test-known/ if its speakers are in train, else test-valid/ (audit checks it).
- IndicVoices te (`C:/ada-data/prep_iv_te.ps1`, `--holdout-speakers 32`: median 129 clips/speaker, 16 would be only
  4.7 h): raw 269,306 train clips / 552.7 h / 1,926 spk (1,058 F, 866 M, 2 Other); valid 3,295 / 6.0 h / 327 spk, 320
  of them in train -> test-known. `data/stt/iv-te` LEAK CHECK PASS: train 226,395 / 528.3 h / 1,892 spk, dev 1,808 /
  4.6 h / 16, test 2,105 / 4.9 h / 16 (held 16 F + 15 M + 1 Other), test-known 3,235 / 5.8 h / 327. Dropped 2,685
  tagged clips; filters removed 36,161 train clips (mostly < 1 s, plus common phrases like "హలో" that occur in test).
  Audit flags: train 4,952 "repeated transcript" (conversational short phrases) + 483 speaking rate; held-out sets
  only "very short audio" (dev 91, test 132, test-known 435; test is left as published). Lists `te_iv_unseen_test_500`
  (balanced), `te_iv_known_300` (balanced). Raw IndicVoices telugu deleted, `raw/indicvoices.lock` released.
- Telugu READY for the combined model: kb-te 119 h + iv-te 528 h train (~647 h), 6 fixed te lists. No training run yet.
  Open: IndicVoices is 4x Kathbath and conversational; consider capping iv-te hours per step or per speaker in the mix.

- KANNADA MILE (agent, 30 Nov): train archive was crawling (~33 KB/s); `download_mile_kn.ps1` now alternates the
  ELDA mirror (bytes checked identical) and the main site, 30 s connect timeout, 30 min per attempt, and skips an
  archive already extracted (a restart had begun re-downloading the deleted test tar; that 3 MB partial is deleted). Main site then gave ~1.9 MB/s: done 18:35, extracted 18:48.
- MILE kn prep (`C:/ada-data/prep_mile_kn.ps1`, BelowNormal, log `logs/kn_mile_prep.log`): `data/stt/mile-kn`
  LEAK CHECK PASS: train 75,357 / 250.1 h / 707 spk (filters removed 6,373 of 81,730), dev 897 / 3.1 h / 8,
  test 960 / 3.2 h / 8 (16 held-out train speakers x 120 clips), test-known 21,891 / 72.8 h / 190. NOTE the official
  MILE test speakers are NOT in train (0 shared), so "test-known" is really a second unseen set. Flags: train 2,935
  repeated transcripts, test/test-known ZWNJ only (labels as published; clean_text drops it).
- MILE kn fixed lists: `evals/kn_mile_unseen_test_500` (balanced, 8 held-out speakers x 62-63) and
  `evals/kn_mile_known_300` (balanced, 190 official-test speakers x 1-2). Not yet scored (added to `run_kn1.ps1`; a re-run after KN1 DONE scores only them).
- COMBINED KANNADA `data/stt/combo-kn` (`C:/ada-data/prep_combo_kn.ps1`, log `logs/kn_combo_prep.log`, Tamil combo4
  options: `--max-per-speaker 5000`, test sentences of kb-kn test + test-known, mile-kn test + test-known, fleurs-kn
  excluded): train 128,433 / 364.4 h / 750 spk (kb-kn 53,078 after the cap, mile-kn 75,355), dev 6,974 / 16.1 h / 16.
  Audit LEAK CHECK PASS against all 5 Kannada test dirs (only kb-kn test-known shares speakers, by design).
- Raw `C:/ada-data/raw/mile_kn` DELETED after prep + PASS (owner OK). `download_mile_kn.ps1` / `extract_mile_kn.ps1`
  now exit at once when `data/stt/mile-kn/train/metadata.csv` exists (their markers were inside the deleted folder).
- Kannada READY for training on combo-kn (no run 2 started: lead decides GPU use for the combined model).

## 2026-11-28 (laptop, Day 2)

**What changed**
- Full log in `docs/logs/DAY2_LOG.md`; plan and owner decisions in `docs/logs/DAY2_PLAN.md`.
- Review file fixes (`142c717`): speaker-balanced splits, label cleaning (no punctuation), leakage report on
  every held-out set, CER checkpoint selection, run manifest, fixed eval lists with CI, non-speech set.
- Leak gate fixes (`6a0ca97`): dev deduped against test, combined train deduped against combined dev.
- Re-prepared data `cv2-ta`, `kb2-ta`, `mile2-ta`, `combo4-ta` (202,085 train clips), all audits PASS.

**What was checked**
- 42 tests pass, ruff clean. Offline loading of all eval models verified.
- VAD finding: run 2 hallucinates on 100% of non-speech clips with VAD off (0% with VAD on).

**What is live**
- Nothing published. Running unattended: run 3 finish + export + evals, then `night2.ps1` (run 4 + all
  fixed-list evals), `push_loop.ps1` pushes every 30 min from 16:00 until 2026-11-29 12:00.

- Run 3 done (`models/ada-stt-base-combo3-ct2`): CV CER 5.22, Kathbath unseen 6.16, FLEURS no-digits 10.56.
- Run 4 first attempt spilled VRAM into shared RAM (182 s/step); restarted 15:23 with the safe config
  (grad checkpointing on, workers 0), ~3.1 s/step, ETA about 20:50. `speed_watchdog.ps1` restarts it from
  the last checkpoint if it slows past 15 s/step for 30 min.
- Pushes: Scheduled Task "ADA git push" every 30 min (`C:\ada-data\push_once.ps1`), replaces push_loop.

**Open / next**
- Read `logs/day2_results.md`; check run 4 against the release bar (in `DAY2_PLAN.md`).
- Remove the Scheduled Task "ADA git push" when the owner no longer wants auto-pushes.
- Smoke test should run full-size batches a few minutes and check shared GPU memory (missed the overflow).
- Remove the Scheduled Task "ADA night2 resume" (`Unregister-ScheduledTask -TaskName 'ADA night2 resume'`).
- Run 5: noise / non-speech augmentation (hallucination without VAD).
- Windows Update paused until 2026-12-05; resume it after the runs.

## 2026-11-27 (laptop, Day 1)

**What changed**
- Day 1 of `LAPTOP_DAY1_PLAN.md` done; full log with every command and number in `docs/logs/DAY1_LOG.md`.
- First model `models/ada-stt-base/final` → `models/ada-stt-base-ct2` (int8, 78 MB). Common Voice only.
  CV test CER 27.4 → **8.5**, FLEURS CER 52.5 → **19.3** (no-digits 16.3). vasista22 (244M): CV 5.2,
  FLEURS no-digits 7.7. ADA runs ~9x faster than real time on the laptop CPU.
- Code fixes: audit per-split counts (`0b449ff`), validate on CV dev with 1000-clip cap instead of full test
  (`fcbd7f1`), TensorBoard dir (`7f7c29a`), pyproject SPDX license. Added `CLAUDE.md`, this file.
- Machine: Smart App Control turned OFF; AC sleep/hibernate = Never.

**What was checked**
- 22 tests pass, ruff clean. check_gpu All good (RTX 5050, bf16). FLEURS audit identical to the cloud's.
  CV audit: 0 test sentences / test speakers / dev speakers seen in train.

**What is live**
- Nothing is published. Models are local only (`models/`, gitignored).

**Open / next (Day 2)**
- IISc-MILE re-download running as a standalone process (`C:\ada-data\download_mile.ps1`, log
  `C:\ada-data\raw\mile_download.log`). When it says ARCHIVE OK: delete `mile_tamil_asr_corpus.tar.gz.bad`,
  extract, `prepare_data.py --format mile --drop-digit-clips --dedupe-test-sentences --min-seconds 1`, audit.
  If the laptop was off, just rerun the script: it resumes.
- Kathbath converter (`--format hfparquet`), HF access already granted (Kathbath + IndicVoices).
- Combine CV + MILE + Kathbath, full run, compare with vasista22 and the 74M conformer.
- Decide: cap clips per speaker (one CV speaker = 26% of train); try `dataloader_num_workers > 0`.
