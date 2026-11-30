# Day 2 fixed-list results

CER % [95% bootstrap CI] / WER %, laptop CPU int8, beam 5, VAD on unless marked. Lists in evals/.

| model | en_svarah_500 | en_fleurs_all_300 | mean RTF |
|---|---|---|---|
| base | **5.70** [4.9-6.5] / 13.3 | **4.02** [3.5-4.6] / 9.1 | 0.20 |
| small | **4.34** [3.6-5.2] / 9.8 | **2.70** [2.3-3.1] / 6.5 | 0.57 |
| models/ada-stt-base-combo3-ct2 | **102.21** [100.5-104.0] / 102.0 |  | 0.93 |
