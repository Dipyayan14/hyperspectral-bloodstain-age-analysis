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


def sample(cube, n, rng, grid):
    selected = rng.choice(len(cube.pixel_ids), size=n, replace=False)
    y, x = (axis[selected] for axis in cube.coords)
    ids = cube.pixel_ids[selected]
    if len(np.unique(ids)) != n or not np.array_equal(ids, y * cube.raw.shape[1] + x):
        raise ValueError("Pixel identity check failed")
    indices = np.delete(cube.keep, grid["f2k_indices_to_omit"]) if cube.external else cube.keep
    return ids, cube.normalized(y, x, indices=indices)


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
    samples = [(row, c, *sample(c, n, rng, grid)) for row, c in pairs]
    main = [s for s in samples if not s[1].external]
    holdout = [s for s in samples if s[1].external]
    log = dict(git_commit=git("rev-parse", "HEAD"),
               source_status=git("status", "--porcelain", "--", ".", ":(exclude)results"),
               python=platform.python_version(), config=cfg, sha256=hashes, doi=doi,
               dependencies=Path("requirements.txt").read_text().splitlines(),
               grid=grid, pixels_per_image=n, images=len(samples), main_images=len(main),
               eligible={c.code: len(c.pixel_ids) for c in cubes})
    waves = np.asarray(grid["soc710_nm"])
    indices = np.asarray(grid["soc710_indices"])
    stats = []
    log["sampled_pixel_ids"] = {c.code: ids.tolist() for _, c, ids, _ in samples}
    for group, filename in [(main,"features.csv"),(holdout,"f2k.csv")]:
        fields = [f"band_{w:.4f}_nm" for w in waves]
        with (OUT / filename).open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["image_code","scene","age_hours","pixel_id",*fields,
                             "depth_542","depth_578","red_edge_nm","red_edge_unreliable"])
            for row, c, ids, spectra in group:
                prefix = [c.code,row["scene"],row["age_hours"]]
                if not np.allclose(np.median(spectra, axis=1), 1):
                    raise ValueError("Median normalization failed")
                depths, edges, unreliable, summary = engineered(spectra, waves, indices, settings)
                stats.append(dict(image_code=c.code, **summary))
                for pid, spectrum, depth, edge, bad in zip(ids, spectra, depths, edges, unreliable):
                    writer.writerow([*prefix,pid,*spectrum.tolist(),*depth, "" if bad else edge, int(bad)])
        log[filename] = dict(rows=n * len(group), bands=len(fields), sha256=digest(OUT / filename))
    scores, center, axes, fraction = pca(np.vstack([s[3] for s in main]))
    rows = [s[0] for s in main]
    projection = (holdout[0][3] - center) @ axes
    panels(scores, rows, fraction, OUT, projection, cfg["seed"])
    means = scores.reshape(len(main), n, 2).mean(axis=1)
    log["pca"] = dict(variance_fraction=fraction.tolist(), center=center.tolist(),
                      axes=axes.tolist(), image_means={r["code"]: v.tolist() for r,v in zip(rows,means)})
    print("Variance fractions", fraction, "centroids", log["pca"]["image_means"])
    describe(log, main, holdout, means, projection, stats, waves, indices)
    (OUT / "manifest.json").write_text(json.dumps(log, indent=2, allow_nan=False)+"\n")


def engineered(x, waves, indices, settings):
    depths, summary = [], {}
    for left, target, right in settings["continua_nm"]:
        a, t, b = [int(np.argmin(abs(waves-w))) for w in (left,target,right)]
        weight = (waves[t]-waves[a])/(waves[b]-waves[a])
        continuum = (1-weight)*x[:, a] + weight*x[:, b]
        if np.any(continuum == 0):
            raise ValueError("Undefined continuum depth")
        depth = 1 - x[:, t]/continuum
        depths.append(depth)
        summary.update({f"window_{target}_bands": b-a+1, f"depth_{target}_mean": float(depth.mean())})
    low, high = settings["red_edge_nm"]
    adjacent = np.diff(indices) == 1
    valid = np.flatnonzero((waves[:-1] >= low) & (waves[1:] <= high) & adjacent)
    gaps = np.flatnonzero(~adjacent)
    # Test both endpoints against the two retained bands flanking each gap.
    touching = np.isin(valid, gaps+1) | np.isin(valid+1, gaps)
    slope = np.diff(x,axis=1)[:, valid]/np.diff(waves)[valid]
    peak = slope.argmax(axis=1)
    image_peak = int(slope.mean(axis=0).argmax())
    mid = (waves[valid]+waves[valid+1])/2
    bad = touching[peak]
    summary.update(peak_left_nm=waves[valid[image_peak]],peak_right_nm=waves[valid[image_peak]+1],
                   peak_midpoint_nm=round(float(mid[image_peak]), 5),
                   image_unreliable=bool(touching[image_peak]), gap_peak_pixels=int(bad.sum()))
    # Preserve the measured diagnostic in the summary, mask unsafe features.
    return np.column_stack(depths), mid[peak], bad | touching[image_peak], summary


def describe(log, main, holdout, means, projection, stats, waves, indices):
    from itertools import combinations
    from .diagnostics import shape_plot
    with (OUT / "image_checks.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=stats[0].keys(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(stats)
    cfg = log["config"]["stage2"]
    log["continuum_bands_nm"] = [[float(waves[np.argmin(abs(waves-w))]) for w in triple]
                                  for triple in cfg["continua_nm"]]
    ref = int(np.argmin(abs(waves-cfg["plot_reference_nm"])))
    log["visual_reference_nm"] = waves[ref]
    shape_plot(main, holdout, waves, indices, ref, OUT)
    distances = {}
    for i,j in combinations(range(len(main)),2):
        a,b = main[i][0], main[j][0]
        if a["scene"] == b["scene"] and float(a["age_hours"]) != float(b["age_hours"]):
            distances[a["code"]+" vs "+b["code"]] = float(np.linalg.norm(means[i]-means[j]))
    projected_mean = projection.mean(axis=0)
    delta = float(np.linalg.norm(projected_mean-log["pca"]["image_means"]["F(2)"]))
    typical = float(np.median(list(distances.values())))
    log["pca"].update(fit="centered SOC710 only, no variance scaling",
                      projected_f2k_mean=projected_mean.tolist(), f2k_to_f2=delta,
                      same_scene_age_distances=distances, median_distance=typical,
                      ratio=delta/typical)
    log["image_checks"] = stats
    print("PC1/PC2 centroid distance",delta,"vs median",typical,"ratio",delta/typical)
    print("Flagged images",[s["image_code"] for s in stats if s["image_unreliable"]])


