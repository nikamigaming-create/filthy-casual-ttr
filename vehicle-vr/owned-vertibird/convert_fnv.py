"""Private owned-asset conversion. Output contains Fallout 4 data: NEVER distribute."""
from pathlib import Path
import json,time,math,hashlib,io,struct
import numpy as np
from PIL import Image
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
ROOT=Path(__file__).resolve().parents[2]/'work/vertibird/fo4'
OUT=ROOT/'converted';TEX=OUT/'textures/FilthyCasual/OwnedVertibird';TEX.mkdir(parents=True,exist_ok=True)
g=json.loads((ROOT/'geometry.json').read_text())
def dds_mips(im,path):
 buffers=[]
 while True:
  b=io.BytesIO();im.save(b,format='DDS',pixel_format='DXT5');buffers.append(b.getvalue())
  if im.width==1 and im.height==1:break
  im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.Resampling.LANCZOS)
 h=bytearray(buffers[0][:128]);struct.pack_into('<I',h,8,struct.unpack_from('<I',h,8)[0]|0x20000);struct.pack_into('<I',h,28,len(buffers));struct.pack_into('<I',h,108,0x401008)
 path.write_bytes(h+b''.join(b[128:] for b in buffers))
converted={}
for m in g['meshes']:
 for slot in ['Diffuse','Normal']:
  rel=m['textures'].get(slot)
  if not rel or rel in converted:continue
  p=ROOT/'Data/textures'/rel.lower();im=Image.open(p).convert('RGBA')
  if slot=='Normal':
   a=np.array(im);xy=a[:,:,:2].astype(float)/127.5-1;a[:,:,2]=np.clip((np.sqrt(np.maximum(0,1-(xy*xy).sum(axis=2)))+1)*127.5,0,255).astype('uint8')
   spec=m['textures'].get('Specular',m['textures'].get('EnvMapMask'))
   a[:,:,3]=np.array(Image.open(ROOT/'Data/textures'/spec.lower()).convert('RGB'))[:,:,0] if spec else 32
   im=Image.fromarray(a)
  dst=TEX/p.name;dds_mips(im,dst);converted[rel]='textures\\FilthyCasual\\OwnedVertibird\\'+p.name

def node(name):
 n=N.NiNode();n.name=name.encode();n.flags=14;n.scale=1;n.rotation.set_identity();return n

def color(dst,v):dst.r,dst.g,dst.b=v

d=N.Data(version=0x14020007,user_version=11,user_version_2=34);d.header.endian_type=1;d.header.export_info.creator=b'Local owned-asset import';d.header.export_info.export_info_1=b'Fallout4 VR Vertibird - PRIVATE'
root=node('FCOwnedVertibird');d.roots=[root];root.translation.z=254
for m in g['meshes']:
 sh=N.NiTriShape();sh.name=m['name'].encode();sh.flags=14;sh.scale=1;sh.rotation.set_identity();dat=N.NiTriShapeData();sh.data=dat
 dat.num_vertices=len(m['vertices']);dat.has_vertices=True;dat.vertices.update_size()
 for dst,p in zip(dat.vertices,m['vertices']):dst.x,dst.y,dst.z=p
 dat.has_normals=True;dat.normals.update_size()
 for dst,p in zip(dat.normals,m['normals']):dst.x,dst.y,dst.z=p
 dat.num_uv_sets=1;dat.uv_sets.update_size()
 for dst,p in zip(dat.uv_sets[0],m['uvs']):dst.u,dst.v=p
 dat.set_triangles(m['triangles']);dat.update_center_radius();sh.update_tangent_space()
 mat=N.NiMaterialProperty();mat.name=m['shader'].encode();mat.alpha=.12 if 'Glass' in m['shader'] else 1;mat.glossiness=18
 color(mat.ambient_color,(1,1,1));color(mat.diffuse_color,(1,1,1));color(mat.specular_color,(.25,.25,.25));color(mat.emissive_color,(0,0,0));sh.add_property(mat)
 shader=N.BSShaderPPLightingProperty();shader.shader_type=1;shader.smooth=1;shader.shader_flags.sf_specular=1;shader.shader_flags.sf_z_buffer_test=1;shader.shader_flags_2.sf_2_z_buffer_write=0 if 'Glass' in m['shader'] else 1
 ts=N.BSShaderTextureSet();ts.num_textures=6;ts.textures.update_size();ts.textures[0]=converted[m['textures']['Diffuse']].encode();ts.textures[1]=converted[m['textures']['Normal']].encode();shader.texture_set=ts;sh.add_property(shader)
 if m['flags2']&16:
  st=N.NiStencilProperty();st.flags=19840;st.draw_mode=3;sh.add_property(st)
 if 'Glass' in m['shader']:
  a=N.NiAlphaProperty();a.flags=4845;a.threshold=0;sh.add_property(a)
 root.add_child(sh)
path=OUT/'vertibird.nif'
with path.open('wb') as f:d.write(f)
check=N.Data()
with path.open('rb') as f:check.read(f)
assert len([b for b in check.get_global_iterator() if isinstance(b,N.NiTriShape)])==7
(ROOT/'conversion.json').write_text(json.dumps({'source':'Fallout 4 VR locally owned Vertibird01.nif','source_sha256':hashlib.sha256((ROOT/'Data/meshes/vehicles/vertibird/vertibird01.nif').read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'shapes':7,'vertices':sum(len(s['vertices']) for s in g['meshes']),'triangles':sum(len(s['triangles']) for s in g['meshes']),'private_only':True,'pilot_eye':[56,308,520],'pilot_anchor':[56,436,443]},indent=2))
print(path)
