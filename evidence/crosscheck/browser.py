"""Exercise all evidence and counterfactual views, including small displays."""
from pathlib import Path
from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import shutil
import os
from playwright.sync_api import sync_playwright, expect

base = Path(__file__).resolve().parents[2] / 'docs'
server = ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=str(base)))
Thread(target=server.serve_forever,daemon=True).start()
chrome = os.environ.get('CHROME_BIN') or shutil.which('google-chrome')
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=chrome, args=['--no-sandbox'])
    for w in (360,1280):
        page=browser.new_page(viewport={'width':w,'height':900})
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/crosscheck/')
        for case,values in [('accord',['43.313','0.2163','0.2142']),
                            ('office',['8 / 9','9 / 9','0.532509','0.01%']),
                            ('ctw',['41.067822','41.017783','60.32%']),
                            ('aspree',['33 / 36','36 / 36','2.367%'])]:
            page.locator(f'#cases a[href="#{case}"]').click()
            expect(page.locator(f'#cases a[href="#{case}"]')).to_have_attribute('aria-current','page')
            for i,text in enumerate(values):
                page.locator('.choices button').nth(i).click()
                expect(page.locator('#calc')).to_contain_text(text)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (case,i,w)
                if 'CAPTURE' in os.environ and i==0 and case in ('accord','office'):
                    page.evaluate('window.scrollTo(0,0)')
                    page.screenshot(path=os.environ['CAPTURE']+'/'+case+str(w)+'.png')
        page.locator('summary').click()
        expect(page.locator('details')).to_contain_text('AURA3')
        expect(page.locator('details')).to_contain_text('AQUAMAT')
        assert not errors,errors
        page.close()
    browser.close()
server.shutdown()
print('26 case and viewport checks passed')
