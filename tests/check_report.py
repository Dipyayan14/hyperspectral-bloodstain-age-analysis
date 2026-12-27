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


# Zenodo record https://zenodo.org/records/3984905 lists HyperBlood.zip as 2.3 GB.
ZENODO_DOWNLOAD_SIZE = "2.3 GB"
# SHA-256 of the LF-normalised runtime guide (prose through asset row) in
# v1.4:README.md. Pin the original observations even in a checkout without tags.
RUNTIME_SHA256 = "fe08f838ccc9b523d8a52ce9fcb7471a8ef15b423eb6178257dadc1d41752215"


def readme_versions():
    """Return sourced version fields. Python itself is not a pip requirement."""
    files = sorted((ROOT/"results").glob("*/manifest.json"))
    files.append(ROOT/"results/stage1/spectra.json")
    runs = {p.relative_to(ROOT).as_posix(): json.loads(p.read_text(encoding="utf8"))
            for p in files}
    python = {name: run["python"] for name,run in runs.items() if "python" in run}
    assert python and len(set(python.values())) == 1, python
    full = next(iter(python.values()))
    where = ", ".join(python)

    def package_version(package):
        pins = {"requirements.txt": (ROOT/"requirements.txt").read_text().splitlines()}
        for name,run in runs.items():
            pins[name] = run.get("requirements",run.get("dependencies",[]))
        versions = {name: line.split("==")[1] for name,lines in pins.items()
                    for line in lines if line.lower().startswith(package+"==")}
        assert "requirements.txt" in versions and len(versions)>1, package
        assert len(set(versions.values()))==1, versions
        return versions["requirements.txt"], ", ".join(versions)

    return (full,where), (full.rsplit(".",1)[0],where+" (launcher major.minor)"), package_version("streamlit")


def check_readme(study, readme):
    """Verify numeric claims in context. Reject extra numbers, including links."""
    def numbers(text):
        return re.findall(r"\d+(?:[,.]\d+)*%?", text)

    def extract(pattern):
        match = re.search(pattern, study)
        assert match, pattern
        return match.group(1)

    # Derive headline numbers from their specific report sentences or table rows.
    abstract = study.split("## Abstract\n")[1].split("<!-- sources -->")[0]
    fresh, total, draw, seed, runs, low, high, n, all_correct, n_all, p = numbers(
        abstract.split("\n\nHour-level")[0])
    camera = extract(r"(The observed camera shift was concentrated .*?either age pair\.)")
    assert camera in readme
    for phrase in (f"{fresh}/{total}", f"{low}–{high} of {n}", f"{all_correct}/{n_all}", f"p = {p}"):
        assert phrase in readme
    age = extract(r"only main-camera image in the (\d+)-hour class")
    rf, baseline = [numbers(extract(r"(\| "+label+r" \| [^\n]+)"))[-1]
                    for label in ("RandomForest", "Median baseline")]
    samples = numbers(extract(r"(The \d+ main images came from only \d+ blood samples\.)"))
    seeds = numbers(extract(r"Changing only the forest seed \(([^)]+)\)"))
    sizes = [extract(r"seed \([^)]+\) with (\d+) trees"), extract(r"sensitivity check with (\d+) trees")]
    blood = extract(r"We selected class (\d+) only")
    meta = report.js("stage6/sources")
    for value in (meta["doi"], meta["journal_doi"], meta["license_label"], meta["preprint"]):
        assert value in study, value
    assert all(x in readme for x in (meta["doi"], meta["journal_doi"], meta["preprint"]))
    cfg = json.loads((ROOT/"config.json").read_text())["stage2"]
    full_python, launcher, streamlit = readme_versions()
    citation = (ROOT/"CITATION.cff").read_text(encoding="utf8")
    version = re.search(r'(?m)^version: "([^"]+)"',citation)[1]
    repo = re.search(r'(?m)^repository-code: "([^"]+)"',citation)[1]
    assert repo+".git" in readme and f"{repo}/releases/tag/v{version}" in readme
    record = meta["url"].split("/")[-1]
    cc = meta["license_label"].split()[-2]
    assert ZENODO_DOWNLOAD_SIZE == f"{meta['archive_bytes']/1e9:.1f} GB"
    assert ZENODO_DOWNLOAD_SIZE+" (as listed on the Zenodo record)" in readme

    guide = "v1.4:README.md"
    metadata = "results/stage6/sources.json"
    def sourced(origin, *values):
        return [(str(value),origin) for value in values]

    def result(*values):
        assert all(str(v) in report_tokens for v in values), values
        return sourced("REPORT.md",*values)

    report_tokens = set(numbers(study))
    def stage(n):
        # Identifiers in commands and paths must name recorded stages.
        name = f"results/stage{n}/"+("spectra.json" if n==1 else "manifest.json")
        assert (ROOT/name).is_file() and f"stage{n}/" in study, name
        return str(n),name

    expected = {
        "[Tag v": sourced("CITATION.cff",version,*numbers(repo),version),
        "| Fresh or aged?": result(fresh,total,draw,seed),
        "| Does the seed": result(runs,low,high,n),
        "| All eligible": result(all_correct,n_all),
        "| Training-label": result(p),
        "| Age in hours": result(rf,baseline),
        "| Four age": result(age),
        "| Camera shift": result(*numbers(camera)),
        "![Performance": [stage(4)], "![Observed": [stage(4)],
        "The 13 main": result(*samples),
        "Tested on Windows": sourced(guide,64)+[full_python,streamlit],
        "git clone ": sourced("CITATION.cff",*numbers(repo)), "py -": [launcher],
        "Open [the local": sourced(guide,"127.0.0.1",8501),
        "Use a separate": sourced(guide,7),
        "Setup downloads": [(record,metadata),
                            (numbers(ZENODO_DOWNLOAD_SIZE)[0],meta["url"]+" + "+metadata),
                            (record,metadata)],
        "- **Spectra.": [stage(1)]+result(*numbers(extract(r"(F\(2k\))"))),
        "- **Features.": [stage(2)]*3+sourced("config.json",*(c[1] for c in cfg["continua_nm"])),
        "- **Models.": [stage(3)]*2+[stage(4)]*2,
        "- **Seed stability.": [stage(4)]+result(seed,*seeds,*sizes)+[stage(7)]*3,
        "- **Viewer.": [stage(3),stage(4),stage(4)],
        "- **Assets.": [stage(1)]+result(blood)+sourced("config.json",cfg["plot_reference_nm"]),
        "- **Checks.": [stage(6)], "- **Report.": [stage(6)]*2,
        "HyperBlood by": sourced(metadata,cc,cc,*numbers(meta["doi"])*2,meta["age_table"],
                                 *numbers(meta["preprint"])*2,*numbers(meta["journal_doi"])*2),
        "This study applied": result(blood), "The code uses": sourced(metadata,cc,cc,cc),
    }
    for command in re.findall(r"(?m)^python run\.py stage\d+$", study):
        expected[command] = result(*numbers(command))

    # Validate full timing text (including units and operation names) before
    # using the checked rows as sources. Unrecorded operations have no estimate.
    timings = readme.split("### Runtime guide\n\n")[1].split("\n\n### Reproduction notes")[0]
    original, *extra = timings.split("\n| Seed check |")
    assert hashlib.sha256(original.encode()).hexdigest()==RUNTIME_SHA256, "Runtime guide differs from v1.4"
    assert extra==[" not measured |\n| Mask audit | not measured |\n| Report generation | not measured |"]
    for row in original.splitlines():
        if numbers(row):
            expected[row] = sourced(guide+" (Runtime guide)",*numbers(row))

    for i,line in enumerate(readme.splitlines(),1):
        got = numbers(line)
        if not got:
            continue
        key = next((k for k in expected if line.startswith(k)),None)
        assert key, f"README line {i} has unverified numbers {got}"
        matches = expected.pop(key)
        want = [value for value,_ in matches]
        assert got==want, f"README line {i}: {got} expected {want}"
        for position,(value,origin) in enumerate(matches,1):
            print(f"README.md:{i} [{position}] {value} <- {origin}")
    assert not expected, f"Missing README rows: {list(expected)}"
    print(f"PASS: {len(numbers(readme))} README numeric occurrences checked")


def check_seeds():
    base=ROOT/"results/stage7"
    info=report.js("stage7/manifest")
    config=info["config"]
    seeds=list(range(200,210))
    assert config["seeds"]==seeds and config["trees"]==[32,200]
    assert config["sampling_seed"]==config["reference_seed"]==42
    assert config["stage3"]==report.js("stage3/manifest")["config"]
    assert config["stage3"]["train_per_image"]==256
    assert config["stage3"]["forest"]==dict(n_estimators=32,max_features="sqrt",max_depth=12,min_samples_leaf=5)
    for folder,files in [(ROOT/"results/stage2",info["inputs"]),
                         (ROOT,info["additional_inputs"]),(base,info["outputs"])]:
        for name,sha in files.items():
            path=folder/name
            raw=path.read_bytes()
            # Stage 2–4 recorded Windows bytes. Git enforces LF for checked-out JSON.
            if path.name=="manifest.json" and hashlib.sha256(raw).hexdigest()!=sha:
                lf=raw.replace(b"\r\n",b"\n")
                raw=lf if raw!=lf else lf.replace(b"\n",b"\r\n")
            assert hashlib.sha256(raw).hexdigest()==sha,path
    ref={r["image"]:r for r in report.rows("stage4/votes")
         if r["protocol"]=="LOSO" and r["budget"]=="fixed"}
    assert len(ref)==13
    jobs=[("reference",32,42)]+[(label,n,s) for label,n in
          [("stability",32),("sensitivity",200)] for s in seeds]
    def index(name,keys):
        rows=report.rows("stage7/"+name)
        by_key={tuple(r[k] for k in keys):r for r in rows}
        assert len(by_key)==len(rows)
        return by_key
    votes=index("seed_check",["trees","seed","image"])
    summaries=index("per_seed",["trees","seed"])
    images=index("per_image",["trees","image"])
    assert len(votes)==len(jobs)*len(ref) and len(summaries)==len(jobs)
    assert len(images)==2*len(ref)
    pooled=defaultdict(list)
    for run,count,seed in jobs:
        key=(str(count),str(seed))
        summary=summaries[key]
        assert summary["run"]==run and int(summary["images"])==len(ref)
        hits=defaultdict(list)
        wrong=[]
        for code,original in ref.items():
            r=votes[key+(code,)]
            assert r["run"]==run and r["truth"]==original["truth"]
            fresh,total=int(r["fresh_votes"]),int(r["pixels"])
            assert 0<=fresh<=total==int(original["pixels"])
            assert float(r["fresh_fraction"])==fresh/total
            assert r["prediction"]==("fresh" if 2*fresh>=total else "aged")
            correct=int(r["truth"]==r["prediction"])
            assert int(r["correct"])==correct
            hits[r["truth"]].append(correct)
            if not correct:
                wrong.append(code)
            if seed==42:
                assert all(r[k]==v for k,v in original.items() if k not in ("protocol","budget"))
            else:
                pooled[str(count),code].append((fresh/total,correct))
        assert int(summary["correct"])==len(ref)-len(wrong)
        assert summary["misclassified"]=="; ".join(wrong)
        assert math.isclose(float(summary["balanced_accuracy"]),mean(mean(h) for h in hits.values()))
    for key,values in pooled.items():
        r=images[key]
        fractions,correct=zip(*values)
        assert r["truth"]==ref[key[1]]["truth"] and int(r["seeds"])==len(seeds)
        assert int(r["seeds_correct"])==sum(correct)
        for func in [mean,min,max]:
            assert float(r[func.__name__+"_fresh"])==func(fractions)
    print(f"PASS: {len(votes)} seed-image decisions, {len(jobs)} runs, {len(images)} summaries")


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
    check_seeds()
    check_readme(actual,(ROOT/"README.md").read_text(encoding="utf8"))
    words=len(actual.split("## Abstract\n")[1].split("<!-- sources -->")[0].split())
    assert words<=200
    print(f"PASS: {len(got)} numeric occurrences, {words} abstract words, {len(null)} permutation scores. Saved sources and local links verified.")


if __name__=="__main__":
    check()
