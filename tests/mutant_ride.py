"""Isolated Core Plus exercise of a generic wild mutant's one-ride lease."""
import csv
import math
import time

REF='player.AuxVarGetRef "*_FCWild"'
W='('+REF+').'
LEASE='player.AuxVarGetRef "_FC_CreatureRide" 0'
FLAGS='player.AuxVarGetFlt "_FC_CreatureRide" 1'

def state(q):
    return q.state('bighorner-state.json')

def stage(q):
    q.neutral()
    q.check(LEASE,'00000000')
    q.check('player.GetRace','00000019')
    q.go('player.SetWeaponOut 0','set GameHour to 12.4','set timescale to 1',
         'player.AddItem 00020420 1 1','player.EquipItem 00020420 0 1',
         'tdetect','tcai','player.MoveTo 06027FB9 6084 -1707 12')
    time.sleep(5.4)
    q.dismiss()
    q.go('player.SetAngle Z -90')
    ref=q.expr('player.PlaceAtMe 06027FB2 1 90 0')
    if not ref.startswith('FF'):raise RuntimeError(('Spawn',ref))
    q.go(f'player.AuxVarSetRef "*_FCWild" {ref}',ref+'.SetRestrained 1',
         ref+'.MoveTo player -58 0 4')
    time.sleep(1.4)
    q.go(ref+'.SetAngle Z 270')
    q.pose('head pose 0 1.14 0 0 6 0',delay=.7)
    q.check(W+'GetBaseObject','06027FB2')
    q.check(W+'GetPlayerTeammate',0)
    q.check(W+'GetDead',0)
    q.check(W+'IsInCombat',0)
    q.check('player.IsSneaking',0)
    return ref

def sneak(q):
    if not q.expr('player.IsSneaking'):
        q.pose('stick r 0 -1',delay=.24)
        q.pose('stick r 0 0',delay=.68)
    q.check('player.IsSneaking',1)
    if not q.state('deathclaw-eligibility.json').get('eligible'):
        raise RuntimeError('Unseen rear approach failed')

def reach(q):
    s=state(q)
    x,y,z=s['back']
    yaw=math.degrees(math.atan2(-x,-z))
    reach=1-.35/math.hypot(x,z)
    hands,sim=q.core()['nativeGripTracking'],q.state()
    moves=[]
    for i,side in enumerate('lr'):
        p=sim['hand'+side.upper()]['pos']
        aim=[x*reach+(.22 if i else -.22),y-.19,z*reach]
        target=[a+b-d for a,b,d in zip(p,aim,hands[i])]
        moves.append('hand '+side+' to grip '+' '.join(map(str,target))+f' {yaw} 74 {9 if i else -9} 600')
    q.pose(*moves,delay=.74)

def grab(q):
    ref=q.expr(REF)
    reach(q)
    q.go(ref+'.SetRestrained 0')
    try:
        q.pose('grip l 1','grip r 1',delay=.42)
        q.check(LEASE,ref)
    finally:q.xr('grip l 0','grip r 0')
    q.pose('head to 0 1.14 0 0 -35 0 760',
           'hand l to grip -.237 .477 -.085 5 49 -32 640',
           'hand r to grip .237 .477 -.085 -5 49 32 640',delay=.83)
    q.pose('grip l 1','grip r 1',delay=.43)
    s=state(q)
    if not s['active'] or not s['wildChallenge'] or s['held']!=[1,1] or s['fev']:
        raise RuntimeError(('Missing grips at challenge start',s))
    print('Wild challenge started',ref,flush=True)

def run(q,mode,*args):
    if mode=='stage':stage(q)
    elif mode=='sneak':sneak(q)
    elif mode=='reach':reach(q)
    elif mode=='grab':grab(q)
    elif mode=='hold':hold(q,True)
    elif mode=='notice':notice(q)
    elif mode=='fight':fight(q)
    elif mode=='restart':restart(q,*args)
    elif mode=='companions':
        prepare_named(q)
        named(q,'lily')
        q.go('LilyRef.SetRestrained 1','LilyRef.MoveTo player 800 0 10')
        time.sleep(.45)
        named(q,'dog')
    elif mode=='prepare-named':prepare_named(q)
    elif mode in ('lily','dog'):named(q,mode)
    elif mode=='finish':finish(q)
    elif mode in ('start','test'):
        stage(q)
        sneak(q)
        grab(q)
        # Release the staging pauses for the entire challenge, including
        # every buck and the transition from hostile actor to temporary ally.
        q.go('tdetect','tcai')
        notice(q)
        hold(q,True)
        if q.expr(W+'GetCombatTarget')=='00000014':
            raise RuntimeError('Temporary ally still targeting player')
        if mode=='test':
            q.go('tcai','tdetect')
            fight(q)
            finish(q)
    else:raise ValueError(mode)


def hold(q,check_prompt=False):
    seen=set()
    start=time.monotonic()
    last=-1
    while time.monotonic()-start<85:
        s=state(q)
        if not s or not s.get('active'):raise RuntimeError(('Lost ride',s))
        if s['controlled']:
            if not s['fev'] or s['wildChallenge'] or 'injector' not in s:
                raise RuntimeError(('Missing injector',s))
            break
        if s['warning']:seen.add(int(s['seconds']//10))
        if last==s['seconds'] and q.expr('GetActiveMenuMode')==1001:
            q.dismiss()
            time.sleep(.16)
            if state(q)['held']==[0,0]:
                if check_prompt:raise RuntimeError('Message dropped both grips')
                q.pose('grip l 0','grip r 0',delay=.09)
                q.pose('grip l 1','grip r 1',delay=.15)
        last=s['seconds']
        time.sleep(.17)
    else:raise RuntimeError('Challenge never ended')
    q.pose('grip l 0','grip r 0')
    q.check(W+'GetPlayerTeammate',1)
    q.check(W+'GetShouldAttack player',0)
    if int(q.expr(FLAGS))&62!=62:raise RuntimeError('Temporary ownership not saved')
    print('Injector engaged',s['seconds'],'warnings',sorted(seen),flush=True)


def notice(q):
    s=state(q)
    if not s['active'] or s['held']!=[1,1]:raise RuntimeError('Missing initial grips')
    q.go('MessageBoxEx "Ride notice|OK"')
    time.sleep(.36)
    q.check('GetActiveMenuMode',1001)
    q.pose('btn a press 167',delay=.7)
    q.check('GetActiveMenuMode',0)
    s=state(q)
    if not s['active'] or s['held']!=[1,1]:
        raise RuntimeError(('Grips lost at notice',s))
    print('Carried both existing grips through MessageMenu',flush=True)

def released(q,ref):
    checks={LEASE:'00000000',W+'GetPlayerTeammate':0,W+'GetDead':0,
            W+'GetRestrained':0,W+'GetExcludedCombatActions':0,REF:ref}
    for query,want in checks.items():q.check(query,want)
    if q.expr(W+'GetShouldAttack player')<=0:
        raise RuntimeError('Hostility was not restored')
    for _ in range(10):
        if q.expr(W+'GetCombatTarget')=='00000014':break
        time.sleep(.12)
    else:raise RuntimeError('Mutant did not resume combat against the rider')
    if q.core()['seatContext']!=0:raise RuntimeError('Still mounted')
    print('Released alive, targeting player, no restraint or travel mask',flush=True)


def fight(q):
    """The enemy attacks the rider. The carrier is never assigned a target."""
    ref=q.expr(REF)
    if not state(q)['fev']:raise RuntimeError('No injector')
    # Head back along the traversed lane, away from the end of the Mall.
    def delta():
        return (90-state(q)['heading']+180)%360-180
    try:
        start=time.monotonic()
        while abs(delta())>3:
            if time.monotonic()-start>5:raise RuntimeError('Steering')
            steer=math.copysign(1 if abs(delta())>15 else .32,delta())
            q.pose(f'stick r {steer} 0',delay=.09)
    finally:q.xr('stick r 0 0')
    time.sleep(.2)
    x,y,z=state(q)['position']
    foe=q.expr('player.PlaceAtMe 000F1C1B 1 490 0')
    if not foe.startswith('FF'):raise RuntimeError(('Enemy',foe))
    target='(player.AuxVarGetRef "*_FCWildEnemy").'
    q.go(f'player.AuxVarSetRef "*_FCWildEnemy" {foe}',f'{foe}.SetPos X {x+454:.2f}',
         f'{foe}.SetPos Y {y+53:.2f}',f'{foe}.SetPos Z {z+8:.2f}',
         foe+'.SetAV Confidence 4',foe+'.SetSpeedMult 30')
    q.check(target+'GetDead',0)
    print('Wild encounter',ref,'weapon',q.expr(W+'GetEquippedObject 5'),
          'attacker',foe,'HP',q.expr(target+'GetAV Health'),flush=True)
    q.go('tcai','tdetect',foe+'.StartCombat player')
    seen=False
    try:
        q.xr('stick l 0 .44')
        start=time.monotonic()
        while time.monotonic()-start<2.0:
            s=state(q)
            if not s.get('active') or not s['fev']:raise RuntimeError('Lost mount during fight')
            seen=seen or s['assist'] and s['moveMode']!=0
            time.sleep(.04)
    finally:q.xr('stick l 0 0')
    distance=math.dist((x,y,z),state(q)['position'])
    if not seen or distance<18:raise RuntimeError(('No assisted travel',seen,distance))
    # Allow the native AI time to draw, fire and reload. Keep the rider
    # stationary after the drive and require actual kill credit.
    next_report=0
    while time.monotonic()-start<20:
        if q.expr(target+'GetDead'):break
        elapsed=time.monotonic()-start
        if elapsed>=next_report:
            print('Wild assist',round(elapsed,1),'target',q.expr(W+'GetCombatTarget'),
                  'weapon',q.expr(W+'GetEquippedObject 5'),'rounds',q.expr(W+'GetCurrentAmmoRounds'),
                  'attacker HP',q.expr(target+'GetAV Health'),flush=True)
            next_report=elapsed+3
        time.sleep(.11)
    q.check(target+'GetDead',1)
    q.check(target+'GetKiller',ref)
    print('Wild mutant chose and killed attacker during ride, travel',round(distance),flush=True)

def finish(q):
    ref=q.expr(REF)
    q.check(W+'GetPlayerTeammate',1)
    q.pose('btn b press 205',delay=1.05)
    released(q,ref)
    with (q.session/'mutant-events.csv').open() as stream:
        rows=[r for r in csv.reader(stream) if r[2]==str(int(ref,16))][-5:]
    if [r[1] for r in rows]!=['challenge','engaged','before','pop','clear']:
        raise RuntimeError(('Unexpected injector events',rows))
    _,engaged,before,pop,clear=rows
    if not (engaged[4:]==['1','0','1','0'] and before[3]==pop[3] and float(pop[3])>0
            and pop[4]=='0' and float(pop[5])>0 and pop[6:]==['1','1']
            and clear[6:]==['0','0'] and 600<=int(clear[0])-int(pop[0])<=1150):
        raise RuntimeError(('Release damaged actor or leaked effects',rows))
    print('Injector, temporary ally, harmless release and effect cleanup passed',pop[3],'HP',flush=True)


def companion(q,name,identifier,base):
    """Original companion references. Set teammate status only in the fixture."""
    q.neutral()
    q.check(LEASE,'00000000')
    a=name+'.'
    q.check(a+'GetBaseObject',base)
    q.check(a+'GetDead',0)
    q.go('player.SetWeaponOut 0','player.SetAngle Z -90',a+'SetPlayerTeammate 1',
         a+'SetRestrained 1',a+'MoveTo player -58 0 4')
    if q.expr(a+'GetDisabled'):q.go(a+'Enable')
    time.sleep(1.5)
    q.go(a+'SetAngle Z 270')
    q.pose('head pose 0 1.14 0 0 6 0',delay=.81)
    q.check(a+'GetPlayerTeammate',1)
    s=state(q)
    if s.get('ref')!=int(identifier,16) or s['species']!='supermutant':
        raise RuntimeError(('Wrong teammate',name,s))
    reach(q)
    q.go(a+'SetRestrained 0')
    try:
        q.pose('grip l 1','grip r 1',delay=.51)
        q.check(LEASE,identifier)
    finally:q.xr('grip l 0','grip r 0')
    q.pose('head to 0 1.14 0 0 -35 0 760',
           'hand l to grip -.237 .477 -.085 5 49 -32 640',
           'hand r to grip .237 .477 -.085 -5 49 32 640',delay=.85)
    start=state(q)
    if not (start['active'] and start['controlled'] and not start['wildChallenge'] and not start['fev']):
        raise RuntimeError(('Companion did not bypass injector',start))
    try:
        q.pose('stick l 0 .53',delay=2.1)
    finally:q.xr('stick l 0 0')
    time.sleep(.66)
    travel=math.dist(start['position'],state(q)['position'])
    if travel<60:raise RuntimeError((name,'No movement',travel))
    q.pose('btn b press 204',delay=1.1)
    q.check(LEASE,'00000000')
    for key,want in [('GetPlayerTeammate',1),('GetDead',0),('GetRestrained',0),('IsInCombat',0)]:
        q.check(a+key,want)
    print('Friendly companion',name,'travel',round(travel),'immediate control and friendly dismount',flush=True)

def named(q,who):
    if who=='lily':companion(q,'LilyRef','0013D830','0013D834')
    elif who=='dog':companion(q,'NVDLC01GodREF','0100E414','0100E413')
    else:raise ValueError(who)

def prepare_named(q):
    q.neutral()
    q.go('set GameHour to 12.4','set timescale to 1','tdetect','tcai',
         'player.MoveTo 06027FB9 6084 -1707 12')
    time.sleep(5.4)
    q.dismiss()


def restart(q,cold):
    if not cold.get('reload'):
        stage(q)
        sneak(q)
        grab(q)
        notice(q)
        hold(q,True)
        cold['carrier']=q.expr(REF)
        q.check(LEASE,cold['carrier'])
        q.check(W+'GetPlayerTeammate',1)
        q.check(W+'GetRestrained',1)
        q.neutral()
        print('Saving during a controlled wild ride',cold['carrier'],flush=True)
        return
    # Give the game time to restore the player, keeping incoming fire
    # out of the separate inventory/cell persistence check.
    q.go('tcai')
    q.dismiss()
    q.check(LEASE,'00000000')
    ref=cold['carrier']
    if not ref.startswith('FF'):raise RuntimeError('Unexpected test actor')
    q.go(f'player.AuxVarSetRef "*_FCWild" {ref}')
    q.check(W+'GetBaseObject','06027FB2')
    q.check(W+'GetDead',0)
    q.check(W+'GetPlayerTeammate',0)
    q.check(W+'GetRestrained',0)
    q.check(W+'GetExcludedCombatActions',0)
    if q.expr(W+'GetShouldAttack player')<=0 or q.core()['seatContext']!=0:
        raise RuntimeError('Saved ride failed to release')
    print('Wild ride cold reload passed, detached on foot with original hostile actor',ref,flush=True)

