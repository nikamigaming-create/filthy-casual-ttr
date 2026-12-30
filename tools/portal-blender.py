"""Run in a factory-startup Blender background process. Units are decimeters."""
import bpy as b,random,math,json,zipfile,sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
out=root/'outputs'
work=root/'work/portal'
work.mkdir(parents=True,exist_ok=True)
random.seed(139)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=6
s.cycles.max_bounces=3
s.cycles.use_denoising=True
s.render.use_persistent_data=True
s.render.resolution_x=1600
s.render.resolution_y=900
s.render.resolution_percentage=100
s.render.fps=30
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=96
s.render.threads_mode='FIXED'
s.render.threads=12
try:
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in prefs.devices):s.cycles.device='GPU'
except Exception as e:print(e)
print('Render device',s.cycles.device,[(d.name,d.type,d.use) for d in prefs.devices],flush=True)
if s.cycles.device=='GPU':
    s.cycles.denoiser='OPTIX'
else:
    s.render.resolution_percentage=80
    s.cycles.samples=4
s.world=b.data.worlds.new('Blue hour')
s.world.color=(.14,.19,.31)
def mat(name,col,rough=.5,metal=0,grain=0):
    m=b.data.materials.new(name);m.use_nodes=True
    tree=m.node_tree
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value=(*col,1)
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['Metallic'].default_value=metal
    if grain:
        n=tree.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=grain
        n.inputs['Detail'].default_value=5
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.65
        bump.inputs['Distance'].default_value=.06
        tree.links.new(n.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs[0],shader.inputs['Normal'])
        ramp=tree.nodes.new('ShaderNodeValToRGB')
        for el,t,g in zip(ramp.color_ramp.elements,[.32,.68],[.15,1.8]):
            el.position=t;el.color=(*[x*g for x in col],1)
        tree.links.new(n.outputs['Fac'],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],shader.inputs['Base Color'])
    return m
def face(o,m):
    o.data.materials.append(m)
    return o
def bevel(o,r):
    f=o.modifiers.new('Rolled edges','BEVEL');f.width=r;f.segments=3
def box(p,size,m,r=.01,parent=None):
    b.ops.mesh.primitive_cube_add(size=1)
    o=face(b.context.object,m)
    o.parent=parent;o.location=p;o.dimensions=size
    b.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if r:bevel(o,r)
    return o
def light(name,p,c,power,radius):
    data=b.data.lights.new(name,'POINT');data.energy=power;data.color=c;data.shadow_soft_size=radius
    obj=b.data.objects.new(name,data);s.collection.objects.link(obj);obj.location=p
    return data
def text(word,p,size,m,facefile='ROCKEB',depth=.035):
    b.ops.object.text_add(location=p)
    o=face(b.context.object,m);f=o.data;f.body=word;f.align_x='CENTER';f.align_y='CENTER'
    f.font=b.data.fonts.load('C:/Windows/Fonts/'+facefile+'.TTF',check_existing=True)
    f.size=size;f.extrude=depth;f.bevel_depth=.006;f.bevel_resolution=2
    return o
dirt=mat('Caliche',(.36,.19,.082),.85,0,160)
rust=mat('Oxide',(.21,.039,.013),.53,.4,11)
gold=mat('Brass',(.93,.48,.106),.31,.6,17)
cloth=mat('Binding',(.015,.07,.052),.69,0,74)
paper=mat('Paper',(.74,.56,.29),.8,0,94)
ivory=mat('Enamel',(.98,.87,.54),.29)
black=mat('Bakelite',(.01,.012,.019),.2)
box((0,0,-.22),(20,16,.42),dirt)
stones=[dirt,rust,mat('Shale',(.17,.12,.09),.84,0,5)]
for i in range(480):
    x,y=random.uniform(-5.6,5.6),random.uniform(-4,4)
    if -2.12<x<2.12 and abs(y)<1.55:continue
    r=.013+.2*random.random()**4
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=r,location=(x,y,.001))
    o=face(b.context.object,random.choice(stones));o.scale=(1.35,.7,random.uniform(.33,1));o.rotation_euler.z=x*9
for i in range(3):
    x,y=[(-2.51,-.97),(2.46,.7),(1.98,1.87)][i]
    for k in range(20):
        a=k*math.pi/10
        box((x+.14*math.sin(a),y+.14*math.cos(a),.047),(.04,.025,.079),rust,.003).rotation_euler.z=-a
    b.ops.mesh.primitive_cylinder_add(vertices=48,radius=.14,depth=.035,location=(x,y,.095))
    bevel(face(b.context.object,rust),.01)
    text('FC',(x,y,.118),.092,ivory,depth=.003).rotation_euler.z=i*1.8
hinge=b.data.objects.new('Spine',None);s.collection.objects.link(hinge);hinge.location=(0,0,.245)
box((1,0,.04),(2.05,2.77,.095),cloth,.034)
box((1,0,.15),(1.96,2.68,.148),paper,.016)
for j in range(12):box((1,-1.341,.088+.011*j),(1.95,.003,.003),rust,0)
box((1,0,.045),(2.05,2.77,.082),cloth,.026,hinge)
with zipfile.ZipFile(out/'Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as z:
    for i in range(3):
        p=work/f'page{i}.dds'
        p.write_bytes(z.read(f'ControlsBook/textures/FilthyCasual/Book/page-{i:02}.dds'))
        m=mat('Plate '+str(i),(.95,.9,.8),.54)
        t=m.node_tree;texture=t.nodes.new('ShaderNodeTexImage')
        texture.image=b.data.images.load(str(p));texture.image.pack()
        t.links.new(texture.outputs['Color'],next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'])
        b.ops.mesh.primitive_plane_add(size=2)
        o=face(b.context.object,m);o.name='Book art '+str(i)
        if i<2:o.parent=hinge
        o.location=(1,0,(.09,0,.227)[i]);o.scale=(.966,1.32,1)
        if i==1:o.rotation_euler.y=math.pi
light('Dusk',(-3,2,4),(1,.5,.21),1050,.63)
light('Rim',(4,2,2),(.38,.63,1),370,.85)
glow=light('The door',(1,0,.67),(.09,1,.55),0,.45)
b.ops.object.camera_add()
cam=b.context.object;s.camera=cam;cam.data.lens=42
cam.data.dof.use_dof=True
cam.data.dof.aperture_fstop=1.7
cam.data.dof.aperture_blades=7
def aim(point):cam.rotation_euler=(Vector(point)-cam.location).to_track_quat('-Z','Y').to_euler()
def ease(x):
    t=max(0,min(x,1));return t*t*(3-2*t)
def setup(i):
    a=ease(i/74);u=ease((i-43)/42);d=ease((i-91)/46)
    hinge.rotation_euler.y=-3.094*u
    cam.location=(3.6-3.22*a+.62*d,-5.1+4*a+1.1*d,3.42+3.05*a-5.35*d)
    focus=Vector((.73-.61*u+.88*d,.03,.21))
    aim(focus)
    cam.data.dof.focus_distance=(cam.location-focus).length
    glow.energy=54*ease((i-73)/24)*(1-.57*d)
    b.context.view_layer.update()
    points=[]
    for x,y in [(.12,1.19),(1.89,1.19),(1.89,-1.19),(.12,-1.19)]:
        q=world_to_camera_view(s,cam,Vector((x,y,.231)))
        points.append([round(q.x*1920,3),round((1-q.y)*1080,3)])
    return points
def render(i):
    s.render.filepath=str(work/f'{i:03}.jpg')
    b.ops.render.render(write_still=True)
def animate():
    coords={}
    for i in range(138):
        coords[i]=setup(i)
        cam.data.dof.keyframe_insert('focus_distance',frame=i+1);cam.keyframe_insert('location',frame=i+1);cam.keyframe_insert('rotation_euler',frame=i+1)
        hinge.keyframe_insert('rotation_euler',frame=i+1);glow.keyframe_insert('energy',frame=i+1)
    s.frame_end=138
    s.render.filepath='//FC-Portal-'
    s['credits']='astr0n1c'
    s['project']='Filthy Casuals | The Book'
    (work/'camera.json').write_text(json.dumps(coords))
    s.frame_set(1)
    b.ops.wm.save_as_mainfile(filepath=str(out/'FC-Portal.blend'))
    for i in range(138):
        s.frame_set(i+1);render(i)
if '--proof' in sys.argv:
    for i in (0,38,87,117):
        setup(i);render(i)
else:animate()
