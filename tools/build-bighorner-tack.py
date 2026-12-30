import json,time,struct,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter,ImageDraw
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
R=Path(r'D:/code/ttwvr-seated-controls');A=R/'assets/bighorner-tack';O=R/'build/bighorner-tack';M=O/'Meshes/FilthyCasual/Bighorner';T=O/'Textures/FilthyCasual/Bighorner'
M.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
g=json.loads((A/'geometry.json').read_text())
# The authored meshes alone go into NIFs. No reference animal geometry.
colors={'leather':(72,43,25),'edge':(94,63,38),'blanket':(74,77,48),'steel':(75,78,74),'olive':(59,65,40),'rust':(71,48,32),'brass':(105,86,54),'stitch':(121,101,72)}
(A/'materials').mkdir(exist_ok=True)
for name,rgb in colors.items():
 rng=np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8],'little'));s=512
 def noise(n):return np.asarray(Image.fromarray(rng.integers(0,255,(n,n),dtype=np.uint8)).resize((s,s),Image.Resampling.BICUBIC),float)/255
 broad=noise(8);grain=noise(150);fine=rng.random((s,s));factor=.88+.18*broad+.055*grain+.025*fine
 if name=='blanket':factor+=.035*np.sin(np.indices((s,s))[0]*2.5)*np.sin(np.indices((s,s))[1]*2.5)
 base=np.array(rgb)[None,None,:]*factor[:,:,None]
 yy,xx=np.indices((s,s));edge=np.minimum.reduce([xx,yy,s-1-xx,s-1-yy])/s
 # Wear follows the perimeter, while dusty creases and hide variation stay broad.
 worn=np.clip((.065-edge)/.065,0,1)*(.40+.60*noise(30))
 dust=np.clip((noise(5)-.32)*.38,0,.20)
 if name in ('leather','edge'):
  source=np.asarray(Image.open(A/'materials/source/distressed-leather.png').convert('RGB').resize((s,s),Image.Resampling.LANCZOS),float)
  base=source*np.array([.83,.86,.89])
  if name=='edge':base*=1.15
  base=base*(1-worn[:,:,None]*.45)+np.array([143,118,87])*worn[:,:,None]*.45
 elif name in ('steel','olive','brass','rust'):
  corrosion=np.clip((noise(25)-.45)*2.3,0,.7)
  base=base*(1-corrosion[:,:,None])+np.array([82,57,35])*corrosion[:,:,None]
  base=base*(1-worn[:,:,None]*.22)+np.array([131,123,104])*worn[:,:,None]*.22
 elif name=='blanket':
  base*= (.78+.36*broad)[:,:,None]
  dust+=.12*worn
 base=base*(1-dust[:,:,None])+np.array([128,112,83])*dust[:,:,None]
 rgba=np.dstack((np.uint8(np.clip(base,0,255)),np.full((s,s),255,dtype=np.uint8)))
 Image.fromarray(rgba).save(T/(name+'.dds'));Image.fromarray(rgba).save(A/'materials'/(name+'.png'))
 dy,dx=np.gradient(grain*.35+fine*.04);v=np.dstack((-dx,dy,np.ones_like(dx)));v/=np.linalg.norm(v,axis=2)[:,:,None]
 if name in ('leather','edge'):
  v=np.asarray(Image.open(A/'materials/source/nor_gl.png').convert('RGB').resize((s,s),Image.Resampling.LANCZOS),float)/127.5-1
  v[:,:,:2]*=.60;v/=np.linalg.norm(v,axis=2)[:,:,None]
 Image.fromarray(np.uint8((v+1)*127.5)).save(A/'materials'/(name+'_n.png'))
 Image.fromarray(np.dstack((np.uint8((v+1)*127.5),np.full((s,s),25 if name in ('steel','brass') else 8,dtype=np.uint8)))).save(T/(name+'_n.dds'))
import sys
if '--textures-only' in sys.argv:sys.exit(0)
# Batch authored components by material/variant to avoid a draw call per stitch.
groups={}
for p in g:
 key=(p['variant'],p['material'],p.get('bone','Bip01 Spine1'));q=groups.setdefault(key,dict(name='_'.join(key),variant=key[0],material=key[1],bone=key[2],vertices=[],faces=[],normals=[],uvs=[]));offset=len(q['vertices']);q['vertices']+=p['vertices'];q['faces'] += [[i+offset for i in f] for f in p['faces']];q['normals']+=p.get('normals',[]);q['uvs']+=p.get('uvs',[])
g=list(groups.values())
# Use the owned skeleton's rest-space transform as a fit reference only.
d=N.Data()
with (R/'work/bighorner/skeleton.nif').open('rb') as f:d.read(f)
binds={x.name.decode():np.array(x.get_transform(d.roots[0]).as_list(),float) for x in d.get_global_iterator() if isinstance(x,N.NiNode) and x.name.startswith(b'Bip')}
native=json.loads((A/'native-materials.json').read_text())
report=[];components=[]
for kind,variant in enumerate(('saddle','light','reinforced','heavy','bags')):
 selected=[p for p in g if p['variant']==variant]
 attachments=[]
 for bone in dict.fromkeys(p['bone'] for p in selected):
  suffix=bone.lower().replace('bip01 ','').replace(' ','-');name=variant if variant in ('saddle','bags') else variant+'-'+suffix
  components.append(dict(kind=kind,bone=bone,name=name,root='FCTack_'+name,path='FilthyCasual\\Bighorner\\'+name+'.nif'))
  attachments.append((False,name,bone,[p for p in selected if p['bone']==bone]))
 attachments.append((True,variant+'-world','Bip01 Spine1',selected))
 for world,filename,bone,parts in attachments:
  inv=np.linalg.inv(binds[bone])
  d=N.Data(version=0x14020007,user_version=11,user_version_2=34);d.header.endian_type=1
  root=N.BSFadeNode() if world else N.NiNode();root.name=('FCTack_'+filename).encode();root.flags=14;root.scale=1;root.rotation.set_identity();d.roots=[root]
  allv=np.array([v for p in parts for v in p['vertices']]);center=(allv.min(0)+allv.max(0))/2
  for p in parts:
   points=np.array(p['vertices']);points=(points-center)*.45 if world else (np.c_[points,np.ones(len(points))]@inv)[:,:3]
   # Split vertices per triangle to retain bevel/plate normals and finite UVs.
   vs=[];ns=[];uv=[];tris=[];lookup={}
   for fi,face in enumerate(p['faces']):
    a,b,c=points[face];n=np.cross(b-a,c-a);length=np.linalg.norm(n)
    if length<1e-7:continue
    n/=length;axes=[i for i in range(3) if i!=np.argmax(np.abs(n))];start=len(vs)
    indices=[]
    for corner,v in enumerate((a,b,c)):
     cn=np.array(p['normals'][fi][corner])
     if not world:cn=cn@inv[:3,:3]
     cn/=np.linalg.norm(cn)
     texcoord=list(p['uvs'][fi][corner]);texcoord[1]=1-texcoord[1] if p['material'] in native else texcoord[1];key=tuple(round(float(x),6) for x in (*v,*cn,*texcoord))
     index=lookup.get(key)
     if index is None:
      index=len(vs);lookup[key]=index;vs.append(v);ns.append(cn);uv.append(texcoord)
     indices.append(index)
    tris.append(tuple(indices))
   assert len(vs)<65536, (p['name'],len(vs))
   sh=N.NiTriShape();sh.name=p['name'].encode();sh.flags=14;sh.scale=1;sh.rotation.set_identity();dat=N.NiTriShapeData();sh.data=dat
   dat.num_vertices=len(vs);dat.has_vertices=True;dat.vertices.update_size();dat.has_normals=True;dat.normals.update_size();dat.num_uv_sets=1;dat.uv_sets.update_size()
   for dst,v in zip(dat.vertices,vs):dst.x,dst.y,dst.z=v
   for dst,v in zip(dat.normals,ns):dst.x,dst.y,dst.z=v
   for dst,v in zip(dat.uv_sets[0],uv):dst.u,dst.v=v
   dat.set_triangles(tris);dat.update_center_radius();sh.update_tangent_space()
   mat=N.NiMaterialProperty();mat.name=p['material'].encode();mat.alpha=1;mat.glossiness=60 if p['material'] in native else 8
   for col in (mat.ambient_color,mat.diffuse_color,mat.emissive_color):col.r=col.g=col.b=0
   mat.specular_color.r=mat.specular_color.g=mat.specular_color.b=0 if p['material'] in native else .02
   shader=N.BSShaderPPLightingProperty();shader.shader_type=1;shader.smooth=1;shader.shader_flags.sf_specular=1;shader.shader_flags.sf_z_buffer_test=1;shader.shader_flags_2.sf_2_z_buffer_write=1
   tex=N.BSShaderTextureSet();tex.num_textures=6;tex.textures.update_size()
   for slot,suffix in [(0,''),(1,'_n')]:
    tex.textures[slot]=(native[p['material']]['diffuse' if slot==0 else 'normal'] if p['material'] in native else 'textures\\FilthyCasual\\Bighorner\\'+p['material']+suffix+'.dds').encode()
   shader.texture_set=tex;sh.add_property(mat);sh.add_property(shader);root.add_child(sh)
  if world:
   extra=N.BSXFlags();extra.name=b'BSX';extra.integer_data=2;root.add_extra_data(extra)
   half=(allv.max(0)-allv.min(0))*.225/7
   shape=N.bhkBoxShape();shape.radius=.02;shape.material.material=9;shape.dimensions.x,shape.dimensions.y,shape.dimensions.z=half;shape.minimum_size=min(half)
   body=N.bhkRigidBody();body.shape=shape;body.mass=3;body.motion_system=4;body.quality_type=3;body.collision_response=1;body.deactivator_type=2;body.solver_deactivation=1
   body.havok_col_filter.layer=4;body.havok_col_filter_copy.layer=4;body.friction=.7;body.restitution=.02;body.penetration_depth=.015;body.linear_damping=.15;body.angular_damping=.2
   for i in range(3):setattr(body.inertia,f'm_{i+1}{i+1}',body.mass*(half[(i+1)%3]**2+half[(i+2)%3]**2)/3)
   col=N.bhkCollisionObject();col.target=root;col.body=body;col.flags=1;root.collision_object=col
  out=M/(filename+'.nif')
  with out.open('wb') as f:d.write(f)
  verify=N.Data()
  with out.open('rb') as f:verify.read(f)
  shapes=[x for x in verify.get_global_iterator() if isinstance(x,N.NiTriShape)]
  assert len(shapes)==len(parts)
  for sh in shapes:
   assert sh.data.num_vertices==len(sh.data.normals)>0
   assert all(math.isfinite(v) for p in sh.data.vertices for v in (p.x,p.y,p.z))
  report.append({'file':out.name,'triangles':sum(x.data.num_triangles for x in shapes),'roundtrip':True})
def sub(t,v):return t.encode()+struct.pack('<H',len(v))+v
def rec(t,v,fid=0):return t.encode()+struct.pack('<IIIIHH',len(v),0,fid,0,15,0)+v
def group(t,v):return b'GRUP'+struct.pack('<I',len(v)+24)+t.encode()+struct.pack('<IHHHH',0,0,0,0,0)+v
items=[]
for i,(variant,name,value,weight) in enumerate([('saddle','Bighorner Saddle',250,6),('light','Bighorner Leather Armor',500,8),('reinforced','Bighorner Metal Armor',1000,14),('heavy','Bighorner Power Armor',2000,22),('bags','Bighorner Saddlebags',350,4)]):
 data=sub('EDID',('FCBighorner'+variant.title()).encode()+b'\0')+sub('OBND',struct.pack('<6h',-15,-20,-12,15,20,12))+sub('FULL',name.encode()+b'\0')+sub('MODL',('FilthyCasual\\Bighorner\\'+variant+'-world.nif').encode()+b'\0')+sub('DATA',struct.pack('<If',value,weight))
 items.append(rec('MISC',data,0x01000800+i))
header=sub('HEDR',struct.pack('<fII',1.34,5,0x805))+sub('CNAM',b'astr0h\0')+sub('SNAM',b'Original modular Bighorner equipment. Merchant integration supplied by Filthy Casuals.\0')+sub('MAST',b'FalloutNV.esm\0')+sub('DATA',bytes(8))
(O/'Filthy Casual Bighorner Tack.esp').write_bytes(rec('TES4',header)+group('MISC',b''.join(items)))
(O/'validation.json').write_text(json.dumps({'originalGeometry':True,'materials':'Native Fallout armor texture paths; authored saddle maps and CC0 normal; no retail textures included','meshChecks':report,'prices':[250,500,1000,2000,350],'runtimeAccepted':False},indent=2))
print(json.dumps(report));print(O)

(A/'components.json').write_text(json.dumps(components,indent=2))
header='#pragma once\n// Generated from authored model bone attachments.\nnamespace tack_assets {\nstruct Component { int kind; const char* bone; const char* name; const char* path; };\ninline constexpr Component parts[]={\n'
for c in components:
 header+=' {'+str(c['kind'])+','+','.join(json.dumps(c[k]) for k in ('bone','root','path'))+'},\n'
header+='};\ninline constexpr float bagSockets[2][3]={{3.0159452f,-6.2111813f,37.1373501f},{3.0160500f,-6.2113984f,-36.8626499f}};\ninline constexpr int count=sizeof(parts)/sizeof(parts[0]);\n}\n'
(R/'vehicle-vr/bighorner_tack_assets.hpp').write_text(header)
assert len(components)==len(set(c['root'] for c in components))
assert all(c['bone'] in binds for c in components)
print('Independent native attachment components:',len(components))
