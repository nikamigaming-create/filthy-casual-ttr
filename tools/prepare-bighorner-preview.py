from pathlib import Path
import io,json,sys,time
import numpy as np
from PIL import Image
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
r=Path(r'D:/code/ttwvr-seated-controls');sys.path.insert(0,str(r/'vehicle-vr'));from owned_assets import read_asset
game=Path(r'D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data')
d=N.Data();d.read((r/'work/bighorner/nvbighorner.nif').open('rb'))
out=[]
for n in d.get_global_iterator():
 if not isinstance(n,N.NiTriShape):continue
 mat=np.array(n.get_transform(d.roots[0]).as_list());v=np.array([[p.x,p.y,p.z,1] for p in n.data.vertices])@mat
 tex=next((p.texture_set for p in n.properties if isinstance(p,N.BSShaderPPLightingProperty)),None)
 path=tex.textures[0].decode() if tex else ''
 if path:
  rel=path.replace('\\','/');rel=rel if rel.lower().startswith('textures/') else 'textures/'+rel
  png=r/'work/bighorner/owned-materials'/('body-'+str(len(out))+'.png');Image.open(io.BytesIO(read_asset(game,rel))).save(png)
 out.append(dict(name=n.name.decode(),vertices=v[:,:3].tolist(),faces=[list(f) for f in n.data.get_triangles()],uvs=[[p.u,1-p.v] for p in n.data.uv_sets[0]],texture=str(png)))
(r/'work/bighorner/body-preview.json').write_text(json.dumps(out))
print([(x['name'],len(x['vertices']),x['texture']) for x in out])
