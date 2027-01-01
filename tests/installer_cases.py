"""Live tests of the ZIP. Never open a second camera or use desktop input."""
from pathlib import Path
import json
import os
import runpy
import sys
import time
import math

def mark(q, label, **detail):
    state=q.state()
    record=dict(t=time.perf_counter(),frame=state['frame'],label=label,**detail)
    with (q.session/'audit-events.jsonl').open('a',encoding='utf-8') as f:
        f.write(json.dumps(record)+'\n')
    print('CHECK',label,detail,flush=True)

def ready(q,*args):
    q.xr('spectator off','capture lens 0 0','human off','input clear')
    if q.expr('GetActiveMenuMode') in (1002,1003,1023) and q.state('wrist-settings-state.json').get('title','').startswith('CONTROLS / SLOT'):
        q.pose('btn b press 350',delay=1.3)
    runpy.run_path(str(q.root/'tests/picture_scenes.py'))['_shut'](q)

def light_step(q,row,steps):
    (q.session/'light-step.json').unlink(missing_ok=True)
    q.command(f'sc_test_light {row} {steps}')
    for _ in range(45):
        reply=q.state('light-step.json')
        if reply.get('row')==row:return reply['value']
        time.sleep(.08)
    raise RuntimeError('No response to LIGHT setting '+str(row))

def lamp(q):
    """Operate the settings API through the same row actions as the Pip-Boy."""
    ready(q)
    q.neutral()
    q.go('player.SetWeaponOut 0')
    down='hand l to grip -.24 .90 -.36 4 25 -6 1020'
    point='hand l to grip -.20 1.20 -.59 36 -8 -6 1020'
    front='head to 0 1.23 0 0 -10 0 2190'
    turn='head to 0 1.23 0 -36 -4 0 2190'
    def read(tag,**extra):
        time.sleep(1.25)
        c=q.core()
        w=c['wristLight']
        h=c['headLamp']
        mark(q,tag,**extra,**{k:w[k] for k in ('origin','direction','nativeOn','lampBound','cordNodes',
            'cordSpan','beamBound','projectedDraws','projectedFailures','projectedResult')},
            head=h,lens=c.get('lampLens'),headTracking=c.get('trackedHead'),hand=c.get('nativeGripTracking',[None])[0])
        return w,h
    original=q.core()['headLamp']['on']
    start=light_step(q,0,0)
    try:
        q.pose(front,down,delay=2.51)
        q.go('TogglePipBoyLight 0')
        read('native off',start=start)
        enabled=light_step(q,0,1)
        if light_step(q,1,-1)!='WRIST':raise RuntimeError('Left must select WRIST')
        q.go('TogglePipBoyLight 1')
        time.sleep(.85)
        a,_=read('wrist down',row=enabled)
        q.pose(point,delay=1.17)
        b,_=read('wrist raised')
        mode=light_step(q,1,2)
        if mode!='HEAD':raise RuntimeError('Repeated right must hold HEAD')
        c,h=read('head forward',row=mode)
        q.pose(turn,delay=2.57)
        d,j=read('head turned')
        q.pose(down,delay=1.17)
        e,_=read('head held, hand lowered')
        disabled=light_step(q,0,-1)
        f,disabled_head=read('addon disabled',row=disabled)
        q.pose(front,point,delay=2.57)
        g,turned_head=read('disabled after turn')
        on=light_step(q,0,1)
        u,_=read('addon reenabled',row=on)
        wrist=light_step(q,1,-2)
        if wrist!='WRIST':raise RuntimeError('Repeated left must hold WRIST')
        v,_=read('return to wrist',row=wrist)
        q.go('TogglePipBoyLight 0')
        z,_=read('native extinguished')
        checks=dict(wrist_aim=math.dist(a['direction'],b['direction'])>.22 and math.dist(a['origin'],b['origin'])>5,
            head_found=h['on'] and h['found'] and j['found'],
            head_aim=math.dist(c['direction'],d['direction'])>.25,
            hand_independent=math.dist(d['direction'],e['direction'])<.12 and math.dist(d['origin'],e['origin'])<3,
            cord=d['cordNodes']>0 and abs(d['cordSpan']-e['cordSpan'])>2,
            enabled=all(w['nativeOn'] and w['lampBound'] and not w['projectedFailures'] for w in (a,b,c,d,e,u,v)),
            raster_work=e['projectedDraws']>a['projectedDraws'] and v['projectedDraws']>g['projectedDraws'],
            inactive_pose=not disabled_head['found'] and not turned_head['found'],
            disabled=g['projectedDraws']==f['projectedDraws'] and g['nativeOn'] and f['nativeOn'],
            native_off=not z['nativeOn'])
        if os.getenv('FC_QA_FLASHLIGHT')=='1':
            rt=os.getenv('FC_QA_FLASHLIGHT_RT')=='1'
            log=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/SeatedControls.log')
            lines=[s for s in log.read_text(errors='replace').splitlines() if 'RT requested=' in s]
            matches=sum(f'RT requested={int(rt)} composite recent={int(rt)}' in s for s in lines)
            mark(q,'renderer',rt=rt,matches=matches,samples=len(lines))
            checks['renderer']=matches>=3
            if rt:
                del checks['raster_work']
                checks['rt_composite']=matches>=3 and matches==len(lines)
        mark(q,'light results',**checks)
        if not all(checks.values()):raise RuntimeError(('Light checks failed',[k for k,v in checks.items() if not v]))
    finally:
        q.go('TogglePipBoyLight 0')
        if light_step(q,0,0)!=start:light_step(q,0,1 if start.upper()=='ON' else -1)
        if q.core()['headLamp']['on']!=original:light_step(q,1,1 if original else -1)
        q.pose('input clear','head to 0 1.14 0 0 0 0 1070',
               'hand l to grip -.22 .77 -.24 0 30 0 1150',
               'hand r to grip .22 .77 -.24 0 30 0 980',delay=1.53)

def parity(q):
    import field_parity
    ready(q)
    q.neutral()
    q.go('player.SetWeaponOut 0')
    pages={}
    def publish(name):
        data=q.state('wrist-settings-state.json')
        mark(q,name,settings=data)
        time.sleep(1.15)
    def receive(name='state.json'):
        data=q.state(name)
        if name=='wrist-settings-state.json' and data.get('pid')==q.pid:
            key=(data['onArm'],data['title'],data['selected'])
            if key not in pages:
                pages[key]=data
                mark(q,'arm' if key[0] else 'full',settings=data)
                time.sleep(.7)
        return data
    try:
        (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
        field_parity.check(q.xr,q.ttr,receive,lambda n:publish(n),q.pid,q.core)
        mark(q,'parity',visited=len(pages),titles=sorted({p[1] for p in pages}))
    finally:
        q.neutral()
        ready(q)

def wait_item(q,name,check,timeout=6):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        v=q.state(name)
        if v and check(v):return v
        time.sleep(.09)
    raise RuntimeError(('Timed out',name,str(q.state(name))[:450]))

def controller_exit(q):
    # Use only the left trigger. Do not mask a missed close with the console.
    before=q.core()['menu']
    if not before:raise RuntimeError('Pip-Boy closed before trigger')
    q.pose('trigger l 0',delay=.45)
    # Hold only long enough to see the trigger down in several frames.
    # Keeping it down through the transition can reopen the full device.
    t=time.monotonic()
    first=q.state()['frame']
    q.xr('trigger l .99')
    try:
        while time.monotonic()-t<.34:
            time.sleep(.02)
            if time.monotonic()-t>=.155 and q.state()['frame']>=first+4:break
    finally:
        q.xr('trigger l 0')
    mark(q,'exit tap',heldFrames=q.state()['frame']-first,ms=round((time.monotonic()-t)*1000))
    end=time.monotonic()+5
    off=0
    while time.monotonic()<end:
        time.sleep(.13)
        off=off+1 if not q.core()['menu'] else 0
        if off>=3 and time.monotonic()-t>1.7:
            mark(q,'closed with trigger',menu=0)
            return
    raise RuntimeError('Full Pip-Boy did not close on the left trigger')


def open_full_quick(q,motion):
    import field_parity
    (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
    motion['run'](q,mark,{},'wrist','open')
    count=field_parity.enter_quick(q.xr,q.state,q.pid,False)
    mark(q,'quick',onArm=False,grips=count)


def settings(q,on_arm):
    import field_parity
    ready(q)
    q.neutral()
    q.go('player.SetWeaponOut 0')
    if not on_arm:
        for _ in range(30):
            if not q.expr('player.IsWeaponOut'):break
            time.sleep(.1)
        return open_full_quick(q,runpy.run_path(str(q.root/'tests/qa_terminal_motion.py')))
    (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
    q.pose('head pose 0 1.11 0 0 -10 0','hand l grip pose -.23 .75 -.27 0 24 -8',
           'hand r grip pose .2 .78 -.3 0 18 9',delay=.9)
    field_parity.raise_wrist(q.xr)
    count=field_parity.enter_quick(q.xr,q.state,q.pid,True)
    mark(q,'quick',onArm=True,grips=count)
    q.pose('head to 0 1.11 0 5 -26 0 900','hand l to grip .15 1.035 -.41 -137.95 19.6 -167.1 1050',
           'hand r to grip .32 .72 -.24 5 36 9 950',delay=1.5)

def world(q,name):
    q.device(7155)
    page=wait_item(q,'wrist-settings-state.json',lambda p:p.get('title')=='FILTHY / WORLD')
    idx=page['labels'].index(name)
    if idx>4:raise RuntimeError(('Unexpected row',name))
    mark(q,'world',row=idx,action=name,settings=page)
    q.device(7120+idx)

def bot(q,mode='arm'):
    # No access to the player's clips. The recorder saves private takes under SEATED_TEST_DIR.
    arm=mode!='full'
    if mode not in ('full','arm','movie'):raise ValueError(mode)
    if q.expr('IsModLoaded "RobCo Eyebot.esp"')!=1:raise RuntimeError('No robot master')
    if q.state('eyebot-perf.json').get('recorderInstalled')!=1:raise RuntimeError('No recorder')
    telemetry=('eyebot-arm-state','eyebot-wrist-drive','eyebot-native-snapshot','eyebot-export-status','clip-playback')
    for name in telemetry:(q.session/(name+'.json')).unlink(missing_ok=True)
    def check(tag,**props):
        current=wait_item(q,'eyebot-arm-state.json',lambda a:a.get('pid')==q.pid and all(a.get(k)==v for k,v in props.items()))
        mark(q,tag,robot=current,perf=q.state('eyebot-perf.json'))
        return current
    def choose(code,delay=.9):
        q.device(code)
        time.sleep(delay)
    settings(q,arm)
    try:
        world(q,'Eyebot recorder')
        time.sleep(1.4)
        if arm:check('standby',state=0,library=0)
        else:mark(q,'full standby',menu=q.expr('GetActiveMenuMode'))
        choose(7107,1.6)
        if arm:
            library=check('library',library=1)
            if library['count']==0 and library['selection']!=7110:raise RuntimeError('Empty library must offer Back')
        else:mark(q,'full library',menu=q.expr('GetActiveMenuMode'))
        if arm:
            # The native Pip-Boy drops navigation when the right controller
            # withdraws. Bring it back to the display before using the stick.
            import field_parity
            field_parity.raise_wrist(q.xr)
            focus=(q.session/'filthy-focus.csv').read_text().splitlines()[-1].split(',')
            if focus[-2]!='1':raise RuntimeError(('Wrist not in navigation mode',focus))
        q.pose('stick r 0 -.90',delay=.37)
        q.pose('stick r 0 0',delay=1)
        q.pose('btn b press 320',delay=1.2)
        if not arm:
            mark(q,'back',menu=q.expr('GetActiveMenuMode'))
            return
        check('back',library=0)
        choose(7102)
        check('launch',state=1)
        q.pose('head to 0 1.11 0 4 -20 0 1300','hand r to grip .28 .76 -.22 0 -10 0 800',delay=1.4)
        q.pose('stick l 0 .50','trigger l .65',delay=1.4)
        first=wait_item(q,'eyebot-wrist-drive.json',lambda p:len(p.get('target',[]))==3)
        q.pose('stick l .45 .2','trigger l 0','stick r -.32 0',delay=1.6)
        second=q.state('eyebot-wrist-drive.json')
        q.pose('stick l 0 0','stick r 0 0',delay=.85)
        mark(q,'drive',first=first,last=second)
        if math.dist(first['target'],second['target'])<1 or abs(second['yaw']-first['yaw'])<.01:
            raise RuntimeError('One or both sticks had no effect')
        choose(7103)
        check('park',state=2)
        choose(7104,1.7)
        photo=wait_item(q,'eyebot-native-snapshot.json',lambda p:p.get('savedProof') and p.get('displayed'))
        mark(q,'photo',photo=photo)
        if mode=='movie':
            choose(7105,1)
            check('record',state=3)
            time.sleep(2.4)
            choose(7102)
            check('review',state=4)
            choose(7106)
            saved=wait_item(q,'eyebot-export-status.json',lambda p:'status' in p,66)
            mark(q,'save',movie=saved)
            if saved['status']!=0 or saved.get('frames',0)<24 or saved['frames']!=saved['restoredFrames']:
                raise RuntimeError(('Export failed',saved))
            choose(7107,2.3)
            check('saved library',library=1)
            mark(q,'playback',decode=wait_item(q,'clip-playback.json',lambda p:p.get('frame',0)>=12))
            choose(7110)
        choose(7109)
        check('stow',state=0)
    finally:
        q.xr('stick l 0 0','stick r 0 0','trigger l 0')
        if arm and q.state('eyebot-arm-state.json').get('state') in (1,2):choose(7109)
        q.neutral()
        time.sleep(.65)
        ready(q)

def wheels(q):
    ready(q)
    q.go('player.SetWeaponOut 0')
    q.pose('input clear','head pose 0 1.1 0 0 -9 0',
           'hand l grip pose -.35 .60 -.10 0 0 0','hand r grip pose .35 .60 -.10 0 0 0',delay=.95)
    for hand,name,hold,tap in ((0,'aid','r','l'),(1,'weapons','l','r')):
        for event,d in [(hold+' on',.18),(tap+' on',.115),(tap+' off',.125),(tap+' on',.17)]:
            sent=time.monotonic()
            q.xr('thumbrest '+event)
            time.sleep(max(.005,sent+d-time.monotonic()))
        q.pose('thumbrest l off','thumbrest r off',delay=.8)
        initial=q.core()
        n=initial['wheelPages']
        if initial['openHand']!=hand or n<2:raise RuntimeError(('Wheel unavailable',name,n,initial['openHand']))
        pages={}
        for i in [*range(n),*range(n-2,-1,-1)]:
            if pages:q.pose(('btn a' if i not in pages else 'btn x')+' press 180',delay=.62)
            view=q.core()
            slots=[p['slot'] for p in view['previews']]
            forms=[p['form'] for p in view['previews']]
            mark(q,name,page=view['wheelPage'],total=n,slots=slots,forms=forms,open=view['openHand'])
            if (view['openHand']!=hand or view['wheelPage']!=i or len(slots)<2 or len(set(slots))!=len(slots) or
                6 not in slots or (i in pages and pages[i]!=forms) or (i not in pages and forms in pages.values())):
                raise RuntimeError(('Wrong page or duplicated wheel',i,view['wheelPage'],slots))
            pages[i]=forms
            time.sleep(1)
        q.pose('btn b press 185',delay=.75)
        end=q.core()
        if end['openHand']!=-1 or end['previews'] or end['menu']:raise RuntimeError('Wheel stuck open '+name)
        mark(q,'closed',which=name)
    q.neutral()

def frame_clock(q):
    # Deliberately withhold all credits. Free must wake the blocked waiter
    # without needing a step or waiting for the diagnostic timeout.
    state=q.state()
    if state.get('paceMode')!='free' or state.get('stepsPending')!=0:
        raise RuntimeError('Need an idle live clock')
    try:
        q.xr('pace timeout 1800','pace step')
        time.sleep(.18)
        first=q.state()['frame']
        time.sleep(.24)
        held=q.state()['frame']
    finally:
        release=time.perf_counter()
        q.xr('pace free','pace timeout 30000')
    after=wait_item(q,'state.json',lambda d:d.get('paceMode')=='free' and d['frame']>=held+3,timeout=4)
    ms=round((time.perf_counter()-release)*1000)
    mark(q,'frame gate',first=first,held=held,restarted=after['frame'],elapsedMs=ms,pending=after['stepsPending'])
    if first!=held or ms>=1000 or after['stepsPending']!=0:
        raise RuntimeError('Could not verify frame pacing without a credit')


def cancel_mapping(q):
    # Read the controller layer itself. Nothing is applied or saved.
    def observe(tag,expected):
        (q.session/'controls-state.json').unlink(missing_ok=True)
        q.command('sc_controls_state')
        d=wait_item(q,'controls-state.json',lambda d:'phase' in d,timeout=4)
        mark(q,tag,phase=d['phase'],draining=d['draining'],selection=d['selected'],
             slot=d['slot'],bank=d['mode'],visible=d['visible'])
        if d['phase']!=expected or d['draining'] or not d['visible']:
            raise RuntimeError(('Mapping focus or capture failed',tag,d['phase'],d['draining']))
        return d
    start=observe('editor ready',0)
    if not 0<=start['selected']<len(start['bindings']):raise RuntimeError('Expected a binding, never an action button')
    q.pose('btn a press 185',delay=.92)
    observe('listening',2)
    q.pose('btn y press 155',delay=.68)
    observe('binding preview',3)
    q.pose('btn b press 185',delay=.82)
    end=observe('cancelled binding',0)
    if any(start[key]!=end[key] for key in ('slot','mode','selected','bindings')):
        raise RuntimeError('Cancel changed a binding or the selected row')

def select_filthy(q,view,gesture):
    """Exercise the actual inputs. Leave the page up for stereo inspection."""
    import field_parity
    arm=view=='arm'
    if gesture not in (('together','grip') if arm else ('point','resting')):
        raise ValueError((view,gesture))
    ready(q)
    q.neutral()
    q.go('player.SetWeaponOut 0')
    path=q.session/'wrist-settings-state.json'
    def owner():
        fields=(q.session/'filthy-focus.csv').read_text().splitlines()[-1].split(',')
        if int(fields[0])!=q.pid:raise RuntimeError('Old focus sample')
        return int(fields[2])
    if arm:
        field_parity.raise_wrist(q.xr)
        if owner()!=1:
            # Establish Data one step back from FILTHY, independently of
            # which category the loaded fixture started on.
            path.unlink(missing_ok=True)
            field_parity.enter_quick(q.xr,q.state,q.pid,True)
        q.pose('trigger r 1',delay=.35)
        try:q.pose('grip l squeeze 180',delay=.9)
        finally:q.pose('trigger r 0',delay=.4)
    else:
        motion=runpy.run_path(str(q.root/'tests/qa_terminal_motion.py'))
        motion['run'](q,mark,{},'wrist','open')
    if owner()!=0:raise RuntimeError('Expected a stock category before entry')
    path.unlink(missing_ok=True)
    try:
        if gesture in ('point','grip'):
            # X on a stock category must not be intercepted to open FILTHY.
            q.pose('trigger r 1',delay=.35)
            q.pose('btn x press 180',delay=.6)
            q.pose('trigger r 0',delay=.4)
            if owner()!=0 or path.exists():raise RuntimeError('Hijacked stock X input')
        if not arm:
            q.pose('hand r grip pose .21 .78 -.26 -33 28 0',delay=.4)
            if gesture=='resting':q.pose('grip l .72',delay=.7)
            if owner()!=0:raise RuntimeError('Grip alone opened FILTHY')
            q.pose('trigger r pull 176',delay=1.1)
        elif gesture=='together':
            # Submit both edges in a single XR sample.
            q.pose('trigger r .99','grip r .92',delay=.23)
        else:
            q.pose('trigger r 1',delay=.35)
            if path.exists():raise RuntimeError('Trigger alone opened FILTHY')
            q.pose('grip r squeeze 180',delay=.9)
    finally:q.pose('trigger r 0','grip r 0','grip l 0',delay=.6)
    page=q.state(path.name)
    if not (owner()==(1 if arm else 2) and page.get('pid')==q.pid and page.get('onArm')==int(arm)
            and page.get('title')=='FILTHY / QUICK' and page.get('labels')):
        raise RuntimeError(('FILTHY entry failed',view,gesture,owner(),page))
    mark(q,'FILTHY entry',arm=arm,gesture=gesture,screen=page['title'])


def navigate(q,view='full',mode='tabs',option=''):
    """No injected widget IDs. Use only OpenXR controls after positioning."""
    if view not in ('arm','full') or mode not in ('tabs','pool','editor','bot','record','adjust','gear'):
        raise ValueError((view,mode))
    if mode=='tabs' and option in ('point','grip','resting','together'):return select_filthy(q,view,option)
    arm=view=='arm'
    before=q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"')
    if mode=='pool' and not before:raise RuntimeError('Start a rack first')
    natural=mode=='pool' or option=='tracked' and ((arm and mode in ('record','bot','tabs','editor')) or mode=='editor')
    if natural:
        ready(q)
        if mode=='pool':
            q.go('player.SetWeaponOut 0')
            wait_item(q,'pool-weapon.json',lambda state:not state.get('drawn'),timeout=4)
            time.sleep(.45)
        motion=runpy.run_path(str(q.root/'tests/qa_terminal_motion.py'))
        if arm:motion['run'](q,mark,{},'wrist','enter')
        else:open_full_quick(q,motion)
    else:settings(q,arm)
    if arm and not natural:
        # Approach the edge of the bezel from the right. Reaching straight
        # across the face of the screen hid it from the right eye.
        q.pose('head to 0 1.11 0 6 -27 0 750',
               'hand l to grip .16 1.045 -.36 -137.95 19.6 -167.1 780',
               'hand r to grip -.045 .96 -.28 0 -15 0 720',delay=1.15)
    def read(tag,predicate):
        p=wait_item(q,'wrist-settings-state.json',lambda p:p.get('pid')==q.pid and
                    bool(p.get('onArm'))==arm and predicate(p),timeout=3.5)
        if os.getenv('FC_QA_PLAYER')=='1' and tag in ('entry','next tab'):
            if not (p['count']==len(p['labels'])==len(p['values']) and
                    all(str(label).strip() for label in p['labels'])):
                raise RuntimeError(('Incomplete Core tab',p['title']))
            mark(q,'core tab',screen=p['title'],rows=p['labels'],values=p['values'],arm=arm)
        mark(q,tag,screen=p['title'],selected=p['selected'],rows=p['count'])
        return p
    def next_tab(current):
        # Let the previous page consume its release before another tap,
        # even if loading its icons stalled rendering in the previous frame.
        base=q.state()['frame']
        wait_item(q,'state.json',lambda s:s.get('frame',0)>=base+4,timeout=4)
        q.pose('btn x press 147' if natural else f'btn x press {q.held(285)}',delay=.94 if natural else .78)
        return read('next tab',lambda p:p['title']!=current['title'])
    def move(current,index):
        n=current['selected']
        for _ in range(len(current['labels'])+1):
            if n==index:return current
            # A long host frame can swallow a timed stick press and its
            # release. Require new game frames for both, and never re-send
            # a press when we cannot see the menu react.
            def stick(value,seconds):
                q.xr('stick r 0 '+value)
                begin=q.state()['frame']
                time.sleep(seconds)
                return wait_item(q,'state.json',lambda v:v.get('frame',0)>=begin+3,timeout=3)['frame']-begin
            try:
                held=stick('-.92' if n<index else '.92',.16)
            finally:
                neutral=stick('0',.30)
            current=read('stick',lambda p:p['title']==current['title'] and p['selected']!=n)
            if current['selected']!=n+(1 if n<index else -1):
                raise RuntimeError(('Stick skipped a row',n,current['selected'],held,neutral))
            n=current['selected']
        raise RuntimeError(('Row unreachable',index,n))
    try:
        p=read('entry',lambda d:d['title']=='FILTHY / QUICK')
        if mode=='tabs':
            seen={p['title']}
            for _ in range(6):
                p=next_tab(p)
                if p['title']=='FILTHY / QUICK':break
                if p['title'] in seen:raise RuntimeError('Tab loop')
                seen.add(p['title'])
            if len(seen)<2 or p['title']!='FILTHY / QUICK':raise RuntimeError('Incomplete tab cycle')
            mark(q,'tab cycle',titles=sorted(seen))
            move(move(p,1),0)
        elif mode in ('adjust','gear'):
            # Toggle the actual selected rows and read the values the UI
            # sends to both Pip-Boy layouts. Never edit a settings file.
            def change(page,label):
                if label not in page['labels']:raise RuntimeError(('Missing row',page['title'],label,page['labels']))
                idx=page['labels'].index(label)
                page=move(page,idx)
                initial=page['values'][idx]
                def click(previous):
                    first=q.state()['frame']
                    q.pose('btn a press 190',delay=.58)
                    # A new tutorial can take several frames to load. See
                    # both the press and release before sending another one.
                    until=time.monotonic()+4
                    while q.state()['frame']-first<16:
                        if time.monotonic()>=until:raise RuntimeError('Menu frame stall while selecting '+label)
                        time.sleep(.06)
                    time.sleep(.15)
                    return read('toggle',lambda d:d['title']==page['title'] and d['selected']==idx and
                                d['labels'][idx]==label and d['values'][idx]!=previous)
                alternate=click(initial)['values'][idx]
                restored=click(alternate)
                if restored['values'][idx]!=initial:raise RuntimeError(('Toggle did not restore',label))
                mark(q,'setting restored',row=label,original=initial,alternate=alternate)
                return restored
            def tab(page,title):
                for _ in range(7):
                    if page['title']=='FILTHY / '+title:return page
                    page=next_tab(page)
                raise RuntimeError('No tab '+title)
            if mode=='adjust':
                guides=p['values'][p['labels'].index('Weapon tutorials')]
                original=p['values'][p['labels'].index('Reload mode')]
                p=change(p,'Weapon tutorials')
                # Enabling guides deliberately enables manual reload.
                # Restore reload mode and then verify the original pair.
                r=p['labels'].index('Reload mode')
                if p['values'][r]!=original:
                    p=move(p,r)
                    q.pose('btn a press 165',delay=.6)
                    p=read('restore reload',lambda d:d['title']=='FILTHY / QUICK' and d['values'][r]==original)
                if p['values'][p['labels'].index('Weapon tutorials')]!=guides:
                    raise RuntimeError('Unexpected change to guides')
                p=change(p,'HUD & dialogue')
                p=tab(p,'FLASHLIGHT')
                p=change(p,'Lamp worn on')
                p=tab(p,'COMFORT')
                for label in ('Seated height','Grip pressure','Walking response','Articulated fingers'):
                    p=change(p,label)
            else:
                p=tab(p,'GEAR')
                for label in ('Hover previews','Edit markers','Weapon wheel','Aid wheel'):
                    p=change(p,label)
                for label in ('Auto mouth use','Archery aim arc'):
                    if label in p['labels']:p=change(p,label)
            mark(q,'settings checked',screen=p['title'])
        else:
            target={'pool':'Pool match','editor':'Controller mapping','bot':'Eyebot recorder','record':'Eyebot recorder'}[mode]
            for _ in range(7):
                if target in p['labels']:break
                p=next_tab(p)
            p=move(p,p['labels'].index(target))
            camera=mode in ('bot','record')
            if camera:(q.session/'eyebot-controls.json').unlink(missing_ok=True)
            (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
            q.pose('btn a press 155' if natural else 'btn a press 205',delay=.91)
            if camera:
                runpy.run_path(str(q.root/'tests/eyebot_controller.py'))['run'](q,arm,mode=='record',mark,wait_item,pilot_photo=natural)
            else:
                sub=read('opened',lambda d:d['title']!=p['title'])
                if mode=='pool' and 'Shot mode' not in sub['labels']:raise RuntimeError('No shot mode on pool page')
                if mode=='editor' and not sub['title'].startswith('CONTROLS / SLOT'):raise RuntimeError('No editor')
                if mode=='editor':cancel_mapping(q)
                if mode=='pool':
                    mark(q,'pool controls',rows=sub['labels'],values=sub['values'])
                    expected='EASY' if os.getenv('FC_QA_EASY')=='1' else 'PHYSICAL'
                    if sub['values'][sub['labels'].index('Shot mode')].upper()!=expected:
                        raise RuntimeError('Unexpected pool shot setting')
                    if option in ('six','eight','end','cancel','back','tab'):
                        def setting(name):
                            return sub['values'][sub['labels'].index(name)].casefold()
                        if setting('Play with')!='practice' or setting('Next game')!='eight-ball':
                            raise RuntimeError(('Need a local practice rack',sub['values']))
                        row=sub['labels'].index('Next game')
                        sub=move(sub,row)
                        for title in (('Nine-ball','Six-red snooker') if option=='six' else ()):
                            q.pose('btn a press 174',delay=.73)
                            sub=read('chose '+title,lambda d:d['title']=='POOL' and d['selected']==row
                                     and d['values'][row].casefold()==title.casefold())
                        row=sub['labels'].index('End match' if option=='end' else 'Start new rack')
                        sub=move(sub,row)
                        q.pose('btn a press 167',delay=.72)
                        read('confirm rack',lambda d:d['title']=='POOL' and d['selected']==row and
                                     d['values'][row].casefold()=='confirm')
                        if not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):
                            raise RuntimeError('The first press ended the match')
                        mark(q,'confirm target',action=option,game=setting('Next game'),opponent=setting('Play with'))
                        q.pose('btn a press 181',delay=1.84)
                        if not arm:
                            read('queued on screen',lambda d:d['title']=='POOL' and d['selected']==row and
                                 d['values'][row].casefold()=='queued')
                            if not q.core()['menu'] or not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):
                                raise RuntimeError('Rack ended before the full Pip-Boy closed')
                            if option=='cancel':
                                q.pose('btn a press 161',delay=.86)
                                read('canceled on screen',lambda d:d['title']=='POOL' and d['selected']==row and
                                     d['values'][row].casefold()=='rack')
                                mark(q,'discarded request',method='select')
                        if option in ('back','tab'):
                            q.pose('btn b press 162' if option=='back' else 'btn x press 155',delay=1.05)
                            left=read('left pool page',lambda d:d['title']!='POOL')
                            mark(q,'discarded request',method=option,to=left['title'])
                        return
                    lock,buzz='Front trigger lock','Cue feedback'
                    plan={'':[(lock,'OFF'),(lock,'ON'),(buzz,'OFF'),(buzz,'ON')],
                          'quiet':[(buzz,'OFF')],'feedback':[(buzz,'ON')],
                          'fullfree':[(lock,'OFF')],'restore':[(lock,'ON')]}
                    for name,expected in plan[option]:
                        row=sub['labels'].index(name)
                        sub=move(sub,row)
                        if sub['values'][row].upper()==expected:
                            raise RuntimeError(('Unexpected previous setting',name,expected))
                        q.pose('btn a press 195',delay=.72)
                        sub=read(name+' '+expected,lambda d:d['title']==sub['title'] and
                                 d['selected']==row and d['values'][row].upper()==expected)

            q.pose('btn b press 149',delay=1.2)
            parent=read('parent',lambda d:d['title']==p['title'])
            if parent['labels'][parent['selected']]!=target:
                raise RuntimeError(('Lost the selected row after Back',target,parent['selected']))
            mark(q,'back in match' if before else 'back',active=q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'),menu=q.core()['menu'])
            if before and not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):raise RuntimeError('Back ended the match from the Pip-Boy')
    finally:
        primary=sys.exc_info()[1]
        try:
            if time.time()-(q.session/'state.json').stat().st_mtime>4:
                raise RuntimeError('No frames for menu teardown')
            q.xr('trigger r 0','grip r 0','stick r 0 0')
            if not arm and q.core()['menu']:controller_exit(q)
            if natural:
                q.xr("human on")
                try:motion['rest'](q,1422)
                finally:q.xr("human off")
            else:q.neutral()
        except Exception as cleanup:
            if primary is None:raise
            print('Pip-Boy cleanup unavailable',str(cleanup)[:130],flush=True)
    if q.core()['menu']!=0:raise RuntimeError('Menu still active')
    if natural and mode=='record':
        owner=wait_item(q,'eyebot-pilot.json',lambda s:s.get('pid')==q.pid and
                        s['pilot']==s['input']==0,timeout=4)
        mark(q,'movement restored',**owner)
    if before and not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):raise RuntimeError('Menu exit ended the match')

def run(q,method,*args):
    if (q.session.resolve()!=q.root.resolve()/'work/private-playtest' or os.getenv('FC_QA_PACKAGE')!='1'
        or not (q.root/'work/package-qa/live.json').is_file()):
        raise RuntimeError('Only in a verified package session')
    mark(q,'begin',case=method,args=args,pid=q.pid)
    if method=='terminal':
        runpy.run_path(str(q.root/'tests/qa_terminal_cases.py'))['run'](q,mark,*args)
    elif method=='core':
        if os.getenv('FC_QA_PLAYER')!='1' or not args or args[0] not in (
                'controls','height','pressure','walk','wheel','outdoors','gear_menu','holsters',
                'pistol','armory','gear_state','gun_switch','fire','enable_manual','favorites','turn','gait','motion'):
            raise ValueError('Expected a player module in the Core ZIP')
        if args[0]=='motion' and (len(args)<2 or args[1] not in ('wrist','holster','fetch','seat','turn_to','alignment')):
            raise ValueError('Use a Core movement')
        driver=runpy.run_path(str(q.root/'tests/qa_terminal_cases.py'))
        feature=runpy.run_path(str(q.root/'tests/qa_terminal_features.py'))[args[0]]
        feature(q,mark,driver,*args[1:])
    elif method in ('pool_hands','pool_menu','pool_game','pool_resume','pool_lean','pool_walk_out','pool_bump','pool_long_think','pool_reload','pool_die','pool_seat'):
        for name in ('pool_table','pool_person'):sys.modules.pop(name,None)
        scenes=runpy.run_path(str(q.root/'tests/pool_scenes.py'))
        scenes['PICTURES']['_ready']=ready
        if method=='pool_game' and len(args)>2:raise ValueError('Stereo QA only')
        if method=='pool_hands':
            runpy.run_path(str(q.root/'tests/pool_hands.py'))['run'](q,scenes,mark,*args)
        elif method=='pool_bump':
            scenes['pool_bump'](q,mark)
        elif method=='pool_menu':
            scenes['go_to_table'](q)
            scenes['GAMES']['private_practice']=(scenes['PRACTICE_REQUEST'],1,1)
            scenes['start_game'](q,'private_practice')
            try:
                if len(args)>2:raise ValueError('pool_menu [arm|full] [option]')
                navigate(q,args[0] if args else 'full','pool',args[1] if len(args)>1 else '')
                if scenes['match_state'](q).get('shots')!=0:raise RuntimeError('Menu input played a shot')
            finally:
                scenes['leave_open_game'](q)
                mark(q,'left table',active=q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'))
        elif method in ('pool_game','pool_resume'):
            import re
            again=method=='pool_resume'
            if again:q.neutral()
            log=scenes['MOD_LOG']
            def swings():
                return re.findall(r'Native held cue stroke speed=([.0-9]+) m/s ref=\w+ ball=([.0-9]+) scale=([.0-9]+) mode=(\w+)',
                                  log.read_text(errors='replace'))
            prior=swings()
            record=scenes['pool_game'](q,*args,resume=again)
            all_hits=swings()
            if all_hits[:len(prior)]!=prior:raise RuntimeError('Lost the start of the contact log')
            hits=[dict(mps=float(speed),launch=float(launch),scale=float(scale),mode=style)
                  for speed,launch,scale,style in all_hits[len(prior):]]
            mark(q,'match',**record,swings=hits)
            if not again:
                if len(hits)!=record['played']['you']:raise RuntimeError('Shot count disagrees with the contact log')
                if any((s['mode']=='easy')!=(record['input']=='easy') for s in hits):
                    raise RuntimeError('Unexpected shot mode')
                if sum(record['played'].values())!=record['result'].get('shots'):
                    raise RuntimeError('Could not account for all shots')
        else:scenes[method](q,*args)
    elif method=='frame_clock':frame_clock(q)
    elif method=='navigate':navigate(q,*args)
    elif method=='stocked':
        if q.expr('GetActiveMenuMode')==1009:
            q.go('CloseAllMenus')
            time.sleep(1.5)
        ready(q)
        if q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):raise RuntimeError('Close the match first')
        q.neutral()
        q.go('load FC_Stocked')
        q.await_play()
        time.sleep(2)
        q.dismiss()
        q.go('player.SetWeaponOut 0')
        q.neutral()
        mark(q,'stocked',cell=q.expr('Player.GetParentCell'),menu=q.expr('GetActiveMenuMode'))
    elif method=='tour':
        runpy.run_path(str(q.root/'tests/tour_cases.py'))['run'](q,mark,ready,*args)
    elif method in ('entrance','pan'):
        runpy.run_path(str(q.root/'tests/tour_camera.py'))['run'](q,mark,ready,method,*args)
    elif method=='sites':
        runpy.run_path(str(q.root/'tests/venue_sites.py'))['run'](q,mark,ready,*args)
    elif method=='venue':
        runpy.run_path(str(q.root/'tests/venue_probe.py'))['run'](q,mark,ready,*args)
    elif method=='field' and args and args[0]=='motorcycle':
        runpy.run_path(str(q.root/'tests/roadside_trials.py'))['run'](q,mark,*args[1:])
    elif method=='field':
        if len(args)!=1:raise ValueError('One field case at a time')
        runpy.run_path(str(q.root/'tests/installer_field.py'))['run'](q,args[0],ready,mark)
    elif method=='lamp':lamp(q)
    elif method=='parity':parity(q)
    elif method=='bot':bot(q,*args)
    elif method=='wheels':wheels(q)
    else:
        raise ValueError('Unknown check '+method)
    mark(q,'complete',case=method)
