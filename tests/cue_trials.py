"""Private Table Tour, real XR and engine. The range gives the simulator a
sample when requested. A sample is never recorded as a win. Never change
a score, a target hit or a quest and never award something through a test.
"""
import json
import math
import os
from pathlib import Path
import runpy
import time

from tour import catalog, cues


def need(ok,*message):
    if not ok:raise RuntimeError(message)


def pose(hand,v,ms):
    return ('head to ' if hand=='h' else 'hand '+hand+' to grip ')+' '.join(f'{x:.5f}' for x in v)+f' {ms}'


def state(q):
    return q.state('pool-weapon.json') or {}


def active(q):
    return q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"')


def verify(q,mark):
    """Read the loaded native weapons, not a CSV or the generated metadata."""
    items=cues.workshop(*catalog.read())
    forms=[]
    for at in range(0,len(items),12):
        block=items[at:at+12]
        forms+=q.expr(tuple(f'GetFormFromMod "{c.plugin}" "{c.form:06X}"' for c in block))
    need(len(set(forms))==len(items) and '00000000' not in forms,'Duplicate or unresolved cue')
    results=[]
    for at in range(0,len(items),8):
        block=items[at:at+8]
        args=tuple(f'{cmd} {ref}' for ref in forms[at:at+len(block)]
                   for cmd in ('GetAttackDamage','GetWeaponCritDamage'))
        numbers=q.expr(args)
        for index,c in enumerate(block):
            values=numbers[2*index:2*index+2]
            form=forms[at+index]
            mark(q,'live weapon',serial=c.serial,number=c.seat,ref=form,name=c.name,
                 damage=values[0],critical=values[1],family=c.family,listed=c.enabled)
            need(c.form==int(form,16)&0xffffff and tuple(values)==(c.damage,c.critical),c.name,values)
            results.append(form)
    ordinary=q.expr(('GetAttackDamage 00004346','GetWeaponCritDamage 00004346'))
    mark(q,'live count',count=len(results),families=len(cues.UNITS),house=ordinary)
    need(len(results)==86 and tuple(ordinary)==(15,15),'House gear changed',ordinary)


def range_bot(q):
    return runpy.run_path(str(q.root/'tests/picture_scenes.py'))['_range'](q)


def idle(q,ms=945):
    q.pose(pose('l',(-.242,.71,-.20,-6,23,-8),ms),pose('r',(.235,.79,-.237,6,23,7),ms),
           pose('h',(.003,1.155,0,0,-14,0),ms),delay=ms/1000+.36)


def station(q,mark):
    need(not active(q),'Close the table')
    q.neutral()
    q.go('player.SetWeaponOut 0','Set GameHour To 15.45')
    b=range_bot(q)
    b.visit()
    q.await_play()
    q.dismiss()
    q.go('player.SetPosEx -65770 2170 8382','player.SetAngle Z 0')
    time.sleep(1.72)
    idle(q)
    origin=q.expr(tuple('player.GetPos '+a for a in 'XYZ'))
    angle=q.expr('player.GetAngle Z')
    mark(q,'at lane',position=origin,heading=angle,hp=q.expr('player.GetAV Health'),
         protected=q.expr('player.GetIsGhost'),combat=q.expr('player.IsInCombat'))
    need(math.dist(origin,(-65770,2170,8382))<12 and not q.expr('player.IsInCombat')
         and not q.expr('GetActiveMenuMode'),'Range not available')
    # Turn with the right stick. SetAngle can be overwritten by the game's
    # current seated orientation. Finish before drawing the weapon.
    for _ in range(5):
        angle=q.expr('player.GetAngle Z')
        error=(-angle+180)%360-180
        if abs(error)<6:break
        q.pose('stick r '+('.85' if error>0 else '-.85')+' 0',delay=min(1.1,max(.12,abs(error)/101)))
        q.pose('stick r 0 0',delay=.66)
    angle=q.expr('player.GetAngle Z')
    mark(q,'lane forward',angle=angle)
    need(abs((angle+180)%360-180)<9,'Face north before continuing',angle)


def numbers(q,code):
    return q.expr(('player.GetItemCount '+code,'player.GetEquippedObject 5','player.IsWeaponOut',
                   'player.GetAV Health','player.GetIsGhost','player.IsInCombat'))


def trace(q,mark,label,c):
    v=state(q)
    wanted=('equipped','drawn','stancePhase','poseState','guarded','gripPinned','powerMesh','powered','pulse','tableGuide',
            'tip','origin','axis','flags','ms','cap','capGap','atCap','capPress','locks','fold','travel','lights','contactReady','telescope')
    mark(q,label,serial=c.serial if c else 0,model=bool(v.get('leaf')),**{k:v[k] for k in wanted if k in v})
    return v


def code_for(q,c):
    if not c:return '00004346'
    code=q.expr(f'GetFormFromMod "{c.plugin}" "{c.form:06X}"')
    need(isinstance(code,str) and (int(code,16)&0xffffff)==c.form,'Unknown cue',c)
    return code


def mechanism(q,mark,c,code,table,opening):
    # Heavy asset loads can delay first publication after a wheel tap.
    # Wait for the right weapon. Still require actual in-flight samples
    # and completion within the same bound once the model has appeared.
    deadline=time.monotonic()+(14.0 if opening else 4.5)
    samples=[]
    last=None
    while time.monotonic()<deadline:
        v=state(q)
        if not v.get('telescope') or not v.get('drawn') or v.get('equipped')!=int(code,16):
            if samples and not opening:break
            time.sleep(.027)
            continue
        t=v['ms']
        if last is None and opening:deadline=time.monotonic()+4.5
        if last==t:
            time.sleep(.032)
            continue
        sample=[t,v['locks'],round(v['travel'],4),v['lights'],v['powered'],v['contactReady'],v['fold']]
        if last is not None:
            if opening:need(t>last,'Opening reversed',samples,sample)
            else:need(t<last,'Retraction reversed',samples,sample)
        last=t
        samples.append(sample)
        if v['locks']<7:
            need(not v['powered'] and not v['pulse'] and not v['contactReady'],'Partial stroke live',sample)
        if table:need(not v['lights'] and not v['powered'],'Table live',sample)
        if opening and v['locks']==7 and (table or v['powered']):break
        if not opening and not t:break
    mark(q,'slide out' if opening else 'slide in',serial=c.serial,table=table,
         columns=['ms','locks','fraction','lamps','armed','poolContact','closing'],rows=samples)
    need(len(samples)>=4 and any(.12<s[2]<.88 for s in samples),'No intermediate mechanical travel',samples)
    if opening:
        need(samples[-1][1]==7 and abs(samples[-1][2]-1)<.0001 and
             samples[-1][3]==(0 if table else 511),'Failed lock or lamps',samples)
    else:need(any(s[6] for s in samples) and samples[-1][2]<.12,'Did not retract',samples)


def check_sleeve_feedback(q,mark,c,start,stage,require=False):
    """Observe the OpenXR target hand, exact pulse and duration, once."""
    state=q.state()
    end=state['handPulses'][1]
    rows=[r for r in state['vibrations'][1] if r[0]>start]
    contiguous=[r[0] for r in rows]==list(range(start+1,end+1))
    sleeve=13<<8|36
    seated=26<<8|78
    pocket=23<<8|65
    allowed={sleeve,seated,pocket}
    events=[(code,dur) for _,code,_,dur in rows if code in allowed]
    expected={'open':[sleeve,sleeve,seated],'fold':[sleeve,sleeve,pocket],
              'rack':[],'tap':[],'plain':[]}[stage]
    pattern=[(code,(code>>8)*1000000) for code in expected]
    mark(q,'sleeve feedback',serial=c.serial if c else 0,stage=stage,hand='right',
         ms=[code>>8 for code,_ in events],strength=[code&255 for code,_ in events],
         durationNs=[d for _,d in events],other=len(rows)-len(events),
         complete=contiguous,matched=events==pattern,strict=require)
    # A stock pulse may win the controller. Keep mismatches in the record
    # and require all teeth and the latch on the dedicated inspection.
    if require:need(contiguous and events==pattern,'Wrong sleeve taps',stage,rows)
    if not expected:need(not events,'Unexpected switch outside powered field mode',stage,events)


def fold(q,mark,c,code,strict=False):
    """Approach the back cap with an open left palm. A short tap cannot stow it."""
    need(c and not active(q),'Off table only')
    n=numbers(q,code)
    need(n[1]==code and n[2] and not n[5],'Hold the prize',n)
    q.pose(pose('r',(.112,.874,-.412,1,11,7),1375),
           pose('h',(.002,1.15,0,-4,-28,-2),1229),delay=2.16)
    v=trace(q,mark,'cap ready',c)
    need(v['capGap']>.128 and not v['atCap'] and v['powered'],'Unintended grip')
    cap=v['cap']
    # The sitting rig places its rendered palm above the tracked grip. Aim
    # for the underside of the end cap, then converge from the observed hand.
    aim=[cap[0]-.038,cap[1]-.218,cap[2]-.015]
    for i in range(4):
        need(-.38<=aim[0]<=.22 and .55<aim[1]<1.11 and -.58<aim[2]<.025,'Unsafe reach',aim)
        q.pose(pose('l',(*aim,-34,8,-20),1218 if not i else 686),delay=1.57 if not i else 1.2)
        palms=q.state('pool-equipment.json')['palms']
        v=state(q)
        mark(q,'reach cap',hand=palms[0],target=v.get('cap'),distance=v.get('capGap'),near=v.get('atCap'))
        if v['atCap'] and v['capGap']<.09:break
        for j,extra in enumerate((-.049,-.022,.012)):
            aim[j]+=max(-.12,min(.12,v['cap'][j]+extra-palms[0][j]))
    need(v['atCap'],'Could not touch the cap',v['capGap'])
    start=q.state()['handPulses'][1]
    q.pose('trigger l pull 158',delay=1.08)
    check_sleeve_feedback(q,mark,c,start,'tap',strict)
    start=q.state()['handPulses'][1]
    v=trace(q,mark,'short tap',c)
    need(v['atCap'] and not v['fold'] and v['powered'],'Short tap stowed weapon')
    try:
        q.pose('trigger l 1',delay=.627)
        v=trace(q,mark,'cap press',c)
        need(v['fold'] and not v['powered'],'No latch',v.get('capPress'),v.get('capGap'))
        q.xr('trigger l 0')
        mechanism(q,mark,c,code,False,False)
    finally:q.xr('trigger l 0')
    time.sleep(1.17)
    check_sleeve_feedback(q,mark,c,start,'fold',strict)
    idle(q,1207)
    now=numbers(q,code)
    mark(q,'pocket',serial=c.serial,name=c.name,copies=now[0],equipped=now[1],out=now[2],
         selfBefore=n[3],selfAfter=now[3],guard=now[4])
    need(now[0]==n[0] and now[1] in ('00000000',0) and not now[2] and now[3]==n[3] and
         now[4]==n[4],'Stow loss or damage',now)


def exit_open(q,mark,c,code):
    """A safe release inside play followed by a normal button exit. No console cleanup."""
    need(active(q) and state(q).get('gripPinned'),'Hold a cue at the table')
    before=numbers(q,code)
    q.pose('grip r .961',delay=1.05)
    q.pose('grip r 0',delay=1.31)
    held=trace(q,mark,'open hand',c)
    need(held['gripPinned'] and held['guarded'] and not held['powered'] and held['drawn'] and
         held['equipped']==int(code,16),'Grip or guard lost at the table')
    q.pose('btn b press 153',delay=2.05)
    need(not active(q),'Failed B')
    v=trace(q,mark,'after B',c)
    after=numbers(q,code)
    mark(q,'receipt',serial=c.serial if c else 0,before=before,after=after)
    need(before[0]>0 and before[0]==after[0] and after[1] in (0,'00000000') and
         not after[2] and before[3]==after[3] and not after[4] and not after[5] and
         not v['guarded'] and not v['gripPinned'] and not v['powered'],'Lost cue, health or control on exit',before,after)


def present(q,mark,c,table=False,grant=True,inspection=False):
    code=code_for(q,c)
    count,already,out,health,guard,combat=numbers(q,code)
    need(not combat and not q.expr('GetActiveMenuMode'),'Interrupted')
    if not count:
        need(grant and c,'This trial needs a real awarded cue')
        q.go('player.AddItem '+code+' 1 1')
        time.sleep(.41)
        need(q.expr('player.GetItemCount '+code)==1,'Missing sample',code)
    mark(q,'inventory check',serial=c.serial if c else 0,name=c.name if c else 'Pool Cue',form=code,
         count=count,fixture=bool(not count),hp=health,guard=guard)
    q.go('player.SetWeaponOut 0')
    time.sleep(.48)
    idle(q,845)
    q.command('sc_weapons')
    time.sleep(.65)
    if inspection:
        q.pose(pose('r',(.207,.846,-.367,23,14,7),1314),
               pose('h',(.036,1.156,-.016,7,-20,-1.4),1285),delay=1.78)
        mark(q,'inspection ready',serial=c.serial)
    start=q.state()['handPulses'][1]
    q.command('sc_pick '+code)
    if c:
        mechanism(q,mark,c,code,table,True)
        time.sleep(.46)
    else:time.sleep(1.64)
    check_sleeve_feedback(q,mark,c,start,'rack' if table else 'open' if c else 'plain',inspection)
    v=trace(q,mark,'cue drawn',c)
    stats=numbers(q,code)
    need(v.get('leaf') and v.get('equipped')==int(code,16) and v.get('drawn')
         and stats[1:3]==[code,1] and stats[0]==max(1,count),'Incorrect draw',code,stats,v.get('equipped'))
    expect=bool(c and not table)
    need(bool(v['powered'])==expect and bool(v['pulse'])==expect,'Wrong power',code)
    if c:
        need(v['powerMesh']==(3 if c.family in ('laser','plasma','arc') else 2) and
             bool(v['tableGuide'])==(table and v['powerMesh']==3),'Wrong geometry',c.serial)
    else:need(not v['powerMesh'],'House cue has a power unit')
    need(bool(v['gripPinned'])==table and bool(v['guarded'])==bool(table and not guard),
         'Wrong grip or protection',v['gripPinned'],v['guarded'],guard)
    return code


def put_away(q,mark,c,code):
    q.go('player.SetWeaponOut 0')
    time.sleep(1.14)
    idle(q,842)
    v=trace(q,mark,'cue away',c)
    now=numbers(q,code)
    mark(q,'after stow',serial=c.serial if c else 0,weapon=code,cues=now[0],hp=now[3],guard=now[4])
    need(not v.get('powered') and not v.get('gripPinned') and not v.get('guarded')
         and not now[2] and now[0]>0,'No clean stow',now)


def show(q,mark,c,hold=1.7):
    # Inspect with the forearm in front and below the elbow solver's
    # singular region. Move the head and elbow together to see the plate.
    paths=[((.258,.792,-.295,11,22,8),(.014,1.151,.002,-3,-13,-.6)),
           ((.195,.852,-.356,19,13,12),(.008,1.156,.004,2,-17,.4)),
           ((.146,.874,-.34,24,8,10),(.029,1.14,.005,7,-20,.8)),
           ((.21,.793,-.30,9,20,9),(.012,1.159,.007,1,-13,.3))]
    for i,(r,h) in enumerate(paths):
        q.pose(pose('r',r,1394),pose('h',h,1326),delay=1.44+hold)
        trace(q,mark,'inspect '+str(i),c)


def swing(q,mark,c,code,mode='cross'):
    bot=range_bot(q)
    before=numbers(q,code)
    need(not active(q) and not before[4] and not before[5],'Test a normal unprotected player')
    heading=q.expr('player.GetAngle Z')
    feet=q.expr(tuple('player.GetPos '+a for a in 'XYZ'))
    need(math.dist(feet,(-65770,2170,8382))<19 and abs((heading+180)%360-180)<12,
         'Return to the marked range position',feet,heading)
    dummy=bot.robot('00167EF1',distance=81,health=170)
    try:
        need(dummy.startswith('FF') and dummy==bot.rigBot(),'No disposable practice target')
        initial=bot.botStat('GetAV Health')
        location=[bot.botStat('GetPos '+a) for a in 'XYZ']
        need(initial>0 and not bot.botStat('GetDead') and abs(feet[0]-location[0])<14
             and 66<location[1]-feet[1]<95 and abs(feet[2]-location[2])<15,'Target moved',location)
        mark(q,'practice target',serial=c.serial if c else 0,form=code,target=dummy,hp=initial,feet=feet,
             distance=round(math.dist(feet,location),3),heading=heading)
        q.pose(pose('h',(.005,1.176,.003,0,-9,.25),951),
               pose('l',(-.231,.801,-.212,-1,26,-8),981),delay=1.29)
        # A lift with the elbow, a shoulder-height sweep, then a measured
        # follow-through. No game command can issue a melee hit in this test.
        attempts=[
            ((.422,.94,-.222,-39,14,6),(-.131,.885,-.472,38,13,-4),344),
            ((.419,1.02,-.242,-45,5,7),(-.092,.805,-.454,42,13,-5),310),
            ((.371,.884,-.231,-37,-4,8),(-.115,.653,-.422,37,2,-4),346)]
        if mode=='back':attempts=attempts[1:]+attempts[:1]
        for i,(start,end,ms) in enumerate(attempts):
            q.pose(pose('r',start,1181),pose('h',(.011,1.173,-.003,-4,-9,-.8),1100),delay=1.62)
            trace(q,mark,'wind-up',c)
            ready=bot.botStat('GetAV Health')
            need(ready==initial,'Hit before the forward stroke',initial,ready)
            q.pose(pose('r',end,ms),pose('h',(-.004,1.155,-.025,6,-12,1),603),delay=1.24)
            trace(q,mark,'follow-through',c)
            hp=bot.botStat('GetAV Health')
            weapon=bot.botStat('GetHitWeapon')
            who=bot.botStat('GetHitAttacker')
            result=numbers(q,code)
            mark(q,'melee contact',serial=c.serial if c else 0,frameTime=ms,attempt=i,weapon=weapon,attacker=who,
                 hp=hp,initial=initial,loss=initial-hp,selfBefore=before[3],selfAfter=result[3],cues=result[0],
                 attack=c.damage if c else 15,family=c.family if c else 'house')
            need(result[3]>=before[3] and result[0]==before[0] and result[1]==code,'Self damage or dropped cue',result)
            if hp<initial:
                need(who=='00000014' and weapon==code,'Hit is not from this cue',who,weapon)
                time.sleep(1.28)
                return
        raise RuntimeError(('All swings missed',code))
    finally:
        if dummy==bot.rigBot():bot.dispose()


def run(q,mark,action,*args):
    need(os.getenv('FC_TOUR_POWERED')=='1' and q.session.resolve()==q.root/'work/private-playtest',
         'Powered private profile only')
    live=json.loads((q.root/'work/package-qa/live.json').read_text())
    need(live['pid']==q.pid and live['tour']==os.getenv('FC_TOUR_QA'),'Verify the active game')
    if action=='verify':return verify(q,mark)
    if action=='lane':return station(q,mark)
    items=cues.workshop(*catalog.read())
    need(action in ('view','hit','back','exhibit','rack','real','own','hold','swing','stow','known','sample','drill','fold','pocket','away','display','inspect','stage'),'Unknown action')
    serial=int(args[0])
    need(0<=serial<=len(items),'Unknown serial')
    c=items[serial-1] if serial else None
    if action=='drill':
        return runpy.run_path(str(q.root/'tests/cue_range.py'))['drill'](q,mark,c,*args[1:])
    code=code_for(q,c)
    if action=='fold':return fold(q,mark,c,code)
    if action=='away':return exit_open(q,mark,c,code)
    if action=='stow':
        return put_away(q,mark,c,code)
    if action=='known':
        trace(q,mark,'held',c)
        mark(q,'item state',serial=serial,values=numbers(q,code))
        return
    if action=='sample':
        need(not active(q) and not q.expr('GetActiveMenuMode') and not q.expr('player.IsWeaponOut'),'Busy')
        if not q.expr('player.GetItemCount '+code):q.go('player.AddItem '+code+' 1 1')
        need(q.expr('player.GetItemCount '+code)==1,'Missing sample')
        mark(q,'test sample',serial=serial,weapon=code,fixture=True)
        return
    need(bool(active(q))==(action=='rack'),'Wrong match state')
    if action!='swing':
        present(q,mark,c,table=action=='rack',grant=action not in ('real','own'),inspection=action in ('inspect','stage'))
    if action in ('inspect','stage'):
        q.pose(pose('r',(.211,.849,-.392,28,7,9),1657),
               pose('h',(.062,1.139,-.023,12,-17,-.6),1588),delay=2.98)
        trace(q,mark,'long view',c)
        q.pose(pose('r',(.158,.864,-.391,19,13,6),1513),
               pose('h',(.038,1.145,-.006,6,-19,.2),1504),delay=2.24)
        trace(q,mark,'short view',c)
        if action=='inspect':return fold(q,mark,c,code,True)
        swing(q,mark,c,code)
        return put_away(q,mark,c,code)
    if action in ('rack','hold'):return
    if action in ('pocket','display'):
        if action=='display':show(q,mark,c)
        return fold(q,mark,c,code)
    if action in ('view','real','exhibit','own'):show(q,mark,c)
    if action in ('hit','back','exhibit','real','swing'):swing(q,mark,c,code,action)
    put_away(q,mark,c,code)
