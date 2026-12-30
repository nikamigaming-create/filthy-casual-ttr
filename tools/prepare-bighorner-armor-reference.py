from pathlib import Path
import sys,io,json,time
from PIL import Image
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
r=Path(r'D:/code/ttwvr-seated-controls');sys.path.insert(0,str(r/'vehicle-vr'));from owned_assets import read_asset
out=r/'work/bighorner/owned-materials';out.mkdir(exist_ok=True)
game=r'D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data'
# Private fitting inputs are extracted locally; none are distributed.
for filename in ('nvbighorner.nif','skeleton.nif'):
 (r/'work/bighorner'/filename).write_bytes(read_asset(game,'meshes/creatures/nvbighorner/'+filename))
body=N.Data();body.read((r/'work/bighorner/nvbighorner.nif').open('rb'))
shape=next(x for x in body.get_global_iterator() if isinstance(x,N.NiTriShape))
import numpy as np
matrix=np.array(shape.get_transform(body.roots[0]).as_list())
vertices=(np.array([[p.x,p.y,p.z,1] for p in shape.data.vertices])@matrix)[:,:3].tolist()
(r/'work/bighorner/reference.json').write_text(json.dumps([dict(name=shape.name.decode(),vertices=vertices,faces=[list(x) for x in shape.data.get_triangles()])]))
weights={bone.name.decode():{str(v.index):v.weight for v in shape.skin_instance.data.bone_list[i].vertex_weights} for i,bone in enumerate(shape.skin_instance.bones)}
(r/'work/bighorner/weights.json').write_text(json.dumps(weights))
materials={}
for key,path in [('fo_leather','meshes/armor/leatherarmor/m/outfitm.nif'),('fo_metal','meshes/armor/metalarmor/m/oufitm.nif'),('fo_power','meshes/armor/powerarmor/powerarmorcomplete.nif')]:
 payload=read_asset(game,path);(out/(key+'.nif')).write_bytes(payload);d=N.Data();d.read(io.BytesIO(payload))
 textures=[]
 for n in d.get_global_iterator():
  if isinstance(n,N.BSShaderTextureSet):
   pp=[n.textures[i].decode(errors='replace') for i in range(min(2,len(n.textures))) ]
   if pp not in textures:textures.append(pp)
 print(key,textures)
 pp=next(pp for pp in textures if len(pp)>1 and '/armor/' in pp[0].replace('\\','/').lower());materials[key]={'diffuse':pp[0],'normal':pp[1],'referenceMesh':path}
 for kind,tex in zip(['diffuse','normal'],pp):
  tex=tex.replace('\\','/');tex=tex if tex.lower().startswith('textures/') else 'textures/'+tex
  Image.open(io.BytesIO(read_asset(game,tex))).save(out/(key+'_'+kind+'.png'))
(out/'materials.json').write_text(json.dumps(materials,indent=2))
d=N.Data();d.read((r/'work/bighorner/skeleton.nif').open('rb'))
(r/'work/bighorner/bones.json').write_text(json.dumps({n.name.decode(errors='replace'):n.get_transform(d.roots[0]).as_list() for n in d.get_global_iterator() if isinstance(n,N.NiNode) and n.name.startswith(b'Bip')}))

import runpy
runpy.run_path(str(r/"tools/prepare-bighorner-preview.py"))
