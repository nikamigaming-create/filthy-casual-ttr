"""Exercise only the generated local file in a disposable headless browser."""
import json
from pathlib import Path
import tempfile
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
file=root/'outputs/Filthy-Casuals-1.3-Checklist.html'
with tempfile.TemporaryDirectory(dir=root/'work',prefix='checklist-') as d, sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True,args=['--disable-gpu','--disable-background-networking'])
    try:
        ctx=browser.new_context(accept_downloads=True,offline=True,viewport=dict(width=1450,height=1000))
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(file.as_uri())
        # Headless Chrome can be paged out while MSVC and the ESP checks run.
        # Keep every visibility, layout and persistence assertion.
        page.set_default_timeout(15000)
        assert page.locator('article').count()==90
        assert page.locator('details').count()==16
        assert page.locator('.star').first.inner_text().strip()=='\u2605'
        assert '\u2022' in page.locator('#subtitle').inner_text()
        assert page.evaluate('new Set([...document.querySelectorAll("[id]")].map(e=>e.id)).size===document.querySelectorAll("[id]").length')
        assert page.locator('section').count()==8
        page.screenshot(path=root/'work/checklist-preview.png')
        page.click('#rides-link')
        assert page.locator('article:visible').count()==9
        assert 'Sandbox supply' in page.locator('#check-horse').inner_text()
        assert 'FC_Stocked starts solo' in page.locator('#check-fawkes').inner_text()
        for check in ('horse','pocket','fawkes','mounted-vendor','drums','wild-mutant','reflectron','cell-repair'):
            assert page.locator('#check-'+check).is_visible()
        page.reload()
        assert page.locator('#show').input_value()=='rides'
        page.goto(file.as_uri())
        page.select_option('#show','quick')
        assert page.locator('article:visible').count()==16
        page.click('#check-cold .pass')
        page.click('#check-aid .fail')
        page.fill('#note-aid','No heal <strong>ABC</strong>')
        page.click('#check-level .retest')
        page.reload()
        assert page.locator('.fail[aria-pressed=true]').count()==1
        assert page.locator('#stat b').inner_text()=='3 / 90 tested'
        page.select_option('#show','issues')
        assert page.locator('article:visible').count()==2
        page.fill('#search','stimpak')
        assert page.locator('article:visible').count()==1
        with page.expect_download() as out:page.click('#backup')
        data=Path(d)/'results.json'
        out.value.save_as(data)
        checked=json.loads(data.read_text(encoding='utf8'))['answers']
        assert checked['aid']=={'status':'fail','note':'No heal <strong>ABC</strong>'}
        page.click('#check-aid .fail')
        assert page.locator('article:visible').count()==0
        page.once('dialog',lambda dialog:dialog.accept())
        page.set_input_files('#read',data)
        page.wait_for_selector('#check-aid .fail[aria-pressed=true]')
        assert page.locator('#note-aid').input_value()==checked['aid']['note']
        page.select_option('#show','open')
        assert page.locator('article:visible').count()==87
        page.emulate_media(media='print')
        assert page.locator('article:visible').count()==90
        page.emulate_media(media='screen')
        page.reload()
        page.evaluate("window.scrollTo(0,0)")
        for width in [320,375,430,760,1000,1200,1480]:
            page.set_viewport_size(dict(width=width,height=820))
            overflow=page.evaluate('document.documentElement.scrollWidth-window.innerWidth')
            if overflow>0:raise ValueError(('overflow',width,overflow))
            if width==375:page.screenshot(path=root/'work/checklist-mobile.png')
        assert not errors,errors
        print('Passed local checklist checks, print view, 7 widths, backup and restore')
    finally:browser.close()
