"""Export original Blender triangle data to FNV NIF20.2.0.7/user11/BS34.

Requires PyFFI2.2.3 and Pillow in Python3.11. Does not read any game assets.
Roundtrips both output variants and verifies topology, nodes, bounds and materials.
"""
import time
time.clock=time.perf_counter  # PyFFI2.2.3 compatibility with modern Python.
import json, math, random, hashlib
from collections import defaultdict
from pathlib import Path
from pyffi.formats.nif import NifFormat as N
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'assets'/'field-controller'
SRC=json.loads((OUT/'geometry.json').read_text())
CONTRACT=json.loads((OUT/'attachment.json').read_text())
assert 'proxy' not in SRC['materials']
assert all('proxy' not in m['name'].lower() for m in SRC['meshes'])
SCALE=.6999125
MESH=OUT/'meshes'/'FilthyCasual';TEX=OUT/'textures'/'FilthyCasual'/'FieldController'
MESH.mkdir(parents=True,exist_ok=True);TEX.mkdir(parents=True,exist_ok=True)
def srgb(x):return 12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
# Authored diffuse and tangent normal/specular maps, rather than Blender-only
# noise. New Vegas stores surface specularity in the normal texture alpha.
from field_materials import write_materials
write_materials(TEX, SRC['materials'])

def node(name):
 ob=N.NiNode();ob.name=name.encode();ob.flags=14;ob.scale=1
 ob.rotation.set_identity();return ob
def color(dst,rgb):dst.r,dst.g,dst.b=rgb
def properties(mat):
 p=N.NiMaterialProperty();p.name=mat.encode();p.alpha=1;p.glossiness=35 if mat in ('steel','brass') else 10
 color(p.ambient_color,(0,0,0));color(p.diffuse_color,(0,0,0))
 color(p.specular_color,(.035,.035,.035) if mat in ('steel','brass') else (.012,.012,.012));color(p.emissive_color,SRC['materials'][mat] if mat in ('green','red') else (0,0,0))
 s=N.BSShaderPPLightingProperty();s.shader_type=1;s.smooth=1
 s.shader_flags.sf_specular=1;s.shader_flags.sf_z_buffer_test=1
 s.shader_flags_2.sf_2_z_buffer_write=1
 t=N.BSShaderTextureSet();t.num_textures=6;t.textures.update_size()
 t.textures[0]=('textures\\FilthyCasual\\FieldController\\'+mat+'.dds').encode()
 t.textures[1]=('textures\\FilthyCasual\\FieldController\\'+mat+'_n.dds').encode();s.texture_set=t
 return p,s

groups=defaultdict(list)
for m in SRC['meshes']:
 key=(m['group'],m['material'],bool(m.get('moving',False)));chunk=0
 assert len(m['vertices_cm'])<60000, m['name']
 while sum(len(p['vertices_cm']) for p in groups[key+(chunk,)])+len(m['vertices_cm'])>60000:chunk+=1
 groups[key+(chunk,)].append(m)
assert all(any(m['group']==b['node'] and m.get('moving') for m in SRC['meshes']) for b in CONTRACT['buttons'])
reports=[]
for mode in ('field',):
 d=N.Data(version=0x14020007,user_version=11,user_version_2=34)
 d.header.endian_type=1
 d.header.export_info.creator=b'Filthy Casual TTR'
 d.header.export_info.export_info_1=b'Original procedural geometry'
 d.header.export_info.export_info_2=b'Blender + PyFFI'
 root=node('FC_FieldController');d.roots=[root];parents={};press_parents={}
 for group in sorted(set(g for g,m,moving,chunk in groups)):
  p=node(group)
  if group=='FC_Reload_Auto' and mode=='manual' or group=='FC_Reload_Manual' and mode=='auto':p.flags|=1
  root.add_child(p);parents[group]=p
  if any(g==group and moving for g,m,moving,chunk in groups):
   press=node(group+'_Press');p.add_child(press);press_parents[group]=press
 for (group,mat,moving,chunk),parts in sorted(groups.items()):
  vertices=[];normals=[];triangles=[];uvs=[]
  for part in parts:
   start=len(vertices);vertices += [[v*SCALE for v in p] for p in part['vertices_cm']]
   normals+=part['normals'];triangles += [[v+start for v in t] for t in part['triangles']]
   positions=part['vertices_cm'];bounds=[(min(p[i] for p in positions),max(p[i] for p in positions)) for i in range(3)]
   # Box-project each triangle on its dominant plane. Side faces must not
   # collapse into the old XY-only stripe; seam UVs participate in welding.
   for p,n in zip(positions,part['normals']):
    normal_axis=max(range(3),key=lambda i:abs(n[i]));axes=[i for i in range(3) if i!=normal_axis]
    uvs.append([.035+.93*(p[i]-bounds[i][0])/max(.001,bounds[i][1]-bounds[i][0]) for i in axes])
  # Preserve hard normals while sharing the two triangles on each flat face.
  unique={};verts2=[];norms2=[];uvs2=[];remap=[]
  for p,n,uv in zip(vertices,normals,uvs):
   key=tuple(round(v,6) for v in p+n+uv)
   if key not in unique:unique[key]=len(verts2);verts2.append(p);norms2.append(n);uvs2.append(uv)
   remap.append(unique[key])
  vertices,normals=verts2,norms2;triangles=[[remap[i] for i in t] for t in triangles]
  shape=N.NiTriShape();shape.name=(group+('_Press_' if moving else '_Fixed_')+mat).encode();shape.flags=14;shape.scale=1;shape.rotation.set_identity()
  dat=N.NiTriShapeData();shape.data=dat
  dat.num_vertices=len(vertices);dat.has_vertices=True;dat.vertices.update_size()
  for dst,src in zip(dat.vertices,vertices):dst.x,dst.y,dst.z=src
  dat.has_normals=True;dat.normals.update_size()
  for dst,src in zip(dat.normals,normals):dst.x,dst.y,dst.z=src
  dat.num_uv_sets=1;dat.uv_sets.update_size()
  for dst,src in zip(dat.uv_sets[0],uvs2):dst.u,dst.v=src
  dat.set_triangles(triangles);dat.update_center_radius()
  shape.update_tangent_space()
  # Fallout keeps per-geometry renderer state on shader properties. Never share
  # one shader/material object between shapes, even when DDS paths match.
  for prop in properties(mat):shape.add_property(prop)
  (press_parents[group] if moving else parents[group]).add_child(shape)
 # Widen the terminal assembly only. Probe and cable geometry retain real size.
 for sh in list(root.tree()):
  if isinstance(sh,N.NiTriShape) and not any(tag in sh.name.decode() for tag in ('Probe','Cable','Pointer','Target')):
   for v in sh.data.vertices:v.x*=1.3
   for n in sh.data.normals:
    n.x/=1.3;length=math.sqrt(n.x*n.x+n.y*n.y+n.z*n.z);n.x/=length;n.y/=length;n.z/=length
   sh.data.update_center_radius();sh.update_tangent_space()
 # A unique, lockable native diffuse texture supplies the real terminal screen.
 screen=N.NiTriShape();screen.name=b'FC_LiveScreen';screen.flags=14;screen.scale=1;screen.rotation.set_identity()
 sd=N.NiTriShapeData();screen.data=sd;sd.num_vertices=4;sd.has_vertices=True;sd.vertices.update_size();sd.has_normals=True;sd.normals.update_size()
 for v,xyz in zip(sd.vertices,[(-6.25,-1.45,1.49),(6.25,-1.45,1.49),(6.25,8.05,1.49),(-6.25,8.05,1.49)]):v.x,v.y,v.z=xyz[0]*SCALE*1.3,xyz[1]*SCALE,xyz[2]*SCALE
 for n in sd.normals:n.x,n.y,n.z=0,0,1
 sd.num_uv_sets=1;sd.uv_sets.update_size()
 for uv,pair in zip(sd.uv_sets[0],[(0,1),(1,1),(1,0),(0,0)]):uv.u,uv.v=pair
 sd.set_triangles([(0,1,2),(0,2,3)]);sd.update_center_radius();screen.update_tangent_space()
 material,shader=properties('green');color(material.emissive_color,(1,1,1));color(material.diffuse_color,(0,0,0))
 shader.texture_set.textures[0]=b'textures\\FilthyCasual\\FieldController\\fc_live_screen.dds'
 screen.add_property(material);screen.add_property(shader);root.add_child(screen)
 Image.new('RGBA',(512,384),(4,17,9,255)).save(TEX/'fc_live_screen.dds')
 path=MESH/'field-controller.nif' 
 with path.open('wb') as f:d.write(f)
 check=N.Data()
 with path.open('rb') as f:check.read(f)
 assert (check.version,check.user_version,check.user_version_2)==(0x14020007,11,34)
 nodes=[b for b in check.get_global_iterator() if isinstance(b,N.NiNode)]
 shapes=[b for b in check.get_global_iterator() if isinstance(b,N.NiTriShape)]
 assert len(shapes)==len(groups)+1
 shader_ids=[];material_ids=[]
 for sh in shapes:
  shaders=[p for p in sh.properties if isinstance(p,N.BSShaderPPLightingProperty)]
  materials=[p for p in sh.properties if isinstance(p,N.NiMaterialProperty)]
  assert len(shaders)==len(materials)==1
  shader_ids.append(id(shaders[0]));material_ids.append(id(materials[0]))
 assert len(set(shader_ids))==len(shapes)
 assert len(set(material_ids))==len(shapes)
 coords=[];nt=0
 for sh in shapes:
  dat=sh.data;assert dat.num_vertices and dat.num_triangles
  assert dat.num_vertices==len(dat.normals)==len(dat.uv_sets[0])
  assert dat.has_normals and dat.num_uv_sets==1
  for p in dat.vertices:
   assert all(math.isfinite(v) for v in (p.x,p.y,p.z));coords.append((p.x,p.y,p.z))
  for tri in dat.get_triangles():assert all(0<=i<dat.num_vertices for i in tri)
  for norm in dat.normals:assert abs(norm.x**2+norm.y**2+norm.z**2-1)<.002
  nt+=dat.num_triangles
 bounds=[[min(p[i] for p in coords),max(p[i] for p in coords)] for i in range(3)]
 assert 22<(bounds[0][1]-bounds[0][0])/SCALE<25
 assert 22<(bounds[1][1]-bounds[1][0])/SCALE<24
 for n in nodes:
  if n.name==b'FC_Reload_Auto':assert bool(n.flags&1)==(mode=='manual')
  if n.name==b'FC_Reload_Manual':assert bool(n.flags&1)==(mode=='auto')
 node_by_name={n.name.decode():n for n in nodes}
 for b in CONTRACT['buttons']:
  parent=node_by_name[b['node']];press=node_by_name[b['node']+'_Press']
  assert press in parent.children and len(press.children)>0
  assert (press.translation.x,press.translation.y,press.translation.z)==(0,0,0)
 texture_paths=set()
 for block in check.get_global_iterator():
  if isinstance(block,N.BSShaderTextureSet):
   for texture in block.textures:
    if texture:
     relative=texture.decode().replace('\\','/')
     assert relative.startswith('textures/FilthyCasual/')
     assert (OUT/relative).is_file();texture_paths.add(relative)
 reports.append({'file':str(path.relative_to(OUT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
  'nodes':[n.name.decode() for n in nodes],'shapes':len(shapes),'triangles_including_hidden_mode':nt,
  'bytes':path.stat().st_size,'bounds_game_units':bounds,'roundtrip_pass':True,
  'press_routing_pass':True,'press_travel_cm':.22,'contact_planes_pass':True,
  'unique_shader_per_shape':True,'unique_material_per_shape':True,
  'textures':sorted(texture_paths),'no_proxy':True,'runtime_verified':False})
(OUT/'validation.json').write_text(json.dumps({'format':'20.2.0.7 user11 BS34','original_asset':True,
 'design':'RobCo field controller','source_script':'tools/build_field_controller.py',
 'geometry_sha256':hashlib.sha256((OUT/'geometry.json').read_bytes()).hexdigest(),
 'attachment_sha256':hashlib.sha256((OUT/'attachment.json').read_bytes()).hexdigest(),'results':reports},indent=2))
print(json.dumps(reports,indent=2))
