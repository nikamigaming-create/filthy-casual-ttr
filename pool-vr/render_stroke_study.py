"""Render private technique review with the user's owned character geometry."""
import bpy,numpy as np,json,math,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(r'D:\code\ttwvr-seated-controls');W=ROOT/'work/pool-animation'
meta=json.loads((W/'study-mesh.json').read_text());data=np.load(W/'study-mesh.npz')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def material(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1);m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.7;return m
skin=material('Skin',(0.58,.34,.23));leather=material('Leather',(.17,.105,.065));felt=material('Cloth',(.045,.19,.13));wood=material('Cue',(.56,.32,.12));white=material('Cue ball',(.88,.87,.8));floor=material('Floor',(.13,.15,.17))
def mesh(name,verts,tris,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],tris);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat)
 for p in me.polygons:p.use_smooth=True
 return ob
objects=[]
for part in meta['parts']:
 key=part['key'];ob=mesh(key+'_'+part['name'],data[key][0],data[key+'t'],leather if part['name'].startswith('body') else skin);objects.append((ob,key))
def cube(name,loc,scale,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(mat);return o
cube('Cloth plane',(15,165.56,53.4),(125,245,1),felt);cube('Floor',(0,75,-1),(460,550,1),floor)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=2.66666675,location=(15,110,56.54));bpy.context.object.data.materials.append(white)
cd=np.load(W/'cue-mesh.npz');cue=mesh('Cue',cd['vertices']*meta.get('scale',1),cd['triangles'],wood)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=1100;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.world.color=(.35,.35,.35)
for loc,power,size in [((70,15,180),180000,180),((-120,90,110),100000,150),((30,220,160),130000,140)]:
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,65,55))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
sys.path.insert(0,str(ROOT/'pool-vr'))
# Cue offsets duplicated solely for static study frames.
pulls=[12,2,9,2.6,-4.5,-5,8]
views=[('side',(170,35,93),(0,57,50),165),('front',(85,205,125),(0,48,54),165),('bridge',(55,115,92),(14,87,55),43),('grip',(56,3,83),(15,22,64),37),('bridge-end',(15,130,63),(15,85,56),25),('grip-end',(15,-15,67),(15,20,64),25)]
for frame in [3]:
 for ob,key in objects:
  for v,pos in zip(ob.data.vertices,data[key][frame]):v.co=pos
  ob.data.update()
 cue.location=meta['cue'][frame]
 cue.rotation_euler=Vector((0,1,-meta['slope'])).to_track_quat('X','Z').to_euler()
 for name,pos,target,scale in views:
  if frame!=3 and name not in ['side']:continue
  cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale
  scene.render.filepath=str(W/f'study-{frame}-{name}.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(W/'sunny-stroke-study.blend'))
