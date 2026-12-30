"""Run at repository root with Playwright and Chromium."""
import json
import os
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from audit import ex, classify, minimum

def verify(b,width):
    p=b.new_page(viewport={'width':width,'height':900})
    p.set_default_timeout(7000)
    issues=[]
    p.on('pageerror',lambda e:issues.append(str(e)))
    p.goto(f'http://127.0.0.1:{server.server_port}/docs/measurement/')
    p.wait_for_selector('.joint')
    def fits():
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert 'Separate checks pass' in p.inner_text('#result')
    assert '0.844037' in p.inner_text('#result')
    fits()
    p.check('#widen')
    assert 'No contradiction' in p.inner_text('#result')
    p.click('#reset')
    for code,row in ex.items():
        p.select_option('#case',code)
        r=classify(row)
        assert p.locator('.joint.fail').count()==int(r['joint'])
        for i,col in enumerate(['ave','cr']):
            bounds=' – '.join(f'{v:.6f}' for v in r[col])
            assert bounds in p.locator('.metric').nth(i).inner_text(),(code,bounds)
        fits()
    p.click('.pair[data-code=PE]')
    assert '10 items' in p.inner_text('#result')
    p.click('[data-code=EW]')
    assert 'above 0.50' in p.inner_text('#result')
    p.fill('#loads','-.5 0.8')
    assert p.is_disabled('#save')
    p.fill('#loads','0.70 0.70 0.83 0.80 0.52 0.10')
    assert 'Edited inputs' in p.inner_text('#context')
    assert 'No contradiction' in p.inner_text('#result')
    with p.expect_download() as event:
        p.click('#save')
    saved=json.loads(event.value.path().read_text())
    assert saved['origin']=='edited' and saved['source'] is None and saved['result']['n']==6
    p.click('#reset')
    assert p.locator('.joint.fail').count()==1 and not issues,issues
    if os.environ.get('SHOTS'):
        p.evaluate('window.scrollTo(0,0)')
        p.screenshot(path='/tmp/measure'+str(width)+'.png')
        p.locator('#study').scroll_into_view_if_needed()
        p.evaluate("document.getElementById('study').scrollIntoView()")
        p.screenshot(path='/tmp/study'+str(width)+'.png')
    print('Interactions and Python/JavaScript agreement passed at',width)
    p.close()

with ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
        for width in [1280,390,320]:
            verify(browser,width)
        browser.close()
    server.shutdown()
