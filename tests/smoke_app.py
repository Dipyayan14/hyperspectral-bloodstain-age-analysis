"""Exercise the app in an isolated directory containing only runtime files."""
import csv
import json
import shutil
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FILES=["app/streamlit_app.py","app/style.css",".streamlit/config.toml","REPORT.md",
       "results/stage4/binary_images.csv","results/stage4/camera.csv","results/stage3/distances.csv",
       "results/stage4/protocols.png","results/stage4/permutation.png","results/stage4/age_scatter.png"]


def isolate(folder):
    for rel in FILES:
        (folder/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/rel,folder/rel)
    shutil.copytree(ROOT/"results/app_assets",folder/"results/app_assets")
    assert not (folder/"data").exists()


def smoke():
    from streamlit.testing.v1 import AppTest
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        isolate(base)
        at=AppTest.from_file(str(base/"app/streamlit_app.py"),default_timeout=60).run()
        def check():
            assert not at.exception, [e.message for e in at.exception]
            assert any("Research prototype. Not forensic evidence." in e.proto.body for e in at.get("html"))
            assert not at.get("file_uploader")
        check()
        abstract=(base/"REPORT.md").read_text(encoding="utf-8").split("## Abstract\n")[1].split("<!-- sources -->")[0].strip()
        assert at.radio[0].value=="Overview"
        assert all(s in [e.value for e in at.markdown] for s in abstract.split("\n\n"))
        at.radio[0].set_value("Spectra").run()
        check()
        data=json.loads((base/"results/app_assets/spectra.json").read_text())
        for code in data:
            at.selectbox[0].set_value(code).run()
            check()
            assert len(at.get("plotly_chart"))==1
        at.selectbox[1].set_value("F(2k)").run()
        at.toggle[1].set_value(True).run()
        at.toggle[0].set_value(False).run()
        check()
        for page in at.radio[0].options[2:]:
            at.radio[0].set_value(page).run()
            check()
            print(page,flush=True)
            if page=="Held-out predictions":
                with (base/"results/stage4/binary_images.csv").open() as f:
                    rows=list(csv.DictReader(f))
                for choice in at.selectbox[0].options:
                    at.selectbox[0].set_value(choice).run()
                    check()
                    key=choice.replace(" 256","_fixed").replace(" all","_all")+"_correct"
                    expected=sum(int(r[key]) for r in rows)
                    assert any(f"{expected} / {len(rows)}" in e.proto.body for e in at.get("html"))
            elif page=="Camera":
                assert len(at.get("plotly_chart"))==1
            elif page=="Validation":
                assert len(at.get("imgs"))==3
            elif page=="Limitations":
                text=(base/"REPORT.md").read_text(encoding="utf-8").split("## Limitations\n")[1].split("\n## ")[0].split("<!-- sources -->")[0].strip()
                assert text==at.markdown[-1].value
        print("PASS: six pages, all previews and protocols, no raw files")


if __name__=="__main__":
    smoke()
