# Runs 4c and 4d (2026-12-01 to 2026-12-02)

Raw machine logs and result files are copied next to this file in `run4c_4d/` (snapshots of `logs/`;
`docs/logs/run4c_4d/` is refreshed by the hourly push task while run 4d is still scoring).

All scores: CER %, laptop CPU, int8, beam 5, VAD on, fixed seeded clip lists in `evals/`. "Paired" = the
two models on the same clips, 1000 bootstrap resamples; a 95% interval that crosses 0 = no real difference.

## Run 4c: 4b + about 10% English

- Data `data/stt/tamen4c`: 224,085 train clips (cv2-ta 37,355, kb2-ta 89,555, mile2-ta 75,175,
  LibriSpeech train-clean-100 22,000 = 9.8%). Leak check PASS (0 overlap incl. Svarah / FLEURS en).
- From 4b, lr 1.5e-5, 16,000 steps, 2026-12-01 18:00 to 22:38. Dev CER 5.84 (2k) -> 5.13 (16k).

| List | 4b | 4c |
|---|---|---|
| Common Voice ta (500) | 7.53 | 7.31 |
| Kathbath unseen (500) | 5.64 | 5.22 |
| Kathbath known (300) | 5.00 | 4.63 |
| MILE unseen (500) | 4.99 | 4.66 |
| MILE known (300) | 3.32 | 3.04 |
| FLEURS ta all (300) | 12.70 | 12.85 |
| FLEURS ta no-digit clips (673) | 11.03 | 10.88 |
| English, Svarah (500) | 103.04 | 41.27 |
| English, FLEURS en (300) | 95.31 | 12.03 |
| Non-speech, VAD on | - | 0% text |

Paired 4c vs 4b: KB unseen -0.43, KB known -0.37, MILE unseen -0.34, MILE known -0.27 (all real);
CV -0.22 and FLEURS +0.21 (no real difference).
Speed (idle, 4 threads, 200 clips): RTF 0.173, p50 latency 0.95 s, peak RAM 323 MB; 3-minute joined audio
CER 3.86 (4b 4.67). Quantization: kb_unseen float32 5.59 vs int8 5.64 (4b).
Power cut / charger out 01:22 to 10:00 on 12-02: laptop slept on battery; DC sleep and hibernate now off.

## Run 4d: 4c + phone-line and noise augmentation

- Same tamen4c data. From 4c, lr 1e-5, 16,000 steps, `augment: {p_telephone: 0.3, p_noise: 0.3}`
  (`src/ada/stt/augment.py`: 8 kHz, 300-3400 Hz, mu-law 8-bit; white/pink/brown noise at 5-30 dB SNR;
  random gain). Dev clips stay clean. Training 2026-12-02, finished 15:58 (one restart from checkpoint-4000
  at 12:47 after the chain was restarted).
- Dev CER: 5.55 (2k), 5.34, 5.33, 5.29, 5.29, 5.32, 5.19 (14k), then 16k.
- New test conditions: `evaluate.py --degrade telephone | noise10 | telephone_noise`, seeded per clip.

| Condition | 4c | 4d | Paired 4d - 4c |
|---|---|---|---|
| Kathbath unseen, phone line | 7.01 | 6.53 | -0.49 [-0.70, -0.28] |
| Kathbath unseen, 10 dB noise | 8.72 | 7.52 | -1.21 [-1.53, -0.88] |
| Kathbath unseen, phone + noise | 8.46 | 7.18 | -1.28 [-1.57, -0.99] |
| MILE unseen, phone line | 5.16 | 4.82 | -0.34 [-0.61, -0.15] |

Clean Tamil, paired 4d - 4c: CV -0.29, KB unseen -0.10, KB known -0.14, MILE unseen -0.13,
MILE known +0.09, FLEURS all -0.16 (none a real difference; nothing worse).

Still scoring at the time of writing (19:16): FLEURS no-digits, FLEURS digits-as-words, English
(Svarah, FLEURS en), non-speech. See `run4c_4d/run4d.log` and the top of `handoff.md` for the final call.

## Decision rule

Ship the best of 4c / 4d with no clean Tamil list worse; the phone / noise scores count most (phone-call
audio is the target). As of 19:16, 4d leads on every phone / noise list and is level on clean Tamil.
