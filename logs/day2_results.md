# Day 2 fixed-list results

CER % [95% bootstrap CI] / WER %, laptop CPU int8, beam 5, VAD on unless marked. Lists in evals/.

| model | cv_test_500 | kb_unseen_test_500 | kb_known_300 | mile_unseen_test_500 | mile_known_300 | fleurs_all_300 | fleurs_nodigits_all | nonspeech | nonspeech (no VAD) | mean RTF |
|---|---|---|---|---|---|---|---|---|---|---|
| models/ada-stt-base-clean4-ct2 | **7.78** [7.0-8.7] / 37.2 | **5.98** [5.5-6.4] / 32.3 | **5.08** [4.7-5.5] / 28.2 | **5.26** [4.8-5.7] / 28.8 | **4.05** [3.4-4.7] / 22.0 | **14.32** [11.8-17.2] / 37.1 | **10.69** [8.9-12.6] / 34.7 | 0.0% halluc | 100.0% halluc | 0.20 |
| models/ada-stt-base-combo3-ct2 | **7.40** [6.7-8.2] / 35.5 | **5.48** [5.1-5.9] / 29.6 | **4.77** [4.4-5.2] / 27.0 | **4.90** [4.5-5.3] / 27.1 | **3.75** [3.1-4.5] / 20.1 | **13.89** [11.4-17.0] / 35.4 | **10.24** [8.4-12.3] / 32.8 | 0.0% halluc | 100.0% halluc | 3.19 |
| models/ada-stt-base-combo-ct2 | **7.33** [6.6-8.1] / 36.6 | **5.48** [5.1-5.9] / 29.6 | **4.78** [4.3-5.2] / 27.1 | **7.24** [6.8-7.7] / 36.0 | **7.38** [6.6-8.3] / 32.6 | **13.41** [11.0-16.2] / 35.7 | **10.14** [8.5-12.1] / 33.5 | 0.0% halluc | 100.0% halluc | 0.28 |
