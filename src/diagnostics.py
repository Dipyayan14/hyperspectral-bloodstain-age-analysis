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


def panels(scores, rows, fraction, out, projection, seed):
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
    order = np.random.default_rng(seed).permutation(len(scores))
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
    fig, ax = plt.subplots(figsize=(10,5.5))
    ax.scatter(*scores.T,s=6,color="#a3b3c4",alpha=.23,lw=0,label="SOC710 fit")
    f2 = scores.reshape(len(rows),-1,2)[[r["code"] for r in rows].index("F(2)")]
    zoom = ax.inset_axes([.46,.49,.28,.39])
    zoom.set_title("Image means", fontsize=10)
    zoom.tick_params(labelsize=8)
    zoom.margins(.35)
    zoom.grid(color="#e6ebf0")
    for data, marker, color, label in [(f2,"o","#006e79","F(2)"),(projection,"^","#c7441d","F(2k) projected")]:
        ax.scatter(*data.T,marker=marker,s=11,alpha=.32,c=color,lw=0)
        ax.scatter(*data.mean(axis=0),marker=marker,s=125,c=color,edgecolor="white",label=label)
        zoom.scatter(*data.mean(axis=0),marker=marker,s=100,c=color)
    ax.set(xlabel=f"PC1 ({fraction[0]:.1%})",ylabel=f"PC2 ({fraction[1]:.1%})")
    ax.set_title("Cross-instrument projection   /   F(2k) excluded from PCA fit",loc="left",pad=15)
    ax.legend(frameon=False)
    ax.spines[["right","top"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "projection.png",dpi=150)

    plt.close(fig)


def shape_plot(main, holdout, waves, indices, ref, out):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2,2,figsize=(12,7),sharex=True,sharey=True)
    groups = [[s for s in main if s[0]["scene"] == scene] for scene in ("F","E")]
    groups.extend([[s for s in main if s[0]["scene"] not in ("F","E")],holdout])
    for ax, group, title in zip(axes.flat,groups,["Scene F","Scene E","Scenes A–D","Separate camera"]):
        for (_, c, _, x),color in zip(group,["#006d77","#d65630","#4847a3","#ab3867","#60912f","#936017"]):
            mean = x.mean(axis=0)
            for j, section in enumerate(np.split(np.arange(len(waves)),np.flatnonzero(np.diff(indices)>1)+1)):
                ax.plot(waves[section],mean[section]/mean[ref],color=color,label=c.code if not j else None)
        ax.axvline(waves[ref],ls=":",color="#788695")
        ax.set_title(title,loc="left")
        ax.legend(frameon=False,fontsize=8,ncol=2,loc="upper left")
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y",color="#e6ebf0")
    fig.suptitle(f"Mean blood spectra relative to {waves[ref]:.2f} nm   /   Visualization only",fontsize=15)
    fig.supxlabel("Wavelength (nm)")
    fig.supylabel("Relative mean reflectance")
    fig.tight_layout()
    fig.savefig(out / "shapes.png",dpi=140)
    plt.close(fig)

