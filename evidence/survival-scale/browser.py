from pathlib import Path
from shutil import which
import json
from playwright.sync_api import sync_playwright,expect

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=which('google-chrome'))
    for width in [320,390,1280]:
        page=browser.new_page(viewport={'width':width,'height':850})
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(Path('docs/survival-scale.html').resolve().as_uri())
        expect(page.locator('#cards article')).to_have_count(8)
        page.select_option('#issue','reverse')
        expect(page.locator('#cards article')).to_have_count(4)
        page.select_option('#paper','4')
        expect(page.locator('#cards article')).to_have_count(2)
        for i,count in enumerate([75,26,124]):
            page.select_option('#arm',index=i)
            expect(page.locator('#minimum')).to_contain_text('at least '+str(count)+' ')
            assert all(x=='0' for x in page.locator('#counts td:last-child').all_inner_texts())
        assert page.evaluate('document.documentElement.scrollWidth')<=width+1
        with page.expect_download() as dl:
            page.click('#export')
        data=json.loads(dl.value.path().read_text())
        assert len(data['cases'])==8 and len(data['pointers'])==5
        assert not errors,errors
        page.close()
    browser.close()
