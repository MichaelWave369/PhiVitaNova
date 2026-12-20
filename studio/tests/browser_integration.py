"""Optional real-browser smoke test against built PhiVitaNova and the actual local engine."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import argparse
import json
import sys

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from phivitanova.observatory import create_server
from phivitanova.replay import replay


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chromium",type=Path)
    opts=parser.parse_args()
    with TemporaryDirectory() as tmp, create_server(0,Path(tmp)/"case.sqlite",ROOT/"studio/dist") as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        url=f"http://127.0.0.1:{server.server_port}/"
        try:
            with sync_playwright() as harness:
                browser=harness.chromium.launch(executable_path=str(opts.chromium.resolve()),headless=True,
                                               args=["--disable-dev-shm-usage"])
                page=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True)
                external=[]
                page.on("request",lambda r: external.append(r.url) if not r.url.startswith((url,"blob:"+url)) else None)
                page.goto(url)
                assert page.get_by_role("navigation").get_by_role("button").count()==9
                assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
                with page.expect_response(lambda r:r.url==url+"api/run") as event:
                    page.get_by_role("button",name="Run local experiment").click()
                assert event.value.status==200
                page.get_by_role("img",name="damaged over simulation ticks",exact=True).wait_for()
                with page.expect_download() as export:
                    page.get_by_role("button",name="Export run JSON").click()
                result=json.loads(export.value.path().read_text())
                assert result["station"]=="r01" and "damaged" in result["series"]
                assert not result["guardian"]["physical_intervention_allowed"]
                assert page.request.get(url+"api/history").json()["history"][-1]["receipt"]==result["receipt"]
                assert replay(export.value.path())["exact_result_match"]
                page.reload()
                page.get_by_text("Local experiment history",exact=False).first.wait_for(timeout=5000)
                assert len(page.request.get(url+"api/history").json()["history"])==1
                assert not external,external
                browser.close()
        finally:
            server.shutdown()
            thread.join(3)
    print("Passed: 390px Chromium, live loopback engine, synthetic plot, export/replay, history, and no external requests.")


if __name__=="__main__": main()
