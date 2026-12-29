"""Check the built public site, including downloaded data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import shutil
from threading import Thread
from playwright.sync_api import sync_playwright, expect

with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory='docs')) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        chrome = shutil.which('google-chrome') or shutil.which('google-chrome-stable')
        browser = pw.chromium.launch(executable_path=chrome)
        for width in (320,390,1280):
            page = browser.new_page(viewport={'width':width,'height':850})
            errors = []
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/timelines/')
            expect(page.locator('#summary')).to_contain_text('456 groups')
            expect(page.locator('#duration')).to_contain_text('413 days')
            page.select_option('#view','correction')
            expect(page.locator('#duration')).to_contain_text('714 days')
            page.select_option('#min','365')
            expect(page.locator('#summary')).to_contain_text('156 groups')
            page.select_option('#min','')
            page.select_option('#view','restored')
            expect(page.locator('#summary')).to_contain_text('118 groups')
            page.click('#next')
            page.locator('summary').first.click()
            page.select_option('#view','funded')
            page.fill('#query','U54HD087011')
            with page.expect_download() as dl:
                page.click('#save')
            assert len(json.loads(dl.value.path().read_text())['histories'])==2
            expect(page.locator('#sum')).to_contain_text('$4,138,826')
            page.select_option('#scope','history')
            expect(page.locator('#sum')).to_contain_text('126 applications')
            page.select_option('#period','missing')
            expect(page.locator('#sum')).to_contain_text('2 applications')
            with page.expect_download() as dl:
                page.click('#download')
            assert len(json.loads(dl.value.path().read_text())['applications'])==2
            assert page.evaluate('document.documentElement.scrollWidth') <= width+1
            assert not errors,errors
            page.close()
        browser.close()
    server.shutdown()
