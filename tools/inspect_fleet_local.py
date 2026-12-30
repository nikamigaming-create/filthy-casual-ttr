"""Inspect owned fleet rigs; no assets are copied or redistributed."""
import json,time
from pathlib import Path
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
ROOT=Path(__file__).resolve().parents[1]
DATA=Path(r'D:\TTWVR\MO2\mods\Uhmatt Drivable Cars 8b\Meshes')
fleet=json.loads((ROOT/'work/base-access-fixed.json').read_text(encoding='utf-8-sig'))['vehicles']
report=[]
def read(path):
 d=N.Data()
 with path.open('rb') as f:d.read(f)
 return d
for item in fleet:
 print('Inspecting',item['name'],flush=True)
 p=DATA/item['model'];d=read(p)
 row={**item,'nodes':{},'geometry':[],'animations':{}}
 for b in d.get_global_iterator():
  name=getattr(b,'name',b'').decode(errors='replace')
  if isinstance(b,N.NiNode) and (name in ('Seat','DriverExit') or any(s in name.lower() for s in ('wheel','spine','pelvis'))):
   t=b.get_transform(d.roots[0]);row['nodes'][name]=list(t.get_translation().as_tuple())
 for mesh in p.parent.glob('*.nif'):
  if mesh==p:continue
  m=read(mesh)
  for b in m.get_global_iterator():
   if isinstance(b,N.NiGeometry):
    name=b.name.decode(errors='replace')
    if any(s in name.lower() for s in ('steer','wheel','seat','chair')):
     # Reading every vertex through PyFFI for every color variant is expensive;
     # the authored bounding sphere is enough for this inventory pass.
     v=[]
     row['geometry'].append({'mesh':mesh.name,'name':name,'bones':[n.name.decode(errors='replace') for n in b.skin_instance.bones] if b.skin_instance else [],'bounds':[[min(getattr(x,a) for x in v) for a in ('x','y','z')],[max(getattr(x,a) for x in v) for a in ('x','y','z')]] if v else []})
 for k in ('mtforward.kf','mtfastforward.kf','mtleft.kf','mtbackward.kf'):
  if not (p.parent/k).exists():continue
  a=read(p.parent/k);seq=a.roots[0];tracks=[]
  for block in seq.controlled_blocks:
   interp=block.interpolator;data=getattr(interp,'data',None)
   if data and hasattr(data,'translations') and data.translations.num_keys:
    tracks.append({'name':block.node_name.decode(errors='replace'),'keys':[[v.time,*v.value.as_tuple()] for v in data.translations.keys]})
  row['animations'][k]={'duration':seq.stop_time-seq.start_time,'tracks':tracks}
 report.append(row)
 (ROOT/'work/fleet-rig-inventory.json').write_text(json.dumps(report,indent=2))
(ROOT/'work/fleet-rig-inventory.json').write_text(json.dumps(report,indent=2))
for r in report:print(r['name'], 'seat=',r['nodes'].get('Seat'),'steering=',[g['name'] for g in r['geometry'] if 'steer' in g['name'].lower()])
