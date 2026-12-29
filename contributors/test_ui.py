"""Browser regression for benchmark coverage/identification bounds; no private inputs."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import shutil
from playwright.sync_api import sync_playwright, expect


def check_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "benchmark overflows"


def open_benchmark(page, url):
    page.goto(url)
    expect(page.locator("#main")).to_contain_text("Separate leaderboards")
    page.get_by_role("button", name="Benchmark", exact=True).click()
    expect(page.locator('[data-tab="benchmark"]')).to_have_attribute("aria-pressed", "true")
    return page.locator("#main")


def main():
    docs = Path(__file__).resolve().parents[1] / "docs"
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(docs))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as playwright:
            chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
            browser = playwright.chromium.launch(executable_path=chrome) if chrome else playwright.chromium.launch()
            url = f"http://127.0.0.1:{server.server_port}/contributors.html"
            for width in (320, 390, 1280):
                page = browser.new_page(viewport={"width":width,"height":850},is_mobile=width<500,has_touch=width<500)
                errors = []
                page.on("pageerror",lambda error: errors.append(error))
                main = open_benchmark(page,url)
                expect(main).to_contain_text("138,809 / 415,417")
                expect(main).to_contain_text("276,608 missing pairs")
                expect(main).to_contain_text("missing is not negative")
                expect(main).to_contain_text("Full-frame identification bounds")
                expect(main).to_contain_text("0.02%–99.95%")
                expect(main).to_contain_text("not statistical confidence intervals")
                expect(main).to_contain_text("All is the aggregate of the four categories")
                assert main.locator("meter").count() == 6
                expect(main.locator("meter").first).to_have_attribute("aria-label","All observed pair coverage")
                check_overflow(page)
                page.get_by_role("button",name="Contributors",exact=True).click()
                expect(main).to_contain_text("Separate leaderboards")
                assert not errors, errors
                page.close()
                print(f"PASS: actual benchmark at {width}px")

            # Missing-only frame, and a deliberately inconsistent aggregate.
            for invalid in (False,True):
                page = browser.new_page(viewport={"width":320,"height":850})
                zero = dict(TP=0,FP=0,FN=0,TN=0,missing=2)
                bench = dict(All={**zero,"missing":3} if invalid else zero,Category=zero)
                data = dict(benchmark=bench,items=[],withdrawals=[])
                page.route("**/credits.json",lambda route:route.fulfill(content_type="application/json",body=json.dumps(data)))
                main = open_benchmark(page,url)
                if invalid:
                    expect(main).to_contain_text("Benchmark unavailable")
                    assert main.locator("meter").count() == 0
                else:
                    expect(main).to_contain_text("Observed: Unavailable")
                    expect(main).to_contain_text("0.00%–100.00% (if defined; some completions undefined)")
                    check_overflow(page)
                page.close()
            browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
