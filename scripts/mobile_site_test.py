# SPDX-License-Identifier: 0BSD
"""Smoke-test the exact static artifact, including narrow touch viewports.

Run against a locally prepared Pages folder: python scripts/mobile_site_test.py DIRECTORY
Requires Playwright and its installed Chromium (or Chrome on PATH).
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil
import sys
from playwright.sync_api import sync_playwright, expect

PAGES = ['network.html', '', 'tables.html', 'observatory.html']

def check_page(page, url, path, width):
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.goto(url + path)
    page.wait_for_load_state("networkidle")
    assert page.evaluate("document.documentElement.clientWidth") == width
    if page.evaluate("document.documentElement.scrollWidth") > width + 1:
        print(page.evaluate("""[...document.querySelectorAll('body *')].filter(n=>!n.closest('.scroll')&&(n.getBoundingClientRect().right>innerWidth+1||n.scrollWidth>n.clientWidth+1)).slice(0,12).map(n=>[n.tagName,n.id,n.className,n.getBoundingClientRect().right])"""))
    assert page.evaluate("document.documentElement.scrollWidth") <= width + 1, (path, width, "document overflow")
    if path == "network.html":
        expect(page.locator("#graph")).to_contain_text("Human Performance Laboratory")
        expect(page.locator("#range")).to_contain_text("CAD 0.00 – CAD 999,090.00")
        page.locator('[data-do="all"][data-i="1"]').click()
        page.locator("#outside").uncheck()
        expect(page.locator("#range")).to_have_text("CAD 999,090.00")
        page.locator('[data-kind="paper"]',has_text="42418366").click()
        expect(page.locator("#inspector")).to_contain_text("PJT-178168")
        page.locator('[data-do="follow"]').click()
        expect(page.locator("#context")).to_contain_text("Following")
        page.locator("#reset").click()
        for key in ("ukri","nhmrc","nih","cihr"):
            page.select_option("#agency",key)
            expect(page.locator("#map")).to_contain_text(key.upper())
        page.select_option("#agency","")
        page.select_option("#mode","notice")
        page.locator('[data-kind="paper"]',has_text="Reinstatement").first.click()
        expect(page.locator("#inspector")).to_contain_text("Reinstatement")
        page.locator('[data-do="record"]').first.click()
        page.locator('[data-do="trace"]').first.click()
        expect(page.locator("#inspector")).to_contain_text("Reinstatement")
        page.locator('[data-tab="notices"]').click()
        page.select_option("#nature", "Correction")
        page.fill("#nquery", "Canada")
        page.locator('[data-tab="methods"]').click()
        expect(page.locator("#methods")).to_contain_text("Australian BioCommons")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        assert not errors,errors
        return
    if path == "observatory.html":
        page.locator("nav button", has_text="Follow-up").click()
        expect(page.locator("#out")).to_contain_text("13 remain apart")
        page.select_option("#reviewView", "funding")
        expect(page.locator("#out")).to_contain_text("$8,467,644.53")
        expect(page.locator("#out")).to_contain_text("$2,458,547,128")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.select_option("#reviewView", "variance")
        expect(page.locator("#out")).to_contain_text("599 distinct records")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.locator("nav button", has_text="Checks").click()
        expect(page.locator("#tally")).to_contain_text("415")
        page.select_option("#tol", "1")
        expect(page.locator("#tally")).to_contain_text("89")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.locator("nav button", has_text="Connections").click()
        page.select_option("#links", "both")
        assert page.locator("tbody tr").count() == 19
        page.fill("#q", "37458272")
        page.locator("tbody button").first.click()
        expect(page.locator("#detail")).to_contain_text("34,332,513.83")
        expect(page.locator("#detail")).to_contain_text("14 distinct")
        page.locator("#detail button", has_text="PI ").first.click()
        expect(page.locator("#detail")).to_contain_text("Shared NIH investigator")
        page.locator(".close button").click()
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.locator("nav button", has_text="Funding").click()
        page.locator("button", has_text="PMID 38840027").click()
        expect(page.locator("#detail")).to_contain_text("Application 10411880")
        page.locator("#detail button", has_text="R01AG052510").click()
        expect(page.locator("#detail")).to_contain_text("16,840,572")
        page.locator(".close button").click()
        page.locator("button", has_text="NCT04124614").click()
        expect(page.locator("#detail")).to_contain_text("9,934,374.44")
        page.locator(".close button").click()
        page.select_option("#fmode", "awards")
        page.select_option("#scope", "ptr")
        expect(page.locator("#out")).to_contain_text("117,326,213")
        page.locator("nav button", has_text="Countries").click()
        page.select_option("#yr", "2019")
        page.fill("#q", "Japan")
        page.locator("tbody button").first.click()
        page.locator("dialog button", has_text="View all subfields").click()
        expect(page.locator("#country")).to_have_value("JP")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        assert not errors, errors
        return
    if path == "record.html":
        check_reference(page, path, width)
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1, (path, width, "overflow after controls")
        return
    footer = page.locator("footer a.liblib-link")
    expect(footer).to_be_visible()
    expect(footer).to_have_attribute("href", "https://svyable.github.io/LibLib/")
    expect(footer).to_have_text("Explore LibLib ↗")
    assert footer.bounding_box()["height"] >= 43
    links = page.locator("header nav a, .nav nav a")
    assert links.count() >= 3
    for link in links.all():
        expect(link).to_be_visible()
        if width < 500:
            assert link.bounding_box()["height"] >= 43, link.inner_text()
    if path in REFERENCE_PAGES:
        check_reference(page, path, width)
    elif path == "":
        page.locator('[data-example="ok"]').click()
        expect(page.locator("#verdict")).to_have_text("Compatible under assumptions")
        page.locator('[data-example="bad"]').click()
        expect(page.locator("#verdict")).to_have_text("Inconsistent under assumptions")
        page.locator('[data-example="rule"]').click()
        expect(page.locator("#verdict")).to_have_text("Depends on the rounding rule")
    else:
        page.locator('[data-example="forced"]').click()
        expect(page.locator("#result")).to_have_attribute("data-kind","compatible")
        expect(page.locator("#witness")).to_be_visible()
        page.locator('[data-example="bad"]').click()
        expect(page.locator("#verdict")).to_have_text("Individually valid; jointly impossible")
        page.locator('[name="capAB"]').fill("1")
        expect(page.locator("#budgetStatus")).to_have_text("Within stated allowance")
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth") <= width + 1, (path, width, "overflow after controls")

REFERENCE_PAGES = ['guides.html', 'methods.html', 'claims.html', 'corrections.html', 'cite.html', 'record.html']

def check_reference(page, path, width):
    if path == "record.html":
        expect(page.locator("#sort")).to_have_value("n")
        expect(page.locator("#result thead")).to_contain_text("95% interval")
        page.evaluate("location.hash='fl-c04'")
        expect(page.locator("#fl-c04")).to_contain_text("Ordinary explanations")
        expect(page.locator("#fl-c04 a", has_text="Status and replies")).to_have_attribute("href", "corrections.html#FL-C04")
        return
    page.keyboard.press("Tab")
    expect(page.locator(".skip")).to_be_focused()
    expect(page.locator("h1")).to_have_count(1)
    if path == "guides.html":
        expect(page.locator("#answers")).to_be_hidden()
        page.locator("summary").click()
        expect(page.locator("#answers")).to_contain_text("27 percent")
    if path == "cite.html":
        expect(page.locator("#live tbody tr")).to_have_count(7)
        expect(page.locator("pre + button").first).to_be_visible()
    if path == "corrections.html":
        expect(page.locator("#status ~ .entry")).to_have_count(7)

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs").resolve()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as playwright:
            chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
            browser = playwright.chromium.launch(executable_path=chrome) if chrome else playwright.chromium.launch()
            for width in (320, 390, 1280):
                context = browser.new_context(viewport={"width":width,"height":850}, is_mobile=width<500, has_touch=width<500)
                for path in PAGES + REFERENCE_PAGES:
                    page = context.new_page()
                    check_page(page, f"http://127.0.0.1:{server.server_port}/", path, width)
                    page.close()
                    print(f"PASS: {path or 'home'} at {width}px")
                context.close()
            browser.close()
        server.shutdown()

if __name__ == "__main__":
    main()
