'''Checks for the optional tour only. Never exercise payout on a real save.'''
import hashlib
import json
import math
import os
from pathlib import Path
import re
import runpy
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT/'pool-vr') not in sys.path:sys.path.insert(0,str(ROOT/'pool-vr'))
from tour import catalog
from tour.catalog import check
rooms,people=catalog.read()
LOG=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/FilthyCasualPool.log')
ARCHIVE=ROOT/'build/table-tour'/('FC Table Tour - Powered QA.zip' if os.getenv('FC_TOUR_POWERED')=='1' else 'FC Table Tour - QA.zip')

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def form(src,n):return f'GetFormFromMod "{src}" "{n:06X}"'

def call(what,*args):
    check(re.fullmatch('[A-Za-z0-9]+',what),what)
    return 'Call (CompileScript "FilthyCasualPool/'+what+'.txt")' + ''.join(' '+str(x) for x in args)

def game(q):
    session=json.loads((ROOT/'work/package-qa/live.json').read_text())
    require(q.session==ROOT/'work/private-playtest' and q.state()['pid']==session['pid'] and
            os.getenv('FC_QA_PACKAGE')=='1' and session['tour']==os.environ['FC_TOUR_QA']==
            hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),'Only in an isolated tour session')
    require(q.expr('IsModLoaded "FC Table Tour.esp"')==1,'Tour not loaded')
    return session

def stats(q,player):
    a='('+form(player.owner,player.reference)+').'
    keys=('GetParentCell','GetDead','GetDisabled','IsInCombat','GetCurrentAIPackage',
          'GetCurrentStablePackage','GetSitting','GetDialogueTarget','GetIsGhost','GetSleeping',
          'GetUnconscious','GetShouldAttack player','GetPos X','GetPos Y','GetPos Z')
    return dict(zip(keys,q.expr(tuple(a+key for key in keys)),strict=True))

def exists(value):
    return isinstance(value,str) and re.fullmatch('[a-fA-F0-9]{8}',value) and int(value,16)>0

def archive_check(q,mark):
    logs=LOG.read_text(errors='replace').splitlines()
    mark(q,'tour init',lines=[s for s in logs if 'Tour' in s or 'Table tour' in s or 'Initialize:' in s][-7:])
    bad=[]
    with zipfile.ZipFile(ARCHIVE) as z:
        tested=[n.split('user_defined_functions/')[1] for n in z.namelist() if n.lower().endswith('.txt')]
    for n in tested:
        value=q.expr(f'CompileScript "{n}"')
        if not exists(value):bad.append(n)
    mark(q,'tour scripts',tested=len(tested),errors=bad)
    require(not bad and any('Table tour ready:' in s for s in logs) and
            any('Initialize: ready' in s for s in logs),'Script or native initialization failed')
    require(q.expr(call('TourCount'))==len(people),'Card count')
    for n in range(0,len(people),5):
        batch=people[n:n+5]
        result=[]
        for a in batch:
            result.append(form(a.owner,a.reference))
            result.extend(form(p['plugin'],p['form']) for p in a.prizes)
        got=q.expr(tuple(result))
        require(all(exists(x) and (int(x,16)&0xffffff)==int(k.split('"')[-2],16) for x,k in zip(got,result)),(result,got))
        mark(q,'tour loaded',first=n+1,count=len(batch),refs=got)
    return

def travel(q,mark,r,index=0,spot=0):
    require(r.enabled and not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'),'Location inactive or rack in play')
    addr=form(r.source(),r.tables[index])
    q.neutral()
    ref=q.expr(addr)
    if not exists(ref) or not exists(q.expr("("+addr+").GetParentCell")) or q.expr('('+addr+').GetParentCell')!=q.expr('player.GetParentCell'):
        q.go('player.SetWeaponOut 0','coc '+r.cell)
        time.sleep(10)
        if q.expr('GetActiveMenuMode')==1009:q.go('CloseAllMenus')
        q.await_play()
        q.dismiss()
    ref=q.expr(addr)
    require(exists(ref),('Missing table',r.title,addr,ref))
    id0=q.expr(call('TourStop','('+addr+')'))
    require(id0==r.number,('Wrong stop',id0,r.number,ref))
    pos=[q.expr('('+addr+').GetPos '+k) for k in 'XYZ']
    angle=q.expr('('+addr+').GetAngle Z')
    scale=q.expr('('+addr+').GetScale')
    check(.75<=scale<=1.001,scale)
    c=math.cos(math.radians(angle))
    s=math.sin(math.radians(angle))
    location=pos[:]
    # Keep the long end free for the opponent's break. Pick a spectator spot
    # on real flooring with a sight line to the felt.
    def xyz(u,v,h):return (pos[0]+c*u+s*v,pos[1]-s*u+c*v,pos[2]+h)
    def ray(a,b):return 'GetP2PRayCastRange '+' '.join('%.2f'%v for v in (*a,*b))+' 6'
    candidates=[]
    close=spot in (11,12,13,14)
    offsets=(-114,-100,-84,-68,-35,-145) if close else ((-50,-95,5,65) if spot==0 else (-77,-104,-50,-15,45,-130))
    reaches=(88,102,114,132) if close else ((187,145,112) if spot==0 else (132,161,110,188))
    for side in ([-1,1] if spot in (1,11,13) else [1,-1]):
        for offset in offsets:
            for reach in reaches:
                a=xyz(offset*scale,side*reach,90)
                b=xyz(offset*scale,side*reach,-70)
                candidates.append((a,b))
    target=xyz(-80*scale,0,29*scale)
    rays=[p for a,b in candidates for p in (ray(a,b),ray((a[0],a[1],pos[2]+63),target))]
    data=[]
    for n in range(0,len(rays),16):data+=q.expr(tuple(rays[n:n+16]))
    good=[]
    for i,(a,b) in enumerate(candidates):
        floor,sight=data[2*i:2*i+2]
        if abs(floor-70+30*scale)<6 and sight<6:good.append((a[0],a[1],b[2]+floor))
    require(good,('No safe witness position',r.title))
    stand=good[0 if spot<3 or close else (spot-3)%len(good)]
    q.go('player.SetWeaponOut 0','player.SetPosEx '+' '.join(f'{x:.2f}' for x in [*stand[:2],stand[2]+3]))
    q.pose('hand l grip pose -.25 .78 -.02 0 0 0','hand r grip pose .25 .78 -.02 0 0 0','head pose 0 1.47 0 0 -13 0',delay=1.5)
    if q.expr('GetActiveMenuMode')==1009:q.go('CloseAllMenus')
    camera=q.expr(tuple('player.GetPos '+k for k in 'XYZ'))
    require(math.dist(camera,stand)<32 and q.expr('GetActiveMenuMode')==0 and not q.expr('player.IsInCombat'),'Camera displaced or interrupted')
    heading=q.expr('player.GetAngle Z')
    yaw=(heading-math.degrees(math.atan2(target[0]-camera[0],target[1]-camera[1]))+180)%360-180
    q.pose(f'head pose 0 1.47 0 {yaw:.2f} -12 0',delay=.65)
    view=dict(stop=r.stop,idx=index,ref=ref,cell=q.expr('player.GetParentCell'),location=location,angle=angle,scale=scale,
              camera=camera,heading=heading,yaw=yaw,pid=q.state()['pid'],spot=spot,alternatives=good)
    (q.session/'tour-seat.json').write_text(json.dumps(view))
    mark(q,'tour venue',**view)
    return view

def current(q,stop):
    view=json.loads((q.session/'tour-seat.json').read_text())
    require(view['pid']==q.state()['pid'] and view['stop']==stop and q.expr('player.GetParentCell')==view['cell'],
            'Load and verify the correct table first')
    return view

def active(q):return q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"')

def inspect(q,mark,stop):
    view=current(q,stop)
    for a in people:
        if a.stop!=stop:continue
        row=stats(q,a)
        present=row['GetParentCell']==view['cell']
        duty=None
        if present and a.number>3 and exists(row['GetCurrentStablePackage']):
            subject='('+form(a.owner,a.reference)+').'
            duty=q.expr(call('TourDuty',a.number,'('+subject+'GetCurrentStablePackage)','('+subject+'GetCurrentAIPackage)'))
        mark(q,'tour local',number=a.number,name=a.name,present=present,allowed=duty,**row)

def start(q,mark,n):
    a=people[n-1]
    require(a.number==n and not active(q),'Unknown opponent or active rack')
    view=current(q,a.stop)
    table='('+form(rooms[a.stop].source(),int(view['ref'],16)&0xffffff)+')'
    # Feed the selected seat to the real callback. This tests selection logic,
    # not pointing at or navigating the game's message boxes.
    q.go('player.SetWeaponOut 0','player.AuxVarSetRef "*_FC_TourTable" '+table,
         f'player.AuxVarSetFlt "*_FC_TourChallenger" {n}')
    require(q.expr('PlayerRef.AuxVarGetRef "*_FC_TourTable"')==view['ref'],'Selection mismatch')
    previous=q.state('pool-match-state.json') or {}
    for name in ('pool-result.json','pool-match-state.json','pool-opponent.json'):
        path=q.session/name
        require(path.resolve()==path,'Unsafe state path')
        for retry in range(18):
            try:path.unlink(missing_ok=True);break
            except PermissionError:
                if retry==17:raise
                time.sleep(.04)
    before=LOG.stat().st_size
    if a.availability!='visitor':
        details=stats(q,a)
        mark(q,'tour check-in',number=n,**details)
        require(details['GetParentCell']==view['cell'] and not any(details[k] for k in (
            'GetDead','GetDisabled','IsInCombat','GetSleeping','GetUnconscious','GetShouldAttack player'))
            and not exists(details['GetDialogueTarget']),('Cannot play right now',a.name,details))
    mark(q,'tour choice',number=n,opponent=a.name,ref=hex(a.reference),stop=a.stop,
         request='real accept callback',before=previous.get('generation'))
    q.go(call('TourAccept',0))
    end=time.monotonic()+18
    while time.monotonic()<end:
        time.sleep(.11)
        current_rack=q.state('pool-match-state.json') or {}
        if current_rack.get('generation') and active(q):
            require(current_rack['rules']==1 and current_rack['mode']==(4 if n in (2,3) else 2),'Wrong rack')
            mark(q,'tour start',number=n,generation=current_rack['generation'],mode=current_rack['mode'],
                 table=view['ref'],balls=sum(int(bool(b[4])) for b in current_rack['balls']))
            return current_rack['generation'],before
    with LOG.open('rb') as f:
        f.seek(before)
        filtered=[s[:192] for s in f.read().decode(errors='ignore').splitlines() if 'ownership' in s or 'rack' in s.lower() or 'request' in s.lower() or 'FAILED' in s]
    mark(q,'tour declined',number=n,rows=filtered[-9:],local=stats(q,a),active=active(q))
    raise RuntimeError(('No nine-ball start',a.name,filtered[-4:]))

def leave(q,mark):
    for _ in range(6):
        if not active(q):break
        q.pose('btn b press 158',delay=1.12)
    require(not active(q),'Rack remained active')
    q.pose('input clear',delay=.75)
    q.go('player.SetWeaponOut 0')
    time.sleep(.35)
    actor=q.expr('PlayerRef.AuxVarGetRef "_FC_TourActor"')
    room=q.expr('PlayerRef.AuxVarGetRef "_FC_PoolTruceRoom"')
    require(actor in (0,'00000000') and room in (0,'00000000'),('Lingering ownership',actor,room))
    # These three reads use auxiliary variables outside the race batch schema.
    # The match must stay closed throughout the teardown observations.
    count=q.expr('player.AuxVarGetFlt "_FC_TruceCount"')
    first=q.expr('player.AuxVarGetRef "_FC_TruceMembers"')
    own=q.expr('player.AuxVarGetFlt "_FC_CueGuard"')
    require(not active(q),'Unexpected rack during teardown')
    require(count==0 and first in (0,'00000000') and not own,('Lingering pool protection',count,first,own))
    mark(q,'tour left',actor=actor,room=room,active=0,remaining=count,guard=own)

def watch(q,mark,n,gen,offset):
    a=people[n-1]
    view=current(q,a.stop)
    point=view['location']
    feet=view['camera']
    close=view.get('spot') in (11,12,13,14)
    expected=int(q.expr(form(a.owner,a.reference)),16)
    deadline=time.monotonic()+95
    desired=None
    then=0
    opening=None
    seen=0
    handoff=0
    last={}
    started=None
    shot=False
    last_tick=time.monotonic()
    seen_frame=-1
    while time.monotonic()<deadline:
        m=q.state('pool-match-state.json') or {}
        if m.get('frames')!=seen_frame:
            seen_frame=m.get('frames')
            last_tick=time.monotonic()
        if time.monotonic()-last_tick>3 and not active(q):break
        actor=q.state('pool-opponent.json') or {}
        if m.get('generation')!=gen or actor.get('generation')!=gen:time.sleep(.045);continue
        if not m.get('turn') and m.get('shots')==0:break
        if m.get('shots')==0 and m.get('balls') and not m.get('moving'):
            opening=m['balls'][0][:]
        if actor.get('actorRef')==expected and actor.get('tableRef')==int(view['ref'],16):
            last=actor
            pos=actor['actor']
            if time.monotonic()-then>.36 and math.dist(pos,point)<580:
                weight=.82 if close else .64
                aim=[weight*pos[i]+(1-weight)*point[i] for i in (0,1)]
                angle=(view['heading']-math.degrees(math.atan2(aim[0]-feet[0],aim[1]-feet[1]))+180)%360-180
                if desired is not None:angle=desired+(angle-desired+180)%360-180
                if desired is None or abs(angle-desired)>1.2:
                    h,pitch=(1.18,-14) if close else (1.43,-17)
                    from pool_posture import duration
                    ms=duration(q.state()['head'],(0,h,0,angle,pitch,0),480)
                    q.xr(f'head to 0 {h} 0 {angle:.2f} {pitch} 0 {ms}')
                    desired=angle
                then=time.monotonic()
            if actor.get('started') and actor.get('aligned') and math.dist(pos,point)<340:
                seen+=1
                if started is None:
                    started=time.monotonic()
                    mark(q,'tour stance',number=n,identity=expected,**actor)
            if actor.get('contact'):handoff+=1
        # A scratch into the near side can finish between polling samples.
        # It must still have moved the actual white out of the opening state.
        settled_scratch=bool(opening and opening[4] and m.get('inhand') and m.get('balls') and
                not m['balls'][0][4] and math.dist(opening[:2],m['balls'][0][:2])>10)
        if seen and m.get('shots',0)>0 and (m.get('moving') or settled_scratch):
            with LOG.open('rb') as f:
                f.seek(offset)
                tick=f.read().decode(errors='ignore').split('Tour rack gen='+str(gen)+' ')[-1]
            contacts=[x for x in tick.splitlines() if 'cue contact:' in x]
            require(m['shots']==1 and any(x.startswith('Native cue contact:') for x in contacts)
                    and not any('Unseen cue contact:' in x for x in contacts),('No native contact',contacts))
            mark(q,'tour break',number=n,identity=expected,shots=m['shots'],alignedFrames=seen,contact=contacts[-1],
                 contacts=handoff,white=m['balls'][0][:4],opening=opening,scratch=settled_scratch,
                 elapsed=round(time.monotonic()-started,3))
            time.sleep(2.25)
            shot=True
            break
        if not q.state().get('sessionRunning'):break
        time.sleep(.035)
    if not shot:mark(q,'tour miss',number=n,details=last,seen=seen,local=stats(q,a))
    require(shot,('No verified opponent break',a.name,gen,seen,last.get('actor')))

def inventory(q,a,level):
    r=a.reward(level)
    return [int(v) for v in q.expr(('player.GetItemCount 0000000F',
        'player.GetItemCount ('+form(r['plugin'],r['form'])+')',
        'PlayerRef.AuxVarGetFlt "'+r['key']+'"'))]

def settlement(q,mark,stop,number=0):
    # Explicit integration fixture for the payout UDF only. No score, winner,
    # actor state or actual match is simulated. Never count this as game footage.
    view=current(q,stop)
    require(not active(q),'Finish real play first')
    room=rooms[stop]
    tbl='('+form(room.source(),room.tables[view['idx']])+')'
    tested=0
    for a in people:
        if a.stop!=stop or (number and number!=a.number):continue
        actor='('+form(a.owner,a.reference)+')'
        if q.expr(actor+'.GetParentCell')!=view['cell'] or q.expr(actor+'.GetDisabled') or q.expr(actor+'.GetDead'):
            mark(q,'tour cannot pay',number=a.number,reason='absent or disabled')
            continue
        for skill in (range(3) if a.number==1 else [a.level]):
            before=inventory(q,a,skill)
            invalid=q.expr(call('TourAward',a.number,tbl,'PlayerRef',skill))
            require(not invalid and inventory(q,a,skill)==before,'An unrelated identity earned a prize')
            first=q.expr(call('TourAward',a.number,tbl,actor,skill))
            after=inventory(q,a,skill)
            second=q.expr(call('TourAward',a.number,tbl,actor,skill))
            again=inventory(q,a,skill)
            mark(q,'tour payment test',number=a.number,skill=skill,fixture=True,before=before,after=after,
                 again=again,paid=first,repeat=second,wrongActor=invalid)
            require(first==1 and after==[before[0]+catalog.CAPS[skill],max(1,before[1]),2] and again==after and second==2,
                    ('Payout mismatch',a.name,first,before,after,again,second))
            tested+=1
    require(tested,'No valid opponents at this location')

def condition(q,mark,phase='snapshot'):
    import pool_person
    k=("GetAV Health","GetHitHealthDamage","GetHitWeapon","GetHitAttacker","GetItemCount "+pool_person.CUE,
       "GetEquippedObject 5","IsWeaponOut","GetIsGhost","IsInCombat")
    values=q.expr(tuple("player."+x for x in k))
    mark(q,"cue status",hp=values[0],damage=values[1],weapon=values[2],attacker=values[3],cues=values[4],
         equipped=values[5],drawn=values[6],ghost=values[7],combat=values[8],active=active(q),phase=phase)
    return values


def count_prize(q,mark,n):
    a=people[n-1]
    level=a.level
    r=a.reward(level)
    inv=inventory(q,a,level)
    mark(q,"prize count",number=n,level=level,opponent=a.name,cue=r['cue'],
         active=active(q),inventory=inv,alive=q.expr('player.GetAV Health'))
    return inv


def turns(q,mark,n):
    """Reconcile in-progress rack against *this* game's real contact log."""
    a=people[n-1]
    view=current(q,a.stop)
    m=q.state("pool-match-state.json")
    require(m and m['rules']==1 and m['mode'] in (2,4),"No active or completed nine-ball game")
    gen=m["generation"]
    code=q.expr(form(a.owner,a.reference))
    with LOG.open("rb") as f:data=f.read().decode(errors="replace")
    header=f'Tour rack gen={gen} table={view["ref"]} actor={code} seat={n} mode={m["mode"]} '
    require(data.count(header)==1 and header in data[data.rfind("Tour rack gen="):],"No current guest")
    tail=data.split(header)[1]
    other=len(re.findall(r'^Native cue contact:',tail,re.M))
    play=re.findall(r'^Native held cue stroke speed=([.0-9]+) m/s ref=(\w+) ball=([.0-9]+) scale=([.0-9]+) mode=(\w+)',tail,re.M)
    invisible=tail.count("Unseen cue contact:")
    mark(q,'turn total',number=n,opponent=a.name,generation=gen,table=view["ref"],ref=code,shots=m["shots"],
         strokes=len(play),guest=other,offscreen=invisible,finished=m["finished"],active=active(q),
         speeds=[float(x[0]) for x in play],inhand=m["inhand"],hp=q.expr("player.GetAV Health"))
    require(len(play)+other+invisible==m['shots'] and other and play,'Missing contact on one side')
    require(not invisible,'Guest had an unseen shot')
    leave(q,mark)


def place(q,mark,m):
    """Confirm the actual foul, A tap, respawn and same uninterrupted turn."""
    import pool_scenes as table
    table.still_playing(q)
    require(table.my_turn(m) and m["inhand"],"No ball in hand")
    q.pose("btn a press 153",delay=1.18)
    after=table.match_state(q)
    mark(q,'white placed',before=m['balls'][0][:5],after=after['balls'][0][:5],pressMs=153,
         prior=m["inhand"],placed=after["inhand"],shots=after["shots"],generation=after["generation"])
    require(not after["inhand"] and after["balls"][0][4] and after["generation"]==m["generation"]
            and after["shots"]==m["shots"] and table.my_turn(after),"White was not placed cleanly")


def rail_player(q,table,mark=None):
    """Stand close enough for the bridge and allow room behind the cue."""
    class Visitor(table.PoolPerson):
        # The visible shaft follows the tracked grip while aiming.
        # Read that line to make controller adjustments. The unmodified
        # game's support, collision and pocket tests still decide the shot.
        def walk_behind(self,match,course):
            # Keep both controllers by the chest when moving the fixture's
            # feet. Leaving them behind a turning head can trap either wrist
            # against the bar, even when the next shot clears the rail.
            from pool_posture import approach
            q.xr('trigger l 0','trigger r 0')
            approach(q,(0,1.20,0),0,-21,1130)
            super().walk_behind(match,course)
            if mark:
                state=q.core()
                errors=[round(math.dist(a,b)*100,1) for a,b in
                        zip(state['selectorPalms'],state['nativeGripTracking'])]
                mark(q,'arm reach',errors=errors,at=q.expr(('player.GetPos X','player.GetPos Y','player.GetAngle Z')),
                     shot=match['shots']+1)
        def bring_on_line(self,aim,tolerance):
            super().bring_on_line(aim,tolerance)
            # Replant with another reach when geometry pushes the avatar's
            # hand off the shaft despite aligned controller positions.
            import pool_person
            end=time.monotonic()+.75
            while not self.guide().get('visible'):
                if time.monotonic()>end:
                    state=self.q.state('pool-weapon.json') or {}
                    if mark and 'trackedBridge' in state:
                        gap=round(math.dist(state['trackedBridge'],state['bridgeSocket'])*100,1)
                        mark(q,'bridge rejected',gap=gap,guide=self.guide().get('reason'),
                             hand=state['bridgeSocket'],tracking=state['trackedBridge'])
                    raise pool_person.CannotReach('no guide here: '+str(self.guide().get('reason')))
                time.sleep(.04)
        def cue(self):
            c=self.read('pool-weapon.json','tip')
            from pool_person import Cue,AIMING
            import numpy as np
            # A single game frame may still carry the stance while pairing
            # follows a head turn. Wait for a complete aiming sample.
            for step in range(20):
                if c.get('stancePhase')!=AIMING or 'trackedBridge' in c:break
                time.sleep(.02)
                c=self.read('pool-weapon.json','tip')
            bridge='trackedBridge' if c.get('stancePhase')==AIMING else 'bridgeSocket'
            if bridge not in c:
                from pool_person import CannotReach
                raise CannotReach('no paired grip sample')
            return Cue(*(np.array(c[k]) for k in ('tip','rearSocket',bridge)),c['stancePhase'],
                c.get('pairedSequence',0),c.get('poseState',''),c.get('bridgeLatched',False),c.get('pairedQpc',0))
    person=Visitor(q)
    person.eyes_behind=1.04
    person.side_on=10
    # Keep the right eye clear as the shaft rises over the rail. Never
    # compensate by lifting the cue through the supporting hand.
    person.above_white=.416
    if mark:
        person.sight_log=lambda event,seat,m,ok:mark(q,event,seat=seat,clear=bool(ok),**m)
    # Easy's follow-through ends at ten scaled game units. Placing the
    # ferrule 13.5 cm behind the ball used almost all of that reach before
    # head or wrist motion. Start a hand width away and keep the same
    # tracking noise, stroke, collision and native hit tests.
    person.tip_gap=.09 if person.assisted() else .135
    person.bridge_order=(.62,.50,.36,.24)
    person.natural=False
    return person


def pick_up(q,mark,n,minutes):
    """Continue an actual opponent break. The baseline is taken before the
    next stroke, never described as a count from before the opening break."""
    import pool_scenes as table
    a=people[n-1]
    view=current(q,a.stop)
    m=table.match_state(q)
    require(active(q) and m and not m.get("finished") and not table.result(q)
            and not m['moving'] and not m['turn'],'Wait for a live player turn')
    gen=m['generation']
    with LOG.open('rb') as f:
        data=f.read()
    header=f'Tour rack gen={gen} table={view["ref"]} actor={q.expr(form(a.owner,a.reference))} seat={n} mode={m["mode"]} '
    off=data.rfind(b'Tour rack gen=')
    require(off>=0 and data[off:].startswith(header.encode()) and b'ticket=1' in data[off:].splitlines()[0],
            'Unverified ticket')
    prior=count_prize(q,mark,n)
    require(prior[2]==0,'Already rewarded')
    meta=dict(pid=q.state()['pid'],gen=gen,offset=off,table=view['ref'],number=n,level=a.level,before=prior,
              atShot=m['shots'])
    (q.session/'tour-match.json').write_text(json.dumps(meta))
    q.neutral()
    return full(q,mark,n,minutes,True)


def balance(q,mark,action="turn"):
    """On an idle turn, try to recover the two arms with the held cue.
    Use only tracked head, grips and turn input. Keep aim triggers at rest.
    """
    s=q.state('pool-match-state.json') or {}
    require(active(q) and s.get('turn')==0 and not s['moving'],'Wait until our turn')
    before=condition(q,mark,'holding')
    require(before[6] and not before[-1] and not q.expr('GetActiveMenuMode'),'Hold cue in play')
    def measure(tag):
        a=q.core()
        gap=[round(math.dist(l,r)*100,2) for l,r in zip(a['selectorPalms'],a['nativeGripTracking'])]
        angles=q.expr(('player.GetAngle Z','player.GetPos X','player.GetPos Y'))
        mark(q,'balance',stage=tag,gap=gap,player=angles,hands=a['selectorPalms'],
             xr=a['nativeGripTracking'],head=q.state()['head']['pos'])
        return gap
    q.xr('trigger l 0','trigger r 0')
    def together(stage):
        q.pose('head to 0 1.184 .014 0 -28 0 1250',
               'hand l to grip -.193 .948 -.314 -8 22 -6 1134',
               'hand r to grip .195 .954 -.313 8 18 6 1181',delay=1.77)
        return measure(stage)
    together('begin')
    if action=='spread':
        # Bring tracked grips *to* the resting hand locations in stages,
        # then bring them together, without pulling either trigger.
        try:q.pose('stick l 0 -.57',delay=.71)
        finally:q.pose('stick l 0 0',delay=1.14)
        measure('step')
        for h,z,w,tag in ((.985,-.098,.492,'open'),(1.03,-.026,.713,'wide'),(1.116,-.19,.619,'reach'),(1.034,-.342,.427,'in')):
            q.pose(f'hand l to grip {-w} {h} {z} -26 15 -7 986',
                   f'hand r to grip {w} {h} {z} 26 15 7 975',delay=1.36)
            measure(tag)
        together('tucked')
    if action=='holster':
        import pool_scenes as scenes
        import pool_person
        q.go('player.SetWeaponOut 0')
        time.sleep(1.65)
        together('stowed')
        condition(q,mark,'stowed')
        require(active(q) and not q.expr('player.IsWeaponOut') and
                q.expr('Player.GetItemCount '+pool_person.CUE)==before[4],'Unsafe holster')
        scenes.PoolPerson(q).draw_cue()
        time.sleep(1.95)
        together('new draw')
    q.pose('head to 0 1.181 .008 0 -4 0 1091',
           'hand l to grip -.435 1.254 -.244 -18 10 -6 1460',
           'hand r to grip .434 1.251 -.255 16 15 5 1477',delay=1.96)
    measure('raised')
    together('returned')
    for i,d in enumerate((.82,-.82)):
        try:q.pose(f'stick r {d} 0',delay=.74)
        finally:q.pose('stick r 0 0',delay=1.32)
        measure('turn'+str(i))
    gap=together('settle')
    end=condition(q,mark,'settled')
    m=q.state('pool-match-state.json')
    require(end[0]==before[0] and end[4:]==before[4:] and active(q) and
            m['generation']==s['generation'] and m['shots']==s['shots'] and m['turn']==s['turn'],
            'Unexpected game change')
    mark(q,'recovery',gap=gap,withinReach=max(gap)<8)
    require(max(gap)<8,('Hand still outside reach after recovery',gap))


def scratch(q,mark,edge="near"):
    """On the actual practice rack, intentionally pot the white with the cue.
    No script sets a ball, turn, score, in-hand flag or button result."""
    import pool_scenes as table
    import pool_person
    import importlib
    importlib.reload(pool_person)
    importlib.reload(table)
    view=current(q,"gs")
    m=table.match_state(q)
    require(view['ref']==table.TABLE and active(q)==1 and table.my_turn(m) and
            m["mode"]==1 and m["rules"]==1 and not m["inhand"] and m["shots"]==0,
            "Begin in nine-ball practice at the Prospector")
    hp=q.expr("player.GetAV Health")
    stock=q.expr("player.GetItemCount "+pool_person.CUE)
    require(stock>0 and edge in ("near","far","side"),"Choose one pocket and carry the house cue")
    target=table.pool_table.POCKETS[{"near":0,"far":3,"side":1}[edge]]
    shot=table.pool_table.Shot(0,target,target)
    person=rail_player(q,table,mark)
    person.white_ref=0x920
    white=m['balls'][0][:5]
    mark(q,"scratch aim",generation=m["generation"],before=white,pocket=target,
         hp=hp,cues=stock,mode="easy" if person.assisted() else "physical")
    offset=LOG.stat().st_size
    try:
        require(table.take_shot(q,person,m,"",choices=[shot]),"Did not make the scratch stroke")
        end=table.wait_for("white at rest",lambda:v if table.my_turn(v:=table.match_state(q)) and
                            v["shots"]>m["shots"] else None,35)
        with LOG.open("rb") as f:
            f.seek(offset)
            contacts=re.findall(r'^Native held cue stroke speed=([.0-9]+) m/s ref=(\w+) ball=([.0-9]+) scale=([.0-9]+) mode=(\w+)',f.read().decode(errors='replace'),re.M)
        mark(q,"scratch stroke",shots=end["shots"],white=end["balls"][0][:5],
             prior=m["generation"],generation=end["generation"],inhand=end["inhand"],contacts=len(contacts))
        require(len(contacts)==1 and end["generation"]==m["generation"] and end["shots"]==1
                and white[4] and not end["balls"][0][4] and end["inhand"],"The white did not scratch")
        place(q,mark,end)
    finally:
        leave(q,mark)
        time.sleep(1.06)
        total=q.expr("player.GetItemCount "+pool_person.CUE)
        now=q.expr("player.GetAV Health")
        mark(q,"scratch exit",hp=now,cues=total,active=active(q),before=stock,initial=hp)
        require(total==stock and now>=hp and not active(q),"Unsafe exit after practice")


def six(q,mark,view="full",action="six"):
    import pool_scenes as table
    # Exercise the real local practice menu. The stock snooker request
    # starts a challenge against Sunny, who may be outside the saloon.
    navigate=runpy.run_path(str(q.root/'tests/installer_cases.py'))['navigate']
    hp=q.expr("player.GetAV Health")
    import pool_person
    count=lambda:q.expr("player.GetItemCount "+pool_person.CUE)
    original=count()
    try:
        require(view in ('full','arm','direct') and action in ('six','eight','end','cancel','back','tab'),'Unexpected rack test')
        if view=='direct':
            require(action=='six','Only fresh six-red practice uses the direct control')
            table.GAMES['solo_six']=(9,2,1)
            table.start_game(q,'solo_six')
        else:
            old=counter(q,mark,'gs','Practice','rail',keep=True)
            navigate(q,view,'pool',action)
            if action in ('cancel','back','tab'):
                require(view=='full','Only a paused queue can be canceled')
                time.sleep(2.25)
                same=table.match_state(q)
                mark(q,'after cancel',method=action,prior=old,generation=same.get('generation'),
                     active=active(q),shots=same.get('shots'))
                require(active(q) and same.get('generation')==old and same['shots']==0 and
                        not q.expr('GetActiveMenuMode'),'Cancel retired the original rack')
                mark(q,'original rack retained',generation=old,shots=0,mode=same['mode'])
                return
            if action=='end':
                table.wait_for('rack closure',lambda:not active(q),10)
                require(not q.expr("GetActiveMenuMode") and q.expr("player.GetAV Health")==hp and
                        original>0 and count()==original,'Unsafe rack closure')
                mark(q,'end confirmed',prior=old,active=active(q),cues=count(),hp=hp)
                return
            def replacement():
                state=table.match_state(q)
                return state if state.get('generation') not in (None,0,old) and active(q) else None
            fresh=table.wait_for('new rack from the Pip-Boy',replacement,16)
            require(fresh['mode']==1 and fresh['rules']==(2 if action=='six' else 0) and fresh['shots']==0 and
                    not q.expr('GetActiveMenuMode'),'Unexpected new rack')
            mark(q,'fresh rack',prior=old,generation=fresh['generation'],shots=0,mode=fresh['mode'],rules=fresh['rules'])
            if action=='eight':
                require([i for i,b in enumerate(fresh['balls']) if b[4]]==list(range(16)),'Incomplete rack')
                return
        time.sleep(2.15)
        start=table.match_state(q)
        mark(q,'six reds',rules=start["rules"],generation=start["generation"],mode=start["mode"],
             balls=[i for i,b in enumerate(start['balls']) if b[4]],hp=hp,cues=original)
        require(start["mode"]==1 and start["rules"]==2 and start["shots"]==0 and
                [i for i,b in enumerate(start["balls"]) if b[4]]==list(range(13)),"Expected six-red snooker")
        m=table.wait_for('my turn',lambda:v if table.my_turn(v:=table.match_state(q)) else None,175)
        if m['inhand']:
            place(q,mark,m)
            m=table.match_state(q)
        person=rail_player(q,table,mark)
        with LOG.open("rb") as f:
            f.seek(0,2)
            require(table.take_shot(q,person,m,''),"No shot")
            time.sleep(1.4)
            contacts=re.findall(r'^Native held cue stroke speed=([.0-9]+) m/s ref=(\w+) ball=([.0-9]+) scale=([.0-9]+) mode=(\w+)',f.read().decode(errors='replace'),re.M)
        later=table.match_state(q)
        require(len(contacts)==1 and later["shots"]>m['shots'],"Did not hit the white")
        mark(q,"six stroke",mode=contacts[0][-1],launch=float(contacts[0][2]),speed=float(contacts[0][0]),
             retries=getattr(person,'rejected',0),shots=later['shots'],previous=m['shots'],rules=later['rules'],hp=q.expr("player.GetAV Health"))
        require((contacts[0][-1]=='easy')==person.assisted(),'Check shot mode')
    finally:
        primary=sys.exc_info()[1]
        try:
            if time.time()-(q.session/'state.json').stat().st_mtime>4:
                raise RuntimeError('Simulator stopped publishing poses')
            leave(q,mark)
            time.sleep(.75)
            after=q.expr("player.GetAV Health")
            current_count=count()
            mark(q,"six exit",hp=after,cues=current_count,initial=hp,before=original)
            require(after>=hp and current_count==original and original>0 and not active(q),"Damage or lost cue")
        except Exception as cleanup:
            if primary is None:raise
            print('Rack cleanup unavailable',str(cleanup)[:150],flush=True)
    require(q.expr("player.GetAV Health")>=hp and count()==original and original>0,"Damage or lost cue")


def full(q,mark,n,minutes,resume=False,control=False):
    """A native complete rack. Only XR strokes count. Reposition test feet for
    each shot. Never set a turn, ball, winner or ledger. No state restoration."""
    import pool_scenes as table
    if resume:
        # The fixture remains open across test cases. Reload only the test
        # player's choice of shot when continuing an interrupted case.
        import importlib
        importlib.reload(table.pool_table)
        importlib.reload(table)
    player=people[n-1]
    require(player.number==n and 1<=minutes<=30,'Pick an opponent and a time limit')
    view=current(q,player.stop)
    stamp=q.session/'tour-match.json'
    first_health=condition(q,mark,'continued' if resume else 'before')
    if not resume:
        gen,offset=start(q,mark,n)
        with LOG.open('rb') as f:
            f.seek(offset)
            data=f.read().decode(errors='replace')
        offer=re.search(rf'Tour rack gen={gen} table={view["ref"]} actor=([0-9A-F]{{8}}) seat={n} mode=[24] guest=\d+ skill=(\d) ticket=1',data)
        require(offer and offer[1]==q.expr(form(player.owner,player.reference)),('Missing ticket',n))
        level=int(offer[2])
        start_inv=inventory(q,player,level)
        require(start_inv[2]==0,'Use a fresh fixture for a first win')
        meta=dict(pid=q.state()['pid'],gen=gen,offset=offset,table=view['ref'],number=n,level=level,before=start_inv,
                  startingHealth=first_health[0],stock=first_health[4],originalGhost=first_health[7])
        stamp.write_text(json.dumps(meta))
    else:
        meta=json.loads(stamp.read_text())
        require(meta['pid']==q.state()['pid'] and meta['number']==n and meta['table']==view['ref'] and
                active(q) and not table.result(q),'Missing original rack')
    mark(q,'tour match',**meta,resumed=resume)
    if not resume:watch(q,mark,n,meta['gen'],meta['offset'])
    condition(q,mark,'playing')
    person=rail_player(q,table,mark)
    if resume:
        person.eyes_behind=.885
        person.bridge_order=(.48,.36,.27,.59)
    person.white_ref=0x920 if player.stop=='gs' else 0x940
    # On an optional controlled take, use a softer touch on short pots.
    # Only analog XR input changes. Never write to the solver or game state.
    peak=.77
    origin=person.release
    def squeeze(before):
        cue=person.cue()
        along=float((person.white()[1]-cue.tip)@cue.axis)
        mark(q,'pace address',shot=before+1,gap=round(along,4),planned=person.tip_gap,
             slope=round(float(cue.axis[1]),3))
        try:
            if control:
                mark(q,'trigger travel',peak=peak,shot=before+1)
                q.pose('trigger r .16',delay=.07)
                q.pose('trigger r %.3f'%peak,delay=.56)
                q.xr('trigger r 0')
                for _ in range(40):
                    if person.read('pool-match-state.json','shots')['shots']>before:
                        return
                    time.sleep(.05)
                raise table.CannotReach('No visible stroke after squeeze')
            origin(before)
        except table.CannotReach:
            mark(q,'pace miss',shot=before+1,gap=round(along,4))
            raise
    person.release=squeeze
    approach=person.address
    def address(match,shot):
        nonlocal peak
        run=math.dist(match['balls'][0][:2],shot.arrive)
        pot=math.dist(match['balls'][shot.ball][:2],shot.pocket) if shot.pocket else 280
        peak=round(min(.75,.466+.000235*(run+pot)),3)
        if shot in options:
            mark(q,'cushion attempt',ball=shot.ball,where=shot.arrive,shot=match['shots']+1)
        return approach(match,shot)
    person.address=address
    fail=0
    retry=resume
    prior=None
    previous_board=None
    stalled=time.monotonic()
    deadline=stalled+minutes*60
    while not table.result(q):
        m=table.match_state(q)
        require(m and m['generation']==meta['gen'] and m['rules']==1,'Lost the original rack')
        state=(m['shots'],m['turn'],m['moving'],m['inhand'],m['equipmentPause'])
        if prior!=state:
            if (prior and prior[0]==m['shots'] and prior[1]==1 and m['turn']==0
                    and not any(prior[2:]) and not any(state[2:]) and previous_board):
                # After a missed stroke, do not count a pass as a shot. Confirm
                # that every ball stayed put before allowing the player to aim.
                now=[tuple(b[:5]) for b in m['balls']]
                mark(q,'turn returned',generation=m['generation'],shots=m['shots'],
                     lowest=m['lowest'],balls=len(now),unchanged=previous_board==now)
                require(previous_board==now,'Balls changed during an unplayed turn')
            previous_board=[tuple(b[:5]) for b in m['balls']]
            prior=state
            mark(q,'tour turn',number=n,shots=m['shots'],turn=m['turn'],rolling=m['moving'],
                 lowest=m['lowest'],inhand=m['inhand'],left=[i for i,b in enumerate(m['balls']) if b[4]])
            stalled=time.monotonic()
        require(time.monotonic()<deadline and time.monotonic()-stalled<101,('Timed out',state))
        if time.monotonic()-stalled>6 and not active(q) and not table.result(q):
            mark(q,'rack cancelled',generation=m['generation'],shots=m['shots'],turn=m['turn'],
                 hp=q.expr('player.GetAV Health'),active=active(q))
            raise RuntimeError(('Rack ended without a result',state))
        if not table.my_turn(m):
            time.sleep(.15)
            continue
        if m['inhand']:
            place(q,mark,m)
            continue
        # When the table blocks the wrist, approach from another side
        # before repeating almost identical cuts on the same line.
        shots=table.pool_table.choose_shots(m)
        options=table.pool_table.kicks(m)[:3]
        order=(options+shots if retry or fail else shots[:-2]+options+shots[-2:])
        retry=False
        if table.take_shot(q,person,m,'',choices=order):
            mark(q,'tour swing',number=n,shot=m['shots']+1,mode='easy' if person.assisted() else 'physical',
                 rejected=getattr(person,'rejected',0))
            fail=0
        else:
            fail+=1
            require(fail<2,('Could not reach the shot',m['shots']))
        time.sleep(.25)
        stalled=time.monotonic()
    time.sleep(2)
    outcome=table.result(q)
    after=inventory(q,player,meta['level'])
    with LOG.open('rb') as f:
        f.seek(meta['offset'])
        log=f.read().decode(errors='replace')
    swings=re.findall(r'Native held cue stroke speed=([.0-9]+) m/s ref=(\w+) ball=([.0-9]+) scale=([.0-9]+) mode=(\w+)',log)
    shots=len(swings)
    rival=len(re.findall(r'(?:Native|Unseen) cue contact:',log))
    first=outcome.get('winner')==0
    expected=meta['before'][:]
    if first:
        expected=[expected[0]+catalog.CAPS[meta['level']],max(1,expected[1]),2]
    receipts=[l for l in log.splitlines() if l.startswith('Tour settlement')]
    passes=[l for l in log.splitlines() if l.startswith('Saloon: pass ')]
    if passes:
        mark(q,'guest yields',passes=passes)
        require('ending the game' not in log,'An unreachable stance still ended the game')
    mark(q,'tour final',number=n,resumed=resume,before=meta['before'],after=after,expected=expected,
         swings=swings,rival=rival,settlement=receipts,**outcome)
    require(outcome.get('finished') and shots+rival==outcome['shots'] and shots and rival,'Incomplete game history')
    require(after==expected and len(receipts)==int(first) and
            (not first or receipts[0].endswith('result=1')),'Incorrect reward')
    leave(q,mark)
    time.sleep(1.35)
    final=condition(q,mark,'off table')
    if 'startingHealth' in meta:
        mark(q,'rack safety',before=meta['startingHealth'],after=final[0],
             stockBefore=meta['stock'],stockAfter=final[4],
             originalGhost=meta['originalGhost'],afterGhost=final[7],drawn=final[6])
        require(final[0]>=meta['startingHealth'] and final[4]>=meta['stock'] and not final[6]
                and final[7]==meta['originalGhost'],('Unsafe exit',meta['startingHealth'],final))

def replay(q,mark,n):
    """Play the start of a rematch and leave. No payment function is invoked."""
    a=people[n-1]
    baseline=count_prize(q,mark,n)
    require(baseline[1:]==[1,2] and not active(q),'Start after a first win')
    try:
        gen,offset=start(q,mark,n)
        watch(q,mark,n,gen,offset)
    finally:
        leave(q,mark)
    time.sleep(1.65)
    after=inventory(q,a,a.level)
    with LOG.open('rb') as f:
        f.seek(offset)
        paid=f.read().count(b'Tour settlement')
    mark(q,'rematch left',number=n,before=baseline,after=after,generation=gen,payments=paid)
    require(after==baseline and not paid,'Reward changed on leaving the rematch')


def reload_prize(q,mark,n):
    """Write only a new, named file in the disposable local-saves profile.
    Use the private clock to tell a successful load from an idle command."""
    a=people[n-1]
    baseline=count_prize(q,mark,n)
    require(baseline[1:]==[1,2] and not active(q),'Start after a first win')
    session=game(q)
    profile=ROOT/'work/package-qa/profiles/FC Private Playtest'
    saves=profile/'saves'
    require(saves.resolve()==saves and saves.is_dir() and session['pid']==q.pid and
            'LocalSaves=true' in (profile/'settings.ini').read_text(),'No isolated local saves')
    name='FC_QA_Reward'+str(int(n))
    targets=[saves/(name+x) for x in ('.fos','.nvse')]
    require(not list(saves.glob(name+'.*')) and all(p.resolve()==p for p in targets),'Existing save')
    q.neutral()
    q.go('player.SetWeaponOut 0')
    time.sleep(1.1)
    require(not q.expr('GetActiveMenuMode') and not q.expr('player.IsInCombat'),'World busy')
    clock=lambda:q.expr('GetCurrentTime')
    earlier=clock()
    cell=q.expr('player.GetParentCell')
    q.go('save '+name)
    end=time.monotonic()+32.
    while not all(p.is_file() and p.stat().st_size>1024 for p in targets):
        if time.monotonic()>end:raise RuntimeError('Private save did not complete')
        time.sleep(.42)
    time.sleep(3.)
    sizes=[p.stat().st_size for p in targets]
    mark(q,'reward saved',number=n,before=baseline,sizes=sizes,hour=earlier,room=cell)
    q.go('Set GameHour To '+str((int(earlier)+4)%24))
    time.sleep(1.41)
    moved=clock()
    require(abs(moved-earlier)>2,'Clock marker failed')
    q.go('load '+name)
    q.await_play()
    q.dismiss()
    time.sleep(3.3)
    after=inventory(q,a,a.level)
    now=clock()
    returned=q.expr('player.GetParentCell')
    mark(q,'reward restored',number=n,before=baseline,after=after,hour=now,between=moved,prior=earlier,
         room=returned,active=active(q))
    require(abs((now-earlier+12)%24-12)<1 and after==baseline and cell==returned and not active(q),
            'Reward or clock was not restored')


def prize(q,mark,n,level,hit=False):
    import pool_person
    a=people[n-1]
    level=a.level if level<0 else level
    r=a.reward(level)
    code=q.expr(form(r['plugin'],r['form']))
    inv=inventory(q,a,level)
    require(not active(q) and inv[1:]==[1,2] and exists(code),'Need the actual awarded cue after play')
    mark(q,'tour owned',number=n,level=level,cue=r['cue'],form=code,inventory=inv)
    if not hit and os.getenv('FC_TOUR_POWERED')=='1':
        # This scene takes a previously paid object through the same
        # telescope and stow checks as the range. Never inject a sample.
        current(q,a.stop)
        trial=runpy.run_path(str(q.root/'tests/cue_trials.py'))
        cue,=[c for c in trial['cues'].workshop(*catalog.read())
              if c.form==r['form'] and c.plugin.casefold()==r['plugin'].casefold()]
        used=trial['present'](q,mark,cue,grant=False,inspection=True)
        eq=trial['state'](q)
        require(used==code and eq.get('equipped')==int(code,16) and eq.get('leaf') and eq.get('drawn') and
                eq.get('powered') and not eq.get('guarded'),'Unconfirmed prize deployment')
        mark(q,'tour drawn',number=n,form=code,weapon=eq['equipped'],leaf=True,venue=a.stop,hit=False)
        trial['show'](q,mark,cue,hold=.79)
        eq=trial['state'](q)
        require(eq.get('equipped')==int(code,16) and eq.get('drawn') and not active(q),'Lost display')
        mark(q,'tour display',number=n,form=code)
        trial['put_away'](q,mark,cue,code)
        require(inventory(q,a,level)==inv,'Prize inventory changed during display')
        return
    q.neutral()
    bot=None
    if hit:
        scene=runpy.run_path(str(q.root/'tests/picture_scenes.py'))
        bot=scene['_range'](q)
        q.go('player.SetWeaponOut 0','Set GameHour To 16')
        bot.visit()
        q.await_play()
        q.dismiss()
        # The range arrival marker is 350 units east of the target lane.
        q.go('player.SetPosEx -65770 2170 8382','player.SetAngle Z 0')
        time.sleep(1.6)
    else:current(q,a.stop)
    q.pose('head pose 0 1.29 0 0 -21 0','hand l grip pose -.30 .71 -.19 0 15 0',
           'hand r grip pose .26 .89 -.29 0 12 0',delay=.6)
    q.command('sc_weapons')
    time.sleep(.7)
    q.command('sc_pick '+code)
    time.sleep(1.15)
    if q.expr('player.GetEquippedObject 5')!=code or not q.expr('player.IsWeaponOut'):
        mark(q,'wheel fallback',number=n)
        q.neutral()
        q.go('player.SetWeaponOut 0','player.EquipItem '+code+' 0 1')
        time.sleep(.5)
        q.go('player.SetWeaponOut 1')
        time.sleep(1.3)
    def held():
        status=q.state('pool-weapon.json') or {}
        require(status.get('equipped')==int(code,16) and status.get('drawn') and status.get('leaf')
                and q.expr('player.GetEquippedObject 5')==code and q.expr('player.IsWeaponOut')
                and not active(q) and not q.expr('GetActiveMenuMode'),('No drawn reward',code,status.get('equipped')))
        return status
    eq=held()
    mark(q,'tour drawn',number=n,form=code,weapon=eq['equipped'],leaf=True,venue=a.stop,hit=hit)
    if not hit:
        q.xr('hand r to grip .38 .92 -.39 58 29 12 1520','head to -.025 1.25 0 -6 -23 0 1430')
        time.sleep(1.92)
        q.xr('hand r to grip .30 1.03 -.36 103 35 21 2100','head to .03 1.26 -.08 5 -13 0 2050')
        time.sleep(2.7)
        held()
        mark(q,'tour display',number=n,form=code)
        return
    dummy=bot.robot('00167EF1',distance=81,health=170)
    try:
        require(dummy.startswith('FF') and dummy==bot.rigBot(),'No disposable target')
        health=bot.botStat('GetAV Health')
        require(health>0 and not bot.botStat('GetDead'),'Inactive target')
        feet=q.expr(tuple('player.GetPos '+a for a in 'XYZ'))
        at=[bot.botStat('GetPos '+a) for a in 'XYZ']
        require(abs(feet[0]-at[0])<10 and 69<at[1]-feet[1]<91 and abs(feet[2]-at[2])<10,('Check range alignment',feet,at))
        mark(q,'tour dummy',ref=dummy,health=health,number=n,form=code,feet=feet,target=at)
        for turn in range(3):
            held()
            pool_person.PoolPerson(q).sweep_cue()
            time.sleep(.45)
            amount=bot.botStat('GetAV Health')
            item=bot.botStat('GetHitWeapon')
            who=bot.botStat('GetHitAttacker')
            mark(q,'tour impact',number=n,attempt=turn,health=amount,hit=item,attacker=who)
            if amount<health and item==code and who=='00000014':return
        raise RuntimeError('No damage from this exact weapon')
    finally:
        if dummy==bot.rigBot():bot.dispose()

def menu_preview(q,mark,n):
    """Navigate the real activator and the engine's visible button tiles.
    The preview backs out of the wager. Does not select or start a rack."""
    require(1<=n<=len(people) and not active(q),'Cannot open table menu')
    player=people[n-1]
    view=current(q,player.stop)
    r=rooms[player.stop]
    require(view['ref']==q.expr(form(r.source(),r.tables[view['idx']])),'Wrong table')
    def clean(s):return s.replace('"','')
    def menu():
        for _ in range(15):
            if q.expr('GetActiveMenuMode')==1001:
                time.sleep(.65)
                return
            time.sleep(.15)
        raise RuntimeError(('No table menu',q.expr('GetActiveMenuMode')))
    box='MessageMenu/NOGLOW_BRANCH/MM_MainRect/'
    def click(expected):
        menu()
        for i in range(8):
            node=box+'MM_ButtonList/MM_Button:'+str(i)
            text=q.expr('GetUIString "'+node+'/string"')
            if text==expected:
                mark(q,'tour button',number=n,choice=expected,row=i)
                require(q.expr('ClickMenuButton "'+node+'" 1')==1,('Button rejected',text))
                time.sleep(.8)
                return
        raise RuntimeError(('Button missing',expected,q.expr('GetUIString "'+box+'MM_MessageText/string"')))
    held=q.expr('GetActiveMenuMode')
    require(held==0,('Not in gameplay',held))
    q.neutral()
    q.pose('head pose 0 1.34 0 0 -5 0','hand l grip pose -.34 .54 -.13 0 0 0','hand r grip pose .34 .54 -.13 0 0 0',delay=.5)
    q.expr('('+form(r.source(),r.tables[view['idx']])+').Activate PlayerRef 1')
    menu()
    require(q.expr('PlayerRef.AuxVarGetRef "*_FC_TourTable"')==view['ref'],'Wrong table activated')
    mark(q,'tour activation',stop=player.stop,number=n,table=view['ref'])
    click('Opponents and prizes')
    local=[a.number for a in people if a.stop==r.stop]
    page=local.index(n)//5
    for _ in range(page):click('Next')
    click(clean(player.name))
    menu()
    # The generic expression reader returns the first line. Read the
    # continuation from the same invocation, after its exact log offset.
    logfile=LOG.with_name('SeatedControls.log')
    at=logfile.stat().st_size
    tile='GetUIString "'+box+'MM_MessageText/string"'
    first=q.expr(tile)
    with logfile.open('rb') as f:
        f.seek(at)
        raw=f.read().decode('latin-1').splitlines()
    i,=[i for i,l in enumerate(raw) if ('TEST EXPR '+tile+' => ok=1 type=3 ') in l]
    require(raw[i].endswith('text='+first),'Wrong menu text')
    detail='\n'.join([first]+raw[i+1:i+3])
    require(len(detail.splitlines())==3 and detail.endswith('First win only'),'Truncated terms')
    q.xr('head to -.085 1.33 -.41 0 -5 0 1100')
    time.sleep(1.3)
    mark(q,'tour terms',number=n,opponent=player.name,terms=detail)
    require(isinstance(detail,str) and clean(player.name).upper() in detail
            and 'First win only' in detail and all(str(p['caps']) in detail for p in player.prizes)
            and (n==1 or player.prize in detail),('Incorrect terms',detail))
    time.sleep(3.4)
    q.pose('head to 0 1.34 0 0 -5 0 690',delay=.9)
    click('Back')
    click('Back')
    click('Cancel')
    for _ in range(10):
        if q.expr('GetActiveMenuMode')==0:break
        time.sleep(.18)
    require(not active(q) and not q.expr('GetActiveMenuMode'),'Cancel started play or left menu open')
    mark(q,'tour cancelled',number=n,table=view['ref'])

def counter(q,mark,stop,choice="Practice",method="controller",*,keep=False):
    """The real table activator and menu on a fresh local rack, with no pool requests from the test."""
    view=current(q,stop)
    room=rooms[stop]
    base=form(room.source(),room.tables[view["idx"]])
    active_table='PlayerRef.AuxVarGetRef "*_FC_TourTable"'
    require(choice in ("Practice","Trick","Pair") and method in ("controller","native","look","rail"),"Unexpected choice")
    need_row=("Practice","Trick shots","Two players").index({"Trick":"Trick shots","Pair":"Two players"}.get(choice,choice))
    target=["Practice","Trick shots","Two players"][need_row]
    require(not active(q) and not q.expr("GetActiveMenuMode") and not q.expr("player.IsInCombat"),"Not ready to activate")
    modes=[1,3,4]
    match=lambda:q.state("pool-match-state.json") or {}
    equipped=lambda:q.state("pool-weapon.json") or {}
    before=match().get("generation",-1)
    hp=q.expr("player.GetAV Health")
    q.neutral()
    q.go('player.SetWeaponOut 0')
    yaw=view['yaw']
    if method=="rail":
        require(stop=="gs","Only on the Prospector side rail")
        q.go("player.SetPosEx 278 -174 3459")
        q.pose("head to 0 1.128 0 0 -12 0 1144",delay=1.63)
        coords=q.expr(tuple("player.GetPos "+k for k in "XYZ"))
        yaw=(q.expr("player.GetAngle Z")-math.degrees(math.atan2(208-coords[0],-168-coords[1]))+180)%360-180
        mark(q,"by table",position=coords,yaw=yaw,distance=q.expr("player.GetDistance 00107D7B"))
    tall=1.128 if method=="rail" else 1.295
    q.pose(f"head to 0 {tall} 0 {yaw} -17 0 1060",delay=1.29)
    if method=="rail":
        # The stock VR crosshair follows the pointing hand. Face the cloth,
        # then point at it before touching the controller button.
        q.pose("head to -.06 1.12 -.011 82 -25 0 873",
               "hand r to grip -.36 .865 -.18 75 12 2 1166",
               "hand l to grip -.21 .711 .19 84 34 -6 969",delay=1.8)
        actor=q.expr("GetCrosshairRef")
        mark(q,"target felt",table=actor,pitch=-25,yaw=82)
        require(actor==view['ref'],("Wrong rail",actor))
        q.pose("btn a press 149",delay=1.31)
    elif method!="native":
        seen=False
        for p in (-21,-28,-35,-42,-49,-56,-15,-10):
            q.pose(f"head to .006 {tall} -.01 {yaw} {p} 0 494",delay=.795)
            actor=q.expr("GetCrosshairRef")
            mark(q,"aim",target=actor,pitch=p)
            if actor==view['ref']:
                seen=True
                mark(q,"target felt",table=actor,pitch=p,yaw=yaw)
                break
        if method=="look":return mark(q,"last target",seen=actor,want=view['ref'])
        require(seen,("No table under reticle",actor,view['ref']))
        q.pose('btn a press 147',delay=1.34)
    else:
        q.expr("("+base+").Activate PlayerRef 1")
        time.sleep(1.05)
    # The activator and its message land on separate game frames. A busy
    # renderer can delay either. Wait for both without pressing A again.
    deadline=time.monotonic()+9
    while True:
        menu=q.expr("GetActiveMenuMode")
        selected=q.expr(active_table)
        if menu==1001 and selected==view['ref']:break
        if menu not in (1001,0) or active(q) or time.monotonic()>=deadline:
            raise RuntimeError(("Wrong table or no choices",menu,selected,view['ref']))
        time.sleep(.16)
    box='MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_ButtonList/MM_Button:'
    count=6 if stop=="gs" else (5 if any(a.stop==stop for a in people) else 4)
    buttons=q.expr(tuple('GetUIString "'+box+str(i)+'/string"' for i in range(count)))
    mark(q,'open table',room=room.title,ref=view['ref'],buttons=buttons,method=method)
    require(tuple(buttons[::-1][:3])==("Practice","Trick shots","Two players"),("Unexpected table menu",buttons))
    if method=="native":
        require(q.expr('ClickMenuButton "'+box+str(buttons.index(target))+'" 1')==1,"Choice rejected")
    else:
        for _ in range(need_row):
            q.pose("stick l 0 -.9",delay=.144)
            q.pose("stick l 0 0",delay=.804)
        q.pose("btn a press 154",delay=1.2)
    if choice=="Pair":
        # The current menu separates a shared headset from two connected games.
        require(q.expr("GetActiveMenuMode")==1001,"Missing two-player submenu")
        seats=q.expr(tuple('GetUIString "'+box+str(i)+'/string"' for i in range(4)))
        mark(q,"seat choices",buttons=seats)
        require(tuple(seats[::-1])==("Pass the headset","Host TTWVR rack","Join TTWVR rack","Cancel"),
                ("Unexpected seats",seats))
        if method=="native":
            require(q.expr('ClickMenuButton "'+box+str(seats.index("Pass the headset"))+'" 1')==1,"Seat rejected")
        else:q.pose("btn a press 151",delay=1.15)
    end=time.monotonic()+12
    while time.monotonic()<end:
        m=match()
        if m.get("generation")!=before and m.get("mode")==modes[need_row] and active(q):break
        time.sleep(.25)
    else:raise RuntimeError(("No new rack",target,match().get("mode"),q.expr("GetActiveMenuMode"),active(q)))
    time.sleep(3.13)
    import pool_person
    count=q.expr("player.GetItemCount "+pool_person.CUE)
    require(count>0,"No cue in the local fixture")
    was_out=q.expr("player.IsWeaponOut")
    initial=q.expr("player.GetEquippedObject 5")
    pool_person.PoolPerson(q).draw_cue()
    mark(q,"equip cue",count=count,before=initial,drawnBefore=was_out,after=q.expr("player.GetEquippedObject 5"))
    m=match()
    equipment=q.state("pool-equipment.json") or {}
    v=equipped()
    alive=[j for j,b in enumerate(m['balls']) if b[4]]
    cued=q.expr('player.GetEquippedObject 5')
    out=q.expr('player.IsWeaponOut')
    mark(q,'new rack',mode=m['mode'],rules=m['rules'],generation=m['generation'],shots=m['shots'],
         cue=cued,drawn=out,weapon=v.get('equipped'),white=(equipment.get('items') or [None]*9)[8],balls=alive)
    require(active(q) and q.expr('GetActiveMenuMode')==0 and m['shots']==0 and m['rules']==0 and
            v.get('equipped') and v['equipped']==int(cued,16) and out and 0 in alive and len(alive)>=2,
            "Cannot confirm a clean rack with a cue")
    if choice=="Pair":require(not m.get("linkSeat"),"Expected local two-player mode")
    if not need_row:require(len(alive)==16,"Practice rack is incomplete")
    if keep:return m['generation']
    time.sleep(1.23)
    for turn in range(3):
        if not active(q):break
        q.pose("btn b press 157",delay=1.36)
        mark(q,"leave press",active=active(q),weapon=q.expr("player.IsWeaponOut"),ms=157)
    require(not active(q) and not q.expr("GetActiveMenuMode"),"Rack remained active")
    leave(q,mark)
    final=q.expr("player.GetAV Health")
    mark(q,"healthy exit",hp=final,initial=hp,menu=q.expr("GetActiveMenuMode"),weapons=q.expr('player.IsWeaponOut'))
    require(final>=hp and not q.expr('GetActiveMenuMode') and not q.expr('player.IsWeaponOut'),"Unclean exit")


def run(q,mark,ready,case,*args):
    game(q)
    if case=='load':return archive_check(q,mark)
    if case=='lab':return runpy.run_path(str(q.root/'tests/cue_trials.py'))['run'](q,mark,*args)
    if case=='loose':return runpy.run_path(str(q.root/'tests/pool_loose.py'))['run'](q,mark,ready,*args)
    if case=='leave':return leave(q,mark)
    if case=='hour':
        ready(q)
        hour=int(args[0])
        require(0<=hour<=23 and not active(q),'Unsafe clock change')
        q.go('Set GameHour To '+str(hour))
        time.sleep(4.5)
        if q.expr('GetActiveMenuMode')==1009:q.go('CloseAllMenus')
        q.await_play()
        mark(q,'tour hour',requested=hour,actual=q.expr('GetCurrentTime'))
        return
    if case=='room':
        ready(q)
        view=travel(q,mark,rooms[args[0]],int(args[1]) if len(args)>1 else 0,int(args[2]) if len(args)>2 else 1)
        inspect(q,mark,args[0])
        return
    if case=='people':return inspect(q,mark,args[0])
    if case=='continue':return pick_up(q,mark,int(args[0]),int(args[1]) if len(args)>1 else 10)
    if case=='condition':return condition(q,mark)
    if case=='count':return count_prize(q,mark,int(args[0]))
    if case=='turns':return turns(q,mark,int(args[0]))
    if case=='balance':return balance(q,mark,*args)
    if case=='six':return six(q,mark,*args)
    if case=='scratch':return scratch(q,mark,*args)
    if case=='counter':return counter(q,mark,*args)
    if case=='pay':return settlement(q,mark,args[0],int(args[1]) if len(args)>1 else 0)
    if case in ('full','finish'):return full(q,mark,int(args[0]),int(args[1]) if len(args)>1 else 18,case=='finish',len(args)>2 and args[2]=='control')
    if case=='visit':
        # Sample the real first approach. Looking at GetCurrentStablePackage
        # after a cancellation only shows the restored daily schedule.
        n=int(args[0])
        require(n in (2,3),'Choose a saloon visitor')
        a=people[n-1]
        dest='('+form('Filthy Casual Pool.esp',0x804+n)+').'
        expected=q.expr(form('FCSaloonNine.esp',0x7fe+n))
        gen,offset=start(q,mark,n)
        try:
            end=time.monotonic()+6.1
            while time.monotonic()<end:
                status=stats(q,a)
                point=[q.expr(dest+k) for k in ('GetPos X','GetPos Y','GetDisabled')]
                live=active(q)
                at=[status['GetPos X'],status['GetPos Y']]
                mark(q,'guest route',number=n,expected=expected,cell=status['GetParentCell'],
                     package=status['GetCurrentStablePackage'],ai=status['GetCurrentAIPackage'],at=at,
                     dialogue=status['GetDialogueTarget'],distance=round(math.dist(at,point[:2]),1),
                     marker=point,active=live)
                if not live:break
                time.sleep(.26)
            return watch(q,mark,n,gen,offset)
        finally:
            leave(q,mark)
    if case=='rematch':return replay(q,mark,int(args[0]))
    if case=='restore':return reload_prize(q,mark,int(args[0]))
    if case in ('prize','hit'):
        return prize(q,mark,int(args[0]),int(args[1]) if len(args)>1 else -1,case=='hit')
    if case=='menu':return menu_preview(q,mark,int(args[0]))
    if case=='practice':
        v=current(q,args[0])
        src=rooms[args[0]]
        tbl=form(src.source(),src.tables[v['idx']])
        q.go('player.AuxVarSetRef "*_FC_TourTable" ('+tbl+')','player.AuxVarSetFlt "*_FC_PoolRequest" 5')
        time.sleep(5)
        m=q.state('pool-match-state.json') or {}
        p=q.state('pool-opponent.json') or {}
        e=(q.state('pool-equipment.json') or {}).get('items',[])
        mark(q,'tour practice',active=active(q),generation=m.get('generation'),seat=p,white=e[8] if e else {})
        require(active(q)==1 and p.get('tableRef')==int(v['ref'],16) and m.get('mode')==1 and
                len(e)>8 and e[8]['valid'] and int(e[8]['ref'])&0xffffff==(0x920 if args[0]=='gs' else 0x940),'Practice failed')
        # A practice-only room has no scheduled challenger. Show its
        # actual live rack. Do not substitute an unrelated NPC break.
        mark(q,'practice view',table=v['ref'],stop=args[0],generation=m['generation'],
             balls=sum(int(bool(b[4])) for b in m['balls']))
        dx=v['location'][0]-v['camera'][0]
        dy=v['location'][1]-v['camera'][1]
        yaw=(v['heading']-math.degrees(math.atan2(dx,dy))+180)%360-180
        q.xr(f'head to -.06 1.48 0 {yaw:.2f} -19 0 2310')
        time.sleep(3.8)
        q.xr(f'head to .08 1.41 0 {yaw-12:.2f} -23 0 2520')
        time.sleep(3.1)
        after=q.state('pool-match-state.json') or {}
        require(active(q)==1 and after.get('generation')==m['generation'],'Rack lost')
        mark(q,'practice end',stop=args[0],generation=m['generation'])
        return
    if case in ('play','break'):
        number=int(args[0])
        generation,offset=start(q,mark,number)
        if case=='break':watch(q,mark,number,generation,offset)
        return
    raise ValueError('Unknown test')
