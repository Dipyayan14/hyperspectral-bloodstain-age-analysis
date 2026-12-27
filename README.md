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
