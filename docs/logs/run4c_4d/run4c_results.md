# Day 2 fixed-list results

CER % [95% bootstrap CI] / WER %, laptop CPU int8, beam 5, VAD on unless marked. Lists in evals/.

| model | cv_test_500 | kb_unseen_test_500 | kb_known_300 | mile_unseen_test_500 | mile_known_300 | fleurs_all_300 | fleurs_nodigits_all | en_svarah_500 | en_fleurs_all_300 | nonspeech | nonspeech (no VAD) | mean RTF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| models/ada-stt-base-clean4b-ct2 | **7.53** [6.7-8.4] / 35.8 | **5.64** [5.2-6.0] / 29.7 | **5.00** [4.5-5.5] / 28.0 | **4.99** [4.6-5.4] / 27.4 | **3.32** [2.9-3.8] / 19.7 | **12.70** [9.2-17.1] / 35.0 | **11.03** [8.6-14.0] / 33.5 | **103.04** [100.9-105.5] / 102.1 | **95.31** [94.7-96.0] / 99.2 |  |  | 0.22 |
| models/ada-stt-base-tamen4c-ct2 | **7.31** [6.5-8.2] / 35.0 | **5.22** [4.8-5.6] / 28.5 | **4.63** [4.2-5.1] / 26.9 | **4.66** [4.3-5.0] / 25.8 | **3.04** [2.6-3.5] / 18.5 | **12.85** [9.3-17.4] / 34.9 | **10.88** [8.4-13.8] / 32.5 | **41.27** [36.9-45.6] / 49.4 | **12.03** [10.8-13.4] / 23.9 | 0.0% halluc | 100.0% halluc | 0.77 |
