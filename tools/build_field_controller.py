import bpy,bmesh,math,json,random
from pathlib import Path
from mathutils import Vector
ROOT=Path(r'D:\code\ttwvr-seated-controls');OUT=ROOT/'assets'/'field-controller';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
colors={'olive':(.095,.115,.071),'cream':(.48,.45,.32),'steel':(.12,.13,.12),'rubber':(.019,.022,.018),'brass':(.21,.17,.09),'glass':(.007,.024,.011),'green':(.12,.62,.16),'red':(.33,.045,.025)}
mats={};parts=[]
for name,c in colors.items():
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*c,1);p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=.7 if name in ('olive','steel','brass') else .05;p.inputs['Roughness'].default_value=.58
 if name in ('olive','cream','steel','rubber','brass'):
  tex=m.node_tree.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=18;tex.inputs['Detail'].default_value=3
  ramp=m.node_tree.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*(v*.55 for v in c),1);ramp.color_ramp.elements[1].color=(*(min(1,v*1.3) for v in c),1);m.node_tree.links.new(tex.outputs['Fac'],ramp.inputs[0]);m.node_tree.links.new(ramp.outputs[0],p.inputs['Base Color'])
  bump=m.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.012;m.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs[0],p.inputs['Normal'])
 if name=='green':p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=.9
 mats[name]=m
def finish(o,name,mat,group='FC_Device',bevel=.08):
 o.name=name;o.data.materials.append(mats[mat]);o['group']=group
 if bevel:
  bpy.context.view_layer.objects.active=o;b=o.modifiers.new('Soft cast edges','BEVEL');b.width=bevel;b.segments=3;bpy.ops.object.modifier_apply(modifier=b.name)
 parts.append(o);return o
def box(name,p,d,mat,group='FC_Device',bevel=.08):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return finish(o,name,mat,group,bevel)
def cyl(name,p,r,h,mat,group='FC_Device'):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=h,location=p);return finish(bpy.context.object,name,mat,group,.04)
def text(label,p,size=.48,mat='cream',group='FC_Device'):
 bpy.ops.object.text_add(location=p);o=bpy.context.object;o.data.body=label;o.data.size=size;o.data.align_x='CENTER';o.data.resolution_u=2;o.data.extrude=0;o.data.bevel_depth=0
 bpy.ops.object.convert(target='MESH');return finish(bpy.context.object,label,mat,group,0)
box('Cast lower shell',(0,0,-1.65),(18,23,4.2),'olive',bevel=1.05)
box('Rubber gasket',(0,0,.15),(17.7,22.7,.32),'rubber',bevel=.8)
box('Removable face casting',(0,0,.6),(17.9,22.9,1.0),'olive',bevel=.9)
# Bezel is four structural strips, leaving an actual recessed screen aperture.
for x in (-6.9,6.9):box('Protective display side',(x,3.3,1.35),(1.25,11.2,.9),'steel',bevel=.23)
for y in (-2.1,8.7):box('Protective display edge',(0,y,1.35),(15.0,1.65,.9),'steel',bevel=.23)
box('CRT glass',(0,3.3,1.24),(12.5,9.5,.18),'glass','FC_Screen',.24)
text('ROBCO',(-4.8,9.9,1.14),.68);text('FIELD SERVICE',(2.9,10.03,1.14),.4)
text('FILTHY CASUALS  /  FIELD SERVICE',(0,-9.65,1.15),.38)
# A real guarded lever sits in a recessed travel slot, not a printed toggle.
box('Mode selector well',(0,-4.0,1.13),(12.4,2.65,.14),'rubber',bevel=.3)
box('Selector gate',(0,-4.0,1.24),(7.8,.42,.18),'steel',bevel=.15)
for x in (-4,0,4):cyl('Selector detent',(x,-4,1.35),.17,.08,'brass')
cyl('Selector stem',(4,-4,1.75),.22,.9,'steel','FC_ModeSwitch')
box('Bakelite selector handle',(4,-4,2.38),(1.85,1.18,.60),'cream','FC_ModeSwitch',.28)
for x,label in [(-4,'OFF'),(0,'WORKSHOP'),(4,'COMMAND')]:text(label,(x,-5.06,1.34),.36)
for x in (-6.7,6.7):box('Toggle protection',(x,-4.1,1.64),(.33,3.2,1.16),'olive',bevel=.15)
for x,label,group,mat in [(-4.3,'PLACE','FC_Place','cream'),(0,'RADIO','FC_Radio','olive'),(4.3,'BACK','FC_Back','red')]:
 cyl('Button recess',(x,-7.2,1.2),1.28,.22,'rubber');cyl(label+' plunger',(x,-7.2,1.46),1.05,.44,mat,group);text(label,(x,-7.36,1.70),.36,'cream' if mat!='cream' else 'rubber',group)
# Knurled range knob at side, with positive physical clearance.
cyl('Range dial',(7.75,1,1.38),.7,.72,'rubber','FC_Range')
for n in range(24):
 a=n*math.tau/24;box('Dial knurl',(7.75+.68*math.cos(a),1+.68*math.sin(a),1.4),(.10,.10,.6),'steel','FC_Range',.025)
text('RANGE',(7.4,-.25,1.19),.29)
for x in (-7.8,7.8):
 for y in (-10.3,10.3):
  cyl('Recessed service screw',(x,y,1.13),.25,.13,'steel');box('Screw slot',(x,y,1.202),(.33,.055,.02),'rubber',bevel=.01)
# Back handle sized for a human grip. Screen face points +Z; +Y is top.
for y in (-5.3,5.3):box('Handle bracket',(-4.2,y,-4.05),(2.25,1.3,1.75),'steel',bevel=.3)
box('Left-hand rubber grip',(-4.2,0,-4.8),(2.3,10.3,2.1),'rubber','FC_Grip',.65)
for y in (-3,-1.5,0,1.5,3):box('Grip tread',(-4.2,y,-5.87),(2.0,.32,.13),'steel','FC_Grip',.07)
for x in (3.4,4.4,5.4):box('Rear heat vent',(x,2,-3.79),(.45,7,.1),'rubber',bevel=.18)
random.seed(27)
for i in range(55):
 x=random.uniform(-7.2,7.2);y=random.choice((-10.95,10.95));box('Worn rim paint',(x,y,1.07),(random.uniform(.1,.5),.07,.025),'steel',bevel=.02)
for i in range(12):
 x=random.choice((-8.65,8.65));y=random.uniform(-8.7,8.7);box('Edge exposed metal',(x,y,.9),(.06,random.uniform(.15,.6),.06),'brass',bevel=.02)
# Compact cast instrument, with the handle socket at origin. Barrel +Y,
# handle +Z toward index knuckle. Keep the housing clear of the thumb web.
box('Probe bakelite grip',(0,0,-.8),(2.7,3.1,8.4),'rubber','FC_Probe',.95)
def oval(name,p,d,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=p)
 o=bpy.context.object;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return finish(o,name,mat,'FC_Probe',0)
oval('Cast scanner shoulder',(0,2.8,5.7),(4.6,10.6,3.5),'olive')
oval('Rear service cap',(0,-1.4,5.7),(3.9,2.3,3.0),'steel')
box('Grip upper neck',(0,0,3.3),(2.8,3.0,1.4),'steel','FC_Probe',.45)
for y in (5.6,6.3,7.0,7.7):
 o=cyl('Scanner cooling collar',(0,y,5.7),1.65,.30,'steel','FC_Probe');o.rotation_euler.x=math.pi/2
o=cyl('Probe emitter guard',(0,8.5,5.7),1.50,1.2,'olive','FC_Probe');o.rotation_euler.x=math.pi/2
o=cyl('Recessed emitter glass',(0,9.16,5.7),1.04,.10,'green','FC_Probe');o.rotation_euler.x=math.pi/2
box('Probe trigger',(0,2.0,1.6),(1.15,.75,2.0),'brass','FC_Probe',.28)
for x in (-1.4,1.4):box('Trigger guard side',(x,2.6,1.0),(.3,3.0,.4),'steel','FC_Probe',.15)
box('Trigger guard nose',(0,4,1.0),(2.8,.3,.4),'steel','FC_Probe',.15)
for z in (-3,-1.5,0,1.5):box('Probe grip tread',(0,-1.54,z),(2.0,.12,.22),'steel','FC_Probe',.05)
cyl('Probe strain relief',(0,0,-5.8),.65,2.6,'rubber','FC_Probe')
cyl('Terminal strain relief',(7,-9,-4.2),.65,2.2,'rubber','FC_Device')
# Runtime bends these lightweight segments between the two measured sockets.
for i in range(64):
 bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.12,depth=1,location=(0,0,.5));finish(bpy.context.object,'Coiled cable segment', 'rubber','FC_Cable%02d'%i,0)
bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.00035,depth=1,location=(0,0,.5));finish(bpy.context.object,'Visible pointing beam','green','FC_PointerBeam',0)
bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=6,location=(0,0,0),major_radius=4.0,minor_radius=.18);finish(bpy.context.object,'Valid target ring','green','FC_TargetValid',0)
bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=6,location=(0,0,0),major_radius=4.0,minor_radius=.18);finish(bpy.context.object,'Unavailable target ring','red','FC_TargetInvalid',0)
# Truthful static control legends. Runtime selects the matching display group.
for group,lines in [('FC_DisplayCommand',['COMMAND','POINT TO SET YOUR TARGET','TRIGGER / PLACE TO CONFIRM','RIGHT STICK: RANGE','RADIO: SQUAD ORDERS']),('FC_DisplayWorkshop',['WORKSHOP','NATIVE FORT CONSTRUCTION','PLACE: BUILD / CONFIRM','RADIO: PREVIOUS CATEGORY','BACK: LEAVE WORKSHOP']),('FC_DisplayOff',['STANDBY','FIELD SERVICE TERMINAL','SELECT A MODE BELOW'])]:
 for i,label in enumerate(lines):text(label,(0,6.9-i*1.45,1.36),.66 if i==0 else .34,'green',group)
# Export geometry and physical interaction contract independently from preview UI.
meshes=[];bpy.context.view_layer.update()
for o in parts:
 if o['group']=='PREVIEW_ONLY':continue
 me=o.data;me.calc_loop_triangles();vs=[];ns=[];ts=[]
 for tri in me.loop_triangles:
  xyz=[o.matrix_world@me.vertices[i].co for i in tri.vertices];n=(xyz[1]-xyz[0]).cross(xyz[2]-xyz[0])
  if n.length<1e-8:continue
  n.normalize();base=len(vs);vs.extend([list(v) for v in xyz]);ns.extend([list(n)]*3);ts.append([base,base+1,base+2])
 meshes.append({'name':o.name,'group':o['group'],'moving':o['group'] in ('FC_ModeSwitch','FC_Place','FC_Radio','FC_Back','FC_Range'),'material':me.materials[0].name,'vertices_cm':vs,'normals':ns,'triangles':ts})
(OUT/'geometry.json').write_text(json.dumps({'materials':colors,'meshes':meshes}))
(OUT/'attachment.json').write_text(json.dumps({'units':'centimetres','axes':{'x':'right','y':'top','z':'out of screen'},'grip_center':[-4.2,0,-4.8],'screen':{'center':[0,3.3,1.35],'width':12.5,'height':9.5},'mode_positions':[-4,0,4],'buttons':[{'node':n,'center':[x,-7.2,1.7],'radius':1.05,'travel':.22} for x,n in [(-4.3,'FC_Place'),(0,'FC_Radio'),(4.3,'FC_Back')]]},indent=2))
for o in parts:
 if o['group'] in ('FC_DisplayWorkshop','FC_DisplayOff','FC_Probe','FC_PointerBeam','FC_TargetValid','FC_TargetInvalid') or o['group'].startswith('FC_Cable'):o.hide_render=True
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.01
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.render.resolution_x=1280;scene.render.resolution_y=1280;scene.render.resolution_percentage=100;scene.world.color=(.12,.12,.12)
box('Preview floor',(0,0,-7.4),(200,200,1),'rubber','PREVIEW_ONLY',0)
for pos,power,size in [((-16,-8,34),7500,22),((17,13,20),5000,18),((-15,-15,-20),4000,16),((-8,20,8),2300,12)]:
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.data.energy=power;o.data.size=size;o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=33;scene.camera=camera
for name,pos,target in ([] if '--geometry-only' in __import__('sys').argv else [('field-controller-front.png',(8,-15,49),(0,0,0)),('field-controller-rear.png',(-25,-26,-19),(0,0,-2))]):
 camera.location=pos;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(OUT/name)
 bpy.data.objects['Preview floor'].hide_render='rear' in name
 bpy.ops.render.render(write_still=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'robco-field-controller.blend'))
print('Field controller geometry, interaction contract, Blender source and concept views written.')
