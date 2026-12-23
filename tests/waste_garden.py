"""Native foraging and crafting at road settlements. Run on the QA profile.

Only the initial approach is staged. The controller must own the object,
and the native recipe category or inventory change is the success signal.
"""
import json
import math
import time
from waste_cases import aim
from waste_playtest import REGIONS,WORK
from waste_rooms import face,neutral,dismiss,where

CATEGORIES={'load':0x153621,'camp':0x13b2c0,'bench':0x13b2c1}

def approach(q,r,data,label,photo):
    x,y,z=data['point']
    a,b,c=data['view']
    # A persistent map anchor is required to load the correct exterior
    # before sc_target can see a temporary workstation reference.
    s=1 if r.town_y>=0 else -1
    q.head()
    q.move(r.world+8,a-r.lane+r.side*242,b-r.town_y-595*s,c-r.town_z-5,None,2.8)
    q.until('player.GetParentWorldspace',q.id(r.world),18)
    dismiss(q,label)
    q.until('GetGlobalValue FCWRegion',r.number)
    q.until('GetActiveMenuMode',0)
    pos=where(q)
    d=math.dist((a,b,c),pos)
    print('Garden',label,q.id(data['id']),pos,'shift',round(d,1),flush=True)
    q.assert_(d<54,(label,'approach',pos))
    face(q,math.degrees(math.atan2(x-a,y-b)),-27)
    if photo:q.snap(label)
    neutral(q)
    target=q.id(data['id'])
    if not aim(q,target,True,prepare=True,align=True):
        q.snap(label+'-miss')
        raise AssertionError((label,'no target',target))
    q.equal('GetCrosshairRef',target)
    return target

def harvest(q,r,data,label,photo):
    target=approach(q,r,data,label,photo)
    expr=f"player.GetItemCount {data['item']:08X}"
    initial=q.get(expr)
    q.xr('btn a press 165')
    time.sleep(.94)
    q.until(expr,initial+data['count'],2)
    q.equal('GetActiveMenuMode',0)
    # A harvested plant may still be the nearest target for a few frames.
    if q.get('GetCrosshairRef')==target:
        q.xr('btn a press 165')
        time.sleep(.6)
    q.equal(expr,initial+data['count'])
    print('Garden harvested',label,data['crop'],initial,'to',q.get(expr),flush=True)

def recipes(q,r,kind,data,label,photo):
    if r is None:
        from waste_reference import native_position,notices
        ref,offset=data
        # Both benches are temporary references. Load the grid via the
        # persistent general-store door, using its local coordinate frame.
        native_position(q,'00106373',offset)
        q.until('player.GetParentWorldspace','000DA726',12)
        notices(q,label)
        neutral(q)
        aligned=aim(q,ref,True,prepare=True,align=True)
        if not aligned:q.snap(label+'-miss')
        q.assert_(aligned,(label,'no target',ref))
        q.equal('GetCrosshairRef',ref)
    else:approach(q,r,data,label,False)
    start=time.monotonic()
    q.xr('btn a press 165')
    time.sleep(.64)
    mode=q.get('GetActiveMenuMode')
    delay=time.monotonic()-start
    print('Garden first response',label,mode,round(delay,2),'seconds',flush=True)
    if mode==1001 and kind=='camp':
        q.snap(label+'-options')
        q.xr('btn a press 165')
        time.sleep(1.1)
        mode=q.get('GetActiveMenuMode')
    if mode==1059:
        values=[q.get(f'GetUIFloat "RecipeMenu/{key}"') for key in ('visible','alpha','NOGLOW_BRANCH/visible')]
        print('Garden underlying menu',values,flush=True)
        if label=='quiet-display' and values[0]==1:
            q.go('SetUIFloat "RecipeMenu/visible" 0')
            time.sleep(.5)
        q.snap(label+'-tutorial')
        # VDSG help names B as Close. A is deliberately ignored here.
        q.xr('btn b press 132')
        time.sleep(.94)
        if label=='quiet-display' and values[0]==1:
            q.go('SetUIFloat "RecipeMenu/visible" 1')
            time.sleep(.36)
        mode=q.get('GetActiveMenuMode')
    category=q.get('GetRecipeMenuCategory')
    selection=q.get('GetRecipeMenuSelection')
    print('Garden craft',label,mode,category,selection,flush=True)
    if photo or mode==0:q.snap(label+'-craft')
    q.assert_(mode==1077,(label,'not a recipe menu',mode))
    q.assert_(category in (CATEGORIES[kind],f'{CATEGORIES[kind]:08X}'),(label,'wrong category',category))
    if label in ('bookcraft','workshop'):
        make_plan(q,label)
    for j in range(3):
        if q.get('GetActiveMenuMode')!=1077:break
        q.xr('btn b press 119')
        time.sleep(1.38)
        menu=q.get('GetActiveMenuMode')
        print('Garden close',label,j,menu,flush=True)
        if not menu:break
        if menu!=1077:
            q.snap(label+'-close')
            break
    q.until('GetActiveMenuMode',0,3)
    q.assert_(delay<4,('Slow menu',label,round(delay,2)))

def run(q,case):
    mode=case.rstrip('12345678')
    if mode=='quietcraft':
        # Diagnostic only. Leave every record loaded and change only the
        # existing recipe condition, in memory, without saving the game.
        q.equal('GetGlobalValue FCCityPlansEnabled',1)
        q.go('set FCCityPlansEnabled to 0')
        q.equal('GetGlobalValue FCCityPlansEnabled',0)
        mode=case='stockcraft'
    roads=json.loads((WORK/'roads.json').read_text())['roads']
    q.go('tdetect')
    q.go('SetGS iXPBase 30000')
    if mode!='stockcraft':q.call('Begin','0 1')
    q.go('set GameHour to 16.2')
    errors=[]
    for n in map(int,case[len(mode):] or ('1' if mode=='stockcraft' else '12345678')):
        r=REGIONS[n-1]
        info=roads[n-1]
        if mode=='gather':
            selected=[(str(i),info['crops'][i]) for i in (0,5,7,8,10,14)]
        elif mode=='craft':
            selected=[(k,info['workshops'][k]) for k in ('bench','load','camp')]
        elif mode=='stockcraft':
            # Approach both from the street. The rear ray can catch the
            # general store's awning even with the full bench in view.
            selected=[('bench',('00171B9B',(391,293,-17))),('load',('00171B9A',(389,53,-18)))]
            r=None
        else:raise ValueError(mode)
        for k,entry in selected:
            tag=f'{mode}{n}-{k}'
            try:
                if mode=='gather':harvest(q,r,entry,tag,k=='0')
                else:recipes(q,r,k,entry,tag,n in (1,5,8))
                q.equal('player.GetDead',0)
            except (AssertionError,RuntimeError) as exc:
                print('Garden failure',tag,str(exc),flush=True)
                errors.append((tag,str(exc)))
                q.xr('input clear')
                if q.get('GetActiveMenuMode')!=0:raise
    q.assert_(not errors,errors)

def shelf(q,op,category=0,page=0):
    return q.get(f'Call (CompileScript "FilthyCasual/City/Blueprints.txt") {op} {category} {page}')

def workbench(q,case):
    q.go('tdetect')
    q.go('SetGS iXPBase 30000')
    q.go('set GameHour to 16.2')
    q.equal('GetGlobalValue FCCityPlansEnabled',1)
    q.equal('GetGlobalValue FCCityVolume',0)
    q.assert_(shelf(q,0)==0,'Initial volume')
    if case=='workhelp':
        recipes(q,None,'bench',('00171B9B',(391,293,-17)),'quiet-display',True)
        return
    # Starter scrap only, no plan items or free construction.
    q.go('player.AddItem SpareParts 120 1')
    q.assert_(q.get('player.GetItemCount SpareParts')>=120,'Scrap supplied')
    q.equal('GetGlobalValue FCCityFreeBuilding',0)
    q.assert_(shelf(q,1)>128,'Shelters span multiple volumes')
    q.assert_(shelf(q,3,0,0)==-1 and shelf(q,3,0,250)==-1,'Invalid volumes rejected')
    q.assert_(shelf(q,0)==0,'Invalid selection changed the volume')
    if case=='bookcraft':
        q.assert_(shelf(q,3,0,1)==1,'Choose Shelters')
    else:
        wrist_plans(q)
    q.equal('GetGlobalValue FCCityVolume',1)
    recipes(q,None,'bench',('00171B9B',(391,293,-17)),case,True)
    q.assert_(shelf(q,4)==0,'Reset blueprint filter')
    q.equal('GetGlobalValue FCCityVolume',0)
    q.equal('player.GetDead',0)

def make_plan(q,label):
    catalog=int(q.get('GetModIndex "Filthy City Plans.esp"'))
    from waste_playtest import ROOT
    rows=json.loads((ROOT/'build/city-qa/report.json').read_text())
    allowed={int(r['plan'],16):r for r in rows if r['volume']==1}
    q.assert_(len(allowed)==128,'First volume full')
    from pete_scene import advance
    for i in range(24):
        name=q.get('GetRecipeMenuSelection')
        code=int(name,16) if isinstance(name,str) else int(name)
        print('Garden choose',i,name,flush=True)
        if code>>24==catalog:
            fid=(code&0xffffff)-0x800000
            q.assert_(fid in allowed,('Wrong plan',name))
            break
        advance(q.xr,1)
    else:raise RuntimeError('Could not find blueprints with the controller')
    idcode=(catalog<<24)+fid
    selected=allowed[fid]
    cost=selected['scrap']
    raw='player.GetItemCount SpareParts'
    product=f'player.GetItemCount {idcode:08X}'
    stock=q.get(raw)
    before=q.get(product)
    q.snap(label+'-make')
    q.xr('btn a press 152')
    time.sleep(.94)
    mode=q.get('GetActiveMenuMode')
    if mode==1016:
        q.snap(label+'-count')
        q.xr('btn a press 169')
        time.sleep(1.03)
    mode=q.get('GetActiveMenuMode')
    print('Garden transaction',label,name,'mode',mode,'price',cost,'stock',stock,'to',q.get(raw),
          'plan',product,before,'to',q.get(product),flush=True)
    if mode!=1077:q.snap(label+'-result')
    q.until(product,before+1,3)
    q.equal(raw,stock-cost)
    q.assert_(q.get(f'ListGetFormIndex aaaWFAllPlans {idcode:08X}')>=0,'Forts plan registration')
    q.equal('GetActiveMenuMode',1077)

def wrist_plans(q):
    from field_parity import enter_quick,raise_wrist
    q.head(-13)
    raise_wrist(q.xr)
    enter_quick(q.xr,q.state,q.pid,True)
    def menu(title):
        p={}
        for _ in range(16):
            p=q.state('wrist-settings-state.json')
            if p.get('pid')==q.pid and p.get('title')==title and p.get('onArm'):
                return p
            time.sleep(.16)
        raise RuntimeError(('Missing wrist page',title,p))
    def device(button):
        q.go('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
        time.sleep(.8)
    def choose(title,word):
        for _ in range(16):
            now=menu(title)
            rows=now['labels']
            q.assert_(word in rows,('No label',word,rows))
            idx=now['selected']
            if rows[idx]==word:
                q.xr('btn a press 164')
                time.sleep(.85)
                return
            q.xr('stick r 0 -1')
            time.sleep(.166)
            q.xr('stick r 0 0')
            time.sleep(.51)
        raise RuntimeError(('Wrist navigation stalled',word))
    device(7155)
    menu('FILTHY / WORLD')
    device(7122)
    # The same underlying controller surface remains raised.
    choose('ROBCO SETTLEMENTS','Workbench plans')
    q.snap('plans')
    choose('WORKBENCH PLANS','Shelters')
    p=menu('PLANS / Shelters')
    print('Garden volumes',p['labels'],p['values'],flush=True)
    q.assert_(len(p['labels'])==3 and p['labels'][0].startswith('1. '),'Shelters page')
    choose('PLANS / Shelters',p['labels'][0])
    q.until('GetGlobalValue FCCityVolume',1)
    p=menu('PLANS / Shelters')
    q.assert_(p['values'][0]=='ON',p['values'])
    q.snap('shelters')
    for _ in range(4):
        q.xr('btn b press 166')
        time.sleep(.48)
    q.head()
    time.sleep(1.2)
    q.equal('GetActiveMenuMode',0)
