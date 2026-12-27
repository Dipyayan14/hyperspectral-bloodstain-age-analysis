"""Render Stage 3 tables from saved results, without refitting."""
import csv
import json
from pathlib import Path

OUT = Path("results/stage3")


def read(name):
    with (OUT / (name+".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def render():
    log=json.loads((OUT/"manifest.json").read_text())
    rows=read("metrics")
    gaps=read("scene_gaps")
    shuffle=read("shuffle_distribution")
    sensitivity=read("sensitivity")
    camera=read("camera")
    lines=[]
    add=lines.append
    def table(header, body):
        add("| "+" | ".join(header)+" |")
        add("|"+"---|"*len(header))
        for row in body:
            add("| "+" | ".join(map(str,row))+" |")
        add("")
    def num(n):
        return f"{float(n):.4f}"
    def bounds(r,stem):
        return f"{num(r[stem+'_lo'])} to {num(r[stem+'_hi'])}"
    def find(**kwargs):
        match=[r for r in rows if all(r[k]==v for k,v in kwargs.items())]
        assert len(match)==1,kwargs
        return match[0]
    add("# Stage 3 baseline results\n")
    add(f"Generated from [run metadata](manifest.json) at source revision `{log['git_commit']}`. "
        "See the [analysis plan](../../STAGE3.md) for model and scoring definitions.\n")
    add("**LOSO is primary. Intervals from 13 images or fewer are wide and unstable.** "
        "The image intervals resample held-out image predictions, stratified by true class for classification. "
        "The cluster intervals resample complete scenes. Neither refits models. Singleton classes and constant "
        "predictions can produce collapsed intervals. LEAKY results are invalid for generalization.\n")
    add("Each table reports pooled image scores. Positive deterioration means worse performance under LOSO. "
        "For regression this is LOSO minus LOIO in hours. For classification it is LOIO minus LOSO in balanced accuracy units. "
        "The shuffled RF control shows its median and empirical 5th–95th percentiles across image-label permutations.\n")
    for task,title in zip("ABC",["A · Log-age regression","B · Four age classes","C · Fresh versus aged"]):
        add("## "+title+"\n")
        score="mae_hours" if task=="A" else "balanced_accuracy"
        field="mae" if task=="A" else score
        add(("Lower MAE in hours is better." if task=="A" else "Higher balanced accuracy is better.")+"\n")
        if task=="B":
            add("No held-out 2-day image can be scored in honest validation. The primary feature sets therefore measure "
                "recall across three observed classes. The red-edge subset also loses the 21-day class from scoring. "
                "These scores do not establish four-class generalization.\n")
        body=[]
        for gap in gaps:
            if gap["task"]!=task or gap["budget"]!="fixed":
                continue
            f,m=gap["features"],gap["model"]
            def row(protocol):
                return find(budget="fixed",task=task,features=f,model=m,protocol=protocol,level="image")
            r=row("LOSO")
            body.append([f,m,r["n_images"],num(r[score]),bounds(r,field),bounds(r,"scene_"+field),
                         num(gap["LOIO"]),num(gap["deterioration"]),num(row("LEAKY_INVALID")[score])]+
                         ([num(r["median_fold_mae"])] if task=="A" else []))
        table(["Inputs","Model","Images","LOSO","95% image","95% scene","LOIO","Deterioration","LEAKY invalid"]+
              (["Median fold MAE"] if task=="A" else []),body)
        add("### Shuffled training labels\n")
        table(["Inputs","Protocol","Seeds","Median","5th–95th"],[
            [r["features"],r["protocol"],r["n"],num(r["median"]),num(r["q05"])+" to "+num(r["q95"])]
            for r in shuffle if r["task"]==task])
        add("### Raw-band training budget sensitivity\n")
        table(["Family","LOIO fixed","LOIO all","LOSO fixed","LOSO all"],
              [[r["model"],num(r["fixed_LOIO"]),num(r["LOIO"]),num(r["fixed_LOSO"]),num(r["LOSO"])]
               for r in sensitivity if r["task"]==task])
        add("### Camera check on raw spectra\n")
        if task=="B":
            add("Test ii has no 2-day class in training. Both images are skipped.\n")
        table(["Budget","Test","Model","Image","Observed","Predicted"],
              [[r["budget"],r["protocol"],r["model"],r["image_code"],r["truth"],
                num(r["prediction"]) if task=="A" else r["prediction"]]
               for r in camera if r["task"]==task and r["features"]=="raw"])
    add("## Scene dominance check\n")
    add("This predicts scene, not age. LOIO is restricted to held-out images from E and F. LOSO cannot predict an unseen scene label.\n")
    table(["Protocol","Model","Level","Images","Balanced accuracy"],
          [[r["protocol"],r["model"],r["level"],r["n_images"],num(r["balanced_accuracy"])] for r in rows if r["task"]=="scene"])
    add("## Exploratory red-edge coverage\n")
    add("Masking is nonrandom. It removes slopes touching the excluded wavelength gap and masks whole images "
        "when their mean slope peaks there. The surviving pixels are a selected subset. No replacement, imputation or "
        "missingness indicator is used. Each eligible image requires at least 128 valid pixels in its training draw "
        "or held-out sample as applicable. See [fold counts](coverage.csv) and [all exclusions](skipped.csv).\n")
    table(["Image","Valid draw","Valid held-out","Masked","Dropped"],
          [[r["image_code"],r["valid_train"] or "external",r["valid_held_out"],f"{float(r['masking_rate']):.2%}",r["dropped"]]
           for r in read("edge_coverage")])
    add("## Full-spectrum distances\n")
    table(["First","Second","Euclidean distance"],[[r["first"],r["second"],num(r["euclidean_113"])] for r in read("distances")])
    add("The [metrics table](metrics.csv) contains secondary pixel scores, confusion matrices and per-seed results. "
        "See [per-image predictions](per_image.csv), [fold scores](per_fold.csv), [all camera predictions](camera.csv), "
        "[pre-repeat ranking](sensitivity_selection.csv) and [PLS component choices](pls_components.csv).")
    (OUT/"results.md").write_text("\n".join(lines)+"\n",encoding="utf-8")


if __name__=="__main__":
    render()
