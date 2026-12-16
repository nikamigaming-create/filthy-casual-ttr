import sys,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pool-vr'))
import author_sunny_pose as a
N=a.N
arc=a.archive
import numpy as np
def read(key):
 d=N.Data()
 d.read(io.BytesIO(arc.read('meshes\\'+key)))
 return d
files=[r'armor\combatranger\combatranger.nif',r'armor\headgear\combatrangerhelmet\combatrangerhelmet.nif',r'armor\rangerarmor\m\nv_rangm_lh.nif',r'armor\rangerarmor\m\nv_rangm_rh.nif']
kf=read(r'characters\_male\locomotion\male\mtforward.kf').roots[0]


from functools import lru_cache

def prepare(d,present=False):
 base=Path(arc.f.name).parent
 tex=[a.BSA(base/('Fallout - Textures'+suffix+'.bsa')) for suffix in ('','2')]
 def texture(key):
  path=d/key.split('\\')[-1]
  if not path.is_file():path.write_bytes(next(z for z in tex if key in z.entries).read(key))
  return path.name
 @lru_cache(None)
 def frame(idx):
  gesture=idx/72
  if present:idx=4
  local=a.bind.copy()
  for block in kf.controlled_blocks:
   name=block.node_name.decode()
   interp=block.interpolator
   if not isinstance(interp,N.NiTransformInterpolator):continue
   mat=local[name].copy()
   dat=interp.data
   if dat and dat.translations.num_keys:
    keys=dat.translations.keys
    mat[:3,3]=keys[round(idx*(len(keys)-1)/72)].value.as_list()
   if dat and dat.num_rotation_keys:
    keys=dat.quaternion_keys
    q=keys[round(idx*(len(keys)-1)/72)].value
   else:q=interp.rotation
   if abs(q.w)<2:mat[:3,:3]=a.rotate(np.array([q.x,q.y,q.z]),2*np.arccos(np.clip(q.w,-1,1)))
   local[name]=mat
  local['Bip01'][1,3]=0
  if present:
   lift=np.sin(np.pi*gesture)**1.6
   axis=np.array([0.,0.,1.])
   for key,angle in [('Bip01 Spine',.21),('Bip01 Head',.65)]:
    m=a.world(local,key)
    m[:3,:3]=a.rotate(axis,angle*lift)@m[:3,:3]
    a.set_world(local,key,m)
   a.ik(local,'Bip01 L UpperArm','Bip01 L Forearm','Bip01 L Hand',
        [-21-26*lift,9+17*lift,58+31*lift],[-45,-6,59])
   a.swing(local,'Bip01 L Hand','Bip01 L Finger2',[-23-38*lift,10+19*lift,48+48*lift])
  return {name:a.world(local,name) for name in local}
 for ext in ('','_n'):texture(r'textures\landscape\pebblesdirtwasteland01'+ext+'.dds')
 data={}
 for file in files+[r'landscape\nv_rocks\nvn_rockcanyon05.nif',r'landscape\trees\yuccaanv.nif',r'landscape\rocks\cliffs\canyoncavesentrance03anv.nif']:
  for m in read(file).get_global_iterator():
   if not isinstance(m,N.NiTriBasedGeom) or m.name.lower().startswith((b'gore',b'meat',b'pipboyon')):continue
   name=m.name.decode()
   uv=np.array([(p.u,1-p.v) for p in m.data.uv_sets[0]],'f')
   key=next(p.texture_set.textures[0].decode().lower() for p in m.properties if hasattr(p,'texture_set'))
   maps=next(p.texture_set.textures for p in m.properties if hasattr(p,'texture_set'))
   for suffix,raw in zip(('normal','glow'),list(maps)[1:3]):
    if raw and any(raw.decode().lower() in z.entries for z in tex):
     datafile=texture(raw.decode().lower())
     (d/(name.replace(':','-')+suffix+'.dds')).write_bytes((d/datafile).read_bytes())
   tris=np.array(list(m.data.get_triangles()),'i')
   if m.is_skin():
    vertices=np.array([v.as_list()+[1] for v in m.data.vertices])
    motion=np.zeros((73,len(vertices),3))
    skin=m.skin_instance
    for bone,entry in zip(skin.bones,skin.data.bone_list):
     if bone is None:continue
     indices=np.array([w.index for w in entry.vertex_weights],int)
     weights=np.array([w.weight for w in entry.vertex_weights])
     inv=np.array(entry.get_transform().as_list()).T
     transforms=np.stack([frame(i)[bone.name.decode()] for i in range(73)])@inv
     motion[:,indices]+=((vertices[indices]@transforms.transpose(0,2,1))[:,:,:3]*weights[None,:,None])
   else:motion=np.array([[(v*m.get_transform()).as_list() for v in m.data.vertices]])
   data[name]=(texture(key),uv,tris,(motion/70).astype('f'))
 np.savez(d/'scene.npz',**{name+'_'+suffix:v for name,values in data.items() for suffix,v in zip(('tex','uv','tri','pos'),values)})