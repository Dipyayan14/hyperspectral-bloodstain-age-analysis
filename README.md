# Hyperspectral Bloodstain Age Analysis: A Leave-Scene-Out Validation Study

**Research prototype. Not forensic evidence.** Start with [the study](REPORT.md). The six-page viewer and report checks use saved outputs. They require no download of hyperspectral cubes and no model training.

Source data from [HyperBlood](https://doi.org/10.5281/zenodo.3984905) by Michał Romaszewski, Przemysław Głomb, Arkadiusz Sochan and Michał Cholewa. The [Zenodo record](https://zenodo.org/records/3984905) lists [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). This study derives masked previews, selected spectra and analyses from the data. Approximate ages follow Table 1 of [arXiv 2008.10254](https://arxiv.org/abs/2008.10254). The MR.ACKER handbook is credited as the project brief.

## Windows quick start

Extract the ZIP or clone the repository. Open PowerShell at the project root. Use 64-bit Python 3.12. The commands below avoid PowerShell activation policies.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tests\smoke_app.py
.\.venv\Scripts\python.exe tests\check_report.py
.\.venv\Scripts\python.exe -m streamlit run app\streamlit_app.py
```

Open [the local viewer](http://127.0.0.1:8501) and stop it with Ctrl+C. The permanent banner applies to every page. The app reads the abstract, camera interpretation and limitations directly from REPORT.md.

## Reproducing the analysis from source

The following commands **regenerate outputs**. Stages 3 and 4 perform model fitting. Use a separate working copy to preserve submitted results. Use Git, PowerShell 7 (pwsh) and curl.exe. From a ZIP, initialize and commit a local Git repository before reproducing the pipeline so each run can log its source revision. Set a Git identity locally if necessary. For the remaining examples, activate the environment or substitute `.\.venv\Scripts\python.exe` for `python`.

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

Setup downloads **2,289,166,366 bytes** (about 2.29 GB) and verifies the Zenodo archive before extracting into data/raw. Both archive and extracted cubes need disk space. The raw directory is excluded from the submission. For a manual download, place HyperBlood.zip and the [record JSON](https://zenodo.org/api/records/3984905) as record.json in data/raw before setup.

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

Stage 1 verifies hashes against the local setup manifest. The executed notebook reads spectra.json and renders both plots. Original pixel IDs use zero-based row times original width plus column. F(2k) remains separate on the wavelength grid distributed by the authors.

## Stage 2

Run `python run.py stage2` after setup. The manifest in results/stage2 records the grid comparison, original pixel IDs in table order, configuration, file hashes, source revision and PCA fit. The main table is features.csv. Keep f2k.csv separate for the cross-instrument test. Both tables select matching wavelengths before median normalization. Stage 1 continues to use the complete distributed F(2k) grid.

Use only columns starting with `band_` for the default feature set. The alternatives are depth_542, depth_578 and red_edge_nm. A blank red-edge value indicates a flagged slope. Exclude the quality flag and metadata from predictors. Fit any missing-value handling on training folds only. See REPORT.md for interpretation.

## Stages 3 and 4

Run `python run.py stage3` to reproduce the [frozen evaluation design](STAGE3.md). Run `python run.py stage4` for the [closing analyses](results/stage4/results.md). Stage 4 uses the verified Stage 3 tables, recomputes binary forest votes and performs the training-image permutation test. To regenerate only the tables and plots from saved votes and permutations, run `python -m src.closing`.

## Stage 5 · Streamlit viewer

The committed viewer runs without raw cubes, training code or a fitted model. Keep these files together with their original relative paths when copying the viewer.

- `app/`, `.streamlit/config.toml`, `REPORT.md` and `requirements.txt`
- `results/app_assets/`
- `results/stage3/distances.csv`
- `results/stage4/` files `binary_images.csv`, `camera.csv`, `protocols.png`, `permutation.png` and `age_scatter.png`

Only asset regeneration needs the original dataset. After setup and Stage 1, use `python run.py assets`. This verifies input hashes and Stage 1 means, builds contrast-stretched previews and class-1 overlays, and saves population standard deviations over all eligible median-normalized pixels. The display-only toggle divides both mean and standard deviation by that image’s mean at the retained band nearest 800 nm. No training or evaluation is triggered.

Run `python tests/smoke_app.py` to check all pages and controls in a temporary copy containing only the runtime files. Run `python tests/screenshots.py` with Microsoft Edge installed to check browser rendering and regenerate the six captures in `results/app_screenshots/`. The screenshot test starts and stops an isolated loopback server.

## Stage 6 · Report and audits

`python -m src.audit_assets` requires raw inputs. It verifies the painted class-1 pixels at source resolution and compares all resized outputs with the saved images. See the [mask audit](results/stage6/mask_check.csv). The downsampled display mask naturally contains fewer pixels.

Run `python run.py seedcheck` after Stage 4 to reproduce [seed stability](results/stage7/per_seed.csv). The command first verifies the original seed-42 votes using the saved draw. It then varies the forest seed from 200 through 209 at 32 trees and repeats those seeds at 200 trees for sensitivity only. The [image summary](results/stage7/per_image.csv) and [figure](results/stage7/seed_stability.png) exclude the reference.

`python run.py stage6` rebuilds REPORT.md and the spectral-end calculation from saved files. It requires a Git checkout and performs no training. Edit the renderer in src/report.py to change report text. The report and app must use the same headings. The study-specific interpretation must be reviewed if inputs change.

`python tests/check_report.py` works in the ZIP. It compares every numeric occurrence in context against a new rendering, checks the source hashes and independently recomputes key metrics. Paper facts and design constants are recorded in [sources.json](results/stage6/sources.json) and require human source verification. The test does not fetch references or rerun models.
