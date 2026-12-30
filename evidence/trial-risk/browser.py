import http.server, threading, shutil
from playwright.sync_api import sync_playwright

with http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('google-chrome'))
        for w in (375,1280):
            p=b.new_page(viewport={'width':w,'height':840})
            p.goto(f'http://127.0.0.1:{server.server_port}/docs/trial-risk.html')
            p.wait_for_selector('#hits div')
            assert p.locator('#hits div').count()==88
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            p.fill('#q','nct02208362')
            assert 0<p.locator('#hits div').count()<88
            p.fill('#q','unknown')
            assert p.locator('#hits div').count()==0
            p.close()
        b.close()
    server.shutdown()
