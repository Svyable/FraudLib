from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('google-chrome'))
    for width in [320,390,1280]:
        page = browser.new_page(viewport=dict(width=width,height=850))
        errors = []
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(Path('docs/survival.html').resolve().as_uri())
        assert '11 of 11' in page.locator('#summary').inner_text()
        page.click('#exceptions')
        assert '8 of 12' in page.locator('#summary').inner_text()
        for fmt in range(2):
            page.select_option('#format',index=fmt)
            for group in range(2):
                page.select_option('#group',index=group)
                for arm in range(3):
                    page.select_option('#arm',index=arm)
                    assert page.locator('tbody tr').count()==12
                    assert page.locator('circle').count()==(11 if (group,arm)==(0,2) else 12)
                    assert page.evaluate('document.documentElement.scrollWidth')<=width+1
        assert not errors,errors
        print('PASS',width)
        page.close()
    browser.close()
