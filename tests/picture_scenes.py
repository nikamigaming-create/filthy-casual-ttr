"""New widescreen scenes for the Filthy Casuals picture. Private simulator only.

Written for this film. Nothing here replays an earlier take. Two cameras:
  eye    the player's own right eye, through the final compositor
  crane  an independent camera in the same world, always labelled CAMERA VIEW
Every take is staged live and checked against game state before it is kept.
"""
import json
import math
import runpy
import time
from contextlib import contextmanager
from pathlib import Path

# TTWVR 1.3.1 fills only the middle 73% of the width it is asked for. Ask for a
# wide eye and record the filled middle: 80 degrees across, open matte 4:3.
LENS='-51 51 40 -40'
FRAME='40 32.18'
GOODSPRINGS='WastelandNV -18 0'


LIGHT='1280 960'  # For checks. Film-size eyes leave a big world too little of the game's 4 GB.
RATE=24


def _ready(q,size='1920 1440'):
    if q.session.resolve()!=q.root.resolve()/'work/private-playtest':
        raise ValueError('Requires the private simulator')
    q.encoder='h264_nvenc'
    q.kbps=28000
    q.silence_ok=True
    q.video_mode='mono'
    q.xr('capture size '+size,'capture lens '+FRAME,'fov eye l '+LENS,'fov eye r '+LENS,'human on')      # Move like a person. Scenes that measure turn it off.
    print('Step ready',flush=True)
    _shut(q)
    print('Step menus shut',flush=True)


def _shut(q):
    """A scene that failed with the Pip-Boy open must not fail the ones after it."""
    for _ in range(40):
        try:q.expr('GetActiveMenuMode')
        except RuntimeError:time.sleep(1)
        else:break
    for _ in range(12):
        menu=q.expr('GetActiveMenuMode')
        if menu==1001:      # A box nobody answered. Say what it was, then answer it.
            print('Message left up',repr(q.expr('GetUIStringAlt "MessageMenu/NOGLOW_BRANCH/MM_MessageText/string"')),flush=True)
            q.xr('input clear');q.pose(f'btn a press {q.held(140)}',delay=1);continue
        if menu==1036:q.go('CloseAllMenus');time.sleep(1);continue
        if menu not in (1002,1003,1023):return
        # The player's own way out. Closing every menu at once with the map up brings the game down.
        q.xr('trigger l .99')
        time.sleep(.3)
        q.xr('trigger l 0')
        time.sleep(1.8)
    raise RuntimeError(('The Pip-Boy will not close',q.expr('GetActiveMenuMode')))


@contextmanager
def _crane(q):
    """The independent camera. Tracked head and hands stay where they are."""
    flag=q.session/'external-eye.flag'
    if flag.exists():raise RuntimeError('Camera already in use')
    try:
        flag.touch()
        yield
    finally:
        for _ in range(40):
            try:
                flag.unlink(missing_ok=True)
                break
            except PermissionError:time.sleep(.05)      # The game is reading it this instant.
        q.xr('spectator off')
        time.sleep(.4)


def _orbit(q,yaw,back,up,seconds,*,at=(0,1.15,0),tilt=0,sway=.35):
    """Circle, dolly and crane together. Pairs run from the first to the last frame."""
    pair=lambda v:v if isinstance(v,(tuple,list)) else (v,v)
    vals=[*at,*pair(yaw),*pair(back),*pair(up),tilt,sway,int(seconds*1000)]
    q.xr('spectator orbit '+' '.join(f'{v:.3f}' if isinstance(v,float) else str(v) for v in vals))


def _film(q,name,seconds,motion,sound):
    """24 frames a second, like the pictures it is dressed as, unless RATE says otherwise."""
    import importlib
    import waste_film
    importlib.reload(waste_film)      # A live session keeps the first copy it loaded.
    waste_film.WORK=q.root/'work/race-showcase'
    waste_film.BIN=waste_film.WORK/'shots'
    waste_film.BIN.mkdir(parents=True,exist_ok=True)
    for old in waste_film.BIN.glob(name+'.*'):old.unlink()      # A failed take must not leave the last one in its place.
    # The recorder checks for a whole number of frames.
    waste_film.shot(q,name,math.ceil(seconds*2)/2,motion,rate=RATE,sound=sound)


def _steady(q,floor=40,limit=28):
    """Scenery streams in after a big camera move. Roll only once it has settled."""
    good=0
    end=time.monotonic()+limit
    while time.monotonic()<end:
        a=q.state()
        time.sleep(.8)
        b=q.state()
        ms=b['uptimeMs']-a['uptimeMs']
        rate=(b['frame']-a['frame'])*1000/ms if ms else 0
        good=good+1 if rate>=floor else 0
        if good==2:return rate
    raise RuntimeError(('Never settled',round(rate)))


def _shoot(q,name,seconds,motion,*,yaw=None,back=3,up=.5,at=(0,1.15,0),tilt=0,sway=.35,sound=True):
    """One take. With `yaw` it is a crane shot, otherwise the player's eye."""
    if yaw is None:
        _steady(q)
        _film(q,name,seconds,motion,sound)
        return
    with _crane(q):
        # Hold on the first frame while the view loads.
        first=lambda v:v[0] if isinstance(v,(tuple,list)) else v
        _orbit(q,first(yaw),first(back),first(up),1,at=at,sway=0,tilt=tilt)
        time.sleep(1)
        _steady(q)
        def go():
            _orbit(q,yaw,back,up,seconds+.4,at=at,tilt=tilt,sway=sway)
            motion()
        _film(q,name,seconds,go,sound)


def _hold(*_):time.sleep(.05)


def _wait(seconds):return lambda:time.sleep(max(0,seconds))


def _clock(q,hour):
    """Hold the light still while filming."""
    q.go('set TimeScale to 1')
    if abs((hour-q.expr('GetCurrentTime')+12)%24-12)>.05:q.go(f'set GameHour to {hour}')
    time.sleep(.6)


def _settle(q,hour,*,weapon=False,scale=1):
    """Reset between takes. The game died at 00877C6D three times in a burst of these
    commands, so send only what is needed and leave a trace of each one."""
    def one(line):
        print('Reset',line,flush=True)
        q.go(line)
        time.sleep(.35)
    if q.expr('GetActiveMenuMode'):one('CloseAllMenus')
    if not q.expr('player.AuxVarGetFlt "*_FCFilmGhost"'):
        one('player.SetGhost 1')
        q.go('PlayerRef.AuxVarSetFlt "*_FCFilmGhost" 1')
    if not weapon and q.expr('player.IsWeaponOut'):
        one('player.SetWeaponOut 0')
        time.sleep(.8)
    _clock(q,hour)
    one(f'set timescale to {scale}')
    q.neutral()
    time.sleep(1)
    q.dismiss()


def _outside(q,hour):
    """Walk out into Goodsprings at the right time of day. Set the clock indoors."""
    if q.expr('player.IsInInterior'):
        print('Step leaving the house',flush=True)
        _clock(q,hour)
        time.sleep(1)
        q.go('player.MoveTo 0010636F -74 -913 58')
        time.sleep(7)
        q.dismiss()
        print('Step outside',flush=True)


def _open_ground(q):
    """The level road in Goodsprings, clear of walls, with nothing left in the hands."""
    if q.core().get('nativeGrabRef'):
        q.pose('grip r 1',delay=.35)
        q.pose('grip r 0',delay=.8)
        print('Hands empty',not q.core().get('nativeGrabRef'),flush=True)
    q.go('player.MoveTo 0010636F -74 -913 58')
    time.sleep(3)
    q.dismiss()


def where(q):
    """Print the current stage so a shot can be framed from real coordinates."""
    data=q.read('player.GetPos X','player.GetPos Y','player.GetPos Z','player.GetAngle Z',
                'player.GetInWorldspace WastelandNV','player.IsInInterior','GetCurrentTime')
    print('Stage',data,flush=True)


def go_to(q,x,y,z,angle):
    q.go(f'player.SetPosEx {x} {y} {z}')
    time.sleep(1.5)
    q.go(f'player.SetAngle Z {angle}')
    time.sleep(1.2)
    where(q)


# ---- Reel one: wake up ---------------------------------------------------

def dawn(q):
    """Night burns off over Goodsprings in one crane move. The clock really runs."""
    _ready(q)
    # `cow` straight to Goodsprings crashed the game twice at 00877C6D. Use a marker.
    if q.expr('player.IsInInterior'):
        q.go('player.MoveTo 0010636F -74 -913 58')
        time.sleep(7)
    _settle(q,5.6)
    q.go('player.SetAngle Z 60')
    time.sleep(1)
    where(q)
    def sunrise():
        q.go('set timescale to 700')
        time.sleep(9.6)
        q.go('set timescale to 1')
    try:_shoot(q,'dawn',10,sunrise,yaw=(58,20),back=(24,13),up=(11,3),tilt=9,sway=.15)
    finally:q.go('set timescale to 1')


BODIES=(('human',0),('ghoul',4),('mutant',2),('robot',3))


def faces(q,only=''):
    """The same half-turn around the player, four times. The cut changes the body."""
    _ready(q)
    _outside(q,17.4)
    for n,(name,i) in enumerate(BODIES):
        if only and name!=only:continue
        q.change(i)
        _settle(q,17.4)
        q.verify(i)
        q.xr('head pose 0 1.14 0 0 0 0','hand l grip pose -.30 .82 -.20 0 26 -8','hand r grip pose .30 .82 -.20 0 26 8')
        time.sleep(.8)
        big=i==2
        def flex():
            q.xr('hand r to grip .26 1.30 -.42 -10 88 18 1100','hand l to grip -.27 1.02 -.40 12 60 -20 1300',
                 'head to 0 1.16 0 -8 4 0 1500')
            time.sleep(1.5)
            q.xr('grip r 1','trigger r 1','hand r to grip .20 1.42 -.36 -8 104 10 800')
            time.sleep(1.2)
            q.xr('head to 0 1.15 0 10 -2 0 900')
            time.sleep(1.1)
        try:
            _shoot(q,'body-'+name,4,flex,yaw=(200,152),back=(2.5,1.75) if big else (2.1,1.35),
                   up=(-.35,.12),at=(0,1.3 if big else 1.12,0),sway=.25)
        finally:q.xr('grip r 0','trigger r 0')


def fingers(q):
    """Count three, two, one, then point the finger gun at the sunrise."""
    _ready(q)
    _settle(q,6.9)
    q.go('player.SetAngle Z 88')
    q.xr('head pose 0 1.15 0 0 -8 0','hand r grip pose .20 .70 -.26 0 30 0','hand l grip pose -.24 .66 -.24 0 30 0')
    time.sleep(1.2)
    def play():
        q.xr('hand r to grip .10 1.10 -.44 -8 82 6 900','hand l to grip -.16 1.06 -.42 10 80 -8 1000',
             'head to 0 1.15 -.02 1 -4 0 1100')
        time.sleep(1.1)
        for side,x in (('l',-.16),('r',.10)):
            for v in (.2,.45,.7,1):
                q.xr(f'grip {side} {v}')
                time.sleep(.07)
            time.sleep(.3)
        for side in 'lr':
            q.xr(f'trigger {side} 1',f'touch {side} index on')
        time.sleep(.6)
        q.xr('trigger r 0','touch r index off','hand r to grip .06 1.10 -.52 2 6 -4 520',
             'hand l to grip -.34 .82 -.26 0 30 -10 700')
        time.sleep(.9)
        for _ in range(2):
            q.xr('hand r to grip .06 1.17 -.46 2 34 -4 90')
            time.sleep(.13)
            q.xr('hand r to grip .06 1.10 -.52 2 6 -4 300')
            time.sleep(.55)
    try:_shoot(q,'fingers',7,play)
    finally:q.xr('grip l 0','grip r 0','trigger l 0','trigger r 0')


def lamp(q):
    """Midnight in the graveyard. The beam leads and the camera follows it."""
    _ready(q)
    _outside(q,.4)
    _settle(q,.4)
    def sweep(outside):
        def move():
            time.sleep(.5)
            q.go('TogglePipBoyLight 1')
            for a,p,ms in ((-34,44,1500),(18,50,1900),(42,40,1500),(0,47,1500)):
                r=math.radians(a)
                q.xr(f'hand l to grip {-.2-.12*math.sin(r):.3f} 1.06 {-.42:.3f} {a} {p} -7 {ms}')
                if not outside:q.xr(f'head to 0 1.15 -.01 {a*.6:.1f} {(p-48)*.5-5:.1f} {a*.04:.2f} {ms+80}')
                time.sleep(ms/1000+.05)
        return move
    q.xr('hand l grip pose -.2 1.04 -.4 0 44 -7','head pose 0 1.15 0 0 -8 0')
    try:
        _shoot(q,'lamp-eye',8,sweep(False))
        q.go('TogglePipBoyLight 0')
        _shoot(q,'lamp-crane',8,sweep(True),yaw=(152,210),back=(5.2,3.2),up=(.3,1.5),sway=.4)
    finally:q.go('TogglePipBoyLight 0')


# ---- Reel two: gear up ---------------------------------------------------

def _wheel(q,hold,tap):
    q.xr(f'thumbrest {hold} on')
    time.sleep(.19)
    for v,s in (('on',.09),('off',.1),('on',.16)):
        q.xr(f'thumbrest {tap} {v}')
        time.sleep(s)
    q.xr('thumbrest l off','thumbrest r off')
    time.sleep(.45)
    if not q.core().get('previews'):raise RuntimeError('Wheel stayed shut')


def showdown(q):
    """Open the wheel as they charge, draw, and drop to slow motion on the first shot."""
    _ready(q)
    _outside(q,16.9)
    _settle(q,16.9)
    q.go('player.SetGhost 0','player.SetAV Health 900')
    q.pistol()
    q.go('player.SetCurrentAmmoRounds 12')
    q.pose('hand r grip pose .25 .865 -.285 1 29 6','head pose 0 1.16 0 0 -6 0')
    try:
        enemy=q.enemy('00167EF1',620,20)
        before=q.target('GetAV Health')
        def fight():
            q.pose('hand r to grip .065 1.03 -.50 2 56 0 620','hand l to grip -.095 .96 -.40 -34 29 -51 700',delay=.7)
            for k in range(5):
                if k==1:q.go('sgtm .35')
                q.pose('trigger r pull 150',delay=.62)
            q.go('sgtm 1')
            q.xr('hand r to grip .16 1.12 -.34 9 88 8 700','head to .01 1.15 0 0 -6 0 900')
        _shoot(q,'showdown',8,fight)
        after=q.target('GetAV Health')
        print('Showdown',enemy,before,after,flush=True)
        if after>=before:raise RuntimeError('Nobody was hit')
    finally:
        q.go('sgtm 1','player.SetGhost 1')
        q.cleanup_enemy()


# ---- Reel three: blow off steam ------------------------------------------

def sunny_break(q):
    """Sunny breaks. The camera starts in the player's seat of the action, low on the felt."""
    _ready(q)
    q.xr('human off')      # A cue tip is placed to the millimetre.
    if not q.expr('player.IsInInterior'):
        q.go('player.MoveTo 00107D7B 187 0 -24')
        time.sleep(4)
    q.xr('head pose 0 1.18 0 17 -11 0','hand l grip pose -.27 .66 -.22 -8 57 -4','hand r grip pose .26 .68 -.24 10 48 7')
    q.go('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 6')
    for _ in range(160):
        if q.state('pool-match-state.json').get('actorStarted'):break
        time.sleep(.12)
    else:raise RuntimeError('Sunny never took the cue')
    def watch():
        q.xr('head to .05 1.02 -.12 8 -9 -2 3200','hand r to grip .22 .70 -.29 5 49 2 2700')
        time.sleep(3.3)
        q.xr('head to .06 1.14 -.08 -34 -17 1 1500')
        time.sleep(3.6)
        q.xr('head to .012 1.18 -.03 5 -13 -1 2600')
    _shoot(q,'sunny-break',11,watch)
    print('Break',str(q.state('pool-match-state.json'))[:240],flush=True)


# ---- Reel four: saddle up ------------------------------------------------

MOUNTS={'nightstalker':'0017283C','scorpion':'00167EA6','brahmin':'00167EF3','bighorner':'VCrFarmBigHorner'}
LEASE='player.AuxVarGetRef "_FC_CreatureRide" 0'
BEAST='(player.AuxVarGetRef "*_FCFilmBeast").'


def _beast(q,base,distance=58):
    """Put one animal in front of the player, facing the same way, and hold it there."""
    q.check(LEASE,'00000000')
    yaw=q.expr('player.GetAngle Z')
    ref=q.expr(f'player.PlaceAtMe {base} 1 120 0')
    if not isinstance(ref,str) or not ref.startswith('FF'):raise RuntimeError(('Spawn',base,ref))
    r=math.radians(yaw)
    q.go(f'player.AuxVarSetRef "*_FCFilmBeast" {ref}',ref+'.SetRestrained 1',
         f'{ref}.MoveTo player {math.sin(r)*distance:.1f} {math.cos(r)*distance:.1f} 4')
    time.sleep(1.4)
    q.go(f'{ref}.SetAngle Z {yaw}')
    q.pose('head pose 0 1.14 0 0 0 0',delay=.7)
    return ref


def _reach(q,ms=760):
    s=q.state('bighorner-state.json')
    x,y,z=s['back']
    yaw=math.degrees(math.atan2(-x,-z))
    near=1-.35/max(.36,math.hypot(x,z))
    hands,sim=q.core()['nativeGripTracking'],q.state()
    moves=[]
    for i,side in enumerate('lr'):
        p=sim['hand'+side.upper()]['pos']
        aim=[x*near+(.2 if i else -.2),y-.1,z*near]
        to=[a+b-d for a,b,d in zip(p,aim,hands[i])]
        moves.append(f'hand {side} to grip '+' '.join(f'{v:.4f}' for v in to)+f' {yaw:.2f} 66 {9 if i else -9} {ms}')
    q.pose(*moves,delay=ms/1000+.14)


def _climb(q,ref,held=False):
    _reach(q)
    if not held:q.go(ref+'.SetRestrained 0')      # A hostile one walks off at once, so keep it held.
    hold=q.held(420)/1000
    try:q.pose('grip l 1','grip r 1',delay=hold)
    finally:q.xr('grip l 0','grip r 0')
    if q.expr(LEASE)!=ref:
        raise RuntimeError(('No grip',ref,q.state('bighorner-state.json'),q.state('deathclaw-eligibility.json')))
    q.pose('head to 0 1.14 0 0 -14 0 800','hand l to grip -.19 .76 -.30 5 30 -14 760',
           'hand r to grip .19 .76 -.30 -5 30 14 760',delay=.95)


def _step_off(q):
    q.xr('stick l 0 0','stick r 0 0','grip l 0','grip r 0')
    if q.expr(LEASE)!='00000000':
        q.pose(f'btn b press {q.held(200)}',delay=1.4)
    ref=q.expr('player.AuxVarGetRef "*_FCFilmBeast"')
    if isinstance(ref,str) and ref.startswith('FF'):
        q.go(ref+'.Disable','PlayerRef.AuxVarErase "*_FCFilmBeast"')
    q.check(LEASE,'00000000')


def _ride_out(q,name,seconds,push=.8,**view):
    start=q.state('bighorner-state.json')['position']
    def go():
        q.xr(f'stick l 0 {push}','head to .01 1.17 -.02 -9 -5 0 1800')
        time.sleep(seconds*.45)
        q.xr('stick r .22 0','head to -.01 1.13 -.02 11 -7 0 1700')
        time.sleep(seconds*.3)
        q.xr('stick r 0 0','head to 0 1.16 -.02 0 -4 0 1300')
        time.sleep(seconds*.2)
    try:_shoot(q,name,seconds,go,**view)
    finally:q.xr('stick l 0 0','stick r 0 0')
    moved=math.dist(start,q.state('bighorner-state.json')['position'])
    if moved<90:raise RuntimeError((name,'never left',moved))
    print('Rode',name,round(moved),flush=True)


def saddle(q,kind='nightstalker'):
    """One animal, one crane move that starts at its feet. Cut four of these together."""
    _ready(q)
    _settle(q,17.7)
    ref=_beast(q,MOUNTS[kind])
    try:
        _climb(q,ref)
        _ride_out(q,'ride-'+kind,5,yaw=(205,140),back=(4.6,3.4),up=(-.55,.7),at=(0,.8,0),sway=.3)
    finally:_step_off(q)


def deathclaw(q,base='0001CF7C'):
    """Creep up from behind, grab on, hang on. The eye never cuts away."""
    _ready(q)
    _settle(q,18.3)
    q.go('tdetect','tcai')
    try:
        ref=_beast(q,base,distance=66)
        q.pose('stick r 0 -1',delay=q.held(240)/1000)
        q.pose('stick r 0 0',delay=.8)
        q.check('player.IsSneaking',1)
        def leap():
            q.xr('head to 0 1.08 -.02 3 6 0 1100')
            time.sleep(1.2)
            _reach(q,1100)
            q.go(ref+'.SetRestrained 0')
            q.xr('grip l 1','grip r 1')
            time.sleep(1)
            q.xr('head to .03 1.16 .03 -7 14 -4 420')
            time.sleep(.5)
            for x,yaw,roll in ((-.04,9,5),(.05,-11,-6),(-.03,6,4),(0,0,0)):
                q.xr(f'head to {x} 1.14 0 {yaw} -4 {roll} 480')
                time.sleep(.52)
        _shoot(q,'deathclaw-grab',9,leap)
        if q.expr(LEASE)!=ref:
            raise RuntimeError(('No grip',ref,q.state('bighorner-state.json'),q.state('deathclaw-eligibility.json')))
        print('Deathclaw',q.state('bighorner-state.json'),flush=True)
    except BaseException:
        q.xr('grip l 0','grip r 0')
        _step_off(q)
        raise
    finally:q.go('tcai','tdetect')


# ---- Reel five: the road -------------------------------------------------

CARS={'jeep':'008966','roadster':'00E6BC','chase':'00C8AC','deathcar':'007B0B'}


def drive(q,kind='roadster',*,course='open'):
    """Hands on the real rim from the driver's seat, then a chase camera falls back to the hills."""
    if course not in ('open','lake'):raise ValueError(course)
    _ready(q)
    _outside(q,17.9)
    _settle(q,17.9)
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 220 0')
    if not isinstance(car,str) or not car.startswith('FF'):raise RuntimeError(car)
    time.sleep(1.5)
    if course=='lake':q.go(car+'.SetAngle Z 91')
    q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
    for _ in range(40):
        time.sleep(.5)
        if q.state('ground-radio.json'):break
    else:raise RuntimeError('Never took the seat')
    d=q.state('vehicle-state.json')
    if d.get('car')!=int(car,16):raise RuntimeError('Wrong car')
    q.pose('head to 0 1.17 .03 0 -19 0 1150',delay=1.32)
    time.sleep(6) # the seat prompt leaves by itself
    def rim(turn,ms):
        a=math.radians(turn)
        out=[]
        for side,sign in zip('lr',(-1,1)):
            p=[h+sign*(math.cos(a)*(e-h)+math.sin(a)*(u-h)) for h,e,u in zip(d['center'],d['right'],d['up'])]
            out.append(f'hand {side} to grip {p[0]:.4f} {p[1]-.2:.4f} {p[2]:.4f} 0 0 0 {ms}')
        q.xr(*out)
    def road():return q.state('road-motion.json')
    def pull_away():
        rim(0,900)
        time.sleep(1.05)
        q.xr('grip l 1','grip r 1')
        time.sleep(.5)
        q.xr('trigger r .262' if course=='lake' else 'trigger r .7','head to 0 1.18 .02 -7 -14 0 1400')
        time.sleep(1.8)
        rim(12 if course=='lake' else 9,700)
        q.xr('head to 0 1.17 .02 6 -16 0 1200')
        time.sleep(1.3)
        rim(0,600)
        time.sleep(1.2)
    try:
        a=road()
        _shoot(q,'drive-'+kind,7,pull_away)
        if q.state('vehicle-state.json').get('grabbed')!=[1,1]:raise RuntimeError('Hands left the wheel')
        def onward():
            q.xr('trigger r .207' if course=='lake' else 'trigger r .8')
            time.sleep(2.4)
            rim(-12 if course=='lake' else -7,700)
            time.sleep(1.2)
            rim(0,700)
            time.sleep(2)
        _shoot(q,'chase-'+kind,7,onward,yaw=(-150,-20),back=(5.2,8.5),up=(-.3,2.2),at=(0,.8,0),sway=.4)
        b=road()
        moved=math.hypot(a['x']-b['x'],a['y']-b['y'])
        if moved<700:raise RuntimeError(('Hardly moved',moved))
        print('Drove',kind,round(moved),flush=True)
    finally:
        q.xr('trigger r 0','trigger l 1')
        time.sleep(1.6)
        q.xr('trigger l 0','grip l 0','grip r 0')
        q.pose(f'btn b press {q.held(340)}',delay=3.2)


# ---- Reel six: take the sky ----------------------------------------------

def flight(q):
    """Lift off with both hands on the controls, then see the whole machine against the sunset."""
    _ready(q)
    _settle(q,18.4)
    for step in (2,0,1):
        print('Aircraft',step,q.expr(f'Call (CompileScript "FCVertibirdTest.txt") {step}'),flush=True)
        time.sleep(2)
    q.pose(f'btn a press {q.held(180)}',delay=12)
    sockets=q.state('flight-control.json').get('sockets',[])
    if len(sockets)!=2:raise RuntimeError('No flight controls')
    def reach(ms):
        q.xr(*(f'hand {s} to grip {x} {y-.20} {z} 0 10 0 {ms}' for s,(x,y,z) in zip('lr',sockets)))
    start=q.state('flight-state.json')
    def lift():
        reach(900)
        time.sleep(1.1)
        q.xr('grip l 1','grip r 1')
        time.sleep(.5)
        q.xr('stick l 0 .7','head to .01 1.15 -.02 -14 -3 0 2300')
        time.sleep(2.6)
        q.xr('stick r 0 .6','stick l 0 .3','head to -.01 1.13 -.03 10 -12 0 2600')
        time.sleep(3)
        q.xr('stick l 0 0','head to 0 1.15 -.02 0 -4 0 1600')
        time.sleep(1.5)
    def cruise():
        q.xr('stick r .15 .8','stick l 0 .1')
        time.sleep(4.2)
    try:
        _shoot(q,'lift-off',10,lift)
        if q.state('flight-control.json').get('gripped')!=[1,1]:raise RuntimeError('Lost the controls')
        _shoot(q,'vertibird',5,cruise,yaw=(215,150),back=(16,24),up=(-3,3),at=(0,1,0),sway=.3)
        _shoot(q,'vertibird-low',4,cruise,yaw=(150,196),back=(20,14),up=(-7,-4),at=(0,1,0),sway=.5)
        now=q.state('flight-state.json')
        moved=math.dist([start[k] for k in 'xyz'],[now[k] for k in 'xyz'])
        if moved<500:raise RuntimeError(('Never flew',moved))
        print('Flew',round(moved),flush=True)
    finally:
        q.xr('stick l 0 0','stick r 0 0','grip l 0','grip r 0')
        q.pose(f'btn b press {q.held(350)}',delay=15)


# ---- Friends you can ride ------------------------------------------------

def _tools(q,name):
    import runpy
    return runpy.run_path(str(q.root/f'tests/{name}.py'))


def buttercup(q):
    """Giddyup: she lands, unfolds and trots off. Staging is shared, both shots are new."""
    _ready(q)
    pony=_tools(q,'buttercup_ride')
    pony['stage'](q)
    _clock(q,17.6)
    _shoot(q,'buttercup-call',7,lambda:pony['deploy'](q))
    pony['approach'](q)
    pony['mount'](q)
    try:_ride_out(q,'buttercup-ride',6,.6,yaw=(40,165),back=(5,3.2),up=(1.6,.1),at=(0,.8,0),sway=.3)
    finally:
        q.pose(f'btn b press {q.held(190)}',delay=1.4)
        q.check(LEASE,'00000000')


def fawkes(q):
    """Up on the big man's shoulders. The camera climbs from his boots to the rider."""
    _ready(q)
    friend=_tools(q,'fawkes_ride')
    friend['prepare'](q,True)
    _clock(q,17.5)
    friend['mount'](q,release_fixture=True)
    q.go('tcai','tdetect')
    try:_ride_out(q,'fawkes-ride',7,.6,yaw=(215,150),back=(5.4,3.8),up=(-1.3,.5),at=(0,.6,0),sway=.3)
    finally:
        q.pose(f'btn b press {q.held(210)}',delay=1.4)
        q.check(LEASE,'00000000')


# ---- The range behind the saloon -----------------------------------------

def _range(q):
    """The archery helpers, driven by this session's own live state."""
    case=_tools(q,'archery_cases')
    def own(k):
        ref=q.expr(f'GetFormFromMod "FCArchery.esp" "{int(k):06X}"')
        if not isinstance(ref,str) or not int(ref,16):raise RuntimeError(('Archery form',k))
        return ref
    def equip(index):
        item=own(0x800+int(index))
        if not q.expr('player.GetItemCount '+item):q.go('player.AddItem '+item+' 1 1')
        q.go('player.SetWeaponOut 0')
        time.sleep(.45)
        q.go('player.EquipItem '+item+' 0 1')
        time.sleep(.45)
        q.go('player.SetWeaponOut 1')
        time.sleep(1.5)
    def visit():
        q.go('player.MoveTo '+own(0x840))
        time.sleep(3.4)
        q.go('player.SetAngle Z 0')
        time.sleep(1)
    return case['Session'](q.root,q.session,q.pid,q.ttr,q.xr,lambda:q.state('archery.json'),q.state,q.expr,q.core,q.take,q.await_play,own,equip,visit)


def bow(q):
    """Reach over the shoulder, nock, draw, and let the last arrow go in slow motion."""
    _ready(q)
    _outside(q,17.6)
    _settle(q,17.6)
    a=_range(q)
    a.visit()
    a.carry(0)
    q.pose('head pose 0 1.14 0 -8 -22 -4','hand l grip pose -.195 .85 -.49 12 31 -14','hand r grip pose .345 .78 -.275 4 39 1','grip r 0',delay=.8)
    shot=[]
    def loose():
        q.xr('head to .016 1.12 -.025 -24 -44 -7 760','hand l to grip .01 1 -.62 0 40 0 900','hand r to grip .32 .54 -.05 0 43 0 640')
        time.sleep(.75)
        q.xr('grip r 1')
        a.wait(lambda d:d['state']=='arrow','quiver',2)
        q.xr('hand r to grip -.025 1.03 -.29 0 40 0 800','head to 0 1.14 0 1 -12 0 900')
        a.wait(lambda d:d['state']=='drawing','nock',3)
        time.sleep(.2)
        q.xr('hand r to grip -.051 1.0325 .05 0 40 0 1200','head to 0 1.14 -.008 0 -6 0 1200')
        a.wait(lambda d:d['charge']>.5,'draw',3)
        time.sleep(.5)
        q.go('sgtm .3')
        before=a.doc()['released']
        q.xr('grip r 0')
        a.wait(lambda d:d['released']==before+1,'arrow',3)
        time.sleep(1.5)
        q.go('sgtm 1')
        shot.append(a.doc())
        q.xr('hand l to grip -.248 .77 -.445 -14 25 -33 1000','hand r to grip .264 .83 -.185 5 26 8 900','head to -.02 1.13 -.04 -5 -8 -1 1000')
    try:_shoot(q,'bow',9,loose)
    finally:
        q.go('sgtm 1')
        q.xr('grip r 0')
    print('Arrow',shot,flush=True)


def archer(q,shots='3',seed='1',views='eye,side'):
    """Shoot like somebody who shoots: one unbroken performance, arrow after arrow, nothing staged between them."""
    human=_tools(q,'human');_ready(q);_outside(q,17.2);_settle(q,17.2);a=_range(q);a.visit();a.carry(0)
    person,marks,tail=human['archer'](int(shots),int(seed));print('ARCHER',person.check(tail),flush=True);long=person.end+tail
    q.pose('head pose 0 1.14 0 0 -4 0','hand l grip pose -.05 1.0 -.6 0 40 0','hand r grip pose .27 .8 -.24 0 40 0',delay=1)
    f=a.doc()['forward'];facing=-math.degrees(math.atan2(-f[0],f[1]));print('Turning to the targets',round(facing),flush=True)      # The targets are north.
    play=person.write(q.session/'act.txt',tail,facing)
    def go(log):
        def run():
            before=a.doc();q.xr(play);t0=time.monotonic();n=0;said=set()
            while time.monotonic()-t0<long:
                d=a.doc();t=time.monotonic()-t0
                if d:
                    if d['state'] not in said or d['released']!=before['released']+n:said.add(d['state']);log.append((round(t,2),d['state'],round(d['charge'],2),d['released']-before['released'],d['last'],d.get('resetBy') if d['state']=='neutral' else ''));n=d['released']-before['released']
                    if d['state']=='ready' and n:said={'ready'}
                time.sleep(.03)
            end=a.doc();print('ARROWS',end['released']-before['released'],'of',len(marks),'last',end['last'],'dropped',end.get('resets',0)-before.get('resets',0),end.get('resetBy'),flush=True)
        return run
    ahead=lambda y:(-.2*math.sin(math.radians(facing)),y,-.2*math.cos(math.radians(facing)))
    for view in views.split(','):
        q.pose('input clear',f'head pose 0 1.14 0 {2+facing:.1f} -10 0',*('hand %s grip pose %.3f %.3f %.3f %.1f %.1f %.1f'%(k,x*math.cos(math.radians(facing))+z*math.sin(math.radians(facing)),y,z*math.cos(math.radians(facing))-x*math.sin(math.radians(facing)),w+facing,u,v) for k,(x,y,z,w,u,v) in (('l',human['REST_L']),('r',human['REST_R']))),'grip r 0',delay=1)
        log=[];cam=dict(eye={},side=dict(yaw=(62+facing,48+facing),back=(2.5,2.2),up=(.25,.15),at=ahead(.95)),front=dict(yaw=(150+facing,163+facing),back=(2.4,2.1),up=(.2,.1),at=ahead(1.0)))[view]
        try:_shoot(q,'archer-'+view,math.ceil(long),go(log),**cam)
        finally:
            q.xr('act stop','grip r 0');print('SHOTS',view,log,flush=True)


def crossbow(q,w=2):
    """The heavy one. Haul the string back by hand, drop the bolt in, fire."""
    _ready(q)
    _outside(q,17.6)
    _settle(q,17.6)
    a=_range(q)
    a.visit()
    a.carry(int(w))
    q.pose('head pose 0 1.14 0 0 -19 -3','hand l grip pose -.27 .78 -.4 0 40 0','hand r grip pose .135 .786 -.307 -21 28 18',delay=.8)
    def fire():
        q.pose('hand r to grip .02 .87 -.13 0 40 0 760','hand l to grip .015 .945 -.61 0 40 0 760','head to 0 1.14 0 1 -25 0 820',delay=.85)
        a.step('pulling','grip l 1')
        a.step('latched','hand l to grip .015 .935 -.074 0 40 0 800',delay=.85)
        q.pose('grip l 0','hand l to grip -.265 .56 -.09 0 40 0 760','head to -.01 1.12 0 18 -38 3 800',delay=.85)
        a.step('bolt','grip l 1')
        q.pose('hand l to grip -.205 .83 -.312 0 34 -12 430','head to 0 1.14 0 0 -22 0 800',delay=.46)
        a.step('loaded','hand l to grip .015 .94 -.242 0 40 0 520',delay=.6)
        q.pose('grip l 0','hand l to grip -.265 .69 -.328 0 40 -8 440','hand r to grip .05 .843 -.27 .5 40.4 0 900','head to .02 1.13 -.03 -.6 -5 0 900',delay=1.05)
        print('Bolt',a.fire(),flush=True)
    try:_shoot(q,'crossbow',9,fire)
    finally:q.xr('grip l 0','trigger r 0')


# ---- Gear ----------------------------------------------------------------

def patch_up(q):
    """A robot fixes itself: one fusion cell, pressed into its own forearm."""
    _ready(q)
    _outside(q,17.4)
    _open_ground(q)
    fix=_tools(q,'robot_repair')
    q.change(3)
    _settle(q,17.4)
    q.neutral()
    n=int(q.expr('player.GetItemCount 20772'))
    if n!=1:q.go('player.'+('AddItem' if n<1 else 'RemoveItem')+f' 20772 {abs(1-n)} 1')
    q.go('player.RestoreAV Health 250','player.DamageAV Health 60')
    time.sleep(.6)
    before=q.expr('player.GetAV Health')
    kicks=fix['confirm'](q,repairCount=1,repairHeld=False)['repairKicks']
    def mend():
        q.pose('head to 0 1.14 0 -13 -40 -3 900','hand r to grip .15 .948 -.061 31 24 -7 760',delay=.8)
        q.pose('hand r to grip .045 1.01 .04 35 20 -9 460',delay=.6)
        q.pose('grip r 1',delay=.3)
        q.pose('head to 0 1.14 0 1 -21 -2 805','hand l to grip -.144 .997 -.415 -47 9 -73 810','hand r to grip .063 .961 -.238 35 23 -12 784',delay=1.7)
        q.pose('head to 0 1.14 0 14 -24 0 830','hand l to grip -.068 1.087 -.408 -58 15 -61 825','hand r to grip -.042 .951 -.25 39 12 -40 923',delay=1.9)
        q.pose('grip r 0','head to 0 1.14 0 3 -10 0 900','hand l to grip -.24 .76 -.24 -22 26 -42 880','hand r to grip .24 .72 -.254 21 35 12 830',delay=.9)
    try:_shoot(q,'patch-up',8,mend)
    finally:q.xr('grip r 0')
    fix['confirm'](q,repairCount=0,repairKicks=kicks+1)
    if q.expr('player.GetAV Health')<=before:raise RuntimeError('Nothing was repaired')


def cheers(q,drink='000151A1'):
    """Lift a bottle to your lips and drink it."""
    _ready(q)
    _settle(q,17.6)
    q.go('player.AddItem '+drink+' 1 1')
    q.neutral()
    q.command('sc_aid')
    time.sleep(.4)
    q.command('sc_pick '+drink)
    time.sleep(1.3)
    d=q.core()
    if d.get('nativeGrabHand')!=1 or not d.get('heldFood'):raise RuntimeError(('No bottle',d.get('nativeGrabHand'),d.get('heldFood')))
    count=q.expr('player.GetItemCount '+drink)
    q.pose('hand r to grip .30 .80 -.52 0 10 0 700','head to 0 1.14 0 6 -16 0 700',delay=.95)
    def sip():
        q.pose('hand r to grip .16 .98 -.50 -8 12 0 900','head to 0 1.14 0 4 -9 0 900',delay=1.1)
        for _ in range(3):
            d,s=q.core(),q.state()
            if d.get('heldFood') is False:break
            p=[h+m-o for h,m,o in zip(s['handR']['pos'],d['mouthTracking'],d['heldTracking'])]
            q.pose('hand r to grip '+' '.join(f'{v:.4f}' for v in p)+' 0 20 0 700','head to 0 1.15 0 0 6 0 800',delay=1.45)
        q.pose('hand r to grip .20 .94 -.46 -10 14 0 900','head to 0 1.14 0 6 -12 0 900',delay=1)
    _shoot(q,'cheers',8,sip)
    d=q.core()
    if d.get('heldFood') is not False and not d.get('emptyBottleRef'):raise RuntimeError('Never drank it')
    print('Drank',drink,'bag',count,q.expr('player.GetItemCount '+drink),flush=True)
    q.neutral()


def wheels(q):
    """Two taps of a thumb. Everything you carry floats up around your hand."""
    _ready(q)
    _settle(q,17.6)
    q.pose('head pose 0 1.14 0 0 -9 0','hand l grip pose -.30 .78 -.30 0 20 -8','hand r grip pose .28 .80 -.32 0 20 8',delay=.8)
    def browse():
        for hold,tap in (('l','r'),('r','l')):
            _wheel(q,hold,tap)
            q.xr('head to .02 1.13 -.03 4 -12 0 900')
            for k,p in enumerate(q.core()['previews'][:3]):
                x,y,z=p['tracking']
                q.xr(f'hand r to grip {x:.3f} {y:.3f} {z+.16:.3f} -8 10 2 420')
                time.sleep(.55)
            q.pose('hand r to grip .28 .80 -.32 0 20 8 400',f'btn b press {180}',delay=.7)
    _shoot(q,'wheels',8,browse)
    q.neutral()


def easy_pete(q):
    """Easy Pete in his chair on the porch, from the seat beside him."""
    _ready(q)
    _settle(q,17.3)
    q.go('player.MoveTo 0010634A 83 -3 0')
    time.sleep(4)
    q.go('EasyPeteRef.EvaluatePackage')
    for n in range(130):
        if q.expr('EasyPeteRef.GetSitting')==3:break
        if n%30==29:print('Waiting for Pete',q.expr('EasyPeteRef.GetSitting'),round(q.expr('player.GetDistance EasyPeteRef')),q.expr('EasyPeteRef.GetDisabled'),q.expr('EasyPeteRef.IsInCombat'),flush=True)
        time.sleep(.55)
    else:raise RuntimeError('Pete is not in his chair')
    # Stand in front of him and a little to one side, then turn the body, not only the head, to face him.
    turn=math.radians(q.expr('EasyPeteRef.GetAngle Z'))
    dx=math.sin(turn)*88+math.cos(turn)*34;dy=math.cos(turn)*88-math.sin(turn)*34
    q.go(f'player.MoveTo EasyPeteRef {dx:.1f} {dy:.1f} 0')
    time.sleep(2.5)
    if not q.expr('ModelHasBlock EasyPeteRef "FCEP_Head"'):raise RuntimeError('Pete is not the robot')
    face=math.degrees(math.atan2(*(q.expr('EasyPeteRef.GetPos '+i)-q.expr('player.GetPos '+i) for i in 'XY')))%360
    # The script turn does not take here. Turn round in the room instead, as a player would.
    left=(q.expr('player.GetAngle Z')-face+540)%360-180
    print('Pete',round(math.degrees(turn)),'is',round(left),'to the left, distance',round(q.expr('player.GetDistance EasyPeteRef')),flush=True)
    r=math.radians(left)
    spot=lambda x,z:(x*math.cos(r)+z*math.sin(r),z*math.cos(r)-x*math.sin(r))
    def hand(side,x,y,z,pitch):
        a,b=spot(x,z)
        return f'hand {side} grip pose {a:.3f} {y} {b:.3f} {left:.1f} {pitch} 0'
    q.pose(f'head pose 0 1.16 0 {left+9:.1f} -9 0',hand('r',.23,.62,-.17,-22),hand('l',-.22,.61,-.2,-24),delay=2)
    q.dismiss()
    time.sleep(.8)
    def meet():
        for x,y,z,yaw,pitch,ms in ((.02,1.13,-.12,-3,-14,3000),(-.05,1.11,-.17,3,-12,2700)):
            a,b=spot(x,z)
            q.xr(f'head to {a:.3f} {y} {b:.3f} {left+yaw:.1f} {pitch} 0 {ms}')
            time.sleep(ms/1000+.05)
    try:_shoot(q,'easy-pete',6,meet)
    finally:q.xr('stick l 0 0')


# ---- Checks, not for the film --------------------------------------------

def trip(q,kind='plain'):
    """Capital Wasteland and home again: alone, with Fawkes hired, or after riding him."""
    _ready(q)
    if q.expr('player.GetRace')!='00000019':q.change(0)
    print('Trip out',kind,flush=True)
    if kind=='plain':
        q.go('player.MoveTo 06027FB9 5934 -1707 12')
        time.sleep(7)
    else:
        friend=_tools(q,'fawkes_ride')
        with _sun(q,17.2):
            friend['prepare'](q,True)
            if kind=='ride':
                friend['mount'](q,release_fixture=True)
                q.go('tcai','tdetect')
                time.sleep(2)
                q.pose(f'btn b press {q.held(210)}',delay=1.6)
                q.check(LEASE,'00000000')
    if kind=='dismissed':q.go('MQ08FawkesRef.SetPlayerTeammate 0')
    q.dismiss()
    print('Trip home',kind,flush=True)
    q.go('player.MoveTo 0010636F -74 -913 58')
    time.sleep(8)
    where(q)
    print('Trip done',kind,flush=True)


def car_exit(q,*which):
    """Drive, climb out, delete the car. JIP must not keep pointing at it (jip_nvse.dll+A8F6)."""
    _ready(q)
    _travel(q,*HIGHWAY,0,18.2,MCCARRAN)
    q.change(0)
    quest='GetRefVariable "CurrentCarRef" (GetFormFromMod "UmDrivingVIIIb.esp" "000ADE")'
    def say(tag,car):
        it='(player.AuxVarGetRef "*_FCFilmCar").'
        q.go('player.AuxVarSetRef "*_FCFilmCar" '+car)
        print(tag,car,{k:q.expr(e) for k,e in (('driving',it+'GetVariable "Driving"'),('dismount',it+'GetVariable "Dismount"'),('current',quest),
            ('sneaking','player.IsSneaking'),('menu','GetActiveMenuMode'),('locked','GetPlayerControlsDisabled 1 1 1 1 1 1 1'),
            ('away','player.GetDistance '+car))},flush=True)
    for kind in which or ('jeep','roadster'):
        q.neutral()
        q.go('player.SetWeaponOut 0')
        (q.session/'ground-radio.json').unlink(missing_ok=True)
        car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 240 0')
        if not isinstance(car,str) or not car.startswith('FF'):raise RuntimeError(car)
        time.sleep(1.5)
        q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
        for _ in range(40):
            time.sleep(.5)
            if q.state('ground-radio.json'):break
        else:
            say('No seat',car)
            raise RuntimeError('Never took the seat')
        time.sleep(3)
        q.xr('trigger r .7');time.sleep(1.2);q.xr('trigger r 0','trigger l 1');time.sleep(1.8);q.xr('trigger l 0')
        q.pose(f'btn b press {q.held(341)}',delay=3.5)
        say('After the exit press',car)
        here=[q.expr('player.GetPos '+i) for i in 'XYZ']
        time.sleep(1.5)
        there=[q.expr('player.GetPos '+i) for i in 'XYZ']
        print('Out of',kind,car,'moved after exit',round(math.dist(here,there),1),'from car',round(q.expr('player.GetDistance '+car)),flush=True)
        if math.dist(here,there)>20:raise RuntimeError('The release moved the player')
        q.go(car+'.Disable',car+'.MarkForDelete')
        time.sleep(2)


def second_car(q,how='seated'):
    """Lose one car, from the seat or after climbing out, then get into another."""
    _ready(q)
    _travel(q,*HIGHWAY,0,18.2,MCCARRAN)
    q.change(0)
    quest='GetRefVariable "CurrentCarRef" (GetFormFromMod "UmDrivingVIIIb.esp" "000ADE")'
    def board(kind):
        q.neutral()
        q.go('player.SetWeaponOut 0')
        (q.session/'ground-radio.json').unlink(missing_ok=True)
        car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 240 0')
        if not isinstance(car,str) or not car.startswith('FF'):raise RuntimeError(car)
        time.sleep(1.5)
        q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
        for _ in range(16):
            time.sleep(.5)
            if q.state('ground-radio.json'):break
        q.go('player.AuxVarSetRef "*_FCFilmCar" '+car)
        it='(player.AuxVarGetRef "*_FCFilmCar").'
        print('Board',kind,car,bool(q.state('ground-radio.json')),{k:q.expr(e) for k,e in (('driving',it+'GetVariable "Driving"'),
            ('dismount',it+'GetVariable "Dismount"'),('current',quest),('sneaking','player.IsSneaking'),('menu','GetActiveMenuMode'),
            ('locked','GetPlayerControlsDisabled 1 1 1 1 1 1 1'),('away','player.GetDistance '+car))},flush=True)
        return car,bool(q.state('ground-radio.json'))
    car,ok=board('jeep')
    if not ok:raise RuntimeError('Never took the first seat')
    time.sleep(3)
    if how=='exit':
        q.pose(f'btn b press {q.held(341)}',delay=3.5)
        print('Exit press left the seat',q.expr('(player.AuxVarGetRef "*_FCFilmCar").GetVariable "Driving"')==0,flush=True)
    q.go(car+'.Disable',car+'.MarkForDelete')
    time.sleep(2)
    car,ok=board('roadster')
    q.pose(f'btn b press {q.held(341)}',delay=3.5)
    q.go(car+'.Disable',car+'.MarkForDelete')
    if not ok:raise RuntimeError('The second car would not take the player')


def legs(q,kind='bighorner',body='3'):
    """Side view of a moving rider. The legs must hold still against the mount."""
    _ready(q)
    _outside(q,17.4)
    q.go('player.MoveTo 0010636F -74 -913 58')
    time.sleep(3)
    q.change(int(body))
    _settle(q,17.4)
    ref=_beast(q,MOUNTS[kind])
    try:
        _climb(q,ref)
        print('Pose before',(q.session/'mounted-pose.json').read_text()[:400] if (q.session/'mounted-pose.json').exists() else None,flush=True)
        _ride_out(q,f'check-legs-{body}',3,yaw=(268,250),back=(2.3,2.3),up=(.1,.1),at=(0,.8,0),sway=0,sound=False)
    finally:_step_off(q)


def size(q,scale='1.2',eye='1.60'):
    """A mutant player beside a real one, before and after."""
    _ready(q)
    _outside(q,17.4)
    q.change(2)
    _settle(q,17.4)
    q.verify(2)
    ref=q.expr('player.PlaceAtMe (GetFormFromMod "Fallout3.esm" "027FB2") 1 95 3')
    print('Neighbour',ref,flush=True)
    if isinstance(ref,str) and ref.startswith('FF'):
        q.go('player.AuxVarSetRef "*_FCFilmBeast" '+ref,ref+'.SetRestrained 1')
        time.sleep(1.5)
        # Shoulder to shoulder, facing the same way.
        q.go(ref+'.MoveTo player 105 0 0',ref+'.SetAngle Z '+str(q.expr('player.GetAngle Z')))
        time.sleep(1.5)
        real='(player.AuxVarGetRef "*_FCFilmBeast").'
        print('Beside',*(q.expr(real+k) for k in ('GetDistance player','GetScale','GetDead')),flush=True)
    try:
        up=float(eye)-1.14
        for tag,s in (('before',1),('after',float(scale))):
            for _ in range(20):
                if abs(q.expr('player.GetScale')-float(scale))<.001 or s==1:break
                time.sleep(.3)
            if s==1:q.go('PlayerRef.AuxVarSetFlt "_FCMutantSize" 0','player.SetScale 1.002')
            else:q.go('player.SetScale 1')
            time.sleep(2.4)
            q.xr(f'head pose 0 {1.14+up} 0 0 0 0',f'hand l grip pose -.30 {.82+up} -.20 0 26 -8',f'hand r grip pose .30 {.82+up} -.20 0 26 8')
            time.sleep(1)
            c=q.core()
            print('Size',tag,q.expr('player.GetScale'),{k:c.get(k) for k in ('trackedHead','wheelHead','bodyScale') if k in c},flush=True)
            _shoot(q,'check-size-'+tag,1.5,lambda:q.xr(f'hand r to grip .26 {1.30+up} -.42 -10 88 18 900'),yaw=(196,196),back=(4.6,4.6),up=(.1,.1),at=(.6,1.05,0),sway=0,sound=False)
    finally:
        if isinstance(ref,str) and ref.startswith('FF'):q.go(ref+'.Disable')
        q.change(0)      # A take that fails must not leave a mutant for the next scene.


def lamppose(q,mode='wrist'):
    """Where the lamp and the cord think the hand is, against where it really is."""
    _ready(q)
    _outside(q,17.4)
    _settle(q,17.4)
    q.command('sc_lamp_'+mode)
    q.go('TogglePipBoyLight 1')
    time.sleep(2)
    try:
        for hand in ('-.24 1.05 -.24','-.42 1.42 -.66','-.10 1.35 -.30'):
            q.pose('head pose 0 1.60 0 0 -4 0','hand l grip pose '+hand+' 0 30 0',delay=1)
            c=q.core()
            print('Lamp',mode,hand,c.get('lampLens'),c['wristLight']['origin'],c['wristLight']['calls'],c['headLamp']['from'],c['headLamp']['span'],flush=True)
    finally:
        q.go('TogglePipBoyLight 0')
        q.command('sc_lamp_wrist')


def headlamp(q,body='0'):
    """Lamp on the head: the wearer's view, then the cord slack and fully drawn."""
    _ready(q)
    _outside(q,17.4)
    q.change(int(body))
    _settle(q,17.4)
    q.command('sc_lamp_head')
    q.go('TogglePipBoyLight 1')
    time.sleep(2)
    q.dismiss()
    try:
        q.pose('head pose 0 1.60 0 0 -12 0','hand l grip pose -.24 1.05 -.24 0 30 0','hand r grip pose .26 .95 -.2 0 30 0',delay=1)
        print('Lamp',{k:q.core().get(k) for k in ('headLamp','lampLens')},q.core().get('wristLight',{}).get('cordNodes'),flush=True)
        def look():
            q.xr('head to 0 1.60 0 24 -14 0 800')
            time.sleep(.9)
            q.xr('head to 0 1.60 0 -24 -8 0 900')
            time.sleep(1)
        _shoot(q,'check-lamp-eye',2,look,sound=False)
        q.pose('head pose 0 1.60 0 0 -4 0',delay=.5)
        def pull():
            q.xr('hand l to grip -.42 1.42 -.66 0 60 0 700')
            time.sleep(1)
            print('Pulled',q.core().get('headLamp'),flush=True)
            q.xr('hand l to grip -.16 1.24 -.30 0 60 0 500')
            time.sleep(.9)
        with _crane(q):
            _orbit(q,232,1.15,.05,1,at=(0,1.42,-.12),sway=0)
            time.sleep(1.2)
            for tag,x in (('slack','-.16 1.24 -.30'),('mid','-.34 1.30 -.42'),('full','-.42 1.42 -.66')):
                q.xr('hand l to grip '+x+' 0 60 0 400')
                time.sleep(.9)
                c=q.core()
                print('Cord',tag,c.get('headLamp'),{k:c.get(k) for k in ('trackedHead','lampPort','lampLens')},flush=True)
        _shoot(q,'check-lamp-cord',2.5,pull,yaw=(232,226),back=(1.15,1.15),up=(.05,.05),at=(0,1.42,-.12),sway=0,sound=False)
    finally:
        q.go('TogglePipBoyLight 0')
        q.command('sc_lamp_wrist')


# ==== The picture, second version: short takes, action in all of them ======
#
# Every take here is cut to one to three seconds, so each holds one idea.

HIGHWAY=(-20128,56400,4380)     # Dead straight north for 23,000 units, to the lights.
MCCARRAN=('001543E2',-20109,55206,4345)     # The marker at its south end.
DUSTER,REVOLVER,ROUNDS='0010D8DB','0000434F','00004241'
VIPERS=('00168BD7','00168BD6','00168BD5','00168BCE','00168BCD')


def _hero(q):
    """The Courier, dressed for a poster."""
    q.go(*(f'player.AddItem {i} 1 1' for i in (DUSTER,) if not q.expr('player.GetItemCount '+i)),
         f'player.EquipItem {DUSTER} 0 1')
    time.sleep(1.2)
    q.check(f'player.GetEquipped {DUSTER}',1)


def _travel(q,x,y,z,angle,hour,via=None):
    """Another place at another hour. The clock only moves indoors.

    Go by a map marker: bare coordinates load the buildings but not the ground."""
    if not q.expr('player.IsInInterior') and math.dist([q.expr('player.GetPos '+k) for k in 'XY'],(x,y))<1500:
        q.go(f'player.SetPosEx {x} {y} {z}')      # Already here. Each long trip is another chance to crash.
        time.sleep(2)
        q.dismiss()
        q.go(f'player.SetAngle Z {angle}')
        time.sleep(1)
        return where(q)
    if q.expr('player.IsInInterior'):
        _clock(q,hour)
        time.sleep(1)
    q.go('player.MoveTo 0010636F -74 -913 58')
    time.sleep(6)
    q.dismiss()
    sky=q.expr('GetCurrentWeather')
    if via:
        ref,mx,my,mz=via
        q.go(f'player.MoveTo {ref} {x-mx} {y-my} {z-mz}')
    else:q.go(f'player.SetPosEx {x} {y} {z}')
    time.sleep(8)
    q.dismiss()
    q.go(f'player.SetAngle Z {angle}')
    if isinstance(sky,str):q.go(f'ForceWeather {sky} 1')      # Keep the evening light.
    time.sleep(1)
    where(q)
    now=[q.expr('player.GetPos '+k) for k in 'XYZ']
    if math.dist(now[:2],(x,y))>400:raise RuntimeError(('Not there',now))


def _gang(q,places,bases=VIPERS,restrain=False):
    """Several disposable enemies. Offsets are right and forward of the player."""
    x,y,z=[q.expr('player.GetPos '+k) for k in 'XYZ']
    yaw=math.radians(q.expr('player.GetAngle Z'))
    out=[]
    for i,(side,ahead) in enumerate(places):
        ref=q.expr(f'player.PlaceAtMe {bases[i%len(bases)]} 1 {int(abs(ahead))} {0 if ahead>0 else 1}')
        if not isinstance(ref,str) or not ref.startswith('FF'):raise RuntimeError(('Gang',ref))
        q.go(f'player.AuxVarSetRef "*_FCGang{i}" {ref}',
             f'{ref}.SetPosEx {x+math.cos(yaw)*side+math.sin(yaw)*ahead:.0f} {y-math.sin(yaw)*side+math.cos(yaw)*ahead:.0f} {z+25:.0f}',
             f'{ref}.SetAngle Z {(math.degrees(yaw)+(180 if ahead>0 else 0))%360:.0f}',
             f'{ref}.SetRestrained {int(restrain)}')
        out.append(ref)
    time.sleep(1.2)
    return out


GANG='(player.AuxVarGetRef "*_FCGang{}").'


def _clear_gang(q,refs):
    for i,ref in enumerate(refs):q.go(ref+'.Disable',f'PlayerRef.AuxVarErase "*_FCGang{i}"')


def gunfight(q):
    """High noon at sundown: the draw, the shots from the eye, the fall seen from their side."""
    _ready(q)
    _travel(q,*HIGHWAY,0,17.7,MCCARRAN)
    q.change(0)
    _settle(q,17.7)
    _hero(q)
    q.go('player.SetGhost 1','player.SetAV Guns 100','player.SetAV Health 900')
    refs=[]
    try:
        q.pistol()
        q.go('player.SetCurrentAmmoRounds 12')
        side=(.31,.62,-.08)
        q.xr('head pose 0 1.17 0 0 -5 0',f'hand r grip pose {side[0]} {side[1]} {side[2]} -6 -20 5','hand l grip pose -.30 .66 -.10 0 10 -10')
        refs=_gang(q,((-120,560),(35,640),(170,590)),restrain=True)
        def draw():
            time.sleep(1.1)
            q.xr('hand r to grip .065 1.04 -.50 1 56 0 330','hand l to grip -.02 1.0 -.44 -20 40 -40 420','head to 0 1.16 -.03 0 -3 0 500')
            time.sleep(1.1)
        # From the hip up to the hat, dead ahead, in the last sun.
        _shoot(q,'gun-draw',3,draw,yaw=(196,186),back=(1.7,1.25),up=(-.35,-.05),at=(0,1.25,0),sway=.35)
        # They stand their ground and shoot back.
        for ref in refs:q.go(ref+'.SetAV SpeedMult 1',ref+'.SetRestrained 0',ref+'.StartCombat player')
        x,y=[q.expr('player.GetPos '+k) for k in 'XY']
        yaw=math.radians(q.expr('player.GetAngle Z'))
        def aim(n):
            dx,dy=[q.expr(GANG.format(n)+'GetPos '+k)-v for k,v in (('X',x),('Y',y))]
            return -math.degrees(math.atan2(dx*math.cos(yaw)-dy*math.sin(yaw),dx*math.sin(yaw)+dy*math.cos(yaw)))
        def shots():
            for n,ref in enumerate(refs):
                a=aim(n)
                q.xr(f'head to 0 1.16 -.02 {a*.8:.1f} -4 0 260',
                     f'hand r to grip {.065-math.sin(math.radians(a))*.48:.3f} 1.05 -.49 {a+1:.1f} 57 0 260')
                time.sleep(.34)
                if n==1:q.go('sgtm .3')
                for _ in range(2):
                    q.xr('trigger r pull 120')
                    time.sleep(.42)
                if n==1:q.go('sgtm 1')
        try:_shoot(q,'gun-eye',5,shots)
        finally:q.go('sgtm 1')
        print('Gunfight health',[q.expr(GANG.format(i)+'GetAV Health') for i in range(len(refs))],flush=True)
        q.go('sgtm .35')
        def more():
            for _ in range(3):
                q.xr('trigger r pull 120')
                time.sleep(.6)
        try:_shoot(q,'gun-side',3,more,yaw=(255,232),back=(2.3,1.9),up=(.05,.15),at=(0,1.2,-.35),sway=.5)
        finally:q.go('sgtm 1')
        dead=[q.expr(GANG.format(i)+'GetDead') for i in range(len(refs))]
        print('Gunfight',dead,flush=True)
        if not any(dead):raise RuntimeError('Nobody fell')
    finally:
        _clear_gang(q,refs)
        q.xr('trigger r 0')


def scout(q,*spots):
    """One look down each road: x,y,z,angle."""
    _ready(q)
    for i,spot in enumerate(spots):
        x,y,z,angle=map(float,spot.split(','))
        _travel(q,x,y,z,angle,17.5)
        q.xr('head pose 0 1.6 0 0 -6 0')
        time.sleep(2)
        _shoot(q,f'check-scout-{i}',1,_hold,sound=False)


def wreck(q,kind='roadster',how='kill'):
    """Sit in a car, lose the car, and see whether the driver comes back whole."""
    _ready(q)
    _outside(q,17.4)
    q.change(0)
    q.go('player.SetGhost 1')
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 260 0')
    time.sleep(1.5)
    q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
    for _ in range(40):
        time.sleep(.5)
        if q.state('ground-radio.json'):break
    else:raise RuntimeError('Never took the seat')
    q.pose('head pose 0 1.17 .03 0 -14 0',delay=5)
    q.go('player.AuxVarSetRef "*_FCFilmCar" '+car)
    it='(player.AuxVarGetRef "*_FCFilmCar").'
    say=lambda tag:print('Wreck',tag,time.strftime('%H:%M:%S'),{k:q.expr(e) for k,e in (('dead',it+'GetDead'),('driving',it+'GetVariable "Driving"'),('dismount',it+'GetVariable "Dismount"'),('locked','GetPlayerControlsDisabled 1 1 1 1 1 1 1'),('away',it+'GetDistance player'))},flush=True)
    say('seated')
    if how=='kill':q.go(car+'.Kill')
    elif how=='gone':q.go(car+'.Disable')
    elif how=='roll':
        q.xr('trigger r 1')
        time.sleep(3)
        q.xr('trigger r 0')
    elif how=='brake':
        # As at the end of the chase: hard stop, everything let go, then B.
        q.xr('trigger r 1')
        time.sleep(3)
        q.xr('trigger r 0','trigger l 1')
        time.sleep(2)
        q.xr('trigger l 0','grip l 0','grip r 0')
    if how in ('exit','roll','brake'):q.pose(f'btn b press {q.held(340)}',delay=.2)
    for wait in (.5,1.5,4):
        time.sleep(wait)
        say(f'{wait} s')
    if how=='kill':
        q.pose(f'btn b press {q.held(340)}',delay=3)
        say('after B')
    q.go('player.MoveTo 0010636F -74 -913 58')
    time.sleep(5)
    say('moved')
    q.pose('head pose 0 1.60 0 0 -4 0','hand l grip pose -.24 1.2 -.4 0 30 0','hand r grip pose .26 1.2 -.4 0 30 0',delay=1)
    _shoot(q,'check-wreck-'+how,1,_hold,yaw=(200,200),back=(2.4,2.4),up=(.1,.1),at=(0,1,0),sway=0,sound=False)
    q.go(car+'.Disable',car+'.MarkForDelete')


def bottles(q):
    """Where each full drink sits in the turned hand, from pickup until it settles."""
    _ready(q)
    _outside(q,17)
    q.change(0)
    _settle(q,17)
    for drink in ('00032C75','000151A1','0001519E','00103B1E'):
        q.go(f'player.AddItem {drink} 1')
        q.command('sc_aid')
        time.sleep(.5)
        q.command('sc_pick '+drink)
        time.sleep(1.2)
        start=time.monotonic()
        q.xr('hand r to grip .2 .85 -.4 0 55 0 900')
        rows=[]
        while (t:=time.monotonic()-start)<6:
            c=q.core()
            rows.append((round(t,1),c.get('menu'),c.get('aidGripLatch'),[round(v,2) for v in c.get('heldLocal') or ()]))
            time.sleep(.35)
        print('Drink',drink,*rows,sep='\n  ',flush=True)
        q.xr('hand r to grip .6 1 -.8 50 30 0 500','grip r squeeze 250')
        time.sleep(1.2)
        q.xr('grip r squeeze 250')
        time.sleep(1.2)


def bottle_eyes(q,drink='0001519E'):
    """Both eyes of a held drink, level and turned. They must show it in the same place in the hand."""
    import subprocess,sys
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    _ready(q)
    _outside(q,17)
    q.change(0)
    _settle(q,17)
    q.go(f'player.AddItem {drink} 1')
    q.command('sc_aid')
    time.sleep(.5)
    q.command('sc_pick '+drink)
    time.sleep(1.2)
    for name,pose in (('level','.14 1.45 -.55 0 0 0'),('turned','.14 1.45 -.55 0 55 0')):
        q.xr(f'hand r to grip {pose} 900')
        time.sleep(2.2)
        clip=root/f'build/film/bottle-{name}.mp4'
        clip.parent.mkdir(parents=True,exist_ok=True)
        clip.unlink(missing_ok=True)
        q.xr('video on')
        subprocess.run([sys.executable,str(root/'tests/record-eyes.py'),'--eye','stereo','--fps','10','--pid',str(q.pid),'--out',str(clip),'--seconds','2'],check=True,capture_output=True)
        print('Bottle',name,[q.core().get('heldLocal') for _ in range(6)],flush=True)


def claw(q):
    """Up the back of a Deathclaw, then hold on while it fights the rider and the raiders run."""
    _ready(q)
    _travel(q,-72500,2000,8600,0,17.7)
    q.change(0)
    _hero(q)
    q.go('player.SetGhost 1','tdetect')
    refs=[]
    try:
        q.go('player.SetWeaponOut 0')
        ref=_beast(q,'VCrTier4DeathClawMed',distance=75)
        q.go(ref+'.StopCombat',ref+'.SetAV Aggression 0')
        if not q.expr('player.IsSneaking'):
            q.pose('stick r 0 -1',delay=q.held(240)/1000)
            q.pose('stick r 0 0',delay=1)
        q.check('player.IsSneaking',1)
        print('Eligible',q.state('deathclaw-eligibility.json'),flush=True)
        offset={}
        def follow(ms):
            sockets=q.state('bighorner-state.json').get('sockets')
            if sockets:q.xr(*(f'hand {h} to grip '+' '.join(f'{a-b:.4f}' for a,b in zip(sockets[i],offset[h]))+f' 0 45 0 {ms}' for i,h in enumerate('lr')))
        def leap():
            time.sleep(.3)
            _reach(q,700)
            q.go(ref+'.SetRestrained 0')
            q.xr('grip l 1','grip r 1')
            for _ in range(20):
                time.sleep(.06)
                if q.state('bighorner-state.json').get('active'):break
            # Open the hands, reach for the hide, close them on it.
            q.xr('grip l 0','grip r 0','head to 0 1.12 0 0 -14 0 400')
            time.sleep(.1)
            hands,sim=q.core()['nativeGripTracking'],q.state()
            for i,h in enumerate('lr'):offset[h]=[g-p for g,p in zip(hands[i],sim['hand'+h.upper()]['pos'])]
            follow(380)
            time.sleep(.42)
            follow(90)
            time.sleep(.12)
            q.xr('grip l 1','grip r 1')
            time.sleep(.2)
        _shoot(q,'claw-grab',4,leap)
        if q.expr(LEASE)!=ref:raise RuntimeError(('No grip',q.state('deathclaw-eligibility.json'),q.state('bighorner-state.json')))
        print('Held',q.state('bighorner-state.json').get('held'),flush=True)
        def hang():
            for x,a,r in ((-.05,10,6),(.06,-12,-7),(-.04,8,5),(.05,-9,-5),(0,0,0)):
                q.xr(f'head to {x} 1.14 0 {a} -6 {r} 420')
                for _ in range(5):
                    follow(100)
                    time.sleep(.09)
        _shoot(q,'claw-low',3,hang,yaw=(212,190),back=(5.4,4.4),up=(-1.4,-1.0),at=(0,1.1,0),tilt=0,sway=.6)
        _shoot(q,'claw-eye',4,hang)
        _shoot(q,'claw-wide',3,hang,yaw=(120,85),back=(7,6),up=(.2,1.3),at=(0,.7,0),sway=.6)
        s=q.state('bighorner-state.json')
        print('Deathclaw',{k:s.get(k) for k in ('active','held','buck','seconds')},flush=True)
        if not s['active']:raise RuntimeError('Thrown off')
    except BaseException:
        q.xr('grip l 0','grip r 0')
        raise
    finally:
        _clear_gang(q,refs)
        _step_off(q)
        q.go('tdetect')




def highway(q,kind='roadster',base='VCrTier4DeathClawMed'):
    """Flat out for the Strip with Deathclaws in the mirror."""
    _ready(q)
    _travel(q,*HIGHWAY,0,19.1,MCCARRAN)
    q.change(0)
    _hero(q)
    q.go('player.SetGhost 1')
    refs=[]
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 220 0')
    if not isinstance(car,str) or not car.startswith('FF'):raise RuntimeError(car)
    time.sleep(1.5)
    q.go(car+'.SetAngle Z 0')
    time.sleep(.6)
    q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
    for _ in range(40):
        time.sleep(.5)
        if q.state('ground-radio.json'):break
    else:raise RuntimeError('Never took the seat')
    if q.state('vehicle-state.json').get('car')!=int(car,16):raise RuntimeError('Wrong car')
    q.pose('head pose 0 1.17 .03 0 -14 0',delay=6)
    def rim(turn,ms):
        d=q.state('vehicle-state.json')
        a=math.radians(turn)
        for side,sign in zip('lr',(-1,1)):
            p=[h+sign*(math.cos(a)*(e-h)+math.sin(a)*(u-h)) for h,e,u in zip(d['center'],d['right'],d['up'])]
            q.xr(f'hand {side} to grip {p[0]:.4f} {p[1]-.2:.4f} {p[2]:.4f} 0 0 0 {ms}')
    def road():return q.state('road-motion.json')
    def roll(seconds,gas,beats=()):
        """Hold the lane like a driver would, a few small corrections a second."""
        q.xr('trigger l 0',f'trigger r {gas}')
        start=time.monotonic()
        beats=list(beats)
        last=0
        while (t:=time.monotonic()-start)<seconds:
            while beats and t>=beats[0][0]:q.xr(beats.pop(0)[1])
            d=road()
            off=d['x']-HIGHWAY[0]
            turn=(d['angle']+180)%360-180
            aim=max(-7,min(7,-off/45))
            # The hands turn the wheel. Counter-clockwise is a positive angle.
            wheel=round(max(-38,min(38,-(aim-turn)*4)))
            if abs(wheel-last)>=2:
                rim(wheel,140)
                last=wheel
            time.sleep(.12)
        rim(0,140)
        q.xr('trigger r 0','trigger l 1')
        end=road()
        ran.append((round(end['y']),round(end['x']-HIGHWAY[0])))
    def halt():
        """Stand on the brake until the car has really stopped."""
        q.xr('trigger r 0','trigger l 1')
        for _ in range(16):
            y=road()['y']
            time.sleep(.25)
            if abs(road()['y']-y)<4:break
        q.xr('trigger l 0')
    ran=[]
    try:
        rim(0,800)
        time.sleep(1)
        q.xr('grip l 1','grip r 1')
        time.sleep(.6)
        if q.state('vehicle-state.json').get('grabbed')!=[1,1]:raise RuntimeError('Hands off the wheel')
        a=road()
        look=lambda t,line:(t,'head to '+line)
        _shoot(q,'road-eye',4,lambda:roll(3.8,1,(look(0,'0 1.18 .02 -4 -7 0 900'),look(2.2,'.02 1.18 .02 7 -5 0 700'))))
        halt()
        # One on each flank and one on the bumper, let go as the car pulls away.
        refs=_gang(q,((-190,-330),(200,-420),(20,-560)),bases=(base,),restrain=True)
        gaps=lambda:[round(q.expr(GANG.format(i)+'GetDistance player')) for i in range(len(refs))]
        def hunt(seconds,gas,beats=()):
            q.go(*(line for ref in refs for line in (ref+'.SetRestrained 0',ref+'.SetAV SpeedMult 430',ref+'.StartCombat player')))
            roll(seconds,gas,beats)
        def regroup():
            """Freeze the pack, stop the car, and line them up behind it again."""
            q.go(*(ref+'.SetRestrained 1' for ref in refs))
            halt()
            print('Behind',gaps(),ran,flush=True)
            q.go(*(f'{ref}.MoveTo player {dx} {dy} 0' for ref,(dx,dy) in zip(refs,((-190,-330),(200,-420),(20,-560)))))
        _shoot(q,'road-glance',3,lambda:hunt(2.8,.8,(look(.1,'-.10 1.20 .06 118 -6 4 700'),look(1.7,'0 1.18 .02 0 -6 0 500'))))
        regroup()
        _shoot(q,'road-wide',4,lambda:hunt(3.7,.8),yaw=(-38,24),back=(9,12),up=(.6,2.4),at=(0,.8,0),sway=.6)
        regroup()
        # Last, because this is where they catch it.
        _shoot(q,'road-hunted',4,lambda:hunt(3.7,.7),yaw=(200,166),back=(7,6),up=(.3,.9),at=(0,.9,0),sway=.7)
        b=road()
        moved=math.hypot(a['x']-b['x'],a['y']-b['y'])
        print('Highway',round(moved),ran,gaps(),flush=True)
        if moved<5000:raise RuntimeError(('Went nowhere',moved))
    finally:
        _clear_gang(q,refs)
        q.xr('trigger r 0','trigger l 1')
        time.sleep(2)
        q.xr('trigger l 0','grip l 0','grip r 0')
        q.pose(f'btn b press {q.held(340)}',delay=3.2)
        q.go(car+'.Disable',car+'.MarkForDelete')


def races(q,*looks):
    """Change race again and again, the way a player trying them on would."""
    for i in looks or ('2','0','2','0','5','0'):
        q.change(int(i))
        print('Changed',time.strftime('%H:%M:%S'),i,q.expr('player.GetScale'),flush=True)
        time.sleep(3)


def keeps(q):
    """What a full-size mutant and a head lamp are after saving and loading."""
    _ready(q)
    _outside(q,17)
    def say(tag):
        c=q.core()
        print('Keeps',tag,{k:q.expr(e) for k,e in (('scale','player.GetScale'),('mark','player.AuxVarGetFlt "_FCMutantSize"'),('sneak','player.IsSneaking'),('race','player.GetRace'))},
              {k:round(v,2) if isinstance(v,float) else v for k,v in c.get('headLamp',{}).items() if k in ('on','found','stretch','span')},flush=True)
    say('start')
    q.change(2)
    time.sleep(2)
    say('mutant')
    q.command('sc_lamp_head')
    q.go('TogglePipBoyLight 1')
    q.pose('head pose 0 1.60 0 0 -4 0','hand l grip pose -.24 1.05 -.24 0 30 0','hand r grip pose .26 .95 -.2 0 30 0',delay=2)
    say('standing')
    q.go('save FC_FilmTry')
    time.sleep(3)
    try:
        for name in ('FC_Stocked','FC_FilmTry'):
            q.go('load '+name)
            q.await_play()
            time.sleep(4)
            say('loaded '+name)
            q.go('TogglePipBoyLight 1')
            time.sleep(1.5)
            say('lit '+name)
            _shoot(q,'check-keeps-'+name[3:].lower(),1,_hold,yaw=(200,200),back=(2.6,2.6),up=(.1,.1),at=(0,1.1,0),sway=0,sound=False)
    finally:
        q.command('sc_lamp_wrist')


def stands(q):
    """Standing height beside a real super mutant, then a gun, the eye view and the wrist menu."""
    _ready(q)
    _outside(q,17)
    if q.expr('player.GetScale')<1.1:q.change(2)
    q.go('SetPlayerSneaking 0')
    ref=q.expr('player.PlaceAtMe (GetFormFromMod "Fallout3.esm" "027FB2") 1 95 3')
    q.go('player.AuxVarSetRef "*_FCFilmBeast" '+ref,ref+'.SetRestrained 1')
    time.sleep(1.5)
    x,y,z=[q.expr('player.GetPos '+k) for k in 'XYZ']
    yaw=math.radians(q.expr('player.GetAngle Z'))
    q.go(f'{ref}.SetPosEx {x+math.cos(yaw)*105:.0f} {y-math.sin(yaw)*105:.0f} {z+12:.0f}',f'{ref}.SetAngle Z {math.degrees(yaw)%360:.0f}')
    try:
        for tall in (1.60,1.72):
            q.pose(f'head pose 0 {tall} 0 0 0 0',f'hand l grip pose -.34 {tall-.75} -.12 0 30 0',f'hand r grip pose .34 {tall-.75} -.12 0 30 0',delay=2)
            print('Stands',tall,q.expr('player.IsSneaking'),q.expr('player.GetScale'),q.core().get('trackedHead'),flush=True)
        _shoot(q,'check-stands',1,_hold,yaw=(196,196),back=(5,5),up=(.1,.1),at=(.7,1.15,0),sway=0,sound=False)
    finally:q.go(ref+'.Disable')
    q.pistol()
    q.pose('head pose 0 1.60 0 0 -8 0','hand r grip pose .10 1.38 -.50 0 55 0','hand l grip pose -.02 1.34 -.44 -20 40 -40',delay=1.5)
    _shoot(q,'check-mutant-gun',1,lambda:q.xr('trigger r pull 120'),sound=False)
    _shoot(q,'check-mutant-gun-side',1,_hold,yaw=(215,215),back=(2.6,2.6),up=(.1,.1),at=(0,1.3,0),sway=0,sound=False)


def sag(q):
    """Where a held drink sits as the hand tilts. A rigid hold gives one answer throughout.

    Frame rate makes no difference: 36, 60 and 90 Hz agreed within half a unit."""
    _ready(q)
    if not q.expr('player.IsInInterior'):_settle(q,17)
    q.change(0)
    for drink,again in (('000151A1',0),('000151A1',1),('00103B1E',0)):
        q.go(f'player.AddItem {drink} 1')
        q.command('sc_aid')
        time.sleep(.5)
        q.command('sc_pick '+drink)
        time.sleep(1.5)
        for pitch in (0,20,40,55,70,55,20,0,-30,0):
            q.xr(f'hand r to grip .2 .95 -.45 0 {pitch} 0 300')
            time.sleep(.9)
            c=q.core()
            print('Sag',drink,again,pitch,[round(v,2) for v in c.get('heldLocal') or ()],[round(v,2) for v in c.get('heldTracking') or ()],flush=True)
            if pitch==55 and not again and not (q.session/f'sag-{drink}').exists():
                (q.session/f'sag-{drink}').touch()
                _shoot(q,'check-sag-'+drink[-4:].lower(),1,_hold,yaw=(130,130),back=(1.2,1.2),up=(.05,.05),at=(.2,.9,-.45),sway=0,sound=False)
        q.xr('hand r to grip .6 1 -.8 50 30 0 500','grip r squeeze 250')
        time.sleep(1.2)
        q.xr('grip r squeeze 250')
        time.sleep(1.2)


def switches(q):
    """Press the real wrist-menu rows for mutant size and where the lamp sits."""
    import field_parity
    _ready(q)
    _outside(q,17)
    q.change(2)
    time.sleep(2)
    q.go('player.SetWeaponOut 0')
    time.sleep(1)
    q.command('sc_lamp_wrist')
    def row(tab,label):
        q.device(tab)
        p=q.state('wrist-settings-state.json')
        if p.get('pid')!=q.pid or label not in p.get('labels',[]):raise RuntimeError(('Row missing',label,p.get('title'),p.get('labels')))
        i=p['labels'].index(label)
        for _ in range(i//7-p['selected']//7):q.device(7118)
        return i,p['values'][i]
    def press(tab,label):
        i,before=row(tab,label)
        q.device((7120,7121,7122,7123,7124,7145,7146)[i%7])
        time.sleep(.6)
        p=q.state('wrist-settings-state.json')
        after=p['values'][p['labels'].index(label)]
        print('Switch',label,before,'->',after,flush=True)
        if before==after:raise RuntimeError(('Row did not change',label,before))
        return after
    def scale(want):
        for _ in range(16):
            if abs(q.expr('player.GetScale')-want)<.02:break
            time.sleep(.25)
        got=q.expr('player.GetScale')
        print('Scale',got,'wanted',want,flush=True)
        if abs(got-want)>=.02:raise RuntimeError(('Mutant size',got,want))
    def lift():
        # Only a page drawn after this point counts.
        (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
        field_parity.raise_wrist(q.xr)
        print('Shortcut presses',field_parity.enter_quick(q.xr,q.state,q.pid,True),flush=True)
    q.neutral()
    full=q.expr('player.GetScale')>1.1
    # End at full size, whichever way it started.
    for want in ('HUMAN','FULL') if full else ('FULL','HUMAN','FULL'):
        lift()
        if press(7150,'Mutant size')!=want:raise RuntimeError(want)
        q.neutral()
        time.sleep(1.5)
        scale(1.2 if want=='FULL' else 1)
    lift()
    for want in ('HEAD','WRIST'):
        if press(7151,'Lamp worn on')!=want:raise RuntimeError(want)
        if bool(q.core()['headLamp']['on'])!=(want=='HEAD'):raise RuntimeError(('Lamp stayed put',want))
    q.neutral()
    q.change(0)
    time.sleep(1.5)
    scale(1)
    print('Switches passed',flush=True)


def _tall(q,want,tag):
    for _ in range(20):
        got=q.expr('player.GetScale')
        if abs(got-want)<.02:break
        time.sleep(.25)
    print('Bulk',tag,round(got,3),'wanted',want,flush=True)
    if abs(got-want)>=.02:raise RuntimeError(('Mutant size',tag,got,want))


def squeeze(q):
    """Walk the same eight ways through the saloon as a human and as a full-size mutant."""
    _ready(q)
    if not q.expr('player.IsInInterior'):q.reset_fixture()
    q.go('player.SetGhost 0')
    home=[q.expr('player.GetPos '+k) for k in 'XYZ']
    far={}
    try:
        for look,want in ((0,1),(2,1.2)):
            q.change(look)
            _tall(q,want,'indoors')
            q.pose('head pose 0 1.60 0 0 0 0','hand l grip pose -.2 1.0 -.2 0 30 0','hand r grip pose .2 1.0 -.2 0 30 0',delay=.5)
            for angle in range(0,360,45):
                q.go(f'player.SetPosEx {home[0]:.0f} {home[1]:.0f} {home[2]+4:.0f}','player.SetAngle Z 0')
                q.pose(f'head pose 0 1.60 0 {angle} 0 0',delay=.8)
                a=[q.expr('player.GetPos '+k) for k in 'XY']
                q.pose('stick l 0 1',delay=2.5)
                q.pose('stick l 0 0',delay=.3)
                b=[q.expr('player.GetPos '+k) for k in 'XY']
                far[look,angle]=[round(d-c) for c,d in zip(a,b)]
    finally:
        q.xr('stick l 0 0')
        q.go(f'player.SetPosEx {home[0]:.0f} {home[1]:.0f} {home[2]+4:.0f}')
    print('Squeeze human,mutant',{a:(far[0,a],far[2,a]) for a in range(0,360,45)},flush=True)


def bulk(q,look='2',kind='roadster',mount='bighorner'):
    """A full-size mutant in a car and on a mount: human size while seated, full size after."""
    _ready(q)
    _outside(q,17.4)
    q.dismiss()
    q.change(int(look))
    full=1.2 if look=='2' else 1
    q.go('player.SetGhost 1','player.SetWeaponOut 0')
    _tall(q,full,'on foot')
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 260 0')
    time.sleep(1.5)
    print('Before the seat',q.expr('GetActiveMenuMode'),q.expr('player.GetPos Z'),flush=True)
    q.dismiss()
    q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000',car+'.Activate player 1')
    for _ in range(40):
        time.sleep(.5)
        if q.state('ground-radio.json'):break
    else:raise RuntimeError(('Never took the seat',q.expr('GetActiveMenuMode'),q.expr('GetUIStringAlt "MessageMenu/NOGLOW_BRANCH/MM_MessageText/string"') if q.expr('GetActiveMenuMode')==1001 else q.state('vehicle-state.json')))
    q.pose('head pose 0 1.17 .03 0 -14 0',delay=4)
    _tall(q,1,'in the car')
    _shoot(q,'check-bulk-car',1,_hold,yaw=(250,250),back=(3,3),up=(.4,.4),at=(0,1,0),sway=0,sound=False)
    q.pose(f'btn b press {q.held(340)}',delay=4)
    _tall(q,full,'out of the car')
    q.go(car+'.Disable',car+'.MarkForDelete','player.MoveTo 0010636F -74 -913 58')
    time.sleep(5)
    ref=_beast(q,MOUNTS[mount])
    try:
        _climb(q,ref)
        _tall(q,1,'riding')
        def why(tag):print('Mount',tag,(q.session/'bighorner-state.json').read_text()[:900],flush=True)
        q.xr('stick l 0 .8')
        time.sleep(1)
        why('pushing')
        q.xr('stick l 0 0')
        time.sleep(1)
        _ride_out(q,'check-bulk-ride',3,yaw=(268,250),back=(2.3,2.3),up=(.1,.1),at=(0,.8,0),sway=0,sound=False)
    finally:_step_off(q)
    _tall(q,full,'off the mount')
    print('Bulk passed',flush=True)


# ==== The rest of the picture ==============================================

@contextmanager
def _sun(q,hour):
    """Shared staging helpers set their own hour. Drop that line and keep this film's light."""
    whole=q.go
    def go(*lines):whole(*(line for line in lines if not line.lower().startswith('set gamehour')))
    q.go=go
    old=q.ttr
    q.ttr=lambda text:old('\nconsole '.join(p for p in text.split('\nconsole ') if not p.lower().startswith('set gamehour')))
    try:
        _clock(q,hour)
        yield
    finally:q.go,q.ttr=whole,old


def _draw_take(q,name,big=False):
    """The same quick draw for every body, so the cut can change the body mid-move."""
    q.go('player.SetCurrentAmmoRounds 12')
    q.xr('head pose 0 1.17 0 0 -5 0','hand r grip pose .33 .64 -.10 -6 -20 5','hand l grip pose -.31 .66 -.10 0 10 -10')
    time.sleep(.8)
    def go():
        time.sleep(.45)
        q.xr('hand r to grip .10 1.06 -.50 1 56 0 300','hand l to grip -.24 .92 -.34 -10 40 -30 420','head to 0 1.17 -.03 0 -3 0 420')
        time.sleep(.55)
        for _ in range(3):
            q.xr('trigger r pull 120')
            time.sleep(.45)
    k=1.25 if big else 1
    _shoot(q,name,2.6,go,yaw=(200,188),back=(1.95*k,1.6*k),up=(-.3,-.08),at=(0,1.32 if big else 1.2,0),sway=.3)


def posse(q,*looks):
    """Quick draw: human, ghoul, super mutant, robot. One camera move, four bodies."""
    _ready(q)
    _travel(q,*HIGHWAY,0,17.7,MCCARRAN)
    q.go('player.SetGhost 1','player.SetAV Guns 100')
    for n in looks or ('0','7','2','16'):
        n=int(n)
        q.go('player.SetWeaponOut 0')
        q.change(n)
        _settle(q,17.7)
        if n in (0,7):_hero(q)
        time.sleep(1.5)
        q.pistol()
        _draw_take(q,'draw-'+{0:'human',7:'ghoul',2:'mutant',16:'robot'}.get(n,str(n)),big=n==2)


def tin_man(q,look='16'):
    """A robot walks into a gunfight. Its own eye, then the camera walking backwards in front of it."""
    _ready(q)
    _travel(q,*HIGHWAY,0,17.7,MCCARRAN)
    look=int(look)
    if q.expr('player.GetRace')!=q.expr(f'GetFormFromMod "FCPlayableRaces.esp" "{(0x800 if look<17 else 0x920)+16*0+(look-1)%16:06X}"'):q.change(look)
    _settle(q,17.7)
    q.go('player.SetGhost 1','player.SetAV Guns 100')
    refs=[]
    try:
        q.pistol()
        q.go('player.SetCurrentAmmoRounds 12')
        refs=_gang(q,((-110,520),(60,600),(210,560)),restrain=True)
        yaw=math.radians(q.expr('player.GetAngle Z'))
        def aim(n):
            x,y=[q.expr('player.GetPos '+k) for k in 'XY']
            dx,dy=[q.expr(GANG.format(n)+'GetPos '+k)-v for k,v in (('X',x),('Y',y))]
            return -math.degrees(math.atan2(dx*math.cos(yaw)-dy*math.sin(yaw),dx*math.sin(yaw)+dy*math.cos(yaw)))
        def fight(rounds):
            def go():
                # Let go only as the take starts, or they are on top of the camera.
                q.go(*(line for ref in refs for line in (ref+'.SetRestrained 0',ref+'.StartCombat player')))
                q.xr('stick l 0 .35')
                for n in range(len(refs)):
                    q.xr('hand l to grip -.24 .98 -.44 -10 55 -20 400')
                    for _ in range(rounds):
                        a=max(-34,min(34,aim(n)))
                        q.xr(f'head to 0 1.16 -.02 {a*.8:.1f} -5 0 170',f'hand r to grip {.065-math.sin(math.radians(a))*.48:.3f} 1.08 -.49 {a+1:.1f} 55 0 170')
                        time.sleep(.2)
                        q.xr('trigger r pull 120')
                        time.sleep(.3)
                q.xr('stick l 0 0')
            return go
        _shoot(q,'robot-eye',4,fight(2))
        print('Robot eye',[q.expr(GANG.format(i)+'GetAV Health') for i in range(len(refs))],q.expr('player.GetCurrentAmmoRounds'),flush=True)
        q.go('player.SetCurrentAmmoRounds 12')
        _shoot(q,'robot-walk',3.4,fight(2),yaw=(186,172),back=(2.6,2.2),up=(-.5,-.1),at=(0,1.1,0),sway=.4)
        print('Robot fight',[q.expr(GANG.format(i)+'GetAV Health') for i in range(len(refs))],flush=True)
    finally:
        q.xr('stick l 0 0','trigger r 0')
        _clear_gang(q,refs)


def grow(q):
    """The bulk: beside a real super mutant, from human size to full size. Level ground matters here."""
    _ready(q)
    _outside(q,17.4)
    q.go('player.MoveTo 0010636F -74 -913 58')
    time.sleep(4)
    q.change(0)
    _hero(q)      # His body turns what the Courier wears into mutant armour.
    q.change(2)
    _settle(q,17.7)
    ref=q.expr('player.PlaceAtMe (GetFormFromMod "Fallout3.esm" "027FB2") 1 95 3')
    if not isinstance(ref,str) or not ref.startswith('FF'):raise RuntimeError(ref)
    q.go('player.AuxVarSetRef "*_FCFilmBeast" '+ref,ref+'.SetRestrained 1')
    time.sleep(1.5)
    x,y,z=[q.expr('player.GetPos '+k) for k in 'XYZ']
    yaw=math.radians(q.expr('player.GetAngle Z'))
    q.go(f'{ref}.SetPosEx {x+math.cos(yaw)*100:.0f} {y-math.sin(yaw)*100:.0f} {z+8:.0f}',f'{ref}.SetAngle Z {math.degrees(yaw)%360:.0f}')
    try:
        # Any other scale has another owner, so the add-on leaves it alone until the take.
        q.go('PlayerRef.AuxVarSetFlt "_FCMutantSize" 0','player.SetScale 1.002')
        for _ in range(20):
            if q.expr('player.GetScale')<1.02:break
            time.sleep(.25)
        print('Small',q.expr('player.GetScale'),flush=True)
        q.xr('head pose 0 1.60 0 0 0 0','hand l grip pose -.34 .92 -.16 0 26 -8','hand r grip pose .34 .92 -.16 0 26 8')
        time.sleep(1)
        # The same slow push twice, on either side of the switch. The cut does the growing.
        same=dict(yaw=(190,182),back=(4.6,4.0),up=(-.7,-.6),at=(.45,1.35,0),sway=.2)
        def look():
            time.sleep(.3)
            q.xr('head to 0 1.62 0 -38 12 0 600')      # Up at the neighbour.
            time.sleep(1.4)
        _shoot(q,'mutant-small',3,look,**same)
        q.xr('head pose 0 1.60 0 0 0 0')
        # How long does the picture stand still when a player flips the switch?
        a,t=q.state(),time.monotonic()
        q.go('player.SetScale 1')
        gap=still=0
        last=a['frame'];mark=time.monotonic()
        while time.monotonic()-t<4:
            f=q.state().get('frame',last)
            if f!=last:
                gap=max(gap,time.monotonic()-mark)
                last,mark=f,time.monotonic()
            time.sleep(.01)
        print('Switch pause',round(gap,2),'s',flush=True)
        def flex():
            time.sleep(.2)
            q.xr('hand r to grip .52 1.52 -.12 -30 95 30 500','hand l to grip -.52 1.52 -.12 30 95 -30 500','head to 0 1.62 0 -14 6 0 600',
                 'grip l 1','grip r 1','trigger l 1','trigger r 1')
            time.sleep(2.6)
        _shoot(q,'mutant-big',3.5,flex,**same)
        print('Full',q.expr('player.GetScale'),flush=True)
    finally:
        q.xr('grip l 0','grip r 0','trigger l 0','trigger r 0')
        q.go(ref+'.Disable','PlayerRef.AuxVarErase "*_FCFilmBeast"')


def brute(q):
    """A full-size mutant with the gun that suits him."""
    _ready(q)
    _travel(q,*HIGHWAY,0,17.7,MCCARRAN)
    if q.expr('player.GetScale')<1.1:q.change(2)
    _settle(q,17.7)
    q.go('player.SetGhost 1','player.SetAV BigGuns 100','player.SetAV Guns 100','player.SetAV Strength 10')
    refs=[]
    try:
        gun,rounds='0000433F','0006B53D'          # Minigun, 5mm.
        for item,n in ((gun,1),(rounds,900)):
            if not q.expr('player.GetItemCount '+item):q.go(f'player.AddItem {item} {n} 1')
        q.xr('head pose 0 1.60 0 0 -6 0','hand r grip pose .24 1.0 -.30 0 50 0','hand l grip pose -.24 1.0 -.30 0 30 0')
        if q.expr('player.GetEquippedObject 5')!=gun or not q.expr('player.IsWeaponOut'):
            q.command('sc_weapons')
            q.command('sc_pick '+gun)
            time.sleep(3)
        print('Brute',q.expr('player.GetEquippedObject 5'),q.expr('player.IsWeaponOut'),q.expr('player.GetCurrentAmmoRounds'),q.expr('player.GetScale'),flush=True)
        if not q.expr('player.IsWeaponOut'):raise RuntimeError('No minigun in hand')
        q.xr('hand r grip pose .20 1.05 -.26 0 56 0','hand l grip pose -.02 1.02 -.62 -10 40 -40')
        for name,view in (('brute-eye',{}),('brute-side',dict(yaw=(42,20),back=(3.6,3.0),up=(-.1,.35),at=(0,1.4,0),sway=.4))):
            refs=_gang(q,((-190,620),(-50,700),(100,640),(230,720)),restrain=True)
            def hose():
                q.go(*(line for ref in refs for line in (ref+'.SetRestrained 0',ref+'.StartCombat player')))
                q.xr('trigger r 1')
                for a in (14,4,-8,-16,2):
                    q.xr(f'head to 0 1.60 0 {a*.8} -6 0 520',f'hand r to grip {.20-math.sin(math.radians(a))*.2:.3f} 1.05 -.26 {a} 57 0 520')
                    time.sleep(.55)
                q.xr('trigger r 0')
            _shoot(q,name,3,hose,**view)
            print('Brute',[q.expr(GANG.format(i)+'GetDead') for i in range(4)],q.expr('player.GetCurrentAmmoRounds'),flush=True)
            _clear_gang(q,refs)
            refs=[]
    finally:
        q.xr('trigger r 0')
        _clear_gang(q,refs)


# Open desert in the last light, the same place the Deathclaw was ridden.
DESERT=(-72500,2000,8600)


def gallop(q,*kinds):
    """Flat out across the desert: the rider's eye, then low beside the animal."""
    _ready(q)
    _travel(q,*DESERT,0,17.7)
    q.change(0)
    _hero(q)
    q.go('player.SetGhost 1','tdetect')
    for kind in kinds or ('bighorner','nightstalker','scorpion'):
        ref=_beast(q,MOUNTS[kind])
        q.go(ref+'.SetAV Aggression 0',ref+'.StopCombat')
        try:
            _climb(q,ref,kind!='bighorner')
            at=lambda:q.state('bighorner-state.json')['position']
            start=at()
            def eye():
                q.xr('stick l 0 1','head to .02 1.16 -.03 -5 -10 2 700')
                time.sleep(1.3)
                q.xr('stick r .3 0','head to -.02 1.13 -.03 9 -11 -3 600')
                time.sleep(.8)
                q.xr('stick r 0 0','head to 0 1.16 -.03 0 -8 0 700')
                time.sleep(.6)
            def wide():
                q.xr('stick l 0 1')
                time.sleep(2.8)
            try:
                _shoot(q,'ride-'+kind+'-eye',3,eye)
                _shoot(q,'ride-'+kind,3,wide,yaw=(222,150),back=(4.4,3.8),up=(-.7,-.1),at=(0,.8,0),sway=.6)
            finally:q.xr('stick l 0 0','stick r 0 0')
            moved=math.dist(start,at())
            print('Gallop',kind,round(moved),flush=True)
            if moved<200:raise RuntimeError((kind,'never left',moved))
        finally:_step_off(q)
        q.go(f'player.SetPosEx {DESERT[0]} {DESERT[1]} {DESERT[2]}')
        q.neutral()
        time.sleep(3)       # The rider's own heading has to settle before the next animal is lined up.
    q.go('tdetect')


def giddyup(q):
    """The wrist call, the pony landing and unfolding, then up and away."""
    _ready(q)
    pony=_tools(q,'buttercup_ride')
    with _sun(q,17.6):
        world='player.AuxVarGetRef "_FCButtercup"'
        if q.expr(world)=='00000000':
            pony['stage'](q)
            pony['deploy'](q)      # The first call loads her parts and drops frames. Film the second.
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
        _shoot(q,'pony-call',5.5,lambda:pony['deploy'](q))
        q.xr('stick l 0 0')
        pony['approach'](q)
        pony['mount'](q)
        try:
            def go():
                q.xr('stick l 0 1','head to .01 1.15 -.02 6 -12 0 900')
                time.sleep(3)
            _shoot(q,'pony-eye',3,go)
            _shoot(q,'pony-wide',3.4,go,yaw=(222,150),back=(4.2,3.4),up=(-.6,.1),at=(0,.8,0),sway=.5)
        finally:
            q.xr('stick l 0 0')
            time.sleep(.6)
            q.pose(f'btn b press {q.held(190)}',delay=1.4)
            q.check(LEASE,'00000000')


def big_friend(q,*only):
    """On the shoulders of Fawkes: the climb, the walk, and a drum solo on his head."""
    _ready(q)
    friend,drum=_tools(q,'fawkes_ride'),_tools(q,'fawkes_bongos')
    q.change(0)
    want=only or ('climb','walk','bongo')
    with _sun(q,17.2):
        friend['prepare'](q,True)
        for _ in range(4):       # Capital Wasteland radio notices arrive a few seconds apart.
            q.dismiss()
            time.sleep(1.5)
        climb=lambda:friend['mount'](q,release_fixture=True)
        if 'climb' in want:_shoot(q,'fawkes-climb',4,climb)
        else:climb()
        q.go('tcai','tdetect')
        q.dismiss()
        def beat():
            q.xr('grip l 0','grip r 0','head to 0 1.14 -.015 0 -58 0 400',drum['hands']('l',True,True,350),drum['hands']('r',True,True,350))
            time.sleep(.45)
            for i in range(12):
                side='lrlrllrlrlrl'[i]
                q.xr(drum['hands'](side,False,True,110))
                time.sleep(.15)
                q.xr(drum['hands'](side,True,True,150))
                time.sleep(.12)
        try:
            if 'walk' in want:
                _shoot(q,'fawkes-walk',3.4,lambda:(q.xr('stick l 0 .66'),time.sleep(3.2)),yaw=(216,190),back=(4.8,3.9),up=(-1.5,-.6),at=(0,.7,0),sway=.4)
                q.pose('stick l 0 0',delay=.6)
            if 'bongo' in want:
                q.check(LEASE,'0602D9CF')
                _shoot(q,'bongo-eye',4,beat)
                q.dismiss()
                _shoot(q,'bongo-wide',4,beat,yaw=(212,176),back=(3.5,3.0),up=(-.1,.15),at=(0,.95,0),sway=.35)
                q.check(LEASE,'0602D9CF')
        finally:
            q.xr('stick l 0 0')
            time.sleep(.6)
            q.pose(f'btn b press {q.held(210)}',delay=1.4)


def lamp_hunt(q):
    """The wrist lamp in the dark: the beam finds eyes in the graveyard."""
    _ready(q)
    _outside(q,23.6)
    _settle(q,23.6)
    q.change(0)
    _hero(q)
    q.command('sc_lamp_wrist')
    q.xr('hand l grip pose -.2 1.04 -.4 0 44 -7','head pose 0 1.16 0 0 -8 0')
    q.go('TogglePipBoyLight 1')      # The first switch-on and sweep build light and shadow data. Do that off camera.
    for turn in (-30,20,0):
        q.xr(f'hand l to grip -.2 1.08 -.42 {turn} 47 -7 500')
        time.sleep(.6)
    q.go('TogglePipBoyLight 0')
    time.sleep(.8)
    def sweep(outside):
        def move():
            time.sleep(.35)
            q.go('TogglePipBoyLight 1')
            for a,p,ms in ((-30,46,800),(20,48,1000),(0,47,700)):
                r=math.radians(a)
                q.xr(f'hand l to grip {-.2-.12*math.sin(r):.3f} 1.08 -.42 {a} {p} -7 {ms}')
                if not outside:q.xr(f'head to 0 1.16 -.01 {a*.6:.1f} {(p-48)*.5-5:.1f} {a*.04:.2f} {ms+60}')
                time.sleep(ms/1000+.04)
        return move
    try:
        _shoot(q,'lamp-eye',3.6,sweep(False))
        q.go('TogglePipBoyLight 0')
        _shoot(q,'lamp-crane',3.4,sweep(True),yaw=(208,160),back=(3.6,2.5),up=(-.2,.3),at=(0,1.15,0),sway=.4)
    finally:q.go('TogglePipBoyLight 0')


def my_shot(q,takes='pool-eye,pool-low',race='0'):
    """Your own shot: hands on the cue, bridge on the cloth, and the pack goes everywhere."""
    import importlib,pool_tracking
    importlib.reload(pool_tracking)
    from pool_tracking import prepare_stroke,RetryAddress
    _ready(q)
    q.xr('human off')      # A cue tip is placed to the millimetre.
    if ',' in takes:      # A fresh rack for every take.
        for name in takes.split(','):my_shot(q,name,race)
        return
    q.reset_fixture()
    q.change(int(race))
    cue='00004346'
    if not q.expr('player.GetItemCount '+cue):q.go(f'player.AddItem {cue} 1 1')
    q.go('player.MoveTo 00107D7B 187 0 -24','player.SetAngle Z 270')
    time.sleep(4)
    q.neutral()
    q.go('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 5')
    for _ in range(100):
        if q.state('pool-match-state.json').get('mode')==1:break
        time.sleep(.15)
    else:raise RuntimeError('No practice table')
    if not (q.expr('player.IsWeaponOut') and q.expr('player.GetEquippedObject 5')==cue):
        q.neutral()
        q.command('sc_weapons')      # Equip and draw through the wheel. The console alone leaves it holstered.
        q.command('sc_pick '+cue)
        time.sleep(2.2)
    if not q.state('pool-weapon.json').get('drawn'):raise RuntimeError('No cue in hand')
    say=lambda label,*a:print(label,str(a)[:160],flush=True) if label in ('Locked','Stroke','Address','Pack') else None
    views={'pool-eye':{},'pool-low':dict(yaw=(196,170),back=(1.9,1.5),up=(-.25,-.1),at=(0,1.0,-.75),sway=.25)}
    for name in takes.split(','):
        for _ in range(120):
            match=q.state('pool-match-state.json')
            if match and not any(match.get(k) for k in ('turn','moving','shotPending')):break
            time.sleep(.25)
        for attempt in (0,1,2,0):
            try:
                stroke=prepare_stroke(match,q.state,q.core,q.xr,q.ttr,False,True,True,attempt,say,paired=True,easy_release=True,aim_pack=True)
                break
            except RetryAddress:continue
        else:raise RuntimeError('No bridge')
        def go():
            stroke()
            time.sleep(1.6)
        try:_shoot(q,name,4.5,go,**views[name])
        finally:q.xr('trigger l 0','trigger r 0')
        if q.state('pool-match-state.json').get('shots',0)<=match['shots']:raise RuntimeError('No contact')
        q.neutral()


def body_checks(q,race='2'):
    """No film. Draw from the shoulder, put it away, then measure how far both hands reach, at this body's size."""
    _ready(q)
    _outside(q,17)
    q.change(int(race))
    _settle(q,17)
    print('Body',race,'scale',q.expr('player.GetScale'),flush=True)
    gun='0000434F'
    q.go(f'player.AddItem {gun} 1 1')
    q.neutral()
    q.command('sc_weapons')
    q.command('sc_pick '+gun)
    time.sleep(2.2)
    print('Wheel draw',q.expr('player.IsWeaponOut'),flush=True)
    for turn in range(3):
        q.xr('grip r .95');time.sleep(.22);q.xr('grip r 0');time.sleep(.22)
        q.go('player.SetWeaponOut 0')
        time.sleep(1.4)
        away=q.expr('player.IsWeaponOut')
        for height in (.95,1.10,1.25,1.45):
            q.xr('grip r 0',f'hand r grip pose .20 {height} .15 0 0 0')
            time.sleep(.35)
            q.xr('grip r 1')
            time.sleep(.75)
            if q.expr('player.IsWeaponOut'):break
        print('Shoulder',turn,'away',away,'drawn',q.expr('player.IsWeaponOut'),'at',height,flush=True)
    q.xr('grip r 0','hand r grip pose .32 .75 -.17 0 0 0')
    q.go('player.SetWeaponOut 0','player.UnequipItem '+gun)
    time.sleep(1.4)
    # Where the hands get to, from the feet up. A big body must still reach the ground.
    for label,head,hand in (('Ground','0 .95 -.25 0 -50 0','.06 .06 -.45 -60 0 0'),('Table','0 1.60 0 0 -10 0','.20 .95 -.45 0 0 0'),
                            ('Ahead','0 1.60 0 0 0 0','.15 1.35 -.65 0 0 0'),('High','0 1.60 0 0 20 0','.20 2.00 -.20 40 0 0')):
        q.xr(f'head pose {head}',f'hand l grip pose -{hand}',f'hand r grip pose {hand}')
        time.sleep(1)
        feet=[q.expr('player.GetPos '+k) for k in 'XYZ']
        for side,palm in zip('LR',q.core()['palms']):
            print(label,side,'ahead',round(math.hypot(palm[0]-feet[0],palm[1]-feet[1]),1),'height',round(palm[2]-feet[2],1),flush=True)
    q.neutral()


def lamp_bonus(q):
    """The hidden reel: the lamp on your head, and a cord with plenty of give."""
    _ready(q)
    _outside(q,18.6)
    _open_ground(q)
    q.change(0)
    _settle(q,18.6)
    _hero(q)
    q.go('player.SetWeaponOut 0')
    q.command('sc_lamp_head')
    q.xr('head pose 0 1.60 0 0 -10 0','hand l grip pose -.24 1.05 -.24 0 30 0','hand r grip pose .26 .95 -.2 0 30 0')
    q.go('TogglePipBoyLight 1')      # Warm the light up off camera, or the first take stutters.
    for turn in (26,-28,0):
        q.xr(f'head to 0 1.60 0 {turn} -10 0 500')
        time.sleep(.6)
    try:
        # The cord needs daylight behind it. Film it at dusk, close, from the Pip-Boy side.
        def stretch():
            for x,ms in (('-.46 1.46 -.62 0 60 0',650),('-.16 1.24 -.30 0 60 0',350),('-.50 .80 -.50 0 30 0',600),('-.60 1.66 -.20 40 90 0',600),('-.18 1.20 -.30 0 50 0',350)):
                q.xr(f'hand l to grip {x} {ms}')
                time.sleep(ms/1000+.22)
        q.xr('head to 0 1.60 0 0 -4 0 300')
        _shoot(q,'bonus-cord',4.4,stretch,yaw=(244,222),back=(1.15,1.0),up=(.05,.12),at=(-.1,1.5,-.12),sway=.12)
        def dance():
            for i in range(6):
                k=1 if i%2 else -1
                q.xr(f'head to {.05*k} 1.58 0 {16*k} -4 {10*k} 380',f'hand l to grip {-.42+.12*k} {1.45+.25*k} -.36 0 80 0 380',f'hand r to grip {.42+.12*k} {1.45-.25*k} -.36 0 80 0 380')
                time.sleep(.46)
        _shoot(q,'bonus-wide',4,dance,yaw=(208,172),back=(2.9,2.5),up=(-.3,.1),at=(0,1.05,0),sway=.3)
        q.go('TogglePipBoyLight 0')
        _settle(q,23.4)
        q.xr('head pose 0 1.60 0 0 -10 0','hand l grip pose -.24 1.05 -.24 0 30 0','hand r grip pose .26 .95 -.2 0 30 0')
        time.sleep(1)
        def look():
            time.sleep(.5)
            q.go('TogglePipBoyLight 1')
            time.sleep(.5)
            for a,p,ms in ((26,-6,800),(-28,-12,1100),(-10,16,900),(0,-8,800)):
                q.xr(f'head to 0 1.60 0 {a} {p} {a*.06:.1f} {ms}')
                time.sleep(ms/1000+.12)
        _shoot(q,'bonus-eye',5.5,look)
    finally:
        q.go('TogglePipBoyLight 0')
        q.command('sc_lamp_wrist')
        q.neutral()


def _city(q,name,args=''):
    return q.expr(f'Call (CompileScript "FilthyCasual/{name}.txt")'+args)


def _fort(q,hour=17.4):
    """The founded, walled outpost kept in the private profile. Shoot it last: it replaces the session's save."""
    if q.expr('aaaSettlementMainLogic.SettlementStarted')!=1:
        q.neutral()
        q.go('load FC_Watchpost')
        q.await_play()
        q.go('CloseAllMenus','player.SetWeaponOut 0')
        time.sleep(2)
        q.dismiss()
    guards=q.expr('aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"')
    print('Fort',q.expr('aaaSettlementMainLogic.SettlementStarted'),'guards',guards,q.expr('GetCurrentTime'),flush=True)
    if q.expr('aaaSettlementMainLogic.SettlementStarted')!=1:raise RuntimeError('No outpost')
    q.go('player.SetGhost 1')
    _clock(q,hour)
    return guards


def _face(q,want,close=12):
    """Turn with the stick until the player really faces `want`. A script turn does not always take."""
    off=lambda:(want-q.expr('player.GetAngle Z')+540)%360-180
    for _ in range(60):
        e=off()
        if abs(e)<=close:break
        q.pose(f'stick r {math.copysign(.95,e)} 0',delay=.35 if abs(e)>60 else .1)
        q.pose('stick r 0 0',delay=.3)
    e=off()
    print('Facing',round(want),'off by',round(e),flush=True)
    if abs(e)>max(25,close):raise RuntimeError(('Would not turn',want,e))
    return e


def _fort_way(q):
    """Compass heading and distance from the player to the middle of the outpost."""
    d=[q.expr('aaaSettlementMapMarker.GetPos '+i)-q.expr('player.GetPos '+i) for i in 'XY']
    return math.degrees(math.atan2(*d))%360,math.hypot(*d)


def _inside(q,x,y,angle,z=5410):
    q.go(f'player.SetPosEx {x} {y} {z}')
    time.sleep(2)
    q.go(f'player.SetAngle Z {angle}')
    time.sleep(1.5)
    q.dismiss()
    where(q)


def outpost(q):
    """The whole outpost from the air, then in through the gate past the guards."""
    _ready(q)
    _fort(q)
    _settle(q,17.4)
    _hero(q)
    _inside(q,-53000,-79080,0)
    way,far=_fort_way(q)
    print('Outpost',round(way),round(far),flush=True)
    _face(q,way)
    _shoot(q,'fort-air',5,_hold,yaw=(38,-22),back=(15,9),up=(8,3),at=(0,1.2,-10),tilt=0,sway=.3)
    def walk():
        q.xr('stick l 0 .9','head to .01 1.16 -.02 -6 -4 0 1100')
        time.sleep(2)
        q.xr('head to 0 1.15 -.02 8 -3 0 1200')
        time.sleep(1.9)
        q.xr('stick l 0 0')
    try:_shoot(q,'fort-gate',4,walk)
    finally:q.xr('stick l 0 0')


def build(q,palette='Shelters',piece='3D923B',x='-51045',y='-78192',asis=''):
    """Point, turn the plan, press, and there is a building."""
    _ready(q)
    _fort(q)
    if not asis:
        q.change(0)
        _hero(q)
    q.go('player.SetWeaponOut 0','set aaaWFBuildAnywhere to 1')      # Otherwise only near the well.
    _inside(q,float(x),float(y),0,5400)
    print('Race',q.expr('player.GetRace'),flush=True)
    if _city(q,'City/FreeMode',' 0')==0:_city(q,'City/FreeMode',' 1')
    print('Free mode on',flush=True)
    _city(q,'Forts/OpenCatalog')
    print('Catalogue open',flush=True)
    time.sleep(1.5)
    field=lambda:q.state('enclave-state.json')
    try:
        cat=int(q.expr(f'ListGetFormIndex FCCityFreePalettes FCCityFree{palette}'))
        i=int(q.expr(f'ListGetFormIndex FCCityFree{palette} FCCityPiece{piece}'))
        print('Plan',palette,cat,piece,i,_city(q,'City/FreeCatalog',f' 4 {cat}'),_city(q,'City/FreeCatalog',f' 3 {i}'),flush=True)
        if cat<0 or i<0:raise RuntimeError('No such plan')
        q.xr('head pose 0 1.14 0 0 -8 0','hand l grip pose -.12 1.0 -.4 -8 50 -8','hand r grip pose .25 .89 -.34 -8 55 4')
        q.pose('grip r 1',delay=.3)
        q.pose('stick r 0 .86',delay=2.3)
        q.pose('stick r 0 0','grip r 0',delay=.4)
        for yaw in (-8,20,-30,50,-65):
            for pitch in (66,55,42,30):
                q.pose(f'hand r to grip .25 .89 -.34 {yaw} {pitch} 4 300',delay=1)
                s=field()
                if s.get('stage')==2 and s.get('valid') and not s.get('held'):break
            else:continue
            break
        else:raise RuntimeError(('No level ground',field().get('supportReason')))
        print('Aim',yaw,pitch,s.get('point'),flush=True)
        q.pose(f'head to 0 1.14 0 {yaw*.7:.0f} -7 0 500',delay=.7)
        # The plan only follows the hand while the grip is held. Start wide, then carry it in and spin it.
        away=yaw+34 if yaw<=0 else yaw-34
        q.pose('grip r 1',delay=.3)
        q.pose(f'hand r to grip .25 .89 -.34 {away} {pitch-5} 4 500',f'head to 0 1.14 0 {away*.45:.0f} -6 0 500',delay=1.2)
        track=[];review=[]
        def place():
            time.sleep(.3)
            q.xr(f'hand r to grip .25 .89 -.34 {yaw} {pitch} 4 1700',f'head to 0 1.15 0 {yaw*.6:.0f} -6 0 1700','stick r .8 0')
            for _ in range(6):
                time.sleep(.3)
                track.append((field().get('point') or [0,0])[:2])
            q.xr('stick r 0 0')
            time.sleep(.25)
            q.xr('grip r 0')
            time.sleep(.5)
            q.xr(f'btn a press {180}')
            for _ in range(10):
                time.sleep(.15)
                if field().get('stage')==5:review.append(1);break
            time.sleep(.2)
            q.xr('trigger r 1')
            time.sleep(.2)
            q.xr('trigger r 0')
            time.sleep(1.4)
        _shoot(q,'build-eye',5.5,place)
        print('Plan moved',[[round(v) for v in t] for t in track],flush=True)
        print('Built',field().get('stage'),review,flush=True)
        if not review:raise RuntimeError('Nothing was built')
    finally:
        q.xr('grip r 0','stick r 0 0','trigger r 0')
        q.pose('btn b press 1300',delay=2)
        q.go('set aaaWFBuildAnywhere to 0')
    _shoot(q,'build-wide',3.5,_hold,yaw=(14,-16),back=(9,6.5),up=(.8,2.2),at=(-.6,1.4,-5),sway=.3)


def troops(q):
    """Three Enclave soldiers fall in and follow you out."""
    _ready(q)
    _fort(q)
    q.go('player.SetWeaponOut 0')
    _hero(q)
    _inside(q,-53000,-79250,180)
    q.go('set J3XVertibirdAIQuest.iActiveSquad to 1','set J3XAlphaSquadGlobalCommand to 0')
    n=q.expr('J3XVertibirdAIQuest.iAlphaUnits')
    refs=[]
    for i in range(3):
        refs.append(q.expr('player.PlaceAtMe (GetFormFromMod "EnclaveCommanderNV.esm" "034EBA") 1 180 1'))
        q.go(f'player.AuxVarSetRef "*_FCGang{i}" '+refs[-1])
        time.sleep(.5)
    time.sleep(3)
    print('Squad',refs,n,q.expr('J3XVertibirdAIQuest.iAlphaUnits'),flush=True)
    spots=lambda:[[q.expr(GANG.format(i)+'GetPos '+k) for k in 'XY'] for i in range(3)]
    a=spots()
    def march():
        q.xr('stick l 0 .75','head to 0 1.15 -.02 0 -3 0 600')
        time.sleep(4)
    try:
        _shoot(q,'troops-march',4.2,march,yaw=(196,164),back=(5.2,4.2),up=(-.6,.2),at=(0,1.1,.8),sway=.4)
        def look():
            q.xr('head to 0 1.15 0 60 -4 0 900')
            time.sleep(1.4)
            q.xr('head to 0 1.15 0 -55 -4 0 1300')
            time.sleep(1.6)
        _shoot(q,'troops-eye',3.2,look)
        b=spots()
        moved=[round(math.dist(p,r)) for p,r in zip(a,b)]
        print('Followed',moved,flush=True)
        if sum(m>100 for m in moved)<2:raise RuntimeError(('They stood still',moved))
    finally:
        q.xr('stick l 0 0')
        for i,ref in enumerate(refs):q.go(ref+'.Disable',f'PlayerRef.AuxVarErase "*_FCGang{i}"')


def heavy(q,row='5'):
    """Pull a heavy round out of the pack and throw it by hand at the raiders."""
    _ready(q)
    _travel(q,*HIGHWAY,0,17.7,MCCARRAN)
    q.change(0)
    _settle(q,17.7)
    _hero(q)
    # A ghost still feels a blast. The first try killed the Courier and reloaded the save.
    q.go('player.SetGhost 1','player.SetAV Health 6000','player.RestoreAV Health 6000','player.SetAV DamageResist 85')
    q.command('sc_throw_options 1 0')
    top=1.47 if row=='0' else 1.38
    refs=[]
    def toss():
        q.xr('hand r to grip .39 1.12 -.20 11 23 6 500','head to .012 1.15 .008 -2 -4 0 500')
        time.sleep(.6)
        q.xr(f'hand r to grip .28 {top} -.79 -4 -6 13 165','grip r squeeze 95','head to .006 1.15 -.02 1 -4 0 600')
        time.sleep(.21)
        q.xr('hand r to grip .25 .74 -.37 -9 52 0 720')
        time.sleep(2.2)
    def load():
        q.xr('hand r grip pose .21 .96 -.38 9 46 5','hand l grip pose -.24 .76 -.24 0 26 0','head pose 0 1.15 0 0 -5 0','grip r 1')
        q.command('sc_test_throw '+row)
        time.sleep(.9)
        print('Holding',q.core().get('nativeGrabHand'),flush=True)
        if q.core().get('nativeGrabHand')!=1:raise RuntimeError('No round in hand')
    try:
        if q.expr('player.GetAV Health')<4000:raise RuntimeError('Not tough enough')
        refs=_gang(q,((-70,640),(20,680),(110,640)),restrain=True)
        load()
        _shoot(q,'heavy-eye',3.3,toss)
        print('Heavy health',[q.expr(GANG.format(i)+'GetAV Health') for i in range(len(refs))],flush=True)
        _clear_gang(q,refs)
        refs=_gang(q,((-70,640),(20,680),(110,640)),restrain=True)
        load()
        _shoot(q,'heavy-wide',3.3,toss,yaw=(214,196),back=(3.6,3.0),up=(-.4,.1),at=(0,1.25,0),sway=.3)
    finally:
        q.xr('grip r 0')
        q.go('player.SetAV Health 200','player.SetAV DamageResist 0')
        _clear_gang(q,refs)
        q.command('sc_throw_options 0 0')


def pages(q):
    """The controls book, open in your hand, page after page."""
    _ready(q)
    _outside(q,16.9)
    q.change(0)
    _settle(q,16.9)
    item=q.core()['book']['form']
    if not item:raise RuntimeError('No book')
    ref=f'{item:08X}'
    if not q.expr('player.GetItemCount '+ref):q.go('player.AddItem '+ref+' 1 1')
    q.xr('head pose 0 1.11 0 0 -21 0','hand l grip pose -.28 .75 -.25 0 12 0','hand r grip pose .13 .81 -.39 -78.74 13.11 130.72')
    q.go('player.EquipItem '+ref,'player.SetWeaponOut 1')
    time.sleep(3)
    c=q.core()
    print('Book',c['book'],c.get('bookHoldingHand'),flush=True)
    if not c['book']['active']:raise RuntimeError('Book closed')
    right=c.get('bookHoldingHand')==1
    q.pose('hand r to grip .16 .84 -.42 -78.74 13.11 130.72 700' if right else 'hand l to grip -.16 .84 -.42 78.74 13.11 -130.72 700',delay=.9)
    first=c['book'].get('page')
    def leaf():
        for n in range(3):
            q.xr('trigger r .94')
            time.sleep(.24)
            q.xr('trigger r 0',f'head to {.02-.015*n:.3f} 1.11 -.02 {3-2*n} -24 0 700')
            time.sleep(.95)
    _shoot(q,'book-eye',4,leaf)
    print('Pages',first,q.core()['book'].get('page'),flush=True)
    q.pose('btn b press 180',delay=1.5)


def eyebot(q):
    """Send the Eyebot up off your wrist, then watch it hover from the ground."""
    import field_parity
    _ready(q)
    _outside(q,17.2)
    q.change(0)
    _settle(q,17.2)
    _hero(q)
    q.go('player.SetWeaponOut 0')
    q.neutral()
    (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
    field_parity.raise_wrist(q.xr)
    print('Shortcut',field_parity.enter_quick(q.xr,q.state,q.pid,True),flush=True)
    q.device(7126)
    try:
        def launch():
            q.device(7102)
            q.xr('head to 0 1.12 0 2 -14 0 900','hand r to grip .28 .76 -.22 0 -10 0 800')
            time.sleep(.7)
            q.xr('stick l 0 .35','trigger l .5')
            time.sleep(1.5)
            q.xr('stick l .3 .1','trigger l 0','stick r -.3 0')
            time.sleep(1.4)
            q.xr('stick l 0 0','stick r 0 0')
        _shoot(q,'eyebot-eye',5,launch)
        q.device(7103)
        print('Eyebot',q.state('eyebot-arm-state.json').get('state'),str(q.state('eyebot-wrist-drive.json'))[:300],flush=True)
        _shoot(q,'eyebot-wide',3.5,_hold,yaw=(226,170),back=(4.2,3.4),up=(-.6,.1),at=(0,1.5,-1),sway=.4)
    finally:
        q.xr('stick l 0 0','stick r 0 0','trigger l 0')
        q.device(7109)
        time.sleep(.8)
        q.pose('trigger l .99',delay=.15)      # Leave the wrist page the way a player does.
        q.pose('trigger l 0',delay=.6)
        if q.expr('GetActiveMenuMode'):q.go('CloseAllMenus')
        q.neutral()


def crew(q):
    """Sunny rides shotgun and Rex takes the back seat."""
    import field_parity
    _ready(q)
    _travel(q,*HIGHWAY,0,18.2,MCCARRAN)
    q.change(0)
    _hero(q)
    q.go('player.SetGhost 1')
    if True:
        q.go('player.SetWeaponOut 0')      # The wrist shortcut needs empty hands.
        time.sleep(1.8)
        q.neutral()
        (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
        field_parity.raise_wrist(q.xr)
        field_parity.enter_quick(q.xr,q.state,q.pid,True)
        q.device(7155)
        p=q.state('wrist-settings-state.json')
        i=p['labels'].index('Bring companions')
        for _ in range(i//7-p['selected']//7):q.device(7118)
        if p['values'][i]!='ON':q.device((7120,7121,7122,7123,7124,7145,7146)[i%7])
        time.sleep(.6)
        p=q.state('wrist-settings-state.json')
        print('Bring companions',p['values'][p['labels'].index('Bring companions')],flush=True)
        q.pose('trigger l .99',delay=.15)      # The player's own way out. It also ends the wrist page.
        q.pose('trigger l 0',delay=.5)
        if q.expr('GetActiveMenuMode'):q.go('CloseAllMenus')
        q.neutral()
        time.sleep(1)
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS["jeep"]}") 1 240 0')
    if not isinstance(car,str) or not car.startswith('FF'):raise RuntimeError(car)
    time.sleep(1.5)
    q.go(car+'.SetAngle Z 0',car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000')
    import pilot_motion
    q.go(f'SunnyRef.MoveTo {car} -310 0 0','SunnyRef.SetPlayerTeammate 1',f'RexRef.MoveTo {car} 310 0 0','RexRef.SetPlayerTeammate 1')
    pilot_motion.hire_dog(q.ttr,q.expr)
    time.sleep(2)
    q.go(car+'.Activate player 1')
    for _ in range(40):
        time.sleep(.5)
        if q.state('ground-radio.json'):break
    else:raise RuntimeError('Never took the seat')
    q.pose('head pose 0 1.17 .03 0 -12 0',delay=6)
    riders=q.state('companion-seating.json').get('riders',[])
    print('Riders',[(hex(r.get('ref',0)),r.get('seated')) for r in riders],flush=True)
    if not riders:raise RuntimeError('Nobody aboard')
    try:
        a=q.state('road-motion.json')
        def glance():
            q.xr('trigger r .8','head to 0 1.18 .02 0 -8 0 500')
            time.sleep(1)
            q.xr('head to .02 1.17 .03 -62 -8 -2 600')
            time.sleep(1.5)
            q.xr('head to 0 1.18 .02 0 -8 0 500')
            time.sleep(.9)
        _shoot(q,'crew-eye',4,glance)
        def on():
            q.xr('trigger r .8')
            time.sleep(3)
        _shoot(q,'crew-wide',3.4,on,yaw=(200,150),back=(6.4,5.2),up=(.1,.6),at=(0,.9,0),sway=.5)
        b=q.state('road-motion.json')
        print('Crew drove',round(math.hypot(a['x']-b['x'],a['y']-b['y'])),flush=True)
    finally:
        q.xr('trigger r 0','trigger l 1')
        time.sleep(2)
        q.xr('trigger l 0')
        q.pose(f'btn b press {q.held(340)}',delay=3.2)
        q.go('SunnyRef.SetPlayerTeammate 0','RexRef.SetPlayerTeammate 0',car+'.Disable',car+'.MarkForDelete')


def waste(q,region='2'):
    """The Long Haul from the air. Needs a session opened with --the-long-haul."""
    _ready(q)
    m=int(q.expr('GetModIndex "FCTheLongHaul.esp"'))
    if not 0<m<255:raise RuntimeError('Open the session with --the-long-haul')
    r=int(region)
    q.go(f'player.MoveTo {(m<<24)|(r<<16)|8:08X} 0 136 11')
    time.sleep(6)
    q.go(f'fw FCWR{r}Sky')
    _clock(q,17.4)
    time.sleep(2)
    q.dismiss()
    where(q)
    q.change(0)
    _hero(q)
    q.go('player.SetGhost 1')
    _shoot(q,f'waste-{r}-air',5,_hold,yaw=(206,160),back=(34,20),up=(20,8),at=(0,1.2,0),sway=.3)
    def walk():
        q.xr('stick l 0 .8','head to 0 1.16 -.02 8 -2 0 1500')
        time.sleep(3)
        q.xr('stick l 0 0')
    try:_shoot(q,f'waste-{r}-eye',3.4,walk)
    finally:q.xr('stick l 0 0')

def _still(q,name,yaw=None,back=9,up=4):
    """One frame out of a short take. The take itself is not kept."""
    import subprocess
    try:_shoot(q,'check-'+name,1,_wait(1),yaw=yaw,back=back,up=up,at=(0,1.2,0),sway=0,sound=False)
    except RuntimeError as e:
        print('No picture',name,e,flush=True)
        return
    clip=q.root/'work/race-showcase/shots'/f'check-{name}.mp4'
    out=q.root/'work/eye-review'
    out.mkdir(exist_ok=True)
    try:subprocess.run(['ffmpeg','-v','error','-y','-ss','0.5','-i',str(clip),'-frames:v','1','-q:v','3',str(out/f'{name}.jpg')],check=True)
    finally:
        for f in clip.parent.glob(clip.stem+'.*'):f.unlink(missing_ok=True)
    print('Picture',name,flush=True)


def world(q,key='FCF1',*stops):
    """An optional world: `gates` walks the whole way through its four gates, a ref name or x,y looks round there."""
    _ready(q)
    q.go('player.SetGhost 1')
    here=lambda:[q.expr('player.GetInWorldspace '+w) for w in ('FCWR1',key+'Road',key)]
    for stop in stops:
        if stop=='gates':
            q.go(f'player.MoveTo {key}Gate1Home')
            time.sleep(7)
            print('In Sandy Valley',here(),flush=True)
            for n in (1,3,4,2):
                q.go(f'player.MoveTo {key}Gate{n}Walk 90 0 0')
                time.sleep(4)
                before=here()
                q.go(f'{key}Gate{n}Walk.Activate player 1')
                for _ in range(40):
                    time.sleep(.5)
                    if q.expr('GetActiveMenuMode')==1001:
                        print('A message at gate',n,flush=True)
                        q.dismiss()
                        continue
                    if here()!=before and not q.expr('GetGlobalValue FCWLock'):break
                print('Gate',n,before,'to',here(),'trip',q.expr(f'GetGlobalValue {key}Trip'),'slide',q.expr(f'GetGlobalValue {key}Slide'),
                      'spots',[int(q.expr(f'GetGlobalValue {key}Spot{i}')) for i in range(8)],flush=True)
            continue
        name=stop.split('@')[0]
        turn=float(stop.split('@')[1]) if '@' in stop else 0
        if ',' in name:
            x,y,z=name.split(',')
            _spot(q,float(x),float(y),float(z))
        else:q.go(f'player.MoveTo {name} 0 0 60')
        time.sleep(6)
        q.go(f'player.SetAngle Z {turn}')
        _clock(q,15.5)
        time.sleep(1)
        q.dismiss()
        where(q)
        label=(key+'-'+name.replace(key,'').replace(',','_').replace('.','').replace('-','m')).lower().strip('-')
        _still(q,label+'-eye')
        _still(q,label+'-air',yaw=turn+150,back=26,up=13)

def stroll(q,mark,hour,*stops):
    """Walk a few steps in the headset view. Stops are name:x:y:heading beside the town marker."""
    _ready(q)
    q.go('player.SetGhost 1')
    key=mark.split('Mark')[0]
    for n,stop in enumerate(stops):
        name,x,y,h=stop.split(':')
        if not n:
            if q.expr(f'player.GetDistance {mark}')>20000:
                q.go(f'player.MoveTo {mark} 0 0 60')
                time.sleep(5)
            _clock(q,float(hour))
        z=q.expr(f'{mark}.GetPos Z')+40
        _spot(q,float(x),float(y),z)  # A plain jump leaves far towers as their stand-ins.
        time.sleep(9)  # Towers come in last.
        q.go(f'player.SetAngle Z {h}')
        time.sleep(1.5)
        _face(q,float(h),4)
        q.dismiss()
        where(q)
        def walk():
            q.xr('stick l 0 .55','head to .02 1.16 0 14 -1 0 2600')
            time.sleep(2.8)
            q.xr('head to -.02 1.15 0 -12 1 0 2800')
            time.sleep(2.7)
            q.xr('stick l 0 0')
        try:_shoot(q,f'{key.lower()}-{name}',6,walk)
        finally:q.xr('stick l 0 0','head to 0 1.15 0 0 0 0 200')


def town(q,mark,hour,*stops):
    """In the headset, hands up and in use. Stops are take:name:x:y:heading[:extra] near a town marker.

    walk   pistol in hand, a few steps through the street
    wrist  the pistol goes down and the Wrist-Boy comes up, lit, with its pages turning
    fight  what lives out here comes at the player (extra: its base form)
    """
    import field_parity
    _ready(q)
    q.go('player.SetGhost 1','player.SetAV Guns 100')
    key=mark.split('Mark')[0].lower()
    if not q.expr(f'player.GetInSameCell {mark}'):
        q.go(f'player.MoveTo {mark} 0 0 60')
        time.sleep(5)
    _clock(q,float(hour))
    for stop in stops:
        take,name,x,y,h,*extra=stop.split(':')
        q.neutral()
        z=q.expr(f'{mark}.GetPos Z')+40
        if math.hypot(q.expr('player.GetPos X')-float(x),q.expr('player.GetPos Y')-float(y))>6000:_spot(q,float(x),float(y),z)
        else:
            q.go(f'player.SetPosEx {x} {y} {z:.0f}')
            time.sleep(1.5)
        q.go(f'player.SetAngle Z {h}')
        time.sleep(1.5)
        _face(q,float(h),6)
        q.dismiss()
        print('Take',take,name,'at',[round(q.expr('player.GetPos '+k)) for k in 'XYZ'],flush=True)
        clip=f'{key}-{take}-{name}'
        if take=='wrist':
            q.go('player.SetWeaponOut 0')
            time.sleep(1.2)
            (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
            field_parity.raise_wrist(q.xr)
            print('Shortcut',field_parity.enter_quick(q.xr,q.state,q.pid,True),flush=True)
            q.xr('head to 0 1.13 .02 5 -20 0 950','hand l to grip .145 1.035 -.455 -137.95 19.6 -167.1 1050','hand r to grip .32 .72 -.24 5 36 9 950')
            time.sleep(1.35)
            def pages():
                time.sleep(.8)
                q.xr('hand l to grip .16 1.045 -.36 -137.95 19.6 -167.1 800','head to 0 1.11 0 6 -29 0 800')
                for tab in (7151,7153,7155):
                    q.go(f'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{tab})')
                    time.sleep(.95)
                q.xr('head to 0 1.15 .02 0 -8 0 800','hand l to grip .10 .95 -.42 -137.95 19.6 -167.1 900')
                time.sleep(1)
            try:_shoot(q,clip,6,pages)
            finally:
                q.pose('trigger l .99',delay=.15)
                q.pose('trigger l 0',delay=.6)
                if q.expr('GetActiveMenuMode'):q.go('CloseAllMenus')
                q.neutral()
            continue
        if not q.expr('player.GetItemCount 0000434F'):q.go('player.AddItem 0000434F 1 1')
        q.pistol()
        q.go('player.SetCurrentAmmoRounds 12')
        if take=='walk':
            def walk():
                q.xr('stick l 0 .5','head to .02 1.16 0 13 -5 0 2300')
                time.sleep(2.1)
                q.xr('stick l 0 .18','head to -.02 1.15 0 -11 -4 0 2600','hand r to grip .12 1.03 -.48 -6 40 0 1200')
                time.sleep(2.7)
                q.xr('stick l 0 0')
            try:_shoot(q,clip,6,walk)
            finally:q.xr('stick l 0 0')
        elif take=='fight':
            base=(extra or ['0003A6FC'])[0]
            refs,shots=[],[]
            low=float((extra+['','',''])[2] or .55)  # Height to aim for, in metres.
            try:
                near=float((extra+['',''])[1] or 900)/900  # Nothing out there can walk to you until the land has paths.
                refs=_gang(q,((-190*near**.5,900*near),(40,1050*near),(230*near**.5,960*near)),bases=(base,),restrain=True)
                here=[q.expr('player.GetPos '+k) for k in 'XY']
                yaw=math.radians(q.expr('player.GetAngle Z'))
                q.go(*(line for ref in refs for line in (ref+'.SetAV Confidence 4',ref+'.SetAV Aggression 3',ref+'.StartCombat player')))
                def go():
                    q.go(*(ref+'.SetRestrained 0' for ref in refs))
                    end=time.monotonic()+6.3
                    n=0
                    while time.monotonic()<end and n<len(refs):
                        # They run. Look where this one is now, bring the sights over, and fire twice.
                        dx,dy=[q.expr(GANG.format(n)+'GetPos '+k)-v for k,v in zip('XY',here)]
                        a=max(-50,min(50,-math.degrees(math.atan2(dx*math.cos(yaw)-dy*math.sin(yaw),dx*math.sin(yaw)+dy*math.cos(yaw)))))
                        metres=max(1,math.hypot(dx,dy)/70)
                        down=math.degrees(math.atan((1.07-low)/metres))
                        q.xr(f'head to 0 1.16 -.02 {a*.7:.1f} {-9-down*.6:.1f} 0 110',f'hand r to grip {.065-math.sin(math.radians(a))*.48:.3f} 1.07 -.49 {a+.6:.1f} {57-down:.1f} 0 90')
                        time.sleep(.12)
                        for _ in range(2):
                            q.xr('trigger r pull 80')
                            time.sleep(.17)
                        shots.append((n,round(a),round(metres,1)))
                        if q.expr(GANG.format(n)+'GetDead'):n+=1
                _shoot(q,clip,7,go)
                print('Fight',shots,[(q.expr(GANG.format(i)+'GetDead'),q.expr(GANG.format(i)+'GetAV Health')) for i in range(len(refs))],flush=True)
            finally:
                q.xr('trigger r 0')
                _clear_gang(q,refs)
        else:raise ValueError(take)

def crossing(q,key='FCF2',gate='1',kind='roadster'):
    """Drive a real car up to a gate and out the other side, hands on the wheel the whole way."""
    _ready(q)
    # One arrives in Sandy Valley on the town's own road; to leave again one has to turn up the gate's road first, so start the car there.
    lane=gate=='1';back=-1700 if key=='FCF1' else 1700
    q.go('player.SetGhost 1',f'player.MoveTo {key}Gate1 260 {back} 60' if lane else f'player.MoveTo {key}Gate{gate}Home 260 0 0')
    time.sleep(6)
    q.dismiss()
    _clock(q,14.5)
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    heading=q.expr(f'{key}Gate{gate}.GetAngle Z')
    car=q.expr(f'{key}Gate{gate}{"" if lane else "Home"}.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 {"1700 1" if lane else "0 0"}')
    if not isinstance(car,str) or not car.startswith('FF'):raise RuntimeError(car)
    time.sleep(1.5)
    q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000','player.AuxVarSetRef "*_FCFilmCar" '+car)
    turned=lambda:q.expr('(player.AuxVarGetRef "*_FCFilmCar").GetAngle Z')
    for _ in range(8):
        q.go(f'{car}.SetAngle Z {heading}')
        time.sleep(1)
        if abs((turned()-heading+180)%360-180)<8:break
    else:raise RuntimeError(('The car never turned to the gate',heading,turned()))
    q.go('player.AuxVarSetRef "*_FCFilmCar" '+car,car+'.Activate player 1')
    for _ in range(40):
        time.sleep(.5)
        if q.state('ground-radio.json'):break
    else:raise RuntimeError(('Never took the seat',q.expr('GetActiveMenuMode'),q.expr(f'player.GetDistance {car}'),q.expr('player.GetInWorldspace '+key+'Road')))
    it='(player.AuxVarGetRef "*_FCFilmCar").'
    def told(e):
        # For a moment between two worlds the car is in neither, and there is nobody to ask.
        for _ in range(12):
            try:return q.expr(e)
            except RuntimeError as x:
                if 'No expression' not in str(x):raise
                time.sleep(.6)
        raise RuntimeError(('Nobody answered',e))
    worlds=('FCWR1','FCF1Road','FCF1','FCF2Road','FCF2')
    def here():
        # No answer to any of them means the change is still going on.
        for _ in range(12):
            for w in worlds:
                if told('player.GetInWorldspace '+w):return w
            time.sleep(.6)
        return 'nowhere'
    say=lambda tag:print('Crossing',key,gate,tag,here(),{k:told(e) for k,e in (('driving',it+'GetVariable "Driving"'),('car heading',it+'GetAngle Z'),('car in',it+f'GetInWorldspace {here()}'),
        ('to gate',it+f'GetDistance {key}Gate{gate}'),('x',it+'GetPos X'),('y',it+'GetPos Y'),('z',it+'GetPos Z'))},flush=True)
    q.pose('head pose 0 1.17 .03 0 -14 0',delay=6)
    began='FCWR1' if lane else here()
    say('seated')
    try:
        q.xr('trigger r .75')
        for n in range(24):
            time.sleep(.5)
            if n%4==1:say(f'{n/2:.0f} s')
            if q.expr('GetActiveMenuMode')==1001:q.dismiss()
            if here()!=began:break
        else:raise RuntimeError('The gate never took the car')
        for _ in range(30):
            time.sleep(.5)
            if q.expr('GetActiveMenuMode')==1001:q.dismiss()
            elif not q.expr('GetGlobalValue FCWLock'):break
        q.dismiss()
        time.sleep(1.5)
        say('across')
        time.sleep(3)
        say('and on')
        if here()!={'1':key+'Road','3':key,'4':key+'Road','2':'FCWR1'}[gate]:raise RuntimeError(('The car ended up somewhere else',here()))
        q.snap(f'crossing-{key}-{gate}'.lower()) if hasattr(q,'snap') else None
    finally:
        q.xr('trigger r 0','trigger l 1')
        time.sleep(2)
        q.xr('trigger l 0')
        q.pose(f'btn b press {q.held(340)}',delay=3.2)
        say('out')
        q.go(car+'.Disable',car+'.MarkForDelete')


def chart(q,key='FCF2',goal='',label='map'):
    """Open the real Pip-Boy map of an optional world, see the player on it, and fast travel to a town on it."""
    import wastes.classic.chart as C
    _ready(q)
    get=lambda e:q.expr(e)
    if not get(f'player.GetInWorldspace {key}'):
        q.go('player.SetGhost 1',f'player.MoveTo {key}Mark03 0 0 60')
        time.sleep(8)
        q.dismiss()
    def ui(path):return get('GetUIFloat "MapMenu/GLOW_BRANCH/MM_MainRect/'+path+'"')
    for _ in range(8):
        now=get('GetActiveMenuMode')
        print('Page',now,flush=True)
        if now==1023:break
        if now==1001:q.dismiss()
        elif now==0:
            q.go('TogglePipBoy 1002')
            # Asked again too soon it only closes what was about to open.
            for _ in range(6):
                time.sleep(.5)
                if get('GetActiveMenuMode'):break
            else:
                # A known fault under these tests: it can refuse until something else has been open. See `jam`.
                print('The Pip-Boy refused',flush=True)
                q.pose(f'btn b press {q.held(340)}',delay=1.5)
                q.pose(f'btn b press {q.held(160)}',delay=1.5)
        else:
            q.xr('trigger r .99')
            time.sleep(.3)
            q.xr('grip r 1')
            time.sleep(.24)
            q.xr('grip r 0')
            time.sleep(.4)
            q.xr('trigger r 0')
            time.sleep(.6)
    else:raise RuntimeError(('No Data page',get('GetActiveMenuMode')))
    for _ in range(6):
        if ui('MM_WorldMap_ClipWindow/visible')==1:break
        q.xr('grip r 1')
        time.sleep(.27)
        q.xr('grip r 0')
        time.sleep(.75)
    print('Map',ui('visible'),ui('MM_WorldMap_ClipWindow/visible'),[ui('MM_WorldMap_ClipWindow/MM_WorldMap_ParentImage/'+k) for k in ('width','height','x','y')],
          'cursor',[ui('MM_WorldMap_ClipWindow/MM_WorldMapCursor/_'+k) for k in 'xy'],'player',[get('player.GetPos '+k) for k in 'XY'],flush=True)
    q.xr('head to 0 1.6 0 0 -14 0 300')
    time.sleep(.6)
    from pathlib import Path
    out=Path(q.root)/'work/eye-review'/(label+'.jpg')
    if not goal:
        _still(q,label+'-open')
        return
    # Slide the map under its frame with the stick until the town is in it, then travel the way a player does.
    q.go(f'ShowMap {goal} 1')
    sheet='MM_WorldMap_ClipWindow/MM_WorldMap_ParentImage/'
    me=[ui('MM_WorldMap_ClipWindow/MM_WorldMapCursor/_'+k)*1024 for k in 'xy']
    here=[get('player.GetPos '+k) for k in 'XY']
    there=[get(f'{goal}.GetPos '+k) for k in 'XY']
    from wastes.classic.source import Land,PX
    from wastes.classic.ground import CELL
    land=Land('fallout-1' if key.startswith('FCF1') else 'fallout-2')
    class Sheet:hx=math.ceil(land.width*PX/2/CELL)+1;hy=math.ceil(land.height*PX/2/CELL)+1
    paper=C.paper(Sheet)
    at,to=([1024*v for v in paper.cursor(*p)] for p in (here,there))
    print('Player on the map',[round(v) for v in me],'expected',[round(v) for v in at],'going to',[round(v) for v in to],flush=True)
    if max(abs(a-b) for a,b in zip(me,at))>2:raise RuntimeError('The map is not where the land is')
    # The stick is quick here. Every time an axis goes past its mark, its next push is half as long.
    long,was=[.16,.16],[0,0]
    for n in range(80):
        off=[(427.5,250.)[i]-to[i]*ui(sheet+'width')/1024-ui(sheet+'xy'[i]) for i in (0,1)]
        if max(map(abs,off))<9:break
        i=0 if abs(off[0])>=9 else 1
        if was[i]*off[i]<0:long[i]=max(.012,long[i]*.5)
        was[i]=off[i]
        v=math.copysign(.45,off[i])
        q.xr(f'stick r {-v:.2f} 0' if i==0 else f'stick r 0 {v:.2f}')
        time.sleep(long[i])
        q.xr('stick r 0 0')
        time.sleep(.12)
    print('Town in the frame at size',ui(sheet+'width'),'after',n,'pushes, off by',[round(v,1) for v in off],flush=True)
    _still(q,label+'-town')
    before,hour=get('GetPCMiscStat "Locations Discovered"') if False else 0,get('GameHour')
    ways=(('A',f'btn a press {q.held(160)}'),('trigger',f'trigger r pull {q.held(160)}'),('X',f'btn x press {q.held(160)}'),('stick',f'click r press {q.held(160)}'))
    for name,way in ways:
        try:q.pose(way,delay=1.4)
        except Exception as e:
            print('Cannot press',name,e,flush=True)
            continue
        now=get('GetActiveMenuMode')
        print('Asked with',name,now,'question',ui('../../MapMenu/visible') if False else '',flush=True)
        if now!=1023:break
    _still(q,label+'-ask')
    if get('GetActiveMenuMode')==1001:q.pose(f'btn a press {q.held(160)}',delay=1)
    for _ in range(60):
        time.sleep(.5)
        # The map stays up after arriving. Putting it away is the player's.
        if get(f'player.GetDistance {goal}')<6000:break
    else:raise RuntimeError(('Did not travel',get('GetActiveMenuMode'),get(f'player.GetDistance {goal}')))
    print('Fast travelled to',goal,'distance',round(get(f'player.GetDistance {goal}')),'hours passed',round((get('GameHour')-hour)%24,2),flush=True)
    time.sleep(3)
    _shut(q)
    _still(q,label+'-there')


def jam(q):
    """Which step leaves the Pip-Boy refusing to open? Tries it after each one."""
    def opens(what):
        q.go('TogglePipBoy 1002')
        time.sleep(1.8)
        mode=q.expr('GetActiveMenuMode')
        print('Pip-Boy after',what,mode,flush=True)
        if mode in (1002,1003,1023):_shut(q)
        return bool(mode)
    _ready(q)
    if not opens('nothing'):return
    here=[q.expr('player.GetPos '+c) for c in 'XYZ']
    steps=(('ghost and weapon away',lambda:q.go('player.SetGhost 1','player.SetWeaponOut 0')),('hands down',lambda:q.pose('head pose 0 1.62 0 0 5 0','hand l grip pose -.4 .7 0 0 0 0','hand r grip pose .4 .7 0 0 0 0',delay=.8)),
      ('turn',lambda:_face(q,(q.expr('player.GetAngle Z')+90)%360,4)),('clock',lambda:_clock(q,(q.expr('GetCurrentTime')+1)%24)),('spot',lambda:_spot(q,here[0]+300,here[1],here[2]+100)),('steady',lambda:_steady(q)),
      ('take',lambda:_still(q,'jam')),('dismiss',q.dismiss),('a mark',lambda:q.go('player.MoveTo FCF1Mark10 0 0 60') or time.sleep(7)),('take there',lambda:_still(q,'jam')))
    for name,step in steps:
        step()
        if not opens(name):return


def _spot(q,x,y,z):
    """Goes to a place through a marker. A plain position change into squares not yet loaded leaves their ground out."""
    for _ in range(3):
        spot=q.expr('player.PlaceAtMe 0000003B 1 0 0')
        q.go('player.AuxVarSetRef "*_FCStand" '+spot,f'{spot}.SetPosEx {x:.0f} {y:.0f} {z:.0f}')
        time.sleep(.3)
        q.go(f'player.MoveTo {spot}')
        time.sleep(5)
        got=[q.expr('player.GetPos '+k) for k in 'XYZ']
        q.go(spot+'.Disable')
        if math.hypot(got[0]-x,got[1]-y)<300:return got
        print('Moved elsewhere',got,'wanted',x,y,flush=True)
    raise RuntimeError('The player did not reach the place')

def stand(q,mark,hour,*stops):
    """Quick looks before filming: name:x:y:heading, one picture each from the eye."""
    _ready(q)
    q.go('player.SetGhost 1')
    if not q.expr(f'player.GetInSameCell {mark}'):
        q.go(f'player.MoveTo {mark} 0 0 60')
        time.sleep(5)
    _clock(q,float(hour))
    for stop in stops:
        name,x,y,h,*up=stop.split(':')  # up: that many units higher, to come down on a roof
        z=q.expr(f'{mark}.GetPos Z')+float((up or [40])[0])
        _spot(q,float(x),float(y),z)
        q.go(f'player.SetAngle Z {h}')
        time.sleep(1.8)
        _face(q,float(h),6)
        q.dismiss()
        _still(q,name)

def classic(q,mark,hour='15'):
    """The old Pip-Boy pages on the wrist: turn through them by grip, open an automap, rest an hour, and read each back."""
    import field_parity
    _ready(q)
    q.go('player.SetGhost 1')
    if not q.expr(f'player.GetInSameCell {mark}'):
        q.go(f'player.MoveTo {mark} 0 0 60')
        time.sleep(6)
    _clock(q,float(hour))
    q.dismiss()
    q.go('player.SetWeaponOut 0')
    path=q.session/'classic-pip.txt'
    path.unlink(missing_ok=True)
    def page():
        time.sleep(.9)
        got=path.read_text(encoding='latin1').strip().split('|') if path.is_file() else None
        print('Pip-Boy',got,flush=True)
        return got
    (q.session/'wrist-settings-state.json').unlink(missing_ok=True)
    field_parity.raise_wrist(q.xr)
    print('Shortcut',field_parity.enter_quick(q.xr,q.state,q.pid,True),flush=True)
    q.xr('head to 0 1.11 0 6 -29 0 700','hand l to grip .16 1.045 -.36 -137.95 19.6 -167.1 700','hand r to grip .34 .80 -.20 5 36 9 700')
    label=mark.split('Mark')[0].lower()+'-pip'
    first=page()
    _still(q,label+'-status')
    def press(what,settle=.5):
        # The other hand comes to the wrist to work it, and leaves the screen clear for the picture.
        q.xr('hand r to grip -.045 .96 -.28 0 -15 0 260')
        time.sleep(.42)
        q.xr(*what)
        time.sleep(.16)
        q.xr('grip r 0','stick r 0 0')
        time.sleep(.2)
        q.xr('hand r to grip .34 .80 -.20 5 36 9 260')
        time.sleep(settle)
    press(('grip r .95',))
    second=page()
    _still(q,label+'-automap')
    press(('btn a press 160',))
    page()
    press(('grip r .95',))
    third=page()
    press(('grip r .95',))
    fourth=page()
    for _ in range(2):press(('stick r 0 -.9',),.6)
    before=q.expr('GameDaysPassed')
    print('Chosen',page(),'day',before,flush=True)
    press(('btn a press 160',),2.6)
    after=q.expr('GameDaysPassed')
    print('Rested',round((after-before)*24,2),'hours',page(),flush=True)
    _still(q,label+'-alarm')
    q.xr('trigger l .99')
    time.sleep(.2)
    q.xr('trigger l 0')
    time.sleep(1)
    q.neutral()
    if not (first and [p[0] for p in (first,second,third,fourth)]==['0','1','2','3'] and .9<(after-before)*24<1.3):raise RuntimeError('The old pages did not all answer')
    print('Old pages passed',flush=True)

def lineup(q,name,*bases):
    """People side by side, a step away, to compare how they are put together. plugin.esp/00ID or a plain id."""
    _ready(q)
    ids=[q.expr(f'GetFormFromMod "{b.split("/")[0]}" "{b.split("/")[1]}"') if '/' in b else b for b in bases]
    print('Lineup',ids,flush=True)
    refs=[]
    try:
        refs=_gang(q,[(-150+300*i/max(1,len(ids)-1),260) for i in range(len(ids))],bases=ids,restrain=True)
        yaw=q.expr('player.GetAngle Z')
        q.go(*(f'{r}.SetAngle Z {(yaw+70)%360:.0f}' for r in refs))
        time.sleep(1.5)
        for i in range(len(refs)):print('Wears',i,[q.expr(GANG.format(i)+f'GetEquippedObject {n}') for n in (0,1,2,10)],flush=True)
        _still(q,name)
    finally:_clear_gang(q,refs)


def _named(world):
    """Who stands in an optional world, by name: the reference's own number in its plugin."""
    import struct
    from wastes.crosscountry import records as R
    file=f'FCFallout{world}.esp';raw=(Path(__file__).resolve().parents[1]/f'build/worlds/fallout-{world}/Data'/file).read_bytes();said={};found={}
    for t,i,fl,p,n,path in R.records(raw):
        t=t if isinstance(t,bytes) else t.encode()
        if t not in (b'NPC_',b'CREA',b'ACHR',b'ACRE'):continue
        d=raw[p:p+n]
        if t in (b'NPC_',b'CREA'):
            q=d.find(b'FULL')
            if q>=0:said[i]=d[q+6:q+6+struct.unpack_from('<H',d,q+4)[0]-1].decode('cp1252')
        else:found.setdefault(said.get(struct.unpack_from('<I',d,d.index(b'NAME')+6)[0]),(file,f'{i&0xffffff:06X}'))
    return found


def portrait(q,world,hour,*who):
    """Face to face with somebody known. name[:metres[:seconds]], underscores for spaces; seconds makes it a take, not a still."""
    _ready(q)
    q.go('player.SetGhost 1','player.SetWeaponOut 0')
    people=_named(world) if world in '12' else {}
    for one in who:
        name,far,seconds=(one.split(':')+['1.5','0'])[:3] if one.count(':')<2 else one.split(':')
        far=float(far or 1.5)*70;name=name.replace('_',' ');clip='face-'+''.join(c for c in name.lower() if c.isalnum())
        if world in '12':
            if name not in people:print('Nobody called',name,flush=True);continue
            base='(GetFormFromMod "%s" "%s")'%people[name]
        else:
            # Somebody from the two games underneath: clip=EditorID.
            clip,base=one.split(':')[0].split('=');clip='face-'+clip
            base,_,near=base.partition('@')
            if near:
                # Only there once the room around it is.
                q.go(f'player.MoveTo {near} 0 0 10')
                time.sleep(7)
                q.dismiss()
            if '/' in base:base='(GetFormFromMod "%s" "%s")'%tuple(base.split('/'))
        it='(player.AuxVarGetRef "*_FCFace").'
        q.go('player.AuxVarSetRef "*_FCFace" '+base,f'player.MoveTo (player.AuxVarGetRef "*_FCFace") 90 90 10')
        time.sleep(6)
        q.dismiss()
        _clock(q,float(hour))
        if q.expr(it+'GetDead') or q.expr(it+'GetDisabled'):print('Not to be seen',name,flush=True);continue
        q.expr(it+'SetRestrained 1')
        x,y,z,a=[q.expr(it+e) for e in ('GetPos X','GetPos Y','GetPos Z','GetAngle Z')]
        r=math.radians(a);h=(a+180)%360
        q.go(f'player.SetPosEx {x+math.sin(r)*far:.0f} {y+math.cos(r)*far:.0f} {z+6:.0f}')
        time.sleep(1)
        q.go(f'player.SetAngle Z {h:.0f}')
        q.pose('head pose 0 1.62 0 0 -3 0','hand l grip pose -.4 .7 0 0 0 0','hand r grip pose .4 .7 0 0 0 0',delay=.5)
        _face(q,h,4)
        q.dismiss()
        try:
            if float(seconds):_shoot(q,clip,float(seconds),lambda:q.xr(f'head to .05 1.60 -.16 -4 -2 0 {int(float(seconds)*1000)}'))
            else:_still(q,clip)
        finally:q.expr(it+'SetRestrained 0')


def meet(q,world,mark,hour,spot,*who):
    """A known face with their own town behind them. spot is x:y:heading, looking at the town; each one is name[:metres[:seconds[:pitch]]]."""
    _ready(q)
    x,y,h=map(float,spot.split(':'))
    q.go('player.SetGhost 1','player.SetWeaponOut 0')
    if q.expr(f'player.GetDistance {mark}')>20000:
        q.go(f'player.MoveTo {mark} 0 0 60')
        time.sleep(6)
    q.dismiss()
    _clock(q,float(hour))
    _spot(q,x,y,q.expr('player.GetPos Z')+300)
    q.go(f'player.SetAngle Z {h:.0f}')
    _face(q,h,3)
    people=_named(world);r=math.radians(h);it='(player.AuxVarGetRef "*_FCFace").'
    for one in who:
        name,far,seconds=(one+':1.5:0').split(':')[:3] if ':' not in one else (one+':0').split(':')[:3]
        down=float((one.split(':')+['']*4)[3] or -3)
        name=name.replace('_',' ');far=float(far)*70;clip='face-'+''.join(c for c in name.lower() if c.isalnum())
        if name not in people:print('Nobody called',name,flush=True);continue
        q.go('player.AuxVarSetRef "*_FCFace" (GetFormFromMod "%s" "%s")'%people[name])
        if q.expr(it+'GetDead') or q.expr(it+'GetDisabled'):print('Not to be seen',name,flush=True);continue
        for e in (it+'SetRestrained 1',it+f'MoveTo player {math.sin(r)*far+math.cos(r)*5:.0f} {math.cos(r)*far-math.sin(r)*5:.0f} 4'):q.expr(e)
        time.sleep(2)
        q.expr(it+f'SetAngle Z {(h+180)%360:.0f}')
        q.pose(f'head pose 0 1.62 0 0 {down} 0','hand l grip pose -.4 .7 0 0 0 0','hand r grip pose .4 .7 0 0 0 0',delay=1.4)
        print('Met',name,'turned',[round(v) for v in (q.expr(it+'GetAngle Z'),(h+180)%360)],'at',round(q.expr(it+'GetDistance player')),flush=True)
        q.dismiss()
        q.expr(it+'Look player')  # Heads otherwise follow whoever walks by.
        time.sleep(1.2)
        try:
            if float(seconds):_shoot(q,clip,float(seconds),lambda:q.xr(f'head to .04 1.60 -.14 -3 {down+1} 0 {int(float(seconds)*1000)}'))
            else:_still(q,clip)
        except RuntimeError as e:print('No picture',clip,e,flush=True)
        q.expr(it+'StopLook player')
        # Out of the next one's way.
        for e in (it+'SetRestrained 0',it+f'MoveTo player {-math.sin(r)*900:.0f} {-math.cos(r)*900:.0f} 40'):q.expr(e)
        time.sleep(.5)


def deals(q,region='1',count='3',site='',hour='11'):
    """Deal the same district again and again and look at the same piece of ground each time."""
    import json
    from wastes.crosscountry.records import WORK
    _ready(q)
    k='FCWR'+region;got=next(r['sights'] for r in json.loads((WORK/'roads.json').read_text())['roads'] if r['world']==k)
    q.go('player.SetGhost 1','player.SetWeaponOut 0')
    where=[int(c) for c in site] if site else range(4)
    last=None
    if not q.expr(f'player.GetInWorldspace {k}'):
        q.go(f'player.MoveTo {k}StaffHome0 0 0 60')
        time.sleep(8)
        q.dismiss()
    for n in range(int(count)):
        q.go('set FCWActive to 1','set FCWTrip to FCWTrip + 1','set FCWHour to -1')
        for _ in range(90):
            time.sleep(.5)
            now=q.expr(f'GetGlobalValue {k}Sights')
            if q.expr(f'GetGlobalValue {k}Crossed')==q.expr('GetGlobalValue FCWTrip') and now!=last:break
        up=[d['name'] for d in got if not q.expr(f"{k}Sight{d['site']}{d['deal']}.GetDisabled")]
        print('Deal',n,'code',now,'sky',q.expr(f'GetGlobalValue {k}Skies'),'standing',up,'same as last' if now==last else '',flush=True)
        if len(up)!=4:raise RuntimeError(('Not one sight per site',up))
        last=now
        for s in where:
            d=next(d for d in got if d['site']==s and d['name'] in up);x,y=d['point'];a=math.radians(d['face']);h=(d['face']+180)%360
            _spot(q,x+math.sin(a)*2350,y+math.cos(a)*2350,q.expr('player.GetPos Z')+500)
            _clock(q,float(hour))
            q.go(f'player.SetAngle Z {h:.0f}')
            _face(q,h,4)
            q.pose('head pose 0 1.62 0 0 5 0','hand l grip pose -.4 .7 0 0 0 0','hand r grip pose .4 .7 0 0 0 0',delay=.8)
            _still(q,f'deal-{region}-{s}-{n}')


def rolling(q,clip,region,want,hour,back='50',side='1',seconds='4',kind='roadster',high='1.62'):
    """At the wheel past one of the big roadside sights. The road is dealt again until that sight comes up by itself."""
    import json
    from wastes.crosscountry.records import WORK
    _ready(q)
    k='FCWR'+region;got=[d for r in json.loads((WORK/'roads.json').read_text())['roads'] if r['world']==k for d in r['sights']]
    d=next(d for d in got if d['name']==want);side=int(side)
    q.go('player.SetGhost 1','player.SetWeaponOut 0')
    if not q.expr(f'player.GetInWorldspace {k}'):
        q.go(f'player.MoveTo {k}StaffHome0 0 0 60')
        time.sleep(8)
        q.dismiss()
    for n in range(24):
        if q.expr('GetActiveMenuMode')==1001:q.dismiss()
        if not q.expr(f"{k}Sight{d['site']}{d['deal']}.GetDisabled"):break
        last=q.expr(f'GetGlobalValue {k}Sights')
        q.go('set FCWActive to 1','set FCWTrip to FCWTrip + 1','set FCWHour to -1')
        for _ in range(12):
            time.sleep(.4)
            if q.expr('GetActiveMenuMode')==1001:q.dismiss()
            if q.expr(f'GetGlobalValue {k}Sights')!=last:break
    else:raise RuntimeError(('Never dealt',want))
    print('Dealt',want,'after',n,'sky',q.expr(f'GetGlobalValue {k}Skies'),flush=True)
    (x,y),f=d['point'],math.radians(d['face']);h=(d['face']+90*side)%360;t=math.radians(h);far=float(back)*70
    # The road runs across the way the sight faces, 27 metres in front of it.
    x+=math.sin(f)*1890-math.sin(t)*far;y+=math.cos(f)*1890-math.cos(t)*far
    _spot(q,x,y,q.expr('player.GetPos Z')+500)
    _clock(q,float(hour))
    q.go(f'player.SetAngle Z {h:.0f}')
    _face(q,h,4)
    (q.session/'ground-radio.json').unlink(missing_ok=True)
    car=q.expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{CARS[kind]}") 1 200 1')
    if not isinstance(car,str) or not car.startswith('FF'):raise RuntimeError(car)
    time.sleep(1.5)
    q.go(car+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000','player.AuxVarSetRef "*_FCFilmCar" '+car)
    it='(player.AuxVarGetRef "*_FCFilmCar").'
    for _ in range(8):
        q.go(f'{car}.SetAngle Z {h:.0f}')
        time.sleep(1)
        if abs((q.expr(it+'GetAngle Z')-h+180)%360-180)<8:break
    q.dismiss()
    q.go(car+'.Activate player 1')
    for n in range(30):
        time.sleep(.5)
        if n in (10,20):
            print('Not seated',q.expr('GetActiveMenuMode'),round(q.expr(it+'GetDistance player')),q.expr(it+'GetVariable "Driving"'),flush=True)
            q.dismiss()
            q.go(car+'.Activate player 1')
        if q.state('ground-radio.json'):break
    else:raise RuntimeError('Never took the seat')
    q.pose('head pose 0 {} .03 0 -10 0'.format(high),delay=6)
    was=[q.expr(it+'GetPos '+c) for c in 'XY'];look=-26*side
    def go():
        q.xr('trigger r .7',f'head to 0 {high} .02 {look*.4:.0f} -6 0 900')
        time.sleep(1)
        q.xr(f'head to 0 {high} .02 {look:.0f} 0 0 {int(float(seconds)*1000-1000)}')
    try:
        _shoot(q,clip,float(seconds),go)
        print('Rolled',clip,round(math.dist(was,[q.expr(it+'GetPos '+c) for c in 'XY'])),flush=True)
    finally:
        q.xr('trigger r 0','trigger l 1')
        time.sleep(2)
        q.xr('trigger l 0')
        q.pose(f'btn b press {q.held(340)}',delay=3.2)
        q.go(car+'.Disable',car+'.MarkForDelete')


def landmark(q,name,ref,dx,dy,dz,heading,hour,seconds='0',pitch='4'):
    """A place of the two games this is built on: so many units from a reference, facing a heading."""
    _ready(q)
    q.go('player.SetGhost 1','player.SetWeaponOut 0',f'player.MoveTo {ref} {dx} {dy} {dz}')
    time.sleep(8)
    q.dismiss()
    _clock(q,float(hour))
    q.go(f'player.SetAngle Z {heading}')
    time.sleep(1)
    _face(q,float(heading),4)
    q.dismiss()
    q.pose(f'head pose 0 1.62 0 0 {pitch} 0','hand l grip pose -.4 .7 0 0 0 0','hand r grip pose .4 .7 0 0 0 0',delay=.6)
    if float(seconds):_shoot(q,name,float(seconds),lambda:q.xr(f'head to .10 1.62 -.25 -5 {pitch} 0 {int(float(seconds)*1000)}'))
    else:_still(q,name)


def soak(q,mark,seconds='200',seed='1'):
    """Walk a town the way a player does, stick only and no jumps, to see that it stands up to being lived in."""
    import random
    rng=random.Random(int(seed));_ready(q)
    q.go('player.SetGhost 1')
    if not q.expr(f'player.GetInSameCell {mark}'):
        q.go(f'player.MoveTo {mark} 0 0 60')
        time.sleep(8)
    q.dismiss()
    get=lambda:[q.expr('player.GetPos '+c) for c in 'XYZ']
    last=start=get();gone=0;stuck=0;end=time.monotonic()+float(seconds);far=0
    try:
        while time.monotonic()<end:
            if q.expr('GetActiveMenuMode'):q.dismiss()
            q.xr('stick l 0 1')
            time.sleep(3)
            now=get();step=math.dist(now[:2],last[:2]);gone+=step;far=max(far,math.dist(now[:2],start[:2]));last=now
            if step<120:stuck+=1
            q.xr(f'stick r {rng.choice((-1,1))} 0')
            time.sleep((.9 if step<120 else .3)*rng.uniform(.6,1.4))
            q.xr('stick r 0 0')
    finally:q.xr('stick l 0 0','stick r 0 0')
    print('Walked',mark,round(gone/70),'m, furthest',round(far/70),'m, blocked',stuck,'times; fell',round(start[2]-last[2]),flush=True)


TALK='DialogMenu/NOGLOW_BRANCH/'
def _junktown():
    """The finished plugin's conversations, kept between scenes. The game does not hand out the text of its reply rows."""
    import sys,importlib.util
    from wastes.classic.build import payload
    esp,files=payload('fallout-1');stamp=next(p for r,p in files.items() if r.name==esp).stat().st_mtime;was=sys.modules.get('fc_junktown')
    if was is None or was.stamp!=stamp:
        spec=importlib.util.spec_from_file_location('fc_junktown',Path(__file__).parent/'check-junktown-talk.py' if '__file__' in globals() else 'tests/check-junktown-talk.py');was=importlib.util.module_from_spec(spec);spec.loader.exec_module(was);was.town=was.Town();was.stamp=stamp;sys.modules['fc_junktown']=was
    return was.town
def _now(q,town,infos):
    """Bring every switch these responses ask about up to date from the running game."""
    names={v:n for n,v in town.named.items()}
    for g in {c[3] for i in infos for c in i['when'] if c[2]==74}:town.g[g]=float(q.expr('GetGlobalValue '+names[g]))
    for g in {c[3] for i in infos for c in i['when'] if c[2]==47}:town.items[g]=float(q.expr('player.GetItemCount '+names[g])) if g in names else 0
    for a in {c[3] for i in infos for c in i['when'] if c[2]==14}:town.av[a]=float(q.expr('player.GetAV '+{5:'Strength',6:'Perception',7:'Endurance',8:'Charisma',9:'Intelligence',10:'Agility',11:'Luck',43:'Speech',32:'Barter'}[a])) if a in (5,6,7,8,9,10,11,43,32) else 0
def _press(q,n):
    for _ in range(n):
        q.xr('stick l 0 -.92');time.sleep(.1);q.xr('stick l 0 0');time.sleep(.45)
    q.xr('btn a press 170');time.sleep(1.4)
def _heard(q,found,wanted):
    """Which of these responses came, by what is on the screen. A slow moment can carry the stick one row too far."""
    _quiet(q)
    if q.expr('GetActiveMenuMode')!=1009:return wanted
    said=str(q.expr(f'GetUIString "{TALK}DM_SpeakerText/string"') or '').strip()[:100];fits=lambda i:bool(i['said']) and i['said'][-1].startswith(said)
    got=wanted if fits(wanted) else next((i for i in found if fits(i)),wanted)
    if got is not wanted:print('  the stick went to another row',flush=True)
    return got
def _quiet(q):
    for _ in range(90):
        if q.expr('GetActiveMenuMode')!=1009 or q.expr(f'GetUIFloat "{TALK}DM_TopicList/visible"')==1:return
        time.sleep(.5)
def _farewell(q,town,who,info=None):
    """Talk the way out of a conversation, as a player has to: by the shortest line of replies that ends it."""
    for _ in range(8):
        _quiet(q)
        if q.expr('GetActiveMenuMode')!=1009:return True
        said=str(q.expr(f'GetUIString "{TALK}DM_SpeakerText/string"') or '').strip()
        if info is None:info=next((i for l in town.infos.values() for i in l if i['said'] and i['said'][-1].startswith(said[:100]) and i['to']),None)
        if info is None:print('Lost in talk at',said[:80],flush=True);return False
        def ways(info):
            _now(q,town,[i for t in info['to'] for i in town.infos[t]]);return [n for t in info['to'] if (n:=town.first(t,who))]
        first=ways(info)
        if not first:print('Nothing left to say after',said[:80],flush=True);return False
        best=next((n for n,i in enumerate(first) if i['bye']),None)
        if best is None:
            best=min(range(len(first)),key=lambda n:0 if any((x:=town.first(t,who)) and x['bye'] for t in first[n]['to']) else 1)
        print('  leaving by row',best,flush=True);_press(q,best);info=_heard(q,first,first[best])
    return q.expr('GetActiveMenuMode')!=1009
def _approach(q,who,near=95):
    """Stand before somebody of Junktown, ready to talk. Answers the conversations and the greeting to expect."""
    ref='FCF1Who_'+who;town=_junktown();mode=lambda:q.expr('GetActiveMenuMode')
    if mode()==1009:
        _farewell(q,town,who)
    q.go('player.SetGhost 1','player.SetWeaponOut 0')
    if float(q.expr(f'player.GetDistance {ref}'))>400:
        q.go(f'player.MoveTo {ref} 0 0 8');time.sleep(6)
    q.dismiss();print('Near',who,'dead',q.expr(ref+'.GetDead'),'at',round(q.expr(f'{ref}.GetDistance player')),'loaded',q.expr(ref+'.HasLoaded3D'),flush=True)
    yaw=q.expr(ref+'.GetAngle Z');r=math.radians(yaw);q.go(f'player.MoveTo {ref} {math.sin(r)*near:.0f} {math.cos(r)*near:.0f} 4');time.sleep(2);_face(q,(yaw+180)%360,2)
    q.pose('head pose 0 1.62 0 0 -4 0',delay=.6);q.dismiss()
    from wastes.classic.build import MASTERS
    member=town.named['FCF1Is_'+who];hello=[i for i in town.infos[0xc8] if any(c[2]==71 and c[3]==member for c in i['when'])];_now(q,town,hello);info=town.first(0xc8,who)
    return town,info
def _converse(q,who,town,info,picks,leave=True):
    ref='FCF1Who_'+who;mode=lambda:q.expr('GetActiveMenuMode')
    q.expr(ref+'.Activate player')
    for _ in range(24):
        time.sleep(.25)
        if mode()==1009:break
    for pick in (*picks,None):
        for _ in range(90):
            if mode()!=1009 or q.expr(f'GetUIFloat "{TALK}DM_TopicList/visible"')==1:break
            time.sleep(.5)
        if mode()!=1009:print('Talk screen is closed, mode',mode(),flush=True);return True
        said=str(q.expr(f'GetUIString "{TALK}DM_SpeakerText/string"') or '');print('SAYS',said[:160],'as expected' if info and info['said'][-1].startswith(said.strip()[:100]) else ('NOT AS EXPECTED',info and info['said'][-1][:90]),flush=True)
        _now(q,town,[i for t in info['to'] for i in town.infos[t]]);rows=[(town.dials[t][1],n) for t in info['to'] if (n:=town.first(t,who))]
        for n,(t,_) in enumerate(rows):print('   ',n,t[:110],flush=True)
        if pick is None:return _farewell(q,town,who,info) if leave else 'talked'
        if pick=='list':continue
        if pick=='still':_still(q,'chat-'+who);continue
        if pick=='leave':return _farewell(q,town,who,info)
        got=next((n for n,(t,_) in enumerate(rows) if pick.lower() in t.lower() or pick.replace('_',' ').lower() in t.lower()),None)
        if got is None:print('No such reply',pick,flush=True);_farewell(q,town,who,info);return False
        print('PICK',got,rows[got][0][:110],flush=True);_press(q,got);info=_heard(q,[i for _,i in rows],rows[got][1])
        if info is not rows[got][1]:print('Wrong row',flush=True);return False
    time.sleep(1);return True
def chat(q,who,*picks):
    """Walk up to somebody and talk. Each pick is a piece of the reply to choose, _ for spaces; 'still' takes a picture, 'list' only reads, 'leave' walks off."""
    _ready(q,LIGHT);q.go('SetNumericGameSetting iXPBase 90000')  # A level-up screen would stop the test.
    town,info=_approach(q,who);return _converse(q,who,town,info,picks)
def perform(q,who,seconds,*picks):
    """One unbroken take of a conversation through the player's right eye, with the game's own sound: walk up, talk, pick, hear them out."""
    ref='FCF1Who_'+who;vital=lambda:{n:q.expr(f'{ref}.{e}') for n,e in dict(dead='GetDead',health='GetAV Health',base='GetBaseAV Health',fights='IsInCombat').items()}
    print('Before',who,vital(),'hour',q.expr('GetCurrentTime'),flush=True)
    junkreset(q);_clock(q,13.);_ready(q);q.go('SetNumericGameSetting iXPBase 90000')
    near=140 if who=='gizmo' else 72;town,info=_approach(q,who,near);print('Ready',who,vital(),'hour',q.expr('GetCurrentTime'),'opens with',info and info['said'],flush=True);seconds=float(seconds);done=[]
    q.pose('hand l grip pose -.34 .72 .05 0 0 0','hand r grip pose .34 .72 .05 0 0 0',delay=.4)
    # They may have turned or walked since. Stand before where they are now, and make sure they are what we look at.
    for _ in range(4):
        x,y,z,px,py=(float(q.expr(e)) for e in (ref+'.GetPos X',ref+'.GetPos Y',ref+'.GetPos Z','player.GetPos X','player.GetPos Y'));far=math.hypot(x-px,y-py);off=float(q.expr('player.GetHeadingAngle '+ref));seen=q.expr('player.GetLOS '+ref)
        print('Aim',who,'far',round(far),'off by',round(off),'in sight',seen,'sits',q.expr(ref+'.GetSitting'),'at',[round(v) for v in (x,y,z)],flush=True)
        good=near-20<far<near+45
        if good and abs(off)<8 and seen:break
        if not good or not seen:
            yaw=math.radians(float(q.expr(ref+'.GetAngle Z')));q.go(f'player.MoveTo {ref} {math.sin(yaw)*(near+6):.0f} {math.cos(yaw)*(near+6):.0f} 4');time.sleep(1);px,py=(float(q.expr('player.GetPos '+c)) for c in 'XY')
        _face(q,math.degrees(math.atan2(x-px,y-py))%360,1.5)
    def go():
        # A person does not stand like a post: a slow lean in, then small shifts of weight.
        q.xr(f'head to .03 1.61 -.06 -4 1 0 {int(min(seconds,9)*1000)}')
        done.append(_converse(q,who,town,info,picks,leave=False))
    _still(q,'act-'+who)
    try:_shoot(q,'act-'+who,seconds,go)
    finally:_farewell(q,town,who)
    print('Performed' if done and done[0]=='talked' else 'NO TALK',who,done,flush=True)


def persuade(q,who,name,value):
    """Talk somebody into something: work the replies out from how things stand in the running game, then give them on the talk screen."""
    import sys
    town=_junktown();keep=(dict(town.g),dict(town.items));names=[n for n,v in town.named.items() if v in town.g and n.startswith('FCF1')]
    for n in names:town.g[town.named[n]]=float(q.expr('GetGlobalValue '+n))
    for n in ('Bug','Recorder','DogTags'):town.items[town.named['FCF1'+n]]=float(q.expr('player.GetItemCount FCF1'+n))
    for a,n in {5:'Strength',6:'Perception',7:'Endurance',8:'Charisma',9:'Intelligence',10:'Agility',11:'Luck',43:'Speech',32:'Barter'}.items():town.av[a]=float(q.expr('player.GetAV '+n))
    try:path=sys.modules['fc_junktown'].reach(town,who,name,value)
    except AssertionError as e:print('NO WAY',str(e)[:160],flush=True);return False
    finally:town.g.clear();town.g.update(keep[0]);town.items.clear();town.items.update(keep[1])
    print('PLAN',who,name,value,[r[:34] for r in path],flush=True);chat(q,who,*[r[:60] for r in path]);got=q.expr('player.GetItemCount FCF1'+name) if name in ('Bug','Recorder','DogTags') else q.expr('GetGlobalValue FCF1'+name)
    print('RESULT',name,got,'OK' if got==value else 'WRONG',flush=True);return got==value

def junkquest(q,side='killian'):
    """Play the Junktown quest through live: every conversation on the real talk screen, every fight left to the people in it."""
    _ready(q,LIGHT);var=lambda n:q.expr(f'GetGlobalValue FCF1{n}');dead=lambda n:q.expr(f'FCF1Who_{n}.GetDead')
    show=lambda t:print('QUEST',t,{n:round(var(n)) for n in ('M_junkkill_5','M_junkkill_2','KenjiStage','G36','G37','G38','G39','G41','G42','G104','G247','Raid')},'caps',q.expr('player.GetItemCount Caps001'),flush=True)
    def until(t,what,seconds=60):
        for _ in range(int(seconds*2)):
            if q.expr('GetActiveMenuMode')==1001:q.dismiss()
            if what():print('  reached',t,flush=True);return True
            time.sleep(.5)
        print('  NEVER',t,flush=True);show(t);return False
    q.go('player.SetGhost 1');show('start')
    if side=='killian':
        if var('M_junkkill_2')!=1:chat(q,'killian')
        until('Kenji comes',lambda:var('KenjiStage')>=2,20);_still(q,'kenji')
        until('fight over',lambda:var('KenjiStage')>=3,70)
        if var('KenjiStage')<3:q.go('FCF1Who_kenji.KillActor player');until('fight ended by the test',lambda:var('KenjiStage')>=3,10)
        show('after the fight');persuade(q,'killian','G36',1)
        print('Bug and recorder',q.expr('player.GetItemCount FCF1Bug'),q.expr('player.GetItemCount FCF1Recorder'),flush=True)
        q.go('player.RemoveItem FCF1Bug 1','FCF1Who_gizmo.AddItem FCF1Bug 1');until('bug planted',lambda:var('G41')==1,15);show('bug')
        chat(q,'killian','list')
    else:
        persuade(q,'gizmo','G39',1);show('hired')
        q.go('FCF1Who_killian.KillActor player');until('Killian is dead',lambda:var('G37')==1,15);show('dead')
        q.go('FCF1Who_killian.RemoveItem FCF1DogTags 1','player.AddItem FCF1DogTags 1');persuade(q,'gizmo','G39',2)
        until('paid',lambda:var('G39')==2,15);show('paid')

def junkshop(q):
    """Buy from Killian on the real trade screen."""
    print('Money before',q.expr('player.GetItemCount Caps001'),flush=True)
    chat(q,'killian','I_want_to_buy','[More]');time.sleep(3);print('TRADE mode',q.expr('GetActiveMenuMode'),flush=True);_still(q,'shop')
    for _ in range(5):
        if not q.expr('GetActiveMenuMode'):break
        q.xr('btn b press 170');time.sleep(1.2)
    print('After trade mode',q.expr('GetActiveMenuMode'),flush=True)

def junkraid(q):
    """The end of Killian's side: the proof is in, Lars and his men go for Gizmo."""
    _ready(q,LIGHT);var=lambda n:q.expr(f'GetGlobalValue FCF1{n}');persuade(q,'killian','G104',1) if var('G104')!=1 else None
    print('RAID agreed',var('G104'),flush=True)
    if var('G104')!=1:return
    persuade(q,'lars','S_lars_5',1)
    for _ in range(30):
        if var('Raid')>=1:break
        time.sleep(.5)
    print('RAID started',var('Raid'),flush=True);q.go('player.SetGhost 1','player.MoveTo FCF1Raid1 0 0 8');time.sleep(5);q.dismiss()
    for n in range(100):
        r=var('Raid')
        if n==8:_still(q,'raid')
        if r>=5:break
        if n%12==3:print('  raid',r,{w:(round(q.expr(f'FCF1Who_{w}.GetDistance FCF1Who_gizmo')),q.expr(f'FCF1Who_{w}.IsInCombat'),q.expr(f'FCF1Who_{w}.GetDead'),round(q.expr(f'FCF1Who_{w}.GetHealthPercentage'),2)) for w in ('lars','jtgengrd6','jtgengrd7','jtgengrd8','gizmo','izo','gizguard','gizguard2')},flush=True)
        if n==16:q.go('player.MoveTo FCF1Who_gizguard 90 -90 8');print('The player leads them in',flush=True)
        if n==26:q.go('player.MoveTo FCF1Who_gizmo 120 -120 8')
        if n==90:q.go('FCF1Who_gizmo.KillActor player');print('Gizmo ended by the test',flush=True)
        time.sleep(1)
    print('RAID end',var('Raid'),'Gizmo dead',q.expr('FCF1Who_gizmo.GetDead'),'Lars dead',q.expr('FCF1Who_lars.GetDead'),'quest done',q.expr('GetQuestCompleted FCF1Junktown'),'caps',q.expr('player.GetItemCount Caps001'),'town angry',var('G247'),flush=True)
def junkcrime(q):
    """Hit a guard: the town turns. The others only see it because the town's law says so."""
    _ready(q,LIGHT);var=lambda n:q.expr(f'GetGlobalValue FCF1{n}');q.go('player.SetGhost 0','player.SetAV DamageResist 95','player.MoveTo FCF1Who_jtgengrd 60 60 8');time.sleep(5);q.dismiss()
    who=[f'FCF1Who_jtgengrd{n or ""}' for n in (0,2,3,4,5)];count=lambda:sum(bool(q.expr(f'({w}.GetCombatTarget) == player')) for w in who if q.expr(f'IsFormValid {w}'))
    print('CRIME before',var('G247'),count(),flush=True);q.go('FCF1Who_jtgengrd.StartCombat player')
    for _ in range(20):
        time.sleep(1)
        if var('G247')==1 and count()>1:break
    print('CRIME after',var('G247'),'guards after the player',count(),flush=True);_still(q,'law');q.go('player.SetGhost 1')

def junkreset(q,*sets):
    """Everybody in the quest alive again and every switch where a test wants it, name:value."""
    _ready(q,LIGHT)
    for n in ('gizmo','killian','lars','izo'):
        if q.expr(f'FCF1Who_{n}.GetDead'):q.go(f'FCF1Who_{n}.ResurrectActor');time.sleep(1)
        q.go(f'FCF1Who_{n}.StopCombat')
    for n in ('G36','G37','G38','G39','G41','G42','G104','G247','G347','G348','Raid','Thefts','S_lars_5','M_junkkill_6','X_Gizmo_is_angry','M_junkkill_2',*(n[4:] for n in _junktown().named if n[4:].startswith(('L_gizmo','L_killian','L_lars','S_killian','S_gizmo','S_lars')))):q.go(f'set FCF1{n} to 0')
    q.go('set FCF1L_gizmo_7 to 1000')
    q.go('player.SetGhost 1','player.StopCombatAlarmOnActor',*(f'FCF1Who_{w}.StopCombat' for w in ('jtgengrd','jtgengrd2','jtgengrd3','jtgengrd4','jtgengrd5','jtgengrd6','jtgengrd7','jtgengrd8','killian')),'player.StopCombat')
    for one in sets:n,v=one.split(':');q.go(f'set FCF1{n} to {v}')
    print('RESET',{n:q.expr(f'FCF1Who_{n}.GetDead') for n in ('gizmo','killian','lars')},flush=True)

def junkbuy(q,row='0'):
    """Really buy something: down the shelf, take it, agree the price."""
    chat(q,'killian','I_want_to_buy','[More]');time.sleep(3);goods=lambda:(q.expr('player.GetItemCount Caps001'),q.expr('player.GetNumItems'),q.expr('player.GetInventoryWeight'),q.expr('FCF1KillianChest.GetItemCount Caps001'))
    print('BUY mode',q.expr('GetActiveMenuMode'),goods(),flush=True)
    for press in ('btn a press 170','btn a press 170','btn x press 170','btn a press 170'):
        q.xr(press);time.sleep(1.6);print('  after',press,q.expr('GetActiveMenuMode'),goods(),flush=True)
    _still(q,'shop')
    for _ in range(5):
        if not q.expr('GetActiveMenuMode'):break
        q.xr('btn b press 170');time.sleep(1.2)
    junkout(q)
    print('BOUGHT',goods(),flush=True)
def junksteal(q):
    """Take ammunition off Killian's counter with him standing beside it, by looking at it and pressing the button."""
    _ready(q,LIGHT);see=lambda t:print('STEAL',t,'thefts',q.expr('GetGlobalValue FCF1Thefts'),'angry',q.expr('GetGlobalValue FCF1G247'),{w:(q.expr(f'FCF1Who_{w}.GetCombatTarget'),round(q.expr(f'FCF1Who_{w}.GetDistance player')),q.expr(f'player.GetDetected FCF1Who_{w}'),q.expr(f'FCF1Who_{w}.IsInCombat')) for w in ('killian','jtgengrd')},'rounds',q.expr('player.GetItemCount Ammo308'),'karma',q.expr('player.GetAV Karma'),flush=True)
    q.go('player.SetGhost 0','player.SetAV DamageResist 95','player.MoveTo FCF1Who_killian 60 60 8');time.sleep(4);q.dismiss()
    q.go('player.SetPos X 45760','player.SetPos Y 61490','player.SetPos Z 150');time.sleep(1.5);_face(q,0,6)
    for down in (-18,-24,-30,-36,-42):
        q.xr(f'head pose 0 1.12 0 0 {down} 0');time.sleep(1);at=q.expr('GetCrosshairRef');print('  looking',down,at,flush=True)
        if str(at).upper().endswith('042083'):break
    _still(q,'steal');q.xr(f'head pose 0 1.12 0 0 {down} 0');time.sleep(1);see('before')
    kinds='Ammo308','Ammo10mm','Ammo12Ga','Ammo44Magnum';have=lambda:sum(q.expr(f'player.GetItemCount {k}') for k in kinds);n=have()
    for press in ('a press 250','x press 250','a press 400','x press 400','x press 900'):  # The hand that points has the button.
        q.xr(f'head pose 0 1.12 0 0 {down} 0');time.sleep(.6);print('AIM',q.expr('GetCrosshairRef'),flush=True);q.xr(f'btn {press}');time.sleep(2);print('  opens',q.expr('GetActiveMenuMode'),flush=True)
        for _ in range(4):  # Opened instead: take the row, agree the number, and out again.
            mode=q.expr('GetActiveMenuMode')
            if not mode:break
            q.xr('btn a press 170' if have()==n else 'btn b press 170');time.sleep(1.4)
            print('  then',mode,have()-n,flush=True)
        for _ in range(4):
            if not q.expr('GetActiveMenuMode'):break
            q.xr('btn b press 170');time.sleep(1.2)
        print('TOOK',press,have()-n,flush=True)
        if have()!=n:break
    for _ in range(3):time.sleep(3);see('after')
    q.go('player.SetGhost 1')
def junkout(q):
    """Out of a talk by taking the first answer until it is over, as anybody would."""
    for n in range(14):
        if q.expr('GetActiveMenuMode') not in (1001,1009):break
        q.xr('btn a press 170');time.sleep(1.5)
    print('OUT after',n,'presses, mode',q.expr('GetActiveMenuMode'),flush=True)


def _pit(q):
    """What Dead Ringers says about itself, ten times a second."""
    from pathlib import Path
    f=Path(__file__).resolve().parents[1]/'work/private-playtest/dead-ringers.json'
    for _ in range(40):
        try:return json.loads(f.read_text())
        except (OSError,ValueError):time.sleep(.05)
    raise RuntimeError('Dead Ringers is silent')


def _until(q,test,seconds,what):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        s=_pit(q)
        if test(s):return s
        time.sleep(.1)
    raise RuntimeError(f'{what}: {json.dumps(_pit(q))[:900]}')


def _guard(q,ms=180):q.xr(f'hand l to grip -.12 1.02 -.30 0 62 -10 {ms}',f'hand r to grip .13 .99 -.26 0 62 10 {ms}')


def _pair(q,a,b):
    """Two fighters by their number on the roster, ready to go."""
    for code in (100+a,200+b):q.go(f'player.AuxVarSetFlt "*_FCDRDo" {code}');time.sleep(.45)
    return _until(q,lambda s:s['stage']==2 and all(p['ready'] for p in s['sides']),14,f'fighters {a} and {b}')


def pit(q,step='all',first=0,last=41):
    """Dead Ringers: in, up into the rig, arms and all. Steps: go, arms, bout, roster <first> <last>."""
    if step in ('all','go'):
        _ready(q,LIGHT);q.go('coc FCDRPitCell');time.sleep(4);s=_until(q,lambda s:s['stage']>=1,25,'never saw the pit');print('PIT',s['ground'],flush=True)
        q.xr('head pose 0 1.15 0 0 -25 0');_guard(q);s=_until(q,lambda s:all(p['ready'] for p in s['sides']),25,'fighters');print('FIGHTERS',[(p['who'],p['arm'],p['hip']) for p in s['sides']],flush=True)
        if s['stage']==1:q.go('player.AuxVarSetFlt "*_FCDRDo" 1');_until(q,lambda s:s['stage']==2,10,'rig')
        q.xr('grip l 1','grip r 1','trigger l 1','trigger r 1','thumbrest l 1','thumbrest r 1');time.sleep(4);_still(q,'pit-rig')
        # From the side, as nobody in the rig ever sees it.
        with _crane(q):
            for n,(yaw,back,up) in enumerate(((60,2.7,1.1),(150,2.7,1.2))):_orbit(q,yaw,back,up,1,at=(0,-0.57,-3.07),sway=0);time.sleep(1.5);_still(q,f'pit-side{n}')
    if step in ('all','arms'):
        # Does the fighter do what the hands do? Compare both, chest by chest, over a few poses.
        for name,l,r in (('guard',(-.12,1.02,-.30),(.13,.99,-.26)),('left out',(-.10,1.02,-.62),(.13,.99,-.22)),('right out',(-.12,1.02,-.20),(.08,1.02,-.64)),('both up',(-.22,1.45,-.25),(.22,1.45,-.25)),('wide',(-.62,1.0,-.15),(.62,1.0,-.15)),('low',(-.2,.62,-.25),(.2,.62,-.25))):
            q.xr('hand l to grip {} {} {} 0 40 -8 200'.format(*l),'hand r to grip {} {} {} 0 40 8 200'.format(*r));time.sleep(.9);s=_pit(q);f=s['sides'][0];e=s['eye'];a=f['arm']
            mine=[[round((h[i]-e[i])/40,2) for i in range(3)] for h in s['hands']];theirs=[[round((w[i]-f['head'][i])/a,2) for i in range(3)] for w in f['wrists']];print('ARMS',name,'mine',mine,'theirs',theirs,flush=True);_still(q,'pit-'+name.replace(' ','-'))
        _guard(q);time.sleep(.4)
    if step in ('all','swap'):
        # Punch both pads, then bang the fists together. Pads are found from the rig's own measurements.
        for side,p in (('l',0),('r',1)):
            who=_pit(q)['sides'][p]['who'];s=_pit(q);hand=s['hands'][p];g=s['ground'];goal=(g[0]+(50 if p else -50),g[1]-215+31,g[2]+126+86);d=[(b-a)/70 for a,b in zip(hand,goal)];h=q.state()['hand'+side.upper()]['pos']
            to=(h[0]+d[0],h[1]+d[2],h[2]-d[1]);q.xr(f'hand {side} to grip {h[0]+d[0]*.5:.3f} {h[1]+d[2]*.6:.3f} {h[2]-d[1]*.2:.3f} 0 20 0 220');time.sleep(.3);q.xr('hand {} to grip {:.3f} {:.3f} {:.3f} 0 20 0 150'.format(side,*to));time.sleep(.5);now=_pit(q);print('PAD',side,'off by',round(math.dist(now['hands'][p],goal),1),'swing',now['swing'],'facing',now['facing'],flush=True);_guard(q);time.sleep(.6)
            print('SWAP',side,who,'->',_pit(q)['sides'][p]['who'],flush=True)
        _until(q,lambda s:all(p['ready'] for p in s['sides']),15,'swapped fighters')
    if step in ('all','bout','side'):
        import random
        rng=random.Random(11 if step!='side' else 23);s=_pit(q)
        if s['stage']!=2:_until(q,lambda s:s['stage']==2 and all(p['ready'] for p in s['sides']),25,'ready for a bout')
        time.sleep(1.6)
        def fight():
            time.sleep(1.2);q.xr('hand l to grip -.24 1.0 -.34 0 40 -8 200','hand r to grip .24 1.0 -.34 0 40 8 200');time.sleep(.4);q.xr('hand l to grip -.035 1.0 -.36 0 40 -8 120','hand r to grip .035 1.0 -.36 0 40 8 120');time.sleep(.5);_guard(q);time.sleep(.5)
            if _pit(q)['stage']!=3:q.go('player.AuxVarSetFlt "*_FCDRDo" 4');print('BOUT started by hand',flush=True)
            end=time.monotonic()+27;x=0;z=0
            while time.monotonic()<end:
                s=_pit(q)
                if s['stage']==4:print('OVER',[(p['who'],p['down'],[round(v) for v in p['health']]) for p in s['sides']],flush=True);time.sleep(5);break
                gap=math.dist(s['sides'][0]['pos'][:2],s['sides'][1]['pos'][:2]);z=-.13 if gap>58 else .0;x=rng.choice((-.05,0,.05));q.xr(f'head to {x} 1.15 {z} 0 -25 0 160')
                kind=rng.choice(('jab','cross','jab','hook','upper')) if s['sides'][1]['health'][0]>38 else 'upper'      # Finish it from below.
                if kind=='jab':q.xr(f'hand l to grip {-.03+x} 1.09 {-.70+z} 0 20 -8 95');time.sleep(.13);q.xr(f'hand l to grip {-.12+x} 1.02 {-.30+z} 0 62 -10 140');time.sleep(.17)
                elif kind=='cross':q.xr(f'hand r to grip {.03+x} 1.09 {-.72+z} 0 20 8 100');time.sleep(.14);q.xr(f'hand r to grip {.13+x} .99 {-.26+z} 0 62 10 150');time.sleep(.2)
                elif kind=='hook':q.xr(f'hand l to grip {-.46+x} 1.04 {-.30+z} 0 30 -50 130');time.sleep(.15);q.xr(f'hand l to grip {.02+x} 1.09 {-.58+z} 0 20 -80 110');time.sleep(.14);q.xr(f'hand l to grip {-.12+x} 1.02 {-.30+z} 0 62 -10 150');time.sleep(.2)
                else:q.xr(f'hand r to grip {.14+x} .72 {-.26+z} 0 50 8 130');time.sleep(.15);q.xr(f'hand r to grip {.03+x} 1.24 {-.52+z} 0 80 8 110');time.sleep(.14);q.xr(f'hand r to grip {.13+x} .99 {-.26+z} 0 62 10 150');time.sleep(.22)
            print('PUNCHES',_pit(q)['punches'],flush=True)
        try:
            if step!='side':_film(q,'pit-bout',33,fight,True)
            else:
                # Labelled as a camera wherever it is shown: nobody in the rig sees this.
                with _crane(q):
                    _orbit(q,40,2.4,.55,1,at=(0,-0.42,-3.07),sway=0);time.sleep(1)
                    def both():_orbit(q,(40,150),2.4,.55,32,at=(0,-0.42,-3.07),sway=0);fight()
                    _film(q,'pit-side',33,both,True)
        finally:_guard(q)
    if step=='roster':
        # Everybody in turn, fighting, seen by a camera beside the ring.
        first,last=int(first),int(last);q.go('player.AuxVarSetFlt "*_FCDRDo" 6')
        with _crane(q):
            for n in range(first,last,2):
                try:
                    s=_pair(q,n,min(n+1,last-1));_orbit(q,(48,68),3.9,.75,8,at=(0,-0.72,-3.07),sway=0);q.go('player.AuxVarSetFlt "*_FCDRDo" 4');_until(q,lambda s:s['stage']==3,5,'bell');time.sleep(2.4)
                    s=_pit(q);print('PAIR',n,[(p['who'],round(p['arm']),round(p['hip']),[round(v) for v in p['health']]) for p in s['sides']],flush=True);_still(q,f'pit-pair{n:02}');time.sleep(.9);_still(q,f'pit-pair{n:02}b')
                except RuntimeError as x:print('TROUBLE',n,str(x)[:300],flush=True)
        q.go('player.AuxVarSetFlt "*_FCDRDo" 6')
    if step=='eye':
        # Settling in: up along the cord, down to the fighter, across to the other cage, and a couple of loose jabs.
        _pair(q,0,1);time.sleep(1)
        def settle():
            for pose,ms,rest in (('.02 1.16 0 34 16 0',1500,1.7),('0 1.15 0 6 -20 0',1500,2.0),('0 1.15 -.02 0 -8 0',1200,1.8)):q.xr(f'head to {pose} {ms}');time.sleep(rest)
            q.xr('head to 0 1.15 0 0 -25 0 900')
            for side,x in (('l',-.03),('r',.03),('l',-.03)):
                q.xr(f'hand {side} to grip {x} 1.09 -.66 0 20 0 170');time.sleep(.2);_guard(q,260);time.sleep(.5)
        q.silence_ok=True      # nobody has hit anybody yet
        try:_film(q,'pit-eye',10,settle,True)
        finally:q.silence_ok=False
    if step=='ring':
        # Seven seconds of any two of them, from a camera beside the ring. Say so wherever it is shown.
        a,b=int(first),int(last);q.go('player.AuxVarSetFlt "*_FCDRDo" 6')
        try:
            with _crane(q):
                _pair(q,a,b);_orbit(q,(44,44),2.9,.62,1,at=(0,-0.67,-3.07),sway=0);time.sleep(1)
                def bell():_orbit(q,(44,84),(2.9,2.6),.62,10,at=(0,-0.67,-3.07),sway=.2);time.sleep(.5);q.go('player.AuxVarSetFlt "*_FCDRDo" 4')
                _film(q,f'pit-ring-{a}-{b}',9,bell,True)
        finally:q.go('player.AuxVarSetFlt "*_FCDRDo" 6')
    if step=='pop':
        # Straight to the punch that does it.
        a,b=int(first),int(last);q.go('player.AuxVarSetFlt "*_FCDRDo" 6');q.go('player.AuxVarSetFlt "*_FCDRDo" 8')
        try:
            with _crane(q):
                _pair(q,a,b);_orbit(q,(46,46),2.3,.72,1,at=(0,-0.52,-3.07),sway=0);time.sleep(1)
                def bell():_orbit(q,(46,76),2.3,.72,14,at=(0,-0.52,-3.07),sway=.2);q.go('player.AuxVarSetFlt "*_FCDRDo" 4');time.sleep(1.2);q.go('player.AuxVarSetFlt "*_FCDRDo" 7')
                _film(q,f'pit-pop-{a}-{b}',12,bell,True)
        finally:q.go('player.AuxVarSetFlt "*_FCDRDo" 6');q.go('player.AuxVarSetFlt "*_FCDRDo" 8')
    if step=='cord':
        # The whole cable from outside, and what the pilot sees of it: hanging, fighting, and pulled out by a knockout.
        q.go('player.AuxVarSetFlt "*_FCDRDo" 6');_pair(q,int(first),int(last));time.sleep(1);_still(q,'pit-cord-eye')
        with _crane(q):
            _orbit(q,(75,35),3.6,1.5,20,at=(0,-.22,-1.9),sway=0);time.sleep(1);_still(q,'pit-cord-idle');q.go('player.AuxVarSetFlt "*_FCDRDo" 4');_until(q,lambda s:s['stage']==3,5,'bell')
            for n in range(3):time.sleep(.7);_still(q,f'pit-cord-{n}')
            q.go('player.AuxVarSetFlt "*_FCDRDo" 7');_until(q,lambda s:any(p['down'] for p in s['sides']),60,'a knockout')
            for n in range(3):_still(q,f'pit-cord-out{n}')
        q.go('player.AuxVarSetFlt "*_FCDRDo" 6')
    if step=='load':
        # Fighters ``first`` to ``last`` come and go, 120 pairs of them. Models load while others are taken away.
        few=range(int(first),int(last)+1)
        for n in range(120):
            _pair(q,few[n%len(few)],few[(n*7+len(few)//2)%len(few)])
            if n%20==19:print('LOADED',first,'to',last,n+1,'pairs',flush=True)
    if step=='stress':
        # Knockout after knockout, both fighters on the machine. Glass jaws, so that it takes minutes and not an hour.
        q.go('player.AuxVarSetFlt "*_FCDRDo" 6');time.sleep(.4);q.go('player.AuxVarSetFlt "*_FCDRDo" 8');done=0
        if _pit(q)['stage']==3:q.go('player.AuxVarSetFlt "*_FCDRDo" 7');_until(q,lambda s:s['stage']==4,60,'the bout before this')
        for n in range(16):
            _until(q,lambda s:s['stage']==2 and all(p['ready'] for p in s['sides']),30,'next pair');time.sleep(.3)
            q.go('player.AuxVarSetFlt "*_FCDRDo" 4');_until(q,lambda s:s['stage']==3,6,'bell')
            q.go('player.AuxVarSetFlt "*_FCDRDo" 7');s=_until(q,lambda s:s['stage']==4,60,'a knockout');done+=1
            print('KNOCKOUT',done,[p['who'] for p in s['sides']],flush=True)
        q.go('player.AuxVarSetFlt "*_FCDRDo" 6')


# ---- How long can you play? ----------------------------------------------

def soak(q,kinds='idle,film,race,robot,travel,film,idle'):
    """Do one thing over and over and see what the game does not give back. Read after everything unused is dropped."""
    room=runpy.run_path(str(q.root/'tools/room.py'));h=room['K'].OpenProcess(0x410,False,q.pid);base=[None]
    def left(tag):
        q.go('pcb');time.sleep(3)
        r=room['look'](h);base[0]=base[0] or r
        print('ROOM %-12s free %4d (%+d since the start), largest piece %4d, private %4d'%(tag,r['free'],r['free']-base[0]['free'],r['largest'],r['private']),flush=True)
    _ready(q);_outside(q,14);_settle(q,14);left('start')
    def film():_film(q,'check-soak',4,lambda:_hold(),False)
    def travel():
        for ref in ('06027FB9 5934 -1707 12','0010636F -74 -913 58'):
            q.go('player.MoveTo '+ref);time.sleep(7);q.dismiss()
    acts=dict(idle=lambda:time.sleep(12),film=film,race=lambda:(q.change(2),time.sleep(1),q.dismiss(),q.change(0),time.sleep(1),q.dismiss()),
              robot=lambda:(q.change(3),time.sleep(1),q.dismiss(),q.change(0),time.sleep(1),q.dismiss()),travel=travel)
    for kind in kinds.split(','):
        for n in range(3):
            try:acts[kind]()
            except RuntimeError as x:print('Trouble',kind,str(x)[:120],flush=True);_shut(q)
            left(f'{kind} {n+1}')
    for line in room['table'](h):print('ROOM',line,flush=True)


# ---- Scenes in files of their own ----

def _from_file(name):
    """Loaded fresh each time, so a scene can be rewritten while the game runs."""
    import sys
    for module in ('pool_table','pool_person'):sys.modules.pop(module,None)
    return runpy.run_path(str(Path(__file__).resolve().parent/(name+'.py')))


def pool_game(q,*options):_from_file('pool_scenes')['pool_game'](q,*options)


def pool_lean(q):_from_file('pool_scenes')['pool_lean'](q)


def pool_long_think(q):_from_file('pool_scenes')['pool_long_think'](q)


def pool_walk_out(q,*options):_from_file('pool_scenes')['pool_walk_out'](q,*options)




def pool_die(q,*a):_from_file('pool_scenes')['pool_die'](q,*a)


def pool_pockets(q):_from_file('pool_scenes')['pool_pockets'](q)


def pool_seat(q,*a):_from_file('pool_scenes')['pool_seat'](q,*a)
def pool_reload(q,*a):_from_file('pool_scenes')['pool_reload'](q,*a)


def pool_bump(q):_from_file('pool_scenes')['pool_bump'](q)


def play(q,*parts):
    """The long playthrough, part by part: tests/playthrough.py."""
    _from_file('playthrough')['play'](q,*parts)
