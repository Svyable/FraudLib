# SPDX-License-Identifier: 0BSD
"""Focused homepage evidence panel regression against the authored Pages artifact."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil
import sys
from playwright.sync_api import sync_playwright, expect

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs").resolve()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        origin = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as playwright:
            chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
            browser = playwright.chromium.launch(executable_path=chrome) if chrome else playwright.chromium.launch()
            for width in (320, 390, 1280):
                context = browser.new_context(viewport={"width":width,"height":850}, is_mobile=width<500, has_touch=width<500)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(origin, wait_until="load")
                panel = page.locator(".evidence-hero")
                expect(panel.get_by_role("heading",name="Research integrity at scale.")).to_be_visible()
                for count in ("41,605,223","333,580","219,319","35,070","167"):
                    expect(panel.get_by_text(count, exact=True)).to_be_visible()
                expect(panel).to_contain_text("not misconduct prevalence")
                expect(panel).to_contain_text("not confirmed discrepancies")
                expect(panel).to_contain_text("A reinstatement is not itself a determination")
                for status in ("Screening lead","Reproduced discrepancy","Source-documented research error","Explained or cleared","Externally established misconduct","Unverified","Source checked","Reproduced computation","Conditional Lean proof","Not known","Response or concern","Correction or retraction","Reinstatement"):
                    expect(panel.get_by_text(status, exact=True)).to_be_visible()
                for axis in ("01 / Finding kind","02 / Verification strength","03 / Editorial disposition"):
                    expect(panel.get_by_role("heading",name=axis)).to_be_visible()
                expect(panel).to_contain_text("Research error is not a fraud finding")
                expect(panel).to_contain_text("must not be inferred from one another")
                expect(panel.get_by_text("Pinned data", exact=True)).to_have_attribute("href",
                    "https://github.com/Svyable/FraudLib/blob/f80772c7c5bf615537eb76ce9d6205a4895d93bb/coverage.json")
                expect(panel.get_by_text("Replay receipt", exact=True)).to_have_attribute("href",
                    "https://github.com/Svyable/FraudLib/actions/runs/52586791475")
                for link in panel.locator("a").all():
                    expect(link).to_be_visible()
                    if width<500:
                        assert link.bounding_box()["height"]>=43, link.inner_text()
                assert page.evaluate("document.documentElement.scrollWidth")<=width+1
                lead = page.locator("main > .hero.lead")
                expect(lead.get_by_role("heading",name="Follow the evidence.")).to_be_visible()
                expect(lead.locator(".ledger")).to_be_visible()
                # Keep the investigations hero intact, with the aggregate evidence next in DOM and geometry.
                assert page.evaluate("""document.querySelector('.hero.lead').nextElementSibling===document.querySelector('.evidence-hero') &&
                    document.querySelector('.evidence-hero').nextElementSibling.classList.contains('board')""")
                lb, pb = lead.bounding_box(), panel.bounding_box()
                assert lb["y"]<850 and lead.locator(".ledger").bounding_box()["y"]<850
                assert lb["y"]+lb["height"]-1<=pb["y"]<lb["y"]+lb["height"]+50
                assert abs(lb["x"]-pb["x"])<=1
                expect(page.get_by_role("link",name="Action leaderboard ↗")).to_be_visible()
                # Follow both actual local destinations and verify the intended landing headings.
                page.locator(".evidence-hero-actions a.primary").click()
                expect(page).to_have_url(origin+"record.html")
                expect(page.get_by_role("heading",name="Where the record changed")).to_be_visible()
                page.goto(origin,wait_until="load")
                page.locator(".evidence-hero").get_by_text("Search PubMed coverage",exact=True).click()
                expect(page).to_have_url(origin+"pubmed-index.html")
                expect(page.locator("#status")).to_be_visible()
                assert not errors,errors
                context.close()
                print(f"PASS: evidence hero, source links, mobile tap targets and destinations at {width}px")
            browser.close()
        server.shutdown()

if __name__=="__main__":
    main()
