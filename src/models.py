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


def splits(groups, scene, eligible, selected):
    main = eligible & (groups != "F(2k)")
    external = eligible & (groups == "F(2k)")
    for name, labels in [("LOSO",scene), ("LOIO",groups)]:
        for label in np.unique(labels[main]):
            yield name, str(label), main & (labels!=label), main & (labels==label)
    yield "LEAKY_INVALID", "pixel", main & selected, main & ~selected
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


def intervals(task, image_groups, truth, predictions, cfg, cluster=False):
    """Each draw selects entire held-out images including all their scored pixels."""
    rng = np.random.default_rng(cfg["seed"])
    if cluster:
        image_groups = np.array([g[0] for g in image_groups])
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
        selections = [np.arange(n)] if cluster else [np.flatnonzero(classes==k) for k in np.unique(classes)]
        draws = np.hstack([rng.choice(ix,size=(reps,len(ix))) for ix in selections])
        matrices = np.array([confusion(truth[image_groups==g],predictions[image_groups==g],task)
                             for g in unique])
        stats = {"balanced_accuracy": balanced(matrices[draws].sum(axis=1))}
    return {("scene_" if cluster else "")+key+"_"+suffix: float(np.quantile(values,q)) for key,values in stats.items()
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
            if level=="image" and key["model"]!="shuffled_RF":
                for cluster in (False,True):
                    result.update(intervals(task,ids,truth,pred,cfg,cluster))
            if errors:
                result["median_fold_mae"] = np.median(errors)
            summary.append(dict(**key,level=level,n_images=len(records),n=len(pred),
                                folds=len(np.unique(fold_ids)),**result))
    return images,folds,summary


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


def aggregate(task, values):
    if task == "A":
        return float(np.median(values))
    if task == "scene":
        return int(np.argmax(np.bincount(values)))
    return int(np.quantile(values,.5,method="lower"))


def choose_pls(x,y,g,task,cfg):
    from sklearn.model_selection import GroupKFold
    from .estimators import fit_predict
    options = [k for k in cfg["pls_components"] if k<=x.shape[1]]
    if len(options)==1:
        return options[0], {}
    scores = {k:[] for k in options}
    for tr,va in GroupKFold(n_splits=min(4,len(np.unique(g)))).split(x,y,g):
        assert not set(g[tr]) & set(g[va])
        if task!="A":
            va=va[np.isin(y[va],np.unique(y[tr]))]
            if not len(va) or len(np.unique(y[tr]))<2:
                continue
        for k in options:
            p=fit_predict("PLS",x[tr],y[tr],x[va],task,cfg,k)
            for code in np.unique(g[va]):
                mask=g[va]==code
                scores[k].append((y[va][mask][0],aggregate(task,p[mask])))
    loss={}
    for k,pairs in scores.items():
        if not pairs:
            raise ValueError("No eligible inner images")
        true,pred=np.array(pairs).T
        loss[k]=float(np.mean(abs(true-pred)) if task=="A" else 1-balanced(confusion(true,pred,task)))
    return min(loss,key=loss.get),loss


def evaluate(job):
    from .estimators import fit_predict
    base,x,y,g,tr,te,cfg,only,frozen=job
    task=base["task"]
    tx,ty,tg=x[tr],y[tr],g[tr]
    vx,vy,vg=x[te],y[te],g[te]
    names,first,inv=np.unique(tg,return_index=True,return_inverse=True)
    assert "F(2k)" not in names and not np.any(tr & te)
    if base["protocol"]!="LEAKY_INVALID":
        assert not set(names)&set(vg)
    outputs=[]
    tests=[(str(code),vg==code) for code in np.unique(vg)]
    def record(model,p,seed=""):
        for code,mask in tests:
            outputs.append((dict(**base,model=model,shuffle_seed=seed),code,vy[mask],p[mask],aggregate(task,p[mask])))
    tuning=None
    if not only:
        if task=="A":
            record("geometric_mean",np.full(len(vy),np.exp(np.mean(np.log(ty[first])))))
            record("median_hours",np.full(len(vy),np.median(ty[first])))
        else:
            record("majority",np.full(len(vy),np.bincount(ty[first]).argmax()))
    models=only or (["RF"] if task=="scene" else ["PLS","RBF","RF"])
    for model in models:
        k=None
        if model=="PLS":
            k,loss=(frozen,{}) if frozen else choose_pls(tx,ty,tg,task,cfg)
            tuning=dict(**base,components=k,inner_loss=json.dumps(loss))
        record(model,fit_predict(model,tx,ty,vx,task,cfg,k))
    if not only and task!="scene" and not base["protocol"].startswith("camera"):
        for seed in cfg["shuffle_seeds"]:
            perm=np.random.default_rng(seed).permutation(ty[first])
            record("shuffled_RF",fit_predict("RF",tx,perm[inv],vx,task,cfg),seed)
    return outputs,tuning


def prepare_jobs(data,cfg,selected,features,task,skips,coverage,sensitivity=None):
    x,g,s,ys,_=data
    values=x[:,FEATURES[features]]
    valid=np.all(np.isfinite(values),axis=1)
    y=ys[task]
    jobs=[]
    for protocol,fold,train,test in splits(g,s,np.ones(len(g),bool),selected):
        if task=="scene" and protocol not in ("LOIO","LEAKY_INVALID"):
            continue
        if sensitivity and protocol == "LEAKY_INVALID":
            continue
        base=dict(budget="all" if sensitivity else "fixed",task=task,features=features,
                  protocol=protocol,fold=fold)
        tr=train & valid
        if not sensitivity:
            tr &= selected
        te=test & valid
        minimum=cfg["edge_minimum"] if features=="edge_exploratory" else 1
        for code in np.unique(g[train]):
            mask=g==code
            if (tr&mask).sum()<minimum:
                tr[mask]=False
        for code in np.unique(g[test]):
            mask=g==code
            reason=""
            if (te&mask).sum()<minimum:
                reason="below valid pixel minimum"
            elif task!="A" and y[mask][0] not in y[tr]:
                reason="unseen training class "+LABELS[task][int(y[mask][0])]
            if reason:
                skips.append(dict(**base,image_code=code,reason=reason))
                te[mask]=False
        def counts(mask):
            labels,n=np.unique(g[mask],return_counts=True)
            return {str(k):int(v) for k,v in zip(labels,n)}
        a,b=counts(tr),counts(te)
        coverage.append(dict(**base,train_images=len(a),train_pixels=int(tr.sum()),
                             test_images=len(b),test_pixels=int(te.sum()),
                             training=json.dumps(a),scored=json.dumps(b)))
        if not te.any():
            continue
        only,frozen=None,None
        if sensitivity:
            only,locked=sensitivity
            frozen=locked.get((task,features,protocol,fold))
        jobs.append((base,values,y,g,tr,te,cfg,only,frozen))
    return jobs


def compare(summary):
    from collections import defaultdict
    gaps,distributions=[],[]
    values=defaultdict(dict)
    permutations=defaultdict(list)
    for r in summary:
        if r["level"]!="image" or r["task"]=="scene":
            continue
        key=(r["budget"],r["task"],r["features"],r["model"])
        score=r["mae_hours" if r["task"]=="A" else "balanced_accuracy"]
        if r["model"]=="shuffled_RF":
            permutations[key+(r["protocol"],)].append(score)
        else:
            values[key][r["protocol"]]=score
    for (budget,task,features,model),v in values.items():
        gaps.append(dict(budget=budget,task=task,features=features,model=model,LOIO=v["LOIO"],
                         LOSO=v["LOSO"],deterioration=(v["LOSO"]-v["LOIO"])*(1 if task=="A" else -1)))
    for (budget,task,features,model,protocol),v in permutations.items():
        distributions.append(dict(task=task,features=features,protocol=protocol,n=len(v),
                                  mean=np.mean(v),sd=np.std(v,ddof=1),minimum=min(v),q05=np.quantile(v,.05),
                                  median=np.median(v),q95=np.quantile(v,.95),maximum=max(v)))
    write("scene_gaps",gaps)
    write("shuffle_distribution",distributions)
    return gaps


def execute(jobs, cfg, outputs):
    from concurrent.futures import ThreadPoolExecutor
    images,folds,summary,tuning=outputs
    predictions=[]
    # A single-image scene yields exactly the same training and test masks in
    # both protocols. Reuse the deterministic fit only within this feature/task.
    unique={}
    for job in jobs:
        key=(job[4].tobytes(),job[5].tobytes(),job[-1])
        unique.setdefault(key,[]).append(job)
    with ThreadPoolExecutor(max_workers=cfg["threads"]) as pool:
        results=pool.map(evaluate,[batch[0] for batch in unique.values()])
        for batch,(records,tuned) in zip(unique.values(),results):
            for job in batch:
                for key,image,truth,pred,value in records:
                    predictions.append((key | job[0],image,truth,pred,value))
                if tuned:
                    tuning.append(tuned | job[0])
    im,fo,su=summarize(predictions,cfg)
    images.extend(im)
    folds.extend(fo)
    summary.extend(su)


def save(outputs,skips,coverage):
    images,folds,summary,tuning=outputs
    for name,rows in [("per_image",images),("per_fold",folds),("metrics",summary),
                      ("camera",[r for r in images if r["protocol"].startswith("camera")]),
                      ("pls_components",tuning),("skipped",skips),("coverage",coverage)]:
        if rows:
            write(name,rows)


def sensitivity_plan(summary,cfg):
    plan=[]
    for task in "ABC":
        candidates=[r for r in summary if r["level"]=="image" and r["protocol"]=="LOIO"
                    and r["task"]==task and r["model"] in ("PLS","RF","RBF")
                    and r["features"] in cfg["sensitivity_features"] and r["budget"]=="fixed"]
        candidates.sort(key=lambda r: (r["mae_hours"] if task=="A" else -r["balanced_accuracy"],
                                       ["PLS","RBF","RF"].index(r["model"])))
        plan.extend(dict(**r,rank=i,selected=i<=2) for i,r in enumerate(candidates,1))
    return plan


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    cfg=json.loads(Path("config.json").read_text())["stage3"]
    data=read_data()
    x,g,s,ys,prior=data
    selected=np.zeros(len(g),bool)
    rng=np.random.default_rng(cfg["seed"])
    ids=[]
    for image in sorted(set(g)-{"F(2k)"}):
        loc=np.flatnonzero(g==image)
        draw=rng.choice(len(loc),cfg["train_per_image"],replace=False)
        selected[loc[draw]]=True
        for pos in draw:
            ids.append(dict(image_code=image,stage2_index=pos,pixel_id=prior["sampled_pixel_ids"][image][pos]))
    write("selected_pixels",ids)
    edge=[]
    for image in np.unique(g):
        mask=g==image
        valid=np.isfinite(x[:,-1])
        n=int((mask & valid).sum())
        train=int((mask & selected & valid).sum())
        edge.append(dict(image_code=image,total=int(mask.sum()),valid_held_out=n,
                         masking_rate=1-n/mask.sum(),valid_train=train if image!="F(2k)" else "",
                         draw_mask_rate=1-train/cfg["train_per_image"] if image!="F(2k)" else "",
                         dropped=n<cfg["edge_minimum"]))
    write("edge_coverage",edge)
    write("distances",distances(x,g))
    manifest=provenance(prior,cfg)
    manifest["warning"]="Intervals from 13 images or fewer are wide and unstable. LEAKY_INVALID is invalid. Scene is a dominance check only."
    print(manifest["warning"],flush=True)
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    outputs=([],[],[],[])
    skips,coverage=[],[]
    for task in LABELS:
        for features in (["raw"] if task=="scene" else FEATURES):
            jobs=prepare_jobs(data,cfg,selected,features,task,skips,coverage)
            execute(jobs,cfg,outputs)
            print("Finished",task,features,len(jobs),"folds",flush=True)
        save(outputs,skips,coverage)
    images,folds,summary,tuning=outputs
    plan=sensitivity_plan(summary,cfg)
    write("sensitivity_selection",plan)
    locked={(r["task"],r["features"],r["protocol"],r["fold"]):r["components"] for r in tuning}
    for r in plan:
        if not r["selected"]:
            continue
        task,features,model=r["task"],r["features"],r["model"]
        print("All-pixel sensitivity",task,features,model,flush=True)
        jobs=prepare_jobs(data,cfg,selected,features,task,skips,coverage,([model],locked))
        execute(jobs,cfg,outputs)
        save(outputs,skips,coverage)
    save(outputs,skips,coverage)
    gaps=compare(summary)
    changes=[]
    for r in gaps:
        if r["budget"]=="all":
            fixed=next(v for v in gaps if v["budget"]=="fixed" and all(r[k]==v[k] for k in ("task","features","model")))
            changes.append(dict(**r,fixed_LOIO=fixed["LOIO"],fixed_LOSO=fixed["LOSO"]))
    write("sensitivity",changes)
    manifest["outputs"]={p.name:digest(p) for p in OUT.glob("*.csv")}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
