"""Add a native-asset flight control to an already fitted private cockpit.
No source/derived game content is distributed. Fits the right pilot seat with separate cyclic and collective controls.
"""
import argparse,time,io,copy,math
from pathlib import Path
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
p=argparse.ArgumentParser();p.add_argument('--cockpit',type=Path,required=True);p.add_argument('--handle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
def read(p):
 d=N.Data()
 with p.open('rb') as f:d.read(f)
 return d
def clone(obj):
 d=N.Data(version=0x14020007,user_version=11,user_version_2=34);d.header.endian_type=1;d.roots=[obj];stream=io.BytesIO();d.write(stream);stream.seek(0);other=N.Data();other.read(stream);return other.roots[0]
def node(name,pos):
 n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity();n.translation.x,n.translation.y,n.translation.z=pos;return n
sk=read(a.cockpit);donor=read(a.handle);carrier=next(b for b in sk.get_global_iterator() if isinstance(b,N.NiNode) and b.name==b'FCCockpitCarrier')
for c in list(carrier.children):
 if c and c.name in (b'FCFlightControl',b'FCFlightCollective',b'FCFlightControlMounts'):carrier.remove_child(c)
# Pilot occupies the right seat, moved inward enough for the unchanged cabin
# rib and both forearms. Camera, native actor seat, chair and controls agree.
for name in [b'FCPilotSeatAnchor',b'FCPilotSeatRest',b'FCPilotEye']:
 n=next(b for b in sk.get_global_iterator() if isinstance(b,N.NiNode) and b.name==name);n.translation.x=26
for chair in (b for b in sk.get_global_iterator() if isinstance(b,N.NiGeometry) and b.name.startswith(b'FCFalloutPilotChair')):
 chair.translation.x=-14 if chair.name==b'FCFalloutPilotChair40' else 0
control=node('FCFlightControl',(38,160,505));carrier.add_child(control)
control.add_child(node('FCGimbalV2',(0,0,0)))
collective=node('FCFlightCollective',(0,133,530));carrier.add_child(collective)
mounts=node('FCFlightControlMounts',(0,0,0));carrier.add_child(mounts)
# Reuse only the owned worn material. The original motorcycle lever is not a
# flight grip: build a palm swell, finger grooves, thumb shelf and trigger here.
src=next(b for b in donor.get_global_iterator() if isinstance(b,N.NiGeometry))
for hand in ['L','R']:
 parent=collective if hand=='L' else control
 offset=(0,25,8) if hand=='L' else (0,0,30)
 parent.add_child(node('FCFlightGrip'+hand,offset))
# Complete controls with a fixed mounting flange, flexible boot, and shaft.
# Native donor properties supply the existing worn Fallout material. Geometry
# is newly authored here; no disconnected handles suspended over the knees.
def lathe(parent,name,profile,offset=(0,0,0),uvrect=(.44,.075,.59,.14)):
 sh=N.NiTriShape();sh.name=name.encode();sh.flags=14;sh.scale=1;sh.rotation.set_identity()
 sh.translation.x,sh.translation.y,sh.translation.z=offset
 d=N.NiTriShapeData();sh.data=d;segments=20;vv=[];uv=[];tt=[]
 for row,(z,radius) in enumerate(profile):
  for j in range(segments):
   a=j*2*math.pi/segments;vv.append((math.cos(a)*radius,math.sin(a)*radius,z));uv.append((uvrect[0]+j/segments*(uvrect[2]-uvrect[0]),uvrect[1]+row/(len(profile)-1)*(uvrect[3]-uvrect[1])))
 for row in range(len(profile)-1):
  for j in range(segments):
   a=row*segments+j;b=row*segments+(j+1)%segments;c=a+segments;e=b+segments;tt.extend([(a,b,e),(a,e,c)])
 d.num_vertices=len(vv);d.has_vertices=True;d.vertices.update_size();d.num_uv_sets=1;d.uv_sets.update_size()
 for v,p in zip(d.vertices,vv):v.x,v.y,v.z=p
 for v,p in zip(d.uv_sets[0],uv):v.u,v.v=p
 d.set_triangles(tt);d.has_normals=True;d.normals.update_size()
 # Smooth radial normals with axial end faces. Winding points outward.
 for row,(z,r) in enumerate(profile):
  prev=profile[max(0,row-1)];nxt=profile[min(len(profile)-1,row+1)]
  dz=nxt[0]-prev[0];dr=nxt[1]-prev[1];length=max(math.hypot(dz,dr),1e-6)
  for j in range(segments):
   n=d.normals[row*segments+j];a=j*2*math.pi/segments;n.x,n.y,n.z=math.cos(a)*dz/length,math.sin(a)*dz/length,-dr/length
 d.update_center_radius()
 source_copy=clone(src)
 for prop in list(source_copy.properties):
  if hasattr(prop,'shader_flags'):prop.shader_flags.sf_skinned=0
  sh.add_property(prop)
 sh.update_tangent_space();parent.add_child(sh);return sh
for name,offset in [('Cyclic',(38,160,505)),('Collective',(0,133,530))]:
 bottom=486-offset[2]
 lathe(mounts,'FC'+name+'Mount',[(bottom,0),(bottom,5),(bottom+1,5),(bottom+2,3.5),(-6,3.5),(-5,5),(0,4),(1,3),(1,0)],offset)
lathe(control,'FCCyclicShaft',[(0,0),(0,1.2),(26,1.2),(26,0)])
lathe(control,'FCCyclicBoot',[(0,0),(0,4),(1,4),(2,2.8),(3,3.8),(4,2.6),(5,3.5),(6,2.3),(7,3),(8,1.2),(8,0)])
shaft=lathe(collective,'FCCollectiveLever',[(0,0),(0,1.2),(26.25,1.2),(26.25,0)])
# Tilt the lever toward its actual handle, (0,25,8).
angle=-math.atan2(25,8);co=math.cos(angle);si=math.sin(angle)
shaft.rotation.m_22=co;shaft.rotation.m_23=si;shaft.rotation.m_32=-si;shaft.rotation.m_33=co

def flight_grip(parent,hand,offset):
 # Axial silhouette is a human palm, not a uniform pipe. Forefinger and three
 # lower fingers receive shallow grooves; narrow wrist and flared top retain it.
 profile=[(-6,0),(-6,1.8),(-5.5,2.0),(-5,1.55),(-4.6,1.5),(-4.1,1.8),
          (-3.4,1.85),(-3,1.62),(-2.5,1.62),(-2,1.95),(-1.2,2.0),
          (-.7,1.78),(-.2,1.78),(.4,2.12),(1.2,2.16),(1.7,1.9),
          (2.2,1.9),(2.8,2.1),(4,2.1),(5,2.35),(5.7,2.35),(6,0)]
 body=lathe(parent,'FCFlightHandle'+hand,profile,offset,(.035,.805,.245,.97))
 # Fore/aft elongation and a small forward rake make room behind the trigger.
 for v in body.data.vertices:
  v.y=v.y*1.18+max(0,v.z)*.13
 body.data.update_center_radius();body.update_tangent_space()
 # Worn metal end caps, thumb shelf and recessed red top switch are distinct
 # solid parts. All texture samples come from the owned Shishkebab atlas.
 lathe(parent,'FCFlightGripHeel'+hand,[(-6.2,0),(-6.2,1.85),(-5.8,1.95),(-5.6,0)],offset)
 lathe(parent,'FCFlightGripCap'+hand,[(5.6,0),(5.6,2.36),(6,2.36),(6.25,2.05),(6.25,0)],offset)
 sign=1 if hand=='L' else -1
 shelf=lathe(parent,'FCFlightThumbRest'+hand,[(0,0),(0,1.4),(.5,1.5),(.8,1.25),(.8,0)],(offset[0]+sign*1.7,offset[1]-.5,offset[2]+3.3))
 for v in shelf.data.vertices:v.y*=1.3
 shelf.data.update_center_radius();shelf.update_tangent_space()
 lathe(parent,'FCFlightThumbButton'+hand,[(0,0),(0,.7),(.22,.7),(.35,.55),(.35,0)],(offset[0],offset[1],offset[2]+6.26),(.31,.35,.36,.4))
 # Concave finger paddle sits immediately ahead of the index finger.
 trigger_base=node('FCFlightTriggerRest'+hand,(offset[0],offset[1]+2.3,offset[2]+1.2));parent.add_child(trigger_base)
 trigger=lathe(trigger_base,'FCFlightTrigger'+hand,[(0,0),(0,.65),(.6,.8),(2,.9),(2.5,.65),(2.5,0)])
 for v in trigger.data.vertices:v.x*=.65;v.y*=.35
 trigger.data.update_center_radius();trigger.update_tangent_space()

flight_grip(control,'R',(0,0,30))
flight_grip(collective,'L',(0,25,8))
# No duplicated console pedestal between the pilot knees. The original fitted
# cockpit supplies the instrument panel; each control has its own floor mount.
a.output.parent.mkdir(parents=True,exist_ok=True)
with a.output.open('wb') as f:sk.write(f)
check=read(a.output);assert sum(isinstance(b,N.NiNode) and b.name==b'FCFlightControl' for b in check.get_global_iterator())==1
print(a.output)
