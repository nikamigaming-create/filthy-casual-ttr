"""Original wrist lamp and flexible coiled power lead; no flat mounting plate."""
import math,random
from PIL import Image
from pyffi.formats.nif import NifFormat as N

def add_lamp(root,node,texdir):
 rng=random.Random(23)
 for name,col in [('lamp-olive',(73,77,57)),('lamp-steel',(98,102,100)),('lamp-rubber',(26,28,25)),('lamp-lens',(213,223,196))]:
  im=Image.new('RGBA',(128,128));pixels=[]
  for y in range(128):
   for x in range(128):
    k=rng.uniform(.85,1.13)
    if (y%29<2 and x%43<24) or (x%61==0):k=1.45
    pixels.append(tuple(min(255,int(v*k)) for v in col)+(255,))
  im.putdata(pixels);im.save(texdir/(name+'.dds'))
 Image.new('RGBA',(4,4),(128,128,255,45)).save(texdir/'lamp-flat_n.dds')
 gear=node('FCLampGear');root.add_child(gear);base=node('FCLampMount');root.add_child(base);part_parent=gear
 def mesh(name,verts,tris,mat):
  sh=N.NiTriShape();sh.name=name.encode();sh.flags=14;sh.scale=1;sh.rotation.set_identity()
  d=N.NiTriShapeData();sh.data=d;d.num_vertices=len(verts);d.has_vertices=True;d.vertices.update_size();d.has_normals=True;d.normals.update_size();d.num_uv_sets=1;d.uv_sets.update_size()
  normals=[[0.,0.,0.] for _ in verts]
  for a,b,c in tris:
   u=[verts[b][i]-verts[a][i] for i in range(3)];v=[verts[c][i]-verts[a][i] for i in range(3)]
   n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
   for ix in (a,b,c):
    for j in range(3):normals[ix][j]+=n[j]
  for i,(v,p,n,uv) in enumerate(zip(d.vertices,verts,d.normals,d.uv_sets[0])):
   v.x,v.y,v.z=p;length=math.sqrt(sum(q*q for q in normals[i])) or 1;n.x,n.y,n.z=[q/length for q in normals[i]];uv.u=(p[0]+p[2])*.2;uv.v=p[1]*.18
  d.set_triangles(tris);d.update_center_radius();sh.update_tangent_space()
  prop=N.NiMaterialProperty();prop.alpha=1;prop.glossiness=7
  for c in (prop.ambient_color,prop.diffuse_color):c.r=c.g=c.b=1
  prop.specular_color.r=prop.specular_color.g=prop.specular_color.b=.10
  if mat=='lamp-lens':prop.emissive_color.r=.3;prop.emissive_color.g=.32;prop.emissive_color.b=.24
  shader=N.BSShaderPPLightingProperty();shader.shader_type=1;shader.smooth=1;shader.shader_flags.sf_specular=1;shader.shader_flags.sf_z_buffer_test=1;shader.shader_flags_2.sf_2_z_buffer_write=1
  ts=N.BSShaderTextureSet();ts.num_textures=6;ts.textures.update_size();ts.textures[0]=('textures\\FilthyCasual\\'+mat+'.dds').encode();ts.textures[1]=b'textures\\FilthyCasual\\lamp-flat_n.dds';shader.texture_set=ts
  sh.add_property(prop);sh.add_property(shader);part_parent.add_child(sh)
 import json
 from pathlib import Path
 geometry=json.loads((Path(__file__).resolve().parents[1]/'assets/wrist-lamp/geometry.json').read_text())
 for m in geometry:
  if m['group']!='head':continue
  part_parent=gear
  mesh(m['name'],m['vertices'],m['faces'],m['material'])
 # Knuckle-mounted housing only; the coiled power lead remains attached.
 def cylinder(name,radius,length,parent,mat):
  nonlocal part_parent
  part_parent=parent;n=10
  v=[(radius*math.cos(i*math.tau/n),radius*math.sin(i*math.tau/n),z) for z in (0,length) for i in range(n)]
  tri=[]
  for i in range(n):j=(i+1)%n;tri.extend([(i,j,n+i),(j,n+j,n+i)])
  tri.extend((0,i+1,i) for i in range(1,n-1));tri.extend((n,n+i,n+i+1) for i in range(1,n-1))
  mesh(name,v,tri,mat)
 cylinder('Power socket collar',.23,.16,base,'lamp-steel')
 cylinder('Power socket boot',.17,.65,base,'lamp-rubber')
 # Molded ribs mark the fixed plug end. They sit on the boot, ahead of the coil.
 for i in range(3):
  rib=node(f'Power socket rib {i+1}');base.add_child(rib)
  rib.translation.z=.25+i*.115
  cylinder(f'Rubber plug grip {i+1}',.188,.048,rib,'lamp-rubber')
 for i in range(64):
  seg=node('FCLampCable%02d'%i);root.add_child(seg)
  cylinder('Cable rubber %02d'%i,.09,1,seg,'lamp-rubber')
 plug=node('FCLampPlug');root.add_child(plug)
 cylinder('Lamp strain relief',.22,1,plug,'lamp-rubber')
 return gear

