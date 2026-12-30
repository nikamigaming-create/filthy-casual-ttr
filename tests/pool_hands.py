'''Real XR poses against the equipped cue. Set up a fresh rack for each take.
Only the normal player and table paths may advance the match.'''
import csv
import math
import re
import time
import numpy as np
from pool_person import PoolPerson, CannotReach, unit
import pool_table

# Exact durations and amplitudes from independent stock contact signals.
# Pool always requests a whole number of milliseconds in feedback_layer.
STOCK={(39<<8|89,39999999),(59<<8|115,59999998)}


def pulse_history(state,side,start):
    end=state['handPulses'][side]
    history=[r for r in state['vibrations'][side] if r[0]>start]
    if end<start or [r[0] for r in history]!=list(range(start+1,end+1)):
        raise RuntimeError('Incomplete vibration history')
    return history


def run(q, scenes, mark, style='free', milliseconds='290', timing='normal', stance='standard'):
    if style not in ('free','trigger','stick','front','instant'):raise ValueError(style)
    if timing not in ('normal','pause','longpause','left-loss','right-loss','left-grip-loss','right-grip-loss','slip','blocked','quiet','fullfree','edge-left','edge-right'):
        raise ValueError(timing)
    if style=='free' and timing not in ('normal','fullfree','edge-left','edge-right'):raise ValueError(timing)
    if timing=='fullfree' and style!='free':raise ValueError(timing)
    ms=int(milliseconds)
    if not 90<=ms<=650:raise ValueError(ms)
    def health(where):
        value=q.expr("player.GetAV Health")
        mark(q,"health during "+where,hp=value,damage=q.expr("player.GetHitHealthDamage"),
             combat=q.expr("player.IsInCombat"),feet=q.expr(tuple("player.GetPos "+k for k in "XYZ")))
        return value
    health("setup")
    scenes['go_to_table'](q)
    initial_hp=health("arrival")
    scenes['GAMES']['private_practice']=(scenes['PRACTICE_REQUEST'],1,1)
    scenes['start_game'](q,'private_practice')
    get=lambda:scenes['match_state'](q)
    match=scenes['wait_for']('player break',lambda:get() if scenes['my_turn'](get()) else None,10)
    if match.get('shots')!=0:raise RuntimeError('No clean rack')
    racked_hp=health("rack")
    # Leave backswing space and place the bridge on the near rail.
    # Full games independently choose bridge sites for each shot.
    person=PoolPerson(q)
    # Change only where the player stands. Keep the full stroke, the game's
    # cue solver, hit tests and socket tolerance identical across takes.
    if stance not in ('standard','back','square','room','wide','near','long'):raise ValueError(stance)
    person.eyes_behind={'standard':.94,'back':1.04,'square':.99,'room':1.09,'wide':1.02,'near':.955,'long':1.08}[stance]
    person.side_on={'standard':20,'back':20,'square':4,'room':10,'wide':32,'near':4,'long':10}[stance]
    mark(q,'address',stance=stance,eyesBehind=person.eyes_behind,shoulderAngle=person.side_on)
    person.bridge_order={'near':(.485,.44,.395,.35),'long':(.695,.68,.655)}.get(stance,(.62,.50,.36,.24))
    person.above_white=.414
    person.tip_gap=.135  # same setup clearance as the physical match
    still=lambda: get().get('shots')==0
    last_sequence=0
    def snap(tag, **kwargs):
        nonlocal last_sequence
        end=time.perf_counter()+4.
        while True:
            cue=person.cue()
            if cue.pose=='paired' and cue.sequence>last_sequence:break
            if time.perf_counter()>end:raise RuntimeError(('No fresh paired cue',tag,cue.pose,cue.sequence,last_sequence))
            time.sleep(.03)
        last_sequence=cue.sequence
        mark(q,tag,tip=cue.tip.tolist(),axis=cue.axis.tolist(),rear=cue.rear.tolist(),front=cue.bridge.tolist(),
             phase=cue.phase,sequence=cue.sequence,pose=cue.pose,latched=cue.acquired,shots=get()['shots'],left=person.hand('l')[0].tolist(),right=person.hand('r')[0].tolist(),**kwargs)
        return cue
    def transverse(a,b):
        delta=b.tip-a.tip
        return round(1000*float(np.linalg.norm(delta-a.axis*(delta@a.axis))),3)
    def degrees(a,b):return round(math.degrees(math.acos(np.clip(a.axis@b.axis,-1,1))),3)
    from pool_watch import Watch
    poses=Watch(q.session)
    try:
        trace=q.session/'pool-contact.csv'
        contacts=lambda:[r for r in csv.DictReader(trace.read_text().splitlines()) if r.get('speed') and float(r['speed'])>0] if trace.exists() else []
        previous=len(contacts())
        def accepted():
            return re.findall(r'Native held cue stroke speed=([.0-9]+) m/s ref=\w+ ball=([.0-9]+) scale=([.0-9]+) mode=(\w+) transfer=([.0-9]+)',
                              scenes['MOD_LOG'].read_text(errors='replace'))
        old=accepted()
        person.draw_cue()
        shot=pool_table.choose_shots(match)[0]
        address_log=[]
        person.aim_log=address_log.append
        try:
            person.address(match,shot)
        finally:
            mark(q,'aim corrections',observations=address_log[-36:])
        ready_hp=health("address")
        if timing=='fullfree':q.pose('trigger l .99',delay=.63)
        first=snap('bridge',style=style)
        right,_=person.hand('r')
        side=unit(np.array([-first.axis[2],0,first.axis[0]]))
        planted=[person.hand(hand)[0] for hand in 'lr']
        def verify_plant(cue):
            delta=max(float(1000*np.linalg.norm(person.hand(h)[0]-pos)) for h,pos in zip('lr',planted))
            angle=degrees(first,cue)
            tip=transverse(first,cue)
            mark(q,'replanted',handDeltaMm=round(delta,3),angle=angle,tipMm=tip)
            if delta>2 or angle>.1 or tip>2:raise RuntimeError(('Replant shifted line',delta,angle,tip))
        pivot=right+.038*side
        person.move_hands(530,r=pivot)
        moved=snap('pivot')
        angle=degrees(first,moved)
        bridge_shift=round(1000*np.linalg.norm(moved.bridge-first.bridge),2)
        person.move_hands(510,r=right)
        back=snap('back',pivotAngle=angle,frontDriftMm=bridge_shift)
        # Moving the back hand sideways must steer the tip to the opposite
        # side of the bridge. A momentary return to the carry pose can also
        # register an angle, but leaves the shaft well away from the hand.
        side_angle=round(math.degrees(math.asin(float(np.clip(moved.axis@side,-1,1)))),3)
        return_error=round(float(np.linalg.norm(back.tip-first.tip))*1000,3)
        mark(q,'steering',turn=angle,sideAngle=side_angle,frontDriftMm=bridge_shift,returnMm=return_error)
        if not (first.phase==moved.phase==back.phase==1 and 1<angle<6 and side_angle<-.8 and
                degrees(back,first)<1.6 and bridge_shift<20 and return_error<20 and still()):
            raise RuntimeError(('Could not steer around stationary bridge',angle,side_angle,return_error,bridge_shift))
        if timing in ('edge-left','edge-right'):
            # Move the whole cue to the side, never the ball or the contact.
            delta=side*(.022 if timing=='edge-right' else -.022)
            person.move_hands(635,r=right+delta,l=planted[0]+delta)
            shifted=snap('aim offset')
            right,_=person.hand('r')
            pivot=right+.038*side
            if shifted.phase!=1 or transverse(shifted,first)<17 or not still():
                raise RuntimeError('No glancing address')
        if timing=='blocked':
            # Press the line below centre. There is a narrow band where a
            # sphere alone would allow a hit but the felt stops the cue first.
            def guide():
                time.sleep(.52)
                return q.state('pool-planner.json') or {}
            if not guide().get('visible'):raise RuntimeError('Guide missing on a clear shot')
            blocked=False
            for mm in range(10,106,5):
                person.move_hands(245,r=right+[0,mm/1000.,0])
                p=guide()
                mark(q,'angle check',height=mm,visible=p.get('visible'),reason=p.get('reason'))
                if not still() or person.cue().phase!=1:raise RuntimeError('Moving rear hand lost bridge or fired')
                if p.get('reason')=='rail or cloth':
                    if p.get('visible'):raise RuntimeError('Blocked shot still promises a hit')
                    time.sleep(1)
                    snap('blocked by table',height=mm)
                    blocked=True
                    break
            person.move_hands(640,r=right)
            clear=guide()
            if not blocked or not clear.get('visible') or not still():
                raise RuntimeError(('Could not block then recover',blocked,clear.get('reason')))
            back=snap('clear of table')
        if style!='free':
            def lock():
                start=q.state()['handPulses'][0]
                if style=='instant':
                    # Release fully and plant directly into lock in one squeeze.
                    q.pose('trigger l 0',delay=.55)
                    if snap('unplanted').phase!=0 or not still():raise RuntimeError('Cannot release bridge')
                    q.xr('trigger l .98')
                elif style=='front':
                    # Unlock with B while still at full pressure. Holding it
                    # must not relock until we back off and squeeze again.
                    q.pose('trigger l .52',delay=.28)
                    if snap('light pull').phase!=1 or not still():raise RuntimeError('Cannot steer on a light pull')
                    q.xr('trigger l .98')
                elif style=='trigger':
                    q.xr('trigger r .6')
                    time.sleep(.35)
                    q.xr('trigger r 0')
                else:q.xr('click r press 210')
                time.sleep(.65)
                state=q.state()
                recent=pulse_history(state,0,start)
                pool=[(code,ns) for _,code,_,ns in recent if (code,ns) not in STOCK]
                signal,ns=pool[0] if pool else (0,0)
                mark(q,'lock feedback',count=len(pool),ms=signal>>8,strength=signal&255,ns=ns,
                     other=len(recent)-len(pool),codes=[r[1] for r in recent],
                     durations=[r[3] for r in recent])
                expected=[] if timing=='quiet' else [(17<<8|43,17000000)]
                if pool!=expected:
                    raise RuntimeError(('Wrong lock feedback',pool,expected))
            lock()
            locked=snap('locked')
            if style=='instant':verify_plant(locked)
            if locked.phase!=2:raise RuntimeError('No explicit lock')
            if timing=='pause':
                # A late frame is not a controller disconnect. Hold the same
                # physical bridge motionless, then require a new paired pose.
                waits=lambda:q.state('pool-weapon.json').get('heldLateFrames',0)
                initial=waits()
                start=time.perf_counter()
                try:
                    q.xr('pace timeout 650','pace step')
                    time.sleep(.395)
                finally:
                    # The active waiter must resume without a step credit.
                    # The short timeout above also bounds older runtime builds.
                    q.xr('pace free','pace timeout 30000')
                elapsed=time.perf_counter()-start
                time.sleep(.36)
                again=snap('after frame pause',elapsed=round(elapsed,3),heldFrames=waits()-initial)
                if again.phase!=2 or not still() or transverse(locked,again)>2 or degrees(locked,again)>.10:
                    raise RuntimeError(('Lock changed over pause',again.phase,transverse(locked,again)))
                if waits()<=initial:raise RuntimeError('No late contact observed. The pause test is inconclusive.')
            person.move_hands(525,r=pivot)
            test=snap('hold lock')
            drift=degrees(test,locked)
            person.move_hands(525,r=right)
            if test.phase!=2 or drift>.7 or not still():raise RuntimeError(('Lock drift',drift))
            held=transverse(locked,test)
            returned=snap('lock check',driftDegrees=drift,tipDriftMm=held)
            if returned.phase!=2:raise RuntimeError('Lost lock before B')
            if held>2:raise RuntimeError(('Side motion translated a locked line',held))
            q.xr('btn b press 153')
            time.sleep(.66)
            unlocked=snap('unlocked')
            if style in ('front','instant'):
                q.pose('trigger l .81',delay=.30)
                q.pose('trigger l .96',delay=.30)
                if snap('pressure wobble').phase!=1 or not still():raise RuntimeError('High-trigger noise relocked the line')
            if unlocked.phase!=1 or not unlocked.acquired or not still():raise RuntimeError('Back did not unlock into aim')
            lock()
            if snap('relocked').phase!=2 or not still():raise RuntimeError('Cannot lock again')
            if style=='instant':verify_plant(person.cue())
        line=person.cue()
        if not line.qpc:raise RuntimeError('Missing paired timestamp')
        offset=person.white()[1]-line.tip
        gap=float(offset@line.axis)
        miss=float(np.linalg.norm(offset-line.axis*gap))
        if timing=='slip':
            # Release the lock when the rear hand leaves the shaft. A swipe
            # through the former contact plane must not become a free shot.
            away=right+.19*side
            person.glide(515,r=away)
            time.sleep(.35)
            displaced=snap('rear hand separated')
            distance=float((person.hand('r')[0]-right)@side)
            mark(q,'off line',lateralMm=round(1000*distance,2),phase=displaced.phase)
            if distance<.15 or displaced.phase!=0:raise RuntimeError('Detached cue still locked')
            person.glide(430,r=away+line.axis*(gap+.07))
            time.sleep(.45)
            person.glide(600,r=right)
            time.sleep(.6)
            if snap('returned after slip').phase!=0 or not still() or len(contacts())!=previous:
                raise RuntimeError('Off-axis swipe fired or restored the bridge')
        if timing.endswith('-loss'):
            side=timing[0]
            hand='hand'+side.upper()
            partial='-grip-' in timing
            channel='gripvalid' if partial else 'valid'
            try:
                q.xr('hand '+side+' '+channel+' off')
                time.sleep(.65)
                missing=q.state()[hand]
                if missing['valid']!=partial or missing['gripValid']:raise RuntimeError('Unexpected invalid controller sample')
                lost=q.state('pool-weapon.json')
                mark(q,'tracking lost',hand=side,aimValid=missing["valid"],gripValid=missing["gripValid"],phase=lost.get('stancePhase'),pose=lost.get('poseState'))
                if lost.get('stancePhase')!=0:raise RuntimeError('Lock survived actual tracking loss')
                if side=='l':
                    # A real forward sweep of the valid rear hand while the
                    # bridge is gone must never deliver a delayed shot.
                    person.glide(370,r=right+line.axis*(gap+.075))
                    time.sleep(.34)
                    person.glide(510,r=right)
                if not still():raise RuntimeError('Shot with missing tracking')
            finally:
                q.xr('hand '+side+' '+channel+' on')
            time.sleep(.72)
            fresh=snap('tracked again')
            if fresh.phase!=0 or not still() or len(contacts())!=previous:
                raise RuntimeError('Resuming tracking revived the stance or fired')
        if timing=='longpause':
            start=time.perf_counter()
            try:
                q.xr('pace timeout 2100','pace step')
                time.sleep(1.25)
            finally:
                q.xr('pace free','pace timeout 30000')
            elapsed=time.perf_counter()-start
            time.sleep(.56)
            expired=snap('expired lock',elapsed=round(elapsed,3))
            if elapsed<1.05 or expired.phase!=0 or not still() or len(contacts())!=previous:
                raise RuntimeError('Expired bridge restored a lock or fired')
        if timing.endswith('-loss') or timing=='longpause':
            # Keep the old trigger pressed while sweeping the working hand
            # through the former ball plane. Only a new grip can arm a shot.
            person.glide(390,r=right+line.axis*(gap+.075))
            time.sleep(.18)
            swipe=snap('sweep before release')
            person.glide(518,r=right)
            time.sleep(.22)
            if swipe.phase!=0 or snap('back before release').phase!=0 or not still() or len(contacts())!=previous:
                raise RuntimeError('Old squeeze delivered a stroke')
        if timing.endswith('-loss') or timing in ('slip','longpause'):
            q.xr('trigger l 0')
            time.sleep(.7)
            if snap('release after interruption').phase!=0:raise RuntimeError('Reacquired bridge stuck after release')
            person.squeeze_bridge()
            if snap('new bridge').phase!=1 or not still():raise RuntimeError('Cannot reacquire the cue')
            lock()
            line=snap('new lock')
            if line.phase!=2 or not still():raise RuntimeError('Cannot relock after interruption')
            verify_plant(line)
            right,_=person.hand('r')
            offset=person.white()[1]-line.tip
            gap=float(offset@line.axis)
            miss=float(np.linalg.norm(offset-line.axis*gap))
        if style!='free' and timing in ('normal','blocked'):
            from shot_sight import frame
            def note(event,seat,measurement,visible):
                mark(q,event,clear=bool(visible),**measurement)
            clear=frame(person,1,note)
            if (clear.phase!=2 or not still() or degrees(line,clear)>.1 or
                    transverse(line,clear)>2 or not person.guide().get('visible')):
                raise RuntimeError('Head movement changed the planted line')
            line=clear
            offset=person.white()[1]-line.tip
            gap=float(offset@line.axis)
            miss=float(np.linalg.norm(offset-line.axis*gap))
        for dx in (-.055,.008,-.082,.004):
            person.glide(405,r=right+line.axis*dx)
        person.move_hands(520,r=right-line.axis*.113)
        drawn=snap('withdrawn',gap=gap,miss=miss)
        if not still():raise RuntimeError('Practice stroke fired early')
        if drawn.phase!=line.phase:raise RuntimeError('Stance dropped during withdrawal')
        if style!='free':
            error=transverse(line,drawn)
            distance=round(1000*float((line.tip-drawn.tip)@line.axis),2)
            mark(q,'backstroke',tipDriftMm=error,drawMm=distance,slope=degrees(line,drawn))
            if distance<56 or error>2 or degrees(line,drawn)>.10:
                raise RuntimeError(('Backswing shifted or shortened',distance,error,degrees(line,drawn)))
        if gap<.035 or gap>.24 or miss>.05:raise CannotReach(('Off ball',gap,miss))
        count_before=q.state()['handPulses'][1]
        person.glide(ms,r=right+line.axis*(gap+.070))
        for _ in range(50):
            if not still():break
            time.sleep(.045)
        # The game publishes the strike before its next movement tick. Poll until
        # the first measurable displacement, with a strict time limit. A shot
        # count or a nonzero velocity on its own is insufficient.
        after=get()
        deadline=time.monotonic()+.50
        while (after.get('moving') and after.get('shots')==1 and
               math.dist(after['balls'][0][:2],match['balls'][0][:2])<.2 and time.monotonic()<deadline):
            time.sleep(.008)
            after=get()
        hits=contacts()[previous:]
        mark(q,'stroke',duration=ms,shots=after.get('shots'),moving=after.get('moving'),white=after['balls'][0][:4],
             traceHits=len(hits),speedMps=float(hits[0]['speed']) if hits else None)
        if len(hits)!=1:raise RuntimeError(('Expected one contact',len(hits)))
        log=accepted()
        if log[:-1]!=old or len(log)!=len(old)+1:raise RuntimeError(('Expected one accepted stroke',log[len(old):]))
        speed,launch,scale,mode,transfer=log[-1]
        if mode!=('free' if style=='free' else 'locked') or abs(float(speed)-float(hits[0]['speed']))>.001:
            raise RuntimeError(('Unexpected accepted input',log[-1]))
        def vec(row,key):return np.array([float(row[key+a]) for a in 'XYZ'])
        hit=hits[0]
        axis=unit(vec(hit,'axis'))
        toward=vec(hit,'ball')-vec(hit,'tip')
        off=toward-axis*(toward@axis)
        radius=float(np.linalg.norm(off))
        side=float(off@unit(np.array([axis[1],-axis[0],0.])))
        arm=side*max(0.,1.-.49*float(hit['cueScale'])/max(1e-9,radius))
        if abs(float(hit['tableScale'])-float(scale))>.00051:raise RuntimeError('Table scale changed')
        relative=min(1.,abs(arm)/((12/4.5)*float(hit['tableScale'])))
        power=(1+.1406/.54)*math.hypot(*axis[:2])/(1+.1406/.54+2.5*relative**2)
        expected=min(1600.,float(hit['speed'])*power*(315./float(hit['tableScale']))*2/(1+.1406/.54))
        mark(q,'strike transfer',sideMm=round(side*1000/70,3),offsetMm=round(radius*1000/70,3),
             factor=float(transfer),expected=round(expected,3),launch=float(launch))
        if timing.startswith('edge-') and (abs(side)<1.05 or power>.92):raise RuntimeError('Missed glancing test')
        if abs(float(launch)-expected)>.51 or abs(float(transfer)-power)>.0008:
            raise RuntimeError(('Transfer changed',expected,launch,power,transfer))
        # Both the target and the observed ball are in native match axes.
        # Conversion to the rendered table would reverse just one Y axis.
        heading=unit(np.array(shot.arrive)-np.array(match['balls'][0][:2]))
        moved=np.array(after['balls'][0][:2])-np.array(match['balls'][0][:2])
        along=float(moved@heading)
        lateral=float(np.linalg.norm(moved-along*np.array(heading)))
        mark(q,'accepted',mode=mode,launch=float(launch),scale=float(scale),forward=round(along,2),side=round(lateral,2))
        if not after.get('moving') or along<.2 or lateral>max(1.,.075*along):
            raise RuntimeError(('No white travel along the shot',after.get('moving'),along,lateral))
        # Wait out the entire 90 ms request lifetime, including in the quiet
        # test. A host pulse can overwrite lastVibration in the same frame.
        time.sleep(.27)
        state=q.state()
        recent=pulse_history(state,1,count_before)
        rate=min(1.,float(hits[0]['speed'])/3.5)
        pulses=[]
        for index,code,stamp,duration in recent:
            dt=round(1000*(stamp-int(hits[0]['qpc']))/int(hits[0]['hz']),2)
            # Distinct stock signals seen independently of contact. They
            # cannot be sent by the whole-millisecond cue layer. Neither
            # signal is accepted as evidence for the player's impact tap.
            if (code,duration) in STOCK:
                mark(q,'other vibration',ms=code>>8,strength=code&255,ns=duration,contactDelayMs=dt)
            else:
                pulses.append((code,duration,dt))
        signal,ns,dt=pulses[0] if pulses else (0,0,0)
        count=len(pulses)
        mark(q,'impact feedback',count=count,ns=ns,ms=signal>>8,strength=signal&255,
             other=len(recent)-count,contactDelayMs=dt)
        if timing=='quiet':
            if count:raise RuntimeError('Impact feedback heard while disabled')
        elif (count!=1 or signal>>8!=10+int(10*rate) or abs((signal&255)-(32+int(88*rate)))>1
                or ns!=(signal>>8)*1000000 or dt<0 or dt>150):
            raise RuntimeError(('Missing, incorrect or repeated impact pulse',pulses,rate,recent))
        start_qpc=first.qpc if style=='free' else line.qpc
        samples=[r for r in csv.DictReader(trace.read_text().splitlines()) if
                 r.get('qpc') and start_qpc<=int(r['qpc'])<=int(hits[0]['qpc'])]
        if len(samples)<12:raise RuntimeError(('Short stroke trace',len(samples)))
        phase=1 if style=='free' else 2
        if any(int(r['phase'])!=phase for r in samples):raise RuntimeError('Changed phase during stroke')
        delivery=[s for s in samples if int(s['qpc'])>=drawn.qpc]
        hz=int(hits[0]['hz'])
        if hz<=0 or any(int(s['hz'])!=hz for s in samples):raise RuntimeError('Inconsistent clock')
        gaps=[(int(b['qpc'])-int(a['qpc']))/hz for a,b in zip(samples,samples[1:])]
        if len(delivery)<2 or min(gaps)<=0 or max(gaps)>.10 or (int(delivery[0]['qpc'])-drawn.qpc)/hz>.10:
            raise RuntimeError(('Broken stroke trace',len(delivery),min(gaps),max(gaps)))
        def socket_gap(sample,where):
            # Native wrist sockets are measured before moving the cue mesh.
            axis=unit(vec(sample,'axis'))
            gap=vec(sample,'tip')-vec(sample,where)
            return 1000*float(np.linalg.norm(gap-axis*np.clip(axis@gap,0.,102.83071332*float(sample['cueScale']))))/70
        rear_gap=max(socket_gap(s,'solvedRear') for s in samples)
        bridge_gap=max(socket_gap(s,'solvedBridge') for s in samples)
        mark(q,'shaft contact',maxRearMm=round(rear_gap,2),maxBridgeMm=round(bridge_gap,2),phase=phase,
             maxFrameMs=round(1000*max(gaps),2),delivery=len(delivery))
        if max(rear_gap,bridge_gap)>60:raise RuntimeError(('Wrist separated from shaft',rear_gap,bridge_gap))
        if style=='free':
            # Also catch displacement from the physical controller grip.
            offsets=[np.linalg.norm(vec(s,'tip')/70-vec(s,'axis')*line.length-vec(s,'drive')) for s in samples]
            worst=round(1000*max(offsets),3)
            mark(q,'free contact',poses=len(samples),gripErrorMm=worst)
            if worst>3:raise RuntimeError(('Grip and visible cue separated',worst))
        else:
            # Hold the world-space ray at the start of the practice strokes.
            # Include every actual cue pose sampled for contact up to impact.
            origin=vec(samples[0],'tip')
            ray=unit(vec(samples[0],'axis'))
            diff=np.stack([vec(s,'tip')-origin for s in samples])
            lateral=np.linalg.norm(np.cross(diff,ray),axis=1)
            error=round(1000*float(lateral.max())/70,3)
            drift=round(max(math.degrees(math.acos(np.clip(unit(vec(s,'axis'))@ray,-1,1))) for s in samples),4)
            mark(q,'through contact',poses=len(samples),tipDriftMm=error,angleDrift=drift,
                 contactFrameMs=round(float(hits[0]['dt'])*1000,2))
            if error>2 or drift>.1:raise RuntimeError(('Locked stroke left the line',error,drift))
        if after.get('shots')!=1:raise RuntimeError('Expected one stroke')
        time.sleep(1.5)
        if get()['shots']!=1 or len(contacts())!=previous+1:raise RuntimeError('Duplicate stroke')
        q.xr('trigger l 0')
        releaseFrame=q.state()['frame']
        began=time.perf_counter()
        while time.perf_counter()-began<3 and person.cue().phase!=0:
            time.sleep(.025)
        final=snap('released',elapsed=round(time.perf_counter()-began,3),frames=q.state()['frame']-releaseFrame)
        if final.phase!=0:raise RuntimeError('Bridge release stuck')
        released_hp=health("release")
        time.sleep(2)
    finally:
        q.xr('trigger l 0','trigger r 0')
        try:mark(q,'cue observation',**poses.finish())
        except Exception as ex:mark(q,'observer unavailable',reason=type(ex).__name__)
        scenes['leave_open_game'](q)
        if getattr(person,'shoulder',False):
            q.xr('head to 0 1.14 0 0 -10 0 680','hand r to grip .2 .95 .15 0 0 0 680')
            time.sleep(.9)
            q.xr('grip r 0')
            time.sleep(.6)
        q.neutral()
        active=q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"')
        final_hp=health("exit")
        mark(q,'left table',active=active,hp=final_hp,initial=initial_hp)
        if active:raise RuntimeError('Practice table is still active')
    if min(racked_hp,ready_hp,released_hp,final_hp)<initial_hp:raise RuntimeError('Health lost during practice')
