"""Stage 3. Pre-registered baseline experiments on Stage 2 data."""
import csv
import json
import platform
from pathlib import Path

import numpy as np

from .stage1 import digest, git

SOURCE = Path("results/stage2")
OUT = Path("results/stage3")
FEATURES = {"raw": slice(0,113), "depths": slice(113,115),
            "raw_depths": slice(0,115), "edge_exploratory": slice(115,116)}
LABELS = {"A": [], "B": ["1-6h","2d","7d","21d"], "C": ["fresh","aged"],
          "scene": list("ABCDEF")}


def read_data():
    prior = json.loads((SOURCE / "manifest.json").read_text())
    matrix, codes, scenes, ages = [], [], [], []
    for name in ("features.csv","f2k.csv"):
        path = SOURCE / name
        if digest(path) != prior[name]["sha256"]:
            raise ValueError(f"Incorrect table hash for {name}")
        with path.open(newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            assert header[4:117] == [f"band_{w:.4f}_nm" for w in prior["grid"]["soc710_nm"]]
            assert header[117:] == ["depth_542","depth_578","red_edge_nm","red_edge_unreliable"]
            for row in reader:
                code, scene, age = row[:3]
                assert (code == "F(2k)") == (name == "f2k.csv")
                assert (row[-2] == "") == (row[-1] == "1")
                codes.append(code)
                scenes.append(scene)
                ages.append(float(age))
                matrix.append(row[4:-2] + [row[-2] or "nan"])
    x = np.asarray(matrix, float)
    groups, scene, age = np.array(codes), np.array(scenes), np.array(ages)
    assert ((age < 6) | np.isin(age,[48,168,504])).all()
    targets = {"A": age, "B": np.searchsorted([6,48,168],age),
               "C": (age >= 48).astype(int), "scene": np.searchsorted(LABELS["scene"],scene)}
    return x, groups, scene, targets, prior


def distances(x, groups):
    means = {g: x[groups==g,:113].mean(axis=0) for g in np.unique(groups)}
    return [{"first": a, "second": b, "euclidean_113": float(np.linalg.norm(means[a]-means[b]))}
            for a,b in [("F(2k)","F(2)"),("F(7)","F(21)"),("F(2)","F(7)")]]


def write(name, rows):
    with (OUT / (name+".csv")).open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def splits(groups, scene, eligible, seed, test_fraction):
    main = eligible & (groups != "F(2k)")
    external = eligible & (groups == "F(2k)")
    for name, labels in [("LOSO",scene), ("LOIO",groups)]:
        for label in np.unique(labels[main]):
            yield name, str(label), main & (labels!=label), main & (labels==label)
    rng = np.random.default_rng(seed)
    test = np.zeros(len(groups),bool)
    for image in np.unique(groups[main]):
        idx = np.flatnonzero(main & (groups==image))
        test[rng.choice(idx,round(test_fraction*len(idx)),replace=False)] = True
    yield "LEAKY_INVALID", "pixel", main & ~test, test
    yield "camera_i", "all_SOC710", main, external
    yield "camera_ii", "without_F(2)", main & (groups!="F(2)"), external | (main & (groups=="F(2)"))


def confusion(y, pred, task):
    n = len(LABELS[task])
    return np.bincount(n*y.astype(int)+pred.astype(int),minlength=n*n).reshape(n,n)


def balanced(cm):
    counts = cm.sum(axis=-1)
    valid = counts > 0
    return (np.diagonal(cm,axis1=-2,axis2=-1)/np.maximum(counts,1)).sum(axis=-1)/valid.sum(axis=-1)


def metrics(y, pred, task):
    if task == "A":
        error = np.abs(y-pred)
        return dict(mae_hours=error.mean(), rmse_hours=np.sqrt(np.mean(error**2)),
                    median_absolute_error= np.median(error))
    cm = confusion(y,pred,task)
    return dict(balanced_accuracy=balanced(cm), confusion_matrix=json.dumps(cm.tolist()),
                labels=json.dumps(LABELS[task]))


def intervals(task, image_groups, truth, predictions, cfg):
    """Each draw selects entire held-out images including all their scored pixels."""
    rng = np.random.default_rng(cfg["seed"])
    unique, first = np.unique(image_groups,return_index=True)
    n, reps = len(unique), cfg["bootstrap_reps"]
    if n < 2:
        return {}
    if task == "A":
        draws = rng.integers(n,size=(reps,n))
        sizes = np.array([(image_groups==g).sum() for g in unique])
        errors = [truth[image_groups==g]-predictions[image_groups==g] for g in unique]
        absolute = np.array([abs(e).sum() for e in errors])
        squared = np.array([(e**2).sum() for e in errors])
        totals = sizes[draws].sum(axis=1)
        stats = {"mae":absolute[draws].sum(axis=1)/totals,
                 "rmse":np.sqrt(squared[draws].sum(axis=1)/totals)}
    else:
        classes = truth[first]
        selections = [np.flatnonzero(classes==k) for k in np.unique(classes)]
        draws = np.hstack([rng.choice(ix,size=(reps,len(ix))) for ix in selections])
        matrices = np.array([confusion(truth[image_groups==g],predictions[image_groups==g],task)
                             for g in unique])
        stats = {"balanced_accuracy": balanced(matrices[draws].sum(axis=1))}
    return {key+"_"+suffix: float(np.quantile(values,q)) for key,values in stats.items()
            for suffix,q in [("lo",.025),("hi",.975)]}


def summarize(predictions, cfg):
    """Pool out-of-fold predictions. Camera tests remain per-image comparisons."""
    from collections import defaultdict
    grouped = defaultdict(list)
    folds, images, summary = [], [], []
    for key, image, truth, pred, value in predictions:
        task = key["task"]
        actual = truth[0]
        label = lambda v: float(v) if task=="A" else LABELS[task][int(v)]
        images.append(dict(**key,image_code=image,truth=label(actual),prediction=label(value),
                           n_pixels=len(pred),absolute_error_hours=abs(value-actual) if task=="A" else "",
                           correct=int(value==actual) if task!="A" else ""))
        group = tuple((k,v) for k,v in key.items() if k!="fold")
        grouped[group].append((key["fold"],image,truth,pred,value))
    for group, records in grouped.items():
        key = dict(group)
        task = key["task"]
        for level in ("image","pixel"):
            if level == "image":
                truth = np.array([r[2][0] for r in records])
                pred = np.array([r[4] for r in records])
                ids = np.array([r[1] for r in records])
                fold_ids = np.array([r[0] for r in records])
            else:
                truth = np.concatenate([r[2] for r in records])
                pred = np.concatenate([r[3] for r in records])
                counts = [len(r[2]) for r in records]
                ids = np.repeat([r[1] for r in records],counts)
                fold_ids = np.repeat([r[0] for r in records],counts)
            errors = []
            for fold in np.unique(fold_ids):
                mask = fold_ids==fold
                result = metrics(truth[mask],pred[mask],task)
                folds.append(dict(**key,fold=fold,level=level,n=mask.sum(),**result))
                if task=="A":
                    errors.append(result["mae_hours"])
            if key["protocol"].startswith("camera"):
                continue
            result = metrics(truth,pred,task)
            result.update(intervals(task,ids,truth,pred,cfg))
            if errors:
                result["median_fold_mae"] = np.median(errors)
            summary.append(dict(**key,level=level,n_images=len(records),n=len(pred),
                                folds=len(np.unique(fold_ids)),**result))
    write("per_image",images)
    write("per_fold",folds)
    write("metrics",summary)
    write("camera", [r for r in images if r["protocol"].startswith("camera")])
    return summary


def provenance(prior,cfg):
    return dict(git_commit=git("rev-parse","HEAD"),
                source_status=git("status","--porcelain","--",".",":(exclude)results"),
                dataset_sha256=prior["sha256"],stage2_commit=prior["git_commit"],
                inputs={file:digest(SOURCE/file) for file in ["features.csv","f2k.csv","manifest.json"]},
                python=platform.python_version(), requirements=Path("requirements.txt").read_text().splitlines(),
                config=cfg, stage2_config=prior["config"], doi=prior["doi"])


def audit():
    OUT.mkdir(parents=True,exist_ok=True)
    x,g,s,y,prior=read_data()
    write("distances",distances(x,g))
    cfg = {"distance":"Euclidean distance between sampled image mean spectra on 113 median-normalized bands"}
    (OUT / "distance_manifest.json").write_text(json.dumps(provenance(prior,cfg),indent=2)+"\n")




