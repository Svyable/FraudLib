"""From the repository root. Exercise plots, filters and downloads."""
import json
import os
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from audit import report, DOCS

data = report()
coverage = json.loads((DOCS/'coverage.json').read_text())

def verify(b,width):
    p=b.new_page(viewport={'width':width,'height':904})
    p.set_default_timeout(8000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
    p.goto(f'http://127.0.0.1:{server.server_port}/docs/citation-audit/')
    p.wait_for_selector('#plot .series')
    p.wait_for_selector('#counts b')
    p.wait_for_selector('#cards h3')
    def fits():
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
    fits()
    if os.environ.get('SHOTS'):
        p.screenshot(path=f'/tmp/audit{width}.png')
        p.locator('#case').screenshot(path=f'/tmp/case{width}.png')
    assert 'includes 1' in p.inner_text('#verdict')
    p.locator('summary').first.click()
    for mode in ('random','fixed'):
        p.select_option('#model',mode)
        for chosen in ('','2','3','2,3'):
            p.select_option('#assess',chosen)
            for i,more in enumerate(([],[5])):
                omit=([int(x) for x in chosen.split(',')] if chosen else [])+more
                x=next(s[mode] for s in data['current']['cases'] if s['drop']==omit)
                text=p.locator('#plot .series').nth(i).inner_text()
                assert all(f'{x[k]:.3f}' in text for k in ['rr','lo','hi']),text
            assert p.locator('#rowdata tr').count()==7
            fits()
    for model in ('random','fixed'):
        p.select_option('#pairmodel',model)
        assert p.locator('#grid button').count()==18
        assert p.locator('#grid button.cross').count()==(18 if model=='random' else 0)
        for idx in [0,7,17]:
            p.locator('#grid button').nth(idx).click()
            assert f"{data['paired'][idx]['without16'][model]['hi']:.3f}" in p.inner_text('#pairinfo')
        fits()
    if os.environ.get('SHOTS'):
        p.locator('#paired').screenshot(path=f'/tmp/grid{width}.png')
    p.click('#reset')
    assert p.input_value('#model')=='random' and not p.input_value('#assess')
    p.locator('summary').nth(1).click()
    assert '1.088' in p.inner_text('#history')
    p.locator('summary').nth(2).click()
    for key in ['measurement','synthesis']:
        p.select_option('#frame',key)
        for place in ['table','body','unlinked','']:
            p.select_option('#where',place)
            values=p.locator('#timing b').all_text_contents()
            total=coverage[key]['locations'].get(place,0) if place else coverage[key]['totals']['matched']
            assert sum(map(int,values))==total
        assert f"{coverage[key]['totals']['references']:,}" in p.inner_text('#counts')
        fits()
    assert p.locator('.card').count()==15 and p.locator('.card a').count()==15
    p.select_option('#field','Images')
    assert p.locator('.card').count()==2
    p.fill('#search','Bik')
    assert p.locator('.card').count()==1
    p.fill('#search','GRIM')
    assert p.locator('.card').count()==0
    p.select_option('#field','Statistics')
    assert p.locator('.card').count()==1
    with p.expect_download() as e:
        p.click('a[download][href="coverage.json"]')
    assert json.loads(e.value.path().read_bytes())==coverage
    assert not errors and not p.inner_text('#error'),errors
    print('Browser interactions verified',width)
    p.close()

with ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
        for width in [1280,390,320]:
            verify(browser,width)
        browser.close()
    server.shutdown()
