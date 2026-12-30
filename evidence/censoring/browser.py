import json
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=which('google-chrome'))
    for width in [320,390,1280]:
        page=browser.new_page(viewport={'width':width,'height':850})
        errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(Path('docs/censoring.html').resolve().as_uri())
        for i,values in enumerate([[178,130],[83,53]]):
            page.select_option('#group',index=i)
            for margin,total in zip([0,5],values):
                page.locator('#margin').fill(str(margin))
                expect(page.locator('.num')).to_have_text(str(total))
                assert page.locator('article').count()==3
                assert page.evaluate('document.documentElement.scrollWidth')<=width+1
                with page.expect_download() as download:
                    page.click('#save')
                assert json.loads(download.value.path().read_text())['total']==total
        assert not errors,errors
        page.close()
    browser.close()
