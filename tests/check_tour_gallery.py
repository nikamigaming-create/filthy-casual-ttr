"""Offline checks for the local Table Tour guide."""
from playwright.sync_api import sync_playwright
from tour_cut import OUT,RAW,read,safe
from tour_cases import require
import sys

def run():
    errors=[]
    data=read(safe(OUT/'tour.json'))
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking','--disable-gpu'])
        try:
            ctx=browser.new_context(offline=True,viewport={'width':1280,'height':895})
            page=ctx.new_page()
            page.set_default_timeout(8000)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
            page.goto(safe(OUT/'index.html').as_uri())
            require(not errors,errors)
            require(page.locator('.person').count()==data['stats']['opponents'],'Missing player')
            require(page.locator('.prize').count()==data['stats']['prizes'],'Missing reward')
            require(page.locator('#takes button:first-child').inner_text().startswith('Outside'),'No establishing shot')
            if '--screen' in sys.argv:page.screenshot(path=safe(RAW/'gallery-preview.png'))
            for w in (1280,950,768,412,320):
                page.set_viewport_size({'width':w,'height':805})
                require(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),('Horizontal scroll',w))
            page.fill('#query','After Hours')
            require(page.locator('.person').count()==1 and 'Nova' in page.locator('.person').inner_text(),'Search')
            page.click('#clear')
            page.select_option('#region','Capital Wasteland')
            require(page.locator('.loc').count()>0 and all(s.lower()=='capital wasteland' for s in page.locator('#results .loc .kicker').all_inner_texts()),'Region')
            page.click('#clear')
            page.select_option('#tier','Shark')
            require(page.locator('.prize').count()>0 and all('350 caps' in s for s in page.locator('.prize').all_inner_texts()),'Caps')
            page.click('#clear')
            page.select_option('#show','filmed')
            require(page.locator('.person').count()==data['stats']['filmed'],'Film filter')
            page.click('#clear')
            page.select_option('#show','won')
            require(page.locator('.prize').count()==data['stats']['won'],'Played wins filter')
            page.click('#clear')
            count=0
            for v in data['roster']:
                page.select_option('#venue',v['stop'])
                require(page.locator('#place').inner_text()==v['title'].split(' / ')[-1],v['stop'])
                if any(v['steps']) or any(a['shot'] for a in v['players']):
                    page.wait_for_function('Array.from(document.querySelectorAll("#takes img")).every(i=>i.complete && i.naturalWidth>0)')
                if not v['steps'][0]:continue
                require(page.locator('#lens video').get_attribute('src')=='film/'+v['steps'][0]['file'],'Wrong entrance')
                count+=1
            page.set_viewport_size({'width':1160,'height':830})
            page.select_option('#venue','nine')
            page.click('#playall')
            page.wait_for_function('document.querySelector("#lens video").currentTime>.18')
            page.evaluate('document.querySelector("#lens video").currentTime=document.querySelector("#lens video").duration-.2')
            page.wait_for_function('document.querySelector("#lens video").src.endsWith("nine-door-1.mp4")')
            page.locator('button[data-n="27"]').click()
            require(page.locator('#lens video').get_attribute('src')=='film/nine-27.mp4','Opponent shot')
            if data['trailer']:
                page.click('#trailer')
                page.wait_for_function('document.querySelector("dialog video").currentTime>.2')
                page.keyboard.press('Escape')
                require(page.evaluate('document.querySelector("dialog video").paused'),'Video still running')
            require(not errors,errors)
            print('OK. 5 screen widths, search, filters, all stops,',count,'approaches, playback and sequencing.')
        finally:
            browser.close()

if __name__=='__main__':run()
