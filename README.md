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
