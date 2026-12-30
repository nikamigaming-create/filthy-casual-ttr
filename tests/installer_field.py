'''Isolated game checks with native console setup and simulated XR movement.
The caller provides a verified QA session. No secondary camera or recorder.
'''
import math
import runpy
import time


def need(test,*reason):
    if not test:raise RuntimeError(reason)


def shoulder_span(q,mark,scene,mode):
    """Watch the actual collar-to-arm offsets without writing a joint or changing the save."""
    fits=[]
    def sample(phase,index):
        distances=[]
        for side in ("L","R"):
            name='Bip01 '+side+' UpperArm'
            p=[q.expr(f'(player.GetNifBlockTranslation "{name}" 0 1)[{j}]') for j in range(3)]
            need(all(isinstance(v,(float,int)) and math.isfinite(v) for v in p),'Invalid shoulder readback')
            distances.append(round(math.hypot(*p),4))
        core=q.core()
        fits.append(core.get('shoulderFit') or {})
        mark(q,'collars',phase=phase,index=index,length=distances,height=core.get('groundHeightOffset'),
             fit=core.get('shoulderFit'),
             angle=q.expr('player.GetAngle Z'),local=q.expr('player.IsInInterior'))
        return distances

    q.go("player.SetWeaponOut 0")
    q.pose('input clear','head to 0 1.157 0 0 -11 0 1260',
           'hand l to grip -.218 .919 -.294 -12 26 -8 1032',
           'hand r to grip .218 .919 -.294 12 26 8 1094',delay=1.69)
    base=sample('start',0)
    if mode=='rigpeek':return
    if mode in ('rigroad','riglong'):
        scene['_outside'](q,15.4)
        scene['_open_ground'](q)
        q.go('player.SetAngle Z 180')
        time.sleep(2)
        need(q.expr('player.IsInInterior')==0,'Wrong test cell')
    samples=[sample('ready',0)]
    loops={'rigroad':8,'rigstand':4,'riglong':33}[mode]
    for i in range(loops):
        if i%4==1:
            for a in (-23,19,0):
                q.pose(f'head to 0 1.157 .016 {a} -19 0 1291',delay=1.89)
            time.sleep(2)
        else:time.sleep(7.5)
        samples.append(sample('test',i+1))
    peaks=[max(abs(v-b) for v in seq) for b,seq in zip(base,zip(*samples))]
    mark(q,'collar stability',count=len(samples),length=base,peak=peaks)
    need(all(7<d<17 for d in base) and max(peaks)<.65,'Clavicle length drift',peaks)
    if mode in ('rigroad','riglong'):
        need(all(e.get('stage')==31 and e.get('measured') and e.get('postCount',0)>0
                 and e.get('rejected')==0 and 0<=e.get('residual',1)<.02 for e in fits),
             'Unverified shoulder guard')
        need(all(a['samples']<b['samples'] and a['postCount']<b['postCount'] and
                 a['corrections']<=b['corrections'] for a,b in zip(fits,fits[1:])),
             'Stale shoulder sample')
        need(fits[-1]['corrections']>fits[1]['corrections'],'No outdoor corrections')


def shoulder_reload(q,mark):
    """Recreate the player in an exterior using only a new, isolated QA save."""
    import os
    profile=q.root/'work/package-qa/profiles/FC Private Playtest'
    saves=profile/'saves'
    need(os.getenv('FC_QA_PACKAGE')=='1' and q.state()['pid']==q.pid and saves.resolve()==saves
         and saves.is_dir() and 'LocalSaves=true' in (profile/'settings.ini').read_text(),
         'Private local saves required')
    name='FC_QA_ColdArm'
    files=[saves/(name+ext) for ext in ('.fos','.nvse')]
    need(not list(saves.glob(name+'.*')) and all(p.resolve()==p for p in files),'Existing file')
    q.neutral()
    time.sleep(1.2)
    need(not any(q.expr(x) for x in ('GetActiveMenuMode','player.IsInCombat','player.GetSitting',
             'player.IsInInterior','player.IsWeaponOut')),'Return to a safe exterior on foot')
    hours=q.expr('GetCurrentTime')
    before=q.core()['shoulderFit']
    need(before['stage']==31 and before['postCount']>1250,'No previous calibration')
    q.go('save '+name)
    end=time.monotonic()+42
    while not all(p.is_file() and p.stat().st_size>1024 for p in files):
        need(time.monotonic()<end,'No local save files')
        time.sleep(.15)
    time.sleep(3)
    q.go('Set GameHour To '+str((int(hours)+4)%24))
    time.sleep(1.5)
    between=q.expr('GetCurrentTime')
    need(abs(between-hours)>2,'No clock change')
    mark(q,'outdoor save',fit=before,hour=hours,changed=between)
    q.go('load '+name)
    q.await_play()
    q.dismiss()
    time.sleep(3.5)
    current=q.expr('GetCurrentTime')
    need(abs((current-hours+12)%24-12)<1 and not q.expr('player.IsInInterior'),'Missing reload')
    posts=0
    for i in range(3):
        fit=q.core()['shoulderFit']
        mark(q,'outdoor reload',iteration=i,hour=current,fit=fit)
        need(fit['measured'] and fit['stage']==31 and fit['rejected']==0
             and 0<=fit['residual']<.02 and posts<fit['postCount']<before['postCount'],
             'No fresh calibration after reload')
        posts=fit['postCount']
        time.sleep(1.9)


def shoulder_recovery(q,mark,parked):
    """Verify suspension during a ride or real simulated loss of tracking."""
    def read(phase):
        fit=q.core()['shoulderFit']
        state=q.state()
        valid=[state['hand'+s]['valid'] for s in ('L','R')]
        bike={}
        if parked:
            path=q.session/'motorcycle.json'
            need(path.exists() and time.time()-path.stat().st_mtime<1.8,'No live vehicle')
            v=q.state(path.name)
            bike={k:v.get(k) for k in ('ref','model','linked','contact')}
            need(bike['ref'] and bike['model'],'Missing mounted bike')
        mark(q,'arm suspension',phase=phase,fit=fit,hands=valid,bike=bike)
        return fit,valid,bike
    first,valid,bike=read('start')
    need(all(valid) and first['measured'] and first['samples']>0,'No initial calibration')
    try:
        if not parked:q.pose('hand l valid off','hand r valid off',delay=1.21)
        a,valid,unit=read('suspend')
        need(valid==[parked,parked] and unit.get('ref')==bike.get('ref'),'Wrong suspension state')
        time.sleep(2.71 if parked else 22.4)
        b,valid,unit=read('wait')
        need(valid==[parked,parked] and unit.get('ref')==bike.get('ref'),'Changed suspension state')
        need(a==b,'Guard still ran during suspension')
    finally:
        if not parked:q.pose('hand l valid on','hand r valid on',delay=1.62)
    if parked:return
    for phase in ('resume','steady'):
        time.sleep(2.24)
        c,valid,_=read(phase)
        need(all(valid) and c['stage']==31 and c['postCount']>b['postCount'] and c['samples']>b['samples']
             and c.get('rejected')==0 and 0<=c.get('residual',1)<.02,
             'Arms did not reacquire')
        b=c


def fingers(q,mark):
    q.go('player.SetWeaponOut 0')
    q.pose('input clear','head pose 0 1.17 0 0 -17 0',
           'hand l grip pose -.18 .94 -.45 5 43 -12',
           'hand r grip pose .18 .94 -.45 -5 43 12',delay=1.2)
    def sample(tag):
        time.sleep(.56)
        c=q.core()
        need(c.get('gestureGameplayAllowed'), 'Gesture input unavailable',c.get('menu'))
        hands=c['fingerGestures']
        need(len(hands)==2 and all(len(h['tips'])==5 for h in hands),'Missing fingers')
        for h in hands:
            need(all(math.isfinite(v) for xyz in h['tips'] for v in xyz),'Bad fingertip')
        mark(q,tag,hands=hands)
        return hands
    def shifts(a,b):
        return [[round(math.dist(x,y),3) for x,y in zip(l['tips'],r['tips'])] for l,r in zip(a,b)]
    try:
        opened=sample('open fingers')
        q.xr('grip l .87','grip r .87')
        closed=sample('closed fingers')
        q.xr('touch r index on','trigger r .88')
        bent=sample('right index')
        q.xr('trigger r 0','touch r index off','grip r 0','grip l 0')
        released=sample('hands released')
        grip=shifts(opened,closed)
        index=shifts(closed,bent)
        residual=shifts(opened,released)
        mark(q,'finger movement',curl=grip,point=index,residual=residual)
        need(all(max(r[2:])>.6 for r in grip),'No finger curl',grip)
        need(index[1][1]>.5 and index[0][1]<.45,'Index did not move independently',index)
        need(max(max(r) for r in residual)<.65,'Finger pose did not release',residual)
    finally:q.neutral()


def finger_roll(q,mark):
    """Follow 10 actual fingertips while squeezing and releasing each hand separately."""
    q.go('player.SetWeaponOut 0')
    q.pose('input clear','head to 0 1.162 0 0 -19 0 1160',
           'hand l to grip -.167 .964 -.428 8 42 -9 1050',
           'hand r to grip .167 .964 -.428 -8 42 9 1094',delay=1.61)
    def sample():
        c=q.core()
        h=c['fingerGestures']
        need(c.get('gestureGameplayAllowed') and len(h)==2 and all(len(v['tips'])==5 for v in h),
             'No usable fingers')
        return [v['tips'] for v in h]
    start=sample()
    last=0
    def move(tag,left,right):
        nonlocal last
        q.xr('grip l '+str(left),'grip r '+str(right))
        time.sleep(.235)
        hands=sample()
        frame=q.state()['frame']
        need(frame>last,'Stale hand sample')
        last=frame
        diffs=[[round(math.dist(a,b),3) for a,b in zip(x,y,strict=True)] for x,y in zip(start,hands,strict=True)]
        mark(q,'finger sample',action=tag,level=[left,right],tips=diffs)
        return [sum(v[2:])/3 for v in diffs]
    try:
        q.pose('touch r index on','touch l index on',delay=.69)
        q.pose('touch r index off','touch l index off',delay=.61)
        ramp=[.0,.12,.24,.36,.48,.60,.72,.84,.94]
        close=[move('close',v,v) for v in ramp]
        left=[move('release left',v,.94) for v in reversed(ramp)]
        right=[move('release right',0,v) for v in reversed(ramp)]
        for i,fall in enumerate((left,right)):
            peak=close[-1][i]
            need(peak>1 and close[0][i]<.6 and fall[-1][i]<.6,'Finger missed endpoints')
            for seq in (close,fall[::-1]):
                steps=[(y[i]-x[i])/peak for x,y in zip(seq,seq[1:])]
                need(min(steps)>-.12 and max(steps)<.55 and sum(d>.025 for d in steps)>=4,
                     'Uneven curl',steps)
        need(all(abs(v[1]-close[-1][1])<.65 for v in left) and all(v[0]<.65 for v in right),
             'Other hand moved')
        mark(q,'separate release',count=len(close)+len(left)+len(right),
             closed=close[-1],left=left[-1],both=right[-1])
    finally:
        q.pose('input clear','hand l to grip -.21 .78 -.26 -9 24 -8 936',
               'hand r to grip .21 .78 -.26 9 24 8 955',delay=1.42)


def aim_drawn_bow(a,d,mark,q):
    # A seated archer sights down the arrow and moves the rear hand to
    # compensate. Measure the two tracking axes in the current recenter.
    from archery.spec import LANES,WEAPONS
    tx,ty,tz=LANES[0].face
    def error(s):
        x,y,z=s['origin']
        dx,dy,dz=s['forward']
        need(dy>.5,'Facing away from target',s['forward'])
        dist=(ty-y)/dy
        speed=WEAPONS[s['item']].speed
        return x+dx*dist-tx,z+dz*dist-343*(dist/speed)**2-tz
    def move(x,y):
        need(abs(x)<.35 and .68<y<1.32,'Unsafe reach',x,y)
        s=a.step('drawing',f'hand r to grip {x:.5f} {y:.5f} .05 0 40 0 310',delay=.62)
        need(s['charge']>.65,'Lost draw',s['charge'])
        return s
    x,y=-.051,1.0325
    for i in range(3):
        u,v=error(d)
        mark(q,'sight down shaft',x=x,y=y,direction=d['forward'],off=[round(u,2),round(v,2)])
        if max(abs(u),abs(v))<5:break
        h=.045
        a1,b1=error(move(x+h,y))
        a2,b2=error(move(x,y+h))
        p,r,s,t=a1-u,a2-u,b1-v,b2-v
        det=p*t-s*r
        need(abs(det)>5,'No response to hand movement',det)
        x+=h*(r*v-t*u)/det
        y+=h*(s*u-p*v)/det
        d=move(x,y)
    return d


def range_heading(a,q,mark):
    # The private save may already have turned in VR. Face the actual target
    # boards with both controllers and the head, keeping their offsets intact.
    a.xr('input clear','head to 0 1.14 0 0 -9 0 892',
         'hand l to grip -.21 .8 -.34 0 40 0 827','hand r to grip .21 .8 -.34 0 40 0 899')
    time.sleep(1.32)
    raw=a.xr
    for i in range(5):
        sample=a.doc()
        f=sample['aim'+str(sample['hand'])]
        heading=math.atan2(f[0],f[1])
        angle=math.degrees(heading)
        mark(q,'body direction',error=round(angle,2))
        if abs(angle)<12 or i==4:break
        q.pose('stick r '+('-.82' if angle>0 else '.82')+' 0',delay=min(.75,max(.14,abs(angle)*.0101)))
        q.pose('stick r 0 0',delay=.69)
    need(abs(angle)<25,'Turn the body before drawing',angle)
    co,si=math.cos(heading),math.sin(heading)
    turn=math.degrees(heading)
    mark(q,'range facing',heading=round(turn,2),forward=f)
    def orient(*commands):
        def rotate(line):
            parts=line.split()
            if parts[0] not in ('head','hand'):return line
            n=2 if parts[0]=='head' else 4
            x,y,z,yaw=map(float,parts[n:n+4])
            parts[n:n+4]=[f'{v:.6f}' for v in (x*co+z*si,y,z*co-x*si,yaw+turn)]
            return ' '.join(parts)
        raw(*(rotate(c) for c in commands))
    a.xr=orient
    a.step('ready','head to 0 1.14 0 0 -10 0 1356',
           'hand l to grip -.21 .8 -.34 0 40 0 1250','hand r to grip .21 .8 -.34 0 40 0 1310',delay=1.7)
    s=a.doc()
    aim=s['aim'+str(s['hand'])]
    mark(q,'face targets',actual=aim)
    need(aim[1]>.99,'Wrong heading',aim)


def range_draw(a,q,mark):
    a.step('ready','hand l to grip .01 1.0 -.62 0 40 0 1090',
           'hand r to grip .32 .54 -.06 0 40 0 974','head to 0 1.14 0 0 -6 0 812','grip r 0',delay=1.48)
    a.step('arrow','grip r 1',delay=.32)
    # Approach the physical string (11 game units behind the riser).
    s=a.step(None,'hand r to grip .035 1.038 -.424 0 40 0 1080',delay=1.36)
    gap=math.dist(s['pinch'],[x-11*y+4.5*z for x,y,z in zip(s['p0'],s['aim0'],(0,0,1))])
    mark(q,'reach string',distance=round(gap,2),state=s['state'],hand=s['pinch'],bow=s['p0'])
    need(s['state']=='drawing','Missed string',s['state'],gap)
    return a.step('drawing','hand r to grip -.051 1.0325 .05 0 40 0 1055',delay=1.35)


def archery(q,mark,scene):
    need(q.expr('IsModLoaded "FCArchery.esp"')==1,'No range')
    a=scene['_range'](q)
    a.visit()
    q.dismiss()
    from configparser import ConfigParser
    ini=q.root/'work/package-qa/mods/FC Private Playtest/NVSE/Plugins/FilthyField/Archery.ini'
    need(ini.is_file() and ini.resolve()==ini,'Expected private archery config')
    def arc():
        cfg=ConfigParser()
        cfg.read(ini,encoding='utf-8-sig')
        return cfg.getboolean('Archery','AimArc')
    # Supply exactly one type of real ammunition when the save has none.
    # Go back to the range's practice shafts before loosing either shot.
    if not a.count(0x810):q.go('player.AddItem '+a.own(0x810)+' 3 1')
    health=a.health()
    initial_arc=arc()
    try:
        for item,action in [(0,lambda:range_draw(a,q,mark)),(1,a.cross)]:
            start=a.carry(item)
            if not item:range_heading(a,q,mark)
            need(start['line'] and start['ammo']==4 and start['targets']==15,'Not on practice line')
            if not item:
                change=a.step('ready','btn x press 158',delay=.76)
                mark(q,'select ammunition',before=start['ammo'],after=change['ammo'],count=change['count'])
                need(change['ammo'] in range(4) and change['count']>0,'No available arrows')
                for _ in range(4):
                    if a.step('ready','btn x press 146',delay=.73)['ammo']==4:break
                else:raise RuntimeError('Could not reselect practice shafts')
                a.step('ready','btn y press 152',delay=.94)
                first=arc()
                a.step('ready','btn y press 147',delay=.92)
                again=arc()
                mark(q,'aim arc',initial=initial_arc,changed=first,restored=again)
                need(first!=initial_arc and again==initial_arc,'Y did not change and restore AimArc')
            d=action()
            need(d['tracked'] and d['item']==item and d['state']==('drawing' if item==0 else 'loaded'),'No draw',item)
            mark(q,'draw bow' if not item else 'load crossbow',state=d['state'],charge=d['charge'],released=d['released'])
            d=a.point(0) if item else aim_drawn_bow(a,d,mark,q)
            if item:
                q.xr('trigger r pull 155')
                a.wait(lambda s:s['released']==d['released']+1,'single bolt')
                time.sleep(.49)
                e=a.wait(lambda s:not s['practiceFlying'] and s['state']=='ready')
            else:e=a.fire()
            mark(q,'arrow' if not item else 'bolt',lane=e['lane'],score=e['last'],impact=e['impact'],
                 released=e['released'],ready=e['state'])
            need(e['released']==d['released']+1 and e['state']=='ready','Expected exactly one release')
            need(e['lane']==0 and e['last']>=1,'No hit on the near target',e['lane'],e['last'])
            time.sleep(.65)
            need(a.doc()['released']==e['released'],'Duplicate projectile')
            if item:
                need(e['round']>=2 and e['score']>0,'No two scored hits')
                z=a.step('ready','btn x press 1215',delay=1.74)
                mark(q,'range reset',holdMs=1215,previous=e['score'],now=z['score'],shots=z['round'],best=z['best'])
                need(not z['score'] and not z['round'] and z['ammo']==4 and z['best']==e['best']
                     and a.health()==health,'Round did not reset cleanly')
            a.stow()
            mark(q,'stowed',item=item,state=a.doc()['state'])
    except Exception:
        s=a.doc()
        mark(q,'range interruption',**{k:s.get(k) for k in ('state','item','tracked','resetBy','resets','pinch',
                 'p0','p1','raw0','raw1','aim0','aim1','hip','shoulder','origin','forward','score','round')})
        raise
    finally:q.neutral()


def interrupt_drop(q,mark,item,before,which):
    """Interrupt a real transfer precisely after DropItem and before native grab."""
    from pathlib import Path
    import re
    log=Path("D:/SteamLibrary/steamapps/common/Fallout New Vegas/SeatedControls.log")
    offset=log.stat().st_size
    def trace():
        with log.open('rb') as src:
            src.seek(offset)
            return src.read(1024*512).decode('latin1')
    mailbox=q.session/'game-command.txt'
    need(q.state()['paceMode']=='free' and not mailbox.exists(),"Use live game with an idle inbox")
    old=q.state()['sessionState']
    ref=None
    try:
        q.xr('pace timeout 3500','pace step')
        time.sleep(.26)
        first=q.state()['frame']
        # Queue the normal item selection. One frame at a time lets the XR
        # session lose both its actions and tracking on the pending transfer.
        with mailbox.open('x') as file:file.write('sc_pick '+item)
        for _ in range(26):
            at=q.state()['frame']
            q.xr('step 1')
            end=time.monotonic()+1.8
            while time.monotonic()<end and q.state()['frame']<=at:time.sleep(.01)
            time.sleep(.058)
            data=trace()
            match=re.search('NATIVE AID dropped '+item+r' ref=([0-9A-F]{8})',data)
            need('AID TRACE grab' not in data,"Already acquired")
            if match:
                ref=match[1]
                break
        need(ref and not mailbox.exists(),"Never reached pending drop",data[-240:])
        at=q.state()['frame']
        # The pose remains valid in the menu test. A paused native transfer
        # must not be mistaken for a controller tracking interruption.
        if which=='aidmenu':
            time.sleep(.225)
            with mailbox.open('x') as file:file.write('player.ShowRecipeMenu 0013B2C1')
            q.xr('pace free')
        elif which=='aidinterrupt':
            q.xr('hand r valid off','focus lose','pace free')
        elif which=='aidpose':
            q.xr('hand r valid off','pace free')
        else:
            q.xr('hand r valid off')
            time.sleep(.69)
            q.xr('pace free')
        time.sleep(.85)
        paused=q.state()
        if which=='aidmenu':
            core=q.core()
            active=q.expr("GetActiveMenuMode")
            hand=paused['handR']
            mark(q,'menu interrupted',worldRef=ref,dropFrame=at,frames=at-first,valid=hand['valid'],
                 grip=hand['gripValid'],menu=core['menu'],active=active,pending=core['aidReclaimPending'],
                 held=core['nativeGrabRef'],confirmed='AID TRACE grab' in trace(),old=old,current=paused['sessionState'])
            need(hand['valid'] and hand['gripValid'] and paused['sessionState']==old and core['menu']
                 and active and core['aidReclaimPending'] and not core['nativeGrabRef'] and 'AID TRACE grab' not in trace(),
                 "No deferred return during native menu",active,core['aidReclaimPending'])
            if active==1001:q.pose('btn a press 179',delay=1.14)
            if q.expr('GetActiveMenuMode')==1059:q.pose('btn b press 165',delay=1.3)
            need(q.expr('GetActiveMenuMode')==1077,"Not the native workbench")
            q.pose('btn b press 171',delay=1.42)
            need(not q.core()['menu'],"Did not resume play")
        else:
            mark(q,'session interrupted',worldRef=ref,dropFrame=at,frames=at-first,valid=paused['handR']['valid'],
                 old=old,current=paused['sessionState'],pace=paused['paceMode'])
            need(not paused['handR']['valid'] and (which!='aidinterrupt' or paused['sessionState']!=old),
                 "Missing XR interruption")
    finally:
        if which=='aidmenu':q.xr('pace free','pace timeout 30000')
        else:q.xr('hand r valid on','focus regain','pace free','pace timeout 30000')
    time.sleep(2.1)
    for step in range(2):
        state=q.core()
        inventory=q.expr('player.GetItemCount '+item)
        live=q.state()
        native=state.get('nativeGrabRef')
        data=trace()
        mark(q,'returned to play',expected=before,count=inventory,held=native,pending=state['aidWaiting'],
             valid=live['handR']['valid'],session=live['sessionState'],confirmed='AID TRACE grab' in data,
             original=ref,restored=state.get('aidReclaimedRef'),exists=state.get('aidReclaimedLive'))
        need(live['sessionState']==old and live['handR']['valid'] and not native and not state['aidGripLatch']
             and not state['aidWaiting'] and inventory==before and 'AID TRACE grab' not in data,"Lost or late pickup")
        need(state.get('aidReclaimedRef')==int(ref,16) and not state['aidReclaimedLive']
             and not state['aidReclaimPending'],"Original was left in the world")
        if not step:time.sleep(1.65)


def bottle_trial(q,mark,which):
    # Compare real native handoffs with a sheathed weapon, an empty slot and
    # a deliberately squeezed right controller. Changes stay in the fixture.
    item='000151A1'
    start=q.expr('player.GetItemCount '+item)
    q.neutral()
    q.go('player.SetWeaponOut 0')
    time.sleep(.45)
    equipped=q.expr('player.GetEquippedObject 5')
    if which=='aidempty' and equipped and str(equipped)!='00000000':
        import re
        need(re.fullmatch('[a-fA-F0-9]{8}',str(equipped)),'Unknown weapon')
        q.go('player.UnequipItem '+str(equipped)+' 0 1')
        time.sleep(1)
    reach={**dict.fromkeys(('aidgrip','aidinterrupt','aidpose','aidmenu','aidstall'),'.115 1.016 -.547'),'aidfar':'.115 1.016 -.547','aidmiss':'.115 1.016 -.547','aidmid':'.091 .927 -.387',
           'aidside':'.445 .931 -.154','aidend':'.169 .824 -.524'}.get(which,'.231 .862 -.349')
    wrist,head=('18 43 9','0 1.14 0 0 -12 0') if which=='aidend' else ('10 21 8','0 1.157 0 -10 -20 0')
    q.pose('hand r to grip '+reach+' '+wrist+' 1074','head to '+head+' 974',delay=1.47)
    q.go('player.AddItem '+item+' 1 1')
    time.sleep(.8)
    mark(q,'prior',count=start,weapon=equipped,equipped=q.expr('player.GetEquippedObject 5'),
         out=q.expr('player.IsWeaponOut'),after=q.expr('player.GetItemCount '+item))
    refs={}
    def sample(at):
        c=q.core()
        refs[at]=c.get('nativeGrabRef',0)
        mark(q,'transfer',stage=at,**{k:c.get(k) for k in (
            'aidWaiting','aidPrompted',
            'openHand','aidHand','heldFood','weaponHand','nativeWeaponHand','aidGripLatch',
            'nativeGrabHand','nativeGrabRef','nativeGrabBase','nativeGrabScale',
            'engineGrabRef','mouthDistance','heldTracking')})
        return c.get('nativeGrabHand')==1 and c.get('nativeGrabBase')==int(item,16)
    sample('before')
    base=q.core()
    mark(q,'hand position',point=base['nativeGripTracking'][1],holsters=base.get('holsters',{}))
    q.command('sc_aid')
    time.sleep(.6)
    if which=='aidsqueeze':q.pose('grip r .91',delay=.52)
    try:
        if which in ('aidinterrupt','aidpose','aidmenu','aidstall'):
            return interrupt_drop(q,mark,item,start+1,which)
        if which=='aidmiss':q.pose('hand r valid off',delay=.52)
        if which=='aidgrip':q.pose('hand r gripvalid off',delay=.52)
        q.command('sc_pick '+item)
        started=time.monotonic()
        if which in ('aidmiss','aidgrip','aidlost'):
            if which=='aidlost':
                time.sleep(.62)
                v=q.core()
                need(v['aidWaiting'] and v['aidPrompted'],'Expected a blocked pickup')
                q.pose('hand r valid off',delay=.55)
                q.xr('hand r to grip .148 .981 -.521 11 31 5 790')
            for phase in ['tracking lost','still lost']:
                time.sleep(.99 if phase=='tracking lost' else max(0,4.48-(time.monotonic()-started)))
                v=q.core()
                hand=q.state()['handR']
                count=q.expr('player.GetItemCount '+item)
                mark(q,phase,valid=hand['valid'],gripValid=hand['gripValid'],pending=v['aidWaiting'],held=v['nativeGrabRef'],
                     grip=v['aidGripLatch'],count=count,prior=start)
                need(hand['valid']==(which=='aidgrip') and not hand['gripValid'] and not v['nativeGrabRef'] and count==start+1 and not v['aidGripLatch'],
                     'Invalid pose acquired an item')
            q.pose('hand r gripvalid on' if which=='aidgrip' else 'hand r valid on',delay=1.31)
            need(q.state()['handR']['gripValid'],"Grip still missing")
            v=q.core()
            need(not v['aidWaiting'] and not v['nativeGrabRef'] and q.expr('player.GetItemCount '+item)==start+1,
                 'Stale acquisition after recovery')
            mark(q,'safe recovery',held=v['nativeGrabRef'],pending=v['aidWaiting'])
            return
        if which in ('aidwithdraw','aidcancel','aidexpire'):
            time.sleep(.63)
            c=q.core()
            available=q.expr('player.GetItemCount '+item)
            mark(q,'kept before pickup',waiting=c['aidWaiting'],prompt=c['aidPrompted'],
                 hand=c['nativeGrabHand'],count=available,held=c['nativeGrabRef'])
            need(c['aidWaiting'] and c['aidPrompted'] and c['nativeGrabHand']==-1 and
                 not c['nativeGrabRef'] and available==start+1,'Native hand moved before slot clearance')
            if which=='aidwithdraw':
                q.pose('hand r to grip .148 .981 -.521 11 31 5 788',delay=1.53)
            else:
                if which=='aidcancel':
                    q.pose('btn b press 161',delay=.91)
                else:
                    time.sleep(max(0,3.01-(time.monotonic()-started)))
                    need(q.core()['aidWaiting'],'Timed out before the four-second guard')
                    time.sleep(max(0,4.55-(time.monotonic()-started)))
                c=q.core()
                elapsed=time.monotonic()-started
                remaining=q.expr('player.GetItemCount '+item)
                mark(q,'pickup canceled',action=which,waiting=c['aidWaiting'],seconds=round(elapsed,3),
                     count=remaining,hand=c['nativeGrabHand'],wheel=c['openHand'])
                need(not c['aidWaiting'] and not c['aidPrompted'] and c['nativeGrabHand']==-1 and
                     c['aidHand']==-1 and c['openHand']==-1 and remaining==start+1,'Cancellation changed inventory')
                if which=='aidcancel':need(elapsed<3.85,'Could not distinguish B from timeout')
                return
        time.sleep(.245)
        first=sample('initial')
        main=sample('settled')
        time.sleep(1.3)
        final=sample('late')
        balance=q.expr('player.GetItemCount '+item)
        mark(q,'balance',prior=start,now=balance,observed=[first,main,final])
        if final:
            q.pose('btn a press 158',delay=1.14)
            sample('stow')
            returned=q.expr('player.GetItemCount '+item)
            mark(q,'returned',count=returned,hand=q.core()['nativeGrabHand'])
            need(not refs['stow'] and returned==start+1,'Stow failed')
        need(main and final and refs['settled']==refs['late'] and balance==start,'No sustained handoff')
    finally:
        if which in ('aidmiss','aidlost'):q.xr('hand r valid on')
        if which=='aidgrip':q.xr('hand r gripvalid on')
        q.neutral()


def drink(q,mark):
    # A drawn drink has already left inventory. Keep that exact reference
    # when the prior step was the actual physical wheel selection.
    item='000151A1'
    count=lambda:q.expr('player.GetItemCount '+item)
    d=q.core()
    selected=d.get('nativeGrabBase')==int(item,16) and d.get('heldFood') and d.get('nativeGrabHand')==1
    initial=count()
    if not selected:
        q.go('player.SetWeaponOut 0','player.AddItem '+item+' 1 1')
        q.neutral()
        need(count()==initial+1,'Could not prepare drink')
        q.command('sc_aid')
        time.sleep(.45)
        q.command('sc_pick '+item)
        time.sleep(1.25)
        d=q.core()
    need(d.get('nativeGrabHand')==1 and d.get('nativeGrabBase')==int(item,16) and
         d.get('nativeGrabRef') and d.get('heldFood'),'Bottle was not held')
    mark(q,'drink source',wheel=bool(selected),reference=d['nativeGrabRef'],full=initial+1)
    q.pose('hand r to grip .30 .80 -.52 0 10 0 700','head to 0 1.14 0 6 -16 0 700',delay=.95)
    held=count()
    need(held==initial and q.core().get('nativeGrabRef')==d['nativeGrabRef'],'Different drink or inventory count')
    mark(q,'hold bottle',initial=initial,held=held,hand=d.get('nativeGrabHand'),food=d.get('heldFood'))
    try:
        q.pose('hand r to grip .16 .98 -.50 -8 12 0 900','head to 0 1.14 0 4 -9 0 900',delay=1.1)
        need(q.core().get('heldFood'),'Consumed away from the mouth')
        for _ in range(3):
            d,s=q.core(),q.state()
            if not d.get('heldFood'):break
            p=[h+m-o for h,m,o in zip(s['handR']['pos'],d['mouthTracking'],d['heldTracking'])]
            need(len(p)==3 and all(math.isfinite(n) and abs(n)<2 for n in p),'Unusable bottle pose')
            q.pose('hand r to grip '+' '.join(f'{v:.4f}' for v in p)+' 0 20 0 700',
                   'head to 0 1.15 0 0 6 0 800',delay=1.4)
        q.pose('hand r to grip .20 .94 -.46 -10 14 0 900','head to 0 1.14 0 6 -12 0 900',delay=1.1)
        d=q.core()
        ended=count()
        mark(q,'drink',remaining=ended,food=d.get('heldFood'),empty=d.get('emptyBottleRef'),hand=d.get('nativeGrabHand'))
        need(ended==initial and not d.get('heldFood'),'Consumption did not complete exactly once')
        time.sleep(.8)
        need(count()==ended,'Repeated consumption')
        held=q.core()
        empty=held.get('emptyBottleRef')
        base=held.get('nativeGrabBase')
        grabbed=bool(empty and empty==held.get('nativeGrabRef') and held.get('nativeGrabHand')==1)
        mark(q,'empty bottle',held=grabbed,actual=base,hand=held.get('nativeGrabHand'))
        need(grabbed and base in (0x22103,0x5B6CD,0x5B6CE,0x103B1B),
             'Did not keep a matching empty in the right hand',base,empty,held.get('nativeGrabRef'))
        stash=f'player.GetItemCount {base:08X}'
        prior=q.expr(stash)
        q.pose('btn a press 153',delay=.95)
        after=q.expr(stash)
        cleared=q.core().get('nativeGrabHand')==-1
        mark(q,'empty stowed',was=prior,now=after,cleared=cleared,remaining=count())
        need(cleared and after==prior+1 and count()==ended,'Wrong empty stow balance')
    finally:
        q.xr('grip r 0','trigger r 0')
        q.neutral()


def book(q,mark):
    item=q.core()['book']['form']
    need(item,'No controls book')
    ref=f'{item:08X}'
    if not q.expr('player.GetItemCount '+ref):q.go('player.AddItem '+ref+' 1 1')
    q.pose('head pose 0 1.11 0 0 -21 0','hand l grip pose -.28 .75 -.25 0 12 0',
           'hand r grip pose .13 .81 -.39 -78.74 13.11 130.72',delay=.6)
    q.go('player.EquipItem '+ref,'player.SetWeaponOut 1')
    time.sleep(3)
    def read(tag):
        c=q.core()
        b=c['book']
        mark(q,tag,hand=c.get('bookHoldingHand'),**b)
        need(b['active'] and b['visible'] and c.get('bookHoldingHand') in (0,1),'Not holding a visible book')
        return b['page']
    try:
        first=read('holding book')
        action=['r','l'] if first==0 else ['l','r']
        for i,side in enumerate(action):
            q.pose('trigger '+side+' .94',delay=.36)
            q.pose('trigger '+side+' 0',delay=1)
            page=read('turned '+side)
            want=first if i else first+(1 if side=='r' else -1)
            need(page==want,'Wrong spread',page,want)
    finally:
        q.pose(f'btn b press {q.held(225)}',delay=1.5)
        q.neutral()
    closed=q.core()['book']
    mark(q,'book closed',**closed)
    need(not closed['visible'] and not closed['active'],'Did not close book')


def ride(q,mark,scene):
    q.go('player.SetWeaponOut 0')
    scene['_outside'](q,16)
    scene['_settle'](q,16)
    ref=scene['_beast'](q,scene['MOUNTS']['bighorner'])
    try:
        scene['_climb'](q,ref)
        a=q.state('bighorner-state.json')['position']
        mark(q,'mounted',ref=ref,seat=q.expr(scene['LEASE']),origin=a)
        def sample(tag):
            d=q.state('bighorner-state.json')
            mark(q,tag,**{k:d.get(k) for k in ('position','animalPosition','playerPosition','active',
                          'controlled','speed','input','heading','menu','gait','seconds','restrained')})
            return d
        sample('saddle')
        q.pose('stick l 0 .85',delay=2.4)
        forward=sample('forward')
        q.pose('stick r .50 0',delay=2.4)
        turning=sample('turning')
        q.pose('stick r -.5 0',delay=2.1)
        opposite=sample('reverse steering')
        q.pose('stick r 0 0','stick l 0 0',delay=1.8)
        stopped=sample('halt')
        b=stopped['position']
        need(forward['input'][0]>.5 and forward['speed']>1 and turning['speed']>1,
             'No response to stick')
        delta=lambda a,b:(b['heading']-a['heading']+180)%360-180
        right,left=delta(forward,turning),delta(turning,opposite)
        mark(q,'steering range',right=right,left=left,stopped=stopped['speed'])
        need(min(abs(right),abs(left))>5 and right*left<0 and abs(stopped['speed'])<.1,
             'Missing left, right, or stop')
        mark(q,'rode',distance=round(math.dist(a,b),2),seat=q.expr(scene['LEASE']))
        need(q.expr(scene['LEASE'])==ref and math.dist(a,b)>90,'No sustained ride')
    finally:
        scene['_step_off'](q)
        q.neutral()
    mark(q,'dismounted',seat=q.expr(scene['LEASE']))


def lake(q,mark,scene):
    """Move only the unmounted player to the existing Jean vehicle fixture."""
    need(not q.core().get('seatContext'),'Exit first')
    q.go('cow WastelandNV -13 -5')
    time.sleep(8)
    q.dismiss()
    scene['_settle'](q,16.2)
    q.go('player.SetPosEx -51970 -21300 6230','player.SetAngle Z 0')
    time.sleep(4)
    p=[q.expr('player.GetPos '+x) for x in 'XYZ']
    need(not q.expr('player.IsInInterior') and math.dist(p,[-51970,-21300,6230])<175,
         'Dry lake not ready',p)
    mark(q,'open ground',position=p)


def cabin_rest(q):
    """Bring the head and both controllers back without a tracking teleport."""
    q.pose('input clear','head to 0 1.14 0 0 0 0 1080',
           'hand l to grip -.22 .77 -.24 0 30 0 930',
           'hand r to grip .22 .77 -.24 0 30 0 930',delay=1.52)


def look_test(q,mark):
    """Simultaneous head and hand movement. Last change is a diagnostic step."""
    need(not q.core().get('seatContext') and not q.expr('player.IsInInterior'),'Use clear outdoor ground')
    for yaw,pitch,sec in ((-31,-14,1.42),(24,9,1.85),(0,-19,1.26),(0,-8,1.06)):
        reach = .98 if yaw<=0 else .86
        ms=round(1000*sec)
        q.pose(f'head to 0 1.15 0 {yaw} {pitch} 0 {ms}',
               f'hand l to grip -.22 {reach} -.35 0 8 0 {ms-150}',
               f'hand r to grip .22 {1.87-reach} -.35 0 8 0 {ms-120}',delay=sec+.64)
        mark(q,'turn',yaw=yaw,pitch=pitch)
    # Exercise the original 8 degree instantaneous reset explicitly. Never use
    # this motion as a demonstration or as normal play.
    q.neutral()
    time.sleep(1.45)
    mark(q,'diagnostic reset',pitch=0)


def circuit(q,mark,scene):
    """Use left-stick steering, verify an actual circle, brake before exiting."""
    ref=scene['CARS']['roadster']
    need(math.dist([q.expr('player.GetPos '+x) for x in 'XY'],[-51970,-21300])<250,'Start at the lake')
    for name in ('vehicle-state','road-motion','ground-radio'):
        (q.session/(name+'.json')).unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{ref}") 1 220 0')
    need(isinstance(car,str) and car.startswith('FF'),'Roadster unavailable')
    time.sleep(1.7)
    q.go(car+'.SetAngle Z 0',car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
    for _ in range(55):
        time.sleep(.4)
        if q.state('ground-radio.json'):break
    else:raise RuntimeError('Never took the seat')
    q.pose('head to 0 1.155 .01 0 -8 0 1050',delay=6.2)
    def point():
        v=q.state('road-motion.json')
        w=q.state('vehicle-state.json')
        need(v['ref']==int(car,16)==w['car'] and w['active'] and w['grabbed']==[0,0],
             'Stick steering needs two free hands')
        return (v['x'],v['y']),v['angle'],v['tick'],w['gas'],w['brake'],w['steer']
    try:
        start,a,stamp,*_=point()
        last=start
        mark(q,'driver',ref=car,start=start,heading=a)
        turning=distance=width=steer=0.
        next_corner=85
        q.pose('stick l .5 0','trigger r .28',delay=.41)
        q.xr('stick l .97 0','trigger r .50')
        deadline=time.monotonic()+34
        while time.monotonic()<deadline:
            time.sleep(.135)
            p,b,t,g,brake,wheel=point()
            delta=(b-a+180)%360-180
            step=math.dist(last,p)
            need(abs(delta)<56 and step<460,'Discontinuous car motion',delta,step)
            distance+=step
            turning+=delta
            steer=max(abs(wheel),steer)
            width=max(width,math.dist(start,p))
            last,a=p,b
            if abs(turning)>=next_corner:
                mark(q,'corner',yaw=round(turning,2),gas=g,steer=wheel,position=p)
                next_corner+=90
            if abs(turning)>=351:break
            if abs(turning)>=40 and g>.12:q.xr('trigger r .216')
        q.xr('stick l 0 0','trigger r 0','trigger l 1')
        deadline=time.monotonic()+9
        anchor=None
        while time.monotonic()<deadline:
            time.sleep(.14)
            p,b,t,g,brake,wheel=point()
            if brake<.8 or g>.04 or abs(wheel)>.02:
                anchor=None
                continue
            if not anchor or math.dist(p,anchor[0])>1:anchor=(p,t)
            if t-anchor[1]>=540:break
        else:raise RuntimeError(('No level stop',p,g,brake,wheel))
        gap=math.dist(start,p)
        mark(q,'circuit',turn=round(turning,2),path=round(distance,2),span=round(width,2),
             gap=round(gap,2),ms=t-anchor[1],drift=round(math.dist(p,anchor[0]),3),
             steer=steer,gas=g,brake=brake)
        need(t>stamp and steer>.7 and 350<=abs(turning)<=389 and distance>850 and width>240
             and gap<width*.48,'Incomplete loop',turning,distance,gap,width)
    finally:
        q.xr('stick l 0 0','trigger r 0','trigger l 0')
        q.pose('btn b press 275',delay=3.5)
        cabin_rest(q)
    current='GetRefVariable "CurrentCarRef" (GetFormFromMod "UmDrivingVIIIb.esp" "000ADE")'
    need(q.expr(current)==car,'Lost track of driven car')
    driving=q.expr('('+current+').GetVariable "Driving"')
    mark(q,'driver exit',driving=driving,seat=q.core().get('seatContext'))
    need(driving==0 and not q.core().get('seatContext'),'Car retained control')


def drive(q,mark,scene,ready,course="open"):
    if course=='lake':
        need(math.dist([q.expr('player.GetPos '+x) for x in 'XY'],[-51970,-21300])<250,'Start at the lake')
    need(q.expr('IsModLoaded "UmDrivingVIIIb.esp"')==1,'No driving master')
    for name in ('vehicle-state','road-motion','ground-radio'):
        (q.session/(name+'.json')).unlink(missing_ok=True)
    # Reuse the actual steering manoeuvres. The old showcase's shoot and
    # optics callbacks are deliberately never called in an acceptance run.
    moves=[]
    def motion(q,tag,seconds,perform,**view):
        def read():
            a=q.state('road-motion.json')
            w=q.state('vehicle-state.json')
            return dict(road={k:a[k] for k in ('ref','tick','x','y','angle')},
                        wheel={k:w[k] for k in ('car','grabbed','gas','brake','steer','active')})
        before=read()
        perform()
        after=read()
        mark(q,tag,start=before,finish=after)
        need(after['road']['tick']>before['road']['tick'] and
             before['road']['ref']==after['road']['ref']==after['wheel']['car'] and
             after['wheel']['grabbed']==[1,1],'Both grips must remain on the driven wheel',tag)
        moves.append((before,after))
        if len(moves)==2:
            # Before releasing either grip, wait for a real stop. A successful
            # exit by itself does not show that a held brake could stop the car.
            q.xr('trigger r 0','trigger l 1')
            end=time.monotonic()+7
            anchor=None
            while time.monotonic()<end:
                time.sleep(.13)
                data=read()
                car,w=data['road'],data['wheel']
                if not (w['active'] and w['car']==car['ref']==before['road']['ref'] and w['grabbed']==[1,1]):
                    mark(q,'brake interrupted',sample=data,origin=after,anchor=anchor,
                         seat=q.core().get('seatContext'),course=course)
                    raise RuntimeError('Lost the driving controls during braking')
                if w['brake']<.8 or w['gas']>.04:
                    anchor=None
                    continue
                if anchor is None:anchor=car
                gap=math.hypot(anchor['x']-car['x'],anchor['y']-car['y'])
                if gap>1:
                    anchor=car
                elif car['tick']-anchor['tick']>=450:
                    mark(q,'held brake',distance=round(gap,3),ms=car['tick']-anchor['tick'],wheel=w)
                    break
            else:
                mark(q,'brake timeout',last=data,first=after)
                raise RuntimeError('No stationary interval under full brake')
    scene['drive'].__globals__.update(_ready=ready,_shoot=motion)
    scene['drive'](q,course=course)
    need(len(moves)==2,'Missing a drive segment')
    yaw=[(end['road']['angle']-start['road']['angle']+180)%360-180 for start,end in moves]
    mark(q,'wheel turns',right=yaw[0],left=yaw[1])
    need(min(map(abs,yaw))>1 and yaw[0]*yaw[1]<0,'Missing a steering response',yaw)
    a,b=moves[0][0]['road'],moves[-1][1]['road']
    travelled=math.hypot(b['x']-a['x'],b['y']-a['y'])
    car=f"{a['ref']:08X}"
    current='GetRefVariable "CurrentCarRef" (GetFormFromMod "UmDrivingVIIIb.esp" "000ADE")'
    need(q.expr(current)==car,'Lost track of driven car')
    driving=q.expr('('+current+').GetVariable "Driving"')
    mark(q,'road exit',distance=round(travelled,2),car=car,driving=driving)
    need(travelled>700 and driving==0,'Road test or exit failed',travelled,driving)
    cabin_rest(q)


def flight(q,mark,scene):
    # Native simulation fixture. Bring the owned craft to the test cell,
    # board by activating the pilot's chair, then fly with both controllers.
    bird=q.expr('GetFormFromMod "Player Vertibird.esm" "000E05"')
    seat=q.expr('GetFormFromMod "Vertibird Player Home - pilot inside.esp" "000C20"')
    for ref in (bird,seat):
        need(isinstance(ref,str) and len(ref)==8 and int(ref,16),'Missing pilot master or pilot seat',ref)
    piloting=lambda:q.expr('GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")')
    if not piloting():
        for name in ('flight-state','flight-control'):
            (q.session/(name+'.json')).unlink(missing_ok=True)
        scene['_outside'](q,16)
        scene['_settle'](q,16)
        def phase(n):
            need(q.expr(f'Call (CompileScript "FCQAFlightSeat.txt") {n}')==1,'Flight fixture failed',n)
        phase(0)
        time.sleep(2)
        phase(1)
        for _ in range(40):
            time.sleep(.55)
            if q.expr('player.IsInInterior')==1 and q.expr('GetActiveMenuMode')==0:break
        else:raise RuntimeError('Did not reach cockpit interior')
        time.sleep(1)
        phase(2)
        for _ in range(40):
            time.sleep(.5)
            if q.expr('GetActiveMenuMode')==1001:break
        else:raise RuntimeError('No pilot prompt')
        mark(q,'pilot prompt',menu=q.expr('GetActiveMenuMode'))
        q.pose('btn a press 156',delay=1)
        for _ in range(50):
            time.sleep(.6)
            if (q.state('flight-state.json') or {}).get('controlling'):break
    bird=q.expr('GetRefVariable "PilotingBird" (GetFormFromMod "Player Vertibird.esm" "000AE7")')
    need(piloting()==1 and isinstance(bird,str) and int(bird,16),'No piloted aircraft',bird)
    def read(name):
        f=q.state('flight-state.json') or {}
        c=q.state('flight-control.json') or {}
        mark(q,name,aircraft=f,controls=c)
        need(f.get('active') and f.get('car')==int(bird,16),'Pilot seat unavailable',f)
        return f,c
    try:
        start,c=read('pilot seat')
        need(len(c.get('sockets',[]))==2,'No controls')
        q.pose(*(f'hand {s} to grip {x} {y-.20} {z} 0 10 0 900' for s,(x,y,z) in zip('lr',c['sockets'])),delay=1.2)
        q.pose('grip l 1','grip r 1',delay=.68)
        q.pose('stick l 0 .7','head to .01 1.15 -.02 -14 -3 0 2300',delay=2.6)
        q.pose('stick r 0 .6','stick l 0 .3','head to -.01 1.13 -.03 10 -12 0 2600',delay=3)
        lift,c=read('lift')
        need(c['gripped']==[1,1],'Missing grip at liftoff')
        q.pose('stick r .15 .8','stick l 0 .1',delay=8)
        end,c=read('airborne')
        dist=math.dist([start[k] for k in 'xyz'],[end[k] for k in 'xyz'])
        mark(q,'flight',travel=round(dist,2),rise=round(end['z']-start['z'],2))
        need(c['gripped']==[1,1] and dist>500 and max(lift['z'],end['z'])>start['z']+20,'No sustained flight')
    finally:
        q.xr('stick l 0 0','stick r 0 0','grip l 0','grip r 0')
        if piloting():
            q.pose('btn b press 164',delay=4)
            for _ in range(20):
                if not piloting():break
                time.sleep(1.5)
    flying=piloting()
    mark(q,'landed',piloting=flying)
    need(flying==0,'Pilot still active after landing')
    q.neutral()


def outpost(q,mark,scene):
    site=q.root/'work/package-qa/profiles/FC Private Playtest/saves/FC_Watchpost.fos'
    need(site.is_file() and site.resolve()==site,'Private outpost fixture unavailable')
    q.go('load FC_Watchpost')
    q.await_play()
    time.sleep(2)
    q.dismiss()
    q.neutral()
    need(q.expr('aaaSettlementMainLogic.SettlementStarted')==1,'No founded outpost')
    guards=scene['_fort'](q,16)
    q.go('player.SetWeaponOut 0')
    mark(q,'private outpost',count=guards)
    return guards


def workshop(q,mark,scene,structure=False):
    outpost(q,mark,scene)
    group,code=('Shelters','350475') if structure else ('Storage','139FC6')
    palette='FCCityFree'+group
    base='FCCityPiece'+code
    scene['_inside'](q,-51955 if structure else -51045,-78192,0,5400)
    call=lambda name,args='':scene['_city'](q,name,' '+args)
    field=lambda:q.state('enclave-state.json') or {}
    count=lambda:q.expr('Call (CompileScript "FCQACountPiece.txt") '+base)
    resources=lambda:(q.expr('Call aaaWFBenchCountFN SpareParts'),
                      q.expr('player.GetItemCount FCCityPlan'+code),q.expr('aaaHardCore'))
    test=q.expr('CompileScript "FCQACountPiece.txt"')
    need(test and isinstance(test,str) and int(test,16),'No count fixture')
    before=resources()
    old=call('City/FreeMode','0')
    previous=q.expr('aaaWFBuildAnywhere')
    def wait_for_stage(stage):
        for _ in range(28):
            data=field()
            if data.get('stage')==stage and q.expr('aaaObjectPlaceingQuest.Stage')==stage:
                return data
            time.sleep(.15)
        raise RuntimeError(('Construction stage',stage,field()))
    try:
        q.go('set aaaWFBuildAnywhere to 1')
        if old==0:need(call('City/FreeMode','1')==1,'Could not enable free building')
        need(call('Forts/OpenCatalog')==1,'No workshop catalog')
        time.sleep(1.4)
        cat=int(q.expr('ListGetFormIndex FCCityFreePalettes '+palette))
        piece=int(q.expr('ListGetFormIndex '+palette+' '+base))
        need(min(cat,piece)>=0,'Palette or piece missing',group,base,cat,piece)
        need(call('City/FreeCatalog',f'4 {cat}')==1 and call('City/FreeCatalog',f'3 {piece}')==1,
             'Cannot select item',base)
        time.sleep(1.5)
        need(q.expr('aaaObjectPlaceingQuest.ActivemarkerTemp')==q.expr(base),'Wrong plan')
        initial=count()
        mark(q,'workshop catalog',group=group,piece=base,initial=initial,bank=cat,slot=piece)
        q.pose('head to 0 1.10 0 0 -28 0 700','hand l to grip -.22 .83 -.30 -8 50 -8 650',
               'hand r to grip .25 .89 -.34 -8 45 4 850',delay=1.3)
        q.pose('grip r 1',delay=.4)
        if structure:
            q.pose('stick r 0 .86',delay=1.45)
            q.pose('stick r 0 0',delay=.56)
        for yaw in (-8,25,-40,55,-65):
            for pitch in (45,60,25,5):
                q.pose(f'hand r to grip .25 .89 -.34 {yaw} {pitch} 4 320',delay=.76)
                data=field()
                if data.get('held') and data.get('valid') and data.get('stage')==2:break
            else:continue
            break
        else:raise RuntimeError(('No level ground',field().get('supportReason')))
        where=data.get('point')
        q.pose('grip r 0',delay=.65)
        need(field().get('valid') and not field().get('held'),'Plan moved on release')
        q.pose('btn a press 156',delay=.76)
        review=wait_for_stage(5)
        mark(q,'placement review',count=count(),ready=bool(review.get('valid')),point=where)
        need(review.get('valid') and count()==initial,'First press must only review')
        q.pose('trigger r pull 154',delay=.98)
        wait_for_stage(2)
        for _ in range(14):
            if count()!=initial:break
            time.sleep(.24)
        time.sleep(.9)
        final=count()
        mark(q,'placed shelter' if structure else 'placed footlocker',initial=initial,actual=final,remaining=resources()==before)
        need(where,'No preview coordinates')
        need(final==initial+1 and resources()==before,'No single free placement',initial,final)
        extra=q.expr('aaaObjectPlaceingQuest.ActiveMarker')
        mark(q,'next preview',active=extra,stage=field().get('stage'))
        need(isinstance(extra,str) and int(extra,16)>0 and field().get('stage')==2,'No second preview')
        # Forts uses a long Back to end placement mode.
        q.pose('btn b press 1300',delay=2.48)
        stage=q.expr('aaaObjectPlaceingQuest.Stage')
        ghost=q.expr('aaaObjectPlaceingQuest.ActiveMarker')
        after=count()
        mark(q,'cancel next',stage=stage,ref=ghost,remaining=after,holdMs=1300,selected=field().get('selected'))
        need(stage==0 and ghost in (0,'00000000') and after==final and not field().get('held'),'Another placement or stuck')
        # Count enumerates the whole cell. This second query checks the object
        # nearest the preview, even when there were older copies in the save.
        runpy.run_path(str(q.root/'tests/qa_terminal_features.py'))['piece'](q,mark,{},code,*where)
    finally:
        q.xr('grip r 0','stick r 0 0','trigger r 0')
        if q.expr('aaaObjectPlaceingQuest.Stage') in (2,5):q.pose('btn b press 1300',delay=2)
        q.go('set aaaWFBuildAnywhere to '+str(int(previous)))
        if old==0 and call('City/FreeMode','0')==1:call('City/FreeMode','1')
        q.neutral()


def recipe(q,mark,batch=1):
    # Supply enough material. Use the regular workbench, selection and
    # quantity confirmation. No commands create the finished product.
    count=lambda form:q.expr('player.GetItemCount '+form)
    menu=lambda:q.expr('GetActiveMenuMode')
    need(menu()==0,'Start outside dialogue and other menus',menu())
    index=int(q.expr('GetModIndex "Filthy Saloon Supplies.esp"'))
    need(0<index<255,'Saloon recipes inactive')
    recipe_id=(index<<24)|0x803
    q.go('player.SetWeaponOut 0','player.SetAV Repair 80')
    # Top up only what the requested operation needs. A previous aborted
    # menu may still have the materials in the private QA inventory.
    remaining=2*batch-int(count('00022103'))
    if remaining>0:
        q.go(f'player.AddItem 00022103 {remaining} 1')
        # The inventory update after closing Quantity may land a frame
        # later. Wait for the requested count without granting it twice.
        until=time.monotonic()+3
        while count('00022103')<2*batch and time.monotonic()<until:
            time.sleep(.15)
    initial=count('00022103')
    glasses=count('0005B633')
    need(initial>=2*batch,'No empty bottles')
    mark(q,'materials',requested=batch,initial=initial,added=max(remaining,0),glasses=glasses)
    time.sleep(.81)
    q.go('player.ShowRecipeMenu 0013B2C1')
    time.sleep(1.5)
    if menu()==1001:q.pose(f'btn a press {q.held(192)}',delay=1.0)
    if menu()==1059:
        mark(q,'first workbench tutorial',menu=1059)
        q.pose('btn b press 165',delay=1.2)
    try:
        seen=set()
        for i in range(55):
            need(menu()==1077,'Workbench closed',menu())
            selected=q.expr('GetRecipeMenuSelection')
            code=int(selected,16) if isinstance(selected,str) else int(selected)
            if code==recipe_id:break
            if code==0 and i<3:
                time.sleep(.42)
                continue
            seen.add(code)
            q.pose('stick l 0 -.93',delay=.16)
            q.pose('stick l 0 0',delay=.26)
            if i>=7 and len(seen)==1:raise RuntimeError(('No movement in recipe list',selected))
        else:raise RuntimeError(('No drinking glass in list',len(seen)))
        mark(q,'drinking glass',menu=menu(),selection=selected,initial=initial,rows=i+1)
        # On 1.3.1 X (Make) opens the quantity prompt. A confirms it.
        q.pose(f'btn x press {q.held(225)}',delay=1.15)
        need(menu()==1016,'No recipe quantity prompt',menu())
        for _ in range(min(12,int(initial//2)-batch)):
            q.pose('stick l -.92 0',delay=.17)
            q.pose('stick l 0 0',delay=.35)
            need(menu()==1016,'Quantity prompt closed before confirmation')
        q.pose(f'btn a press {q.held(225)}',delay=1.1)
        for _ in range(12):
            if count('0005B633')>glasses:break
            time.sleep(.25)
        new=count('0005B633')-glasses
        left=count('00022103')
        mark(q,'glass crafted',actual=new,remaining=left,initial=initial)
        need(new==batch and left==initial-2*batch,'Expected two bottles per glass',new,left,menu())
        mark(q,'quantity closed',menu=menu())
    finally:
        for _ in range(3):
            old=menu()
            if old not in (1077,1016):break
            q.pose(f'btn b press {q.held(188)}',delay=1.1)
            mark(q,'leave recipe',before=old,after=menu())
        q.neutral()
    need(menu()==0,'Still crafting',menu())


def company(q,mark):
    # A fresh, disposable recruitment setup. The real policy and the real
    # Forts hire routine must create the guard and charge the player.
    command='Call (CompileScript "FilthyCasual/Forts/Company.txt") '
    lookup=lambda name:int(q.expr('ListGetFormIndex FCCompanyDirectory '+name))
    size=lambda:q.expr('aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"')
    food=lambda:q.expr('aaaSettlementSuppliesStorageLogic.foodcount')
    ncr,legion=lookup('NCRFactionNV'),lookup('VCaesarsLegionFaction')
    total=q.expr(command+'0 0 0')
    need(min(ncr,legion)>=0 and total>100 and q.expr(command+'5 0 0')==0,
         'No faction directory or rival policy',ncr,legion,total)
    reaction=int(q.expr(command+f'7 {ncr} {legion}'))
    need(reaction//4==1 or reaction%4==1,'Unexpected faction relations')
    need(size()<=0 and not q.expr('aaaSettlementMainLogic.SettlementStarted'),'Use a stocked unbuilt fixture')
    q.go('set aaaSettlementMainLogic.SettlementStarted to 1',
         'set aaaSettlementSuppliesStorageLogic.foodcount to 70',
         'set aaaSettlementDaysCounter.guardcap to 20','set aaaSettlementDaysCounter.guardcount to 0',
         'aaaSettlementMapMarker.MoveTo player')
    mark(q,'directory',total=total,initial=food())
    ids=[]
    for faction in (ncr,ncr,legion):
        q.expr(command+f'4 {faction} 0')
        time.sleep(.88)
        mark(q,'hire' if faction==ncr else 'block rival',remaining=food(),count=size())
        if faction==ncr:
            guard=q.expr(f'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" {len(ids)}')
            need(isinstance(guard,str) and int(guard,16) and guard not in ids,'No distinct guard',guard)
            ids.append(guard)
        need(size()==len(ids) and food()==70-10*len(ids),'Unexpected policy result',ids,food(),size())
    need(len(ids)==2 and q.expr('aaaSettlementDaysCounter.guardcount')==2,'Guard roster mismatch')


def command_marker(q,mark,scene):
    scene['_outside'](q,16)
    scene['_settle'](q,16)
    q.go('player.SetGhost 1','player.SetWeaponOut 0','J3XVertibirdMarkerRed.Disable',
         'J3XVertibirdMarkerRed.MoveTo player','J3XVertibirdMarkerRed.Enable',
         'set J3XVertibirdMarkerQuest.activemarker to J3XVertibirdMarkerRed',
         'set J3XVertibirdMarkerQuest.setup to 0')
    field=lambda:q.state('enclave-state.json') or {}
    # 1.3.1 uses the gripped Field Kit's projection radius. The stock
    # quest's "distance" field remains the default even as the pointer moves.
    far=lambda:field().get('distance',0)
    point=lambda:[q.expr('J3XVertibirdMarkerRed.GetPos '+axis) for axis in 'XYZ']
    try:
        for pitch in (35,31,43,26,19):
            q.pose(f'hand r to grip .21 .945 -.36 0 {pitch} 0 892',delay=1.38)
            s=field()
            if s.get('selected') and s.get('marker') and s.get('valid'):break
        else:raise RuntimeError(('No native marker',s))
        q.pose('grip r 1',delay=.58)
        start=far()
        need(field().get("held"),'Grip did not take the pointer')
        q.pose('stick r 0 .85',delay=1.89)
        q.pose('stick r 0 0',delay=.41)
        changed=far()
        need(changed>start,'No marker distance response',start,changed)
        begin=point()
        q.pose(f'hand r to grip .28 .96 -.34 -17 {pitch} 3 835',delay=1.18)
        delta=math.dist(point(),begin)
        q.pose('grip r 0',delay=.75)
        need(field().get("released") and not field().get("held"),"Pointer not parked")
        mark(q,'troop pointer',distance=round(delta,2),initial=start,actual=changed,ready=bool(field().get('valid')))
        need(delta>10 and field().get('valid'),'Pointer did not track the controller',field())
        q.pose('trigger r pull 158',delay=1.39)
        active=q.expr('J3XVertibirdMarkerQuest.activemarker')
        enabled=q.expr('J3XVertibirdMarkerRed.GetDisabled')==0
        mark(q,'troop marker placed',active=active,visible=enabled)
        need(active in (0,'00000000') and enabled,'No confirmed marker')
    finally:
        q.xr('grip r 0','trigger r 0','stick r 0 0','btn b press 163')
        time.sleep(.65)
        q.neutral()


def porch(q,mark,exchange=False):
    import csv
    path=q.session/'pete-speech.csv'
    host=q.session/'pete-host.txt'
    need(host.is_file(),'No private robot trace. Start the playtest with FC_PETE_QA_DIR.')
    need(host.read_text().split()==[str(q.pid),'1'],'The robot declined this build or belongs to another session')
    # Do not stand across the NPC's path to the seat. Make the approach
    # with the thumbstick, then turn the head and both controllers together.
    # MoveTo on a chair can seat the *player*, even with an offset.
    # Start in the exterior east of the porch. Approach on foot.
    need(q.expr('player.GetParentCell')=='000DAEB9' and q.expr('player.GetSitting')==0,
         'First enter the Goodsprings exterior on foot')
    q.go('player.SetWeaponOut 0','set GameHour to 9.28','player.SetPosEx -67738 3432 8402')
    time.sleep(4)
    q.dismiss()
    q.neutral()
    q.go('EasyPeteRef.EvaluatePackage')
    for _ in range(72):
        if q.expr('EasyPeteRef.GetSitting')==3 and q.expr('EasyPeteRef.GetCurrentPackage')=='0010655E':break
        time.sleep(.57)
    else:raise RuntimeError('No seated actor at the porch')
    need(q.expr('ModelHasBlock EasyPeteRef "FCEP_Head"')==1,'Wrong actor model')
    mark(q,'porch seat',ready=True,robot=True)
    for _ in range(5):
        start=q.expr('player.GetAngle Z')
        correction=(270-start+180)%360-180
        if abs(correction)<8:break
        try:q.pose('stick r '+('.85' if correction>0 else '-.85')+' 0',delay=min(1.03,max(.112,abs(correction)/101)))
        finally:q.pose('stick r 0 0',delay=.74)
    start=q.expr('player.GetAngle Z')
    need(abs((start-270+180)%360-180)<15 and q.expr('player.GetSitting')==0,'Face the porch on foot')
    ex,ey=[q.expr('EasyPeteRef.GetPos '+axis)for axis in 'XY']
    def spot():
        px,py=q.expr(('player.GetPos X','player.GetPos Y'))
        return (start-math.degrees(math.atan2(ex-px,ey-py))+180)%360-180,math.hypot(px-ex,py-ey)
    def hand(h,side,y,z,a,p=18):
        r=math.radians(a)
        return f'hand {h} to grip {side*math.cos(r)+z*math.sin(r):.4f} {y} {z*math.cos(r)-side*math.sin(r):.4f} {a+6} {p} 0 786'
    yaw,initial=spot()
    q.pose(f'head pose 0 1.15 0 {yaw:.2f} -8 0',hand('r',.236,.719,-.18,yaw),hand('l',-.224,.721,-.19,yaw),delay=1.42)
    distance=initial
    for j in range(6):
        if distance<=110:break
        wait=min(.88,max(.21,(distance-103)/105))
        try:q.pose('stick l 0 .43',delay=wait)
        finally:q.pose('stick l 0 0',delay=.45)
        bearing,distance=spot()
        if abs(bearing-yaw)>180:bearing+=360 if yaw>0 else -360
        yaw=bearing
        q.pose(f'head to 0 1.143 0 {yaw:.2f} -13 0 562',delay=.73)
    mark(q,'approach',before=initial,distance=distance,bearing=yaw)
    need(45<distance<133 and initial-distance>25,'Did not approach Pete',initial,distance)
    angle=math.degrees(math.atan2(-32,distance))
    for offset,trim,y,p in [(5,0,.859,3),(4,3,.804,7),(1,1,.835,10),(0,-7,.825,1),(0,7,.811,14),(0,-13,.815,-4)]:
        q.pose(f'head to 0 1.13 0 {yaw+offset} {angle+trim} 0 693',hand('r',.18,y,-.335,yaw,p),delay=1.04)
        if q.expr('GetCrosshairRef')=='00104C80':break
    else:raise RuntimeError(('No porch target',q.expr('player.GetAngle Z'),q.expr('GetCrosshairRef')))
    mark(q,'point at speaker',target='00104C80',pitch=angle+trim)
    def speech():
        if not path.is_file():return []
        return [r for r in csv.reader(path.read_text().splitlines()) if len(r)==11 and r[-1]]
    def topics():
        end=time.monotonic()+45
        while time.monotonic()<end:
            menu,who,visible=q.expr(('GetActiveMenuMode','GetMenuTargetRef 1009',
                'GetUIFloat "DialogMenu/NOGLOW_BRANCH/DM_TopicList/visible"'))
            need(menu==1009 and who=='00104C80','Different conversation')
            if visible==1:
                time.sleep(.67)
                return
            time.sleep(.29)
        raise RuntimeError('No conversation choices')
    base=len(speech())
    q.pose('btn a press 152',delay=1.4)
    need(q.expr('GetMenuTargetRef 1009')=='00104C80','Wrong dialogue target')
    try:
        pane=q.core()
        angle=pane.get('dialogueSideDegrees')
        distance=pane.get('dialogueTargetDistance')
        mark(q,'porch dialogue',angle=angle,distance=distance,count=pane.get('dialoguePlacements'))
        need(pane.get('dialoguePlacements') and angle and distance,'Dialogue not placed')
        q.pose(f'head to 0 1.13 0 {yaw+(38 if angle<0 else -29)} -14 0 959',hand('r',.236,.722,-.19,yaw),delay=3.4)
        rows=speech()[base:]
        need(len(rows)>18,'No live robot observations',len(rows))
        jaws=[float(r[3]) for r in rows]
        motion=round(max(jaws)-min(jaws),4)
        mark(q,'porch motion',frames=len(rows),travel=motion,points=len(set(r[8] for r in rows)))
        need(motion>.02,'No jaw motion during conversation')
        if exchange:
            # Keep actor, overlay and interaction in one uninterrupted view.
            facing=yaw+(38 if angle<0 else -29)
            q.pose(f'head to .072 1.096 .055 {facing+1} -16 -.7 1320',delay=2.81)
            lean=q.core()
            need(q.expr('GetMenuTargetRef 1009')=='00104C80' and
                 lean.get('dialoguePlacements')>=pane['dialoguePlacements'],'Lost speaker on lean')
            mark(q,'lean',angle=lean['dialogueSideDegrees'],distance=lean['dialogueTargetDistance'],
                 target='00104C80',pos=q.state()['head']['pos'])
            topics()
            q.pose('stick l 0 -.85',delay=.145)
            q.pose('stick l 0 0',delay=1.72)
            mark(q,'choose line',target=q.expr('GetMenuTargetRef 1009'))
            second=len(speech())
            q.pose('btn a press 146',delay=1.26)
            q.pose(f'head to .032 1.12 .026 {yaw+(24 if angle<0 else -20)} -13 .3 1160',delay=3.57)
            response=speech()[second:]
            travel=round(max(float(r[3]) for r in response)-min(float(r[3]) for r in response),4) if response else 0
            mark(q,'answer',frames=len(response),travel=travel,target=q.expr('GetMenuTargetRef 1009'),pressMs=146)
            need(q.expr('GetMenuTargetRef 1009')=='00104C80' and len(response)>12 and travel>.02,
                 'No spoken response after selection')
            q.pose(f'head to .012 1.121 .018 {facing} -13 0 1165',delay=3.91)
        # B does not select the last topic. Give the speaker time to
        # finish the answer, navigate to Goodbye, then wait for the exit
        # line to finish naturally. No console close or scripted dismissal.
        topics()
        # Topics change after an answer, even in a single visit. Validate
        # the actual exit tile before moving the selection by thumbstick.
        tile='DialogMenu/NOGLOW_BRANCH/DM_TopicList/*:0'
        caption,index=q.expr(('GetUIString "'+tile+'/string"', 'GetUIFloat "'+tile+'/listindex"'))
        need(caption=='Goodbye.' and 0<index<=12 and int(index)==index,
             'Unrecognized exit choice',caption,index)
        for _ in range(int(index)):
            q.pose('stick l 0 -.90',delay=.143)
            q.pose('stick l 0 0',delay=.462)
        time.sleep(1.13)
        mark(q,'last choice',target=q.expr('GetMenuTargetRef 1009'),exitText=caption,steps=int(index))
        q.pose('btn a press 157',delay=1.27)
        until=time.monotonic()+18
        while q.expr('GetActiveMenuMode')==1009 and time.monotonic()<until:
            time.sleep(.369)
        mark(q,'farewell',menu=q.expr('GetActiveMenuMode'),pressMs=157)
        q.pose(f'head to 0 1.152 .01 {yaw+2} -11 0 1268',delay=1.77)
    finally:
        q.neutral()
    need(q.expr('GetActiveMenuMode')==0,'Still in conversation')
    mark(q,'end exchange',menu=0)


def run(q,which,ready,mark):
    ready(q)
    q.neutral()
    need(q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"')==0,'Leave pool before running a field case')
    scene=runpy.run_path(str(q.root/'tests/picture_scenes.py'))
    # These cases use only the gameplay helpers. Keep the original optics
    # and simulator feed. A recording, if requested, wraps this entire test.
    if which in ('rigpark','rigrecover'):shoulder_recovery(q,mark,which=='rigpark')
    elif which=='rigcold':shoulder_reload(q,mark)
    elif which=='riglocal':
        for side in ('L','R'):
            for segment in ('Clavicle','UpperArm','Forearm','Hand'):
                name='Bip01 '+side+' '+segment
                length=[q.expr(f'(player.GetNifBlockTranslation "{name}" 0 1)[{j}]') for j in range(3)]
                scale=q.expr(f'player.GetNifBlockScale "{name}" 1')
                mark(q,'local joint',joint=name,xyz=length,scale=scale)
        mark(q,'rig fit',fit=q.core().get('shoulderFit'))
    elif which in ('rigpeek','rigroad','rigstand','riglong'):shoulder_span(q,mark,scene,which)
    elif which=='fingers':fingers(q,mark)
    elif which=='fingerroll':finger_roll(q,mark)
    elif which in ('aidhold','aidempty','aidsqueeze','aidfar','aidmid','aidside','aidend','aidwithdraw','aidcancel','aidexpire','aidmiss','aidgrip','aidlost','aidinterrupt','aidpose','aidmenu','aidstall'):bottle_trial(q,mark,which)
    elif which=='drink':drink(q,mark)
    elif which=='archery':archery(q,mark,scene)
    elif which=='book':book(q,mark)
    elif which=='ride':ride(q,mark,scene)
    elif which=='drive':drive(q,mark,scene,ready)
    elif which=='lakewheel':drive(q,mark,scene,ready,'lake')
    elif which=='lake':lake(q,mark,scene)
    elif which=='look':look_test(q,mark)
    elif which=='dusk':
        need(not q.expr("player.IsInInterior") and not q.core()['seatContext'],"Use outdoor ground")
        start=q.expr("GetCurrentTime")
        need(7<=start<19.95,"Use the daytime fixture",start)
        q.clock(20.2)
        time.sleep(4)
        mark(q,"dusk",start=start,hour=q.expr("GetCurrentTime"))
    elif which=='circuit':circuit(q,mark,scene)
    elif which=='flight':flight(q,mark,scene)
    elif which in ('build','shelter'):workshop(q,mark,scene,which=='shelter')
    elif which=='company':company(q,mark)
    elif which=='recipe':recipe(q,mark)
    elif which=='recipe-batch':recipe(q,mark,2)
    elif which=='command':command_marker(q,mark,scene)
    elif which in ('porch','exchange'):porch(q,mark,which=='exchange')
    else:raise ValueError(which)
