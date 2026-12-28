"""Check local playtest entry card, privacy, checklist, download and delivery."""
import json,sys,subprocess,urllib.parse
from playwright.sync_api import sync_playwright
from tour_cut import OUT,RAW,safe,read,sha,require,probe
from tour_gallery import image_index

def check():
    report=read(safe(OUT/'playtest.json'))
    movie=safe(OUT/'Table-Tour.mp4')
    m=read(safe(movie.with_suffix('.json')))
    images=image_index()
    require(sha(movie)==m['sha'] and m['takes'][0]['clip']=='meg-door-0','Trailer mismatch')
    for cut in m['takes']:
        src=images[cut['clip']]
        require(cut['sourceSha']==src['sha'] and cut['first']+cut['frames']<=src['frames'],'Edit out of date')
    subprocess.run(['ffmpeg','-v','error','-xerror','-threads','2','-i',movie,'-f','null','-'],check=True)
    problems=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking','--disable-gpu'])
        try:
            ctx=browser.new_context(offline=True,accept_downloads=True)
            page=ctx.new_page()
            page.set_default_timeout(5000)
            page.on('pageerror',lambda e:problems.append(str(e)))
            page.on('request',lambda r:problems.append(r.url) if r.url.startswith('http') else None)
            page.goto(safe(OUT/'Start-here.html').as_uri())
            count=page.locator('article').count()
            require(count==41,count)
            for a in page.locator('a[href]').all():
                href=urllib.parse.unquote(a.get_attribute('href'))
                path=(OUT/href).resolve()
                require(path.is_relative_to(OUT.parent) and path.is_file(),href)
            for w in [1240,820,415,320]:
                page.set_viewport_size({'width':w,'height':800})
                require(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),('Overflow',w))
            page.select_option('#test0','Issue')
            page.locator('article input').first.fill('Sample note')
            page.select_option('#filter','Issue')
            require(page.locator('article:visible').count()==1,'Filter')
            page.reload()
            require(page.locator('#test0').input_value()=='Issue','Local session')
            with page.expect_download() as dl:page.click('#report')
            r=json.loads(dl.value.path().read_bytes())
            require(len(r['tests'])==count and r['tests'][0]['notes']=='Sample note' and r['installer']==report['installer']
                   and r['tour']==report['tour'],'Bad report')
            dl.value.delete()
            require(not problems,problems)
            print('Passed',count,'tests on card, local links, mobile widths, filter, persistence, report, trailer decode')
        finally:browser.close()
if __name__=='__main__':check()
