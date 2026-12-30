"""Exercise the deployed controls on three viewport sizes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
from threading import Thread
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[2] / "docs"
chrome = os.getenv("CHROME_BIN") or shutil.which("google-chrome") or shutil.which("chromium")
with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root))) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/trails/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
        for width in (320,390,1152):
            page = browser.new_page(viewport={"width":width,"height":950})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            expect(page.locator("#result")).to_contain_text("HOT")
            expect(page.locator("#plot .line strong")).to_have_text([
                "0.33 (0.15–0.74)","0.82 (0.69–0.98)","0.82 (0.69–0.98)",
                "0.33 (0.15–0.74)","0.33 (0.15–0.74)"])
            if os.getenv("TRAILS_PREVIEW"):
                page.screenshot(path=str(Path(os.environ["TRAILS_PREVIEW"])/f"check{width}.png"))
            for choice, phrase in [("0","clarification"),("1","agree"),("2","agree"),("3","HOT")]:
                page.select_option("#statement",choice)
                expect(page.locator("#result")).to_contain_text(phrase)
            for scope,n in [("ratio",5),("ci",3),("percent",2),("size",5),("all",32)]:
                page.select_option("#scope",scope)
                expect(page.locator("#table .entry:not(.head)")).to_have_count(n)
            page.fill("#query","HOT")
            expect(page.locator("#count")).to_contain_text("4 of 32")
            for link in ("","gpt3/","vision/"):
                if link:
                    page.goto(url+link)
                page.locator("details").evaluate_all("(els)=>els.forEach(e=>e.open=true)")
                assert page.evaluate("document.documentElement.scrollWidth") <= width, (width,link)
            assert not errors, errors
            page.close()
        browser.close()
    server.shutdown()
print("Estimate matching, filters, all three pages and 320/390/1152px checks passed.")
