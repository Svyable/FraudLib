"""Exercise the static site on localhost with Chromium. Run from repository root."""
import csv
import os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright


def check(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 850})
    page.set_default_timeout(7000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/docs/reports/")
    page.wait_for_selector("article")

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width

    def count(n):
        assert page.inner_text("#count").split()[0] == str(n), page.inner_text("#count")
        fits()

    count(836)
    assert "2.3 points" in page.inner_text("#story")
    page.click('[data-case="cost"]')
    assert "$12,878" in page.inner_text("#story")
    assert "$12,486" in page.inner_text("#costbox")
    fits()
    page.click('[data-cost="1"]')
    assert "0.135691–0.135704" in page.inner_text("#costbox")
    assert "$1747.5446" in page.inner_text("#costbox")
    fits()
    page.click('[data-case="time"]')
    for i, k in enumerate([30, 5, 7, 17, 12]):
        page.click(f'[data-period="{i}"]')
        assert f"{k} hypothetical" in page.inner_text("#sensitivity")
        fits()
    page.click('[data-case="joint"]')
    assert "+3.6" in page.inner_text("#paired")
    page.click('[data-outcome="1"]')
    assert "+0.8" in page.inner_text("#paired")
    fits()
    page.click('#story [data-trial="NCT00066690"]')
    count(13)
    page.click("#next")
    assert page.locator("article").count() == 3
    page.click("#prev")
    page.click("#clear")
    for value, n in [("shared",31), ("unresolved",8), ("UpdateIn",4), ("ErratumIn",53),
                     ("notices",57)]:
        page.select_option("#group", value)
        count(n)
    page.fill("#search", "30087988")
    count(1)
    page.locator('[data-mark="27458945"]').check()
    page.reload()
    page.wait_for_selector("article")
    page.select_option("#group", "read")
    count(1)
    assert page.locator('[data-mark="27458945"]').is_checked()
    page.click("#openPlan")
    count(364)
    with page.expect_download() as download:
        page.click("#export")
    with download.value.path().open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({r["PMID"] for r in rows}) == 364
    tasks = {t for r in rows for t in r["Eligible tasks"].split(" | ")}
    assert len(tasks) == 424 and "notice/27458945" in tasks
    page.fill("#search", "xyz-not-a-match")
    count(0)
    assert page.is_disabled("#export")
    assert not errors, errors
    page.close()
    print("All interactions passed at width", width)


with ThreadingHTTPServer(("127.0.0.1", 0), SimpleHTTPRequestHandler) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        b = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        for w in [320, 390, 1280]:
            check(b, w)
        b.close()
    server.shutdown()
