# SPDX-License-Identifier: 0BSD
"""Smoke-test the exact static artifact, including narrow touch viewports.

Run against a locally prepared Pages folder: python scripts/mobile_site_test.py DIRECTORY
Requires Playwright and its installed Chromium (or Chrome on PATH).
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright, expect

PAGES = ['calibration/', 'monitor.html', 'world.html', 'portfolio.html', 'colonies/', 'sim2/', 'recovery.html', 'review.html', 'pubmed-index.html', 'pubmed.html', 'network.html', '', 'tables.html', 'observatory.html']


def check_once(locator, name):
    style = locator.evaluate("""e => {
        const c = getComputedStyle(e);
        return [c.animationName, c.animationDuration, c.animationIterationCount];
    }""")
    assert style[0] == name and style[2] == "1", style
    assert style[1].endswith("s") and 0 < float(style[1][:-1]) < 5, style

def check_off(locator):
    assert locator.evaluate("e => getComputedStyle(e).animationName") == "none"

def check_home_motion(page, width):
    mark = page.locator("header .brand img")
    expect(mark).to_be_visible()
    assert mark.evaluate("e => e.complete && e.naturalWidth > 0")
    expect(page.locator(".evidence-motif")).to_be_visible()
    trace = page.locator(".evidence-trace")
    check_once(trace, "evidence-trace")
    page.emulate_media(reduced_motion="reduce")
    check_off(trace)
    expect(page.locator(".evidence-motif")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
    page.emulate_media(reduced_motion="no-preference")

def check_mark_motion(browser, url):
    page = browser.new_page(reduced_motion="no-preference")
    try:
        page.goto(url + "mark.svg")
        trace = page.locator(".lens-trace")
        check_once(trace, "lens-scan")
        page.emulate_media(reduced_motion="reduce")
        check_off(trace)
        assert page.locator("svg").count() == 1
    finally:
        page.close()

def check_page(page, url, path, width):
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    if path == "pubmed-index.html":
        import gzip, hashlib, json
        raw = bytes([0,0,7,0]) + bytes(199996)
        shot = dict(active=1, date="2026-01-29", through=1334, articles=1,
                    abstracts=1, testable=1, roles=dict(retracted=0, retraction_notice=0,
                    corrected=0, erratum=0, concern=0, concern_notice=0),
                    events=dict(articles=1, books=0, replaced=0, removed=0, within=1, outside=0))
        coverage = dict(format=1, width=100000, latest=shot, baseline=shot, snapshots=[shot],
                        blocks={"0":hashlib.sha256(raw).hexdigest(),"1":"bad"},run="1")
        def route_index(route):
            headers = {"Access-Control-Allow-Origin":"*"}
            if route.request.url.endswith("coverage.json"):
                route.fulfill(body=json.dumps(coverage),headers=headers,content_type="application/json")
            else:
                route.fulfill(body=gzip.compress(raw),headers=headers,content_type="application/octet-stream")
        page.route("https://raw.githubusercontent.com/Svyable/FraudLib/pubmed-index-26/*",route_index)
    page.goto(url + path)
    page.wait_for_load_state("networkidle")
    assert page.evaluate("document.documentElement.clientWidth") == width
    if page.evaluate("document.documentElement.scrollWidth") > width + 1:
        print(page.evaluate("""[...document.querySelectorAll('body *')].filter(n=>!n.closest('.scroll')&&(n.getBoundingClientRect().right>innerWidth+1||n.scrollWidth>n.clientWidth+1)).slice(0,12).map(n=>[n.tagName,n.id,n.className,n.getBoundingClientRect().right])"""))
    assert page.evaluate("document.documentElement.scrollWidth") <= width + 1, (path, width, "document overflow")
    if path == "":
        check_home_motion(page, width)
    if path == "calibration/":
        import json, subprocess
        expect(page.locator("#headline")).to_contain_text("0.5000%")
        expect(page.locator(".matrix i.on")).to_have_count(10)
        expect(page.locator("#details")).to_contain_text("16.0504%")
        page.fill('[name="threshold"]', "4")
        expect(page.locator("#save")).to_be_disabled()
        expect(page.locator("#details")).to_be_empty()
        page.get_by_text("One million checks", exact=True).click()
        expect(page.locator("#headline")).to_contain_text("0.0073%")
        expect(page.locator(".matrix i")).to_have_count(160)
        page.click('[data-mode="anytime"]')
        expect(page.locator("#headline")).to_contain_text("5 / 103")
        page.click('[data-mode="precision"]')
        expect(page.locator("#headline")).to_contain_text("9.0164%")
        page.get_by_text("No flags", exact=True).click()
        expect(page.locator("#headline strong")).to_have_text("undefined")
        page.click('[data-mode="review"]')
        expect(page.locator("#headline")).to_contain_text("16 / 20")
        expect(page.locator("tr.selected")).to_have_count(2)
        with page.expect_download() as event:
            page.click("#save")
        receipt = event.value.path()
        assert json.loads(receipt.read_text())["output"]["selected"] == [2, 3]
        subprocess.run(["node", "scripts/replay-calibration.cjs", str(receipt)], check=True)
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        print(f"PASS: calibration at {width}px")
        return
    if path == "monitor.html":
        import json
        expect(page.locator("#hits")).to_contain_text("matches", timeout=30000)
        page.fill("#query", "056d84691")
        page.locator("#options button").first.click()
        expect(page.locator("#detail")).to_contain_text("Karolinska")
        page.click("#subscribe")
        expect(page.locator("#subscribe")).to_have_text("Unsubscribe")
        page.reload()
        expect(page.locator("#subscribe")).to_have_text("Unsubscribe", timeout=30000)
        expect(page.locator("#detail a[href='feeds/056d84691.atom']")).to_have_count(1)
        if width == 1280:
            # Exercise a later publication while the page is open without sending an alert.
            def simulate(route):
                payload = dict(schema=1,registry="2.17",checked="2099-01-01T12:00:00.000Z",
                    since="2026-12-28",rolesAt=dict(date="2026-12-29"),fixed="2026-12-29",
                    meta={},warnings=[],topics=["056d84691"],paused=[],history=[],records=[],
                    events=[dict(key="056d84691",id="fixture",at="2099-01-01T12:00:00.000Z",
                        type="Added to index",after=dict(label="test notice",url="https://example.org/"),
                        before=None,**{"from":"2026-12-29"})])
                route.fulfill(json=payload)
            page.route("**/monitor.gz",simulate)
            page.route("**/monitor-version.json",simulate)
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            expect(page.locator("#detail")).to_contain_text("test notice")
            page.get_by_text("Mark 1 read",exact=True).click()
            expect(page.locator("#detail")).to_contain_text("0 unread")
        page.click("#subscribe")
        expect(page.locator("#subscribe")).to_have_text("Watch on this device")
        assert page.evaluate("localStorage.getItem('FraudLib.monitor.v1')") is None
        page.click('a[href="#identities"]')
        page.click("#identities [data-id-example]")
        expect(page.locator("#identities [data-id-summary]")).to_contain_text("publisher-authenticated")
        expect(page.locator("#identities [data-id-result]")).to_contain_text("Author position")
        assert page.evaluate("document.documentElement.scrollWidth") <= width+1
        page.click('a[href="#accountability"]')
        page.fill("#accountability input[type=search]","056d84691")
        expect(page.locator("#accountability")).to_contain_text("anonymous reporting")
        assert page.evaluate("document.documentElement.scrollWidth") <= width+1
        page.click('a[href="#exposure"]')
        expect(page.locator("#exposure .ex-status")).to_contain_text("awards", timeout=30000)
        page.select_option("#exposure .ex-feed","ukri")
        page.fill("#exposure .ex-search","MR/L012618/1")
        expect(page.locator("#exposure .ex-list")).to_contain_text("Correction")
        assert page.evaluate("document.documentElement.scrollWidth") <= width+1
        with page.expect_download() as file:
            page.click("#exposure .ex-export")
        assert any(x['eventId']==8073 for x in json.loads(file.value.path().read_text())['records'])
        page.click('a[href="#references"]')
        expect(page.locator("#references")).to_contain_text("matching notices", timeout=30000)
        page.fill("#references input","absent-fixture-000")
        expect(page.locator("#references")).to_contain_text("0 matching notices")
        assert page.evaluate("document.documentElement.scrollWidth") <= width+1
        assert not errors, errors
        return
    if path == "world.html":
        import json
        probe = width == 1280 and os.environ.get("GITHUB_ACTIONS") == "true"
        expect(page.locator("#q")).to_be_visible(timeout=30000)
        expect(page.locator("#coverage")).to_contain_text("153,858")
        page.fill("#q", "https://ror.org/03vek6s52")
        expect(page.locator(".pick")).to_have_count(1)
        page.locator(".pick").first.click()
        expect(page.locator("#record")).to_contain_text("Harvard University")
        expect(page.locator("#record")).to_contain_text("55,450")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        if probe:
            page.click("#fetchOrg")
            expect(page.locator("#fetchOrg")).to_be_enabled(timeout=50000)
            print("Live OpenAlex browser check", "returned records" if
                  "records with both identifiers" in page.inner_text("#live") else "inconclusive")
        def mock_oa(route):
            org = {"id":"https://openalex.org/I136199984","ror":"https://ror.org/03vek6s52"}
            reply = org if "/institutions/" in route.request.url else {"meta":{"count":0},"results":[]}
            route.fulfill(json=reply, headers={"Access-Control-Allow-Origin":"*"})
        page.route("https://api.openalex.org/**", mock_oa)
        page.click("#fetchOrg")
        expect(page.locator("#live")).to_contain_text("0 records with both identifiers")
        with page.expect_download() as download:
            page.click("#saveOrg")
        assert json.loads(download.value.path().read_text())["organization"]["id"] == "03vek6s52"
        page.click('.modes a[href="#directory"]')
        expect(page.locator("#q")).to_be_visible()
        page.fill("#q", "")
        page.select_option("#sample", "updates")
        if page.locator(".pick").count():
            page.locator(".pick").first.click()
            expect(page.locator("#record")).to_contain_text("PubMed")
            if page.locator("#newLabels").count():
                page.locator('#newLabels a[href^="#changes/"]').first.click()
                expect(page.locator("#pmid")).to_be_visible()
                assert page.input_value("#pmid").isdigit()
                expect(page.locator("#changeRows summary").first).to_be_visible()
            page.click('.modes a[href="#directory"]')
            expect(page.locator("#q")).to_be_visible()
        page.select_option("#sample", "repair")
        page.locator(".pick").first.click()
        expect(page.locator("#articles .event").first).to_be_visible()
        page.locator('#articles a[href^="#orcid/"]').first.click()
        expect(page.locator("#doi")).to_be_visible()
        assert page.input_value("#doi").startswith("10.") and not page.input_value("#oid")
        page.locator("#examples button").last.click()
        expect(page.locator("#answer")).to_contain_text("Authentication asserted")
        expect(page.locator('#answer a[href^="#org/"]').first).to_be_visible()
        page.fill("#oid", "0000-0001-6566-5061")
        page.click("#local")
        expect(page.locator("#answer")).to_contain_text("check digit")
        page.locator("#examples button").first.click()
        if probe:
            page.click("#remote")
            expect(page.locator("#answer")).not_to_contain_text("Checking the DOI", timeout=25000)
            label = page.locator("#answer b")
            print("Live Crossref browser check", label.inner_text() if label.count() else "inconclusive")
        seen = []
        def mock_crossref(route):
            seen.append(route.request.url)
            work = {"DOI":"10.7554/eLife.64719","author":[{"ORCID":"0000-0001-6566-5060"},
                    {"ORCID":"0000-0002-1431-7581","authenticated-orcid":True}]}
            route.fulfill(json={"message":work}, headers={"Access-Control-Allow-Origin":"*"})
        page.route("https://api.crossref.org/**", mock_crossref)
        page.click("#remote")
        expect(page.locator("#answer")).to_contain_text("without confirmed authentication")
        assert seen and all("0000-" not in u for u in seen)
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.click('.modes a[href="#changes"]')
        page.select_option("#interval", "0")
        expect(page.locator("#balance")).to_contain_text("152 gains")
        expect(page.locator("#changeRows .transition")).to_have_count(10)
        if page.locator("#changeRows summary").count():
            page.locator("#changeRows summary").first.click()
            expect(page.locator('#changeRows a[href^="#org/"]').first).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.select_option("#direction","loss")
        expect(page.locator("#nRows")).to_contain_text("0 changed")
        page.select_option("#role","0")
        expect(page.locator("#nRows")).to_contain_text("26 changed")
        page.locator("#trend button").first.click()
        expect(page.locator("#point")).to_contain_text("2026-01-29")
        with page.expect_download() as download:
            page.click("#saveHistory")
        assert len(json.loads(download.value.path().read_text())["comparison"]["changes"]) == 412
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        assert not errors, errors
        return
    if path == "portfolio.html":
        import json
        requests = []
        page.on("request", lambda r: requests.append(r.url))
        expect(page.locator("#app")).to_be_visible(timeout=20000)
        page.fill("#query", "03vek6s52")
        expect(page.locator(".pick")).to_have_count(1)
        page.locator(".pick").click()
        expect(page.locator("#identity")).to_contain_text("55,450")
        expect(page.locator("#identity")).to_contain_text("21")
        page.select_option("#role", label="Student")
        page.locator("#checklist input").first.check()
        with page.expect_download() as download:
            page.click("#save")
        receipt = json.loads(download.value.path().read_text())
        assert receipt["role"] == "Student" and receipt["steps"][0]["completed"]
        assert receipt["subject"]["id"] == "I136199984" and len(receipt["items"]) == 21
        receipt["items"].pop()
        page.set_input_files("#file", dict(name="earlier.json", mimeType="application/json",
                                           buffer=json.dumps(receipt).encode()))
        expect(page.locator("#delta")).to_contain_text("1 row added or changed")
        expect(page.locator("#cards article")).to_have_count(1)
        page.click("#back")
        page.click('a[href="#grant"]')
        expect(page.locator("#hint")).to_contain_text("Award ID")
        page.fill("#query", "9934527")
        expect(page.locator(".pick")).to_have_count(1)
        expect(page.locator(".pick")).to_contain_text("9934527")
        page.locator(".pick").click()
        expect(page).to_have_url(url + "portfolio.html#grant/nih%3A9934527")
        expect(page.locator("#identity")).to_contain_text("U54HD087011")
        page.select_option("#kind", value="Editorial records")
        expect(page.locator("#cards article")).to_have_count(2)
        expect(page.locator("#cards")).to_contain_text("Retract and Replace")
        page.click("#back")
        page.click('a[href="#journal"]')
        expect(page.locator("#hint")).to_contain_text("Journal label")
        page.fill("#query", "Canadian Journal of Emergency Medicine")
        expect(page.locator(".pick")).to_have_count(1)
        page.locator(".pick").first.click()
        expect(page.locator("#identity")).to_contain_text("Canadian Journal")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.click("#back")
        page.click('.modes a[href="#list"]')
        page.fill("#lines", "unrecognized text")
        page.click("#run")
        expect(page.locator("#validation")).to_contain_text("line numbers 1")
        page.click("#example")
        page.click("#run")
        expect(page.locator("#cards article")).to_have_count(3)
        expect(page.locator("#cards")).to_contain_text("Reinstatement")
        expect(page.locator("#cards")).to_contain_text("Federal reference")
        assert "30439868" not in page.url
        assert not [u for u in requests if "30439868" in u or "10.1017" in u]
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.click("#back")
        page.click("#clear")
        expect(page.locator("#lines")).to_have_value("")
        assert not errors, errors
        return
    if path == "colonies/":
        expect(page.locator("#pairs svg")).to_have_count(4)
        page.get_by_role("button", name="Show both in grayscale").click()
        expect(page.locator("#pairs")).to_have_class("pairs mono")
        page.locator("summary").click()
        assert page.evaluate("[...document.images].map(i=>i.naturalWidth)") == [790,780]
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        assert not errors, errors
        return
    if path == "sim2/":
        expect(page.locator("#detail")).to_contain_text("90 / 70")
        page.locator("#gene").select_option("12")
        expect(page.locator("#detail")).to_contain_text("8 / 70")
        expect(page.locator("#detail")).to_contain_text("0 px")
        page.locator("#split").fill("75")
        assert page.locator("#divider").evaluate("e => e.style.left") == "75%"
        assert page.evaluate("[...document.images].every(i=>i.naturalWidth===661)")
        page.get_by_text("Inspect all 13 measurements", exact=True).click()
        expect(page.locator("tbody tr")).to_have_count(13)
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        assert not errors, errors
        return
    if path == "recovery.html":
        import json
        expect(page.locator("#eligible")).to_contain_text("952 of 3,323")
        expect(page.locator("#bounds")).to_contain_text("960 to 1,028")
        page.check("#requirePM")
        expect(page.locator("#eligible")).to_contain_text("486 of 2,084")
        page.select_option("#horizon","730")
        expect(page.locator("#eligible")).to_contain_text("695 of 2,005")
        page.locator("#horizons summary").click()
        with page.expect_download() as download:
            page.click("#exportFollow")
        receipt = json.loads(download.value.path().read_text())
        assert receipt['strict'] and receipt['horizon'] == 730
        assert len(receipt['selected']) == 2108
        assert receipt['observed'] == 722 and receipt['unknown'] == 94
        expect(page.locator("#median")).to_have_text("273 days")
        expect(page.locator("#auditResult")).to_contain_text("64 notice IDs")
        page.select_option("#limit","All")
        expect(page.locator("#auditResult")).to_contain_text("114 notice IDs")
        page.check("#strict")
        expect(page.locator("#median")).to_have_text("299 days")
        for name in page.locator("#view option").all_text_contents():
            page.select_option("#view",name)
            assert page.locator("#rows article").count() > 0
            assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        page.select_option("#place","JP")
        page.select_option("#year","2018")
        expect(page.locator("#maptext")).to_contain_text("41,057")
        page.fill("#find","CIHR")
        expect(page.locator("#registry")).to_contain_text("CIHR")
        assert not errors, errors
        return
    if path == "review.html":
        import json
        expect(page.locator("#plan")).to_contain_text("100 checks across 37 groups")
        with page.expect_download() as download:
            page.locator("#save").click()
        result = json.loads(download.value.path().read_text())
        assert sum(x["checks"] for x in result["rows"]) == 100
        page.locator("#slots").fill("1")
        expect(page.locator("#plan")).to_contain_text("At least")
        page.locator("#axis").select_option("year")
        expect(page.locator("tbody tr")).to_have_count(6)
        page.locator("#place").select_option("World")
        page.locator("#slots").fill("5000")
        expect(page.locator("#precision")).to_contain_text("0.00 records")
        page.locator("#slots").fill("-1")
        expect(page.locator("#save")).to_be_disabled()
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        return
    if path == "pubmed-index.html":
        expect(page.locator("#metrics")).to_contain_text("Live PMIDs")
        for query,msg in [("1","eligible for checking"),("2","Absent in this snapshot"),
                          ("100001","Could not verify this block")]:
            page.fill("#pmid",query)
            page.locator("#check button").click()
            expect(page.locator("#result")).to_contain_text(msg)
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        assert not errors, errors
        return
    if path == "pubmed.html":
        expect(page.locator("#metrics")).to_contain_text("166,320")
        page.select_option("#role","retracted")
        expect(page.locator("#range")).to_contain_text("of 396")
        page.locator("#next").click()
        expect(page.locator("#range")).to_contain_text("26–50")
        page.locator("#query").fill("absent-test-query")
        expect(page.locator("#range")).to_have_text("No matching records")
        assert not errors, errors
        return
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
        for key in ("eu","snsf","kaken"):
            page.select_option("#agency",key)
            expect(page.locator("#map")).to_contain_text(key.upper())
        page.select_option("#agency","nhmrc")
        page.select_option("#mode","notice")
        page.locator('[data-kind="paper"]',has_text="Reinstatement").first.click()
        expect(page.locator("#inspector")).to_contain_text("Reinstatement")
        expect(page.locator("#inspector")).to_contain_text("article was restored")
        page.locator('[data-do="record"]').first.click()
        page.locator('[data-do="trace"]').first.click()
        expect(page.locator("#inspector")).to_contain_text("Reinstatement")
        page.locator('[data-tab="notices"]').click()
        page.select_option("#nature", "Correction")
        page.fill("#nquery", "Canada")
        page.click("#clearNotices")
        page.select_option("#area","HSC")
        page.select_option("#nature","Retraction")
        page.select_option("#py","2025")
        expect(page.locator("#nrows")).to_contain_text("International Journal of Biological Macromolecules")
        page.click("#linkedNotices")
        expect(page.locator("#nrows")).to_contain_text("Nature Communications")
        page.click('[data-tab="compare"]')
        expect(page.locator("#assign")).to_be_visible()
        page.locator("#assign").press("Home")
        expect(page.locator("#xa")).to_have_text("EUR 0.00")
        page.uncheck("#free")
        page.locator('[data-do="pairBoth"]').click()
        expect(page.locator("#context")).to_contain_text("Following")
        page.click("#reset")
        page.fill("#journal","nature commun")
        expect(page.locator("#coverage")).to_contain_text("matching DOIs")
        page.select_option("#event","Retraction")
        expect(page.locator("#inspector")).to_contain_text("70927")
        expect(page.locator("#inspector")).to_contain_text("authors disagreed")
        page.click("#reset")
        page.select_option("#event","Correction")
        expect(page.locator("#inspector")).to_contain_text("accidental image selection")
        expect(page.locator("#inspector")).to_contain_text("omit this reference")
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
    if path == "":
        footer_links = page.locator("footer .project-links a")
        assert footer_links.all_text_contents() == ["Source", "Sven Hardy Benson", "Explore the Svyable galaxy"]
        assert footer_links.evaluate_all("nodes => nodes.map(a => a.href)") == [
            "https://github.com/Svyable/FraudLib",
            "https://github.com/Svyable",
            "https://svyable.github.io/LibLib/galaxy/",
        ]
        for link in footer_links.all():
            expect(link).to_be_visible()
            assert link.bounding_box()["height"] >= 43
        expect(page.locator('footer a[href="corrections.html"]')).to_be_visible()
    else:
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
        expect(page.locator("#front-map svg")).to_be_visible(timeout=30000)
        expect(page.locator("#front-map [data-say]")).to_contain_text("retraction notices recorded by")
        # The map sits beside the opening text on a wide screen and under it on a phone. The case panel follows both.
        text, map_, cases = (page.locator(q).bounding_box() for q in (".lead h1", "#front-map .map", ".lead .ledger"))
        if width > 800:
            assert map_["x"] > text["x"] + text["width"] / 2 and map_["y"] < 850, (text, map_)
        else:
            assert map_["y"] >= text["y"] + text["height"], (text, map_)
        assert map_["width"] >= min(width * .85, 420) and cases["y"] >= map_["y"] + map_["height"], (map_, cases)
        print("Home layout", width, *({k: round(v) for k, v in b.items()} for b in (text, map_, cases)))
        page.locator(".more summary").click()
        expect(page.locator(".more a").first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1, "home map overflow"
        page.locator(".more summary").click()
        if os.environ.get("SHOTS"):
            Path(os.environ["SHOTS"]).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=f"{os.environ['SHOTS']}/home-{width}.png")
        page.locator('[data-jump="Open"]').click()
        expect(page.locator(".paper:visible")).to_have_count(4)
        page.locator('[data-view="Correction"]').click()
        expect(page.locator(".paper:visible")).to_have_count(3)
        expect(page.locator(".paper:visible .events a")).to_have_count(4)
        page.locator('[data-view="All"]').click()
        expect(page.locator(".paper:visible")).to_have_count(9)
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

REFERENCE = json.loads((Path(__file__).parents[1] / 'docs/data/register.json').read_text(encoding='utf-8'))
REFERENCE_PAGES = ['guides.html', 'methods.html', 'claims.html', 'corrections.html', 'cite.html', 'record.html', 'atlas.html', 'sources.html', 'pages.html']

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
    if path == "atlas.html":
        check_atlas(page, width)
    if path == "sources.html":
        shown = page.locator(".entry:visible")
        every = shown.count()
        assert every >= 30, every
        page.locator("#q").fill("orcid")
        expect(page.locator("#found")).to_contain_text(f"of {every}")
        assert 0 < shown.count() < every
    if path == "pages.html":
        links = page.locator("main .group a")
        assert links.count() >= 50, links.count()
        for href in links.evaluate_all("n => n.map(a => a.href)"):
            assert page.request.head(href).ok, href
    if path == "guides.html":
        expect(page.locator("#answers")).to_be_hidden()
        page.locator("summary").click()
        expect(page.locator("#answers")).to_contain_text("27 percent")
    if path == "cite.html":
        expect(page.locator("#live tbody tr")).to_have_count(len(REFERENCE["datasets"]))
        expect(page.locator("pre + button").first).to_be_visible()
    if path == "corrections.html":
        named = REFERENCE["cases"] + REFERENCE["records"]
        expect(page.locator(".entry")).to_have_count(len(named))
        page.locator("#q").fill(REFERENCE["cases"][-1]["id"])
        expect(page.locator("#found")).to_have_text(f"1 of {len(named)} entries")
        expect(page.locator(".entry:visible")).to_have_count(1)
        page.locator("#q").fill("")
        expect(page.locator(".entry:visible")).to_have_count(len(named))

def check_atlas(page, width):
    """The map draws, answers a place, zooms, and opens the records behind a number."""
    atlas = page.locator("#atlas")
    expect(atlas.locator(".map svg")).to_be_visible(timeout=30000)
    assert atlas.locator(".map .dot").count() > 100
    assert atlas.locator(".map svg").bounding_box()["width"] >= width * .6
    expect(atlas.locator("figure svg")).to_have_count(4)
    page.select_option("#country", "India")
    expect(page.locator("#place-name")).to_have_text("India")
    assert "place=India" in page.url
    page.reload()
    expect(page.locator("#place-name")).to_have_text("India", timeout=30000)
    page.locator('.regions button', has_text="Asia").click()
    expect(page.locator('.regions button[aria-pressed="true"]')).to_have_text("Asia")
    page.select_option("#show", "rate")
    expect(atlas.locator(".key")).to_contain_text("interval too wide")
    page.select_option("#show", "0")
    page.locator("#open").click()
    expect(page.locator("#records-say")).to_contain_text("Page 1 of", timeout=30000)
    assert page.locator("#records tbody tr").count() == 20
    folder = os.environ.get("SHOTS")
    if folder:
        Path(folder).mkdir(parents=True, exist_ok=True)
        page.goto(page.url.split("?")[0])
        expect(atlas.locator(".map svg")).to_be_visible(timeout=30000)
        page.screenshot(path=f"{folder}/map-{width}.png", full_page=True)

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs").resolve()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as playwright:
            chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
            browser = playwright.chromium.launch(executable_path=chrome) if chrome else playwright.chromium.launch()
            check_mark_motion(browser, f"http://127.0.0.1:{server.server_port}/")
            for width in (320, 390, 1280):
                context = browser.new_context(viewport={"width":width,"height":850}, is_mobile=width<500, has_touch=width<500, reduced_motion="no-preference")
                for path in PAGES + REFERENCE_PAGES:
                    page = context.new_page()
                    check_page(page, f"http://127.0.0.1:{server.server_port}/", path, width)
                    page.close()
                    print(f"PASS: {path or 'home'} at {width}px")
                tab = context.new_page()
                tab.goto(f"http://127.0.0.1:{server.server_port}/actions.html")
                expect(tab.locator("#records article")).to_have_count(8)
                assert tab.evaluate("document.documentElement.scrollWidth") <= width + 1
                tab.click('[data-office="University of Pennsylvania"]')
                expect(tab.locator("#records article")).to_have_count(1)
                expect(tab.locator("#chain div")).to_have_count(5)
                expect(tab.locator("#ledger")).to_contain_text("R21NS095321")
                tab.click('[data-office="Rice University"]')
                expect(tab.locator("#records article")).to_have_count(6)
                tab.click('[data-office=""]')
                tab.click("#all")
                expect(tab.locator("#records article")).to_have_count(29)
                tab.fill("#query", "27912253")
                expect(tab.locator("#records article")).to_have_count(1)
                with tab.expect_download() as receipt:
                    tab.click("#download")
                import json
                assert json.loads(receipt.value.path().read_text())["records"][0]["pmid"] == 27912253
                tab.fill("#query", "")
                tab.click("#directory")
                expect(tab.locator("#records article")).to_have_count(28)
                print(f"PASS: actions at {width}px")
                tab.goto(f"http://127.0.0.1:{server.server_port}/institutions.html")
                expect(tab.locator("#q")).to_be_enabled()
                tab.locator("#list button").first.click()
                expect(tab.locator("#profile")).to_contain_text("flagged articles")
                tab.select_option("#mode", index=1)
                tab.fill("#q", "38840027")
                tab.locator("#list button").first.click()
                expect(tab.locator("#profile")).to_contain_text("Application 10411880")
                tab.select_option("#mode", index=2)
                tab.fill("#q", "30928388")
                tab.locator("#list button").first.click()
                tab.reload()
                expect(tab.locator("#profile")).to_contain_text("University of Pennsylvania")
                tab.select_option("#role", index=4)
                expect(tab.locator("#profile")).to_contain_text("supervisor")
                assert tab.evaluate("document.documentElement.scrollWidth") <= width + 1
                with tab.expect_download() as packet:
                    tab.get_by_text("Save JSON", exact=True).click()
                exported = json.loads(packet.value.path().read_text())
                assert exported["item"]["records"][0]["pmid"] == 30928388
                tab.fill("#q", "missing-test-000")
                expect(tab.locator("#profile")).to_be_hidden()
                print(f"PASS: institutional review at {width}px")
                context.close()
            browser.close()
        server.shutdown()

if __name__ == "__main__":
    main()
