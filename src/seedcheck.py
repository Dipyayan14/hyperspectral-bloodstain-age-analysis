"""Paired forest-seed check using the original Stage 4 LOSO draw."""
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
import numpy as np

from .estimators import fit_predict
from .models import FEATURES, LABELS, aggregate, digest, provenance, read_data, splits
from .validate import score

OUT = Path("results/stage7")
SEEDS = list(range(200, 210))
SENSITIVITY = 200


def save(name, records):
    with (OUT / name).open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def plot(rows, reference, trees):
    fig, axes = plt.subplots(1, 2, figsize=(12, 7), sharey=True)
    ink = "#17334b"
    fig.subplots_adjust(left=.16, right=.965, top=.81, bottom=.15, wspace=.09)
    fig.text(.055,.935,"Fresh votes across forest seeds",size=20,weight="bold",color=ink)
    fig.text(.055,.884,"Leave one scene out   /   Raw bands   /   Same training pixels in every fit",size=11,color=ink)
    for ax, count, title in zip(axes, trees, ["Fixed forest size", "Sensitivity only"]):
        ax.set_title(f"{count} trees    ·    {title}",loc="left",color=ink,weight="bold")
        ax.set_xlim(-.02,1.02)
        ax.set_xticks(np.arange(0,1.01,.25),["0%","25%","50%","75%","100%"])
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=7, colors=ink)
        ax.axvline(.5,color=ink,ls="--",lw=1.3)
        ax.set_ylim(len(reference)-.5,-.5)
        ax.set_yticks(range(len(reference)),[f"{i}   {r['truth']}" for i,r in reference.items()])
        for j, image in enumerate(reference):
            if j%2==0:
                ax.axhspan(j-.5,j+.5,color="#eef3f6",zorder=-1)
            points=[r for r in rows if r["trees"]==count and r["image"]==image and r["seed"] in SEEDS]
            ax.scatter([r["fresh_fraction"] for r in points], j+np.linspace(-.34,.34,len(points)),
                       c=["#007b78" if r["correct"] else "#c3451a" for r in points],
                       s=18, edgecolors="white", linewidths=.35, zorder=3)
    fig.text(.16,.043,"●  Correct",color="#007b78",weight="bold")
    fig.text(.27,.043,"●  Incorrect",color="#c3451a",weight="bold")
    fig.text(.4,.043,"Dashed line = 50%    /    Seeds 200–209, top to bottom within each image",color=ink)
    fig.savefig(OUT/"seed_stability.png",dpi=155)
    plt.close(fig)


def run():
    old = json.loads(Path("results/stage3/manifest.json").read_text())
    cfg = old["config"]
    assert cfg == json.loads(Path("config.json").read_text())["stage3"]
    assert cfg["seed"] == 42 and cfg["train_per_image"] == 256
    assert cfg["forest"] == dict(n_estimators=32,max_depth=12,min_samples_leaf=5,max_features="sqrt")
    draw = Path("results/stage3/selected_pixels.csv")
    votes = Path("results/stage4/votes.csv")
    stage4 = json.loads(votes.with_name("manifest.json").read_text())
    assert digest(draw) == old["outputs"][draw.name]
    assert digest(votes) == stage4["outputs"][votes.name]
    with votes.open() as file:
        reference = {r["image"]:r for r in csv.DictReader(file)
                     if r["protocol"]=="LOSO" and r["budget"]=="fixed"}
    x,g,s,targets,prior = read_data()
    x,y = x[:,FEATURES["raw"]],targets["C"]
    assert x.shape[1] == 113 and len(reference)==13
    selected = np.zeros(len(g),bool)
    with draw.open() as file:
        for r in csv.DictReader(file):
            code, pos = r["image_code"], int(r["stage2_index"])
            assert prior["sampled_pixel_ids"][code][pos] == int(r["pixel_id"])
            selected[np.flatnonzero(g==code)[pos]] = True
    folds = [(tr & selected,te) for protocol,_,tr,te in splits(g,s,np.ones(len(g),bool),selected)
             if protocol=="LOSO"]
    for train,test in folds:
        assert not set(s[train]) & set(s[test])
        assert set(g[train]) == set(reference)-set(g[test])
        assert all(n==256 for n in np.unique(g[train],return_counts=True)[1])
    trees = [cfg["forest"]["n_estimators"],SENSITIVITY]
    manifest = provenance(prior,dict(stage3=cfg,seeds=SEEDS,trees=trees,reference_seed=cfg["seed"],
                                     sampling_seed=cfg["seed"],task="C",features="raw",protocol="LOSO"))
    manifest["additional_inputs"] = {p.as_posix():digest(p) for p in
        [draw,votes,draw.with_name("manifest.json"),votes.with_name("manifest.json"),Path("config.json")]}

    def evaluate(job):
        count,seed = job
        settings = dict(cfg,seed=seed,forest=dict(cfg["forest"],n_estimators=count))
        label = "reference" if seed==cfg["seed"] else ("sensitivity" if count==SENSITIVITY else "stability")
        info = dict(run=label,trees=count,seed=seed)
        records,actual,predicted = [],[],[]
        for train,test in folds:
            pixels = fit_predict("RF",x[train],y[train],x[test],"C",settings)
            for image in np.unique(g[test]):
                v = pixels[g[test]==image]
                pred = aggregate("C",v)
                true = int(y[g==image][0])
                actual.append(true)
                predicted.append(pred)
                row = dict(image=image,truth=LABELS["C"][true],fresh_votes=int((v==0).sum()),
                           pixels=len(v),fresh_fraction=float(np.mean(v==0)),
                           prediction=LABELS["C"][pred],correct=int(true==pred))
                if label=="reference":
                    assert all(str(value)==reference[image][key] for key,value in row.items()),image
                records.append(dict(**info,**row))
        assert len(records)==len(reference)
        errors = "; ".join(r["image"] for r in records if not r["correct"])
        return records,dict(**info,correct=sum(r["correct"] for r in records),images=len(records),
                            balanced_accuracy=score(actual,predicted),misclassified=errors)

    original = evaluate((trees[0],cfg["seed"]))
    print("All original votes reproduced",flush=True)
    with ThreadPoolExecutor(max_workers=cfg["threads"]) as pool:
        batches = [original]+list(pool.map(evaluate,[(t,seed) for t in trees for seed in SEEDS]))
    rows = [r for records,_ in batches for r in records]
    images = []
    for count in trees:
        for image in reference:
            subset = [r for r in rows if r["trees"]==count and r["image"]==image and r["seed"] in SEEDS]
            fractions = [r["fresh_fraction"] for r in subset]
            images.append(dict(run=subset[0]["run"],trees=count,image=image,truth=subset[0]["truth"],
                               mean_fresh=mean(fractions),min_fresh=min(fractions),max_fresh=max(fractions),
                               seeds_correct=sum(r["correct"] for r in subset),seeds=len(subset)))
    OUT.mkdir(exist_ok=True)
    save("seed_check.csv",rows)
    save("per_seed.csv",[summary for _,summary in batches])
    save("per_image.csv",images)
    plot(rows,reference,trees)
    manifest["outputs"] = {name:digest(OUT/name) for name in
                           ["seed_check.csv","per_seed.csv","per_image.csv","seed_stability.png"]}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",newline="\n")
