"""Own Pool VATS annotation geometry; no game or third-party assets read."""
from pathlib import Path
import math,time
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'build/pool-vr/planner-assets';M=O/'meshes/FilthyCasual';T=O/'textures/FilthyCasual/PoolVATS'
M.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
for name,color in [('cue',(90,255,135,255)),('object',(255,202,85,255)),('scratch',(255,70,65,255))]:Image.new('RGBA',(4,4),color).save(T/(name+'.dds'))
im=Image.new('RGBA',(1024,320),(8,24,16,255));d=ImageDraw.Draw(im);d.rectangle((3,3,1020,316),outline=(90,255,135),width=4)
for text,y,size in [('POOL V.A.T.S.  |  TARGETING ASSIST',24,46),('Point + left trigger / X: select a ball',124,42),('A: execute plan   |   Release / B: cancel',218,42)]:d.text((512,y),text,anchor='mt',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size),fill=(159,255,176))
im.save(T/'card.dds')
for label in [f'ball-{i}' for i in range(1,16)]+['search','ready','no-route','planning']:
 text=(label.replace('ball-','BALL ').upper() if label.startswith('ball-') else {'search':'SELECT A BALL','ready':'SHOT QUEUED / A: EXECUTE','no-route':'NO CLEAR ROUTE','planning':'CALCULATING ROUTE...'}[label])
 im=Image.new('RGBA',(768,128),(8,24,16,255));d=ImageDraw.Draw(im);d.rectangle((2,2,765,125),outline=(90,255,135),width=3);d.text((384,25),text,anchor='mt',font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',42),fill=(159,255,176));im.save(T/(label+'.dds'))
def node(name):
 n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity();return n
def shape(name,verts,tris,uv,texture):
 s=N.NiTriShape();s.name=name.encode();s.flags=14;s.scale=1;s.rotation.set_identity()
 a=N.NiTriShapeData();s.data=a;a.num_vertices=len(verts);a.has_vertices=True;a.vertices.update_size();a.has_normals=True;a.normals.update_size();a.num_uv_sets=1;a.uv_sets.update_size()
 for p,v,n,t,u in zip(a.vertices,verts,a.normals,a.uv_sets[0],uv):p.x,p.y,p.z=v;n.x,n.y,n.z=0,0,1;t.u,t.v=u
 a.set_triangles(tris);a.update_center_radius();s.update_tangent_space()
 mat=N.NiMaterialProperty();mat.alpha=1
 for color in (mat.diffuse_color,mat.ambient_color,mat.specular_color):color.r=color.g=color.b=0
 mat.emissive_color.r=mat.emissive_color.g=mat.emissive_color.b=1
 mat.glossiness=0
 # Unlit UI shader: avoid scene/muzzle lights bleaching the instruction card.
 # Niftools BSShaderType SHADER_NOLIGHTING=33; use its matching property class.
 shader=N.BSShaderNoLightingProperty();shader.shader_type=33
 shader.shader_flags.sf_z_buffer_test=1;shader.shader_flags_2.sf_2_z_buffer_write=1;shader.shader_flags_2.sf_2_no_fade=1
 shader.file_name=('textures\\FilthyCasual\\PoolVATS\\'+texture+'.dds').encode()
 shader.falloff_start_opacity=shader.falloff_stop_opacity=1

 s.add_property(mat);s.add_property(shader);return s

f=N.Data(version=0x14020007,user_version=11,user_version_2=34);f.header.endian_type=1;f.header.export_info.creator=b'Nikami';root=node('FCP_Plan');f.roots=[root]
verts=[(x,y,z) for x in (0.,1.) for y,z in ((-.005,-.005),(.005,-.005),(.005,.005),(-.005,.005))]
tris=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
for color in ('cue','object','scratch'):
 for i in range(128 if color=='object' else 64):
  parent=node(f'FCP_{color}_{i}');root.add_child(parent);parent.add_child(shape('Line',verts,tris,[(0,0)]*8,color))
parent=node('FCP_Card');root.add_child(parent);parent.add_child(shape('Card',[(-22,-6.875,0),(22,-6.875,0),(22,6.875,0),(-22,6.875,0)],[(0,1,2),(0,2,3),(2,1,0),(3,2,0)],[(0,1),(1,1),(1,0),(0,0)],'card'))
# Classic corner brackets around each actual ball, with a stronger selected box.
def bars_shape(name,segments,texture):
 vs=[];ts=[]
 for a,b in segments:
  dx=b[0]-a[0];dy=b[1]-a[1];length=math.hypot(dx,dy);px=-dy/length*.11;py=dx/length*.11;k=len(vs)
  vs.extend([(a[0]+px,a[1]+py,0),(b[0]+px,b[1]+py,0),(b[0]-px,b[1]-py,0),(a[0]-px,a[1]-py,0)]);ts.extend([(k,k+1,k+2),(k,k+2,k+3),(k+2,k+1,k),(k+3,k+2,k)])
 return shape(name,vs,ts,[(0,0)]*len(vs),texture)
segments=[]
for x in (-3.4,3.4):
 for y in (-3.4,3.4):
  segments += [((x,y),(x-math.copysign(1.6,x),y)),((x,y),(x,y-math.copysign(1.6,y)))]
for i in range(16):
 n=node(f'FCP_Ball_{i}');root.add_child(n);n.add_child(bars_shape('Bracket',segments,'cue'))
 n=node(f'FCP_Selected_{i}');root.add_child(n);n.add_child(bars_shape('Selected',[((-3.8,-3.8),(3.8,-3.8)),((3.8,-3.8),(3.8,3.8)),((3.8,3.8),(-3.8,3.8)),((-3.8,3.8),(-3.8,-3.8))],'object'))
for label in [f'ball-{i}' for i in range(1,16)]+['search','ready','no-route','planning']:
 n=node('FCP_Label_'+label);root.add_child(n);n.add_child(shape('Label',[(-12,-2,0),(12,-2,0),(12,2,0),(-12,2,0)],[(0,1,2),(0,2,3),(2,1,0),(3,2,0)],[(0,1),(1,1),(1,0),(0,0)],label))
with (M/'pool-vats.nif').open('wb') as stream:f.write(stream)
print('Built original Pool VATS paths and instruction card, no collision or owned assets.')
