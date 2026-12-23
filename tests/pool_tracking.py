"""Drive the tracked hands to a measured cue address, then stroke by XR movement."""
import math
import sys
import time
from pathlib import Path

root=Path(__file__).resolve().parents[1]

class RetryAddress(Exception):pass

def prepare_stroke(match, state, core, xr, ttr, practice, marathon, rally, attempt, print=print, paired=False, easy_release=False, aim_pack=False):
    import numpy as np
    def geometry():
        eq=state('pool-equipment.json')
        points={int(i['ref'])&0xffffff:i for i in eq['items'] if i['valid']}
        live=[(points[0x920+j],b) for j,b in enumerate(match['balls']) if b[4] and 0x920+j in points]
        xy=np.array([[b[0]/4.5-109.777778,55.111111-b[1]/4.5,1] for _,b in live])
        world=np.array([i['world'] for i,_ in live])
        track=np.array([i['tracking'] for i,_ in live])
        basis=np.array(eq['tableWorld'])
        tracking=np.array(eq['tableTracking'])
        residual=np.linalg.norm(xy@basis-world,axis=1).max()
        error=np.linalg.norm(xy@tracking-track,axis=1).max()
        if not (residual<=.84 and error<=.012 and
                np.allclose(basis[:2]@basis[:2].T,np.eye(2),atol=.02) and
                np.allclose(tracking[:2]@tracking[:2].T*4900,np.eye(2),atol=.02)):
            raise RuntimeError(('Rendered balls disagree with the rack',residual,error))
        return points[0x920],basis,tracking
    white,table,_=geometry()
    ball=white['world']
    local=(np.array(ball)-table[2])@table[:2].T
    rails=[(half+sign*local[i],sign*table[i],i,sign)
           for i,half in enumerate((115,62)) for sign in (-1,1)]
    distance,world_axis,dim,sign=min(rails,key=lambda r:abs(r[0]-48) if r[0]<=70 else r[0])
    direction=np.eye(2)[dim]*sign
    if not practice:
        # Aim the simulated player's hands at the lowest ball only
        # when the approach fits between the player and the rail.
        target=match['balls'][int(match['lowest'])]
        delta=(np.array(target[:2])-match['balls'][0][:2])*[1,-1]
        if target[4] and np.linalg.norm(delta)>24:
            course=delta/np.linalg.norm(delta)
            reachRail=min((half+np.sign(course[j])*local[j])/abs(course[j])
                          for j,half in enumerate((115,62)) if abs(course[j])>1e-5)
            if not 18<reachRail<80 and marathon:
                # Aim for the mirror of the lowest ball across a
                # cushion when a straight shot is beyond reach.
                for side,rail in ((1,12),(1,488),(0,12),(0,988)):
                    mirror=np.array(target[:2],dtype=float)
                    mirror[side]=2*rail-mirror[side]
                    line=(mirror-match['balls'][0][:2])*[1,-1]
                    if np.linalg.norm(line)<24:continue
                    candidate=line/np.linalg.norm(line)
                    reach=min((half+np.sign(candidate[j])*local[j])/abs(candidate[j])
                              for j,half in enumerate((115,62)) if abs(candidate[j])>1e-5)
                    if 18<reach<80:
                        course,reachRail=candidate,reach
                        break
            if 18<reachRail<80:
                distance=reachRail
                direction=course
                world_axis=direction@table[:2]
    if attempt:
        # Prefer a reachable rail even when it means changing the stance
        # at that rail. Stepping back to a far cushion cannot fix arm reach.
        options=sorted((r for r in rails if r[0]<=70),key=lambda r:abs(r[0]-46))
        distance,world_axis,dim,sign=options[(attempt-1)%len(options)]
        direction=np.eye(2)[dim]*sign
    if aim_pack:
        # Keep the reachable rail, but turn the few degrees that put the white into the pack.
        target=match['balls'][int(match.get('lowest') or 1)]
        delta=(np.array(target[:2])-match['balls'][0][:2])*[1,-1]
        course=delta/np.linalg.norm(delta)
        if course@direction>.96:
            direction=course
            world_axis=direction@table[:2]
        print('Pack',target[:2],course.tolist(),float(course@direction))
    axis=world_axis.tolist()
    sys.path.insert(0,str(root/'pool-vr'))
    import stroke_path as sunny
    # Stand to the left of the shot line like the right-handed NPC.
    stance=np.array([axis[1],-axis[0]])*(11 if paired or attempt<2 else 17)
    # Use the same reachable address as a paired table. A distant
    # approach can leave the bridge behind the rail at full extension.
    lean=.66
    start_lean=lean if paired else .44
    clearance=.34 if paired else .26
    print('Measured table',table.tolist(),'approach',ball,distance,axis,lean)
    eye=white['tracking'][1]+clearance
    xr('input clear',f'head to 0 {eye} {-start_lean} 0 -25 0 1000',f'hand r to grip .08 {eye-.12} -.29 0 0 0 1000',f'hand l to grip -.20 {eye-.2} -.69 0 0 0 1000')
    time.sleep(1.3)
    for i,coord in enumerate('XY'):ttr(f'player.SetPos {coord} {ball[i]-axis[i]*max(68,distance+10)-stance[i]:.4f}')
    ttr(f'player.SetPos Z {ball[2]-56.57:.4f}')
    ttr('player.SetAngle Z '+str(math.degrees(math.atan2(axis[0],axis[1]))%360))
    ttr('CloseAllMenus')
    time.sleep(2)
    for _ in range(12):
        h=core().get('nativeHeadTracking') or state()['head']['pos']
        x,y,z=[a-b for a,b in zip(state('pool-equipment.json')['items'][8]['tracking'],h)]
        yaw=math.degrees(math.atan2(-x,-z))
        pitch=math.degrees(math.atan2(y,math.hypot(x,z)))
        print('Bearing',yaw,pitch,h)
        if abs(yaw)<18:break
        xr(f'stick r {-1 if yaw>0 else 1} 0')
        time.sleep(.18)
        xr('stick r 0 0')
        time.sleep(.5)
    else:raise RuntimeError('Body orientation')
    white,_,tracking=geometry()
    if abs(white['tracking'][1]-eye+clearance)>.20:raise RuntimeError('Player displaced vertically')
    eye=white['tracking'][1]+clearance
    print('Before lean',white['tracking'],h)
    xr(f'head to 0 {eye} {-lean} {yaw} -23 0 800')
    time.sleep(1)
    def reach(side,pos,angles,ms):
        xr(f'hand {side} to grip '+' '.join(map(str,[*pos,*angles,ms])))
        time.sleep(ms/1000+.25)
    white,_,tracking=geometry()
    v=direction@tracking[:2]
    v[1]=-sunny.CUE_SLOPE*np.linalg.norm(v)
    v/=np.linalg.norm(v)
    # Wait for the current hand-held cue leaf after native equipment changes.
    for sample in range(40):
        cue=state('pool-weapon.json')
        length=np.linalg.norm(np.subtract(cue['tip'],cue['rearSocket']))
        if .85<length<1.55 and cue.get('leaf'):break
        time.sleep(.1)
    if not .85<length<1.55:raise RuntimeError(('Invalid shaft',length))
    rear=np.array(white['tracking'])-(.12+length)*v
    # Start with the NPC's placement. Slide the bridge back along the
    # shaft for a longer reach, keeping room for the full stroke.
    # The guest's rail and the host's rail can be equally far from the ball.
    # Keep both bridges reachable without changing the contact or arm gates.
    depth=np.dot(np.subtract(white['tracking'],state()['head']['pos']),v)
    pull=max(28.8/70,min(length-.54,depth-.46))
    bridge=np.array(white['tracking'])-pull*v
    print('Measured sockets',rear,bridge,'cue',length,'white',white['tracking'],'head',state()['head']['pos'])
    for step in range(24):
        pose=state('pool-weapon.json')
        frame=state()
        # A real bridge can stop short when the forearm meets the
        # cushion. Pivot the rear hand about the settled bridge.
        if step>=7 and pose['stancePhase']==1:
            bridge=np.array(pose['bridgeSocket'])
            v=np.array(white['tracking'])-bridge
            v/=np.linalg.norm(v)
            rear=np.array(white['tracking'])-(length+.12)*v
        moves=[]
        for hand,key,socket,goal in [('r','handR','rearSocket',rear),('l','handL','bridgeSocket',bridge)]:
            delta=goal-np.array(pose[socket])
            pos=np.array(frame[key]['pos'])+.75*delta
            head=np.array(frame['head']['pos'])
            arm=pos-head
            pos=head+arm*min(1.,.85/max(.001,np.linalg.norm(arm)))
            # XR device origins sit below the rendered palms. Check the
            # actual grip sockets against the cloth, not device origins.
            if goal[1]<white['tracking'][1]:raise RuntimeError(('Below cloth',goal))
            moves.append(f'hand {hand} to grip '+' '.join(map(str,[*pos,*frame[key]['ypr'],400])))
        xr(*moves)
        time.sleep(.72)
        if step in (1,5) and not state('pool-weapon.json')['stancePhase']:
            xr('trigger l .85')
            time.sleep(.85)
        cue=state('pool-weapon.json')
        err=np.linalg.norm(np.array(cue['tip'])-(white['tracking']-.12*v))
        print('Address gap',round(err,4),cue['stancePhase'],cue['tip'],cue['rearSocket'],cue['bridgeSocket'])
        clear=min(cue['rearSocket'][1],cue['bridgeSocket'][1],cue['tip'][1])>=white['tracking'][1]-.02
        if step>=8 and clear and err<.014 and cue['stancePhase']==1:
            if easy_release:
                # In Easy Shot, the same trigger edge fires instead of locking.
                # Confirm the addressed white is still stationary before release.
                def release():
                    time.sleep(.48)
                    addressed=state('pool-weapon.json')
                    guide=state('pool-planner.json')
                    if addressed['stancePhase']!=1 or not guide.get('visible') or not guide.get('shown'):
                        raise RuntimeError(('No visible aim before release',guide))
                    def check_turn():
                        m=state('pool-match-state.json')
                        if m['shots']!=match['shots'] or m['moving'] or m['turn']:
                            raise RuntimeError('Turn advanced before trigger release')
                    check_turn()
                    print('Locked',addressed['tip'],guide)
                    xr('trigger r .77')
                    time.sleep(.63)
                    check_turn()
                    xr('trigger r 0')
                    for _ in range(36):
                        m=state('pool-match-state.json')
                        if m['shots']>match['shots']:break
                        time.sleep(.05)
                    print('Stroke',m['shots'],m['moving'])
                return release
            xr('trigger r .8')
            time.sleep(.3)
            xr('trigger r 0')
            time.sleep(.4)
            break
    else:
        if (marathon or rally) and attempt<3:
            xr('trigger l 0','trigger r 0','input clear')
            time.sleep(.6)
            raise RetryAddress()
        raise RuntimeError('Measured address unavailable')
    print('Address',state('pool-planner.json'),str(state('pool-weapon.json'))[:350])
    if (marathon or rally) and attempt<3:
        pair=state('pool-equipment.json')['arms']
        separation=np.linalg.norm(np.subtract(*[a['hand']['tracking'] for a in pair]))
        if not all(a['valid'] for a in pair) or separation<.49 or state('pool-weapon.json')['stancePhase']!=2:
            print('Reposition before stroke',separation)
            xr('trigger l 0','trigger r 0','input clear')
            time.sleep(.7)
            raise RetryAddress()
    def stroke():
        time.sleep(2)
        hand=state()['handR']
        cue=state('pool-weapon.json')
        print('Locked',cue['bridgeLatched'],state('pool-planner.json'))
        guide=state('pool-planner.json')
        if cue['stancePhase']!=2 or not cue['bridgeLatched']:raise RuntimeError('No locked bridge')
        if not guide.get('visible') or not guide.get('shown'):raise RuntimeError('Missing trajectory')
        if state('pool-match-state.json').get('shots')!=match['shots']:raise RuntimeError('Premature shot')
        def check_arms(advance=0):
            pair=state('pool-equipment.json')['arms']
            if not all(arm['valid'] for arm in pair):raise RuntimeError('No arm pose')
            l,r=[np.array([arm[j]['tracking'] for j in ('upperArm','forearm','hand')]) for arm in pair]
            # Compare all points on the two rendered forearms.
            u=np.linspace(0,1,32)[:,None]
            a=l[1]+u*(l[2]-l[1])
            b=r[1]+u*(r[2]-r[1])
            gap=np.linalg.norm(a[:,None,:]-b[None,:,:],axis=-1).min()
            print('Forearm clearance',round(gap,3))
            if gap<.10:raise RuntimeError('Crossed forearms')
            spacing=np.linalg.norm(l[2]-r[2])
            if spacing<.49-max(0.,advance):raise RuntimeError(('Hands stacked on cue',spacing,advance))
        check_arms()
        # Keep the bridge planted. Match the shared practice strokes,
        # pause, delivery and follow-through using XR input alone.
        start=time.perf_counter()
        previous=0.
        for t,_ in sunny.KEYS[1:]:
            travel=.12-sunny.pull(t)/70
            pos=np.array(hand['pos'])+np.array(cue['axis'])*travel
            ms=max(1,round((t-previous)*1000))
            xr('hand r to grip '+' '.join(map(str,[*pos,*hand['ypr'],ms])))
            time.sleep(max(0,start+t-time.perf_counter()))
            if t in (1.4,4.1,4.88):check_arms(travel)
            previous=t
        print('Stroke',str(state('pool-match-state.json'))[:300],state('pool-planner.json'))
    return stroke
