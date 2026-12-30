"""Exercise the published controls at phone and desktop widths."""
import os
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright, expect

page_url = (Path(__file__).resolve().parents[2]/'docs'/'reconstruction.html').as_uri()
chrome = os.getenv('CHROME_BIN') or shutil.which('google-chrome') or shutil.which('google-chrome-stable')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=chrome, args=['--no-sandbox'])
    for width in [360,1280]:
        page = browser.new_page(viewport={'width':width,'height':950})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(page_url)
        expect(page.locator('#lower')).to_have_text('858.55')
        expect(page.locator('#decision')).to_contain_text('Incompatible')
        page.click('#solve')
        expect(page.locator('#lower')).to_have_text('801.09')
        expect(page.locator('#signs [aria-pressed=true]')).to_have_count(3)
        expect(page.locator('#decision')).to_contain_text('812.55')
        page.locator('#signs button').last.click()
        expect(page.locator('#lower')).to_have_text('954.29')
        page.click('#reset')
        expect(page.locator('#signs [aria-pressed=true]')).to_have_count(0)
        expect(page.locator('#cases tr')).to_have_count(8)
        expect(page.locator('#cases tr').filter(has_text='Yes')).to_have_count(1)
        expect(page.locator('#signAnswer')).to_be_hidden()
        expect(page.locator('#sensitivity')).to_contain_text('Incompatible')
        page.click('#change')
        expect(page.locator('#sensitivity')).to_contain_text('−3.62')
        page.click('#continuous')
        expect(page.locator('#sensitivity')).to_contain_text('812.55')
        page.click('#integer')
        expect(page.locator('#sensitivity')).to_contain_text('Incompatible')
        page.click('#reveal')
        expect(page.locator('#estimate')).to_have_text('+0.24')
        expect(page.locator('#ci')).to_have_text('−0.76 to 0.28')
        expect(page.locator('#cohort')).to_contain_text('31 / 399 = 7.8%')
        expect(page.locator('#weights')).to_contain_text('0 of 4')
        page.click('#alt')
        expect(page.locator('#weights')).to_contain_text('4 of 4')
        page.click('#equal')
        expect(page.locator('#weights')).to_contain_text('0 of 4')
        page.eval_on_selector_all('details', '(ds)=>ds.forEach(d=>d.open=true)')
        assert page.evaluate('document.documentElement.scrollWidth') == width
        assert not errors, errors
        print('Reconstruction controls passed', width)
        page.close()
    browser.close()
