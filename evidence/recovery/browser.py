"""Exercise the public reader at phone and desktop widths."""
import http.server, threading, shutil
from playwright.sync_api import sync_playwright

with http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('google-chrome'))
        for w in (375,1280):
            p=b.new_page(viewport={'width':w,'height':840})
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.goto(f'http://127.0.0.1:{server.server_port}/docs/evidence-map.html')
            p.wait_for_selector('#queueList article')
            assert '89.44%' in p.inner_text('#rate')
            p.click('#tryRate')
            assert 'Outside' in p.inner_text('#answer')
            p.fill('#n','334')
            assert 'Compatible' in p.inner_text('#answer')
            p.fill('#n','335')
            assert 'Outside' in p.inner_text('#answer')
            p.click('#fifteen')
            assert '59.72%' in p.inner_text('#rate')
            p.click('#tryRate')
            assert 'Compatible' in p.inner_text('#answer')
            p.select_option('#outcome',index=1)
            assert '67% vs 73%' in p.inner_text('#history')
            first=p.locator('#queueList article a').first.inner_text().split()[0]
            p.fill('#search',first)
            assert p.locator('#queueList article').count()==1
            p.fill('#search','unknown')
            assert p.locator('#queueList article').count()==0
            p.fill('#search','')
            p.select_option('#filter',value='F')
            assert p.locator('#queueList article').count()>0
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert not errors,errors
            print('PASS',w)
            p.close()
        b.close()
    server.shutdown()
