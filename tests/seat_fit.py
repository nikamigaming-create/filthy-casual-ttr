"""Measure actual published bones in cabin space. Values are in game units.
An ankle is a joint, not a boot sole. Missing samples never count as clearance.
"""
from pathlib import Path
import numpy as np
import sys
NAMES='hips head kneeL kneeR ankleL ankleR toeL toeR handL handR'.split()
def inspect(path,model,selected=None):
    rows=np.loadtxt([s for s in path.read_text().splitlines(True) if s.endswith('\n')],delimiter=',',ndmin=2)
    if not np.isfinite(rows).all() or rows.shape[1]!=33:raise ValueError('Unusable seat data')
    for vehicle in np.unique(rows[:,1]):
        if selected is not None and selected!=vehicle:continue
        group=rows[rows[:,1]==vehicle]
        for actor in np.unique(group[:,2]):
            stream=group[group[:,2]==actor]
            if model in ('jeep','truck','pickup'):
                # The fixture begins tracing before the first seated pose.
                stream=stream[stream[:,0]>=stream[0,0]+750]
                if len(stream)<60:raise RuntimeError('Insufficient seated frames')
            pts=stream[:,3:].reshape(-1,10,3)
            print(model,hex(int(vehicle)),hex(int(actor)),len(pts),'samples',round(np.ptp(stream[:,0])/1000,2),'seconds')
            for joint,p in zip(NAMES,pts.transpose(1,0,2)):
                valid=p[np.any(p!=0,axis=1)]
                if not len(valid):print(joint,'unavailable');continue
                print(joint,np.median(valid,axis=0).round(2).tolist(),'Z',np.round([valid[:,2].min(),valid[:,2].max()],2).tolist(),'peak step',round(float(np.max(np.linalg.norm(np.diff(valid,axis=0),axis=1),initial=0)),3))
            if model in ('jeep','truck','pickup') and actor==0x10d8df:
                floor={'jeep':41,'pickup':55,'truck':119}[model]
                print('Dog joint margin',model,round(pts[:,[6,7,8,9],2].min()-floor,2),flush=True)
            if model in ('plane','bird','jeep','pickup','truck') and actor!=0x10d8df:
                floor,cushion={'plane':(462.5,488),'bird':(486.90,503.6),'jeep':(39.3,57),'pickup':(31.6,58.9),'truck':(144.6,165.1)}[model]
                if model=='plane' and actor==20:floor=453.5
                feet=pts[:,4:8,:]
                print('hip above passenger cushion',round(np.median(pts[:,0,2])-cushion,2) if actor!=20 else 'driver','lowest foot joint above deck',round(feet[:,:,2].min()-floor,2) if np.all(np.any(feet!=0,axis=2)) else 'unknown')
if __name__=='__main__':
    inspect(Path('work/private-playtest/seat-fit.csv'),sys.argv[1])

def verify_flight(path,model):
    # The fixture contains the pilot, Sunny and Rex. Check the occupied
    # zones separately. A single horizontal floor misses the rear platform.
    data=np.loadtxt([s for s in path.read_bytes().splitlines(True) if s.endswith(b'\n')],delimiter=',',ndmin=2)
    if model not in ('plane','bird'):raise ValueError(model)
    if data.shape[1]!=33 or not np.isfinite(data).all():raise ValueError('Bad clearance samples')
    for actor in (20,0x104e85,0x10d8df):
        sample=data[data[:,2]==actor]
        if len(sample)<60:raise RuntimeError(('Missing occupant',actor))
        # Exclude skeleton load and the first restraint transition.
        sample=sample[sample[:,0]>=sample[0,0]+750]
        if len(sample)<60:raise RuntimeError(('No settled sample',actor))
        pts=sample[:,3:].reshape(-1,10,3)
        dog=actor==0x10d8df
        feet=pts[:,4:10 if dog else 8]
        if not np.all(np.any(feet!=0,axis=2)):raise RuntimeError(('Missing feet',actor))
        if model=='bird':
            floor=530.63 if dog else 486.90
        else:
            floor=453.5 if actor==20 else 462.5
        margin=np.min(feet[:,:,2])-floor
        print('Foot clearance',model,hex(actor),round(margin,2),'units',len(sample),'samples',flush=True)
        if margin<0:raise RuntimeError(('Joint through deck',model,actor,margin))
        if actor==0x104e85:
            expected=(-36,118,510) if model=='bird' else (-26,130,495)
            err=np.linalg.norm(pts[:,0]-expected,axis=1).max()
            if err>.25:raise RuntimeError(('Seat miss',model,actor,err))
            if np.ptp(pts,axis=0).max()>.25:raise RuntimeError(('Unsteady seat',model,actor))
