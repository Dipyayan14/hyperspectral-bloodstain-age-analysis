"""Verify Stage 3 outputs independently of model fitting."""
import csv
import json
from collections import Counter, defaultdict

import numpy as np

from .models import OUT, SOURCE, digest
from .stage3_report import read


def verify():
    manifest=json.loads((OUT/"manifest.json").read_text())
    for file,sha in manifest["outputs"].items():
        assert digest(OUT/file)==sha, file
    cfg=manifest["config"]
    ids=defaultdict(list)
    for r in read("selected_pixels"):
        ids[r["image_code"]].append(int(r["pixel_id"]))
    assert len(ids)==13 and "F(2k)" not in ids
    stage2=defaultdict(list)
    with (SOURCE/"features.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            stage2[r["image_code"]].append(int(r["pixel_id"]))
    rng=np.random.default_rng(cfg["seed"])
    for code in sorted(stage2):
        assert ids[code]==rng.choice(stage2[code],256,replace=False).tolist()
    for r in read("coverage"):
        train,test=json.loads(r["training"]),json.loads(r["scored"])
        assert "F(2k)" not in train
        if r["protocol"]!="LEAKY_INVALID":
            assert not train.keys() & test.keys()
        if r["protocol"]=="LOSO":
            assert not {k[0] for k in train}&{k[0] for k in test}
        if r["protocol"]=="camera_ii":
            assert "F(2)" not in train
        if r["features"]=="edge_exploratory":
            assert all(n>=128 for n in [*train.values(),*test.values()])
        else:
            assert set(train.values())=={256 if r["budget"]=="fixed" else 1546}
            assert all(n==(1290 if r["protocol"]=="LEAKY_INVALID" else 1546) for n in test.values())
    key=lambda r: tuple(r[k] for k in ("budget","task","features","protocol","model","shuffle_seed"))
    groups=defaultdict(list)
    for r in read("per_image"):
        if not r["protocol"].startswith("camera"):
            groups[key(r)].append(r)
    for r in read("metrics"):
        if r["level"]!="image":
            continue
        data=groups[key(r)]
        assert len(data)==len(set(v["image_code"] for v in data))==int(r["n_images"])
        if r["task"]=="A":
            err=[abs(float(v["prediction"])-float(v["truth"])) for v in data]
            assert np.isclose(np.mean(err),float(r["mae_hours"]))
        else:
            recall=defaultdict(list)
            for v in data:
                recall[v["truth"]].append(v["truth"]==v["prediction"])
            assert np.isclose(np.mean([np.mean(v) for v in recall.values()]),float(r["balanced_accuracy"]))
            assert np.sum(json.loads(r["confusion_matrix"]))==len(data)
    assert all(int(r["n"])==len(cfg["shuffle_seeds"]) for r in read("shuffle_distribution"))
    assert len(read("sensitivity"))==6
    assert Counter(r["task"] for r in read("sensitivity_selection") if r["selected"]=="True")==Counter(A=2,B=2,C=2)
    chosen={}
    for r in read("pls_components"):
        k=(r["task"],r["features"],r["protocol"],r["fold"])
        if r["budget"]=="fixed":
            chosen[k]=r["components"]
        else:
            assert r["components"]==chosen[k]
    print("Verified hashes, training IDs, split integrity, counts, pooled image metrics, shuffle replicates and frozen PLS counts.")


if __name__=="__main__":
    verify()
