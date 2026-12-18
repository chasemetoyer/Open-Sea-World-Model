# Third-party notices

Open-Sea is released under the MIT License ([`LICENSE`](LICENSE)). This file lists the third-party
work that the repository includes or derives from, and the work it uses without including it.

## Data

### SOVIS v1.0.0, Creative Commons Attribution-ShareAlike 4.0

- **Source:** "SOVIS: A Sonar-Visual Dataset for Cross-Modal Underwater Robot Perception", by Weitung
  Chen, Phil Tinn, Per Gunnar Auran, Martin Ludvigsen and Peter Halland Haro, version 1.0.0, at
  https://huggingface.co/datasets/weitung1121/SOVIS (revision `v1.0.0`). The paper: "A Sonar-Visual
  Dataset for Cross-Modal Underwater Robot Perception", ICRA 2026 Workshop: From Sea to Space:
  Advancing Perception in Harsh Domains.
- **License:** CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/. The dataset's tools are
  under the MIT License.
- **What this repository includes:**
  - `research/stage_10/sovis_metadata.json` reproduces, unchanged, the text of the dataset's
    `calibration/sensors.yaml`, `calibration/sonar_bearings.csv` and `calibration/sync.csv`, and the
    rows of `data/sessions.parquet` and `data/highlights.parquet`, with the dataset's file list,
    sizes and digests.
  - `research/stage_10/MANIFEST.md` is a table built from `data/sessions.parquet` and
    `calibration/sync.csv`.
  - `src/realsea_data.py` holds the three parameters of the dataset's released horizontal lens model.
  - The other files in `research/stage_10/` and `results/stage_10/` hold measurements and statistics
    that this repository's code computed from the recordings. They contain no camera images, sonar
    images or recordings.
- **Its license applies.** To the extent that these files contain SOVIS material, that material
  remains under CC BY-SA 4.0. The MIT License does not cover it, and adaptations of it must be shared
  under CC BY-SA 4.0.
- **Images:** none in this repository. Stage 10's password-protected demonstration, which is not part
  of the repository, shows downsampled SOVIS camera frames and sonar pings. They remain under
  CC BY-SA 4.0.

## Re-implemented from a reference

### SOVIS tools, MIT License

The dataset's `tools/sovis.py` was never run, and none of its code was copied. Its conventions (the
range-scale correction, the beam bearings and the lens model) were re-implemented in
`src/realsea_data.py` and tested against the dataset card.

## Used, not included

### Python packages pinned in `requirements.txt`

| Package | Version | License | Used for |
| --- | --- | --- | --- |
| NumPy | 2.5.5 | BSD-3-Clause, with bundled parts under other permissive licenses | every stage |
| PyTorch | 2.15.0 | BSD-3-Clause, with bundled parts under other permissive licenses | the neural models, Stages 4–9 |
| Matplotlib | 3.11.2 | Matplotlib License (PSF-based) | figures |
| Pillow | 13.0.0 | MIT-CMU | images |

### In Stage 10's cloud images

Installed inside Modal containers by `experiments/stage_10_modal.py`, which pins their versions or
records them in each report:

| Package | License | Used for |
| --- | --- | --- |
| PyArrow | Apache-2.0 | reading the dataset's Parquet files |
| huggingface_hub | Apache-2.0 | downloading the dataset into the Modal Volume |
| LightGBM | MIT | the bottleneck diagnostic's flexible predictors |
| Playwright, with Chromium | Apache-2.0 (Chromium: BSD-3-Clause) | screenshots of the demonstration |

The launchers use the Modal client (Apache-2.0) and Modal's hosted service, under your own account.
