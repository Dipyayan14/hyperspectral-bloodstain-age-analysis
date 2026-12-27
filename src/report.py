"""Render the submission from recorded observations. No estimator imports."""
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path
from statistics import mean

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results/stage6"
TITLE="Hyperspectral Bloodstain Age Analysis: A Leave-Scene-Out Validation Study"
inputs={}


def source(name):
    path=ROOT/name
    # Canonical line endings keep text checks portable across Git checkouts.
    raw=path.read_bytes().replace(b"\r\n",b"\n")
    inputs[name]=hashlib.sha256(raw).hexdigest()
    return raw.decode("utf-8")


def js(name):
    return json.loads(source("results/"+name+".json"))


def rows(name):
    return list(csv.DictReader(source("results/"+name+".csv").splitlines()))


def table(header,body):
    def line(row):
        return "| "+" | ".join(map(str,row))+" |"
    return "\n".join([line(header),line(["---"]*len(header))]+[line(r) for r in body])


def camera_share(low,high,pairs):
    centers={}
    for filename,codes in [("features",("F(2)","F(7)","F(21)")),("f2k",("F(2k)",))]:
        path="results/stage2/"+filename+".csv"
        records=csv.reader(source(path).splitlines())
        header=next(records)
        keep=[i for i,k in enumerate(header) if k.startswith("band_")]
        waves=[float(header[i].split("_")[1]) for i in keep]
        if centers:
            assert waves==nm
        nm=waves
        samples={code:[] for code in codes}
        for row in records:
            if row[0] in samples:
                samples[row[0]].append([row[i] for i in keep])
        for code,values in samples.items():
            centers[code]=np.asarray(values,float).mean(axis=0)
    sq=(centers["F(2k)"]-centers["F(2)"])**2
    w=np.array(nm)
    masks=[w<low,w>high,(w<low)|(w>high)]
    # Restrict the original normalized image means without rescaling either range.
    inside=~masks[2]
    comparisons=[]
    for pair in pairs:
        first,second=pair["first"],pair["second"]
        delta=centers[first]-centers[second]
        full=float(np.linalg.norm(delta))
        assert abs(full-float(pair["euclidean_113"]))<1e-10
        comparisons.append(dict(first=first,second=second,full=full,
                                restricted=float(np.linalg.norm(delta[inside]))))
    return dict(distance=float(np.sqrt(sq.sum())),bands=len(w),
                window_nm=[low,high],window_bands=int(inside.sum()),comparisons=comparisons,
                counts=[int(m.sum()) for m in masks],shares=[float(sq[m].sum()/sq.sum()) for m in masks])


def build():
    inputs.clear()
    meta=js("stage6/sources")
    design=meta["design"]
    sections=meta["paper_sections"]
    def cite(name):
        return f"[{name} et al.](https://doi.org/{meta['papers'][name][0]})"
    a=js("stage1/spectra")
    b=js("stage2/manifest")
    c=js("stage3/manifest")
    d=js("stage4/manifest")
    assets=js("app_assets/manifest")
    cfg=c["config"]
    test=d["test"]
    ages=list(csv.DictReader(source("data/ages.csv").splitlines()))
    masks=rows("stage6/mask_check")
    n=len(ages)
    samples=meta["samples"]
    main=b["main_images"]
    assert n==len(masks)==len(a["images"])==b["images"]
    assert all(r["blood"]==r["overlay_source"] and r["overlay_matches_saved"]=="True" for r in masks)
    checks={r["code"]:int(r["blood"]) for r in masks}
    assert checks=={r["code"]:r["used"] for r in a["images"]}
    binary=rows("stage4/binary_images")
    groups=rows("stage4/binary_groups")
    overall={(r["protocol"],r["budget"]):r for r in groups if r["group"]=="overall"}
    fixed=overall["LOSO","fixed"]
    full=overall["LOSO","all"]
    k=cfg["train_per_image"]
    raw=rows("stage4/protocol_scores")
    metrics=rows("stage3/metrics")
    def metric(task,model,protocol="LOSO",features="raw",budget="fixed"):
        row,=[v for v in metrics if (v["task"],v["model"],v["protocol"],v["features"],v["budget"],v["level"])
              ==(task,model,protocol,features,budget,"image")]
        return row
    reg=[r for r in rows("stage4/regression") if r["protocol"]=="LOSO"]
    names=list(dict.fromkeys(r["model"] for r in reg))
    by_model={m:[r for r in reg if r["model"]==m] for m in names}
    rf=by_model["RandomForest"]
    pct=lambda x:f"{float(x):.2%}"
    val=lambda x:f"{float(x):.2f}"
    dist=rows("stage3/distances")
    low,high=design["ends_nm"]
    share=camera_share(low,high,dist)
    comparisons=share["comparisons"]
    assert comparisons[0]["restricted"]<min(r["restricted"] for r in comparisons[1:])
    restricted={(r["first"],r["second"]):r["restricted"] for r in comparisons}
    camera_distance=restricted["F(2k)","F(2)"]
    ratio_2_7=camera_distance/restricted["F(2)","F(7)"]
    ratio_7_21=camera_distance/restricted["F(7)","F(21)"]
    ends=share["shares"]
    early=design["early_ceiling_h"]
    aged=design["aged_floor_h"]
    last=max(float(r["age_hours"]) for r in ages if float(r["age_hours"])<early)
    camera_code=b["config"]["cross_instrument"]["code"]
    seed_cfg=js("stage7/manifest")["config"]
    seeds=seed_cfg["seeds"]
    primary,sensitivity=seed_cfg["trees"]
    per_seed=rows("stage7/per_seed")
    per_image=rows("stage7/per_image")
    def stability(count):
        scores=[int(r["correct"]) for r in per_seed if int(r["trees"])==count and int(r["seed"]) in seeds]
        assert len(scores)==len(seeds)
        changed=[r["image"] for r in per_image if int(r["trees"])==count
                 and 0<int(r["seeds_correct"])<len(seeds)]
        span=f"{min(scores)}–{max(scores)}" if min(scores)!=max(scores) else str(scores[0])
        switches="no image changed class"
        if changed:
            switches=(", ".join(changed[:-1])+" and " if len(changed)>1 else "")+changed[-1]+" changed class"
        return f"{span} of {main} images",switches
    span,changes=stability(primary)
    larger,larger_changes=stability(sensitivity)
    abstract=f"""**Fresh versus aged.** A RandomForest trained on raw spectra classified **{fixed['correct']}/{main} images correctly** under leave-one-scene-out validation (LOSO) with {k} training pixels per image and prespecified seed {cfg['seed']}. Across {len(seeds)} additional forest seeds, it classified {span} correctly with the same training draw. With all eligible training pixels it classified **{full['correct']}/{main}** correctly. The post hoc training-label permutation test gave **p = {test['p']:.3f}** for the fixed draw.

Hour-level regression did not achieve usable age estimation. The forest's mean absolute error was {val(rf[-1]['mae_hours'])} hours. Four-class generalization could not be established because the only main-camera image in the {aged}-hour class had no same-class training example when held out.

The {main} main images came from only {samples} blood samples. Scene effects changed decisions. The observed camera shift was concentrated at the spectral ends. Between {low} and {high} nm, the camera pair was closer than either age pair. These observations support further study of broad age groups. They cannot establish a forensic dating method."""
    assert len(abstract.split())<=200
    assert ends[2]>.5 and share["counts"][2]<share["bands"]/2
    camera=table(["Image pair",f"Full ({share['bands']} bands)",f"{low}–{high} nm ({share['window_bands']} bands)"],
                 [[r["first"]+(" (separate camera)" if r["first"]==camera_code else "")+" vs "+r["second"],
                   f"{r['full']:.6f}",f"{r['restricted']:.6f}"] for r in comparisons])
    camera+=f"\n\nEuclidean distances use the same sampled image means. Pixels were median-normalized on all {share['bands']} matched bands before restricting the wavelength range. No renormalization was applied."
    camera+=f"\n\nAcross the full grid the camera-pair distance was comparable to both age-pair distances. Within {low}–{high} nm it was smaller than both. Within that range the camera pair was about {ratio_2_7:.0%} of the F(2)-F(7) distance and {ratio_7_21:.0%} of the F(7)-F(21) distance, so a camera effect remains. The observed camera shift was concentrated at the spectral ends. The {share['counts'][2]} excluded bands contributed {pct(ends[2])} of the squared camera-pair distance, with {pct(ends[0])} below {low} nm and {pct(ends[1])} above {high} nm."
    records={r["image"]:r for r in binary}
    vote=lambda code,key="LOSO_fixed":pct(records[code][key+"_fresh_fraction"])
    limits=f"""**Samples and setting.** The authors used {samples} blood samples. The main acquisitions took place in one room at about {meta['temperature_C']} °C. The separate camera acquisition was the exception. New donors and other environments remain untested.

**Acquisition setup.** The camera and lights were adjusted between acquisitions of scenes A–E, so age and acquisition setup are confounded ([dataset paper, section {sections['acquisition']}]({meta['paper_url']})). B(1) and C(1) had no in-scene calibration panel. The authors used a separate calibration acquisition and checked the spectra against other images ([section {sections['calibration']}]({meta['paper_url']})). Whether this explains differences in those images is untested.

**Approximate ages.** There are no observations between the last early image at about {last:.1f} h and the next at {aged} h. Hour-level age estimation was not achieved. The binary task leaves the intervening period untested.

**Scene dominance.** Only E and F have multiple time points. E(1) was correctly called fresh under LOSO ({vote("E(1)")} fresh votes) and wrongly called aged under leave-one-image-out validation ({vote("E(1)","LOIO_fixed")}) when its aged siblings were in training. The contrast suggests scene dependence. It cannot isolate the cause.

**A persistent error.** The forest called fresh D(1) aged under both grouped protocols at both training budgets. The [dataset paper]({meta['paper_url']}) identifies spectral mixing with the underlying surface as a challenge and describes scene D as a splash on white cotton. Whether mixing caused this error remains an untested hypothesis.

**Thin voting margins.** With the fixed draw under LOSO, {vote("E(7)")} of E(7) pixels and {vote("E(21)")} of E(21) pixels voted fresh. Both are aged. E(7) crossed the decision threshold with all training pixels ({vote("E(7)","LOSO_all")}). Pixel agreement is not a confidence estimate.

**Permutation caveat.** Indicative only: the {main} images come from {samples} blood samples, E and F share stains, and the test is post hoc. The image and scene intervals are wide and unstable. Overlapping training sets further limit inference.

**Aged-only camera test.** {camera_code} (separate camera) is a single aged acquisition paired with F(2). No fresh image from that instrument was tested. The study cannot separate the effects of camera, lighting and acquisition setting.

**Forensic use.** This research prototype is not a validated forensic tool. Its predictions must not be used as forensic evidence."""
    parts=["# "+TITLE, "**Name** [Dipyayan Sinha]\n\n**Enrolment no.** [042200300004014]\n\n**Supervisor** [Dr. Sourav Dey Roy]\n\n**Department** [C.S.E (Cyber Security)]\n\n**Date** [31/12/26]"]
    add=parts.append
    def section(title,body,files,level=2):
        add("#"*level+" "+title+"\n\n"+body.strip()+"\n\n<!-- sources -->\n"+
            "Sources — "+", ".join(f"[{f}]({f})" for f in files.split())+".")
    refs="results/stage6/sources.json"
    prediction="results/stage4/binary_images.csv"
    section("Abstract",abstract,"results/stage4/binary_groups.csv results/stage4/manifest.json results/stage4/regression.csv results/stage3/skipped.csv results/stage6/camera_bands.json results/stage7/per_seed.csv results/stage7/manifest.json "+refs)
    add(f"## Introduction and aim\n\nHow much age information survives a change of scene? HyperBlood was built to study blood detection ([Romaszewski et al.](https://doi.org/{meta['journal_doi']})). {cite('Książek')} studied blood stain classification using hyperspectral images and deep neural networks. {cite('Bremmer')} documented biphasic oxy-hemoglobin oxidation in bloodstains, and {cite('Edelman')} investigated hyperspectral imaging for estimating stain age at crime scenes. We use HyperBlood’s annotated blood pixels to examine a different question. Can a model distinguish fresh from aged stains when every image of the test scene is withheld? We also evaluate continuous age and ordered age groups. The MR.ACKER handbook provided the project brief.")
    soc=a["config"]["soc710"]
    bands=share["bands"]
    removed=sum(r["removed"] for r in a["images"])
    drop=", ".join(map(str,soc["drop_indices"]))
    section("Data",f"""HyperBlood contains {n} images. The [dataset paper]({meta['paper_url']}) describes the acquisition and the authors' {samples} blood samples. The [Zenodo record]({meta['url']}) lists the licence as **{meta['license_label']}**. The table uses approximate blood ages from the final column of Table {meta['age_table']} of the paper. Repeated scenes share specimens.

{table(["Image","Scene","Approximate age (h)","Eligible blood pixels"],[[r["code"],r["scene"],r["age_hours"],checks[r["code"]]] for r in ages])}

For SOC710 we removed zero-based row {soc['exclude_row']} from data and annotations, excluding {removed} blood pixels. From {soc['bands']} bands we removed indices {drop}, leaving {bands}. These exclusions follow the dataset authors' released loader, which yields the {bands} bands stated in the dataset paper. The {camera_code} separate camera has {a['config']['cross_instrument']['bands']} distributed bands and no row exclusion. Its preview retains the full supplied grid. For feature comparisons, omitting indices {', '.join(map(str,b['grid']['f2k_indices_to_omit']))} aligned its grid before normalization. The maximum matching wavelength difference was {b['grid']['max_difference_nm']:g} nm. The authors had already resampled that acquisition. We added no interpolation.

All {len(masks)} source masks matched the corresponding blood counts, covering {sum(checks.values()):,} pixels. Reconstructed downsampled masks, RGB previews and overlays matched their saved PNGs pixel for pixel. Thumbnail counts differ from full-resolution counts because of resizing.""","data/ages.csv results/stage1/spectra.json results/stage2/manifest.json results/stage6/mask_check.csv "+refs)
    add("## Methods")
    forest=cfg["forest"]
    rbf=cfg["rbf"]
    feature=b["config"]["stage2"]
    section("Preprocessing and sampling",f"""We selected class {a['config']['blood_class']} only, excluding uncertain blood (class {a['config']['uncertain_class']}). Each retained spectrum was divided by its own median. The smallest eligible image, E(7), set the sample size of {b['pixels_per_image']:,} pixels per image, drawn without replacement. We preserved original pixel IDs. A fixed draw of {k} per training image was shared across tasks and models. Grouped evaluation used every eligible sampled pixel in the held-out images.

The default inputs were the {bands} normalized bands. Alternatives used continuum depths alone or with the bands. Depth is one minus the ratio of reflectance to a straight line between the window endpoints. The actual left, target and right wavelengths in nm were {' and '.join(' / '.join(map(str,t)) for t in b['continuum_bands_nm'])}. Exploratory red-edge position used the steepest adjacent slope within {'–'.join(map(str,feature['red_edge_nm']))} nm, never crossing the missing bands. We masked gap-adjacent peaks, including entire images when their mean peak touched the gap. We required {cfg['edge_minimum']} valid pixels per image in the applicable split. A(1) and F(21) failed this requirement. No replacement, missingness indicators or imputation were used.""","results/stage1/spectra.json results/stage2/manifest.json results/stage3/manifest.json results/stage3/edge_coverage.csv results/stage3/selected_pixels.csv",3)
    section("Models and validation",f"""The targets were log hours, the ordered classes {', '.join(r['age_group'] for r in rf[:-1])}, and binary fresh (below {early} h) versus aged (at least {aged} h). Models were partial least squares (PLS, with one-hot targets for PLS-DA), radial-basis support vector machines (SVR or SVC) and RandomForest (RF). Grouped inner validation by image chose only the PLS component count from {', '.join(map(str,cfg['pls_components']))} where feasible. Scaling was fitted within training folds. The support vector models used C = {rbf['C']} and gamma set to {rbf['gamma']}. Forests used {forest['n_estimators']} trees, maximum depth {forest['max_depth']}, minimum leaf size {forest['min_samples_leaf']} and square-root feature sampling.

LOSO withheld a whole scene. Leave-one-image-out (LOIO) could retain other acquisitions of its scene. The deliberately leaky pixel split shared images between training and testing. Its scores are invalid for generalization because backgrounds, stains and acquisition conditions carry across the split. When a classification target was absent from training, only affected test images were skipped. The separate camera never entered fitting or selection.

Each image contributed one decision. Regression used the median after converting predictions back to hours. Ordered classifications used the lower median and nominal scene used majority vote. We pooled held-out image results for mean absolute error (MAE), root mean squared error (RMSE) and balanced accuracy, the mean recall over represented classes. Multiplicative error is the exponential of the median absolute log ratio. Pixel scores are secondary. The all-pixel sensitivity check repeated the leading families ranked by raw LOIO, keeping settings and PLS counts fixed.""","results/stage3/manifest.json results/stage3/pls_components.csv results/stage3/sensitivity_selection.csv results/stage3/skipped.csv results/stage4/regression.csv "+refs,3)
    section("Controls and uncertainty",f"""Controls included training geometric mean and median hours, majority class, a scene classifier and RF trained with labels shuffled across training images over {len(cfg['shuffle_seeds'])} seeds. For {design['confidence']}% percentile intervals we resampled held-out images {cfg['bootstrap_reps']:,} times without refitting, stratifying classification by true class. The cluster sensitivity analysis drew whole scenes. Neither procedure resampled individual pixels.

For the post hoc binary RF test, each of {test['n']} replicates independently reassigned whole training-image labels within each LOSO fold. Class counts, held-out targets and forest settings remained fixed. We compared pooled image balanced accuracy against the observed score with a one-sided plus-one correction.""","results/stage3/manifest.json results/stage3/shuffle_distribution.csv results/stage4/manifest.json results/stage4/null.csv",3)
    add("## Results")
    section("Protocol comparison","The primary result is LOSO. All entries use the fixed draw and raw bands. Regression is MAE in hours. The other columns report image balanced accuracy.\n\n"+
            table(["Task","Family","LEAKY (invalid)","LOIO","LOSO"],[
            [title,"SVR/SVC (RBF kernel)" if model=="RBF" else model]+[(val if t=="A" else pct)(next(r["score"] for r in raw if (r["task"],r["model"],r["protocol"])==(t,model,p))) for p in ["LEAKY_INVALID","LOIO","LOSO"]]
            for t,title in zip("ABC",["Regression","Four classes","Binary"]) for model in ["PLS","RBF","RF"]])+
            "\n\nThe linked tables give all feature sets, matched controls, confusion matrices, pixel scores, and changes between grouped protocols.","results/stage4/protocol_scores.csv results/stage3/metrics.csv results/stage3/scene_gaps.csv results/stage3/per_fold.csv",3)
    ra=metric("A","RF")
    section("Regression",f"""Hour-level estimation failed. Raw RF had LOSO MAE {val(ra['mae_hours'])} h (image interval {val(ra['mae_lo'])}–{val(ra['mae_hi'])} h) and RMSE {val(ra['rmse_hours'])} h. The geometric mean baseline had MAE {val(metric('A','geometric_mean')['mae_hours'])} h. The youngest group dominated the median error. Its median-hours baseline beat every fitted family in that group.

{table(['Model','Median factor']+[r['age_group']+' MAE (h)' for r in rf],[[m,f"{float(v[-1]['median_fold_error']):.3f}×"]+[val(r['mae_hours']) for r in v] for m,v in by_model.items()])}

The forest underestimated both older groups. Their median error factors were {float(rf[2]['median_fold_error']):.2f}× and {float(rf[3]['median_fold_error']):.2f}×. PLS also produced large overestimates. Logarithmic axes compress large absolute errors.

![Held-out scene age errors](results/stage4/age_scatter.png)""","results/stage4/regression.csv results/stage3/metrics.csv results/stage3/per_image.csv",3)
    rb=metric("B","RF")
    section("Four age classes",f"""F(2) was the sole SOC710 example at {aged} h. Both grouped protocols skipped that target while retaining other eligible images. The raw forest's LOSO balanced accuracy of {pct(rb['balanced_accuracy'])} covers {rb['n_images']} images and only three represented classes. The majority baseline scored {pct(metric('B','majority')['balanced_accuracy'])}. With {k} training pixels per image, RF scored {pct(metric('B','RF',features='raw_depths')['balanced_accuracy'])} using raw bands plus depths and {pct(metric('B','RF',features='depths')['balanced_accuracy'])} using depths alone. The separate all-pixel run with raw bands also scored {pct(metric('B','RF',budget='all')['balanced_accuracy'])}. Neither run could test the missing class. The red-edge subset additionally lacked a training example for E(21).""","results/stage3/skipped.csv results/stage3/metrics.csv data/ages.csv",3)
    rc=metric("C","RF")
    shuffle=next(r for r in rows("stage3/shuffle_distribution") if (r["protocol"],r["features"],r["task"])==("LOSO","raw","C"))
    def cell(r,prefix):
        return pct(r[prefix+"_fresh_fraction"])+" "+r[prefix+"_prediction"]+(" ✓" if r[prefix+"_correct"]=="1" else " ✗")
    section("Fresh versus aged",f"""Raw RF gave {pct(rc['balanced_accuracy'])} balanced accuracy under LOSO. The image interval was {pct(rc['balanced_accuracy_lo'])}–{pct(rc['balanced_accuracy_hi'])} and the scene interval was {pct(rc['scene_balanced_accuracy_lo'])}–{pct(rc['scene_balanced_accuracy_hi'])}. The majority baseline scored {pct(metric('C','majority')['balanced_accuracy'])}. The shuffled RF median was {pct(shuffle['median'])}. With depths alone, RF scored {pct(metric('C','RF',features='depths')['balanced_accuracy'])}. Adding them to raw spectra yielded {pct(metric('C','RF',features='raw_depths')['balanced_accuracy'])}.

Each cell shows fresh votes as a percentage of pixels, the final class and correctness. All refers to all eligible sampled training pixels.

{table(['Image','True','LOSO '+str(k),'LOSO all','LOIO '+str(k),'LOIO all'],[[r['image'],r['truth']]+[cell(r,p) for p in ['LOSO_fixed','LOSO_all','LOIO_fixed','LOIO_all']] for r in binary])}

Under LOSO the fixed and all-pixel runs got {fixed['correct']}/{main} and {full['correct']}/{main} correct respectively. Both LOIO runs got {overall['LOIO','fixed']['correct']}/{main}. With all training pixels, LOSO balanced accuracy fell to {pct(full['balanced_accuracy'])}.

The permutation test found {test['at_least_observed']} of {test['n']} replicates at least as high as the observed balanced accuracy (p = {test['p']:.6f}). This test was chosen after reviewing the baseline results.

![Training-image shuffle distribution](results/stage4/permutation.png)""",prediction+" results/stage4/binary_groups.csv results/stage3/metrics.csv results/stage3/shuffle_distribution.csv results/stage4/manifest.json results/stage4/null.csv",3)
    section("Seed stability",f"""The forest seed ({cfg['seed']}) was fixed in advance. Its {fixed['correct']}/{main} result remains the headline. We kept the LOSO folds, raw bands and original draw of {k} training pixels per image fixed. Changing only the forest seed ({min(seeds)}–{max(seeds)}) with {primary} trees gave {span} correct across {len(seeds)} runs. Across these seeds, {changes}.

In the sensitivity check with {sensitivity} trees and the same seeds, the forest classified {larger} correctly and only {larger_changes}.

![Fresh pixel votes across forest seeds for each held-out image](results/stage7/seed_stability.png)""",
            "results/stage7/seed_check.csv results/stage7/per_seed.csv results/stage7/per_image.csv results/stage7/manifest.json results/stage4/votes.csv",4)
    section("Camera tests","Both test images are aged. The binary RF decisions and fresh-vote totals are shown below. No camera test informed selection.\n\n"+table(["SOC710 training","Budget","Image","Fresh pixels","Prediction"],[
        ["All images" if r["protocol"]=="camera_i" else "Without F(2)",str(k) if r["budget"]=="fixed" else "All",r["image"],r["fresh_votes"]+"/"+r["pixels"],r["prediction"]] for r in rows("stage4/camera")]),"results/stage4/camera.csv results/stage3/camera.csv",3)
    section("Camera shift",camera,"results/stage3/distances.csv results/stage6/camera_bands.json results/stage2/features.csv results/stage2/f2k.csv",3)
    scene=metric("scene","RF","LOIO")
    section("Discussion",f"""The strongest signal was broad separation of fresh and aged images. The raw forest's apparent advantage shrank with the larger training budget. Scene information is also detectable. The scene classifier achieved {pct(scene['balanced_accuracy'])} balanced accuracy on {scene['n_images']} eligible LOIO images from E and F. Binary SVC fell from {pct(metric('C','RBF','LOIO')['balanced_accuracy'])} under LOIO to {pct(metric('C','RBF')['balanced_accuracy'])} under LOSO, whereas fixed-budget RF improved. Differences in training size and class support also change these scores.

The dataset authors observed the largest spectral changes in the first hours and only minor changes after day 1 ([section {sections['spectra']}]({meta['paper_url']})), consistent with broad fresh/aged separation and the failure to reliably distinguish {rf[2]['age_group']} from {rf[3]['age_group']}.

The fixed-budget binary RF result under LOSO depended on the feature set, with balanced accuracy of {pct(rc['balanced_accuracy'])} for raw bands, {pct(metric('C','RF',features='raw_depths')['balanced_accuracy'])} for raw plus depths and {float(metric('C','RF',features='depths')['balanced_accuracy']):.1%} for depths alone. Raw bands were designated the default before fitting (see [STAGE3.md](STAGE3.md) and [config.json](config.json) at commit `{c['git_commit'][:7]}`). The main models used a single seed ({cfg['seed']}) and the forest used {forest['n_estimators']} trees. Despite their similarly narrow margins at the original seed, E(7) changed class across forest seeds while E(21) stayed correctly classified as aged.

The paired camera images received the same binary label despite a substantial spectral difference. The measured end-band contribution does not identify its physical cause. The red-edge exclusions select pixels according to slope location, so comparisons on that subset remain exploratory. Neither voting margins nor the permutation result justify dating an unknown stain.""","results/stage3/metrics.csv results/stage3/sensitivity.csv results/stage3/edge_coverage.csv results/stage6/camera_bands.json results/stage3/manifest.json results/stage4/binary_images.csv results/stage4/regression.csv results/stage7/per_image.csv "+refs)
    section("Limitations",limits,refs+" data/ages.csv "+prediction+" results/stage4/binary_groups.csv results/stage4/manifest.json")
    add("## Ethics and responsible use\n\nThis secondary analysis uses published spectra and annotations. No new specimens were collected. The authors retain credit for the data. Changes include masking, band selection, normalization and downsampled previews. The viewer offers no upload or casework function. Do not use these results to infer an incident time, implicate a person or support a legal decision.")
    section("Future work",f"Collect independent donors across substrates and environments. Acquire intermediate time points between {early} and {aged} hours. Use paired multi-camera data at each time point, mixing-aware features and donor-held-out evaluation. Reserve an external cohort before selecting a final analysis.",refs+" data/ages.csv")
    manifests=["stage1/spectra","stage2/manifest","stage3/manifest","stage4/manifest","app_assets/manifest","stage6/mask_manifest","stage7/manifest"]
    section("Reproducibility",f"""See [Windows setup and runtimes](README.md). Run the commands below in order for a full reproduction. The saved report and viewer can be checked without model fitting. Sampling and model seed {cfg['seed']} was fixed. Shuffle seeds ran from {min(cfg['shuffle_seeds'])} to {max(cfg['shuffle_seeds'])}. The permutation generator combines seed {test_seed(d)} with the replicate and scene-fold indices.

```powershell
python run.py setup
python run.py stage1
python run.py stage2
python run.py stage3
python run.py stage4
python run.py seedcheck
python run.py assets
python -m src.audit_assets
python run.py stage6
python tests/check_report.py
python tests/smoke_app.py
```

The HyperBlood.zip dataset archive has MD5 {meta['archive_md5'].removeprefix('md5:')}, as listed on its Zenodo record. The checksum of submission.zip is in submission.zip.sha256. The manifests record {design['hash']} input hashes and configuration. The table gives the source revisions recorded at execution.

{table(['Manifest','Source commit'],[[f'[results/{m}.json](results/{m}.json)',js(m)['git_commit'][:10]] for m in manifests])}""",refs+" results/stage3/manifest.json results/stage4/manifest.json results/stage6/manifest.json")
    authors=", ".join(meta["authors"])
    articles="\n".join(f"- {entry} [DOI {doi}](https://doi.org/{doi})." for doi,entry in meta["papers"].values())
    add(f"""## References

- {authors}. *{meta['title']}*. [{meta['preprint']}]({meta['paper_url']}). Acquisition description and Table {meta['age_table']}.
- {authors}. *{meta['title']}*. HyperBlood dataset. [Zenodo DOI {meta['doi']}](https://doi.org/{meta['doi']}). [Licence as recorded on Zenodo]({meta['url']}).
- {authors}. *{meta['title']}*. Forensic Science International, {meta['journal_year']}. Volume/pages [to be completed from publisher page]. [DOI {meta['journal_doi']}](https://doi.org/{meta['journal_doi']}).
{articles}

{meta['brief_credit']}""")
    return "\n\n".join(parts)+"\n",share


def test_seed(d):
    return d["config"]["stage4"]["seed"]


def run():
    report,share=build()
    def write(name,obj):
        (OUT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf-8",newline="\n")
    write("camera_bands.json",share)
    (ROOT/"REPORT.md").write_text(report,encoding="utf-8",newline="\n")
    source("results/stage6/camera_bands.json")
    source("results/stage6/mask_manifest.json")
    rev=subprocess.check_output(["git","rev-parse","HEAD"],text=True,cwd=ROOT).strip()
    write("manifest.json",dict(git_commit=rev,config=json.loads(source("config.json")),
        dataset_sha256=js("stage1/spectra")["sha256"],inputs_sha256_lf=inputs,
        report_sha256_lf=hashlib.sha256(report.encode()).hexdigest()))
    print("Saved REPORT.md and Stage 6 evidence manifest.")

