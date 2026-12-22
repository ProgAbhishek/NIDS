"""Exercise the built dashboard, Vite proxy, FastAPI, model and SQLite together."""
import csv
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import uvicorn
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]

# Use the project's preview configuration, changing only the target port.
PREVIEW = """
import { preview } from 'vite'
const server = await preview({preview: {
  port: 0, proxy: {'/api/': {target: process.argv[1]}}
}})
console.log('READY ' + server.resolvedUrls.local[0])
"""


def exercise(page, url, hosted=False):
    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def navigate(name):
        page.get_by_role("link", name=name, exact=True).click()

    def export(name):
        with page.expect_download() as event:
            button(name).click()
        return event.value.path().read_bytes()

    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(15000)
    page.goto(url)
    expect(page.get_by_text("API connected", exact=True)).to_be_visible()
    assert page.request.get(url + "api/history").json() == []

    navigate("Analyze flow")
    with page.expect_response(url + "api/predict") as response:
        button("Analyze flow").click()
    single = response.value.json()
    expect(page.get_by_role("status")).to_contain_text(single["prediction"])

    navigate("Batch scan")
    template = export("Download template")
    upload = page.get_by_label("Flow CSV")
    upload.set_input_files({"name": "bad.csv", "mimeType": "text/csv", "buffer": b"id,label\n1,0"})
    expect(page.get_by_role("alert")).to_contain_text("42")
    expect(button("Run scan")).to_be_disabled()

    # Reuse the downloaded example, so both batch scores must match the single result.
    header, row = template.splitlines()
    fields = next(csv.reader([header.decode("utf-8-sig")]))
    assert len(fields) == 42
    upload.set_input_files({"name": "flows.csv", "mimeType": "text/csv",
                            "buffer": b"\n".join([header, row, row])})
    with page.expect_response(url + "api/predict/batch") as batch:
        button("Run scan").click()
    assert batch.value.ok
    expect(page.locator("tbody tr")).to_have_count(2)
    results = list(csv.DictReader(export("Export CSV").decode().splitlines()))
    assert [r["record"] for r in results] == ["1", "2"]
    assert all(float(r["attack_score"]) == single["attack_score"] for r in results)

    navigate("History")
    page.reload()
    expect(page.locator("tbody tr")).to_have_count(3)
    history = list(csv.DictReader(export("Export CSV").decode().splitlines()))
    assert [r["id"] for r in history] == ["3", "2", "1"]
    assert all(r["prediction"] == single["prediction"] for r in history)
    assert set(history[0]).isdisjoint(fields)
    saved = page.request.get(url + "api/history").json()
    if hosted:
        assert saved == []
        visitor = page.context.browser.new_page()
        visitor.goto(url + "#history")
        expect(visitor.get_by_text("API connected", exact=True)).to_be_visible()
        expect(visitor.get_by_text("Your predictions will appear here", exact=False)).to_be_visible()
        visitor.close()
    else:
        assert [str(row["id"]) for row in saved] == [r["id"] for r in history]

    # Simulate a connection loss without stopping the user's services.
    pattern = "**/api/model/info"
    page.route(pattern, lambda route: route.abort())
    button("Refresh dashboard").click()
    expect(page.get_by_role("alert")).to_contain_text("last loaded data")
    expect(page.locator("tbody tr")).to_have_count(3)
    page.unroute(pattern)
    button("Refresh dashboard").click()
    expect(page.get_by_text("API connected", exact=True)).to_be_visible()
    expect(page.get_by_role("alert")).to_have_count(0)
    assert not errors, errors
    print("Phase 10 passed: single flow, CSV validation, batch, exports, history and recovery.")


def check_browser(url, hosted):
    with sync_playwright() as playwright:
        channel = os.getenv("NIDS_BROWSER", "msedge" if os.name == "nt" else "chromium")
        browser = playwright.chromium.launch(channel=channel)
        try:
            exercise(browser.new_page(), url, hosted)
        finally:
            browser.close()


def run(directory):
    # Select the database before FastAPI creates its application.
    os.environ["NIDS_HISTORY_DB"] = str(directory / "test.sqlite3")
    sys.path.insert(0, str(ROOT))
    from backend.main import app

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        target = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError("Test API failed to start")
            if os.getenv("NIDS_HOSTED") == "1":
                check_browser(target + "/", True)
                return
            with subprocess.Popen(
                ["node", "--input-type=module", "-e", PREVIEW, target],
                cwd=ROOT / "frontend", stdout=subprocess.PIPE, text=True,
            ) as vite:
                try:
                    line = next((s for s in vite.stdout if s.startswith("READY ")), None)
                    if not line:
                        raise RuntimeError("Vite preview failed. Build the frontend first.")
                    check_browser(line.split()[1], False)
                finally:
                    vite.terminate()
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        run(Path(directory))
