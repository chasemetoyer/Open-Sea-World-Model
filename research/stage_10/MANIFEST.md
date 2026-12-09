# Stage 10 dataset manifest (SOVIS v1.0.0)

Source: Hugging Face `weitung1121/SOVIS`, revision `v1.0.0`, commit `559ca7cd4ec2…`, CC BY-SA 4.0. Built from the released `data/sessions.parquet` and `calibration/sync.csv` (metadata only; the partitions were fixed from these before any sensor data were read). Sensor data live only on the Modal Volume `open-sea-stage-10`.

| session | site | role | sync | lag (s) | duration (s) | frames | raw pings | frames without close ping | seabed frames (camera / sonar) | fish boxes | sonar modes | range (m) | gain (%) | depth (m) | content |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `2024-07-09_15-09-42` | A | training | assumed | 1.05 | 127.5 | 1,171 | 1,812 | 70 | 0 / 0 | 0 | 1 | 6.0-6.0 | 80 | -0.1–18.0 | water-column, ascent, surface |
| `2024-07-09_15-22-33` | A | training | yaw | 1.27-1.31 | 885.8 | 8,066 | 12,720 | 187 | 0 / 68 | 0 | 1+2 | 6.0-60.0 | 50/60/70/72/77/80/82/83.2/90/92/100 | 6.1–31.0 | water-column, descent, marine-snow |
| `2024-07-09_15-37-26` | A | training | yaw | 1.26-1.27 | 715.2 | 6,533 | 10,470 | 163 | 0 / 3 | 0 | 1 | 9.0-9.0 | 90 | -0.1–31.0 | water-column, ascent, surface, boat |
| `2024-07-09_15-51-01` | A | training | yaw | 1.26 | 268.8 | 2,436 | 3,830 | 116 | 0 / 0 | 0 | 1 | 9.0-9.0 | 90 | -0.5–10.2 | water-column, surface, boat |
| `2024-07-10_13-33-22` | A | training | assumed | 1.65-1.67 | 1619.1 | 14,084 | 20,846 | 1,156 | 0 / 1,355 | 0 | 1 | 1.0-119.9 | 100 | -0.2–90.8 | deep, lamp-lit, water-column, marine-snow |
| `2024-07-09_17-01-17` | C | training | seabed | 0.93-0.93 | 100.6 | 966 | 1,505 | 75 | 0 / 0 | 0 | 1 | 7.0-7.0 | 100 | -0.1–1.0 | surface |
| `2024-07-09_17-34-05` | C | training | seabed | 0.89-0.90 | 62.1 | 469 | 751 | 115 | 469 / 469 | 0 | 1+2 | 4.5-7.0 | 100 | 7.2–7.6 | seabed, kelp, fish |
| `2024-07-10_10-52-25` | C | training | assumed | 1.67 | 41.7 | 329 | 544 | 68 | 91 / 190 | 0 | 1 | 7.0-7.0 | 100 | 2.2–9.6 | seabed, kelp |
| `2024-07-09_16-27-15` | B | validation (development) | yaw | 1.05 | 567.4 | 4,873 | 7,416 | 498 | 186 / 341 | 0 | 1+2 | 7.0-119.9 | 90/94/100 | -0.5–21.5 | water-column, seabed, sand |
| `2024-07-09_17-04-02` | C | fish development (D1: fitting / held-out) | seabed | 0.87-0.92 | 1796.4 | 13,721 | 20,392 | 3,139 | 8,988 / 12,057 | 603 | 1+2 | 7.0-7.0 | 100 | -0.0–8.6 | seabed, kelp, rock, sand, fish, labelled |
| `2024-07-10_11-16-02` | D | sealed test, measured sync | seabed | 1.80 | 299.3 | 2,713 | 4,266 | 154 | 1,813 / 2,339 | 0 | 1 | 7.0-7.0 | 70 | -0.1–6.8 | seabed, kelp, rock, surface |
| `2024-07-10_12-15-12` | E | sealed test, measured sync | yaw | 1.54 | 49.6 | 496 | 863 | 0 | 0 / 0 | 0 | 1 | 7.0-7.0 | 70 | -0.1–0.6 | surface |
| `2024-07-10_12-17-59` | E | sealed test, measured sync | yaw | 1.53 | 131.8 | 1,144 | 1,915 | 69 | 0 / 5 | 0 | 1 | 7.0-7.0 | 70 | 0.1–40.1 | water-column, descent |
| `2024-07-10_12-20-22` | E | sealed test, assumed sync | assumed | 1.67 | 321.2 | 2,814 | 4,550 | 186 | 78 / 332 | 0 | 1 | 5.5-7.5 | 70 | 39.2–72.6 | deep, lamp-lit, seabed, rock, water-column |
| `2024-07-10_12-37-33` | E | sealed test, assumed sync | assumed | 1.63 | 0.7 | 8 | 9 | 34 | 0 / 0 | 0 | 1 | 19.0-19.0 | 100 | 0.5–0.6 | surface |
| `2024-07-10_13-04-17` | F | sealed test, assumed sync | assumed | 1.67-1.68 | 947.8 | 8,098 | 11,689 | 784 | 22 / 918 | 0 | 1 | 11.0-19.0 | 100 | -0.5–33.1 | seabed, sand, water-column, surface, boat |
| `2024-07-09_17-35-22` | C | sealed fish test | seabed | 0.89 | 198.2 | 1,560 | 2,481 | 311 | 734 / 1,420 | 72 | 2 | 4.5-4.5 | 100 | 5.0–7.8 | seabed, kelp, fish, labelled |

Sessions in the release: 17; all are assigned above.

| role | sessions | frames | raw pings | duration (s) |
|---|---|---|---|---|
| training | 8 | 34,054 | 52,478 | 3,820.8 |
| validation | 1 | 4,873 | 7,416 | 567.4 |
| fish development | 1 | 13,721 | 20,392 | 1,796.4 |
| sealed, measured sync | 3 | 4,353 | 7,044 | 480.7 |
| sealed, assumed sync | 3 | 10,920 | 16,248 | 1,269.7 |
| sealed fish | 1 | 1,560 | 2,481 | 198.2 |

Notes:
- `sync`: the release's clock-offset quality per sonar power-on. `yaw` and `seabed` offsets were measured from the vehicle's yaw or seabed alignment; `assumed` offsets reuse a same-day median and can be off by about ±0.4 s.
- Frames are camera frames of `frames` (each paired with its nearest ping within 0.1 s); raw pings are every ping in `raw_pings`, which is what the engine uses (each ping once).
- Seabed and fish counts are the release's automated tags and human boxes: proxies, never geometric ground truth.
- The fish-test session appears in two `frames/train` shards (the `mini` configuration), in `fish/test.parquet` and in its own `raw_pings` file; the partition guard keys on the session ID, so all four stay sealed.
