"""Exercise all controls against local static files, including narrow phones."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from threading import Thread

from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def exercise(page, url, width):
    page.set_viewport_size(dict(width=width, height=850))
    page.goto(url)
    page.wait_for_selector('#bars .barrow')
    def check_fit():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
    def content(selector):
        return page.locator(selector).inner_text()
    check_fit()
    assert '4 of 5' in content('#headline') and '75 short' in content('#bars')
    assert page.locator('#bars .barrow').count()==5
    if os.getenv('SNAPSHOTS'):
        page.screenshot(path=f'/tmp/lineage-{width}.png')
        page.locator('#scores .panel').first.screenshot(path=f'/tmp/scores-{width}.png')
        page.locator('#anova').screenshot(path=f'/tmp/baseline-{width}.png')
        page.locator('#path .panel').screenshot(path=f'/tmp/path-{width}.png')
    page.click('[data-u="195"]')
    assert 'All 5' in content('#headline')
    page.press('#capacity','ArrowLeft')
    assert '1 short' in content('#bars')
    page.click('[data-u="120"]')
    assert page.locator('#cells .flag').count()==2
    page.uncheck('#restriction')
    assert page.locator('#cells .flag').count()==1 and '0.4 !' in content('#cells')
    assert page.locator('#cells td span').count()==32
    assert page.locator('#pplot .prow').count()==4 and '0.627' in content('#pplot')
    assert '4,304' in content('#forest')
    for key,n in [('omit_both','4,324'),('omit16','4,564'),('omit35','4,430'),
                  ('subgroup','4,385'),('total35','4,670'),('omit29','4,304')]:
        page.select_option('#variant',key)
        assert n in content('#forest .estimate:nth-child(2)')
    assert page.locator('#trail details').count()==13
    page.select_option('#role','Estimate repeated')
    assert page.locator('#trail details').count()==1
    page.press('#threshold','Home')
    assert '904 of 4,646,676' in content('#pairs')
    page.press('#threshold','End')
    assert '1 of 4,646,676' in content('#pairs')
    for summary in page.locator('details summary').all():
        summary.click()
    check_fit()
    for selector,n in [('omissions',20),('shared',3),('matching',9),('equations',5)]:
        assert page.locator('#'+selector+' tbody tr').count()==n
    assert '3–6' in content('#bounds') and '13–16' in content('#bounds')
    page.locator('#inputs input').nth(2).fill('11')
    assert 'cannot exceed' in content('#bounds')
    page.locator('#inputs input').nth(2).fill('0')
    assert '19–19' in content('#bounds')
    with page.expect_download() as d:
        page.click('[href="scores.json"]')
    assert d.value.suggested_filename=='scores.json' and not d.value.failure()
    assert not content('#error')
    print('Desktop or mobile layout and controls passed at',width)


with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox'])
    page=browser.new_page()
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('response',lambda r: errors.append(r.url) if r.status>=400 else None)
    for width in (1280,390,320):
        exercise(page,f'http://127.0.0.1:{server.server_port}/docs/lineage/',width)
    browser.close()
    server.shutdown()
    assert not errors,errors
