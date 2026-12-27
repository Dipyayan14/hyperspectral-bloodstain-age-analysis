"""Local browser integration test for the saved page captures."""
import socket
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
from smoke_app import FILES, ROOT, isolate

OUT=ROOT/"results/app_screenshots"
PAGES=[("Overview","Overview","overview",900),("Spectra","Blood spectra","spectra",930),
       ("Held-out predictions","Held-out predictions","predictions",1100),
       ("Validation","Validation","validation",1420),
       ("Camera","Camera comparison","camera",1180),
       ("Limitations","Limitations","limitations",980)]


def capture():
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        isolate(base)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        url=f"http://127.0.0.1:{port}"
        server=subprocess.Popen([sys.executable,"-m","streamlit","run","app/streamlit_app.py",
                                 "--server.port",str(port)],cwd=base)
        try:
            for _ in range(120):
                try:
                    with urlopen(url+"/_stcore/health",timeout=1) as response:
                        if response.status==200:
                            break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError("Test server failed to start")
            with sync_playwright() as pw:
                browser=pw.chromium.launch(channel="msedge",headless=True)
                page=browser.new_page(viewport={"width":1440,"height":930})
                page.goto(url)
                for nav,title,stem,height in PAGES:
                    page.set_viewport_size({"width":1440,"height":height})
                    if stem!="overview":
                        page.get_by_text(nav,exact=True).first.click()
                    page.get_by_role("heading",name=title,exact=True).wait_for(timeout=60000)
                    if stem=="spectra":
                        page.get_by_text("Compare with",exact=True).wait_for()
                        page.get_by_role("combobox").nth(1).click()
                        page.get_by_text("F(7)",exact=True).last.click()
                    page.get_by_role("heading",name=title,exact=True).click()
                    if stem in ("spectra","camera"):
                        page.locator(".js-plotly-plot").first.wait_for()
                    page.wait_for_timeout(1200)
                    page.wait_for_function("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
                    assert not page.locator('[data-testid=stException]').count()
                    assert page.locator("#notice").is_visible()
                    main=page.locator('[data-testid="stMain"]')
                    overflow=main.evaluate("e=>e.scrollHeight-e.clientHeight")
                    if overflow>1:
                        page.set_viewport_size({"width":1440,"height":height+overflow+20})
                        page.wait_for_timeout(500)
                    page.screenshot(path=str(OUT/(stem+".png")),animations="disabled")
                    print("Captured",stem,flush=True)
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=15)
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    assets=ROOT/"results/app_assets/manifest.json"
    manifest=json.loads(assets.read_text())
    metadata=dict(git_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                  config=manifest["config"],dataset_sha256=manifest["sha256"],assets_manifest=sha(assets),
                  input_sha256={p:sha(ROOT/p) for p in FILES},
                  screenshots={p.name:sha(p) for p in OUT.glob("*.png")})
    (OUT/"manifest.json").write_text(json.dumps(metadata,indent=2)+"\n")


if __name__=="__main__":
    capture()
