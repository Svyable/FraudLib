"""Use the installed Chrome browser to exercise actual comparison controls."""
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import functools, threading, shutil, json
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory='docs'))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('google-chrome'))
    for width in (390,1280):
        page=browser.new_page(viewport=dict(width=width,height=940))
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        for key,source in json.load(open('docs/cross-strips.json'))['sources'].items():
            page.route(source['url'],lambda route,request,k=key:route.fulfill(path='scratch-screen/'+k+'.jpg',content_type='image/jpeg'))
        for url,pid in zip(["https://pmc-oa-opendata.s3.amazonaws.com/PMC8024269.1/41598_2021_87283_Fig5_HTML.jpg","https://pmc-oa-opendata.s3.amazonaws.com/PMC5820273.1/41598_2018_21478_Fig2_HTML.jpg"],['33824419','29463813']):
            page.route(url,lambda route,request,k=pid:route.fulfill(path='scratch-screen/'+k+'.jpg',content_type='image/jpeg'))
        page.goto(f'http://127.0.0.1:{server.server_port}/cross-strips.html#pair0')
        page.wait_for_selector('#rank button')
        page.wait_for_function("document.querySelector('#notice').textContent==='' && document.querySelector('#blend').width===112")
        ledger=json.load(open('docs/cross-strips.json'))
        assert page.locator('#rank button').count()==len(ledger['pairs'])
        for pair in ledger['pairs']:
            page.locator('[data-key="'+pair['id']+'"]').click()
            page.wait_for_function("document.querySelector('#notice').textContent===''")
            assert page.locator('#contexta').evaluate('e=>e.width')==pair['w']+144
            assert page.locator('#papera').inner_text()==ledger['sources'][pair['aFig']]['doi']
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.locator('#diff').click()
        assert page.locator('#diff').get_attribute('aria-pressed')=='true'
        grade=str(ledger['pairs'][0]['grade'])
        n=sum(str(p['grade'])==grade for p in ledger['pairs'])
        page.select_option('#paper',grade)
        page.select_option('#order','hp')
        assert page.locator('#rank button').count()==n
        with page.expect_download() as d:page.click('#csv')
        assert len(d.value.path().read_text().splitlines())==n+1
        page.locator('#rank button').last.click()
        page.wait_for_timeout(350)
        assert page.locator('#rank button').count()==n
        assert not errors,errors
        page.close()
    browser.close()
server.shutdown()
