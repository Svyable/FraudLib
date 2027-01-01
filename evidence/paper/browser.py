# SPDX-License-Identifier: 0BSD
"""Exercise the paper checker in a browser with invented papers only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import shutil
import sys
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2] / "docs"
API = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
PAPER = """<style>body{font:12pt serif}td{padding:0 3em}</style><h1>An invented study</h1>
<p>In the first group, 12/34 (35.3%) finished. In the second, 12 of 34 people (38%) did.</p>
<p>Scores differed, t(28) = 2.20, p = .036, but not by age, F(2, 232) = 1.12, p = .003.</p>
<p>We counted 12/34<sup>2</sup> (35%) in a footnoted row.</p>
<table><tr><td>40/50</td><td>(10%)</td></tr></table>"""
XML = """<article><front><article-meta><title-group><article-title>Invented article</article-title></title-group>
<abstract><p>Overall 5/10 (50%) replied.</p></abstract></article-meta></front><body><sec><title>Findings</title>
<p>A group effect, &#967;<sup>2</sup>(2) = 6.25, p = .30<xref ref-type="bibr">12</xref>, was reported.</p>
<table-wrap><label>Table 1</label><table><tr><td>40/50</td><td>(10%)</td></tr></table></table-wrap></sec></body>
<back><ref-list><ref>1/2 (90%)</ref></ref-list></back></article>"""

class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript"}
    def log_message(self, *args):
        pass

def main(shots=None):
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=ROOT))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p:
        chrome = shutil.which("google-chrome")
        browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        maker = browser.new_page()
        maker.set_content(PAPER)
        pdf = maker.pdf()
        maker.set_content("<svg width=90 height=90><circle r=40 cx=45 cy=45 /></svg>")
        blank = maker.pdf()
        maker.close()
        for width, height in ((320, 720), (390, 844), (1280, 900)):
            page = browser.new_page(viewport=dict(width=width, height=height))
            errors, outside = [], []
            page.on("pageerror", lambda e: errors.append(e))
            def route(r):
                url = r.request.url
                outside.append(url)
                head = {"Access-Control-Allow-Origin": "*"}
                if url.startswith(API + "search"):
                    hit = [] if "missing" in url else [dict(pmcid="PMC1234567")]
                    return r.fulfill(headers=head, content_type="application/json", body=json.dumps(dict(resultList=dict(result=hit))))
                if url == API + "PMC1234567/fullTextXML":
                    return r.fulfill(headers=head, content_type="application/xml", body=XML)
                if url == "https://example.org/paper.pdf":
                    return r.fulfill(headers=head, content_type="application/pdf", body=pdf)
                if url == "https://example.org/page":
                    return r.fulfill(headers=head, content_type="text/html", body="<p>hello")
                return r.abort()
            page.route(lambda url: not url.startswith(("http://127.0.0.1", "blob:", "data:")), route)
            page.goto(base + "paper/")
            title, status = page.locator("#results h2"), page.locator("#status")
            fits = lambda: page.evaluate("document.documentElement.scrollWidth") <= width + 1
            assert fits(), width
            if shots: page.screenshot(path=f"{shots}/start-{width}.png", full_page=True)

            page.get_by_role("button", name="Try an invented example").click()
            expect(title).to_have_text("2 results of 6 need a second look")
            expect(title).to_be_focused()
            assert fits(), width
            if shots: page.screenshot(path=f"{shots}/result-{width}.png", full_page=True)

            page.set_input_files("#file", dict(name="invented.pdf", mimeType="application/pdf", buffer=pdf))
            expect(title).to_have_text("2 results of 4 need a second look")
            expect(page.locator(".finding")).to_have_count(2)
            expect(page.locator(".finding").first).to_contain_text("The counts give 35%")
            expect(page.locator(".finding").nth(1)).to_contain_text("different sides of 0.05")
            page.set_input_files("#file", dict(name="scan.pdf", mimeType="application/pdf", buffer=blank))
            expect(title).to_have_text("No readable text was found")
            page.set_input_files("#file", dict(name="bad.pdf", mimeType="application/pdf", buffer=b"not a pdf"))
            expect(status).to_have_text("This file could not be read as a PDF.")
            assert not outside, ("files must stay on the device", outside)

            def link(value):
                page.fill("#link", value)
                page.get_by_role("button", name="Check", exact=True).click()
            link("https://doi.org/10.1234/invented.1")
            expect(title).to_have_text("1 result of 2 needs a second look")
            expect(page.locator("#results .paper")).to_have_text("Invented article")
            expect(page.locator(".finding .where")).to_have_text("Findings")
            link("10.1234/missing")
            expect(status).to_contain_text("has no record")
            link("https://example.org/paper.pdf")
            expect(title).to_have_text("2 results of 4 need a second look")
            link("https://example.org/page")
            expect(status).to_contain_text("opens a web page, not a PDF")
            link("https://example.net/blocked.pdf")
            expect(status).to_contain_text("does not let other pages read its files")
            link("nonsense")
            expect(status).to_contain_text("Enter a DOI")

            page.get_by_text("Paste the results instead").click()
            page.fill("#text", "<img src=x onerror=alert(1)> 1/2 (90%)")
            page.get_by_role("button", name="Check this text").click()
            expect(title).to_have_text("1 result of 1 needs a second look")
            assert page.locator("#results img").count() == 0
            with page.expect_download() as got:
                page.get_by_role("button", name="Save these results").click()
            saved = json.loads(Path(got.value.path()).read_text())
            assert saved["results"][0]["status"] == "mismatch"
            assert fits() and not errors, (width, errors)
            page.close()
        browser.close()
    server.shutdown()
    print("Paper checker passed at 3 widths")

if __name__ == "__main__":
    main(*sys.argv[1:2])
