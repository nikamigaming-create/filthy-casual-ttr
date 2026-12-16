"""Read-only shot and camera staging for the Sunny capture."""
from pathlib import Path
import os, importlib.util, json, math, sys
import numpy as np
r=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("pose",r/"tests/pool-equipment-pose.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
d=Path(os.environ.get("SEATED_TEST_DIR") or str(r/"sim-session"))
def read(name):
    return p.load(d/(name+".json"))
e=read("pool-equipment"); m=read("pool-match-state")
rotation, scale, offset, _=p.world_tracking_map(e)
map_=rotation*scale
def tracking(world):
    return np.asarray(world)@map_+offset
ball=np.array(e["items"][8]["world"])
mode=sys.argv[1]
if mode=="rail":
    # Choose an aisle from the actual white position. The bridge rests
    # on cloth and both feet remain outside the table for the safety shot.
    rails=[([1.,0.,0.],ball[0]-146.),([-1.,0.,0.],270.-ball[0]),
           ([0.,1.,0.],ball[1]+283.),([0.,-1.,0.],-53.-ball[1])]
    choices=[]
    for heading,inside in rails:
        if not 18<=inside<=115:continue
        axis=np.asarray(heading)
        stand=ball-max(79.,inside+20.)*axis
        if not (80<stand[0]<340 and -340<stand[1]<-10):continue
        choices.append((abs(inside-51),axis,stand))
    if not choices:raise RuntimeError("No standing aisle with room for the bridge")
    _,axis,stand=min(choices,key=lambda c:c[0])
    at=p.unit(tracking(ball+10.*axis)-tracking(ball))
    print(json.dumps(dict(axis=axis.tolist(),axis_tracking=at.tolist(),address=stand.tolist(),kind="safety")))
elif mode=="shot":
    p.MAX_REACH=145.
    shot=p.plan(m,e)
    def address_of(nx,ny):
        v=p.unit(np.array([nx,ny])@p.tracking_map(m,e)[0][:2]@np.linalg.pinv(map_))
        v[2]=0.
        axis=p.unit(v)
        for travel in (63.,73.,80.,89.,99.):
            pos=ball-travel*axis
            if in_room(pos):return pos
        return None
    def in_room(pos):
        if pos is None:return False
        x,y=pos[:2]
        return 70<x<345 and -339<y<-22 and (x<145 or x>270 or y<-284 or y>-52)
    if not shot["available"] or not in_room(address_of(shot["nx"],shot["ny"])):
        # A crowded table may have no pot line. Select a safety to the
        # closest playable ball using the actual collision radius.
        balls=m["balls"]; cue=np.asarray(balls[0][:2]); choices=[]
        for i in p.legal_targets(balls,int(m["playerGroup"])):
            obj=np.asarray(balls[i][:2]); direction=p.unit(obj-cue)
            impact=obj-24.*direction
            if in_room(address_of(*direction)) and p.path_clear(balls,cue,impact,{0,i}):
                choices.append((np.linalg.norm(obj-cue),i,direction))
        if not choices:raise SystemExit(shot)
        _,i,axis=min(choices,key=lambda choice:choice[0])
        shot=dict(nx=float(axis[0]),ny=float(axis[1]),object=i,pocket=None,kind="legal safety",nominal_physical_speed_mps=1.2)
    # Live ball and pocket model owns the direction. Never play an arbitrary
    # cardinal shot or edit the cue ball to make this setup camera friendly.
    board=p.tracking_map(m,e)[0]
    axis=p.unit(np.array([shot["nx"],shot["ny"]])@board[:2]@np.linalg.pinv(map_))
    axis[2]=0.;axis=p.unit(axis)
    addr=address_of(shot["nx"],shot["ny"])
    at=p.unit(tracking(ball+10.*axis)-tracking(ball))
    print(json.dumps(dict(axis=axis.tolist(),axis_tracking=at.tolist(),address=addr.tolist(),object=shot["object"],
        pocket=shot["pocket"],kind=shot["kind"],speed=shot["nominal_physical_speed_mps"])))
else:
    rig=read("rig-state")
    player=np.array(next(n for n in rig if n["name"]=="Bip01 Head")["world"][9:12])
    sunny=np.array(read("pool-opponent")["actor"])
    sunny[2]+=74
    # View toward both far and near rails from the side. Include actual
    # head locations in the framing, rather than centring on cue ball alone.
    target=(player+sunny)*.5
    target[:2]=target[:2]*.65+np.array([208,-168])*.35
    target[2]=3525
    # Two fixed sides of the usable room, no player or NPC position changes.
    cam=np.array([50.,target[1]+25,3569.]) if mode=="west" else np.array([395.,target[1]+28,3569.])
    if mode=="wide":
        # Broadcast master: long axis in frame, shot line and all pockets.
        # Aim down into the felt from the west aisle.
        target=np.array([207.,-170.,3525.])
        cam=np.array([30.,-156.,3634.])
    pos=tracking(cam); dx,dy,dz=tracking(target)-pos
    yaw=math.degrees(math.atan2(-dx,-dz));pitch=math.degrees(math.atan2(dy,math.hypot(dx,dz)))
    print("spectator pose {:.5f} {:.5f} {:.5f} {:.4f} {:.4f} 0".format(*pos,yaw,pitch))
