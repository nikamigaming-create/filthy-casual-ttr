"""Native gameplay checks. Keep forced setup distinct from real input."""
import time
import math
from waste_playtest import GATES,REGIONS,CASE

def start(q):
    q.head()
    q.go('set GameHour to 13.45')
    q.go('player.SetGhost 1')
    q.equal('GetGlobalValue FCWTrack',1)

def activate(q,i):
    result=q.get(f'Call (CompileScript "FCWProbe.txt") (GetFormFromMod "FCTheLongHaul.esp" "{q.id(i)[2:]}") 1')
    time.sleep(.8)
    return result

def bearing(q,target):
    path=q.session/'target-probe.json'
    path.unlink(missing_ok=True)
    with (q.session/'game-command.txt').open('x') as f:f.write('sc_target '+target)
    for _ in range(32):
        a=q.state(path.name)
        if a:break
        time.sleep(.05)
    if not a.get('ok') or 'tracking' not in a:
        raise AssertionError(('Unloaded target',target,a))
    return a

def square_up(q,target):
    # Turn with the native right stick before pointing down at a box.
    # Rotating only the head and right hand through 130 degrees leaves the
    # left hand between the eyes and the prompt. Re-read the game after
    # each turn so this works at different refresh rates and sensitivities.
    q.head()
    time.sleep(.25)
    rate=128.
    previous=None
    for step in range(10):
        x,_,z=bearing(q,target)['tracking']
        yaw=math.degrees(math.atan2(-x,-z))
        if not step:print('Facing',target,'start',round(yaw,1),flush=True)
        if abs(yaw)<=15:break
        if previous is not None:
            moved=abs((yaw-previous+180)%360-180)
            if moved<1:break
            rate=max(40,min(310,moved/duration))
        previous=yaw
        duration=max(.055,min(.57,(abs(yaw)-5)/rate))
        try:
            q.xr(f'stick r {-1 if yaw>0 else 1} 0')
            time.sleep(duration)
        finally:q.xr('stick r 0 0')
        time.sleep(.35)
    print('Facing',target,'residual',round(yaw,1),'pulses',step,flush=True)

def aim(q,target,reach=False,*,prepare=False,align=False):
    if align:square_up(q,target)
    a=bearing(q,target)
    print('Target',target,a,flush=True)
    x,y,z=a.get('tracking',[0,.85,-1.5])
    h=q.core().get('heightOffset',0)
    yaw=math.degrees(math.atan2(-x,-z))
    q.aim_yaw=yaw
    angle=math.degrees(math.atan2(y-h-1.14,math.hypot(x,z)))
    # Turn the arm with the head. When the player faces behind the starting
    # pose, parking a controller on the original forward axis loses reach.
    hand=0,.95,-.25
    if reach:
        d=min(.55,math.hypot(x,z)*.37)
        hand=-math.sin(math.radians(yaw))*d,.83 if angle<-18 else 1.02,-math.cos(math.radians(yaw))*d
    u,v,w=hand
    pitch=math.degrees(math.atan2(y-h-v,math.hypot(x-u,z-w)))
    direct=math.degrees(math.atan2(u-x,w-z))
    # Sweep the grip across the latch. The narrow centre strip of an open
    # industrial frame can win the ray exactly on the centre line.
    search=([(23,0),(23,9),(23,-9),(39,0),(10,0),(0,0),(31,0),(17,0),
             (46,0),(6,0),(-10,0),(-23,0),(55,0),(10,7),(32,-8)] if reach else
            [(a,0) for a in (0,10,-10,23,-23,39,-39,55,-55)])
    if reach and a.get('height',99)<24:
        search=[(23,0),(28,0),(33,0),(19,0),(35,4),(31,-4),(24,6),(25,-6)]+search[1:]
    for trim,turn in search:
        hx=u+math.cos(math.radians(yaw))*.011*turn
        hz=w-math.sin(math.radians(yaw))*.011*turn
        q.xr('hand r aimtrim 0 0',f'head pose 0 1.14 0 {yaw:.3f} {angle if reach else angle+trim/2:.3f} 0',
             f'hand r grip pose {hx:.4f} {v:.4f} {hz:.4f} {direct+turn:.3f} {pitch+trim:.3f} 0')
        time.sleep(.29)
        found=q.get('GetCrosshairRef')
        print('Tracking',trim,turn,yaw,angle,found,q.get('GetCrosshairRefEx'),flush=True)
        if found==target:
            if prepare:return True
            q.xr('btn a press 160')
            time.sleep(.9)
            return True
    return False

def dispatch(q,i=0):
    g=GATES[i]
    q.move(g.base+2,0,-108 if CASE=='atlas' else -78,13,0,3.4)
    print('At dispatch',i,'area',q.global_('Region'),'dist',q.get('player.GetDistance '+q.id(g.base+2)),flush=True)
    target=q.id(g.base+2)
    print('Dispatch target',target,q.get(f'Call (CompileScript "FCWProbe.txt") (GetFormFromMod "FCTheLongHaul.esp" "{target[2:]}") 0'),flush=True)
    controlled=aim(q,target)
    print('VR activation',controlled,'map',q.global_('Map'),flush=True)
    if not q.global_('Map'):
        print('Activator result',activate(q,g.base+2),flush=True)
    if not q.global_('Map'):
        print('Direct action fallback',flush=True)
        q.set('Action',1)
        time.sleep(1)
    if not q.global_('Map'):
        print('Dispatch call fallback',q.call('Dispatch','1'),flush=True)
        time.sleep(.5)
    if CASE!='atlas':q.head(-2)
    print('Action',q.global_('Action'),'map',q.global_('Map'),'menu',q.get('GetActiveMenuMode'),flush=True)
    q.snap('dispatch')
    if CASE=='atlas':
        print('Dispatch panel',q.core().get('menu'),q.get('GetUIFloat "MessageMenu/visible"'),flush=True)
        q.xr('head to 0 1.14 0 1 -27 0 660')
        time.sleep(.8)
        q.snap('dispatch-low')
        q.head(-2)
    q.until('GetGlobalValue FCWMap',i+1)
    q.xr('btn a press 180')
    time.sleep(4.8)
    if q.get('GetActiveMenuMode')>0:q.snap('after-dispatch')
    print('Crossing',q.global_('Lock'),q.global_('Region'),q.global_('Passes'),q.global_('Active'),flush=True)
    q.until('player.GetParentWorldspace',q.id(REGIONS[0 if i<2 else 7].world),10)
    q.until('GetGlobalValue FCWLock',0)
    q.until('GetGlobalValue FCWPasses',1)
    q.equal('GetGlobalValue FCWActive',1)
    q.snap('arrive')
    q.equal('player.GetDead',0)
    if CASE=='walk':q.assert_(controlled,'Controller focus required')

def play(q,case):
    start(q)
    if case=='walk':dispatch(q)
    elif case=='courtyard':
        from waste_side import courtyard
        courtyard(q)
    elif case.startswith(('bench','streets')):
        from waste_reference import walk
        walk(q,case)
    elif case.startswith(('ways','effects','ramble')):
        from waste_side import run
        run(q,case)
    elif case.startswith(('market','trace','sell','inquiry','deal')):
        from waste_inquiries import run
        run(q,case)
    elif case.startswith(('gather','craft','stockcraft')):
        from waste_garden import run
        run(q,case)
    elif case.startswith('native'):
        from waste_reference import compare
        compare(q,case)
    elif case in ('outcomes','salvage','attack','fatal'):
        import waste_raids
        getattr(waste_raids,case)(q)
    elif case.startswith('lockers'):
        from waste_raids import lockers
        lockers(q,[int(n) for n in case[7:]] or list(range(1,9)))
    elif case.startswith('stalls'):
        from waste_stalls import check
        check(q,[int(n) for n in case[6:]] or list(range(1,9)))
    elif case in ('suite','dispatches','portraits','highlights','bright','torch'):
        import filthy_cinema
        getattr(filthy_cinema,case)(q)
    elif case=='skies':
        from waste_sky import check
        check(q,(1,2,3,4,5),True)
    elif case.startswith('sky'):
        from waste_sky import check
        check(q,[int(n) for n in case[3:]] or [4,5])
    elif case.startswith('shops'):
        from waste_sky import signs
        signs(q,[int(n) for n in case[5:]] or range(1,9))
    elif case=='court':
        from waste_rooms import inspect_court
        inspect_court(q)
    elif case=='visit':
        from waste_house import visit
        visit(q,(6,7,8))
    elif case.startswith('rooms'):
        from waste_rooms import tour
        tour(q,[int(n) for n in case[5:]] or range(1,9))
    elif case.startswith(('house','guest','voice','claim')):
        from waste_house import check_rooms
        check_rooms(q,[int(n) for n in case[5:]] or range(1,9),case[:5] in ('voice','claim'),case[:5] in ('house','voice'))
    elif case=='reload':
        from waste_reload import resume
        resume(q)
    elif case=='album':
        from waste_atlas import album
        album(q)
    elif case=='atlas':
        from waste_atlas import scout
        scout(q)
    elif case=='span':
        from waste_span import span
        span(q)
    elif case in ('relay','coast','bypass','layover','loaded','junctions'):
        from waste_convoy import embark
        embark(q,case)
    elif case=='speak':
        dispatch(q)
        from waste_story import first
        first(q)
    elif case in ('drive','recovery','preview','cockpit','journey','trailer','loop','flyover','belt','east','viaduct','split','checkpoint','nightshift','beams'):drive(q)
    else:raise ValueError(case)

def hire(q,i=0,strict=False):
    g=GATES[i]
    a=math.radians(g.angle)
    q.move(g.base+5,-89*math.sin(a),-89*math.cos(a),12,g.angle,3.5)
    caps=q.get('player.GetItemCount Caps001')
    print('Hire desk',caps,q.global_('Region'),q.get('IsModLoaded "UmDrivingVIIIb.esp"'),flush=True)
    control=aim(q,q.id(g.base+5),strict,align=strict,prepare=strict)
    if strict:
        q.assert_(control,'Reach the hire counter')
        q.equal('GetCrosshairRef',q.id(g.base+5))
        q.xr('btn a press 232')
        try:q.until('GetActiveMenuMode',1001,5)
        except RuntimeError:
            print('Road hire miss',i,'mode',q.get('GetActiveMenuMode'),'target',q.get('GetCrosshairRef'),
                  'pending',q.global_('Action'),'map',q.global_('Map'),'tracking',q.global_('Track'),flush=True)
            q.snap('hire-miss')
            raise
        q.equal('GetGlobalValue FCWMap',i+1)
        q.snap('motorpool')
    if not control or (not q.global_('Loan') and not q.get('GetActiveMenuMode')):
        print('Sign out by scripted activation',activate(q,g.base+5),flush=True)
    if q.get('GetActiveMenuMode')==1001:
        q.xr('btn a press 185')
        time.sleep(1)
    if not strict and not q.global_('Loan'):
        print('Sign out fallback',q.call('Dispatch','3'),flush=True)
        time.sleep(.7)
    print('Loan',q.global_('Loan'),q.global_('AtGate'),q.get('player.AuxVarGetRef "_FCWLoan"'),flush=True)
    q.until('GetGlobalValue FCWLoan',1)
    q.equal('GetGlobalValue FCWAtGate',i+1)
    q.equal('player.GetItemCount Caps001',caps-75)
    car=q.get('player.AuxVarGetRef "_FCWLoan"')
    q.assert_(isinstance(car,str) and car.startswith('FF'),car)
    return car

def probe(q,car,op=0):
    if op>=15:return q.get(f'Call (CompileScript "FCWBeamProbe.txt") "{car}" {op}')
    return q.get(f'Call (CompileScript "FCWDriveProbe.txt") "{car}" {op}')

def show(q,car):
    print('Vehicle',car,'driving fuel world gap heading cargo',*[probe(q,car,k) for k in [0,3,4,5,6,8]],'player',
          [q.get('player.GetPos '+k) for k in 'XYZ'],q.get('GetActiveMenuMode'),q.state('road-motion.json'),flush=True)

def drive(q):
    if CASE=='preview':q.go('set GameHour to 16.6')
    if CASE in ('checkpoint','nightshift','beams'):
        q.go('set GameHour to '+('22.16' if CASE!='checkpoint' else '11.23'))
        q.go('player.SetGhost 0')
    if CASE in ('trailer','loop','flyover','belt','east','viaduct','split'):
        q.go('player.AddItem 001264FE 1 1')
        q.go('player.EquipItem 001264FE 1 1')
    car=hire(q)
    if CASE=='preview':
        from waste_film import shot,nod
        q.head(-5)
        q.move(GATES[0].base+1,249,-287,19,None,1.3)
        view=(q.get('player.GetAngle Z')+180)%360-180
        shot(q,'westpass',6,nod(q,6,(view+25,-9,-.16,1.22,-.11),(view-7,-4,.23,1.26,-.28)))
    show(q,car)
    q.head(-12)
    q.go(f'player.MoveTo {car} 105 0 24')
    time.sleep(1.8)
    q.go('player.SetWeaponOut 0')
    cargo=probe(q,car,8)
    probe(q,car,7)
    probe(q,car,1)
    for _ in range(20):
        time.sleep(.5)
        if probe(q,car)==3:break
    show(q,car)
    q.assert_(probe(q,car)==3,'Boarding')
    time.sleep(.85)
    q.xr('trigger r .77')
    try:
        for _ in range(94):
            time.sleep(.105)
            pos=q.state('road-motion.json')
            if _%6==0:print('Moving',_,pos,flush=True)
            if pos.get('y',0)>50000:break
            if _%10==9 and q.global_('Passes')==1:break
    finally:
        q.xr('trigger r 0','trigger l 1')
        time.sleep(1.1)
        q.xr('trigger l 0')
    time.sleep(1.3)
    show(q,car)
    q.snap('drive')
    q.equal('GetGlobalValue FCWRegion',1)
    q.equal('GetGlobalValue FCWLock',0)
    q.equal('GetGlobalValue FCWPasses',1)
    q.equal('player.GetParentWorldspace',q.id(REGIONS[0].world))
    q.assert_(probe(q,car)==3,'Stay mounted')
    q.assert_(probe(q,car,4)==q.id(REGIONS[0].world),'World')
    q.assert_(probe(q,car,5)<170,'Seat gap')
    q.assert_(probe(q,car,8)==cargo+7,'Trunk')
    if CASE in ('trailer','loop','flyover','belt','east','viaduct','split'):
        if CASE!='trailer':
            from waste_loop import prove
            return prove(q,car,CASE)
        from filthy_cinema import highway
        highway(q,car)
    if CASE=='recovery':
        from waste_recovery import recover
        return recover(q,car)
    if CASE=='cockpit':
        from waste_driver import inspect
        inspect(q,car)
    if CASE=='journey':
        from waste_road import check
        check(q,car)
    if CASE in ('checkpoint','nightshift'):
        from waste_convoy import crossing
        crossing(q,car,CASE)
    if CASE=='beams':
        from waste_convoy import lamps
        lamps(q,car)
    if CASE=='preview':
        from waste_film import drive_in
        drive_in(q,car)
