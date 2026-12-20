"""Optional UI smoke test using an isolated MOCK API, not the research engine.

Requires preinstalled Python Playwright and a trusted local Chromium executable.
Run npm run build, then:
    python tests/browser_fixture.py /absolute/path/to/chromium
"""
from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Fixture(SimpleHTTPRequestHandler):
    runs = []

    def reply(self, data, status=200):
        payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/api/models":
            self.reply({"models": [{"id": "r01", "title": "Fixture model"}]})
        elif self.path == "/api/history":
            self.reply({"history": self.runs})
        elif self.path == "/api/evidence":
            self.reply({"evidence": [{"title": "<em>Fixture only</em>", "classification": "assumption"}]})
        else:
            super().do_GET()

    def do_POST(self):
        assert self.path == "/api/run"
        inputs = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert set(inputs) == {"station", "seed", "steps", "scale"}
        assert 8 <= inputs["steps"] <= 256 and 0.25 <= inputs["scale"] <= 2
        if inputs["seed"] == 9:
            self.reply({"code": "fixture_refusal"}, 422)
            return
        response = {
            "station": inputs["station"], "classification": "synthetic_fixture",
            "series": {"repair": [inputs["scale"] * i / 8 for i in range(8)]},
            "metrics": {"uncertainty": 0.125},
            "limitations": ["Mock data; this is not the research backend."],
            "receipt": {"id": f"fixture-{len(self.runs)}"},
            "guardian": {"decision": "fixture-only", "physical_intervention": False},
        }
        self.runs.append({"title": f"Local fixture run {len(self.runs) + 1}"})
        self.reply(response)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("chromium", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent / "dist"
    assert (root / "index.html").is_file(), "Run npm run build first"
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Fixture, directory=str(root)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as harness:
            browser = harness.chromium.launch(executable_path=str(args.chromium.resolve(strict=True)), headless=True,
                                               args=["--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width": 390, "height": 844}, accept_downloads=True)
            external = []
            page.on("request", lambda req: external.append(req.url) if not req.url.startswith((url, "blob:"+url)) else None)
            page.goto(url)
            assert page.get_by_role("navigation").get_by_role("button").count() == 9
            page.get_by_text("<em>Fixture only</em>", exact=True).wait_for()
            assert not page.locator("em").count()
            assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
            page.get_by_label("Steps").fill("7")
            page.get_by_role("button", name="Run local experiment").click()
            page.get_by_role("alert").get_by_text("8 to 256", exact=False).wait_for()
            assert not Fixture.runs
            page.get_by_label("Steps").fill("8")
            page.get_by_role("button", name="Run local experiment").click()
            page.get_by_text("Local fixture run 1", exact=True).wait_for()
            page.get_by_role("img", name="repair over simulation ticks").wait_for()
            page.get_by_text("Guardian admission evidence").click()
            page.get_by_text('"decision": "fixture-only"', exact=False).wait_for()
            page.get_by_role("button", name="Pin as comparison baseline").click()
            page.get_by_label("Dimensionless scale").fill("2")
            page.get_by_role("button", name="Run local experiment").click()
            page.get_by_text("Local fixture run 2", exact=True).wait_for()
            page.locator("polyline.baseline").wait_for()
            with page.expect_download() as capture:
                page.get_by_role("button", name="Export run JSON").click()
            data = json.loads(capture.value.path().read_text())
            assert data["station"] == "r01" and data["receipt"]["id"] == "fixture-1"
            page.get_by_label("Seed").fill("9")
            page.get_by_role("button", name="Run local experiment").click()
            page.get_by_role("alert").get_by_text("HTTP 422", exact=False).wait_for()
            assert len(Fixture.runs) == 2
            assert page.get_by_role("heading", name="Last run: Cellular Regeneration").is_visible()
            assert not external, external
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    print("PASS: built client mobile-layout/browser flow with a synthetic fixture HTTP API")


if __name__ == "__main__":
    main()
