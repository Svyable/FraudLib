"""Smoke-test the actual publication bundle, including links and withheld exports."""
import csv
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import os
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import sync_playwright, expect

site = Path(__file__).resolve().parents[3] / 'docs'
chrome = os.getenv('CHROME_BIN') or shutil.which('google-chrome') or shutil.which('google-chrome-stable')

def check(browser, width, url):
    page = browser.new_page(viewport={'width': width, 'height': 900},
                            permissions=['clipboard-read', 'clipboard-write'])
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    expect(page.locator('#desk')).to_be_visible(timeout=20000)
    assert page.evaluate('document.documentElement.scrollWidth') == width
    expect(page.locator('#coverageTotal')).to_contain_text('2,464')
    page.select_option('#paired','all')
    expect(page.locator('#coverageTotal')).to_contain_text('2,990')
    page.select_option('#cue','sd')
    with page.expect_download() as data:
        page.click('#saveTables')
    with data.value.path().open(encoding='utf-8-sig') as stream:
        exported=list(csv.DictReader(stream))
    assert exported and all('sd' in (r['caption']+' | '+r['note']+' | '+r['headers']).split(' | ') for r in exported)
    page.click('#factor')
    expect(page.locator('#facts')).to_contain_text('1.85')
    page.click('#molecule')
    expect(page.locator('#facts')).to_contain_text('39.40')
    expect(page.locator('#facts')).to_contain_text('withheld')
    assert page.evaluate('document.documentElement.scrollWidth') == width
    page.click('#copy')
    expect(page.locator('#copy')).to_have_text('Copied')
    saved = page.evaluate('navigator.clipboard.readText()')
    assert saved.startswith(url + '#entry=')
    page.reload()
    expect(page.locator('#facts')).to_contain_text('39.40',timeout=20000)
    page.click('summary')
    page.select_option('#tryStat','sem')
    expect(page.locator('#outcome')).to_contain_text('withheld')
    page.click('#next')
    page.click('#back')
    page.select_option('#decision','eligible')
    expect(page.locator('#entries')).to_contain_text('Eligible')
    page.click('button[type="reset"]')
    page.fill('#query','PMC7399191')
    expect(page.locator('#entries')).to_contain_text('PMC7399191')
    with page.expect_download() as dl:
        page.click('#csv')
    with dl.value.path().open(encoding='utf-8-sig') as f:
        lines = list(csv.DictReader(f))
    assert len(lines) == 40 and all(not x['belowFloorIfEligible'] for x in lines)
    assert page.evaluate("csvCell('  =2+1').charCodeAt(1)") == 39
    page.fill('#query','missing-item-xyzxyzxyz')
    expect(page.locator('#detail')).to_be_hidden()
    for name, count in [('modelsize',10), ('ratio',16)]:
        page.goto(url.replace('semantics.html',name+'.html'))
        assert page.locator('tbody tr').count()==count
        assert page.evaluate('document.documentElement.scrollWidth')==width
    page.goto(url.replace('semantics.html','sem.html'))
    expect(page.locator('#entries tr')).to_have_count(9)
    assert page.evaluate('document.documentElement.scrollWidth')==width
    page.locator('#toggle').click()
    expect(page.locator('#entries tr')).to_have_count(343)
    page.locator('#runs').fill('10')
    expect(page.locator('#answer')).to_contain_text('Not excluded')
    page.locator('#runs').fill('11')
    expect(page.locator('#answer')).to_contain_text('Excluded')
    page.locator('#reset').click()
    expect(page.locator('#limit')).to_have_text('0.01524')
    assert not errors,errors
    page.close()
    print('PASS', width, 'px semantic review')

if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=str(site))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
            for width in [1320,390,320]:
                check(browser,width,f'http://127.0.0.1:{server.server_port}/semantics.html')
            browser.close()
        server.shutdown()
