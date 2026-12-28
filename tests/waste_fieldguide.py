"""Exercise the offline map only. Does not interact with a game or a user browser."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
guide=ROOT/'outputs/The-Long-Haul-Atlas.html'
work=ROOT/'work/waste-qa'
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    try:
        tab=browser.new_page(viewport={'width':1336,'height':988})
        errors=[]
        tab.on('pageerror',lambda error:errors.append(str(error)))
        tab.goto(guide.as_uri())
        tab.wait_for_selector('#chart svg',timeout=5000)
        tab.screenshot(path=work/'atlas-large.jpg',quality=85,full_page=True)
        for width in (1336,996,728,512,320):
            tab.set_viewport_size(dict(width=width,height=900))
            for i in range(8):
                tab.locator('#regions button').nth(i).click()
                check=tab.evaluate("""()=>{
                  const s=state[region],d=data[region],n=s.plan,said=id('quote').textContent;
                  id('next').click();
                  const m=s.plan;
                  if(n%4===m%4 || n>>2===m>>2)throw Error('reroll');
                  id('back').click();
                  if(n!==s.plan)throw Error('back');
                  id('time').click();
                  if(said===id('quote').textContent)throw Error('dialogue');
                  id('time').click();
                  for(let x=0;x<16;x++){
                    let drop=id('pick');
                    drop.value=x;drop.dispatchEvent(new Event('change'));
                    if(s.plan!==x || document.querySelectorAll('#chart path').length<13)throw Error('plan '+x);
                  }
                  return [region,document.documentElement.scrollWidth,innerWidth,
                           [...document.querySelectorAll('#chart text')].filter(t=>t.getBBox().width>t.previousSibling.width.baseVal.value).map(t=>t.textContent)];
                }""")
                assert check[0]==i and check[1]<=check[2],check
                if check[3]:print(width,i+1,'narrow label',check[3])
            print('Replayed',width,flush=True)
        tab.screenshot(path=work/'atlas-small.jpg',quality=85,full_page=True)
        assert not errors,errors
        print('640 selections, 40 rolls with comparison and dialogue checks')
    finally:browser.close()
