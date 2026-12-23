"""Private Live-Stim, physical cell and menu regression in the combined slot."""
import sys
import time
from race_scenes import family

POWER = (
    ('20772',12),('4485',18),('6B53E',8),
    ('158313',12),('158312',18),('158311',8),
    ('1582DF',15),('15830B',23),('15830D',10),
    ('1582E0',18),('15830C',27),('15830E',12),
    ('G00872',16),('G00873',24),('G00874',11),('33BC6',50))

def confirm(q,**expected):
    data=q.core()
    wrong={k:(data.get(k),v) for k,v in dict(pid=q.pid,**expected).items() if data.get(k)!=v}
    if wrong:raise RuntimeError(('charger',wrong))
    return data


def draw(q,hand='r',robot=True):
    x='.045' if hand=='r' else '-.045'
    h=int(hand=='r')
    q.pose(f'hand {hand} grip pose {x} 1.01 .04 0 15 0',f'grip {hand} 0',delay=.55)
    q.pose(f'grip {hand} 1',delay=.42)
    if robot:
        confirm(q,repairHeld=True,repairHand=h,repairCircle=True,nativeStimHand=-1)
    else:
        confirm(q,nativeStimHand=h)


def stow(q,hand='r',robot=True):
    q.pose(f'grip {hand} 0',delay=.46)
    confirm(q,nativeStimHand=-1,**({'repairHeld':False} if robot else {}))


def wheel(q):
    q.pose('input clear','head pose 0 1.14 0 0 -9 0',
           'hand l grip pose -.35 .60 -.10 0 0 0','hand r grip pose .35 .60 -.10 0 0 0',delay=.55)
    for cmd,wait in (('r on',.18),('l on',.09),('l off',.11),('l on',.15)):
        q.pose('thumbrest '+cmd,delay=wait)
    q.pose('thumbrest l off','thumbrest r off',delay=.55)
    snap=confirm(q,openHand=0)
    if (not snap['previews'] or snap['previews'][0]['slot']!=0 or
            any(p['form'] in (0x15169,0xccef2) for p in snap['previews'])):
        raise RuntimeError(('Incorrect robot Aid wheel',snap['previews']))
    return snap


def select(q,snap):
    x,y,z=snap['previews'][0]['tracking']
    y-=snap['trackedHead'][1]-1.14
    # Approach from above. A direct diagonal from the right hip runs
    # across slot one under native tracking smoothing.
    q.pose(f'hand r grip pose {x:.4f} {y+.18:.4f} {z+.27:.4f} -14 0 2',delay=.67)
    confirm(q,openHand=0,nativeGrabHand=-1)
    q.pose(f'hand r to grip {x:.4f} {y:.4f} {z:.4f} -14 0 2 425',delay=.95)
    confirm(q,openHand=-1,nativeStimHand=-1,nativeGrabHand=-1,aidHand=-1,repairHeld=bool(snap['repairCount']))


def gear(q,amount):
    page,_=q.gear_row()
    row=page['labels'].index('Robot repair')
    if page['selected']//7!=row//7 or page['values'][row]!=(f'{amount} READY' if amount else '0 EMPTY'):
        raise RuntimeError(('Robot repair row',row,page['values'][row],amount))
    return row


def press(q,amount):
    q.device((7120,7121,7122,7123,7124,7145,7146)[gear(q,amount)%7])


def stock(q):
    return [(q.expr(f'GetFormFromMod "GunRunnersArsenal.esm" "{form[1:]}"') if form[0]=='G' else
             form.zfill(8),hp) for form,hp in POWER]


def supplies(q,wrist=True):
    cells=stock(q)
    for item,hp in cells:
        n=int(q.expr('player.GetItemCount '+item))
        if n:q.go(f'player.RemoveItem {item} {n} 1')
    time.sleep(.62)
    confirm(q,repairCount=0)
    select(q,wheel(q))
    q.go('player.RestoreAV Health 1000',*(f'player.AddItem {i} 1 1' for i,_ in cells))
    time.sleep(.6)
    maximum=q.expr('player.GetAV Health')
    stim=q.expr('player.GetItemCount Stimpak')
    q.gear(3,wrist)
    try:
        press(q,len(cells))
        gear(q,len(cells))
        q.check('player.GetAV Health',maximum)
        for index,(item,hp) in enumerate(cells):
            total=len(cells)-index
            confirm(q,repairCount=total,repairSource=int(item,16))
            q.go('player.DamageAV Health 55')
            before=q.expr('player.GetAV Health')
            press(q,total)
            q.check('player.GetAV Health',before+hp)
            q.check('player.GetItemCount '+item,0)
            gear(q,total-1)
            q.go('player.RestoreAV Health 55')
            print('Power source',item,'restored',hp,'left',total-1,flush=True)
        q.go('player.DamageAV Health 12')
        press(q,0)
        q.check('player.GetAV Health',maximum-12)
        q.check('player.GetItemCount Stimpak',stim)
    finally:
        q.gear_close(wrist)


def tiers(q):
    for level,dt in ((9,12),(10,16),(19,16),(20,20),(30,24),(40,28),(50,28)):
        q.go(f'player.SetLevel {level}')
        time.sleep(.6)
        q.go('CloseAllMenus')
        time.sleep(1.1)
        q.check('player.GetLevel',level)
        q.check('player.GetAV DamageThreshold',dt)
        print('Factory Armor level',level,'DT',dt,flush=True)


def positions(q,side='r',height=1.14):
    """Use the two real tracked forearms. Keep the hand short of the wrist UI."""
    right=side=='r'
    sign=1 if right else -1
    dest='l' if right else 'r'
    head=f'head pose 0 {height} 0 {sign*14} -24 0'
    arm=f'hand {dest} grip pose {sign*-.068} {height-.053} -.408 {-sign*58} 15 {-sign*61}'
    grip=f'hand {side} grip pose {sign*.063} {height-.22} -.245 {sign*39} 12 {-sign*40}'
    q.pose(head,arm,grip,delay=.65)
    snap=confirm(q,repairHeld=True,repairHand=int(right))
    if snap['repairRange']<.165:raise RuntimeError(('No space to rearm',snap['repairRange']))
    move=[a-b for a,b in zip(snap['repairTarget'],snap['repairTerminal'])]
    return head,arm,grip,move


def connect(q,side='r',partial=False):
    _,_,away,move=positions(q,side)
    src=away.split()
    for i,m in enumerate(move):src[4+i]=str(round(float(src[4+i])+.80*m,4))
    before=confirm(q,repairHeld=True)
    taps=q.state()['handPulses']
    q.pose(' '.join(src),delay=.23 if partial else 1.26)
    if partial:q.pose(away,delay=.48)
    snap=confirm(q,repairHeld=True,repairCount=before['repairCount']-int(not partial))
    val=q.state()
    print('Arm transfer',side,src[4:7],snap['repairRange'],snap['repairCount'],
          taps,val['handPulses'],val['lastVibration'],flush=True)
    if partial:return
    expected=[(115<<8)|235,(65<<8)|170]
    if side=='l':expected.reverse()
    if (snap['repairKicks']!=before['repairKicks']+1 or val['lastVibration']!=expected or
            any(new<=old for old,new in zip(taps,val['handPulses']))):
        raise RuntimeError('Expected repair kick for both hands')
    time.sleep(.85)
    confirm(q,repairHeld=True,repairCount=snap['repairCount'])


def demonstration(q):
    """Two charges in a continuous composed right eye, with process audio."""
    q.neutral()
    q.verify(3)
    q.check('GetActiveMenuMode',0)
    q.check('player.GetItemCount Stimpak',0)
    n=int(q.expr('player.GetItemCount 20772'))
    if n!=2:q.go('player.'+('AddItem' if n<2 else 'RemoveItem')+f' 20772 {abs(2-n)} 1')
    q.go('player.RestoreAV Health 250','player.DamageAV Health 84')
    q.pose('input clear','head pose 0 1.14 0 6 -12 0',
           'hand l grip pose -.21 .858 -.37 -27 24 -50','hand r grip pose .196 .86 -.34 14 31 18',delay=.85)
    start=confirm(q,repairCount=2,repairHeld=False,repairSource=0x20772)
    before=q.expr('player.GetAV Health')
    def action():
        time.sleep(.54)
        q.pose('head to 0 1.14 0 -13 -43 -3 990',
               'hand r to grip .15 .948 -.061 31 24 -7 785',
               'hand l to grip -.20 .92 -.385 -11 22 -29 1010',delay=.84)
        q.pose('hand r to grip .045 1.01 .04 35 20 -9 460',delay=.59)
        q.pose('grip r 1',delay=.21)
        q.pose('hand r to grip .173 .94 -.155 26 12 0 530',
               'head to 0 1.14 0 -5 -25 -2 825',delay=.56)
        q.pose('head to 0 1.14 0 1 -21 -2 805',
               'hand l to grip -.144 .997 -.415 -47 9 -73 810',
               'hand r to grip .063 .961 -.238 35 23 -12 784',delay=1.72)
        first=confirm(q,repairCount=2,repairHeld=True,repairCircle=True,nativeStimHand=-1)
        if first['repairRange']<.18:raise RuntimeError('Cell not separated')
        for i in range(2):
            q.pose('head to 0 1.14 0 16 -24 0 830',
                   'hand l to grip -.068 1.087 -.408 -58 15 -61 825',
                   'hand r to grip -.042 .951 -.25 39 12 -40 923',delay=1.86)
            confirm(q,repairHeld=True,repairCount=1-i,repairKicks=start['repairKicks']+i+1)
            q.pose('head to 0 1.14 0 1 -22 -1 768',
                   'hand l to grip -.144 .997 -.415 -47 9 -73 830',
                   'hand r to grip .063 .961 -.238 35 23 -12 736',delay=1.44)
        time.sleep(.80)
        q.pose('grip r 0','head to 0 1.14 0 3 -10 0 900',
               'hand l to grip -.24 .76 -.24 -22 26 -42 880',
               'hand r to grip .24 .72 -.254 21 35 12 830',delay=.96)
    q.film('robot-repair',16,action,sound=True)
    q.expect({'player.GetAV Health':before+24,'player.GetItemCount Stimpak':0,'player.GetItemCount 20772':0})
    confirm(q,repairCount=0,repairHeld=False,repairKicks=start['repairKicks']+2)
    print('Two physical releases confirmed',before,before+24,flush=True)


def checkpoint(q):
    """Original Mojave table, native pickup and repairs. No spawned ammunition."""
    q.neutral()
    q.verify(3)
    q.expect({'GetActiveMenuMode':0,'player.GetItemCount Stimpak':0,
              'player.GetItemCount 20772':0,'player.GetDead':0})
    before=q.expr('player.GetAV Health')
    start=confirm(q,repairCount=0,repairHeld=False,repairSource=0)
    def action():
        # Empty reader at the neck, then reach to the original tabletop stack.
        time.sleep(.48)
        q.pose('head to 0 1.14 0 -9 -31 0 680',
               'hand r to grip .045 1.01 .04 35 20 -9 738',delay=.86)
        q.pose('grip r 1',delay=.2)
        q.pose('hand r to grip .113 .927 -.254 33 17 -7 830',
               'head to 0 1.14 0 -5 -25 -1 754',delay=1.43)
        confirm(q,repairCount=0,repairHeld=True,repairCircle=True)
        q.pose('grip r 0',delay=.24)
        q.pose('head to -.04 1.077 -.115 -4 -40 -1 1042',
               'hand l to grip -.335 .63 .04 -32 38 -26 1120',
               'hand r to grip .018 .697 -.370 17 35 -12 1260',delay=2.04)
        q.pose(f'btn a press {q.held(155)}',delay=.96)
        confirm(q,repairCount=3,repairHeld=False,repairSource=0x20772)
        q.pose('head to 0 1.14 0 -9 -33 0 810',
               'hand l to grip -.198 .755 -.201 -30 25 -34 780',
               'hand r to grip .123 .889 -.114 32 18 -12 693',delay=.74)
        q.pose('hand r to grip .045 1.01 .04 35 20 -9 421',delay=.54)
        q.pose('grip r 1',delay=.21)
        q.pose('head to -.028 1.037 -.087 -6 -32 0 872',
               'hand r to grip .148 .883 -.243 33 17 -7 941',delay=2.06)
        confirm(q,repairHeld=True,repairCircle=True,repairCount=3,nativeStimHand=-1)
        q.pose('head to 0 1.14 0 1 -21 -2 805',
               'hand l to grip -.144 .997 -.415 -47 9 -73 810',
               'hand r to grip .063 .961 -.238 35 23 -12 784',delay=1.08)
        for i in range(3):
            q.pose('head to 0 1.14 0 16 -24 0 810',
                   'hand l to grip -.068 1.087 -.408 -58 15 -61 805',
                   'hand r to grip -.042 .951 -.25 39 12 -40 905',delay=1.83)
            confirm(q,repairHeld=True,repairCount=2-i,repairKicks=start['repairKicks']+i+1)
            q.pose('head to 0 1.14 0 1 -22 -1 716',
                   'hand l to grip -.144 .997 -.415 -47 9 -73 756',
                   'hand r to grip .063 .961 -.238 35 23 -12 741',delay=1.26)
        time.sleep(.64)
        q.pose('grip r 0','head to 0 1.14 0 4 -8 0 1180',
               'hand l to grip -.22 .76 -.22 -22 26 -42 917',
               'hand r to grip .21 .72 -.245 21 35 12 1060',delay=1.24)
    q.film('robot-field',25,action,sound=True)
    q.expect({'player.GetAV Health':before+36,'player.GetItemCount Stimpak':0,
              'player.GetItemCount 20772':0,'GetActiveMenuMode':0})
    confirm(q,repairCount=0,repairHeld=False,repairKicks=start['repairKicks']+3)
    print('Checkpoint A pickup and three physical repairs passed',before,before+36,flush=True)


def field_take(q):
    """One bounded final-eye take, using only the disposable FC_Stocked player."""
    q.dismiss()
    q.change(3)
    q.neutral()
    for item in ('Stimpak','20772'):
        count=int(q.expr('player.GetItemCount '+item))
        if count:q.go(f'player.RemoveItem {item} {count} 1')
    q.go('player.RestoreAV Health 500','player.DamageAV Health 64','set GameHour to 16.4')
    clip=q.root/'work/race-showcase/shots/robot-field.mp4'
    info=clip.with_suffix('.json')
    if clip.exists() or info.exists():raise RuntimeError('Review the current checkpoint take first')
    # Quiet nearby ferals only for photography. Combat has its own suite.
    q.go('tcai')
    try:
        q.go('cow WastelandNV 0 -10')
        time.sleep(4.4)
        q.dismiss()
        q.story('face',28)
        q.go('player.SetPos X 1719','player.SetPos Y -38933','player.SetPos Z 7880')
        time.sleep(1.5)
        checkpoint(q)
        dest=q.root/'outputs/FC-Robot-Checkpoint.mp4'
        dest.parent.mkdir(exist_ok=True)
        clip.replace(dest)
        print('Published',dest,flush=True)
    finally:
        q.go('tcai')
        clip.unlink(missing_ok=True)
        info.unlink(missing_ok=True)


def gesture(q,i):
    if family(i)!=3:raise ValueError('Requires a robot')
    q.change(i)
    q.effect(i)
    q.neutral()
    q.check('GetScriptDisabled (GetFormFromMod "LonesomeRoad.esm" "00CDCC")',1)
    initial=injure(q,56)
    stims=int(q.expr('player.GetItemCount Stimpak'))
    if stims:q.go(f'player.RemoveItem Stimpak {stims} 1')
    current=int(q.expr('player.GetItemCount 20772'))
    if current!=2:q.go('player.'+('AddItem' if current<2 else 'RemoveItem')+f' 20772 {abs(2-current)} 1')
    for hand in ('r','l'):
        q.neutral()
        draw(q,hand)
        connect(q,hand,True)
        q.check('player.GetAV Health',initial)
        connect(q,hand)
        initial+=12
        q.check('player.GetAV Health',initial)
        q.check('player.GetItemCount Stimpak',0)
        stow(q,hand)
    q.check('player.GetItemCount 20772',0)
    draw(q)
    confirm(q,repairHeld=True,repairCount=0,repairSource=0)
    stow(q)
    select(q,wheel(q))
    # While an empty wheel is still open, the new source and count
    # must reach the actual preview, not just the settings menu.
    wheel(q)
    q.go('player.AddItem 00004485 1 1')
    time.sleep(.75)
    snap=confirm(q,openHand=0,repairCount=1,repairSource=0x4485)
    if snap['previews'][0]['form']!=0x4485:raise RuntimeError('Stale wheel model')
    select(q,snap)
    q.check('player.GetItemCount 4485',1)
    q.pose(f'btn b press {q.held(130)}',delay=.42)
    confirm(q,repairHeld=False,repairCount=1)
    q.check('player.GetAV Health',initial)
    q.neutral()
    print('Passed neck draw, interrupt, one transfer per contact, haptics, release and empty wheel',i,flush=True)


def injure(q,loss):
    """Wait for the game's AV cache to reflect each console command."""
    q.go('player.RestoreAV Health 500')
    time.sleep(.55)
    maximum=q.expr('player.GetAV Health')
    q.go(f'player.DamageAV Health {loss}')
    for _ in range(10):
        health=q.expr('player.GetAV Health')
        if health==maximum-loss:return health
        time.sleep(.12)
    raise RuntimeError(('Damage did not settle',maximum,loss,health))


def test(q,*looks):
    q.dismiss()
    q.neutral()
    q.verify(0)
    auto='GetScriptDisabled (GetFormFromMod "LonesomeRoad.esm" "00CDCC")'
    q.check(auto,0)
    for i in (0,1,2,4):
        if i:q.change(i)
        q.check(auto,0)
        count=q.expr('player.GetItemCount Stimpak')
        draw(q,robot=False)
        stow(q,robot=False)
        q.check('player.GetItemCount Stimpak',count)
        health=injure(q,70)
        q.go('player.EquipItem Stimpak 0 1')
        time.sleep(1)
        q.check('player.GetItemCount Stimpak',count-1)
        healed=q.expr('player.GetAV Health')
        if healed<=health:raise RuntimeError(('Stimpak did not heal',i))
        print('Stimpak on organic body',i,health,'to',healed,flush=True)
    for i in looks or (3,):
        q.reset_fixture()
        gesture(q,i)
    for wrist in (True,False):
        q.reset_fixture()
        q.check(auto,0)
        q.change(3)
        supplies(q,wrist)
    tiers(q)
    q.reset_fixture()
    q.effect(0)
    q.check(auto,0)
    # Simulate a previous owner. Switching both ways must leave it alone.
    script=q.expr('GetFormFromMod "LonesomeRoad.esm" "00CDCC"')
    q.go('SetScriptDisabled '+script+' 1')
    try:
        q.change(3)
        q.check(auto,1)
        q.change(0)
        q.check(auto,1)
    finally:
        q.go('SetScriptDisabled '+script+' 0')
    q.check(auto,0)
    print('Passed robot repair and organic Stimpaks',flush=True)


def run(q,action,*args):
    if q.session.resolve()!=q.root.resolve()/'work/private-playtest' or '--races' not in sys.argv:
        raise RuntimeError('Only test in the private simulator')
    actions={'supplies':supplies,'draw':draw,'stow':stow,'wheel':wheel,'tiers':tiers,
             'connect':connect,'positions':positions,'demo':demonstration,'test':test,'gesture':gesture,
             'checkpoint':checkpoint,'field':field_take}
    actions[action](q,*args)
