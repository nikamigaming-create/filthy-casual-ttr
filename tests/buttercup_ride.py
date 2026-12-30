"""Buttercup ground deployment, both collapse controls and reference reuse."""
import time
import math

ESP='Filthy Casual Buttercup.esp'
H='(player.AuxVarGetRef "_FCButtercup").'
VAR='player.AuxVarGetRef "_FCButtercup"'
MOTION='player.AuxVarGetFlt "_FCButtercupMotion"'

def open_world(q):
    q.open_device()
    q.device(7101)
    q.device(7150)
    q.device(7155)
    return page(q)

def page(q):
    p=q.state('wrist-settings-state.json')
    if p.get('pid')!=q.pid or p['title']!='FILTHY / WORLD':raise RuntimeError(('Missing WORLD',p))
    return p

def focus(q,name='Giddyup Buttercup'):
    p=page(q)
    n=p['labels'].index(name)
    for _ in range(p['count']):
        top=7*(p['selected']//7)
        if top<=n<top+7:
            slot=n-top
            return (7120+slot if slot<5 else 7145+slot-5),p['values'][n]
        q.device(7117 if n<top else 7118)
        p=page(q)
    raise RuntimeError(('Scroll',p))

def issue(q,expected=None):
    key,val=focus(q)
    if expected and val!=expected:raise RuntimeError((val,expected))
    q.device(key)

def parts(q):
    for n in range(3,7):
        part=q.expr(f'GetFormFromMod "{ESP}" "00080{n}"')
        if not isinstance(part,str) or not int(part,16):raise RuntimeError(('No part',n))
        for wait in range(6):
            if q.expr('player.GetItemCount '+part):break
            q.go('player.AddItem '+part+' 1 1') if wait in (0,3) else None
            time.sleep(.6)
        q.check('player.GetItemCount '+part,1)

def close(q):
    q.xr('trigger l .99')
    time.sleep(.15)
    q.xr('trigger l 0')
    time.sleep(.43)

def stage(q):
    q.neutral()
    q.check(VAR,'00000000')
    q.go('player.SetWeaponOut 0','set GameHour to 10.0','set timescale to 1',
         'player.AddItem 00020420 1 1','player.EquipItem 00020420 0 1',
         'player.MoveTo VendortronRef -90 -300 4')
    time.sleep(5.2)
    q.dismiss()
    q.pose('head pose 0 1.14 0 0 -4 0','hand r grip pose .21 .63 -.15 0 26 0',
           'hand l grip pose -.22 .64 -.16 0 19 0')
    q.check('player.IsInInterior',0)
    q.check('player.GetDead',0)
    parts(q)
    open_world(q)
    focus(q)

def deploy(q):
    issue(q,'CALL')
    if q.expr(MOTION)!=2:
        raise RuntimeError(('Call rejected',page(q)['note'],focus(q)[1],q.expr('GetActiveMenuMode')))
    q.xr('head to 0 1.14 0 0 -32 0 900')
    close(q)
    time.sleep(1.57)
    q.xr('head to 0 1.14 0 -2 -19 0 1250')
    time.sleep(1.62)
    q.check(MOTION,0)
    q.check(H+'GetDisabled',0)
    q.check('player.AuxVarGetFlt "_FCButtercupBuilt"',1)
    distance=q.expr(H+'GetDistance player')
    if not 135<distance<250:raise RuntimeError(('Landing distance',distance))

def run(q,mode,*args):
    if mode=='stage':stage(q)
    elif mode=='mount':mount(q)
    elif mode=='test':exercise(q)
    elif mode=='restart':restart(q,*args)
    elif mode=='film':film(q)
    elif mode=='approach':approach(q)
    elif mode=='ride':trot(q)
    elif mode=='prompt':prompt(q)
    elif mode=='fold':fold(q)
    elif mode=='grow':q.film('pony-growth',8,lambda:deploy(q),sound=True)
    elif mode=='parts':parts(q)
    elif mode=='open':open_world(q);focus(q)
    elif mode=='issue':issue(q,*args)
    elif mode=='call':
        open_world(q)
        issue(q,*args)
    elif mode=='close':close(q)
    else:raise ValueError(mode)


def ride(q,riding=False):
    s=q.state('bighorner-state.json')
    if s.get('species')!='buttercup' or s.get('active')!=riding:raise RuntimeError(('Wrong horse',str(s)[:325]))
    return s

def mount(q):
    s=ride(q)
    x,y,z=s['back']
    yaw=math.degrees(math.atan2(-x,-z))
    hands,sim=q.core()['nativeGripTracking'],q.state()
    moves=[]
    for index,side in enumerate('lr'):
        p=sim['hand'+side.upper()]['pos']
        offset=.48/math.hypot(x,z)
        aim=[x*(1-offset)+(.15 if index else -.15),y+.12,z*(1-offset)]
        pt=[a+b-d for a,b,d in zip(p,aim,hands[index])]
        moves.append('hand '+side+' to grip '+' '.join(map(str,pt))+f' {yaw} 35 0 860')
    q.pose(*moves, delay=.96)
    try:
        q.pose('grip l 1','grip r 1',delay=.44)
        ride(q,True)
    finally:q.xr('grip l 0','grip r 0')
    q.pose('head to .01 1.13 -.02 0 -31 0 890',
           'hand l to grip -.18 .82 -.38 8 20 -8 810',
           'hand r to grip .18 .82 -.38 -8 20 8 810', delay=1.02)
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0',q.expr(VAR))


def approach(q):
    begin=time.monotonic()
    q.xr('head to 0 1.14 0 0 -25 0 1070','stick l 0 .485')
    try:
        while time.monotonic()-begin<3:
            s=ride(q)
            if math.dist(s['animalPosition'],s['playerPosition'])<94:break
            time.sleep(.025)
        else:raise RuntimeError(('Cannot approach',s['back']))
    finally:q.xr('stick l 0 0')
    time.sleep(.33)

def trot(q):
    s=ride(q,True)
    q.pose('head to 0 1.14 -.03 -8 -56 0 880','hand l to grip -.17 .71 -.25 3 22 -29 820',
           'hand r to grip .17 .71 -.25 -3 22 29 820',delay=.92)
    try:
        q.pose('stick l 0 .54','head to 0 1.14 0 2 -12 0 1570',delay=1.87)
        q.pose('stick l 0 .32','head to 0 1.14 0 0 -25 0 1150',delay=.64)
    finally:q.xr('stick l 0 0')
    time.sleep(.73)
    end=ride(q,True)
    if math.dist(s['position'],end['position'])<80:raise RuntimeError('Horse stayed still')
    q.pose('btn b press 180','hand l to grip -.22 .65 -.182 0 22 0 650',
           'hand r to grip .061 .84 -.43 0 5 0 610',delay=.93)
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0','00000000')

def prompt(q):
    ref=q.expr(VAR)
    for x,y in ((0,.82),(.15,.85),(-.14,.87)):
        if q.expr('GetCrosshairRef')==ref:break
        q.pose(f'hand r to grip {x} {y} -.48 0 6 0 300',delay=.4)
    q.check('GetCrosshairRef',ref)
    q.pose('btn x press 185',delay=.65)
    q.check('GetActiveMenuMode',1001)

def fold(q):
    q.pose('btn a press 165','head to 0 1.14 0 0 -43 0 1790',
           'hand r to grip .241 .604 -.156 -6 26 7 859',delay=.6)
    q.check(MOTION,3)
    time.sleep(1.94)
    q.check(H+'GetDisabled',1)
    q.check(MOTION,0)

def film(q):
    import json
    error=[]
    def take():
        events=[]
        now=time.monotonic()
        def mark(what):
            events.append([round(time.monotonic()-now,3),what])
            (q.session/'pony-take.json').write_text(json.dumps(events))
        try:
            q.check(VAR,'00000000')
            time.sleep(.46)
            mark('call')
            deploy(q)
            ref=q.expr(VAR)
            mark(('horse',ref))
            approach(q)
            mark('mount')
            mount(q)
            mark('ride')
            trot(q)
            mark('dialogue')
            prompt(q)
            time.sleep(1.08)
            mark('collapse')
            fold(q)
            q.pose('head to 0 1.14 0 0 -4 0 1110',delay=.9)
            mark('recall')
            open_world(q)
            focus(q)
            deploy(q)
            q.check(VAR,ref)
            mark('back')
        except Exception as e:
            error.append(e)
            mark(str(e))
    q.film('pony-pocket',33,take,sound=True)
    if error:raise error[0]


def verify_built(q,ref,pocket):
    checks={VAR:ref,H+'GetDisabled':int(pocket),MOTION:0,
            'player.AuxVarGetFlt "_FCButtercupBuilt"':1}
    for n in range(3,7):
        checks[f'player.GetItemCount (GetFormFromMod "{ESP}" "00080{n}")']=0
    for query,want in checks.items():q.check(query,want)

def verify_motion(q,ref):
    import csv,itertools
    with (q.session/'pony-motion.csv').open() as stream:
        rows=list(csv.reader(stream))
    runs=[(int(phase),list(group)) for phase,group in itertools.groupby(rows,key=lambda r:r[2])]
    if [p for p,_ in runs]!=[2,3,2,3]:
        raise RuntimeError(('Duplicate or missing transitions',[p for p,_ in runs]))
    drift=0
    for phase,group in runs:
        vals=[list(map(float,r)) for r in group]
        bounds=(.16,1.) if phase==2 else (1.,.16)
        if len(vals)<20 or (vals[0][5],vals[-1][5])!=bounds or abs(vals[-1][3]-2.07)>.01:
            raise RuntimeError(('Incomplete change',phase,len(vals)))
        for r in vals:
            if (not all(map(math.isfinite,r)) or r[1]!=int(ref,16)
                    or abs(r[4]-r[5])>.001 or max(r[9:])>50):
                raise RuntimeError(('Unexpected scale, actor or feet',r))
            drift=max(drift,math.dist(r[6:8],vals[0][6:8]))
        if any((a[5]-b[5])*(1 if phase==2 else -1)>.0001 for a,b in zip(vals,vals[1:])):
            raise RuntimeError('Direction changed mid-animation')
    if drift>.5:raise RuntimeError(('Sideways drift',drift))
    print('Buttercup',ref,len(rows),'growth and folding samples, max XY drift',drift,flush=True)

def exercise(q):
    stage(q)
    issue(q,'CALL')
    issue(q,'GROWING')
    q.check(MOTION,2)
    close(q)
    time.sleep(2.65)
    ref=q.expr(VAR)
    verify_built(q,ref,False)
    approach(q)
    mount(q)
    trot(q)
    prompt(q)
    fold(q)
    verify_built(q,ref,True)
    q.pose('head pose 0 1.14 0 0 -4 0')
    open_world(q)
    deploy(q)
    verify_built(q,ref,False)
    approach(q)
    prompt(q)
    q.pose('stick l 0 -1',delay=.17)
    q.pose('stick l 0 0',delay=.26)
    q.pose('btn a press 145',delay=.67)
    q.check('player.AuxVarGetFlt "*_FCButtercupChoice"',2)
    verify_built(q,ref,False)
    open_world(q)
    issue(q,'COLLAPSE')
    issue(q,'FOLDING')
    q.check(MOTION,3)
    close(q)
    time.sleep(2.65)
    verify_built(q,ref,True)
    verify_motion(q,ref)
    print('Buttercup assembly, boarding, dismount, choice and WORLD row passed',flush=True)
    return ref

def restart(q,cold):
    if not cold.get('reload'):
        cold['horse']=exercise(q)
        return
    q.dismiss()
    verify_built(q,cold['horse'],True)
    q.pose('head pose 0 1.14 0 0 -4 0')
    open_world(q)
    deploy(q)
    verify_built(q,cold['horse'],False)
    print('Buttercup cold reload, same horse recalled without parts',cold['horse'],flush=True)

