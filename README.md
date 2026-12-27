# HSI Bloodstain Age Estimator

Research prototype. Source data from [HyperBlood](https://doi.org/10.5281/zenodo.3984905) by M. Romaszewski, P. Głomb, M. Cholewa and A. Sochan, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Approximate ages supplied from Table 1.

Windows PowerShell commands for a fresh checkout with Python 3.12, Git, PowerShell 7 and curl installed

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py setup
python run.py stage1
```

In the existing project environment use `.\.venv\Scripts\python.exe run.py stage1` directly. Setup downloads or verifies the archive and re-extracts the raw files. Stage 1 verifies hashes against the local setup manifest. Run from a committed checkout to record the source revision. Results are regenerated in results/stage1. The executed notebook reads spectra.json and renders both plots. Original pixel IDs use zero-based row times original width plus column. F(2k) remains separate on the wavelength grid distributed by the authors.

## Stage 2

Run `python run.py stage2` after setup. The manifest in results/stage2 records the grid comparison, original pixel IDs in table order, configuration, file hashes, source revision and PCA fit. The main table is features.csv. Keep f2k.csv separate for the cross-instrument test. Both tables select matching wavelengths before median normalization. Stage 1 continues to use the complete distributed F(2k) grid.

Use only columns starting with `band_` for the default feature set. The alternatives are depth_542, depth_578 and red_edge_nm. A blank red-edge value indicates a flagged slope. Exclude the quality flag and metadata from predictors. Fit any missing-value handling on training folds only. See REPORT.md for interpretation.

## Stages 3 and 4

Run `python run.py stage3` to reproduce the [frozen evaluation design](STAGE3.md). Run `python run.py stage4` for the [closing analyses](results/stage4/results.md). Stage 4 uses the verified Stage 3 tables, recomputes binary forest votes and performs the training-image permutation test. To regenerate only the tables and plots from saved votes and permutations, run `python -m src.closing`.

## Stage 5 · Streamlit viewer

From the project root in PowerShell, use the project environment with the updated dependencies. A fresh Windows Python 3.12 environment can use the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app/streamlit_app.py
```

With the existing project environment, run `.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py`. Open [the local app](http://127.0.0.1:8501) or the URL printed by Streamlit. Stop the server with Ctrl+C.

The committed viewer runs without raw cubes, training code or a fitted model. Keep these files together with their original relative paths when copying the viewer.

- `app/`, `.streamlit/config.toml`, `REPORT.md` and `requirements.txt`
- `results/app_assets/`
- `results/stage3/distances.csv`
- `results/stage4/` files `binary_images.csv`, `camera.csv`, `protocols.png`, `permutation.png` and `age_scatter.png`

Only asset regeneration needs the original dataset. After setup and Stage 1, use `python run.py assets`. This verifies input hashes and Stage 1 means, builds contrast-stretched previews and class-1 overlays, and saves population standard deviations over all eligible median-normalized pixels. The display-only toggle divides both mean and standard deviation by that image’s mean at the retained band nearest 800 nm. No training or evaluation is triggered.

Run `python tests/smoke_app.py` to check all pages and controls in a temporary copy containing only the runtime files. Run `python tests/screenshots.py` with Microsoft Edge installed to check browser rendering and regenerate the five captures in `results/app_screenshots/`. The screenshot test starts and stops an isolated loopback server.
