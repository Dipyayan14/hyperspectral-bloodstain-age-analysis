"""Independent source-resolution overlay check. No model or feature fitting."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .stage1 import digest, git
from .load import Cube, DATA, ROOT

OUT=ROOT/"results/stage6"
ASSETS=ROOT/"results/app_assets"


def check():
    OUT.mkdir(exist_ok=True)
    config=json.loads(Path("config.json").read_text())
    params=config["app_assets"]
    old=json.loads((ASSETS/"manifest.json").read_text())
    spectra=json.loads((ASSETS/"spectra.json").read_text())
    records=[]
    with open("data/ages.csv", newline="") as f:
        for row in csv.DictReader(f):
            c=Cube(row,config)
            code=c.code
            a=spectra[code]
            stem=a["stem"]
            for file in (DATA/"anno"/(stem+".npz"),DATA/"data"/(stem+".hdr"),DATA/"data"/(stem+".float")):
                assert digest(file)==old["sha256"][file.relative_to(ROOT).as_posix()]
            with np.load(DATA/"anno"/(stem+".npz")) as file:
                labels=file["gt"]
            if not c.external:
                labels=np.delete(labels,config["soc710"]["exclude_row"],axis=0)
            mask=labels==config["blood_class"]
            assert np.array_equal(mask,c.labels==1)
            rgb=[int(np.argmin(abs(c.nm-w))) for w in a["rgb_nm"]]
            data=c.raw[:,:,rgb][c.rows].astype(float)
            lo,hi=np.percentile(data,params["percentiles"],axis=(0,1))
            base=np.clip((data-lo)/(hi-lo),0,1)**(1/params["gamma"])
            overlay=np.where(mask[...,None],base*.36+.64*np.array([0,.95,.81]),base)
            painted=(overlay!=base).any(axis=2)
            assert np.array_equal(painted,mask)
            for name,array in [("mask",mask),("overlay",overlay),("rgb",base)]:
                pic=Image.fromarray(np.rint(array*255).astype("uint8"))
                pic.thumbnail((params["max_side"],)*2,Image.Resampling.NEAREST if name=="mask" else Image.Resampling.LANCZOS)
                with Image.open(ASSETS/f"{stem}_{name}.png") as saved:
                    assert np.array_equal(np.asarray(pic),np.asarray(saved)),code
                    if name=="mask":
                        reduced=np.count_nonzero(np.asarray(saved))
            assert int(painted.sum())==a["pixels"]==int(mask.sum())
            record=dict(code=code,blood=a["pixels"],overlay_source=int(painted.sum()),thumbnail_mask=reduced,
                        overlay_matches_saved=True)
            print(record,flush=True)
            records.append(record)
    assert len(records)==len(spectra)
    with (OUT/"mask_check.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=records[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    (OUT/"mask_manifest.json").write_text(json.dumps(dict(config=config,git_commit=git("rev-parse","HEAD"),
        dataset_sha256=old["sha256"],asset_hashes=old["outputs"],check_sha256=digest(OUT/"mask_check.csv")),indent=2)+"\n")


if __name__=="__main__":
    check()
