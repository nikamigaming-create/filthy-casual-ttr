"""Check arm travel when the pilot looks around without moving the controls.

Capture real publication samples aligned to the two-eye compositor clock.
Input and elbow motion are compared in the moving cabin, never in world XY.
The camera and the actor are allowed to move with the aircraft.
"""

import math
import json
import sys
import time
import numpy as np


def inspect_jean(session,clip,meta):
    """Cross-check the actual wrist image in the steady passenger look."""
    import cv2
    if meta.get('eye')!='right' or meta['encodedFrames']!=336:
        raise RuntimeError('Wrong eye or duration for passenger check')
    cv2.setNumThreads(1)
    cap=cv2.VideoCapture(str(clip))
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES,288)
        samples=[]
        for _ in range(36):
            ok,frame=cap.read()
            if not ok:raise RuntimeError('Missing passenger frame')
            samples.append(cv2.resize(frame,(430,460),interpolation=cv2.INTER_AREA))
    finally:
        cap.release()
    def change(images):
        return (np.abs(np.diff(images.astype('i2'),axis=0))>=32).mean(axis=(1,2))
    grey=np.array([cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in samples])
    hands=change(grey[:,262:444,12:399])
    face=change(grey[:,141:258,127:274])
    print('Pilot visible hand and passenger peak change',round(hands.max(),4),round(face.max(),4),
          'large changes',int((hands>=.10).sum()),'of',len(hands),flush=True)
    if '--pilot-trace' in sys.argv:
        strip=np.vstack([np.hstack(samples[j:j+12:3]) for j in (0,12,24)])
        dest=session.parent/'waste-qa'/'pilot-review.jpg'
        if not cv2.imwrite(str(dest),cv2.resize(strip,(1080,866),interpolation=cv2.INTER_AREA)):
            raise RuntimeError('Missing pilot diagnostic')
    if (hands>=.10).sum()>=5 and (face>=.10).sum()<3:
        return ['visible arm instability during steady look']
    return []


def read_trace(session,meta):
    path=session/'driver-frame.bin'
    frames=meta['frames']
    first=frames[0]['sourceQpc']
    last=frames[-1]['sourceQpc']
    rate=frames[0]['qpcFrequency']
    stop=time.monotonic()+4
    while True:
        raw=path.read_bytes()
        rows=np.frombuffer(raw,dtype='<f8',count=(len(raw)//(227*8))*227).reshape(-1,227)
        if (len(rows) and rows[-1,2]>=last) or time.monotonic()>stop:break
        time.sleep(.14)
    rows=rows[(rows[:,0]==meta['pid']) & (rows[:,2]>=first) & (rows[:,2]<=last)]
    if len(rows)<128 or rows.shape[1]!=227 or not np.isfinite(rows).all():
        raise RuntimeError(('No aligned pilot samples',rows.shape))
    seconds=(rows[:,2]-first)/rate
    if seconds[0]>.14 or seconds[-1]<(last-first)/rate-.25 or np.diff(seconds).min()<=0:
        raise RuntimeError(('Pilot trace coverage',seconds[0],seconds[-1],(last-first)/rate))
    out=dict(seconds=seconds)
    controllers=rows[:,3:11].reshape(-1,2,4)
    bones=rows[:,11:].reshape(-1,18,12)
    out['valid']=controllers[:,:,0]
    out['rawWorld']=controllers[:,:,1:]
    out['bones']=bones[:,:6,:3].reshape(-1,2,3,3)
    out['basis']=bones[:,:6,3:].reshape(-1,2,3,3,3)
    out['body']=bones[:,6:]
    lines=(session/'cabin.csv').read_bytes().splitlines(keepends=True)
    table={int(line.split(b',',2)[1]):line for line in lines if line.endswith(b'\n')}
    samples=np.loadtxt([table[int(index)] for index in rows[:,1]],delimiter=',',ndmin=2)
    if samples.shape[1]!=43 or not np.isfinite(samples).all():raise RuntimeError('Bad cabin trace')
    out['held']=samples[:,[7,21]]
    out['grip']=np.stack((samples[:,8:11],samples[:,22:25]),axis=1)
    out['palm']=np.stack((samples[:,11:14],samples[:,25:28]),axis=1)
    out['seat']=samples[:,34:37]
    out['control']=samples[:,38:41]
    out['crew']=samples[:,41:43]
    return out


def peak(a):
    return np.round(np.max(a,axis=0),3).tolist()


def look_around(xr,state,film,air=False):
    """Hold a stationary rim or the cyclic and collective through both blind spots."""
    if not air:
        car=state('vehicle-state.json')
        center,edge=car['center'],car['right']
        for side,sign in (('l',-1),('r',1)):
            x,y,z=[a+sign*(b-a) for a,b in zip(center,edge)]
            xr(f'hand {side} to grip {x} {y-.20} {z} 0 0 0 750')
        time.sleep(1.)
        xr('grip l 1','grip r 1')
        time.sleep(.85)
    def both():
        if air:
            if state('flight-control.json').get('gripped')!=[1,1]:raise RuntimeError('Lost flight grip')
            return
        current=state('vehicle-state.json')
        if current.get('grabbed')!=[1,1] or current['knees']>.01:raise RuntimeError('Lost physical rim grip')
    def sweep():
        both()
        for yaw,pitch,x,duration in [(0,-35,0,710),(113,-10,-.047,1460),(83,-27,-.05,850),
                                      (0,-22,0,1180),(-114,-7,.047,1660),(-62,-26,.024,940),(0,-24,0,1000)]:
            xr(f'head to {x} 1.12 0 {yaw} {pitch} 0 {duration}')
            time.sleep(.53+duration/1000)
            both()
    try:
        accepted=film('FC-CabinTurn' if air else 'FC-DriverTurn',11,sweep)
    finally:
        if not air:xr('grip l 0','grip r 0')
        xr('head to 0 1.12 0 0 -9 0 880')
        time.sleep(1.2)
    if air:
        both()
    elif state('vehicle-state.json').get('grabbed')!=[0,0]:raise RuntimeError('Failed to let go of the rim')
    # Keep exercising the controls after a cadence rejection. The caller
    # reports the failed take with the other independent failures.
    return accepted


def delta(positions):
    return np.linalg.norm(np.diff(positions,axis=0),axis=-1)


def turns(basis):
    return np.rad2deg(np.arccos(np.clip((np.sum(basis[:-1]*basis[1:],axis=(-2,-1))-1)*.5,-1,1)))


def check(session,meta):
    data=read_trace(session,meta)
    if '--pilot-trace' in sys.argv:
        folder=session.parent/'waste-qa'
        folder.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(folder/'pilot-motion.npz',**data)
    faults=evaluate(data,stationary='--prop' in sys.argv or '--driver-turn' in sys.argv or '--cabin-turn' in sys.argv)
    if '--flight' in sys.argv:
        samples=[json.loads(line) for line in (session/'mounted-sync.jsonl').read_bytes().splitlines(True)
                 if line.endswith(b'\n')]
        seat=[x for x in samples if x['bird']]
        start=next((i for i,r in enumerate(seat) if r['ready']),len(seat))
        locked=seat[start:]
        resets=sum(not r['ready'] for r in locked)
        print('Pilot attachment',len(locked),'resets',resets,'peak native gap',
              max((x['gap'] for x in locked),default=None),flush=True)
        if len(locked)<128 or resets or len({r['ref'] for r in locked})!=1:faults.append('pilot attachment changed')
    return faults


def evaluate(data,stationary=False):
    seconds=data['seconds']
    errors=[]
    print('Pilot samples',len(seconds),'max interval ms',round(np.diff(seconds).max()*1000,1),flush=True)
    if np.diff(seconds).max()>.25:errors.append('publication gap')
    if not data['valid'].all():errors.append('lost hand')
    if 'held' in data and not data['held'].all():errors.append('lost grip')
    if 'body' in data:
        body=data['body']
        joints=turns(body[:,:,3:].reshape(len(seconds),-1,3,3))
        print('Pilot angle steps spine, neck, clavicles, head, neck base, sleeves and cuffs',peak(joints),flush=True)
        if np.any(joints>41):errors.append('torso or head rotation jump')
        if np.any(delta(body[:,[0,1,2,4,5],:3])>4):errors.append('torso jump')
        twist=delta(body[:,8:12,:3])
        print('Pilot sleeve and cuff max steps',peak(twist),flush=True)
        if np.any(twist>6):errors.append('arm attachment jump')
        for h in range(2):
            offset=body[:,9+h*2,:3]-data['bones'][:,h,1]
            if np.linalg.norm(offset,axis=1).max()>.1:errors.append('cuff left forearm')
    for i,name in enumerate(('left','right')):
        raw_world=data['rawWorld'][:,i]
        joints=data['bones'][:,i]
        travel=delta(joints)
        print('Pilot',name,'controller in cabin',peak(delta(raw_world)),
              'wrist elbow shoulder max',peak(travel),'p95',np.percentile(travel,95,axis=0).round(3).tolist(),
              'peak times',seconds[1:][travel.argmax(axis=0)].round(3).tolist(),flush=True)
        # With both controls stationary, distinguish a smooth voluntary head turn
        # from the elbow jumping to the opposite side of the solve on one frame.
        if stationary and delta(raw_world).max()>.60:errors.append((name,'controller was moved'))
        if np.any(travel>np.array([3.,6.,4.])):errors.append((name,'joint jump'))
        if 'palm' in data:
            miss=np.linalg.norm(data['palm'][:,i]-data['grip'][:,i],axis=1)
            print('Pilot',name,'socket error p50 p95 max',np.percentile(miss,[50,95,100]).round(3).tolist())
            if miss.max()>3.5:errors.append((name,'missed handle'))
        if 'basis' in data:
            basis=data['basis'][:,i].reshape(len(seconds),-1,3,3)
            angles=turns(basis)
            print('Pilot',name,'bone angle steps',peak(angles))
            if np.any(angles>41):errors.append((name,'rotation jump'))
    return errors


def hire_dog(ttr,expr,waiting=False):
    # A script-package override is lost on the Vertibird's cell transfer.
    # Use the conditions on the actual follower's AI packages in the QA save.
    for variable,value in (('VNPCFollowers.RexAvailable',1),('VNPCFollowers.RexFired',0),
                           ('VNPCFollowers.RexHired',1),('RexRef.IsFollowingLong',0),
                           ('RexRef.IsFollowingDefault',1),('RexRef.Waiting',int(waiting))):
        ttr(f'set {variable} to {value}')
    ttr('RexRef.EvaluatePackage')
    expected='001176BA' if waiting else '001176BD'
    deadline=time.monotonic()+5
    while True:
        actual=expr('RexRef.GetCurrentStablePackage')
        if actual==expected:break
        if time.monotonic()>=deadline:raise RuntimeError(('Rex order',actual,expected))
        time.sleep(.25)
    print('Crew native order',actual,flush=True)


def parked(xr,expr,state,crew,log=None):
    """Follow the real B landing request through dismount and parking."""
    def pos(ref):return [expr(ref+'.GetPos '+k) for k in 'XYZ']
    xr('stick r 0 0','stick l 0 0','grip l 0','grip r 0')
    time.sleep(.8)
    released=state('flight-control.json').get('gripped')
    xr('btn b press 350')
    stop=time.monotonic()+34
    while time.monotonic()<stop:
        time.sleep(.65)
        if not expr('GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")'):break
    else:raise RuntimeError('Pilot still seated after landing request')
    # The engine sets Piloting=0 before completing the disembark animation.
    def clearance():
        return [expr(actor+'.GetDistance player') for actor in crew],expr('SunnyRef.GetDistance RexRef')
    time.sleep(2.2)
    print('Flight early clearance',clearance(),flush=True)
    vehicle=state('flight-state.json').get('car')
    print('Flight left controls',released,'last aircraft',vehicle,flush=True)
    # The dependency returns the player to its persistent parked vehicle.
    # PilotingBird is the temporary flying creature, not that parking reference.
    ref='PVHVertibirdREF'
    pos1=pos(ref)
    time.sleep(3.)
    pos2=pos(ref)
    disabled,distance,status=expr(ref+'.GetDisabled'),expr(ref+'.GetDistance player'),expr(ref+'.State')
    print('Flight parking',pos1,pos2,'disabled',disabled,'pilot distance',distance,'state',status,flush=True)
    gaps,spacing=clearance()
    if log is not None and log.exists():
        print('Landing events',[line for line in log.read_text(errors='replace').splitlines()
             if 'Aircraft exit' in line or 'Landing passenger' in line or 'Regrouping separated' in line or 'Passenger order' in line][-14:],flush=True)
    print('Flight dismount',pos('player'),gaps,'passenger spacing',spacing,flush=True)
    for actor in crew:
        print('Flight passenger',actor,'package',expr(actor+'.GetCurrentPackage'),
              'stable',expr(actor+'.GetCurrentStablePackage'),'type',expr(actor+'.GetCurrentAIPackage'),
              'world',expr(actor+'.GetParentWorldspace'),'dead',expr(actor+'.GetDead'),
              'teammate',expr(actor+'.GetPlayerTeammate'),'in combat',expr(actor+'.IsInCombat'),flush=True)
    if released!=[0,0]:raise RuntimeError(('Control release',released))
    if state('companion-seating.json').get('active')!=False:raise RuntimeError('Passengers still seated')
    if expr('player.GetDead') or min(gaps)<28 or max(gaps)>=500 or spacing<40:
        for actor in ['player',ref,*crew]:
            print('Flight exit pose',actor,pos(actor),'cell',expr(actor+'.GetParentCell'))
        raise RuntimeError(('Landing separation',gaps,spacing))
    if disabled or status!=1 or math.dist(pos1,pos2)>5 or not 24<distance<1200:
        raise RuntimeError(('Plane parking',pos1,pos2,distance,disabled,status))
