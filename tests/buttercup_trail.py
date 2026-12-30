"""In-game third-person run. Only the independent XR eye is offset."""
import time, sys
import numpy as np

def track(film,xr,state,animal,session):
    xr('hand l to grip -.14 .32 -.38 0 45 -6 600','hand r to grip .14 .32 -.38 0 45 6 600')
    party='--buttercup-party' in sys.argv
    side='spectator pose 5.05 .65 1.72 90 -6 0' if party else 'spectator pose 2.70 .35 .36 90 -3 0'
    time.sleep(.8)
    xr('head pose 0 1.12 0 0 -8 0',side)
    (session/'external-eye.flag').touch()
    time.sleep(.75)
    (session/'game-command.txt').write_text('sc_rig_snapshot')
    time.sleep(.45)
    for node in state('rig-state.json'):
        if node['name'] in ('Bip01 Head','Bip01 Neck1','FaceGenFace','Bip01 Spine2','Bip01 Spine','Bip01 R Hand'):
            print('Snapshot',node)
    mixed='--buttercup-mix' in sys.argv
    logs=[]
    def camera(outside):
        flag=session/'external-eye.flag'
        if outside:
            xr(side)
            flag.touch()
        else:
            flag.unlink(missing_ok=True)
            xr('spectator off','head pose 0 1.12 0 0 -19 0')

    def ride():
        for gait,demand,duration in [('walk',.51,5),('trot',.646,5),('gallop',1,5),('halt',0,3.2)]:
            if mixed and gait=='trot':camera(False)
            if mixed and gait=='gallop':camera(True)
            xr(f'stick l 0 {demand}')
            start=time.monotonic()
            frames=[];switched=False
            while time.monotonic()-start<duration:
                if mixed and not switched and time.monotonic()-start>=2.6:
                    if gait=='trot':camera(True)
                    if gait=='gallop':camera(False)
                    switched=True
                if mixed and gait=='halt' and not frames:camera(True)
                time.sleep(.075)
                h=state('bighorner-state.json')
                if not h.get('active') or h['ref']!=int(animal,16):raise RuntimeError('Lost rider')
                frames.append(h)
            if party:
                formation=state('buttercup-party.json')
                print('Group',gait,formation,flush=True)
            logs.append(frames)
            print('Third person',gait,len(frames),frames[0]['animalPosition'],h['animalPosition'],
                  h['trot'],h['gallop'],h['feet'],h['support'],'SFX',h['sounds'],flush=True)
    try:
        if not film('FC-RideTrailButtercup',20,ride):raise RuntimeError('Rejected trail')
    finally:
        (session/'external-eye.flag').unlink(missing_ok=True)
        xr('stick l 0 0','spectator off')
    for i,frames in enumerate(logs):
        h=frames[-1]
        if h['sounds'][1] or h['sounds'][0]<5:raise RuntimeError('Missing hoof audio')
        feet=np.asarray(h['feet'])
        hits=np.asarray(h['support'])
        if len(frames)<25 or not np.isfinite(feet).all() or not np.isfinite(hits).all():
            raise RuntimeError('Insufficient trail measurements')
        if np.max(feet[:,2])>.6999125 or np.max(hits[:,2])>.6999125 or np.max(hits[:,1])>0:
            raise RuntimeError('Unsupported hoof or over 1 cm from contact')
        if i<3:
            blend=np.mean([[a['trot'],a['gallop']] for a in frames[-25:]],axis=0)
            print('Gait blend',i,blend)
            if np.max(np.abs(blend-np.array([[0,0],[1,0],[1,1]])[i]))>.15:
                raise RuntimeError('Gait did not engage')
            start=np.asarray(frames[0]['feet'])
            if min(feet[:,0]-start[:,0])<2:raise RuntimeError('Missing footfalls')
            path=np.asarray([a['animalPosition'] for a in frames])
            if np.ptp(path[:,2])<10 or np.ptp(path[:,1])<150:
                raise RuntimeError('Insufficient terrain or movement')
        elif h['speed']!=0 or h['energy']>.01 or min(feet[:,3])<1:
            raise RuntimeError('Failed to settle')
