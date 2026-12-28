'''Optional headless check of the generated, file-only local report.
Pass --screens to temporarily keep one desktop screenshot in the QA scratch directory.
'''
import argparse
from playwright.sync_api import sync_playwright
from installer_release import OUT,WORK,read,safe,need,PACKAGE,digest


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--screens',action='store_true')
    args=p.parse_args()
    record=read(OUT/'verified.json')
    need(record['archive']==digest(PACKAGE),'Wrong package')
    with sync_playwright() as api:
        browser=api.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking','--disable-gpu'])
        try:
            context=browser.new_context(offline=True,viewport={'width':1380,'height':930})
            page=context.new_page()
            page.set_default_timeout(6000)
            errors=[]
            page.on('pageerror',lambda exc:errors.append(str(exc)))
            page.goto(safe(OUT/'index.html').as_uri(),wait_until='load')
            need(not errors and page.locator('summary.mod').count()==31,('Broken navigation',errors))
            need(page.locator('#zip').evaluate('(e)=>e.href')==PACKAGE.as_uri(),'Link goes to wrong archive')
            if args.screens:
                page.screenshot(path=safe(WORK/'report.png'))
            rooms=[m for v in record['cases'].values() if v['passed'] for m in v['events'] if m['label']=='rail survey']
            if rooms:
                need(page.locator('#venuePick option').count()==len(rooms),'Rooms missing')
                for i in range(len(rooms)):
                    page.select_option('#venuePick',index=i)
                    selected=page.locator('#venuePick option:checked').text_content().split(' · ')[-1]
                    entry=next(m for m in rooms if m['table']==selected)
                    need(page.locator('#laneDots circle').count()==entry['levelSpots'] and
                         page.locator('#laneDots path').count()==16-entry['levelSpots'],'Incorrect room map')
                if args.screens:
                    page.locator('#venues').screenshot(path=safe(WORK/'venues.png'))
            for w in (1380,835,390,320):
                page.set_viewport_size({'width':w,'height':930})
                need(page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),('Horizontal scrollbar',w))
            page.locator('#filters button').nth(1).click()
            need(page.locator('summary.mod').count()==8,'Quick start mismatch')
            page.locator('#filters button').first.click()
            page.fill('#search','pool table minigame')
            need(page.locator('summary.mod').count()==2,'Pool dependency mismatch')
            page.locator('summary.mod').first.click()
            need(page.locator('#inventory details[open]').count()==1,'Cannot open status')
            page.fill('#search','')
            move=page.locator('#move')
            move.press('End')
            page.locator('#angle').click()
            before=page.locator('#beam').get_attribute('transform')
            move.press('Home')
            need(before==page.locator('#beam').get_attribute('transform'),'Lock drift')
            page.locator('#angle').click()
            need(before!=page.locator('#beam').get_attribute('transform'),'Unlock stuck')
            page.locator('#center').click()
            for i,(name,clip) in enumerate(record['takes'].items()):
                page.locator('#playlist button').nth(i).click()
                page.wait_for_function('file=>player.currentSrc.endsWith(file)&&player.readyState>=1',arg=clip['file'])
                dim=page.locator('video').evaluate('e=>[e.videoWidth,e.videoHeight,e.duration]')
                need(dim[:2]==[clip['width'],clip['height']] and abs(dim[2]-clip['frames']/clip['fps'])<.5,('Player mismatch',name,dim))
                page.locator('#chapters button').last.click()
                page.wait_for_function('player.readyState>=2 && !player.seeking')
                page.locator('video').evaluate('e=>e.pause()')
            need(not errors,errors)
            print('Review passed. 4 widths, links, 31 modules, filters, lock and unlock,',len(record['takes']),'videos.')
        finally:
            browser.close()


if __name__=='__main__':main()
