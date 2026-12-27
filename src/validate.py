"""Stage 4 closing analyses using frozen Stage 3 decisions."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path

import numpy as np

from .models import (OUT as PRIOR, read_data, provenance, digest, splits,
                     aggregate, balanced, confusion)
from .estimators import fit_predict
from .stage3_report import read

OUT=Path("results/stage4")
PROTOCOLS=["LEAKY_INVALID","LOIO","LOSO"]
FAMILIES=["PLS","RBF","RF"]


def save(name,rows):
    with (OUT/(name+".csv")).open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def score(actual,pred):
    return float(balanced(confusion(np.array(actual),np.array(pred),"C")))


def permute(folds,cfg,settings):
    """Monte Carlo null, independently reassign whole-image labels inside each fold."""
    reps=settings["replicates"]
    def simulate(item):
        index,(x,y,g,test,codes)=item
        names,first,inverse=np.unique(g,return_index=True,return_inverse=True)
        labels=y[first]
        assert np.array_equal(y,labels[inverse])
        masks=[codes==c for c in np.unique(codes)]
        cache={}
        results=[]
        for i in range(reps):
            rng=np.random.default_rng([settings["seed"],i,index])
            shuffled=rng.permutation(labels)
            key=tuple(shuffled)
            if key not in cache:
                pixels=fit_predict("RF",x,shuffled[inverse],test,"C",cfg)
                cache[key]=[aggregate("C",pixels[m]) for m in masks]
            results.append(cache[key])
        print("Completed LOSO permutations",np.unique(codes),len(cache),"unique assignments",flush=True)
        return np.array(results)
    with ThreadPoolExecutor(max_workers=cfg["threads"]) as pool:
        return np.hstack(list(pool.map(simulate,enumerate(folds))))


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    settings=json.loads(Path("config.json").read_text())["stage4"]
    old=json.loads((PRIOR/"manifest.json").read_text())
    cfg=old["config"]
    assert cfg==json.loads(Path("config.json").read_text())["stage3"]
    for name,sha in old["outputs"].items():
        assert digest(PRIOR/name)==sha,name
    x,g,s,targets,prior=read_data()
    x=x[:,:113]
    y=targets["C"]
    manifest=provenance(prior,dict(stage3=cfg,stage4=settings))
    manifest["stage3_manifest"]=digest(PRIOR/"manifest.json")
    manifest["stage3_outputs"]=old["outputs"]
    selected=np.zeros(len(g),bool)
    for r in read("selected_pixels"):
        name=r["image_code"]
        pos=int(r["stage2_index"])
        assert prior["sampled_pixel_ids"][name][pos]==int(r["pixel_id"])
        selected[np.flatnonzero(g==name)[pos]]=True
    saved={(r["budget"],r["protocol"],r["image_code"]):r for r in read("per_image")
           if r["task"]=="C" and r["features"]=="raw" and r["model"]=="RF"}
    records=[]
    folds=[]
    observed=[]
    for protocol,fold,tr,te in splits(g,s,np.ones(len(g),bool),selected):
        if protocol=="LEAKY_INVALID":
            continue
        for budget,train in [("fixed",tr & selected),("all",tr)]:
            assert not set(g[train])&set(g[te]) and "F(2k)" not in g[train]
            p=fit_predict("RF",x[train],y[train],x[te],"C",cfg)
            is_primary=protocol=="LOSO" and budget=="fixed"
            if is_primary:
                folds.append((x[train],y[train],g[train],x[te],g[te]))
            for name in np.unique(g[te]):
                votes=p[g[te]==name]
                value=aggregate("C",votes)
                true=int(y[g==name][0])
                record=saved[budget,protocol,name]
                assert record["prediction"]==["fresh","aged"][value]
                assert len(votes)==int(record["n_pixels"])
                records.append(dict(protocol=protocol,budget=budget,image=name,truth=record["truth"],
                                    fresh_votes=int((votes==0).sum()),pixels=len(votes),
                                    fresh_fraction=float(np.mean(votes==0)),prediction=record["prediction"],
                                    correct=int(true==value)))
                if is_primary:
                    observed.append((name,true,value))
    save("votes",records)
    save("camera",[r for r in records if r["protocol"].startswith("camera")])
    print("All RF votes checked against Stage 3",flush=True)
    codes,actual,pred=zip(*observed)
    real=score(actual,pred)
    simulations=permute(folds,cfg,settings)
    null=np.array([score(actual,row) for row in simulations])
    save("null",[dict(replicate=i,balanced_accuracy=v,**dict(zip(codes,row)))
                 for i,(v,row) in enumerate(zip(null,simulations))])
    hits=int((null>=real).sum())
    manifest["test"]=dict(observed=real,at_least_observed=hits,n=len(null),
                          p=(hits+1)/(len(null)+1),mean=float(null.mean()),
                          quantiles=np.quantile(null,[.025,.5,.975]).tolist())
    print(manifest["test"])
    manifest["outputs"]={name:digest(OUT/name) for name in ("votes.csv","camera.csv","null.csv")}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
