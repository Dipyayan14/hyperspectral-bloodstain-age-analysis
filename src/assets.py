"""Build portable previews and spectral summaries without fitting any models."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .load import Cube, DATA
from .stage1 import digest, git

OUT = Path("results/app_assets")


def run():
    OUT.mkdir(exist_ok=True, parents=True)
    cfg = json.loads(Path("config.json").read_text())
    opts = cfg["app_assets"]
    stage1 = Path("results/stage1/spectra.json")
    previous = json.loads(stage1.read_text())
    reference = {r["code"]: r for r in previous["images"]}
    hashes = {"data/ages.csv": digest(Path("data/ages.csv"))}
    with open("data/ages.csv", newline="") as f:
        images = list(csv.DictReader(f))
    info = {}
    for row in images:
        header = DATA / "data" / row["filename"]
        for path in (header, header.with_suffix(".float"), DATA / "anno" / (header.stem+".npz")):
            name = path.relative_to(Path.cwd()).as_posix()
            hashes[name] = digest(path)
            if hashes[name] != previous["sha256"][name]:
                raise ValueError(f"Input hash changed for {name}")
        cube = Cube(row, cfg)
        rgb = [int(np.argmin(abs(cube.nm-w))) for w in opts["rgb_nm"]]
        planes = cube.raw[:,:,rgb][cube.rows].astype(float)
        lo, hi = np.percentile(planes, opts["percentiles"], axis=(0,1))
        if not (hi>lo).all():
            raise ValueError("Invalid preview contrast range")
        preview = np.clip((planes-lo)/(hi-lo),0,1)**(1/opts["gamma"])
        mask = cube.labels == cfg["blood_class"]
        overlay = preview.copy()
        overlay[mask] = .36*preview[mask]+.64*np.array([0,.95,.81])
        stem = header.stem
        for suffix, pixels in [("rgb",preview),("overlay",overlay),("mask",mask)]:
            image = Image.fromarray(np.rint(pixels*255).astype("uint8"))
            image.thumbnail((opts["max_side"],)*2,Image.Resampling.NEAREST if suffix=="mask" else Image.Resampling.LANCZOS)
            image.save(OUT / f"{stem}_{suffix}.png")
        y,x = cube.coords
        sums = np.zeros(len(cube.keep))
        squares = sums.copy()
        for start in range(0,len(y),2048):
            sl = slice(start,start+2048)
            values = cube.normalized(y[sl],x[sl])
            sums += values.sum(axis=0)
            squares += (values**2).sum(axis=0)
        mean = sums/len(y)
        std = np.sqrt(np.maximum(squares/len(y)-mean**2,0))
        ref = reference[cube.code]
        if len(y)!=ref["used"] or not np.allclose(mean,ref["mean"],atol=1e-10,rtol=0):
            raise ValueError(f"Stage 1 mismatch for {cube.code}")
        info[cube.code] = dict(stem=stem,external=cube.external,pixels=len(y),
                               indices=cube.keep.tolist(),nm=cube.waves.tolist(),mean=mean.tolist(),
                               std=std.tolist(),rgb_nm=cube.nm[rgb].tolist(),excluded_row=cube.exclude)
        print(cube.code,len(y),len(mean),"Stage 1 match",flush=True)
    if hashes != previous["sha256"]:
        raise ValueError("Stage 1 inputs changed")
    (OUT/"spectra.json").write_text(json.dumps(info,allow_nan=False)+"\n")
    manifest = dict(config=cfg,git_commit=git("rev-parse","HEAD"),requirements=Path("requirements.txt").read_text().splitlines(),
                    source_status=git("status","--porcelain","--",".",":(exclude)results"),
                    sha256=hashes,stage1=digest(stage1),std="population SD over median-normalized class 1 pixels",
                    outputs={p.name:digest(p) for p in OUT.iterdir() if p.name!="manifest.json"})
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
