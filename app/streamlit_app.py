"""Read-only viewer. No cube, experiment code or model is loaded here."""
import csv
import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
ASSETS = RESULTS / "app_assets"
STAGE4 = RESULTS / "stage4"
PAGES = ["Overview","Spectra","Held-out predictions","Validation","Camera","Limitations"]
TITLE = "Hyperspectral Bloodstain Age Analysis: A Leave-Scene-Out Validation Study"
WARNING = "Research prototype. Not forensic evidence."
st.set_page_config(page_title=TITLE,layout="wide")
st.html(Path(__file__).with_name("style.css"))
st.html(f'<div id="notice" role="note">{WARNING}</div>')
st.html(f'<div class="brand">{TITLE}<small>HYPERBLOOD</small></div>')
page=st.radio("Page",PAGES,horizontal=True,label_visibility="collapsed",key="nav")


def rows(file):
    with file.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def label(code):
    return "F(2k) · separate camera" if code=="F(2k)" else code


def intro(title,text):
    st.title(title,anchor=False)
    st.html(f'<div class="sub">{text}</div>')


def table(headers,body):
    st.html('<div class="grid"><table><thead><tr>'+''.join(f'<th>{h}</th>' for h in headers)
            +'</tr></thead><tbody>'+''.join(body)+'</tbody></table></div>')


def spectra_plot(codes,normalize=False,height=365):
    import plotly.graph_objects as go
    fig=go.Figure()
    for code,color,fill in zip(codes,["#9a2349","#007c78"],["rgba(154,35,73,.13)","rgba(0,124,120,.12)"]):
        rec=spectra[code]
        nm,ids=rec["nm"],rec["indices"]
        denom=rec["mean"][min(range(len(nm)),key=lambda i:abs(nm[i]-800))] if normalize else 1
        boundaries=[0]+[i for i in range(1,len(ids)) if ids[i]!=ids[i-1]+1]+[len(ids)]
        for start,end in zip(boundaries,boundaries[1:]):
            x=nm[start:end]
            means=[v/denom for v in rec["mean"][start:end]]
            std=[v/denom for v in rec["std"][start:end]]
            for sign in (-1,1):
                fig.add_scatter(x=x,y=[m+sign*d for m,d in zip(means,std)],mode="lines",
                                fill="tonexty" if sign==1 else None,fillcolor=fill,
                                line_width=0,showlegend=False,hoverinfo="skip",legendgroup=code)
            fig.add_scatter(x=x,y=means,customdata=std,mode="lines",line=dict(color=color,width=2.5),
                            name=label(code),legendgroup=code,showlegend=start==0,
                            hovertemplate="%{x:.1f} nm · %{y:.3f} ± %{customdata:.3f}<extra>%{fullData.name}</extra>")
    for target in (542,578):
        w=min(spectra[codes[0]]["nm"],key=lambda x:abs(x-target))
        fig.add_vline(x=w,line_color="#686c76",line_dash="dot",line_width=1)
        fig.add_annotation(x=w,y=.98,yref="paper",showarrow=False,xanchor="right" if target==542 else "left",
                           text=f"{w:.1f} nm",font_size=11)
    fig.update_layout(template="plotly_white",height=height,paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",margin=dict(t=32,b=6,l=6,r=20),
                      font=dict(family="Segoe UI, sans-serif",size=13,color="#495260"),
                      legend=dict(orientation="h",y=1.03,x=0,yanchor="bottom"),
                      xaxis=dict(title="Wavelength (nm)",range=[390,1020],showgrid=False),
                      yaxis=dict(title="Relative reflectance" if normalize else "Normalized reflectance",
                                 gridcolor="#e6e5e4",rangemode="tozero"),hovermode="x")
    st.plotly_chart(fig,theme=None,width="stretch",config={"displayModeBar":False,"scrollZoom":False})


if page in ("Spectra","Camera"):
    spectra=json.loads((ASSETS/"spectra.json").read_text())


def report_section(heading):
    report=(ROOT/"REPORT.md").read_text(encoding="utf-8")
    return report.split("## "+heading+"\n",1)[1].split("\n## ",1)[0].split("<!-- sources -->")[0].strip()


if page=="Overview":
    intro("Overview","Leave-one-scene-out validation (LOSO) tests performance on a scene excluded from training.")
    abstract=report_section("Abstract").split("\n\n")
    with st.container(key="headline"):
        st.markdown(abstract[0])
    left,right=st.columns(2,gap="large")
    with left:
        st.subheader("Where prediction failed",anchor=False)
        st.markdown(abstract[1])
    with right:
        st.subheader("Limits on interpretation",anchor=False)
        st.markdown(abstract[2])
    st.divider()
    st.caption("Explore the spectra and held-out votes above. Validation shows the recorded experiments. Camera isolates the instrument comparison.")
elif page=="Spectra":
    intro("Blood spectra","Compare annotated blood across images. Shading shows one standard deviation across pixels.")
    left,right=st.columns([.38,.62],gap="large")
    with left:
        code=st.selectbox("Image",list(spectra),format_func=label)
        rec=spectra[code]
        show=st.toggle("Blood mask · class 1",value=True)
        path=ASSETS/(rec["stem"]+("_overlay.png" if show else "_rgb.png"))
        st.image(str(path),width="stretch")
        camera="separate camera" if rec["external"] else "SOC710"
        st.html(f'<div class="note"><span class="dot"></span>{rec["pixels"]:,} blood pixels &nbsp; · &nbsp; {camera} &nbsp; · &nbsp; {len(rec["nm"])} bands</div>')
        st.caption("Pseudo-RGB · "+" / ".join(f"{w:.1f}" for w in rec["rgb_nm"])+" nm")
    with right:
        compare=st.selectbox("Compare with",["None"]+[c for c in spectra if c!=code],format_func=label)
        norm=st.toggle("Normalize near 800 nm · visualisation only")
        spectra_plot([code]+([] if compare=="None" else [compare]),norm)
        st.caption("Pixel spectra are divided by their medians. Gaps show excluded bands. Shading represents pixel variation, not prediction uncertainty.")

elif page=="Held-out predictions":
    intro("Held-out predictions","Binary RandomForest · Raw bands · The vertical line marks the 50% fresh-vote threshold.")
    a,b=st.columns([.38,.62])
    choice=a.selectbox("Validation protocol",["LOSO 256","LOSO all","LOIO 256","LOIO all"])
    data=rows(STAGE4/"binary_images.csv")
    prefix=choice.replace(" 256","_fixed").replace(" all","_all")+"_"
    correct=sum(int(r[prefix+"correct"]) for r in data)
    b.html(f'<div class="stat"><b>{correct} / {len(data)}</b> images correct</div>')
    body=[]
    for r in data:
        ok=r[prefix+"correct"]=="1"
        v=float(r[prefix+"fresh_fraction"])
        flag='<span class="good">✓ Correct</span>' if ok else '<span class="miss">✕ Incorrect</span>'
        style="" if ok else "bad"
        body.append(f"""<tr class="{style}"><td><b>{r['image']}</b></td><td>{r['truth'].title()}</td>
        <td class="bar"><div class="track"><div class="fill" style="width:{100*v}%"></div></div></td>
        <td>{v:.2%}</td><td>{r[prefix+'prediction'].title()}</td><td>{flag}</td></tr>""")
    table(["Image","True class","Fresh votes &nbsp; · &nbsp; 50% line","Fraction","Prediction","Result"],body)
    st.caption("Aged images are correct when the bar is below the line; fresh images when it is above.")
    st.caption("LOSO holds out a scene. LOIO holds out an image. The training budget is 256 or all eligible pixels per training image. Vote fractions measure agreement among pixels.")

elif page=="Validation":
    intro("Validation","Grouped evaluation holds out whole images or scenes. The leaky pixel split is invalid for generalization.")
    st.image(str(STAGE4/"protocols.png"),width="stretch")
    st.image(str(STAGE4/"permutation.png"),width="stretch")
    st.caption("Labels were permuted across whole training images within each scene fold. Indicative only: the 13 images come from 3 blood samples, E and F share stains, and the test is post hoc.")
    st.image(str(STAGE4/"age_scatter.png"),width="stretch")
    st.markdown("**RandomForest summary for the older age groups**")
    st.write("Regression did not achieve usable age estimation: aged images are predicted roughly 2-6x too young, and early-image error is no better than the median baseline. Log axes make errors look smaller than they are.")
    st.caption("The range summarizes the 7- and 21-day group medians. The 2-day image was closer. Individual errors vary, and PLS also overestimated some ages.")

elif page=="Camera":
    intro("Camera comparison","Both F(2) and F(2k) (separate camera) are aged. The separate camera was excluded from every fit.")
    a,b=st.columns([.6,.4],gap="large")
    with a:
        st.subheader("Mean blood spectra",anchor=False)
        spectra_plot(["F(2)","F(2k)"],height=310)
        st.caption("Each curve uses the wavelengths supplied in its image header. Shading shows one standard deviation across blood pixels.")
    with b:
        st.subheader("Full-spectrum distances",anchor=False)
        table(["Pair","Distance"],[f"""<tr><td>{label(r['first'])} ↔ {label(r['second'])}</td>
              <td>{float(r['euclidean_113']):.4f}</td></tr>""" for r in rows(RESULTS/"stage3/distances.csv")])
        st.caption("Euclidean distances between image means on the 113 matched bands. No additional interpolation.")
    st.subheader("Camera tests",anchor=False)
    body=[]
    for r in rows(STAGE4/"camera.csv"):
        train="All SOC710 images" if r["protocol"]=="camera_i" else "Without F(2)"
        budget="256" if r["budget"]=="fixed" else "All"
        body.append(f"""<tr><td>{train}</td><td>{budget}</td><td>{label(r['image'])}</td>
        <td>{r['fresh_votes']} / {r['pixels']}</td><td>{float(r['fresh_fraction']):.2%}</td>
        <td>{r['prediction'].title()}</td></tr>""")
    table(["Training set","Training pixels / image","Test image","Fresh votes","Fresh fraction","Prediction"],body)
    st.markdown(report_section("Camera shift"))

else:
    intro("Limitations","Scope of the evidence and known failure cases")
    section=report_section("Limitations")
    with st.container(key="limits"):
        st.markdown(section)
