"""Balanced class-1 pixel sampling and Stage 2 spectral diagnostics."""
import csv
import json
import platform
from pathlib import Path

import numpy as np

from .load import Cube, DATA, ROOT
from .stage1 import digest, git

OUT = ROOT / "results/stage2"


def inputs(config):
    setup = json.loads((ROOT / "data/raw/manifest.json").read_text())
    hashes = {}
    ages = ROOT / "data/ages.csv"
    for path in [ages, *sorted((DATA / "data").glob("*")), *sorted((DATA / "anno").glob("*.npz"))]:
        key = path.relative_to(ROOT).as_posix()
        hashes[key] = digest(path)
        if hashes[key] != setup["sha256"][key].lower():
            raise ValueError(f"Dataset hash mismatch for {key}")
    with ages.open(newline="") as f:
        pairs = [(row, Cube(row, config)) for row in csv.DictReader(f)]
    return pairs, hashes, setup["config"]["doi"]


def check_grids(cubes, tolerance):
    external, = [c for c in cubes if c.external]
    differences = {}
    for c in cubes:
        if c.external:
            continue
        delta = abs(c.nm[5:121] - external.nm)
        differences[c.code] = float(delta.max())
        if delta.max() > tolerance:
            raise ValueError(f"{c.code} differs from distributed F(2k) grid, stop before alignment")
    reference = next(c for c in cubes if not c.external)
    mask = np.isin(np.arange(5, 121), reference.keep)
    if not np.allclose(reference.waves, external.nm[mask], rtol=0, atol=tolerance):
        raise ValueError("Unexpected retained wavelengths")
    return dict(max_difference_nm=max(differences.values()), by_image_nm=differences,
                tolerance_nm=tolerance, interpolation=False,
                f2k_indices_to_omit=np.flatnonzero(~mask).tolist(),
                wavelengths_to_omit_nm=external.nm[~mask].tolist(),
                soc710_indices=reference.keep.tolist(), soc710_nm=reference.waves.tolist())


def sample(cube, n, rng):
    selected = rng.choice(len(cube.pixel_ids), size=n, replace=False)
    y, x = (axis[selected] for axis in cube.coords)
    ids = cube.pixel_ids[selected]
    if len(np.unique(ids)) != n or not np.array_equal(ids, y * cube.raw.shape[1] + x):
        raise ValueError("Pixel identity check failed")
    return ids, cube.normalized(y, x)


def run():
    from .diagnostics import pca, panels
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((ROOT / "config.json").read_text())
    settings = cfg["stage2"]
    pairs, hashes, doi = inputs(cfg)
    cubes = [c for _, c in pairs]
    grid = check_grids(cubes, settings["grid_tolerance_nm"])
    rng = np.random.default_rng(cfg["seed"])
    n = min(settings["cap_per_image"], min(len(c.pixel_ids) for c in cubes))
    print("Pixels per image", n, "max wavelength difference (nm)", grid["max_difference_nm"])
    samples = [(row, c, *sample(c, n, rng)) for row, c in pairs]
    main = [s for s in samples if not s[1].external]
    holdout = [s for s in samples if s[1].external]
    log = dict(git_commit=git("rev-parse", "HEAD"),
               source_status=git("status", "--porcelain", "--", ".", ":(exclude)results"),
               python=platform.python_version(), config=cfg, sha256=hashes, doi=doi,
               dependencies=Path("requirements.txt").read_text().splitlines(),
               grid=grid, pixels_per_image=n, images=len(samples), main_images=len(main),
               eligible={c.code: len(c.pixel_ids) for c in cubes})
    for group, filename in [(main,"features.csv"),(holdout,"f2k.csv")]:
        waves = group[0][1].waves
        fields = [f"band_{w:.4f}_nm" for w in waves]
        with (OUT / filename).open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["image_code","scene","age_hours","pixel_id",*fields])
            for row, c, ids, spectra in group:
                prefix = [c.code,row["scene"],row["age_hours"]]
                for pid, spectrum in zip(ids, spectra):
                    writer.writerow([*prefix,pid,*spectrum.tolist()])
        log[filename] = dict(rows=n * len(group), bands=len(fields), sha256=digest(OUT / filename))
    scores, center, axes, fraction = pca(np.vstack([s[3] for s in main]))
    rows = [s[0] for s in main]
    panels(scores, rows, fraction, OUT)
    means = scores.reshape(len(main), n, 2).mean(axis=1)
    log["pca"] = dict(variance_fraction=fraction.tolist(), center=center.tolist(),
                      axes=axes.tolist(), image_means={r["code"]: v.tolist() for r,v in zip(rows,means)})
    print("Variance fractions", fraction, "centroids", log["pca"]["image_means"])
    (OUT / "manifest.json").write_text(json.dumps(log, indent=2, allow_nan=False)+"\n")

