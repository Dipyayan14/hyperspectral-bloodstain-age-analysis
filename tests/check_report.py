"""Check every numeric occurrence and independently recompute headline results.
Run from a checkout or extracted submission. No raw files or model fits needed.
"""
import csv
import hashlib
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean,median

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src import report


def check():
    manifest=report.js("stage6/manifest")
    expected,ends=report.build()
    actual=(ROOT/"REPORT.md").read_text(encoding="utf-8")
    token=re.compile(r"\d+(?:[,.]\d+)*(?:%|×)?")
    # Compare in line and column context so equal values in other rows cannot mask a change.
    def numbers(text):
        return [(i,m.start(),m.group()) for i,line in enumerate(text.splitlines(),1)
                for m in token.finditer(line)]
    got,want=numbers(actual),numbers(expected)
    if got!=want:
        for i,(left,right) in enumerate(zip(got,want)):
            if left!=right:
                raise ValueError(f"Numeric mismatch at occurrence {i+1}: {left} expected {right}")
        raise ValueError(f"Found {len(got)} numbers, expected {len(want)}")
    assert actual==expected,"Report wording differs from the saved-results renderer"
    assert hashlib.sha256(actual.encode()).hexdigest()==manifest["report_sha256_lf"]
    for name,h in manifest["inputs_sha256_lf"].items():
        report.source(name)
        assert report.inputs[name]==h,name
    assert set(report.inputs)==set(manifest["inputs_sha256_lf"])
    assert report.js("stage6/camera_bands")==ends
    assert report.js("stage6/sources")["doi"]==report.js("stage1/spectra")["doi"]
    for name in re.findall(r"\]\(([^)]+)\)",actual):
        if not name.startswith("https://"):
            assert (ROOT/name).is_file(),name
    def close(a,b):
        assert math.isclose(float(a),float(b),abs_tol=1e-10),(a,b)
    groups=defaultdict(list)
    for row in report.rows("stage3/per_image"):
        if row["features"]=="raw" and row["budget"]=="fixed" and row["model"]!="shuffled_RF":
            groups[row["task"],row["protocol"],row["model"]].append(row)
    def ba(items):
        return mean(mean(int(r["prediction"]==cls) for r in items if r["truth"]==cls)
                    for cls in set(r["truth"] for r in items))
    for row in report.rows("stage4/protocol_scores"):
        items=groups[row["task"],row["protocol"],row["model"]]
        assert len(items)==int(row["n_images"])
        score=mean(abs(float(r["truth"])-float(r["prediction"])) for r in items) if row["task"]=="A" else ba(items)
        close(score,row["score"])
    for row in report.rows("stage4/regression"):
        family={"RandomForest":"RF","SVR":"RBF","PLS":"PLS","Median baseline":"median_hours"}[row["model"]]
        current=groups["A",row["protocol"],family]
        def label(age):
            return "1–6 h" if age<6 else f"{int(age/24)} d"
        pairs=[(float(r["prediction"]),float(r["truth"])) for r in current
               if row["age_group"] in ("overall",label(float(r["truth"])))]
        assert len(pairs)==int(row["n"])
        close(mean(abs(p-y) for p,y in pairs),row["mae_hours"])
        close(math.exp(median(abs(math.log(p/y)) for p,y in pairs)),row["median_fold_error"])
    binary={r["image"]:r for r in report.rows("stage4/binary_images")}
    camera=report.rows("stage4/camera")
    for r in report.rows("stage4/votes"):
        fraction=int(r["fresh_votes"])/int(r["pixels"])
        close(fraction,r["fresh_fraction"])
        assert r["prediction"]==("fresh" if fraction>=.5 else "aged")
        assert (r["prediction"]==r["truth"])==bool(int(r["correct"]))
        if r["protocol"].startswith("camera"):
            assert r in camera
        else:
            ref=binary[r["image"]]
            assert r["truth"]==ref["truth"]
            for col in ("fresh_fraction","prediction","correct"):
                assert r[col]==ref[r["protocol"]+"_"+r["budget"]+"_"+col]
    for r in report.rows("stage4/binary_groups"):
        ids=[i for i in binary if r["group"]=="overall" or (i[0] in "EF")== (r["group"]=="E+F")]
        assert len(ids)==int(r["n"])
        assert sum(int(binary[i][r["protocol"]+"_"+r["budget"]+"_correct"]) for i in ids)==int(r["correct"])
    observed=ba(groups["C","LOSO","RF"])
    test=report.js("stage4/manifest")["test"]
    close(observed,test["observed"])
    null=report.rows("stage4/null")
    hits=0
    for row in null:
        score=mean(mean(int(row[i])==k for i in binary if binary[i]["truth"]==cls)
                   for k,cls in enumerate(("fresh","aged")))
        close(score,row["balanced_accuracy"])
        hits+=score>=observed
    assert len(null)==test["n"] and hits==test["at_least_observed"]
    close((hits+1)/(len(null)+1),test["p"])
    words=len(actual.split("## Abstract\n")[1].split("<!-- sources -->")[0].split())
    assert words<=200
    print(f"PASS: {len(got)} numeric occurrences, {words} abstract words, {len(null)} permutation scores. Saved sources and local links verified.")


if __name__=="__main__":
    check()
