"""Exploratory PCA. Never reuse these fitted axes for validation."""
import numpy as np


def pca(values):
    center = values.mean(axis=0)
    centered = values - center
    eigenvalues, axes = np.linalg.eigh(centered.T @ centered)
    components = axes[:, -2:][:, ::-1].copy()
    # Fix the arbitrary orientation of each eigenvector for repeatable plots.
    for col in components.T:
        if col[np.argmax(abs(col))] < 0:
            col *= -1
    fraction = eigenvalues[-2:][::-1] / eigenvalues.sum()
    return centered @ components, center, components, fraction


def panels(scores, rows, fraction, out):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    scenes = [r["scene"] for r in rows]
    ages = np.array([float(r["age_hours"]) for r in rows])
    bins = np.searchsorted([6, 48, 168], ages, side="left")
    palettes = [
        (scenes, sorted(set(scenes)), ["#01796f","#cc5528","#754eba","#b13467","#2574b7","#a17705"]),
        (bins, ["1–6 h","2 d","7 d","21 d"], ["#3056a0","#138469","#d7870c","#ad355b"])
    ]
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.1), sharex=True, sharey=True)
    fig.subplots_adjust(left=.075, right=.98, top=.78, bottom=.13, wspace=.09)
    fig.text(.075,.92,"Blood spectra by scene and age",size=19,weight="bold",color="#18354a")
    fig.text(.075,.86,"SOC710   /   Same pixels and axes in both views   /   White outlines mark image means",
             size=11,color="#455b70")
    order = np.random.default_rng(0).permutation(len(scores))
    for ax, title, (groups, labels, palette) in zip(axes, ["Scene","Age"], palettes):
        colors = [palette[labels.index(g) if title == "Scene" else g] for g in groups]
        pixel_colors = np.repeat(colors,len(scores)//len(rows))
        ax.scatter(*scores[order].T,c=pixel_colors[order],s=5,alpha=.23,linewidths=0)
        ax.scatter(*scores.reshape(len(rows),-1,2).mean(axis=1).T,c=colors,
                   edgecolors="white",linewidths=1.1,s=75,zorder=3)
        handles = [Line2D([],[],marker="o",lw=0,color=c,label=l) for l,c in zip(labels,palette)]
        ax.legend(handles=handles,ncol=len(labels),frameon=False,loc="lower center",
                  bbox_to_anchor=(.5,1),handletextpad=.15,columnspacing=.75,borderaxespad=0)
        ax.set_xlabel(f"PC1 ({fraction[0]:.1%})")
        ax.spines[["right","top"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(color="#e6ebf0")
    axes[0].set_ylabel(f"PC2 ({fraction[1]:.1%})")
    fig.savefig(out / "pca.png",dpi=150)
    plt.close(fig)
