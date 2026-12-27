# Hyperspectral Bloodstain Age Analysis: A Leave-Scene-Out Validation Study

Can a classifier distinguish fresh from aged bloodstains in a scene it has never seen? This study uses HyperBlood hyperspectral images to compare random pixel splits, held-out images and held-out scenes. The strongest finding was broad fresh/aged separation. The [report](REPORT.md) and Streamlit viewer show where that distinction held up and where it failed.

> **Research prototype. Not forensic evidence.**

[Tag v1.4](https://github.com/Dipyayan14/hyperspectral-bloodstain-age-analysis/releases/tag/v1.4) is the submitted version. Later commits are documentation only.

## Headline results

Leave-one-scene-out validation (LOSO) holds back every image from the test scene. Each image contributes one decision.

| Question | Finding |
| --- | --- |
| Fresh or aged? | **12/13 images correctly** with raw spectra, 256 training pixels per image and prespecified seed 42. |
| Does the seed matter? | Across 10 additional forest seeds, 11–12 of 13 images were classified correctly with the same training draw. |
| All eligible training pixels | **11/13** correct. |
| Training-label permutation | **p = 0.016** for the fixed draw. Post hoc and indicative only. |
| Age in hours | Hour-level regression did not achieve usable age estimation. Mean absolute error was 83.05 hours for RandomForest and 106.34 hours for the median baseline. |
| Four age classes | Four-class generalization could not be established because the only main-camera image in the 48-hour class had no same-class training example when held out. |
| Camera shift | The observed camera shift was concentrated at the spectral ends. Between 450 and 900 nm, the camera pair was closer than either age pair. A camera effect remained within that range. |

![Performance by task for leaky pixel, held-out image and held-out scene splits](results/stage4/protocols.png)

The random pixel split leaks information because pixels from the same image appear in training and testing. The permutation check below shuffles labels across training images.

![Observed balanced accuracy against the permutation distribution](results/stage4/permutation.png)

## What this does not show

The 13 main images came from only 3 blood samples. Scene, lighting and camera changes can affect predictions. The separate camera test covered aged blood only. The study cannot establish hour-level estimates or validate a forensic tool.

## Windows setup and runtimes

### Quick start without raw data

Tested on Windows with PowerShell and 64-bit Python 3.12.16 and Streamlit 1.51.0. Clone the repository, or extract the submission ZIP and start at the environment command in the project root. These commands avoid activation policies and use saved outputs without training.

```powershell
git clone https://github.com/Dipyayan14/hyperspectral-bloodstain-age-analysis.git
cd hyperspectral-bloodstain-age-analysis
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tests\smoke_app.py
.\.venv\Scripts\python.exe tests\check_report.py
.\.venv\Scripts\python.exe -m streamlit run app\streamlit_app.py
```

Open [the local viewer](http://127.0.0.1:8501). Stop it with Ctrl+C. All six pages show the research warning. The app reads the abstract, camera interpretation and limitations directly from REPORT.md.

![Spectra page showing the image, blood mask and spectral comparison](results/app_screenshots/spectra.png)

### Full reproduction

Use a separate working copy because these commands regenerate outputs. Install Git, PowerShell 7 (pwsh) and curl.exe. If starting from a ZIP, initialise Git and commit the extracted project first so each run can record its revision. Set a local Git identity if needed. Activate the environment or substitute `.\.venv\Scripts\python.exe` for `python`.

Setup downloads HyperBlood from [Zenodo](https://zenodo.org/records/3984905) into `data/raw/`. The archive is 2.3 GB (as listed on the Zenodo record). Setup verifies the archive before extraction. Allow space for both copies. For manual setup, put `HyperBlood.zip` and the [record JSON](https://zenodo.org/api/records/3984905) saved as `record.json` in that folder before setup.

```powershell
python run.py setup
python run.py stage1
python run.py stage2
python run.py stage3
python run.py stage4
python run.py seedcheck
python run.py assets
python -m src.audit_assets
python run.py stage6
python tests/check_report.py
python tests/smoke_app.py
```

### Runtime guide

Approximate local Windows observations follow. The download took about 28 minutes. The stage timings below are rough windows between the pre-run source commits and the final saved output timestamps, including launch overhead. These are not controlled benchmarks. Network speed, CPU, memory and disk throughput affect elapsed time.

| Operation | Observed time |
|---|---:|
| Setup with downloaded ZIP | ~3 min |
| Stage 1 | ~1 min |
| Stage 2 | ~1 min |
| Stage 3 including all-pixel repeats | ~21 min |
| Stage 4 through permutation output | ~8 min |
| Asset generation | ~40 s |
| Seed check | not measured |
| Mask audit | not measured |
| Report generation | not measured |

### Reproduction notes

- **Spectra.** Stage 1 checks the setup hashes. The executed notebook reads `spectra.json` and renders both plots. Original pixel IDs equal the zero-based row times original width plus column. F(2k) retains its distributed grid here.
- **Features.** After setup, `python run.py stage2` records the grid comparison, ordered pixel IDs, configuration, hashes, revision and PCA fit in the [manifest](results/stage2/manifest.json). Keep `features.csv` and the cross-instrument holdout `f2k.csv` separate. Both select matching wavelengths before median normalisation. Use only `band_` columns by default. Alternatives are `depth_542`, `depth_578` and `red_edge_nm`. A blank red edge flags an unreliable slope. Exclude flags and metadata from predictors. Fit missing-value handling inside training folds only.
- **Models.** Stage 3 fits the [frozen design](STAGE3.md). Stage 4 verifies those tables, recomputes binary forest votes and runs training-image permutations. See the [closing analyses](results/stage4/results.md). Use `python -m src.closing` to regenerate tables and plots from saved votes and permutations.
- **Seed stability.** After Stage 4, `python run.py seedcheck` verifies seed 42 on the saved draw and fits seeds 200–209 with 32 trees, then 200 trees for sensitivity only. The [per-seed table](results/stage7/per_seed.csv) includes the reference. The [image summary](results/stage7/per_image.csv) and [figure](results/stage7/seed_stability.png) exclude it.
- **Viewer.** To copy the viewer without raw cubes, training code or fitted models, preserve the paths of `app/`, `.streamlit/config.toml`, `REPORT.md`, `requirements.txt`, `results/app_assets/`, `results/stage3/distances.csv` and the Stage 4 files `binary_images.csv`, `camera.csv`, `protocols.png`, `permutation.png` and `age_scatter.png` in `results/stage4/`.
- **Assets.** After setup and Stage 1, `python run.py assets` uses raw inputs, verifies hashes and spectral means, and saves contrast-stretched previews, class-1 overlays and population standard deviations over eligible median-normalised pixels. The display toggle divides mean and standard deviation by each image’s mean at the retained band nearest 800 nm. It triggers no training or evaluation.
- **Checks.** `python tests/smoke_app.py` exercises pages and controls in an isolated copy of the runtime files. With Microsoft Edge installed, `python tests/screenshots.py` starts and stops a loopback server to check rendering and regenerate the six captures in `results/app_screenshots/`. The [mask audit](results/stage6/mask_check.csv) requires raw inputs and checks full-resolution blood pixels and resized images. Downsampling reduces pixel counts.
- **Report.** `python run.py stage6` rebuilds REPORT.md and the spectral-end calculation from saved files in a Git checkout without training. Edit `src/report.py` to change report text. Keep headings aligned with the app and review interpretation if inputs change. `python tests/check_report.py` also works in the ZIP. It checks report numbers in context, hashes and key metrics without fetching references or fitting models. Paper facts and design constants in [sources.json](results/stage6/sources.json) require human verification.

## Repository layout

- `.streamlit/` — viewer configuration
- `app/` — Streamlit pages and styling
- `data/` — approximate ages and filename mapping
- `notebooks/` — spectral plots
- `results/` — saved tables, figures, manifests, previews and screenshots
- `scripts/` — dataset setup
- `src/` — processing, models, validation and report generation
- `tests/` — report, viewer and screenshot checks

## Data and attribution

HyperBlood by Michał Romaszewski, Przemysław Głomb, Arkadiusz Sochan and Michał Cholewa is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) at [Zenodo DOI 10.5281/zenodo.3984905](https://doi.org/10.5281/zenodo.3984905). Approximate ages follow Table 1 of [arXiv:2008.10254](https://arxiv.org/abs/2008.10254). See also the [journal article DOI 10.1016/j.forsciint.2021.110701](https://doi.org/10.1016/j.forsciint.2021.110701).

This study applied class-1 masking, band and row exclusion, median normalisation and pixel sampling, and generated downsampled previews. The raw data is absent from this repository and the submission ZIP.

## Licence

The code uses the [MIT licence](LICENSE). REPORT.md and the project figures are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). HyperBlood retains its own CC BY 4.0 licence.

## How to cite

Use [CITATION.cff](CITATION.cff) for the project. Cite the dataset and its authors separately when using HyperBlood.

## Acknowledgements and responsible use

Thanks to the HyperBlood authors for sharing their data and annotations. The MR.ACKER handbook supplied the project brief. Use this study to examine validation methods. Do not use its predictions to date an unknown stain or support a legal decision.
