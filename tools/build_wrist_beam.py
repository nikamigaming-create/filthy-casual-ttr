"""Original additive world-space wrist-light cones; no game assets/collision."""
from pathlib import Path
import math,time
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
from PIL import Image
rootdir=Path(__file__).resolve().parents[1]/'build/wrist-light-assets'
m=rootdir/'meshes/FilthyCasual';t=rootdir/'textures/FilthyCasual';m.mkdir(parents=True,exist_ok=True);t.mkdir(parents=True,exist_ok=True)
# Three crossed, feathered haze ribbons in ONE shape. A continuous Gaussian
# across the beam removes hard shell silhouettes; the length fades quadratically.
# This is an authored low-cost volume approximation, not ray-marched scattering.
im=Image.new('RGBA',(256,128))
pixels=[]
for y in range(128):
 v=y/127
 near=min(1.0,v/.035)
 density=near*near*(3-2*near)*(1-v)**2
 for x in range(256):
  radius=abs(2*x/255-1)
  edge=max(0.0,min(1.0,(radius-.75)/.25))
  profile=math.exp(-(radius/.55)**2)*(1-edge*edge*(3-2*edge))
  pixels.append((255,245,220,round(12*profile*density)))
im.putdata(pixels);im.save(t/'wrist-beam.dds')

def node(name):
 n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity();return n
f=N.Data(version=0x14020007,user_version=11,user_version_2=34);f.header.endian_type=1;f.header.export_info.creator=b'Filthy Casual TTR';r=node('FCWristBeam');f.roots=[r]
for angle in range(10,91,10):
 sh=N.NiTriShape();sh.name=('FCBeam'+str(angle)).encode();sh.flags=15;sh.scale=1;sh.rotation.set_identity()
 data=N.NiTriShapeData();sh.data=data;verts=[];uv=[];tri=[]
 for plane in range(3):
  base=len(verts);a=plane*math.pi/3
  for y in (0,.04,.2,.55,1):
   rad=.001+y*math.tan(math.radians(angle/2))
   for sign in (-1,1):
    verts.append((sign*rad*math.cos(a),y,sign*rad*math.sin(a)));uv.append(((sign+1)/2,y))
  for ring in range(4):
   a=base+ring*2;b=a+2
   tri.extend([(a,b,a+1),(a+1,b,b+1),(a+1,b,a),(b+1,b,a+1)])
 data.num_vertices=len(verts);data.has_vertices=True;data.vertices.update_size();data.num_uv_sets=1;data.uv_sets.update_size()
 for v,p,u,q in zip(data.vertices,verts,data.uv_sets[0],uv):v.x,v.y,v.z=p;u.u,u.v=q
 data.set_triangles(tri);data.update_center_radius()
 mat=N.NiMaterialProperty();mat.alpha=1;mat.emissive_color.r=mat.emissive_color.g=mat.emissive_color.b=1
 shader=N.BSShaderNoLightingProperty();shader.shader_type=33;shader.shader_flags.sf_z_buffer_test=1;shader.shader_flags_2.sf_2_z_buffer_write=0;shader.shader_flags_2.sf_2_no_fade=1;shader.file_name=b'textures\\FilthyCasual\\wrist-beam.dds';shader.falloff_start_opacity=shader.falloff_stop_opacity=1
 alpha=N.NiAlphaProperty();alpha.flags=13
 sh.add_property(mat);sh.add_property(shader);sh.add_property(alpha);r.add_child(sh)
from wrist_lamp_mesh import add_lamp
add_lamp(r,node,t)
with (m/'wrist-beam.nif').open('wb') as out:f.write(out)
print(rootdir)

