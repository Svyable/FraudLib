# SPDX-License-Identifier: 0BSD
"""Run after building the static queue. No online resources required."""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
from threading import Thread
from playwright.sync_api import sync_playwright, expect


def run():
    expect.set_options(timeout=60000)
    board = Path('docs/leaderboards')
    summary = json.loads((board / 'summary.json').read_text())
    first = json.loads((board / 'today.json').read_text())['items'][0]
    handler = partial(SimpleHTTPRequestHandler, directory='docs')
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/leaderboards/'
        browser = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'))
        for width in (390, 1360):
            page = browser.new_page(viewport=dict(width=width, height=980))
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.set_default_timeout(60000)
            page.goto(url)
            expect(page.locator('#board')).to_be_visible(timeout=60000)
            assert page.evaluate('document.documentElement.scrollWidth') <= width + 1
            expect(page.locator('#stats')).to_contain_text(f"{summary['stats']['records']:,}")
            if os.environ.get('FRAUDLIB_PREVIEW'):
                page.screenshot(path=f'../board-{width}.png')
            page.select_option('#filter', 'different')
            expect(page.locator('#count')).to_contain_text(f"{summary['stats']['doiChecks']['different']:,} records")
            expect(page.locator('article').first).to_contain_text('Resolve the DOI difference')
            page.select_option('#filter', 'alternate')
            expect(page.locator('#count')).to_contain_text(f"{summary['stats']['alternate']:,} records")
            page.click('[data-by="journal"]')
            page.select_option('#metric', 'gaps')
            page.locator('.rank').first.click()
            expect(page.locator('#filter')).to_have_value('gaps')
            expect(page.locator('article .tag').first).to_have_text('Compare PubMed roles')
            with page.expect_download() as export:
                page.click('#exportRanks')
            with export.value.path().open(encoding='utf-8-sig') as f:
                data = list(csv.DictReader(f))
            assert sum(int(r['gaps']) for r in data) == summary['stats']['buckets']['partial']
            page.click('#reset')
            page.click('#next')
            page.click('#prev')
            page.locator('article select').first.select_option('follow')
            page.goto(url + '?id=' + str(first['id']))
            expect(page.locator('article')).to_have_count(1, timeout=60000)
            expect(page.locator('article select')).to_have_value('follow')
            with page.expect_download() as export:
                page.click('#export')
            with export.value.path().open(encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f))
            assert len(rows) == 1 and rows[0]['rw'] == str(first['id']) and rows[0]['local_status'] == 'follow'
            page.fill('#search', 'rw 999999999999')
            expect(page.locator('#export')).to_be_disabled(timeout=10000)
            page.route('**/queue.gz', lambda route: route.fulfill(body='mismatched queue'))
            page.reload()
            expect(page.locator('#loading')).to_contain_text('could not be verified', timeout=60000)
            assert not errors, errors
            print('PASS review queue', width)
            page.close()
        browser.close()
        server.shutdown()


if __name__ == '__main__':
    run()
