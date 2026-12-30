import http.server, threading, shutil
from playwright.sync_api import sync_playwright

with http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('google-chrome'))
        for w in (375,1280):
            p=b.new_page(viewport={'width':w,'height':840})
            p.goto(f'http://127.0.0.1:{server.server_port}/docs/curve-audit.html')
            p.wait_for_selector('#plot polyline')
            assert '71.3%' in p.inner_text('#compare')
            p.select_option('#endpoint',index=1)
            assert '80.7%' in p.inner_text('#compare')
            p.fill('#time','12')
            assert p.inner_text('#month')=='12'
            for i,pair in enumerate(['129 vs 128','129 vs 131','135 vs 141']):
                p.select_option('#scenario',index=i)
                assert pair in p.inner_text('#verdict')
            for i in range(7):
                p.select_option('#group',index=i)
                assert set(p.locator('#sums td:last-child').all_text_contents())=={'0'}
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            p.close()
        b.close()
    server.shutdown()
