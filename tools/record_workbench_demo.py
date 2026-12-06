"""Record the unchanged local workbench and retain the raw video and API outputs."""
from pathlib import Path
import json
import time
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build/presentation-demo-faithful-20261205"
OUT = ROOT / "archive/presentation_versions/2026-12-06/demo-faithful"


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900},
                                      record_video_dir=str(BUILD / "raw"),
                                      record_video_size={"width": 1440, "height": 900})
        page = context.new_page()
        start = time.perf_counter()
        events = []
        errors = []
        outputs = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        def mark(name):
            events.append(dict(name=name, time=round(time.perf_counter() - start, 3),
                               scroll_y=page.evaluate("window.scrollY")))
            print(events[-1], flush=True)
        page.goto("http://127.0.0.1:8010/capture?lang=en", wait_until="networkidle")
        page.wait_for_function("document.getElementById('connection').textContent.includes('connected')")
        page.locator(".sample-card").nth(4).wait_for()
        mark("initial")
        page.screenshot(path=str(OUT / "01-sample-selection.png"))
        page.wait_for_timeout(2500)
        mark("first_click")
        with page.expect_response(lambda r: r.url.endswith("/captures") and r.request.method == "POST", timeout=120000) as response:
            page.locator(".sample-card").nth(4).click()
        assert response.value.status == 200, response.value.text()
        outputs.append(response.value.json())
        page.locator("#busy").wait_for(state="hidden", timeout=120000)
        page.locator("#decision-result").wait_for()
        page.wait_for_timeout(400)
        mark("first_ready")
        page.screenshot(path=str(OUT / "02-first-analysis.png"), full_page=True)
        print("FIRST", page.locator("#decision-title").inner_text(), flush=True)
        page.wait_for_timeout(5500)
        page.locator("#run-retake").scroll_into_view_if_needed()
        mark("second_ready")
        page.screenshot(path=str(OUT / "03-second-input.png"))
        page.wait_for_timeout(1500)
        mark("second_click")
        with page.expect_response(lambda r: r.url.endswith("/captures") and r.request.method == "POST", timeout=120000) as response:
            page.locator("#run-retake").click()
        assert response.value.status == 200, response.value.text()
        outputs.append(response.value.json())
        page.locator("#busy").wait_for(state="hidden", timeout=120000)
        page.wait_for_timeout(400)
        mark("second_done")
        page.screenshot(path=str(OUT / "04-two-photo-result.png"), full_page=True)
        page.wait_for_timeout(5000)
        page.locator("#comparison-panel").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        mark("comparison")
        page.screenshot(path=str(OUT / "05-comparison.png"))
        page.wait_for_timeout(5000)
        mark("end")
        video = page.video
        bounds = page.evaluate("Object.fromEntries(['sample-panel','capture-panel','photos','decision-result','decision-title','triage-box','quality-details','comparison-panel','run-retake'].map(id=>{const e=document.getElementById(id),r=e.getBoundingClientRect();return [id,{x:r.x,y:r.y+window.scrollY,width:r.width,height:r.height}]}))")
        context.close()
        video.save_as(str(BUILD / "workbench-raw.webm"))
        browser.close()
        assert not errors, errors
        result = dict(url="http://127.0.0.1:8010/capture?lang=en", sample_id="refocus",
                      viewport=[1440, 900], events=events, bounds=bounds, browser_errors=errors,
                      raw_video=".build/presentation-demo-faithful-20261205/workbench-raw.webm",
                      interface_changes=False, outputs=outputs)
        (BUILD / "recording.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        (OUT / "recording-summary.json").write_text(json.dumps({k: v for k, v in result.items() if k != 'outputs'}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
