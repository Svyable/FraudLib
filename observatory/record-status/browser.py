# SPDX-License-Identifier: 0BSD
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]/"docs"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        chrome=shutil.which("google-chrome") or shutil.which("chromium")
        browser=p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        for width in (320,390,1280):
            page=browser.new_page(viewport={"width":width,"height":850},is_mobile=width<500,has_touch=width<500)
            errors=[]
            remote=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            origin=f"http://127.0.0.1:{server.server_port}"
            page.on("request",lambda r:remote.append(r.url) if not r.url.startswith(origin+"/") else None)
            page.goto(origin+"/record-status.html")
            expect(page.locator("#result")).to_contain_text("Expression of concern")
            expect(page.locator("#history li")).to_have_count(2)
            expect(page.locator("#history")).to_contain_text("superseded")
            for case,label,count in [
                ("conflict","Unresolved conflict",3),
                ("missing","Unknown",0),
                ("withdrawn","No assertion",3),
                ("revision","Expression of concern",2),
            ]:
                page.select_option("#scenario",case)
                expect(page.locator("#result")).to_contain_text(label)
                expect(page.locator("#history li")).to_have_count(count)
                assert page.evaluate("document.documentElement.scrollWidth")<=width+1,(width,case)
            page.fill("#ledger","not valid JSON")
            page.focus("#resolve")
            page.keyboard.press("Enter")
            expect(page.locator("#result")).to_contain_text("Invalid input")
            expect(page.locator("#resolve")).to_be_focused()
            expect(page.locator("footer a")).to_have_attribute("href","https://svyable.github.io/LibLib/")
            assert page.evaluate("document.documentElement.clientWidth")==width
            assert not errors,errors
            assert not remote,remote
            page.close()
            print(f"PASS synthetic editorial observation desk at {width}px")
        browser.close()
finally:
    server.shutdown()
