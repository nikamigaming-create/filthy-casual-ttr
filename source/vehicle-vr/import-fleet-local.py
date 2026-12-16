"""PRIVATE local rig import from owned UmDriving 8b assets; never redistribute."""
import argparse,json,time,struct,zlib,hashlib,re
from pathlib import Path
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
import numpy as np
from steering_rim import align
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--inventory',type=Path);p.add_argument('--resume',action='store_true')
a=p.parse_args()
def records(data,start=0,end=None):
 end=len(data) if end is None else end
 while start<end:
  tag=data[start:start+4];size,flags,form=struct.unpack_from('<III',data,start+4)
  if tag==b'GRUP':yield from records(data,start+24,start+size);start+=size;continue
  payload=data[start+24:start+24+size]
  if flags&0x40000:payload=zlib.decompress(payload[4:])
  yield tag,form,payload
  start+=24+size
def fields(data):
 pos=0;extended=None
 while pos+6<=len(data):
  tag=data[pos:pos+4];size=struct.unpack_from('<H',data,pos+4)[0];pos+=6
  if tag==b'XXXX':extended=struct.unpack_from('<I',data,pos)[0];pos+=size;continue
  if extended is not None:size,extended=extended,None
  yield tag,data[pos:pos+size];pos+=size
creatures={form&0xffffff:dict(fields(payload)) for tag,form,payload in records((a.source/'UmDrivingVIIIb.esp').read_bytes()) if tag==b'CREA'}
if a.inventory:
 fleet=json.loads(a.inventory.read_text(encoding='utf-8-sig'))
else:
 catalog=Path(__file__).with_name('fleet_catalog.hpp').read_text()
 fleet=[{'id':ident,'name':name,'model':creatures[int(ident,16)][b'MODL'].rstrip(b'\0').decode('ascii')}
        for ident,name in re.findall(r'\{"([0-9A-F]{6})","([^"]+)"',catalog)]
 # The three bikes lack the multi-axle suspension used by this importer.
 bikes={'00ABE5','00B482','00D4D8'}
 if len(fleet)!=28 or not bikes.issubset({m['id'] for m in fleet}):raise ValueError('Incomplete fleet catalog')
 fleet=[m for m in fleet if m['id'] not in bikes]
def read(path):
 d=N.Data()
 with path.open('rb') as f:d.read(f)
 return d
def node(name,pos=(0,0,0)):
 n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity();n.translation.x,n.translation.y,n.translation.z=map(float,pos);return n
def remove(d,b):
 parent=next(x for x in d.get_global_iterator() if isinstance(x,N.NiNode) and b in list(x.children));parent.remove_child(b)
report=json.loads((a.output/'LOCAL-FLEET-ONLY.json').read_text())['models'] if a.resume and (a.output/'LOCAL-FLEET-ONLY.json').exists() else []
for item in fleet:
 if item['id']=='00E6BC':continue # retain the already fitted, verified Roadster
 if a.resume and any(r['id']==item['id'] for r in report):continue
 source=a.source/'Meshes'/item['model'];d=read(source);root=d.roots[0]
 nodes={b.name.decode(errors='replace'):b for b in d.get_global_iterator() if isinstance(b,N.NiNode)}
 seat=nodes['Seat'];seatBind=seat.get_transform(root)
 # Use the source chassis branch, not the animated wheel or turret branch.
 bone=nodes.get('Bip01 Spine',nodes.get('Bip01 SpineA',nodes.get('Bip01 Hip')))
 if bone is None:raise ValueError('No chassis anchor: '+item['name'])
 carrier=node('FCWheelCarrier');carrier.set_transform(bone.get_transform(root).get_inverse());bone.add_child(carrier)
 remove(d,seat);seat.set_transform(seatBind);carrier.add_child(seat)
 seatPos=np.array(seatBind.get_translation().as_tuple())
 # The shared seated pose's measured eye is ~70 units above its actor root,
 # not the standing 97-unit offset. A standing offset clips low car roofs.
 carrier.add_child(node('FCDriverEye',seatPos+np.array([0,0,70.])))
 wheels=[]
 for name,n in nodes.items():
  if name=='Bip01 Hand' or any(t in name.lower() for t in ('handleft','handright','footleft','footright','wheelleft','wheelright')):
   q=np.array(n.get_transform(root).get_translation().as_tuple());wheels.append(q)
 if len(wheels)<2:
  # The source's multi-axle tracked rigs expose pelvis wheel attachments.
  wheels=[np.array(n.get_transform(root).get_translation().as_tuple()) for name,n in nodes.items() if 'pelvisleft' in name.lower() or 'pelvisright' in name.lower()]
 if item['id']=='014CF3':
  wheels=[np.array(n.get_transform(root).get_translation().as_tuple()) for name,n in nodes.items() if name.startswith(('Bip01 Spine','Bip01 Hip')) and name.endswith(('.003','.004'))]
 if len(wheels)<2:raise ValueError('No measured support axle: '+item['name'])
 w=np.array(wheels);lo=w.min(axis=0);hi=w.max(axis=0)
 for i,(x,y) in enumerate(((lo[0],hi[1]),(hi[0],hi[1]),(lo[0],lo[1]),(hi[0],lo[1]))):carrier.add_child(node('FCRoadContact'+str(i),(x,y,0)))
 sourceNames=[s.decode(errors='replace') for s in creatures[int(item['id'],16)].get(b'NIFZ',b'').split(b'\0') if s]
 meshes=[];steering=[]
 for name in sourceNames:
  f=source.parent/name
  if not f.exists():raise FileNotFoundError(f)
  mesh=read(f);meshes.append((f,mesh))
  for b in mesh.get_global_iterator():
   if isinstance(b,N.NiGeometry) and 'steeringwheel' in b.name.decode(errors='replace').lower().replace(' ',''):steering.append((mesh,b))
 wheelInfo=None
 # Measure actual tyre centres/radii in the source mesh, carried by their
 # original wheel bones. Chassis-only proxies cannot establish tyre clearance:
 # native limb suspension moves the wheels independently on uneven ground.
 tyreBones={}
 for _,mesh in meshes:
  for g in mesh.get_global_iterator():
   if not isinstance(g,N.NiGeometry) or not g.skin_instance:continue
   geometryName=g.name.decode(errors='replace').lower()
   if 'steer' in geometryName:continue
   for i,b in enumerate(g.skin_instance.bones):
    if b.name not in [n.name for n in nodes.values()]:continue
    # A spare tyre weighted to the chassis is not road support.
    boneName=b.name.decode(errors='replace')
    axle=any(s in boneName.lower() for s in ('hand','foot','wheel','pelvisleft','pelvisright'))
    if item['id']=='014CF3':axle=boneName.startswith(('Bip01 Spine','Bip01 Hip')) and boneName.endswith(('.003','.004'))
    if not axle:continue
    weights=g.skin_instance.data.bone_list[i]
    pts=np.array([g.data.vertices[w.index].as_tuple() for w in weights.vertex_weights if w.weight>.5])
    if len(pts)<8:continue
    tyreBones.setdefault(b.name,[]).append((pts,weights.get_transform()))
 measured=[]
 for name,groups in tyreBones.items():
  pts=np.concatenate([g[0] for g in groups]);center=(pts.min(0)+pts.max(0))/2
  radius=float((pts[:,2].max()-pts[:,2].min())/2)
  if not 1<radius<160:continue # small shopping-cart casters and large tractor gears
  measured.append((name,center,radius,groups[0][1]))
 # Source axle geometry determines front/back and side; no one-size radius.
 if len(measured)>=3:
  selected=[]
  for signX,signY in ((-1,1),(1,1),(-1,-1),(1,-1)):
   choices=[m for m in measured if m[0] not in [x[0] for x in selected]] or measured
   selected.append(max(choices,key=lambda m:signX*m[1][0]+signY*m[1][1]))
  for i,(name,center,radius,bind) in enumerate(selected):
   marker=node('FCRoadWheel'+str(i),center)
   marker.set_transform(marker.get_transform()*bind)
   nodes[name.decode(errors='replace')].add_child(marker)
   marker.add_child(node('FCRoadRadius'+str(i),(radius,0,0)))
 # Mesh inverse binds can differ from the skeleton's authored bind stance.
 # Rigid steering geometry must use its original skin inverse bind. Rebase
 # source skeleton markers through the new carrier so their positions survive.
 bindings=[b.skin_instance.data.bone_list[i].get_transform()
           for _,mesh in meshes for b in mesh.get_global_iterator()
           if isinstance(b,N.NiGeometry) and b.skin_instance
           for i,n in enumerate(b.skin_instance.bones) if n.name==bone.name]
 if bindings:
  old=carrier.get_transform(root);carrier.set_transform(bindings[0]);new=carrier.get_transform(root)
  for child in carrier.children:child.set_transform(child.get_transform()*old*new.get_inverse())
 # Street Cleaner has two front tyres and a rear floor brush, not four tyres.
 # Use the actual lowest rear chassis/brush vertices for its other supports.
 if item['id']=='00A345' and len(measured)==2:
  for i,(name,center,radius,bind) in enumerate(sorted(measured,key=lambda m:m[1][0])):
   marker=node('FCRoadWheel'+str(i),center);marker.set_transform(marker.get_transform()*bind)
   nodes[name.decode()].add_child(marker);marker.add_child(node('FCRoadRadius'+str(i),(radius,0,0)))
  points=np.concatenate([np.array([g.data.vertices[w.index].as_tuple() for w in g.skin_instance.data.bone_list[j].vertex_weights if w.weight>.5])
    for _,mesh in meshes for g in mesh.get_global_iterator() if isinstance(g,N.NiGeometry) and g.skin_instance
    for j,b in enumerate(g.skin_instance.bones) if b.name==bone.name])
  rear=points[points[:,1]<-70];floor=float(rear[:,2].min());rear=rear[rear[:,2]<floor+4]
  for i,sign in enumerate((-1,1),2):
   side=rear[rear[:,0]*sign>10];q=np.median(side,axis=0);q[2]=floor+1
   marker=node('FCRoadWheel'+str(i),q);carrier.add_child(marker);marker.add_child(node('FCRoadRadius'+str(i),(1,0,0)))
 if steering:
  # All supported split wheels are rigidly weighted to a single chassis bone.
  assert all(b.skin_instance and len(b.skin_instance.bones)==1 for _,b in steering)
  assert all(b.skin_instance.bones[0].name==bone.name for _,b in steering)
  rim=next((b for _,b in steering if b.name.endswith(b'A')),steering[0][1])
  points=np.array([v.as_tuple() for v in rim.data.vertices]);center=(points.min(0)+points.max(0))/2
  pivot=node('FCSteeringWheel',center);carrier.add_child(pivot)
  right_marker=node('FCWheelRight');up_marker=node('FCWheelUp')
  carrier.add_child(right_marker);carrier.add_child(up_marker)
  for mesh,b in steering:
   remove(mesh,b);b.skin_instance=None
   for prop in b.properties:
    if hasattr(prop,'shader_flags'):prop.shader_flags.sf_skinned=0
   for v in b.data.vertices:v.x-=float(center[0]);v.y-=float(center[1]);v.z-=float(center[2])
   b.data.update_center_radius();pivot.add_child(b)
  hub,radius,normal=align(pivot,right_marker,up_marker)
  wheelInfo={'center':hub.tolist(),'radius':float(radius),'normal':normal.tolist()}
  for f,mesh in meshes:
   dest=a.output/f.relative_to(a.source);dest.parent.mkdir(parents=True,exist_ok=True)
   with dest.open('wb') as out:mesh.write(out)
 # Seat references are actor roots, not universal eye anchors. Fit split-wheel
 # cabins in the same mesh frame as their actual steering wheel. Separate
 # authored overrides cover seats whose original marker is on a roof/turret.
 fitPath=Path(__file__).with_name('fleet-seat-fit.json')
 fits=json.loads(fitPath.read_text()) if fitPath.exists() else {}
 fit=fits.get(item['id'],{})
 eye=next(n for n in carrier.children if n.name==b'FCDriverEye')
 if wheelInfo:
  eye.translation.x=float(center[0]);eye.translation.y=float(center[1]-36);eye.translation.z=float(center[2]+20)
 if 'eye' in fit:eye.translation.x,eye.translation.y,eye.translation.z=fit['eye']
 if 'seat' in fit:seat.translation.x,seat.translation.y,seat.translation.z=fit['seat']
 dest=a.output/source.relative_to(a.source);dest.parent.mkdir(parents=True,exist_ok=True)
 with dest.open('wb') as out:d.write(out)
 row={'id':item['id'],'name':item['name'],'source':str(source),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'wheelbase':float((hi[1]-lo[1])/69.99125),'wheel':wheelInfo,'seat':seatPos.tolist(),'measuredTyres':len(measured),'runtimeAcceptance':'unproven'};report.append(row)
 (a.output/'LOCAL-FLEET-ONLY.json').write_text(json.dumps({'redistributable':False,'models':report},indent=2))
 print(item['name'],'wheel' if wheelInfo else 'native unsplit controls; thumbstick drive',flush=True)
