"""Stage 4 tables and figures, all derived from frozen predictions."""
import csv
import json
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np

from .validate import OUT, save, read, digest, PROTOCOLS, FAMILIES
from .stage1 import git

REG = ["RF","RBF","PLS","median_hours"]
DISPLAY = {"RF":"RandomForest","RBF":"SVR","PLS":"PLS","median_hours":"Median baseline"}
AGES = ["1–6 h","2 d","7 d","21 d"]
C = ["#087975","#d35431","#544690","#526677"]


def load(file):
    with (OUT/(file+".csv")).open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))


def regression():
    data=defaultdict(list)
    groups=[]
    for r in read("per_image"):
        if (r["task"]=="A" and r["features"]=="raw" and r["model"] in REG
                and r["protocol"] in PROTOCOLS and r["budget"]=="fixed"):
            data[r["protocol"],r["model"]].append((r["image_code"],float(r["truth"]),float(r["prediction"])))
    for protocol in PROTOCOLS:
        for model in REG:
            names,y,p=zip(*data[protocol,model])
            assert len(set(names))==13
            y,p=np.array(y),np.array(p)
            bins=np.searchsorted([6,48,168],y)
            for i,label in enumerate(AGES+["overall"]):
                use=(bins==i) if i<4 else np.ones(len(y),bool)
                groups.append(dict(protocol=protocol,model=DISPLAY[model],age_group=label,n=int(use.sum()),
                                   mae_hours=np.mean(abs(p[use]-y[use])),
                                   median_fold_error=np.exp(np.median(abs(np.log(p[use]/y[use]))))))
    save("regression",groups)
    return data,groups


def binary():
    records=load("votes")
    rows=[]
    summary=[]
    for code in sorted({r["image"] for r in records if r["protocol"]=="LOSO"}):
        values=[r for r in records if r["image"]==code and r["protocol"] in ("LOIO","LOSO")]
        assert len(values)==4
        row=dict(image=code,truth=values[0]["truth"])
        for r in values:
            prefix=r["protocol"]+"_"+r["budget"]+"_"
            for field in ("fresh_fraction","prediction","correct"):
                row[prefix+field]=r[field]
        rows.append(row)
    assert len(rows)==13
    for protocol in ("LOSO","LOIO"):
        for budget in ("fixed","all"):
            for label,scenes in [("overall","ABCDEF"),("A–D","ABCD"),("E+F","EF")]:
                subset=[r for r in records if r["protocol"]==protocol and r["budget"]==budget and r["image"][0] in scenes]
                errors=[r["image"] for r in subset if not int(r["correct"])]
                recalls=[]
                for cls in ("fresh","aged"):
                    values=[int(r["correct"]) for r in subset if r["truth"]==cls]
                    recalls.append(np.mean(values) if values else None)
                summary.append(dict(protocol=protocol,budget=budget,group=label,n=len(subset),
                                    correct=len(subset)-len(errors),accuracy=1-len(errors)/len(subset),
                                    fresh_recall=recalls[0],aged_recall=recalls[1],
                                    balanced_accuracy=np.mean(recalls) if None not in recalls else None,
                                    missed=", ".join(errors) or "None"))
    save("binary_images",rows)
    save("binary_groups",summary)
    return rows,summary


def finish(fig,name):
    fig.savefig(OUT/(name+".png"),dpi=165,bbox_inches="tight",facecolor="white")
    plt.close(fig)


def scatter(data):
    fig,axes=plt.subplots(2,2,figsize=(11,9),sharex=True,sharey=True,layout="constrained")
    fig.suptitle("Age predictions on held-out scenes",fontsize=18,weight="bold")
    for ax,m,color in zip(axes.flat,REG,C):
        ax.set_title(DISPLAY[m],loc="left",weight="bold")
        ax.set(xscale="log",yscale="log",xlim=(.7,1050),ylim=(.45,2400))
        ax.plot([.7,1050],[.7,1050],ls="--",c="#8796a3",lw=1)
        ax.set_xticks([1,3,6,24,48,168,504],["1","3","6","24","48","168","504"])
        ax.set_yticks([1,5,24,100,500,1500],["1","5","24","100","500","1500"])
        ax.grid(color="#e6ebee")
        ax.set_axisbelow(True)
        # Move crowded annotations away from the observations, without jittering data.
        labels={"F(1)":(4,-17),"A(1)":(-36,14),"C(1)":(-9,34),
                "B(1)":(8,-23),"E(1)":(14,18),"F(1a)":(26,-2),
                "F(1s)":(-19,-30),"D(1)":(6,8),"F(2)":(11,-12)}
        if m=="PLS":
            labels.update({"F(1s)":(-24,-16),"C(1)":(-6,20),"E(1)":(8,5)})
        if m=="median_hours":
            labels.update({"D(1)":(-34,-9),"E(1)":(13,-34),"B(1)":(18,-18),
                           "F(7)":(6,-15),"F(21)":(6,-15)})
        for code,true,pred in data["LOSO",m]:
            ax.scatter(true,pred,s=45,c=color,edgecolors="white",lw=.75)
            dx,dy=labels.get(code,(6,6))
            ax.annotate(code,(true,pred),xytext=(dx,dy),textcoords="offset points",fontsize=8,
                        arrowprops=dict(arrowstyle="-",lw=.5,color="#657184",shrinkB=4))
    fig.supxlabel("True age (hours, log scale)     •     Dashed line = exact prediction",fontsize=11)
    fig.supylabel("Predicted age (hours, log scale)",fontsize=11)
    finish(fig,"age_scatter")


def bars():
    rows=read("metrics")
    fig,axes=plt.subplots(1,3,figsize=(13,4.8))
    fig.subplots_adjust(top=.73,bottom=.2,wspace=.3)
    fig.text(.065,.93,"Validation protocol and apparent performance",size=17,weight="bold")
    fig.text(.065,.855,"Raw spectra   /   Image-level scores   /   Pixel split is invalid for generalization",size=11)
    values=[]
    for task,ax,title in zip("ABC",axes,["A   Regression","B   Four age bins","C   Fresh vs aged"]):
        for i,protocol in enumerate(PROTOCOLS):
            scores=[]
            for m in FAMILIES:
                r,=[r for r in rows if r["task"]==task and r["features"]=="raw" and r["level"]=="image"
                    and r["protocol"]==protocol and r["model"]==m and r["budget"]=="fixed"]
                val=float(r["mae_hours"] if task=="A" else r["balanced_accuracy"])
                values.append(dict(task=task,model=m,protocol=protocol,n_images=r["n_images"],score=val))
                scores.append(val if task=="A" else val*100)
            ax.bar(np.arange(3)+(i-1)*.25,scores,.235,color=[C[1],"#8796a8",C[0]][i],
                   label=["LEAKY (invalid)","LOIO","LOSO"][i],hatch="//" if i==0 else None,
                   edgecolor="white",lw=.3)
        ax.set_title(title,loc="left",weight="bold")
        ax.set_xticks(range(3),["PLS","SVR","RF"] if task=="A" else ["PLS-DA","SVC","RF"])
        ax.set_ylabel("MAE (hours)" if task=="A" else "Balanced accuracy (%)")
        if task!="A":
            ax.set_ylim(0,105)
        ax.grid(axis="y",color="#e6ebee")
        ax.set_axisbelow(True)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",ncol=3,frameon=False)
    fig.text(.5,.102,"Task B scores four classes for LEAKY and three represented classes for grouped validation.",
             ha="center",fontsize=9)
    save("protocol_scores",values)
    finish(fig,"protocols")


def distribution(test):
    values=np.array([float(r["balanced_accuracy"]) for r in load("null")])
    assert (values>=test["observed"]).sum()==test["at_least_observed"]
    fig,ax=plt.subplots(figsize=(9,4.7))
    fig.subplots_adjust(top=.78,bottom=.15)
    fig.text(.125,.92,"Binary RandomForest   /   LOSO permutation test",fontsize=16,weight="bold")
    fig.text(.125,.84,f"{len(values)} training-image permutations    •    One-sided p = {test['p']:.4g}")
    ax.hist(values,bins=np.arange(-.0125,1.03,.025),color="#387e87",edgecolor="white",linewidth=.4)
    ax.axvline(test["observed"],color="#bd421f",lw=2)
    ax.text(test["observed"]-.018,.9,f"Observed {test['observed']:.2%}",transform=ax.get_xaxis_transform(),
            color="#ad3717",ha="right",weight="bold")
    ax.set(xlim=(-.015,1.02),xlabel="Image-level balanced accuracy",ylabel="Permutation count")
    ax.set_axisbelow(True)
    ax.grid(axis="y",color="#e6ebee")
    finish(fig,"permutation")


def render():
    plt.rcParams.update({"axes.spines.right":False,"axes.spines.top":False})
    manifest=json.loads((OUT/"manifest.json").read_text())
    for name,sha in manifest["outputs"].items():
        assert digest(OUT/name)==sha
    test=manifest["test"]
    rows,summary=binary()
    data,stats=regression()
    scatter(data)
    bars()
    distribution(test)
    lines=[]
    add=lines.append
    def table(header,body):
        add("| "+" | ".join(header)+" |")
        add("|"+"---|"*len(header))
        for row in body:
            add("| "+" | ".join(map(str,row))+" |")
        add("")
    add("# Stage 4 closing analyses\n")
    add("All models and folds use the frozen Stage 3 design. The primary run uses 256 training pixels per image. "
        "All-pixel results are a sensitivity check. See the [run manifest](manifest.json).\n")
    add("## Binary RandomForest on raw bands\n")
    add("Each cell gives the percentage of pixels classified fresh, the image prediction and whether it was correct. "
        "Each evaluated image contributes one decision. Pixel fractions are not confidence estimates.\n")
    def cell(r,prefix):
        return f"{float(r[prefix+'_fresh_fraction']):.2%} {r[prefix+'_prediction']} " + ("✓" if r[prefix+'_correct']=="1" else "✗")
    table(["Image","True","LOSO 256","LOSO all","LOIO 256","LOIO all"],
          [[r["image"],r["truth"]]+[cell(r,p) for p in ["LOSO_fixed","LOSO_all","LOIO_fixed","LOIO_all"]] for r in rows])
    print("\n".join(lines[4:]).replace("✓","yes").replace("✗","no"))
    table(["Split","Budget","Scenes","Correct","Accuracy","Balanced accuracy","Misclassified"],
          [[r["protocol"],"256" if r["budget"]=="fixed" else "all",r["group"],
            f"{r['correct']}/{r['n']}",f"{r['accuracy']:.2%}",
            "Fresh only" if r["balanced_accuracy"] is None else f"{r['balanced_accuracy']:.2%}",r["missed"]]
           for r in summary if r["protocol"]=="LOSO" or r["group"]=="overall"])
    add("A–D contain only fresh examples. Their accuracy measures fresh recall alone. "
        "Scene E and F acquisitions share samples, so image counts overstate independent evidence.\n")
    add("## LOSO training-label permutation test\n")
    add(f"Observed image balanced accuracy was **{test['observed']:.2%}**. "
        f"In {test['n']} replicates, {test['at_least_observed']} reached or exceeded the observed score. "
        f"The one-sided Monte Carlo p-value was **{test['p']:.6f}**, using (exceedances + 1) / (replicates + 1). "
        f"The null median was {test['quantiles'][1]:.2%}.\n")
    add("Each replicate independently permuted whole training-image labels within each held-out scene fold. "
        "Class counts, pixel IDs, forest settings, tree seed and true test labels stayed fixed. Identical assignments "
        "within a fold reused deterministic predictions. The score pools image predictions across folds. "
        "This conditional test describes the training-label shuffle scheme. Shared samples, overlapping training sets "
        "and selection of this analysis after Stage 3 limit interpretation. It cannot establish performance on new donors.\n")
    add("![Permutation scores](permutation.png)\n")
    add("## Binary camera tests\n")
    add("Both images are aged. Test i trains on all SOC710 images. Test ii removes F(2). F(2k) never enters training.\n")
    table(["Test","Budget","Image","Fresh votes","Fresh fraction","Prediction"],
          [[r["protocol"],"256" if r["budget"]=="fixed" else "all",r["image"],
            r["fresh_votes"]+"/"+r["pixels"],f"{float(r['fresh_fraction']):.2%}",r["prediction"]] for r in load("camera")])
    add("## Regression on raw spectra\n")
    add("Multiplicative fold-error is exp(median(abs(log(predicted / true)))) over image predictions. "
        "A value of 1 means exact agreement. MAEs are hours. Group sizes are shown in parentheses. "
        "See [regression.csv](regression.csv) for all protocols and age-specific fold-errors.\n")
    for protocol in ["LOSO","LOIO","LEAKY_INVALID"]:
        add("### "+protocol+"\n")
        body=[]
        for m in REG:
            part=[r for r in stats if r["protocol"]==protocol and r["model"]==DISPLAY[m]]
            body.append([DISPLAY[m],f"{part[-1]['median_fold_error']:.3f}×"]+[f"{r['mae_hours']:.2f}" for r in part])
        table(["Model","Fold-error"]+[f"{r['age_group']} ({r['n']})" for r in part],body)
    add("![Age prediction scatter](age_scatter.png)\n")
    add("## Protocol comparison\n")
    add("LEAKY shares images across training and testing. Its scores are invalid for generalization. "
        "The grouped four-class results omit F(2) because the 2-day class is absent from its training folds.\n")
    add("![Protocol comparison](protocols.png)\n")
    (OUT/"results.md").write_text("\n".join(lines),encoding="utf-8")
    manifest["analysis_commit"]=git("rev-parse","HEAD")
    manifest["analysis_outputs"]={p.name:digest(p) for p in OUT.iterdir() if p.suffix in (".png",".csv",".md")}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__=="__main__":
    render()

