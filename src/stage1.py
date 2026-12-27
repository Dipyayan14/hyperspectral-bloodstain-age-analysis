"""Compute Stage 1 spectra and a self-contained provenance record."""
import csv
import hashlib
import json
import platform
import subprocess
from pathlib import Path

import numpy as np

from .load import Cube, DATA, ROOT

OUT = ROOT / "results/stage1"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(Path("config.json").read_text())
    np.random.seed(cfg["seed"])
    setup = json.loads(Path("data/raw/manifest.json").read_text())
    inspection = {r["code"]: r for r in setup["inventory"]}
    hashes = {}
    paths = [Path("data/ages.csv"), *sorted((DATA / "data").glob("*")),
             *sorted((DATA / "anno").glob("*.npz"))]
    for path in paths:
        key = path.resolve().relative_to(ROOT).as_posix()
        hashes[key] = digest(path)
        if hashes[key] != setup["sha256"][key].lower():
            raise ValueError(f"Changed input {key}. Verify dataset and rerun setup.")
    results = []
    reference = None
    with open("data/ages.csv", newline="") as f:
        for row in csv.DictReader(f):
            c = Cube(row, cfg)
            expected = inspection[c.code]
            if c.before != expected["blood"] or c.removed != (expected["blood_on_damaged_row"] or 0):
                raise ValueError(f"Mismatch with setup inspection for {c.code}")
            if c.external:
                external = c.waves
            elif reference is None:
                reference = c.nm
                kept = c.keep
            elif not np.array_equal(reference, c.nm):
                raise ValueError(f"SOC710 wavelength mismatch for {c.code}")
            mean = c.mean_blood()
            markers = [int(c.keep[np.argmin(abs(c.waves - t))]) for t in cfg["markers_nm"]]
            result = dict(code=c.code, external=c.external, filename=row["filename"],
                          excluded_row=c.exclude, blood_before=c.before, removed=c.removed,
                          used=len(c.pixel_ids), bands_in=len(c.nm), bands_out=len(mean),
                          dropped=[dict(index=int(i), nm=c.nm[i]) for i in c.drop],
                          markers=[dict(index=i, nm=c.nm[i]) for i in markers],
                          indices=c.keep.tolist(), nm=c.waves.tolist(), mean=mean.tolist())
            results.append(result)
            print(c.code, "removed", c.removed, "used", len(c.pixel_ids), "bands", len(mean))
    lo, hi = max(external.min(), reference[kept].min()), min(external.max(), reference[kept].max())
    outside = [dict(index=int(i), nm=reference[i]) for i in kept if not lo <= reference[i] <= hi]
    print(f"Overlap {lo:.4f} to {hi:.4f} nm. Kept SOC710 bands outside range: {outside}")
    print("Total removed", sum(r["removed"] for r in results), "used", sum(r["used"] for r in results))
    print("SOC710 dropped", [(d["index"], float(d["nm"])) for d in next(r for r in results if not r["external"])["dropped"]])
    log = dict(git_commit=git("rev-parse", "HEAD"),
               source_status=git("status", "--porcelain", "--", ".", ":(exclude)results"),
               python=platform.python_version(), config=cfg, sha256=hashes,
               dependencies=Path("requirements.txt").read_text().splitlines(),
               doi=setup["config"]["doi"], overlap_nm=[lo, hi], outside=outside, images=results)
    (OUT / "spectra.json").write_text(json.dumps(log, indent=2, allow_nan=False) + "\n")
    with (OUT / "bands.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["code", "original_index", "nm", "status", "mean_normalized_blood"])
        for r in results:
            rows = [(i, w, "kept", v) for i, w, v in zip(r["indices"], r["nm"], r["mean"])]
            rows.extend((d["index"], d["nm"], "dropped", "") for d in r["dropped"])
            for entry in sorted(rows):
                writer.writerow([r["code"], *entry])

    import nbformat
    from nbclient import NotebookClient
    nb = nbformat.read("notebooks/spectra.ipynb", as_version=4)
    NotebookClient(nb, timeout=120, kernel_name="python3").execute(cwd=str(ROOT))
    nbformat.write(nb, OUT / "spectra.ipynb")
