"""Pick a real prop off its support. No equip script, cue or ball transform writes.
The private fixture moves only the actor between the rack and table stances.
Run after the weapon session, in a separate full physical-mode process.
"""
from pathlib import Path
import csv
import math
import runpy
import time

import numpy as np
from pool_person import PoolPerson, unit, numbers, at_most
import pool_table


def require(ok, *why):
    if not ok:raise RuntimeError(why)


def still_hands(q,mark,data,stage):
    """Keep the XR controllers fixed. Compare with native grip points and rendered palms."""
    def read():
        live=q.state()
        eq=data()
        def hand(i,side):
            h=live['hand'+side]
            g=eq['nativeGrips'][i]
            return (h['pos'],g['tracking'],eq['palms'][i],g['valid'],h['gripValid'])
        return live['frame'],eq['handPoseQpc'],hand(0,'L'),hand(1,'R')
    start=read()
    base=start
    for title,duration in [('still',3.6),('after pause',4.4)]:
        if title=='after pause':
            try:
                q.xr('pace timeout 2200','pace step')
                clock=time.monotonic()
                held_frame=q.state()['frame']
                time.sleep(1.25)
                later=q.state()['frame']
            finally:q.xr('pace free','pace timeout 30000')
            mark(q,'control pause',seconds=round(time.monotonic()-clock,3),frames=later-held_frame)
            require(0<=later-held_frame<=2,'Pause did not take')
        clock=time.monotonic()
        samples=[]
        while time.monotonic()-clock<duration:
            v=read()
            if v[1]!=base[1]:
                shifts=[round(math.dist(v[i][k],start[i][k])*1000,1) for i in (2,3) for k in range(3)]
                samples.append([round(time.monotonic()-clock,3),v[0],round((v[1]-base[1])/10000,1),*shifts])
                base=v
            time.sleep(.04)
        require(len(samples)>=15,'Not enough native grip queries')
        mark(q,'fixed '+title,stage=stage,n=len(samples),maxima=[max(row[k] for row in samples) for k in range(2,9)],
             start=start,trace=samples)

def run(q,mark,ready,action="pickup",slot="0"):
    index=int(slot)
    require(0<=index<4 and action in ('survey','empty','pickup','static','align','strike','pose','loss','pause'),'Unknown rack test')
    base=q.root/'tests'
    rig=runpy.run_path(str(base/'pool-equipment-pose.py'))
    scenes=runpy.run_path(str(base/'pool_scenes.py'))
    scenes['PICTURES']['_ready']=ready
    person=PoolPerson(q)
    q.go('player.SetWeaponOut 0')
    scenes['go_to_table'](q)
    scenes['GAMES']['private_practice']=(scenes['PRACTICE_REQUEST'],1,1)
    scenes['start_game'](q,'private_practice')
    def match():return scenes['match_state'](q)
    def data():return person.read("pool-equipment.json","items")
    def cue():return data()['items'][index]
    def actor():return q.expr('player.GetAV Health')
    def now():return np.asarray(q.state()['head']['pos'])
    def go(side,pt,angles,ms):
        require(np.linalg.norm(pt-now())<=.812,'Overreach',side,pt.tolist(),now().tolist())
        q.pose(f'hand {side} to grip {numbers(*pt,*angles)} {ms}',delay=.19+ms/1000)
    def marker(tag,**extra):
        eq=data()
        c=eq['items'][index]
        mark(q,tag,ref=c['ref'],valid=c['valid'],held=c['held'],world=c['world'],tip=c.get('tip'),
             axis=c.get('axis'),palms=eq.get('palms'),shots=match()['shots'],**extra)
    def point():
        return rig['model_point'](data(),index,grip_local)
    def ensure():
        c=cue()
        require(c['ref']==ref and c['held']==2 and c['valid'] and 'tip' in c,'Native grip lost',c['ref'],c['held'],c['valid'])
        return c
    def raw():
        path=q.session/'pool-loose.csv'
        if not path.exists():return []
        with path.open() as f:return [r for r in csv.DictReader(f) if r.get('speed') and int(r['ref'])==ref]
    def samples():
        rows=raw()
        return sum(int(r['advance']) for r in rows),sum(float(r['speed'])>0 for r in rows)
    def observe(tag):
        trace=raw()
        n=sum(int(r['advance']) for r in trace)
        hits=[r for r in trace if float(r['speed'])>0]
        last=trace[-1] if trace else {}
        mark(q,tag,ref=ref,frames=len(trace),advanced=n,touch=last.get('touch'),held=last.get('trigger'),
             waiting=last.get('releaseNeeded'),usable=last.get('usable'),fresh=last.get('fresh'),
             contacts=len(hits),lastSpeed=hits[-1]['speed'] if hits else None,
             blocked=hits[-1]['blocked'] if hits else None)
        return last
    hp=actor()
    try:
        m=scenes['wait_for']('player break',lambda:match() if scenes['my_turn'](match()) else None,9)
        require(not m['shots'],'Needs a clean table')
        if q.expr('player.IsWeaponOut'):
            # Starting a rack can draw the equipped loan cue. Put it
            # away before reaching for the separate physics object.
            q.go('player.SetWeaponOut 0')
            time.sleep(1.2)
            require(not q.expr('player.IsWeaponOut'),'Need an empty hand')
        eq=data()
        ref=eq['items'][index]['ref']
        mark(q,'props on arrival',available=eq['available'],health=hp,
             cues=[[p['ref'],p['valid'],p['held'],p['world']] for p in eq['items'][:4]])
        if action=='survey':return
        require(eq['available'] and not any(c['held'] for c in eq['items'][:4]),'Hands not free')
        if action=='empty':
            shot=pool_table.choose_shots(m)[0]
            course=np.asarray(pool_table.direction(m['balls'][0][:2],shot.arrive))
            person.eyes_behind=1.12
            person.side_on=4
            person.tip_gap=.135
            person.walk_behind(m,course)
            from pool_person import heading
            yaw=heading(person.aim_in_play_space(course))
            height=person.white()[1][1]+.462-person.lift()[1]
            q.pose(f'head to 0 {height} 0 {yaw} -21 0 1495',delay=1.82)
            q.pose(f'hand l to grip -.4530 .5808 -.0094 {yaw} 38 -12 1000',
                   'hand r to grip .3537 .7873 -.0567 -1 -32.5 -10.84 1400',delay=2.2)
            require(not any(c['held'] for c in data()['items'][:4]),'Unexpected prop')
            still_hands(q,mark,data,'empty')
            require(match()['shots']==0,'Unexpected shot in control')
            return
        c=cue()
        require(c['valid'] and c.get('tip'),'Missing visible native cue')
        # The newer Prospector stores all four cues upright against the
        # east wall. Approach from the aisle. Only the older bench uses
        # an overhead approach. A cue off its support is not a fixture.
        rack=float(c['axis'][1])>.94
        grip_local=(-60.,0.,3.35) if rack else (-79.8799566,0.,4.3649885)
        pos=point()
        x,y,z=pos['point_world']
        marker('on support',pickup=[x,y,z],fit=pos['world_tracking_fit_error_m'],upright=rack)
        require(pos['world_tracking_fit_error_m']<.004,'Inaccurate world map')
        if rack:
            require(477<x<494 and -119<y<-81 and 3494<z<3512,'Off the upright rack',x,y,z)
            feet,bearing=(x-101.,y+10.,3457),90
        else:
            require(288<x<423 and -534<y<-442 and 3522<z<3529,'Outside known support',x,y,z)
            feet,bearing=(x-8,y-55,3457),0
            approach=np.array([0.,1.,0.])
            angles=(0,0,0)
        q.pose('grip r 0','grip l 0','trigger l 0','hand l to grip -.24 .57 -.18 -16 15 0 830',
               'hand r to grip .21 .69 -.25 0 11 0 891','head to 0 .97 0 0 -26 0 977',delay=1.18)
        q.go(f'player.SetPosEx {numbers(*feet)}',f'player.SetAngle Z {bearing}')
        time.sleep(1.53)
        if rack:
            # The simulation's tracking frame can remain aligned with the room
            # after the player turns. Face the real prop, then bend at the knees.
            for turn in range(8):
                where=np.asarray(point()['target_tracking'])
                delta=where-np.asarray(q.core()['nativeGripTracking'][1])+person.hand('r')[0]
                yaw=math.degrees(math.atan2(-delta[0],-delta[2]))
                if abs(yaw)<22:break
                mark(q,'turn to rack',yaw=yaw)
                q.pose('stick r '+('1' if yaw<0 else '-1')+' 0',delay=.161)
                q.pose('stick r 0 0',delay=.72)
            require(abs(yaw)<22,'Unable to turn toward rack',yaw)
            mark(q,'rack side',target=where.tolist(),local=delta.tolist(),yaw=yaw,
                 feet=q.expr(tuple("player.GetPos "+k for k in "XYZ")),bearing=q.expr("player.GetAngle Z"))
            q.pose(f"head to 0 1.09 0 {yaw} -18 0 1310",
                   'hand l to grip -.2 .65 -.35 0 35 0 850',delay=1.63)
            for correction in range(6):
                aim=rig['aim'](data(),q.state(),q.core(),index,'L',30,grip_local)
                mark(q,'glove alignment',passNumber=correction,angle=aim['axis_error_degrees'],
                     ypr=aim['target_ypr'],ref=aim['ref'])
                if aim['axis_error_degrees']<.3:break
                go('l',np.array(aim['keep_position']),aim['target_ypr'],576)
            q.pose('grip l 1',delay=.6)
            eq=data()
            g=eq['gloves'][0]
            mark(q,'grip target',ref=ref,glove=g,targets=[v['candidate'] for v in eq['items'][:4]])
            require(g.get('valid') and g.get('candidate')==ref,'Not pointing at selected cue',g.get('candidate'),ref)
            hand,angles=person.hand('l')
            go('l',hand-.183*unit(g['forward']),angles,158)
            deadline=time.monotonic()+5
            while time.monotonic()<deadline and cue()['held']!=1:time.sleep(.09)
            marker('left catch')
            require(cue()['held']==1,'Left grip did not catch the cue')
            for i in range(8):
                align=rig['align'](data(),q.state(),index,'L',(-1,0,0),24)
                mark(q,'horizontal',error=align['axis_error_degrees'],angles=align['target_ypr'])
                if align['axis_error_degrees']<2:break
                go('l',np.asarray(align['keep_position']),align['target_ypr'],674)
            else:raise RuntimeError('Transfer line was not level')
            # With the reference in the left gravity glove, reach to the
            # visible shaft with the physical right palm and take ownership.
            def catch_position():
                for _ in range(9):
                    c=cue()
                    require(c['ref']==ref and c['held'] in (1,3),'Lost left support',c['ref'],c['held'])
                    if c['valid'] and 'tip' in c:
                        return np.asarray(c['tip'])-.987*unit(c['axis'])
                    time.sleep(.08)
                raise RuntimeError('No fresh cue pose during handoff')
            q.pose('head to 0 1.09 0 0 -26 0 850',delay=1.25)
            for i in range(4):
                at=catch_position()
                hand,angles=person.hand('l')
                desired=np.array([.22,.89,-.38])
                reach=hand+at_most(desired-at,.26)
                reach=np.clip(reach,[-.51,.46,-.46],[-.04,.97,.085])
                mark(q,'offer',at=at.tolist(),hand=hand.tolist(),reach=reach.tolist())
                if np.linalg.norm(desired-at)<.06 or np.linalg.norm(reach-hand)<.02:break
                go('l',reach,angles,782)
            marker('held across')
            for height in (.144,.025):
                if height<.1:q.pose('grip r 1',delay=.088)
                for i in range(8):
                    if cue()['held']==3:break
                    goal=catch_position()+[0,height,0]
                    g=np.asarray(data()['nativeGrips'][1]['tracking'])
                    miss=goal-g
                    dist=float(np.linalg.norm(miss))
                    mark(q,'reach from above',height=height,gap=dist,target=goal.tolist(),palm=data()['palms'][1])
                    if dist<.013:break
                    go('r',person.hand('r')[0]+at_most(.86*miss,.145),(5,-32,6),561)
            time.sleep(.5)
            marker('shared grip')
            require(cue()['held']==3,'Hands did not meet on the selected cue')
            q.pose('grip l 0',delay=.59)
            marker('takeover')
            ensure()
            go('l',np.array([-.23,.62,-.185]),(-3,20,-6),1102)

        else:
            # Approach from the clear side and stop on native collision. Re-read
            # the grip and prop in tracking space after every correction.
            for raised in (.17,.075,.026):
                prev=None
                for i in range(8):
                    if cue()['held']==2:break
                    p=point()
                    world=np.asarray(p['point_world'])
                    require(np.linalg.norm(world-[x,y,z])<5,'Cue rolled off the rest')
                    t=np.asarray(p['target_tracking'])+approach*raised
                    core=q.core()
                    g=np.asarray(core['nativeGripTracking'][1])
                    delta=t-g
                    dist=float(np.linalg.norm(delta))
                    if dist<.018 or prev is not None and np.linalg.norm(prev-g)<.006:break
                    prev=g
                    step=person.hand('r')[0]+at_most(delta,.28)
                    mark(q,'approach',high=raised,passNumber=i,gap=dist,to=step.tolist(),target=t.tolist(),
                         palm=data()['palms'][1],grip=g.tolist(),status=[[v['held'],v.get('candidate')] for v in data()['items'][:4]])
                    go('r',step,angles,675 if i==0 else 423)
                eq=data()
                mark(q,'touch',distance=raised,grip=eq['nativeGrips'][1],palm=eq['palms'][1],
                     status=[[v['held'],v.get('candidate'),v.get('pull')] for v in eq['items'][:4]])
                if raised<.08 and raised>.04:q.pose('grip r 1',delay=.53)
        time.sleep(.7)
        marker('closed grip',glove=eq['gloves'][1],status=[[v['ref'],v['held'],v.get('candidate')] for v in data()['items'][:4]],
               native=data()['nativeGrips'][1])
        ensure()
        hand,ypr=person.hand('r')
        go('r',hand+[0,.115,.073],ypr,911)
        c=ensure()
        palm=np.asarray(data()['palms'][1])
        behind=float((np.asarray(c['tip'])-palm)@unit(c['axis']))
        lateral=float(np.linalg.norm(np.asarray(c['tip'])-palm-behind*unit(c['axis'])))
        marker('lifted',behind=behind,lateral=lateral,health=actor())
        require(.75<behind<1.45 and lateral<=.065,'Not holding rear of cue',behind,lateral)
        if action=='pickup':return
        shot=pool_table.choose_shots(m)[0]
        course=np.asarray(pool_table.direction(m['balls'][0][:2],shot.arrive))
        person.eyes_behind=min(1.12,behind+.045)
        person.side_on=4
        person.tip_gap=.135
        person.walk_behind(m,course)
        ensure()
        # Lower the eyes over the cue. The native collision stage may
        # stop the player at the rail, so measure the tip again.
        from pool_person import level,heading
        def target():
            line=unit(level(person.aim_in_play_space(course))-np.array([0.,.254,0.]))
            return person.white()[1]-line*.135,line
        # Raise the butt for the real rail. Look down the line without
        # extending either arm beyond the seated player's reach.
        yaw=heading(target()[1])
        height=person.white()[1][1]+.462-person.lift()[1]
        q.pose(f'head to 0 {height} 0 {yaw} -21 0 1495',delay=1.82)
        marker('looking along',angle=yaw,head=now().tolist(),target=target()[0].tolist())
        for i in range(10):
            aim=target()[1]
            change=rig['align'](data(),q.state(),index,'R',aim,23)
            error=change['axis_error_degrees']
            if error<.32:break
            adjust=change['target_ypr']
            go('r',person.hand('r')[0],adjust,654)
            ensure()
        tip,aim=target()
        marker('pointed',error=error,target=tip.tolist(),ray=aim.tolist())
        require(error<1,'Cue cannot point down the line',error)
        def align_tip():
            for i in range(10):
                correction=rig['place'](data(),q.state(),index,'R',target()[0],.205,.8)
                if correction['tip_error_m']<.007:return
                mark(q,'line up',gap=correction['tip_error_m'],next=correction['target_pos'],at=ensure()['tip'],axis=ensure()['axis'])
                go('r',np.asarray(correction['target_pos']),correction['keep_ypr'],534)
                ensure()
            raise RuntimeError(('Could not align loose tip',correction))
        align_tip()
        tip,aim=target()
        front=tip-aim*.37-person.lift()
        go('l',front,(yaw,38,-12),974)
        time.sleep(.57)
        marker('braced')
        saved=person.hand('r')[0]
        def check_aim(stage):
            c=ensure()
            ray=unit(c['axis'])
            delta=person.white()[1]-np.asarray(c['tip'])
            length=float(delta@ray)
            error=float(np.linalg.norm(delta-ray*length))
            front,rear=map(np.asarray,data()['palms'])
            along=float((front-rear)@ray)
            v=front-np.asarray(c['tip'])
            side=float(np.linalg.norm(v-ray*(v@ray)))
            marker(stage,gap=length,error=error,along=along,side=side)
            require(.102<length<.168 and error<.015 and along>.08 and side<.18,'Insufficient support or alignment')
        check_aim('prior to squeeze')
        if action=='align':return
        if action=='static':
            still_hands(q,mark,data,'cue')
            ensure()
            require(match()['shots']==0,'Unexpected shot in control')
            return
        a,b=samples()
        q.pose('trigger l .58',delay=.785)
        base,hits=samples()
        live=observe('trigger at rail')
        require(base>a and hits==b and match()['shots']==0,'No initial live bridge',a,base,live)
        if action=='strike':
            require(not match()['shots'],'Shot on squeeze')
            person.glide(446,r=saved-aim*.12)
            time.sleep(.26)
            marker('withdrawn')
            person.glide(335,r=saved+aim*.21)
            time.sleep(.56)
            p=ensure()
            q.pose('trigger l 0',delay=.51)
            marker('loose stroke',plane=float((tip+aim*.135-np.asarray(p['tip']))@aim),health=actor())
            observe('native loose impact')
            require(match()['shots']==1 and samples()[1]==hits+1,'Expected one native loose cue stroke')
            return
        if action=='pose':return
        held_pose=q.state()['handR']
        eq=data()
        mark(q,'held before interruption',grip=held_pose['pos'],orientation=held_pose['ypr'],
             native=eq['nativeGrips'][1]['tracking'],palm=eq['palms'][1],qpc=eq['handPoseQpc'])
        if action=='loss':
            try:
                q.pose('hand l gripvalid off',delay=.72)
                hand=q.state()['handL']
                require(hand['valid'] and not hand['gripValid'],'No grip-only interruption')
                mark(q,'lost bridge grip',valid=hand['valid'],grip=hand['gripValid'])
            finally:q.xr('hand l gripvalid on')
        else:
            try:
                q.xr('pace timeout 2100','pace step')
                clock=time.monotonic()
                held_frame=q.state()['frame']
                time.sleep(1.25)
                later=q.state()['frame']
            finally:q.xr('pace free','pace timeout 30000')
            mark(q,'held frames',seconds=round(time.monotonic()-clock,3),frames=later-held_frame)
            require(0<=later-held_frame<=2,'Failed to pause the simulation')
        # Log the XR pose, the native tracking point and the visible palm
        # separately. An arm still resolving after a long frame can move
        # while the player keeps exactly the same controller pose.
        samples_at_rest=[]
        def settling():
            eq=data()
            live=q.state()
            c=eq['items'][index]
            require(c['ref']==ref and c['held']==2,'Cue lost coming back',c['ref'],c['held'])
            if not c['valid']:
                mark(q,'no fresh publication',held=c['held'],ref=c['ref'],poseQpc=c['poseQpc'],
                     clock=eq['handPoseQpc'],seq=c['poseSequence'])
                return False
            ray=unit(c['axis'])
            delta=person.white()[1]-np.asarray(c['tip'])
            length=float(delta@ray)
            off=float(np.linalg.norm(delta-ray*length))
            palm=eq['palms'][1]
            native=eq['nativeGrips'][1]
            info=dict(frame=live['frame'],t=round(time.monotonic()-resume,3),qpc=eq['handPoseQpc'],
                      grip=live['handR']['pos'],orientation=live['handR']['ypr'],
                      native=native['tracking'],valid=native['valid'],palm=palm,
                      gap=round(length,5),off=round(off,5))
            samples_at_rest.append(info)
            return .102<length<.168 and off<.015 and native['valid']
        resume=time.monotonic()
        quiet=None
        for _ in range(32):
            if settling():
                if quiet is None:quiet=time.monotonic()
            else:quiet=None
            if quiet and time.monotonic()-quiet>=.36 and time.monotonic()-resume>=.64:break
            if time.monotonic()-resume>2.8:break
            time.sleep(.078)
        require(samples_at_rest,'No new cue poses after interruption')
        mark(q,'settling',n=len(samples_at_rest),elapsed=samples_at_rest[-1]['t'],
             maximum=max(s['off'] for s in samples_at_rest),history=samples_at_rest)
        observe('held after settling')
        require(quiet and time.monotonic()-quiet>=.36,'No stable recovery',samples_at_rest[-1])
        check_aim('restored before release')
        before=samples()
        stalled=observe('trigger still held')
        require(stalled.get('releaseNeeded')=='1' and stalled.get('usable')=='0',
                'Bridge armed without a new press',stalled)
        def swipe():
            person.glide(445,r=saved-aim*.126)
            time.sleep(.18)
            person.glide(320,r=saved+aim*.211)
            time.sleep(.46)
            return ensure()
        p=swipe()
        cross=float((person.white()[1]-np.asarray(p['tip']))@aim)
        marker('sweep without release',beyond=-cross,contacts=samples())
        observe('after held sweep')
        require(cross<-.02 and match()['shots']==0 and before==samples() and samples()[1]==hits,
                'Interrupted cue hit or did not reach ball',cross,before,samples())
        q.pose('trigger l 0',delay=.54)
        person.glide(731,r=saved)
        time.sleep(.44)
        check_aim('fresh stance')
        q.pose('trigger l .58',delay=.72)
        observe('fresh trigger')
        require(samples()[0]>before[0],'No rearm after release')
        swipe()
        time.sleep(1)
        q.pose('trigger l 0',delay=.5)
        marker('after fresh stroke',contacts=samples(),health=actor())
        observe('native loose impact')
        require(match()['shots']==1 and samples()[1]==hits+1,'Need one deliberate strike after release')
    finally:
        q.xr('trigger l 0','trigger r 0','hand l gripvalid on','pace free','pace timeout 30000')
        time.sleep(.45)
        if action!='survey':
            q.pose('grip r 0','grip l 0',delay=.95)
            released=cue()
            mark(q,'prop released',ref=released['ref'],held=released['held'])
            require(released['ref']==ref and released['held']==0,'Cue still attached after letting go')
        scenes['leave_open_game'](q)
        hp2=actor()
        active=q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"')
        q.neutral()
        mark(q,'left table',active=active,hp=hp2,initial=hp)
        require(not active and hp2==hp,'Health or table state changed')
