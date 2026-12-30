import bpy, math, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(r'D:/code/ttwvr-seated-controls'); O=R/'assets/bighorner-tack'; O.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
ref=json.loads((R/'work/bighorner/reference.json').read_text())[0]
me=bpy.data.meshes.new('PRIVATE fit mesh'); me.from_pydata(ref['vertices'],[],ref['faces']); me.update()
ob=bpy.data.objects.new('PRIVATE body reference',me); bpy.context.collection.objects.link(ob)
bvh=BVHTree.FromPolygons([Vector(v) for v in ref['vertices']],ref['faces'])
materials={}
colors={'leather':(.12,.061,.029,1),'edge':(.205,.115,.056,1),'blanket':(.18,.195,.12,1),'steel':(.20,.21,.19,1),'olive':(.12,.14,.075,1),'rust':(.16,.095,.06,1),'brass':(.27,.20,.10,1),'stitch':(.38,.29,.17,1)}
for name,color in colors.items():
 m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=color;bs.inputs['Metallic'].default_value=.65 if name in ('steel','brass') else .0;bs.inputs['Roughness'].default_value=.58 if name=='leather' else .72
 noise=m.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=3
 bump=m.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.15;bump.inputs['Distance'].default_value=.045;m.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal']);materials[name]=m
for name,m in materials.items():
 path=O/'materials'/(name+'.png')
 if path.exists():
  tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path));m.node_tree.links.new(tex.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
for name,m in materials.items():
 path=O/'materials'/(name+'_n.png')
 if path.exists():
  tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path));tex.image.colorspace_settings.name='Non-Color';normal=m.node_tree.nodes.new('ShaderNodeNormalMap');m.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color']);m.node_tree.links.new(normal.outputs['Normal'],m.node_tree.nodes.get('Principled BSDF').inputs['Normal'])
refmat=bpy.data.materials.new('PRIVATE reference');refmat.diffuse_color=(.18,.17,.14,1);ob.data.materials.append(refmat)
parts=[]
def mesh(name,v,f,mat='leather',variant='saddle',thick=0):
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);m.materials.append(materials[mat]);o['material']=mat;o['variant']=variant;parts.append(o)
 for p in m.polygons:p.use_smooth=True
 uv=m.uv_layers.new(name='Surface')
 for p in m.polygons:
  ax=sorted(range(3),key=lambda a:abs(p.normal[a]))[:2]
  for li in p.loop_indices:
   co=m.vertices[m.loops[li].vertex_index].co;uv.data[li].uv=(co[ax[0]]*.045,co[ax[1]]*.045)
 if thick:
  md=o.modifiers.new('Leather or plate thickness','SOLIDIFY');md.thickness=thick;md.offset=0
  md=o.modifiers.new('Soft cut edges','BEVEL');md.width=min(.3,thick*.35);md.segments=2
 return o

def tube(name,pts,r,mat='edge',variant='saddle',sides=8,closed=False):
 ps=[Vector(p) for p in pts];v=[];f=[]
 for i,p in enumerate(ps):
  t=(ps[(i+1)%len(ps)]-ps[(i-1)%len(ps)]) if closed else ps[min(i+1,len(ps)-1)]-ps[max(i-1,0)]
  t.normalize();u=t.cross(Vector((0,0,1)))
  if u.length<.01:u=t.cross(Vector((0,1,0)))
  u.normalize();w=t.cross(u)
  for j in range(sides):v.append(tuple(p+r*(u*math.cos(j*math.tau/sides)+w*math.sin(j*math.tau/sides))))
 for i in range(len(ps) if closed else len(ps)-1):
  for j in range(sides):a=i*sides+j;b=i*sides+(j+1)%sides;c=((i+1)%len(ps))*sides+(j+1)%sides;d=((i+1)%len(ps))*sides+j;f.append((a,b,c,d))
 if not closed:f.extend([tuple(reversed(range(sides))),tuple((len(ps)-1)*sides+j for j in range(sides))])
 return mesh(name,v,f,mat,variant)
def grid(name,fn,nx,ny,mat='leather',variant='saddle',thick=.6):
 v=[fn(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)];f=[]
 for j in range(ny):
  for i in range(nx):a=j*(nx+1)+i;f.append((a,a+1,a+nx+2,a+nx+1))
 o=mesh(name,v,f,mat,variant,thick)
 uv=o.data.uv_layers.active
 for poly in o.data.polygons:
  for li in poly.loop_indices:
   vi=o.data.loops[li].vertex_index;uv.data[li].uv=((vi%(nx+1))/nx,(vi//(nx+1))/ny)
 return o,v

def top(x,y):
 h=bvh.ray_cast(Vector((x,y,160)),Vector((0,0,-1)),180);return h[0].z if h[0] else 86

def flank(side,y,z,offset=1.8):
 h=bvh.ray_cast(Vector((side*65,y,z)),Vector((-side,0,0)),90)
 return (h[0].x if h[0] else side*25)+side*offset

def pad(name,width,length,center,offset,mat):
 def fn(u,v):
  yy=center+(v-.5)*length
  cut=0
  xx=(u*2-1)*width*(.84+.16*math.sin(math.pi*v)-cut)
  return (xx,yy,top(xx,yy)+offset)
 o,vs=grid(name,fn,24,28,mat,thick=1.1)
 # Fair the low-poly reference without shrinking the pad into its surface.
 for iteration in range(8):
  old=[v.co.z for v in o.data.vertices]
  for j in range(29):
   for i in range(25):
    ix=j*25+i;near=[old[jj*25+ii] for jj,ii in ((max(j-1,0),i),(min(j+1,28),i),(j,max(i-1,0)),(j,min(i+1,24)))];o.data.vertices[ix].co.z=max(vs[ix][2]-.25,(old[ix]+sum(near))/5)
 fairpoints=[tuple(x.co) for x in o.data.vertices]
 def fair(u,v):return fairpoints[round(v*28)*25+round(u*24)]
 fn=fair
 boundary=[fn(i/24,0) for i in range(25)]+[fn(1,j/28) for j in range(1,29)]+[fn(i/24,1) for i in range(23,-1,-1)]+[fn(0,j/28) for j in range(27,0,-1)]
 tube(name+' bound edge',boundary,.35,'edge' if mat=='leather' else 'blanket',closed=True)
 return o
pad('Wool felt blanket',24,51,-7,1.6,'blanket')
pad('Rounded layered skirt',20,44,-6,3,'leather')
base=top(0,-6)
def seat(u,v):
 x=(2*u-1)*(11.6-1.8*v+1.0*math.sin(math.pi*v));rear=-17-6.5*math.sqrt(max(0,1-(2*u-1)**2));y=rear*(1-v)+12*v;z=base+5.0+2.8*(2*u-1)**2+4.5*(v-.45)**2;return(x,y,z)
grid('Sculpted deep seat',seat,16,18,thick=1.4)
# Leather jockey joins the seat tree to the skirt; no floating seat shell.
for side in (-1,1):
 def jockey(u,v):
  edge=seat(0 if side<0 else 1,v);y=edge[1];x=edge[0]+side*u*5;z=edge[2]*(1-u)+(top(x,y)+3.5)*u;return(x,y,z)
 grid('Seat tree leather jockey',jockey,4,18,thick=1.0)
# Rear jockey closes the saddle tree below the cantle.
def rearjockey(u,v):
 edge=seat(u,0);x=edge[0]+(2*u-1)*v*5;y=edge[1]-v*1.2*math.sin(math.pi*u);z=edge[2]*(1-v)+(top(x,y)+3.5)*v;return(x,y,z)
grid('Rear tree leather cover',rearjockey,16,4,thick=.7)
# Raised crescent back follows the seat, not a rectangular rail.
def cantle(u,v):
 a=math.pi*u;x=(11.6+v*.7)*math.cos(a);y=-17-(6.5+v)*math.sin(a);z=base+6.8+v*(3.0+5.8*math.sin(a));return(x,y,z)
grid('Crescent cantle',cantle,24,4,thick=.6)
tube('Rolled cantle rim',[cantle(i/40,1) for i in range(41)],.48)
def swell(u,v):
 x=-12+24*u;y=8+6*v;z=base+7+5.5*math.sin(math.pi*u)+1.2*math.sin(math.pi*v);return(x,y,z)
grid('Arched front swell',swell,16,6,thick=1.7)
# Small wrapped horn flares into an oval leather cap.
for name,zs,rs in [('Horn', [base+12,base+14,base+17,base+18],[2.3,1.4,1.1,2.1]),('Horn cap',[base+18,base+18.5,base+19],[2.1,2.8,2.4])]:
 v=[];f=[]
 for z,r in zip(zs,rs):
  for i in range(20):a=math.tau*i/20;v.append((r*math.cos(a),11+r*.8*math.sin(a),z))
 for j in range(len(zs)-1):
  for i in range(20):a=j*20+i;b=j*20+(i+1)%20;f.append((a,b,b+20,a+20))
 f.append(tuple((len(zs)-1)*20+i for i in range(20)));mesh(name,v,f,thick=0)
# Seat edge stitching follows curved edges, with deliberate short dashes.
for side in (0,1):
 for j in range(28):
  p=Vector(seat(.025 if side==0 else .975,(j+.15)/28));q=Vector(seat(.025 if side==0 else .975,(j+.65)/28));p.z+=.77;q.z+=.77;tube('Seat stitch',[p,q],.065,'stitch',sides=4)
for side in (-1,1):
 # Broad fender smoothly tapers to a narrow stirrup leather.
 def fender(u,v):
  z=base-1-36*v;y=-4+(u*2-1)*(5.5-3.2*v)+2*math.sin(v*math.pi);x=flank(side,y,z,4.6)+side*(2*v*v);return(x,y,z)
 grid('Shaped fender '+str(side),fender,6,12,thick=.85)
 tube('Fender edge '+str(side),[fender(0,j/24) for j in range(25)]+[fender(1,j/24) for j in range(24,-1,-1)],.22,closed=True)
 x,y,z=fender(.5,1);x+=side*1.7
 # Stirrup bow hangs in the fore/aft plane with a broad tread.
 pts=[(x,-4+5.0*math.sin(a),z-5.5+6*math.cos(a)) for a in [math.tau*i/32 for i in range(32)]]
 tube('Forged stirrup bow',pts,.52,'steel',closed=True)
 grid('Stirrup tread',lambda u,v:(x+(u-.5)*3.7,-8+8*v,z-11),4,8,'leather',thick=.8)
 # Brass D-ring and short leather tie visibly connect skirt and cinch.
 xx=flank(side,6,base-7,3.5)
 tube('Rigging D ring',[(xx,6+2.3*math.sin(a),base-7+2.3*math.cos(a)) for a in [math.tau*i/24 for i in range(24)]],.35,'brass',closed=True)
 grid('Latigo strap',lambda u,v:(flank(side,6,base-6-20*v,4.2),5+2*u,base-6-20*v),2,16,thick=.65)
# A field-repaired split on the near fender: an actual raised leather patch.
def patch(u,v):
 z=base-9-8*v;y=-5+(u*2-1)*3.2;return(flank(1,y,z,5.7),y,z)
grid('Hand sewn repair patch',patch,5,6,'edge',thick=.4)
for sideedge in (.05,.95):
 for j in range(9):
  p=Vector(patch(sideedge,(j+.15)/9));q=Vector(patch(sideedge,(j+.65)/9));p.x+=.28;q.x+=.28;tube('Repair thread',[p,q],.08,'stitch',sides=4)
# Double stitching and turned edges on the hanging fenders.
for side in (-1,1):
 for edge in (.10,.90):
  for j in range(22):
   pts=[]
   for v in ((j+.15)/22,(j+.65)/22):
    z=base-1-36*v;y=-4+(edge*2-1)*(5.5-3.2*v)+2*math.sin(v*math.pi);pts.append((flank(side,y,z,5.2)+side*2*v*v,y,z))
   tube('Fender seam',pts,.055,'stitch',sides=4)
# Cinch conforms to the actual barrel, including underside.
def cinch(u,v):
 a=1.15+v*(math.tau-2.3);y=-5+(u-.5)*4;dr=Vector((math.sin(a),0,math.cos(a)));p=Vector((0,y,66));h=bvh.ray_cast(p,dr,80);p=(h[0] if h[0] else p+dr*27)+dr*4.0;return tuple(p)
grid('Underbelly cinch',cinch,2,32,'blanket',thick=.8)
exec(compile((R/'tools/bighorner-armor.py').read_text(),str(R/'tools/bighorner-armor.py'),'exec'))
# Export normals/UVs per corner. NIF exporter must not flatten these again.
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();out=[]
for o in parts:
 ev=o.evaluated_get(deps);m=ev.to_mesh();m.calc_loop_triangles();normalmat=o.matrix_world.to_3x3().inverted().transposed()
 out.append(dict(name=o.name,variant=o['variant'],material=o['material'],bone=o.get('bone','Bip01 Spine1'),vertices=[list(o.matrix_world@v.co) for v in m.vertices],faces=[list(t.vertices) for t in m.loop_triangles],normals=[[list((normalmat@m.corner_normals[i].vector).normalized()) for i in t.loops] for t in m.loop_triangles],uvs=[[list(m.uv_layers.active.data[i].uv) for i in t.loops] for t in m.loop_triangles]));ev.to_mesh_clear()
(O/'geometry.json').write_text(json.dumps(out))
(O/'native-materials.json').write_text(json.dumps(native,indent=2))
(O/'manifest.json').write_text(json.dumps({'author':'astr0h','units':'Fallout game units','sets':['saddle','light','reinforced','heavy','bags'],'prices':[250,500,1000,2000,350],'referenceIncluded':False,'status':'modular bone-fitted armor; native acceptance pending'},indent=2))
# Only private previews contain the owned animal geometry and external game textures.
ob.hide_render=True
private=[]
for part in json.loads((R/'work/bighorner/body-preview.json').read_text()):
 if 'meatcap' in part['name'].lower():continue
 m=bpy.data.meshes.new('PRIVATE textured body');m.from_pydata(part['vertices'],[],part['faces']);m.update();o=bpy.data.objects.new('PRIVATE textured body',m);bpy.context.collection.objects.link(o);private.append(o)
 uv=m.uv_layers.new(name='OriginalUV')
 for poly in m.polygons:
  poly.use_smooth=True
  for li in poly.loop_indices:uv.data[li].uv=part['uvs'][m.loops[li].vertex_index]
 mat=bpy.data.materials.new('PRIVATE body');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.88;tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(part['texture']);mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color']);m.materials.append(mat)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=20;scene.render.resolution_x=1500;scene.render.resolution_y=1150;scene.render.resolution_percentage=100;scene.world.color=(.3,.3,.3)
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
for loc,power,size in [((110,110,190),260000,110),((-110,40,140),160000,100),((20,-100,190),140000,70)]:
 bpy.ops.object.light_add(type='AREA',location=loc);l=bpy.context.object;l.data.energy=power;l.data.shape='DISK';l.data.size=size;l.rotation_euler=(Vector((0,10,65))-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(160,185,135));camera=bpy.context.object;camera.rotation_euler=(Vector((0,15,60))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=177;scene.camera=camera
for variant in ('saddle','light','reinforced','heavy','bags','complete'):
 visible=('saddle','heavy','bags') if variant=='complete' else (variant,)
 for o in parts:o.hide_render=o['variant'] not in visible
 scene.render.filepath=str(R/'work/bighorner'/('armor-'+variant+'.png'));bpy.ops.render.render(write_still=True)
camera.location=(190,10,98);camera.rotation_euler=(Vector((0,15,60))-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(R/'work/bighorner/armor-complete-side.png');bpy.ops.render.render(write_still=True)
for o in private:
 m=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(m)
bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me);bpy.data.materials.remove(refmat)
for mat in list(bpy.data.materials):
 if mat.name.startswith('PRIVATE'):bpy.data.materials.remove(mat)
assert not any('PRIVATE' in x.name for x in bpy.data.objects)
for o in parts:o.hide_render=False
bpy.ops.wm.save_as_mainfile(filepath=str(O/'bighorner-tack.blend'))
print('Authored fitted tack exported:',len(parts),'parts')
