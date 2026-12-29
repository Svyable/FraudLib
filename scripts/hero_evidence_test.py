# SPDX-License-Identifier: 0BSD
"""Focused homepage evidence panel regression against the authored Pages artifact."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil
import sys
from playwright.sync_api import sync_playwright, expect

def check_keyboard_button_roundtrip(browser, origin, width):
    """Use the already focused control, never locator.press (which can refocus it)."""
    context = browser.new_context(viewport={"width":width,"height":850},
                                  is_mobile=width<500,has_touch=width<500,
                                  reduced_motion="no-preference")
    page = context.new_page()
    page.goto(origin,wait_until="load")
    assert not page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    carousel = page.locator("#findings-carousel")
    track = carousel.locator("#findings-track")
    status = carousel.locator("#findings-position")
    previous = carousel.get_by_role("button",name="Previous finding")
    following = carousel.get_by_role("button",name="Next finding")
    initial = status.inner_text()

    def focused_and_visible(button):
        expect(button).to_be_focused()
        # The existing document smooth-scrolls a newly focused lower control into view.
        expect(button).to_be_in_viewport(ratio=1)
        box = button.bounding_box()
        assert box is not None and box["width"]>0 and box["height"]>=43
        assert 0<=box["x"] and box["x"]+box["width"]<=width+1
        assert 0<=box["y"] and box["y"]+box["height"]<=851
        assert button.evaluate("el=>el.matches(':focus-visible')"), (width,"keyboard focus ring")
        assert button.evaluate("el=>getComputedStyle(el).outlineStyle!=='none'"), (width,"visible focus outline")

    def travel(button,direction):
        button.focus()
        focused_and_visible(button)
        steps=0
        while button.is_enabled():
            old = status.inner_text()
            before = track.evaluate("el=>el.scrollLeft")
            # Alternate keyboard activation keys without refocusing the control.
            page.keyboard.press("Enter" if steps%2==0 else "Space")
            expect(status).not_to_have_text(old)
            after = track.evaluate("el=>el.scrollLeft")
            assert (after-before)*direction>0, (width,before,after)
            focused_and_visible(button)
            steps+=1
            assert steps<=5, (width,"endpoint never reached")
        assert steps>0
        expect(button).to_be_disabled()
        focused_and_visible(button)
        end = track.evaluate("el=>el.scrollLeft")
        last = status.inner_text()
        for key in ("Enter","Space"):
            page.keyboard.press(key)
            page.wait_for_timeout(250)
            assert abs(track.evaluate("el=>el.scrollLeft")-end)<=1
            expect(status).to_have_text(last)
            focused_and_visible(button)

    travel(following,1)
    expect(status).to_contain_text("5 of 5")
    travel(previous,-1)
    expect(status).to_have_text(initial)
    assert track.evaluate("el=>el.scrollLeft")<=1
    context.close()
    print(f"PASS: focused keyboard controls retain visible focus at both endpoints, normal motion, {width}px")

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs").resolve()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        origin = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as playwright:
            chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
            browser = playwright.chromium.launch(executable_path=chrome) if chrome else playwright.chromium.launch()
            for width in (320, 390, 1280):
                context = browser.new_context(viewport={"width":width,"height":850}, is_mobile=width<500, has_touch=width<500, reduced_motion="reduce")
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
                # Keep the existing investigation lead and board intact; the findings carousel and
                # source overview follow in the same DOM, visual and keyboard order.
                carousel = page.locator("#findings-carousel")
                track = carousel.locator("#findings-track")
                carousel_status = carousel.locator("#findings-position")
                previous = carousel.get_by_role("button",name="Previous finding")
                following = carousel.get_by_role("button",name="Next finding")
                expect(carousel.get_by_role("heading",name="Five checks. Different outcomes.")).to_be_visible()
                expect(carousel.locator(".finding-card")).to_have_count(5)
                assert page.evaluate("""document.querySelector('.hero.lead').nextElementSibling===document.querySelector('#findings-carousel') &&
                    document.querySelector('#findings-carousel').nextElementSibling===document.querySelector('.evidence-hero') &&
                    document.querySelector('.evidence-hero').nextElementSibling.classList.contains('board')""")
                lb, cb, pb = lead.bounding_box(), carousel.bounding_box(), panel.bounding_box()
                assert lb["y"]<850 and lead.locator(".ledger").bounding_box()["y"]<850
                assert lb["y"]+lb["height"]-1<=cb["y"]<lb["y"]+lb["height"]+50
                assert cb["y"]+cb["height"]-1<=pb["y"]<cb["y"]+cb["height"]+50
                assert abs(lb["x"]-cb["x"])<=1 and abs(cb["x"]-pb["x"])<=1
                assert track.evaluate("(el)=>el.scrollWidth>el.clientWidth")
                expect(previous).to_be_disabled()
                expect(following).to_be_enabled()
                for kind, label, dest, source in [
                    ("conditional","Conditional arithmetic bound","censoring.html","https://doi.org/10.1056/NEJMoa1504030"),
                    ("discrepancy","Reproduced reporting discrepancy","#wave3","https://doi.org/10.1371/journal.pone.0042895"),
                    ("corrected","Documented correction","#cancer-review","https://pmc.ncbi.nlm.nih.gov/articles/PMC6859923/"),
                    ("authority","External authoritative finding","#trace","https://www.govinfo.gov/content/pkg/FR-2024-06-04/html/2024-12167.htm"),
                    ("lead","Screening lead · interpretation open","#actin","https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0026615#pone-0026615-g001"),
                ]:
                    card = carousel.locator(f'.finding-card[data-finding="{kind}"]')
                    expect(card.locator(".finding-kind")).to_have_text(label)
                    expect(card.locator("a").nth(0)).to_have_attribute("href",dest)
                    expect(card.locator("a").nth(1)).to_have_attribute("href",source)
                    for link in card.locator("a").all():
                        if width<500:
                            assert link.bounding_box()["height"]>=43
                if width<500:
                    assert previous.bounding_box()["height"]>=43 and following.bounding_box()["height"]>=43
                initial = carousel_status.inner_text()
                following.click()
                expect(carousel_status).not_to_have_text(initial)
                expect(previous).to_be_enabled()
                assert track.evaluate("(el)=>el.scrollLeft")>0
                track.focus()
                track.press("End")
                expect(following).to_be_disabled()
                expect(carousel_status).to_contain_text("5 of 5")
                track.press("Home")
                expect(previous).to_be_disabled()
                expect(carousel_status).to_have_text(initial)
                track.press("ArrowRight")
                expect(previous).to_be_enabled()
                track.press("ArrowLeft")
                expect(previous).to_be_disabled()
                expect(carousel_status).to_have_text(initial)
                carousel.locator('.finding-card[data-finding="conditional"] a').first.click()
                expect(page).to_have_url(origin+"censoring.html")
                expect(page.get_by_role("heading",name="Who left the risk set?")).to_be_visible()
                page.goto(origin,wait_until="load")
                assert page.evaluate("document.documentElement.scrollWidth")<=width+1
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
                print(f"PASS: evidence hero, taxonomy, findings carousel, keyboard navigation, source links and destinations at {width}px")
                check_keyboard_button_roundtrip(browser, origin, width)
            browser.close()
        server.shutdown()

if __name__=="__main__":
    main()
