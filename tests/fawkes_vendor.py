"""Private Gun Runners encounter. All rider inputs use XR and native game commands."""
import time, math, json
from pete_scene import read_panel
F='MQ08FawkesRef.'
def commands(q,*lines):
    q.ttr('\nconsole '.join(lines))
def target(i):
    return f'(player.AuxVarGetRef "*_FCV{i}").'
def difference(a):
    return (a+180)%360-180

def stage(q,ride,mount):
    q.neutral()
    q.check('GetFormFromMod "Fallout3.esm" "02D9CF"','0602D9CF')
    q.check('player.GetRace','00000019')
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0','00000000')
    q.go('player.SetWeaponOut 0','set GameHour to 16.4','set timescale to 1',
         'player.AddItem 00020420 1 1','player.EquipItem 00020420 0 1',
         'player.AddItem 0000434F 1 1','player.AddItem 00004241 72 1',
         'player.MoveTo VendortronRef 0 -214 5')
    time.sleep(5.3)
    q.dismiss()
    q.pose('head pose 0 1.14 0 0 6 0','spectator off',delay=.3)
    for _ in range(5):
        diff=difference(-q.expr('player.GetAngle Z'))
        if abs(diff)<4:break
        rate=1 if abs(diff)>40 else .45
        try:q.pose(f'stick r {math.copysign(rate,diff)} 0',delay=max(.026,abs(diff)/(120*rate)-.025))
        finally:q.pose('stick r 0 0',delay=.33)
    if abs(difference(q.expr('player.GetAngle Z')))>7:raise RuntimeError('Approach heading')
    q.go(F+'SetPlayerTeammate 1',F+'SetRestrained 1',F+'MoveTo player 0 58 0')
    time.sleep(1)
    q.go(F+'SetAngle Z .1',F+'AddItem 0601A333 1 1',F+'EquipItem 0601A333 0 1')
    time.sleep(.85)
    q.check(F+'GetEquippedObject 5','0601A333')
    q.check(F+'GetPlayerTeammate',1)
    q.check(F+'GetExcludedCombatActions',0)
    q.check(F+'IsInCombat',0)
    mount(q,release_fixture=True)
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0','0602D9CF')
    if int(q.expr('player.AuxVarGetFlt "_FC_CreatureRide" 1'))&10!=10:
        raise RuntimeError('Missing owned restraint or combat support')
    return ride(q)

def goodbye(q):
    q.check('GetMenuTargetRef 1009','000F2EAA')
    for _ in range(26):
        if q.expr('GetUIFloat "DialogMenu/NOGLOW_BRANCH/DM_TopicList/visible"')==1:break
    else:raise RuntimeError('No visible Vendortron choices')
    time.sleep(.38)
    for _ in range(4):
        q.pose('stick l 0 -.92',delay=.158)
        q.pose('stick l 0 0',delay=.212)
    q.pose(f'btn a press {q.held(170)}',delay=.4)
    q.xr('head to 0 1.14 0 0 -34 0 1180','hand r to grip .237 .477 -.085 -5 49 32 810')
    for _ in range(23):
        if q.expr('GetActiveMenuMode')==0:return
    raise RuntimeError('Dialogue still open')

def turn(q,ride,to):
    last=None
    start=time.monotonic()
    try:
        while time.monotonic()-start<5:
            delta=difference(to-ride(q)['heading'])
            if abs(delta)<2:return
            amount=math.copysign(1 if abs(delta)>19 else .43 if abs(delta)>9 else .208,delta)
            if amount!=last:
                q.xr(f'stick r {amount} 0')
                last=amount
            time.sleep(.012)
        raise RuntimeError(('Turn incomplete',delta))
    finally:q.xr('stick r 0 0')

def squad(q,ride):
    x,y,z=ride(q)['position']
    refs=[]
    commands(q,'tcai','tdetect')
    try:
        for i,(d,l) in enumerate([(526,15),(672,-64),(782,100)]):
            ref=q.expr(f'player.PlaceAtMe 000F1C1B 1 {d} 2')
            if not isinstance(ref,str) or not ref.startswith('FF'):raise RuntimeError(ref)
            refs.append(ref)
            commands(q,f'player.AuxVarSetRef "*_FCV{i}" {ref}',
                     f'{ref}.SetPos X {x+l:.2f}',f'{ref}.SetPos Y {y-d:.2f}',f'{ref}.SetPos Z {z+9:.2f}',
                     f'{ref}.SetAngle Z .01',f'{ref}.SetAV Confidence 4',f'{ref}.SetSpeedMult 30',
                     f'{ref}.AddItem 0000434F 1 1',f'{ref}.AddItem 00004241 100 1',f'{ref}.EquipItem 0000434F 1 1')
        time.sleep(.38)
        commands(q,*[f'{ref}.Disable' for ref in refs])
        time.sleep(.35)
    finally:commands(q,'tdetect','tcai')
    for i,ref in enumerate(refs):
        q.check(f'player.AuxVarGetRef "*_FCV{i}"',ref)
        q.check(target(i)+'GetDisabled',1)
        q.check(target(i)+'GetDead',0)
    return refs

def hand(side,up,ms):
    s=-1 if side=='l' else 1
    x,y,z,yaw,pitch=(s*.123,.86,-.128,53*s,25) if up else ((-.05 if s<0 else .006),.465,-.181,s*57,7)
    return f'hand {side} to grip {x} {y} {z} {yaw} {pitch} {-86*s} {ms}'

def dirge(q):
    q.pose('grip l 0','grip r 0','head to 0 1.14 -.015 0 -62 0 875',
           hand('l',True,700),hand('r',True,700),delay=.97)
    t=time.monotonic()
    for at,side in ((0,'l'),(.54,'l'),(1.08,'l'),(1.47,'r'),(1.72,'l'),
                    (2.4,'r'),(2.94,'r'),(3.45,'l'),(4.13,'l')):
        time.sleep(max(0,t+at-time.monotonic()))
        q.pose(hand(side,False,166),delay=.185)
        q.xr(hand(side,True,195))
    q.pose('head to 0 1.14 -.02 2 -33 0 1110',delay=.6)

def encounter(q,ride,record=False):
    refs=[q.expr(f'player.AuxVarGetRef "*_FCV{i}"') for i in range(3)]
    if refs==['00000000']*3:refs=squad(q,ride)
    for i,ref in enumerate(refs):
        if not ref.startswith('FF'):raise RuntimeError('No staged squad')
        q.check(target(i)+'GetDisabled',1)
    def action():
        start=time.monotonic()
        data=[]
        def note(*details):
            data.append([round(time.monotonic()-start,3),*details])
            (q.session/'encounter.json').write_text(json.dumps(data))
        note('squad',refs)
        # Both hands can acquire an interaction. Park the free hand
        # clear of the carrier's Talk prompt before targeting the vendor.
        q.pose('head to 0 1.14 0 0 -34 0 570','hand r to grip .14 .86 -.52 8 10 0 680',
               'hand l to grip -.42 .75 -.08 0 25 0 600','stick l 0 0',delay=.85)

        talk(q,note)
        side,dist=read_panel(q.session,q.pid,q.state)
        yaw=38 if side<0 else -29
        q.xr(f'head to 0 1.14 .01 {yaw} -22 0 890','hand r to grip .245 .54 -.12 -5 50 32 750')
        note('dialogue',side,dist)
        time.sleep(2.51)
        goodbye(q)
        note('goodbye')
        q.xr('head to 0 1.14 0 10 -20 0 650','hand r to grip .22 .685 -.19 -6 38 15 720')
        q.command('sc_weapons')
        q.command('sc_pick 0000434F')
        turn(q,ride,-152)
        if not record:
            note('ammo',q.expr(F+'GetCurrentAmmoRounds'),q.expr('player.GetCurrentAmmoRounds'))
        commands(q,*[r+'.Enable' for r in refs])
        turn(q,ride,-175)
        commands(q,*[r+'.StartCombat player' for r in refs])
        note('attack',ride(q)['position'])
        q.xr('head to 0 1.14 0 -3 -21 0 780','hand r to grip .093 .908 -.24 5 40 0 690')
        q.check('player.IsWeaponOut',1)
        fight=time.monotonic()
        dead=set()
        last=0
        done=set()
        try:
            for k in range(64):
                dt=time.monotonic()-fight
                if dt>=.12 and 1 not in done:
                    q.xr('stick l 0 .415')
                    done.add(1)
                if dt>=2.1 and 2 not in done:
                    q.xr('hand r to grip .076 .865 -.222 2 31 0 680','head to 0 1.14 0 -4 -28 0 1060','stick r -.203 0')
                    done.add(2)
                if dt>=3.12 and 3 not in done:
                    q.xr('stick r 0 0')
                    done.add(3)
                if dt>=4.2 and 4 not in done:
                    q.xr('stick l 0 0')
                    done.add(4)
                if dt>last+.37 and dt<8.5:
                    q.xr('trigger r pull 149')
                    last=dt
                s=ride(q)
                key=k%6
                if key<3:
                    val=q.expr(target(key)+'GetDead')
                    if val:dead.add(key)
                else:val=q.expr([F+'GetCurrentAmmoRounds',F+'GetCombatTarget','player.GetCurrentAmmoRounds'][key-3])
                note(key,val,s['position'][:2],s['heading'],s['assist'],s['aimOffset'],s['moveMode'])
                if len(dead)==3:break
                if (record and time.monotonic()-start>25) or dt>15:break
        finally:q.xr('stick l 0 0','stick r 0 0','trigger r 0')
        if len(dead)!=3:raise RuntimeError(('Survivors',dead))
        note('all dead')
        if not record:
            note('spent',q.expr(F+'GetCurrentAmmoRounds'),q.expr('player.GetCurrentAmmoRounds'))
        q.xr('hand r to grip .264 .595 -.14 -6 17 12 750','head to 0 1.14 0 0 -38 0 940')
        time.sleep(.42)
        commands(q,'player.SetWeaponOut 0','player.UnequipItem 0000434F 0 1')
        time.sleep(.87)
        q.check('player.IsWeaponOut',0)
        for _ in range(33):
            if not ride(q)['assist']:break
            time.sleep(.09)
        before=q.state()['handPulses']
        note('dirge',before)
        dirge(q)
        after=q.state()['handPulses']
        notes=[b-a for a,b in zip(before,after)]
        note('finish',after,notes)
        if notes!=[6,3]:raise RuntimeError(('Nine-note dirge',notes))
    if not record:
        action()
        return
    fail=[]
    def take():
        try:action()
        except Exception as e:fail.append(e)
    q.film('fawkes-vendor',33,take,sound=True)
    if fail:raise fail[0]

def run(q,ride,mount,mode,*args):
    if mode=='stage':stage(q,ride,mount)
    elif mode=='test':
        stage(q,ride,mount)
        encounter(q,ride)
        verify(q,ride)
    elif mode=='film':encounter(q,ride,True)
    elif mode=='again':
        q.reset_fixture()
        stage(q,ride,mount)
        encounter(q,ride,True)
    elif mode=='goodbye':goodbye(q)
    elif mode=='resume':
        encounter(q,ride)
        verify(q,ride)
    elif mode=='squad':squad(q,ride)
    elif mode=='dirge':dirge(q)
    elif mode=='reprise':
        for i in range(3):q.check(target(i)+'GetDead',1)
        q.pose('head to 0 1.14 0 0 -37 0 600','hand r to grip .23 .52 -.14 0 32 -16 740','hand l to grip -.23 .51 -.14 0 32 16 740',delay=1)
        q.film('fawkes-dirge',8,lambda:dirge(q),sound=True)
    else:raise ValueError(mode)


def verify(q,ride):
    events=json.loads((q.session/'encounter.json').read_text())
    firing=[row for row in events if isinstance(row[1],int)]
    keyed={row[1]:row[2:] for row in events if isinstance(row[1],str)}
    if not {'A','dialogue','goodbye','attack','finish'}<=keyed.keys():
        raise RuntimeError('Incomplete mounted dialogue or gestures')
    if not firing or not any(r[5] and r[7] for r in firing):
        raise RuntimeError('No native combat while riding')
    travel=max(math.dist(keyed['attack'][0][:2],r[3]) for r in firing)
    spent=[a-b for a,b in zip(keyed['ammo'],keyed['spent'])]
    if min(spent)<=0 or travel<50:raise RuntimeError(('Missing movement or shooting',travel,spent))
    killers=[q.expr(target(i)+'GetKiller') for i in range(3)]
    if '0602D9CF' not in killers:raise RuntimeError(('Fawkes never assisted',killers))
    s=ride(q)
    if s['assist'] or s['fev'] or s['wildChallenge']:raise RuntimeError('Companion state leaked')
    q.check(F+'GetExcludedCombatActions',0)
    q.pose(f'btn b press {q.held(215)}',delay=1.1)
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0','00000000')
    for key,want in [('GetPlayerTeammate',1),('GetRestrained',0),('GetExcludedCombatActions',0),
                     ('GetDead',0),('IsInCombat',0)]:
        q.check(F+key,want)
    if q.core()['seatContext']!=0:raise RuntimeError('Standing pose not restored')
    print('Fawkes vendor passed. Travel',round(travel),'shots from Fawkes and rider',spent,
          'killers',killers,'pulses',keyed['finish'][-1],'teammate restored',flush=True)


def talk(q,note):
    q.check('GetActiveMenuMode',0)
    q.check('GetCrosshairRef','000F2EAA')
    q.check('VendortronRef.IsInCombat',0)
    q.check('GetCrosshairRef','000F2EAA')
    note('A',q.expr('VendortronRef.GetDistance player'))
    q.pose(f'btn a press {q.held(177)}',delay=.52)
    for _ in range(8):
        if q.expr('GetMenuTargetRef 1009')=='000F2EAA':
            q.check('GetActiveMenuMode',1009)
            return
        time.sleep(.1)
    raise RuntimeError(('No vendor dialogue after A',q.expr('GetActiveMenuMode'),
                        q.expr('GetCrosshairRef'),q.expr('VendortronRef.GetDistance player')))

