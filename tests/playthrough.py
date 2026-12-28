"""One person plays the mod, start to finish. Every part is a single unbroken take from the player's own eye.

    picture play hello

Nothing is staged between the movements. Hands, head and fingers run on one clock (tests/human.py), the game does the rest,
and each part checks in the game that the thing it shows really happened. A part that fails says so and is not filmed around.
"""
import math,runpy,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'human.py'))
P=runpy.run_path(str(HERE/'picture_scenes.py'))
Person=H['Person']
# A person's hands need more than a film's 24.
P['_film'].__globals__['RATE']=30
LAP_L=(-.21,.76,-.33,8,30,-18)
LAP_R=(.23,.74,-.30,-6,32,16)


def perform(q,name,person,tail=1.,during=None,facing=0.,sound=True):
    """Play a performance and film it. `during` gets the clock and may watch or use the game while it runs."""
    report=person.check(tail)
    print('PERFORM',name,report,flush=True)
    long=person.end+tail
    file=q.session/'act.txt'
    play=person.write(file,tail,facing)
    def run():
        q.xr(play)
        t0=time.monotonic()
        clock=lambda:time.monotonic()-t0
        if during:
            during(clock)
        time.sleep(max(0,long-clock()))
    # The first pose is held before the camera rolls, so the take opens on a person sitting there, not on a jump.
    rows=file.read_text().splitlines()
    hold=q.session/'hold.txt'
    hold.write_text('\n'.join(str(n*11.11)+' '+rows[0].split(' ',1)[1] for n in range(4))+'\n')
    q.xr('act '+hold.resolve().as_posix())
    time.sleep(.5)
    try:
        P['_shoot'](q,'play-'+name,math.ceil(long),run,sound=sound)
    finally:
        q.xr('act stop','input clear')


def live(q,name,seconds,beats,**view):
    """For parts where a hand has to meet something in the game. `beats` are (second, commands or a function), all on one clock,
    each started while the last movement is still under way. The simulator's `human on` turns every one into a real reach."""
    def run():
        t0=time.monotonic()
        for at,what in beats:
            time.sleep(max(0,at-(time.monotonic()-t0)))
            if callable(what):
                what()
            else:
                q.xr(*([what] if isinstance(what,str) else what))
        time.sleep(max(0,seconds-(time.monotonic()-t0)))
    P['_shoot'](q,'play-'+name,math.ceil(seconds),run,**view)


def rotation(yaw,pitch,roll):
    """Degrees, in the headset's own order: yaw, then pitch, then roll."""
    y,x,z=(math.radians(angle) for angle in (yaw,pitch,roll))
    c,s=math.cos,math.sin
    about_y=np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])
    about_x=np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]])
    about_z=np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]])
    return about_y@about_x@about_z


def angles(turn):
    """The other way round: yaw, pitch and roll of a rotation."""
    yaw=math.atan2(turn[0,2],turn[2,2])
    pitch=-math.asin(turn[1,2])
    roll=math.atan2(turn[1,0],turn[1,1])
    return [math.degrees(angle) for angle in (yaw,pitch,roll)]


class HeldBottle:
    """It stands upright when it lands in the hand. From that, work out where the hand goes to tip the neck to the lips."""

    def __init__(self,q):
        hand=q.state()['handR']
        self.q=q
        self.upright=rotation(*hand['ypr'])
        self.from_hand=self.upright.T@(np.array(q.core()['heldTracking'])-hand['pos'])

    def tip(self,tilt,neck,ms):
        """A beat: lean the bottle back by `tilt` degrees with its mouth, `neck` metres up from its middle, at the lips."""
        def move():
            held=self.q.core()
            if held.get('heldFood') is False:      # Already empty.
                return
            turn=rotation(0,tilt,0)@self.upright
            mouth_from_middle=turn@self.upright.T@np.array([0,neck,0])
            hand=np.array(held['mouthTracking'])-mouth_from_middle-turn@self.from_hand
            pose=' '.join(f'{v:.4f}' for v in (*hand,*angles(turn)))
            self.q.xr(f'hand r to grip {pose} {ms}')
        return move


def take_from_bag(q,item):
    q.go(f'player.AddItem {item} 1 1')
    q.neutral()
    q.command('sc_aid')
    time.sleep(.4)
    q.command('sc_pick '+item)
    time.sleep(1.8)
    if not q.core().get('heldFood'):
        raise RuntimeError('Nothing in the hand')


def drink(q,item='000151A1'):
    """Take a bottle out of the bag, look at the label, turn it, drink it, and put the empty down."""
    P['_ready'](q)
    P['_outside'](q,17.6)     # The saloon is too dark to see a label in.
    P['_settle'](q,17.6)
    take_from_bag(q,item)
    bottle=HeldBottle(q)
    count=q.expr('player.GetItemCount '+item)
    q.pose('hand r to grip .27 .80 -.40 0 14 0 600','head to 0 1.14 0 4 -10 0 600',delay=1.1)
    live(q,'drink',12.6,[
        (.5,'head to .01 1.135 -.02 11 -25 2 620'),
        (.62,('hand r to grip .13 1.00 -.40 -14 18 -10 900','hand l to grip -.15 .86 -.34 14 34 -20 900')),
        (1.75,'hand r to grip .12 1.02 -.38 22 16 12 820'),
        (2.75,'hand r to grip .14 1.00 -.40 -10 14 -4 700'),
        (3.45,'head to 0 1.145 0 3 -8 0 760'),
        (3.5,bottle.tip(34,.21,900)),
        (4.45,'head to 0 1.15 .01 0 9 0 700'),
        (4.6,bottle.tip(56,.135,620)),
        (5.5,bottle.tip(66,.125,520)),
        (6.4,bottle.tip(72,.12,500)),
        (7.6,'head to 0 1.145 0 4 -9 0 760'),
        (7.7,'hand r to grip .17 .97 -.42 -12 16 -4 900'),
        (8.5,'head to .01 1.14 -.01 13 -26 2 560'),
        (8.75,'hand r to grip .29 .80 -.42 -6 22 6 900'),
        (9.7,'hand r to grip .31 .74 -.44 -4 30 14 420'),
        (10.1,'grip r 1'),
        (10.3,'grip r 0'),          # A squeeze lets the empty go. Until then that hand can hold nothing else.
        (10.4,'head to .02 1.14 -.01 16 -34 2 480'),
        (11.6,'head to 0 1.145 0 -4 -7 0 700'),
    ])
    d=q.core()
    if d.get('heldFood') is not False and not d.get('emptyBottleRef'):
        raise RuntimeError('It was never drunk')
    if q.core().get('nativeGrabRef'):
        raise RuntimeError('The empty is still in the hand')
    print('DRANK',count,'to',q.expr('player.GetItemCount '+item),flush=True)
    q.neutral()


def hello(q):
    """Hands first. Look at them the way everybody does the first time: palms, backs, fists, fingers, then point at something."""
    P['_ready'](q)
    P['_outside'](q,16.4)
    P['_settle'](q,16.4)
    p=Person((0,1.15,0,3,-9,0),LAP_L,LAP_R,11)
    t=.7
    p.squeeze('l',.0,.16,.2).squeeze('r',.0,.2,.2)
    # A look round the room before anything else.
    p.glance(t,(24,-5,2),.75).glance(t+1.15,(-19,-8,-2),.95)
    t+=2.35
    # Both hands come up, the right a little after the left. Palms, then backs.
    p.glance(t,(1,-20,0),.6,(0,-.004,-.012))
    p.reach('l',t+.12,(-.115,1.00,-.37,-22,44,-62),.78)
    p.reach('r',t+.25,(.125,.985,-.355,20,42,60),.80)
    t+=1.35
    p.reach('l',t,(-.125,1.01,-.38,-26,40,34),.70)
    p.reach('r',t+.16,(.128,.995,-.37,24,38,-32),.74)
    p.glance(t+.2,(6,-21,2),.6)
    t+=1.15
    p.reach('l',t,(-.115,1.00,-.36,-24,43,-40),.62)
    p.reach('r',t+.09,(.125,.995,-.36,22,41,38),.66)
    p.glance(t+.1,(-3,-21,-1),.55)
    # Slow fists, one after the other, then a few quick ones.
    t+=.85
    p.squeeze('l',t,1,.42).pull('l',t+.10,1,.40).squeeze('r',t+.33,1,.40).pull('r',t+.45,1,.36)
    p.touch('l',t+.12,t+1.05,'stick').touch('r',t+.46,t+1.28,'stick')
    p.squeeze('l',t+.98,.08,.30).pull('l',t+1.02,0,.26).squeeze('r',t+1.20,.08,.30).pull('r',t+1.25,0,.26)
    t+=1.75
    # Point with the right hand, let the eyes follow the finger.
    p.squeeze('r',t,1,.22)
    p.reach('r',t+.02,(.115,1.035,-.52,16,12,-8),.62,arc=(.01,.02,0))
    p.reach('l',t+.10,(-.20,.84,-.36,10,34,-20),.85)
    p.squeeze('l',t+.2,.2,.3)
    p.touch('r',t+.05,t+2.2,'stick')
    p.glance(t+.05,(12,-6,0),.5)
    t+=1.05
    p.reach('r',t,(-.01,1.05,-.53,41,9,-4),.85,arc=(0,.012,-.01))
    p.glance(t-.06,(29,-6,1),.75)
    t+=1.25
    # A thumbs up for whoever is watching, held a moment, a small nod with it.
    p.pull('r',t,1,.16)
    p.reach('r',t+.05,(.07,1.02,-.42,24,38,-4),.55)
    p.glance(t+.05,(2,-11,0),.5)
    p.touch('r',0,t+.1,'stick')
    p.glance(t+.75,(2,-16,0),.22).glance(t+1.02,(1,-9,0),.30)
    t+=1.65
    p.squeeze('r',t,.2,.3).pull('r',t,0,.25)
    p.reach('r',t+.05,LAP_R,.95,arc=(.02,0,.01))
    p.reach('l',t+.18,LAP_L,.8)
    p.glance(t+.1,(-5,-8,0),.7)
    perform(q,'hello',p,1.2)


def night(q):
    """The wrist light after dark: switch it on, look for the way with it, then put the lamp on the head and use both hands."""
    P['_ready'](q)
    q.go('player.SetGhost 1','coc GSSchoolHouse')     # Dark, small and full of corners: what a lamp is for.
    time.sleep(7)
    q.dismiss()
    P['_clock'](q,.4)
    q.go(f"player.SetAngle Z {q.expr('player.GetAngle Z')-140:.0f}")     # From the door to the classroom.
    P['_settle'](q,.4)
    q.command('sc_lamp_wrist')
    def body(seed,first):
        p=Person((0,1.60,0,2,-9,0),(-.23,1.08,-.30,10,34,-18),(.24,1.02,-.24,-4,34,14),seed)
        t=.8 if first else .5
        if first:
            # Lift the wrist, find the switch side, then lead with the light and let the head follow it.
            p.glance(t,(12,-26,2),.5)
            p.reach('l',t+.05,(-.14,1.33,-.38,14,38,-22),.62)
            t+=1.25
            for yaw,pitch,go,wait in ((-30,41,1.0,.55),(16,47,1.25,.45),(39,38,.95,.7),(4,50,1.15,.5)):
                r=math.radians(yaw)
                p.reach('l',t,(-.17-.13*math.sin(r),1.36+(47-pitch)*.004,-.43+.03*abs(math.sin(r)),yaw,pitch,-9),go,arc=(0,.014,0))
                p.glance(t+.16,(yaw*.62,(pitch-48)*.55-5,yaw*.05),go*.92,(0,0,-.004))
                t+=go+wait
        else:
            # Now the beam is wherever the eyes are, and both hands are free.
            p.squeeze('l',.1,.2,.3).squeeze('r',.1,.2,.3)
            for yaw,pitch,go,wait in ((-34,-6,.9,.5),(9,-24,.85,.75),(33,-3,.95,.55),(0,-12,.8,.4)):
                p.glance(t,(yaw,pitch,yaw*.06),go)
                t+=go+wait
            p.reach('l',.9,(-.30,1.25,-.42,24,44,-20),.95)
            p.reach('r',2.5,(.27,1.21,-.40,-20,42,18),.9)
            p.squeeze('r',2.6,.7,.4).squeeze('r',3.6,.2,.4)
            p.reach('l',4.1,(-.24,1.05,-.29,10,34,-18),1.0)
            p.reach('r',4.3,(.24,1.01,-.25,-4,34,14),.9)
        return p
    def on(clock):
        time.sleep(1.45)
        q.go('TogglePipBoyLight 1')
        stroll(1.2)
    def stroll(wait):
        time.sleep(wait)
        q.xr('stick l 0 .3')
        time.sleep(1.8)
        q.xr('stick l 0 0')
    try:
        perform(q,'night-wrist',body(21,True),.8,on)
        q.command('sc_lamp_head')
        time.sleep(.6)
        perform(q,'night-head',body(22,False),.8,lambda clock:stroll(1.6))
        print('HEAD LAMP',q.core().get('headLamp'),flush=True)
    finally:
        q.go('TogglePipBoyLight 0')
        q.command('sc_lamp_wrist')


def road(q,kind='roadster'):
    """Get in, look the car over, put both hands on the wheel, pull away and drive, glancing at the road, the mirror side and the radio."""
    P['_ready'](q)
    P['_travel'](q,*P['HIGHWAY'],0,17.7,P['MCCARRAN'])
    P['_settle'](q,17.7)
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{P["CARS"][kind]}") 1 220 0')
    if not isinstance(car,str) or not car.startswith('FF'):
        raise RuntimeError(car)
    time.sleep(1.5)
    q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
    for _ in range(40):
        time.sleep(.5)
        if q.state('ground-radio.json'):
            break
    else:
        raise RuntimeError('Never took the seat')
    d=q.state('vehicle-state.json')
    if d.get('car')!=int(car,16):
        raise RuntimeError('Wrong car')
    q.pose('head pose 0 1.17 .03 0 -14 0','hand l grip pose -.24 .74 -.24 6 30 -12','hand r grip pose .24 .74 -.22 -6 30 12',delay=.6)
    time.sleep(6)
    def rim(deg,ms,side='lr'):
        a=math.radians(deg)
        out=[]
        for s,sign in zip('lr',(-1,1)):
            if s in side:
                x,y,z=[h+sign*(math.cos(a)*(e-h)+math.sin(a)*(u-h)) for h,e,u in zip(d['center'],d['right'],d['up'])]
                out.append(f'hand {s} to grip {x:.4f} {y-.2:.4f} {z:.4f} 0 0 0 {ms}')
        return out
    was=q.state('road-motion.json')
    try:
        live(q,'road',15,[
            (.4,'head to .01 1.165 .02 19 -17 2 760'),
            (1.35,'head to -.01 1.165 .02 -16 -20 -1 820'),
            (2.0,rim(0,820,'l')),
            (2.25,rim(0,900,'r')),
            (2.3,'head to 0 1.165 .02 0 -24 0 620'),
            (3.2,'grip l 1'),
            (3.32,'grip r 1'),
            (3.7,'head to 0 1.175 .02 0 -9 0 700'),
            (4.1,'trigger r .35'),
            (4.4,'trigger r .55'),
            (4.9,'trigger r .72'),
            (6.0,rim(6,760)),
            (6.1,'head to .01 1.17 .02 -5 -9 -1 800'),
            (7.2,rim(-3,820)),
            (7.4,'head to 0 1.17 .02 3 -8 1 900'),
            (8.4,rim(1,700)),
            (9.2,'trigger r .3'),
            (9.4,'head to -.02 1.165 .02 38 -6 2 620'),
            (9.8,'trigger r 0'),
            (10.4,'head to 0 1.17 .02 1 -8 0 560'),
            (10.7,rim(-5,800)),
            (11.0,'trigger l .4'),
            (11.8,rim(0,800)),
            (12.0,'trigger l .8'),
            (12.4,'head to .01 1.175 -.01 0 -12 0 700'),
            (13.8,'head to 0 1.17 .02 -28 -7 -2 700'),
        ],sound=True)
        if q.state('vehicle-state.json').get('grabbed')!=[1,1]:
            raise RuntimeError('Hands left the wheel')
        now=q.state('road-motion.json')
        moved=math.hypot(was['x']-now['x'],was['y']-now['y'])
        print('ROAD drove',round(moved/70),'metres',flush=True)
        if moved<1400:
            raise RuntimeError(('Hardly moved',moved))
    finally:
        q.xr('trigger r 0','trigger l 1')
        time.sleep(1.6)
        q.xr('trigger l 0','grip l 0','grip r 0')
        q.pose(f'btn b press {q.held(340)}',delay=3.2)


def guns(q):
    """Two taps of a thumb and the guns float up. Touch one, and it is in the hand. Three raiders, from the hip to the last shot."""
    P['_ready'](q)
    P['_travel'](q,*P['HIGHWAY'],0,17.7,P['MCCARRAN'])
    q.change(0)
    P['_settle'](q,17.7)
    refs=[]
    q.go('player.SetGhost 1','player.SetAV Guns 100','player.SetAV Health 900')
    q.pistol()
    pistol=int(q.expr('player.GetEquippedObject 5'),16)
    q.go('player.SetCurrentAmmoRounds 13')
    q.neutral()
    q.go('player.SetWeaponOut 0')
    time.sleep(1.5)
    GANG=P['GANG']
    hp=lambda:[q.expr(GANG.format(i)+'GetAV Health') for i in range(len(refs))]
    try:
        refs=P['_gang'](q,((-120,560),(35,640),(170,590)),restrain=True)
        before=hp()
        x,y=[q.expr('player.GetPos '+k) for k in 'XY']
        yaw=math.radians(q.expr('player.GetAngle Z'))
        def bearing(n):
            dx,dy=[q.expr(GANG.format(n)+'GetPos '+k)-v for k,v in (('X',x),('Y',y))]
            return -math.degrees(math.atan2(dx*math.cos(yaw)-dy*math.sin(yaw),dx*math.sin(yaw)+dy*math.cos(yaw)))
        # The console is slow and would freeze the hand mid-reach. They are held where they stand, so measure before the take.
        at=[bearing(n) for n in range(3)]
        q.pose('head pose 0 1.15 0 4 -8 0','hand l grip pose -.25 .80 -.33 8 26 -14','hand r grip pose .25 .79 -.32 -6 26 12',delay=.9)
        def pick():
            seen=q.core().get('previews') or []
            mine=[p for p in seen if p['form']==pistol]
            if not mine:
                raise RuntimeError(('The pistol is not on the wheel',[hex(p['form']) for p in seen]))
            x,y,z=mine[0]['tracking']
            q.xr(f'hand r to grip {x:.3f} {y-.02:.3f} {z+.05:.3f} -8 48 4 640',f'head to {x*.1:.3f} 1.145 -.02 {-x*60:.0f} -17 0 520')
        def aim(n,ms=430):
            a=at[n]
            r=math.radians(a)
            side=math.sin(r)
            return lambda:q.xr(
                f'head to {.01*n:.2f} 1.155 -.02 {a*.8:.1f} -5 0 {ms-70}',
                f'hand r to grip {.065-side*.46:.3f} 1.045 -.49 {a+1:.1f} 57 0 {ms}',
                f'hand l to grip {.012-side*.42:.3f} .985 -.455 {a-18:.1f} 44 -40 {ms+60}')
        live(q,'guns',17,[
            (.5,'head to 0 1.15 0 -12 -7 0 700'),
            (1.5,'head to 0 1.15 -.01 3 -17 0 620'),
            (1.7,'hand r to grip .22 .93 -.38 -4 22 8 700'),
            (2.2,'thumbrest l on'),
            (2.42,'thumbrest r on'),
            (2.51,'thumbrest r off'),
            (2.62,'thumbrest r on'),
            (2.8,('thumbrest l off','thumbrest r off')),
            (3.75,pick),
            (5.3,aim(1,760)),
            (6.5,aim(0)),
            (7.05,'trigger r pull 120'),
            (7.5,'trigger r pull 120'),
            (7.95,'trigger r pull 120'),
            (8.40,'trigger r pull 120'),
            (8.9,aim(1)),
            (9.45,'trigger r pull 120'),
            (9.90,'trigger r pull 120'),
            (10.35,'trigger r pull 120'),
            (10.85,aim(2)),
            (11.40,'trigger r pull 120'),
            (11.85,'trigger r pull 120'),
            (12.30,'trigger r pull 120'),
            (12.75,'trigger r pull 120'),
            (13.4,'head to 0 1.15 0 9 -5 0 620'),
            (13.8,'head to 0 1.15 0 -10 -6 0 800'),
            (14.0,('hand r to grip .20 .93 -.40 -8 48 10 900','hand l to grip -.24 .80 -.34 8 28 -14 850')),
            (15.2,'head to 0 1.15 0 0 -8 0 700'),
        ])
        after=hp()
        dead=[q.expr(GANG.format(i)+'GetDead') for i in range(len(refs))]
        print('GUNS health',before,'to',after,'down',dead,flush=True)
        if not all(dead):
            raise RuntimeError(('Somebody is still standing',before,after))
    finally:
        q.xr('trigger r 0','thumbrest l off','thumbrest r off')
        P['_clear_gang'](q,refs)


def bow(q):
    """Three arrows, the way somebody who shoots does it."""
    P['archer'](q,'3','4','eye')


def pony(q):
    """Call Buttercup on the wrist, watch her land and unfold, walk up, swing on and ride out."""
    P['_ready'](q)
    pony=P['_tools'](q,'buttercup_ride')
    with P['_sun'](q,17.6):
        # Her parts load on the first call.
        if q.expr('player.AuxVarGetRef "_FCButtercup"')=='00000000':
            pony['stage'](q)
            pony['deploy'](q)
            time.sleep(1)
        else:
            q.neutral()
            q.go('player.SetWeaponOut 0','player.MoveTo VendortronRef -90 -300 4')
            time.sleep(5)
            q.dismiss()
        if not q.expr('(player.AuxVarGetRef "_FCButtercup").GetDisabled'):
            pony['open_world'](q)
            pony['issue'](q,'COLLAPSE')
            pony['close'](q)
            time.sleep(4)
        q.neutral()
        pony['open_world'](q)
        pony['focus'](q)
        went=[]
        def whole():
            pony['deploy'](q)
            q.xr('stick l 0 0','head to .01 1.14 0 12 -16 0 800')
            time.sleep(1)
            pony['approach'](q)
            pony['mount'](q)
            start=pony['ride'](q,True)['position']
            time.sleep(.3)
            q.xr('head to 0 1.15 -.02 8 -10 0 900','stick l 0 .55')
            time.sleep(1.5)
            q.xr('stick l 0 .9','head to -.01 1.145 -.02 -14 -7 -1 1100')
            time.sleep(1.7)
            q.xr('stick r .18 0','head to .01 1.15 -.02 6 -12 1 1200')
            time.sleep(1.5)
            q.xr('stick r 0 0','head to 0 1.15 -.01 0 -6 0 900')
            time.sleep(1.2)
            q.xr('stick l 0 0')
            time.sleep(.8)
            went.append(math.dist(start,pony['ride'](q,True)['position']))
        try:
            P['_shoot'](q,'play-pony',24,whole)
            print('PONY rode',round(went[0]/70),'metres',flush=True)
            if went[0]<140:
                raise RuntimeError('She stayed where she was')
        finally:
            q.xr('stick l 0 0','stick r 0 0')
            q.pose(f'btn b press {q.held(190)}',delay=1.4)


def robot(q):
    """Metal hands. Look them over, work the fingers, then mend yourself: one fusion cell, pressed into your own forearm."""
    P['_ready'](q)
    P['_outside'](q,17.4)
    P['_open_ground'](q)
    fix=P['_tools'](q,'robot_repair')
    q.change(3)
    P['_settle'](q,17.4)
    q.neutral()
    n=int(q.expr('player.GetItemCount 20772'))
    if n!=1:
        q.go('player.'+('AddItem' if n<1 else 'RemoveItem')+f' 20772 {abs(1-n)} 1')
    q.go('player.RestoreAV Health 250','player.DamageAV Health 60')
    time.sleep(.6)
    before=q.expr('player.GetAV Health')
    kicks=fix['confirm'](q,repairCount=1,repairHeld=False)['repairKicks']
    q.pose('head pose 0 1.14 0 3 -9 0','hand l grip pose -.22 .77 -.33 8 30 -18','hand r grip pose .23 .75 -.30 -6 32 16',delay=.9)
    try:
        live(q,'robot',17,[
            (.4,'head to .01 1.14 -.01 -3 -27 0 640'),
            (.55,'hand l to grip -.13 .99 -.38 -22 42 -58 820'),
            (.72,'hand r to grip .14 .98 -.37 20 40 56 840'),
            (1.9,'grip l squeeze 420'),
            (2.25,'grip r squeeze 420'),
            (3.0,'hand l to grip -.14 1.0 -.39 -26 38 30 760'),
            (3.15,'hand r to grip .145 .985 -.38 24 36 -30 780'),
            (4.1,'grip l squeeze 260'),
            (4.3,'grip r squeeze 260'),
            (5.0,('hand l to grip -.23 .80 -.34 6 30 -20 860','hand r to grip .22 .79 -.32 -4 30 14 820')),
            (5.1,'head to 0 1.145 0 -4 -12 0 700'),
            (6.4,('head to 0 1.14 0 -13 -40 -3 900','hand r to grip .15 .948 -.061 31 24 -7 760')),
            (7.2,'hand r to grip .045 1.01 .04 35 20 -9 460'),
            (7.8,'grip r 1'),
            (8.1,('head to 0 1.14 0 1 -21 -2 805','hand l to grip -.144 .997 -.415 -47 9 -73 810','hand r to grip .063 .961 -.238 35 23 -12 784')),
            (9.8,('head to 0 1.14 0 14 -24 0 830','hand l to grip -.068 1.087 -.408 -58 15 -61 825','hand r to grip -.042 .951 -.25 39 12 -40 923')),
            (11.7,'grip r 0'),
            (11.8,('head to 0 1.14 0 3 -14 0 900','hand l to grip -.19 .92 -.36 -22 36 -52 880','hand r to grip .24 .74 -.28 12 33 12 830')),
            (13.0,'grip l squeeze 320'),
            (13.9,'head to 0 1.145 0 12 -7 0 900'),
            (14.2,'hand l to grip -.22 .77 -.33 8 30 -18 900'),
            (15.3,'head to 0 1.145 0 0 -8 0 800'),
        ])
    finally:
        q.xr('grip r 0','grip l 0')
    fix['confirm'](q,repairCount=0,repairKicks=kicks+1)
    after=q.expr('player.GetAV Health')
    print('ROBOT health',before,'to',after,flush=True)
    if after<=before:
        raise RuntimeError('Nothing was repaired')


def mutant(q):
    """The big one. Look at the size of those hands, close them, spread them, and make two fists."""
    P['_ready'](q)
    P['_outside'](q,17.2)
    P['_open_ground'](q)
    q.change(2)
    P['_settle'](q,17.2)
    q.neutral()
    p=Person((0,1.15,0,3,-9,0),LAP_L,LAP_R,31)
    t=.6
    p.glance(t,(18,-6,1),.7).glance(t+1.1,(-14,-9,-1),.9)
    t+=2.1
    p.glance(t,(0,-22,0),.6)
    p.reach('l',t+.08,(-.15,1.00,-.40,-22,44,-60),.85)
    p.reach('r',t+.24,(.155,.99,-.39,20,42,58),.88)
    t+=1.6
    p.reach('l',t,(-.16,1.01,-.41,-26,40,32),.8)
    p.reach('r',t+.13,(.165,1.0,-.40,24,38,-30),.8)
    t+=1.15
    p.squeeze('l',t,1,.45).pull('l',t+.08,1,.42).squeeze('r',t+.22,1,.45).pull('r',t+.31,1,.42)
    p.touch('l',t+.1,t+1.15,'stick').touch('r',t+.33,t+1.3,'stick')
    t+=1.1
    # Open them out wide, fingers and all, and look from one to the other.
    p.squeeze('l',t,.05,.35).pull('l',t+.05,0,.3).squeeze('r',t+.12,.05,.35).pull('r',t+.18,0,.3)
    p.reach('l',t,(-.24,1.06,-.43,16,56,-16),.85)
    p.reach('r',t+.11,(.25,1.05,-.42,-18,54,18),.88)
    p.glance(t+.2,(17,-15,1),.6)
    t+=1.25
    p.glance(t,(-18,-16,-1),.7)
    t+=1.2
    p.glance(t,(0,-17,0),.55)
    p.reach('r',t,(.12,1.03,-.42,10,48,20),.7)
    p.squeeze('r',t+.1,1,.25).pull('r',t+.12,1,.25)
    p.reach('l',t+.16,(-.13,1.02,-.41,-12,48,-20),.72)
    p.squeeze('l',t+.25,1,.25).pull('l',t+.27,1,.25)
    p.touch('r',t+.12,t+1.5,'stick').touch('l',t+.27,t+1.6,'stick')
    t+=1.35
    p.reach('l',t,LAP_L,.95)
    p.reach('r',t+.12,LAP_R,.95)
    p.squeeze('l',t+.2,.2,.4).squeeze('r',t+.3,.2,.4).pull('l',t+.2,0,.3).pull('r',t+.3,0,.3)
    p.glance(t+.1,(10,-7,1),.8)
    perform(q,'mutant',p,1.2)
    q.change(0)


PARTS=dict(robot=robot,mutant=mutant,hello=hello,guns=guns,bow=bow,night=night,drink=drink,road=road,pony=pony)


def quiet(q,seconds=30,most=62):
    """Other projects share this card. Wait for a moment when they leave it alone, or the take stutters."""
    import subprocess
    ask=("$s=(Get-Counter '\\GPU Engine(*engtype_3D)\\Utilization Percentage' -SampleInterval 2 -ErrorAction SilentlyContinue).CounterSamples;"
         "($s|Where-Object {$_.InstanceName -notmatch 'pid_%d_'}|Measure-Object CookedValue -Sum).Sum"%q.pid)
    end=time.monotonic()+seconds
    busy=0.
    while time.monotonic()<end:
        try:
            busy=float(subprocess.run(['powershell','-NoProfile','-Command',ask],capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip().replace(',','.') or 0)
        except (ValueError,subprocess.TimeoutExpired):
            busy=0.
        if busy<=most:
            return True
        time.sleep(3)
    print('Others keep the card busy:',round(busy),'%',flush=True)
    return False


def play(q,*names):
    failed=[]
    for n in names or PARTS:
        for attempt in range(3):
            quiet(q)
            try:
                PARTS[n](q)
                print('PART',n,'done',flush=True)
                break
            except RuntimeError as x:
                print('PART',n,'attempt',attempt+1,str(x)[:200],flush=True)
                q.xr('act stop','input clear')
                # Dropped frames are the computer's doing and worth another go. Anything else is the mod's, and goes in the report.
                if not any(k in str(x) for k in ('cadence','Never settled','final eye')):
                    failed.append(n)
                    break
        else:
            failed.append(n)
    if failed:
        raise RuntimeError(('Parts that did not work',failed))


if __name__=='__main__':
    class Dry:          # Check that a person could do it, without a game.
        session=HERE.parent/'work'
        core=state=staticmethod(dict)
        def __getattr__(self,_):
            return lambda *a,**k:None
    P=dict(P,_shoot=lambda *a,**k:None,_ready=lambda *a:None,_settle=lambda *a:None,_outside=lambda *a:None)
    quiet=lambda *a:True
    globals()['P']=P
    play(Dry(),'hello','night')
