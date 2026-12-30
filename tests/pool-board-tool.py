"""Test-only: read native tool transforms and solve the next XR movement."""
from pathlib import Path
import importlib.util, json,sys
import numpy as np
r=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("pose",r/"tests/pool-equipment-pose.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
d=r/"sim-session"
s=p.load(d/"state.json");h=s["handR"];b=p.load(d/"pool-chalkboard.json")
e=p.load(d/"pool-equipment.json")
rr,scale,off,_=p.world_tracking_map(e)
def xr(world):return np.asarray(world)@rr*scale+off
kind=sys.argv[1]
world=np.array([float(x) for x in sys.argv[2:5]])
if kind=="pickup":
 a=p.load(d/"addon-state.json")
 offset=xr(world)-np.array(a["nativeGripTracking"][1])
 dist=np.linalg.norm(offset)
 pos=np.array(h["pos"])+offset*min(1,.15/max(dist,1e-6))
 angles=h["ypr"]
elif kind.startswith("nudge-"):
 if not b.get("position"):raise RuntimeError("Native tool must be held")
 tip=1.55 if kind=="nudge-chalk" else -1.45
 face=np.array(b["rotation"]).reshape(3,3)[:,2]
 contact=np.array(b["position"])+face*tip
 error=xr(world)-xr(contact)
 step=min(.055,np.linalg.norm(error))
 pos=np.array(h["pos"])+error*(step/max(np.linalg.norm(error),1e-8))
 angles=h["ypr"]
 print(json.dumps({"tipWorld":contact.tolist(),"face":face.tolist()}),file=sys.stderr)
elif kind in ("aim","pull"):
 glove=e["gloves"][1]
 if not glove["valid"]: raise RuntimeError("Native glove ray unavailable")
 angles=np.array(h["ypr"]); pos=np.array(h["pos"])
 if kind=="aim":
  delta,err=p.limited_rotation(glove["forward"],xr(world)-glove["origin"],35)
  angles=p.euler(delta@p.rotation(angles))
  print(f"Native glove angle error {err:.2f}",file=sys.stderr)
 else:
  forward=p.unit(glove["forward"])
  pos-=.24*forward
else:
 if not b.get("position"):raise RuntimeError("Native tool must be held")
 # Choose the felt/chalk face orientation and retain the calibrated native
 # hold socket between controller and prop.
 rot=p.rotation(h["ypr"]);world_r=np.array(b["rotation"]).reshape(3,3)
 native=rr.T@world_r
 wanted_normal=np.array([-1.,0.,0.])@rr
 if kind=="eraser":wanted_normal=-wanted_normal
 wanted_normal=p.unit(wanted_normal)
 z=wanted_normal;y=p.unit(np.array([0.,0.,1.])@rr);x=p.unit(np.cross(y,z));y=np.cross(z,x)
 desired=np.column_stack([x,y,z])
 calib=rot.T@native;target_r=desired@calib.T
 angles=p.euler(target_r)
 current=xr(b["position"])
 hold=rot.T@(current-np.array(h["pos"]))
 tip=1.55 if kind=="chalk" else -1.45
 pos=xr(world)-desired[:,2]*tip*scale-target_r@hold
 print(json.dumps({"tipWorld":(np.array(b["position"])+world_r[:,2]*tip).tolist()}),file=sys.stderr)
if np.linalg.norm(pos-np.array(s["head"]["pos"]))>.93:
 raise SystemExit("Tool pose requires walking closer")
print("hand r to grip "+" ".join(f"{v:.5f}" for v in [*pos,*angles])+f" {int(sys.argv[5])}")
