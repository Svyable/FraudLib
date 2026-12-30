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
        for key,source in json.load(open('docs/blood.json'))['sources'].items():
            page.route(source['url'],lambda route,request,k=key:route.fulfill(path='/tmp/'+k+'.jpg',content_type='image/jpeg'))
        page.goto(f'http://127.0.0.1:{server.server_port}/blood.html#o1f')
        page.wait_for_selector('#rank button')
        page.wait_for_function("document.querySelector('#notice').textContent==='' && document.querySelector('#blend').width===382")
        assert page.locator('#matrix tr').count()==7
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.locator('#diff').click()
        assert page.locator('#diff').get_attribute('aria-pressed')=='true'
        page.select_option('#paper','G')
        page.select_option('#order','hp')
        assert page.locator('#rank button').count()==4
        with page.expect_download() as d:page.click('#csv')
        assert len(d.value.path().read_text().splitlines())==5
        page.locator('#rank button').last.click()
        page.wait_for_timeout(350)
        assert page.locator('#rank button').count()==4
        assert not errors,errors
        page.close()
    browser.close()
server.shutdown()
