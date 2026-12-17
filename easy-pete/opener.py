"""Render an original 3-D title shot from the character's editable Blender file."""
from pathlib import Path
import bpy
import math
from math import exp,sin,cos,pi,radians
from mathutils import Vector,Quaternion
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
work=root/'work/easy-pete'
work.mkdir(exist_ok=True,parents=True)
scene=bpy.context.scene
preview='--test' in sys.argv
saloon='--saloon' in sys.argv
porch='--porch' in sys.argv
if saloon and porch:raise ValueError('Pick one title')
scene.render.resolution_x=scene.render.resolution_y=780 if preview else 1104
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.compression=12
scene.render.engine='CYCLES'
scene.cycles.samples=6 if preview else 12
scene.cycles.max_bounces=3
scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True
scene.render.use_persistent_data=True
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.33
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for dev in prefs.devices:dev.use=(dev.type=='OPTIX')
    if any(dev.use for dev in prefs.devices):scene.cycles.device='GPU'
except Exception:pass

def quat(axis,degrees):
    return Quaternion(axis,radians(degrees))
def rot(pitch=0,roll=0,yaw=0):
    return quat((0,0,1),yaw)@quat((0,1,0),roll)@quat((1,0,0),pitch)
def place(obj,position,angle):
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=angle
    obj.location=position
def empty(name,at):
    node=bpy.data.objects.new(name,None)
    scene.collection.objects.link(node)
    node.location=at
    return node
def parent(child,owner):
    m=child.matrix_world.copy()
    child.parent=owner
    child.matrix_world=m
    bpy.context.view_layer.update()

rig={o.name[5:]:o for o in scene.objects if o.name.startswith('FCEP_')}
hat=empty('Hat tip',(0,0,139.5))
bpy.context.view_layer.update()
parent(hat,rig['Head'])
hat_rest=hat.location.copy()
for obj in list(rig['Head'].children):
    if obj.name.startswith(('Turned up','Rolled felt','Weathered','Hatband','Concho','Repair stitch')):
        parent(obj,hat)
lid=rig['Lids']
lid.scale=(1,1,1)
bpy.context.view_layer.update()
left_shutter=min(lid.children,key=lambda ob:sum(p.co.x for p in ob.data.vertices))
parent(left_shutter,rig['Head'])
lid.scale=(.001,)*3
left_shutter.hide_render=True
cam=scene.camera
cam.data.type='ORTHO'
cam.data.ortho_scale=78
cam.location=(12,184,112.4)
cam.rotation_euler=(Vector((12,0,112.4))-cam.location).to_track_quat('-Z','Y').to_euler()
positions={k:o.matrix_world.translation.copy() for k,o in rig.items()}
identity=Quaternion((1,0,0,0))
def graphic(label,rgba):
    mat=bpy.data.materials.new(label)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    node=tree.nodes.new('ShaderNodeEmission')
    node.inputs[0].default_value=(*rgba,1)
    tree.links.new(node.outputs[0],tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return mat
navy=graphic('Petrol',(.009,.04,.056))
ink=graphic('Ink',(.008,.015,.021))
toast=graphic('Apricot',(1.58,.305,.087))
red=graphic('Sienna',(.84,.109,.043))
white=graphic('Parchment',(3.1,2.63,1.51))
gold=graphic('Honey',(3.6,1.53,.19))
def art(name,data,mat):
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    data.materials.append(mat)
    o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    return o
# A short lit arc on the mechanical shutter reads as a wink even on a phone.
led=bpy.data.curves.new('Lid lamp','CURVE')
led.dimensions='3D'
led.bevel_depth=.18
led.bevel_resolution=3
line=led.splines.new('POLY')
line.points.add(15)
for i,p in enumerate(line.points):
    u=(i/15.-.5)*2
    p.co=(-4.32+u*2.43,17.57,129.47-.72*u*u-.27*u,1)
wink=art('Wink',led,gold)
parent(wink,rig['Head'])
def polygon(name,verts,mat):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],[list(range(len(verts)))])
    return art(name,data,mat)
polygon('Sky',[(-70,-41,45),(90,-41,45),(90,-41,188),(-70,-41,188)],red)
for i in range(22):
    a=i*pi/11
    polygon('Ray',[(-.5,-39,116),*[(-.5+112*sin(t),-39,116+112*cos(t)) for t in (a,a+.124)]],toast)
def star(at,s,mat):
    def pts():
        for i in range(8):
            t=i*pi/4
            size=.25 if i%2 else 1
            yield (s*cos(t)*size*.73,0,s*sin(t)*size)
    obj=polygon('Glint',list(pts()),mat)
    obj.location=at
    return obj
stars=[star((x,-24,z),s,white) for x,z,s in
       ((45,142,2.1),(41,80,1.37),(15,131,1.48),(-21,145,2.54),(17,86,1.97),(-17,139,.98))]
bold=bpy.data.fonts.load(str(root/'assets/controls-book/fonts/Bangers-Regular.ttf'))
note=bpy.data.fonts.load(str(root/'assets/controls-book/fonts/Kalam-Bold.ttf'))
titles=[]
def title(line,x,z,width,mat,angle=0,hand=False):
    pivot=empty('Title '+line,(x,27,z))
    titles.append(pivot)
    for i,(dy,dz,amount,color) in enumerate(((-1,-.78,.52,ink),(-.55,0,.51,navy),(0,0,0,mat))):
        data=bpy.data.curves.new('Type','FONT')
        data.font=note if hand else bold
        data.align_x='CENTER'
        data.align_y='CENTER'
        data.body=line
        data.space_character=1.035
        data.size=10
        ob=art(line+' '+str(i),data,color)
        bpy.context.view_layer.update()
        data.size*=width/ob.dimensions.x
        data.offset=amount
        data.extrude=.035
        ob.parent=pivot
        place(ob,(0,dy,dz),rot(90,0,180))
    place(pivot,(x,27,z),rot(0,angle))
if saloon:
    title('EZ-PZ',31.9,131.9,30.4,gold,7)
    title('vs',32.9,121.3,7.6,white,6,True)
    title('SUNNY',32,108.3,30.3,white,5)
    title('SMILES',32.6,94.7,32.3,white,5)
elif porch:
    title('EZ-PZ',31.9,131.9,30.4,gold,7)
    title('as',32.9,121.3,7.6,white,6,True)
    title('EASY',32,108.3,27.1,white,5)
    title('PETE!',32.6,94.7,29.2,white,5)
else:
    title('BENDER',31.9,131.9,31.4,white,7)
    title('as',32.9,121.3,7.6,gold,6,True)
    title('EZ-PZ',32,108.3,29.8,gold,5)
    title('ROBOT',32.6,94.7,30.6,white,5)
for side in (-1,1):
    x,z=32.7+side*10.6,120.9-side*.86
    polygon('Dash',[(x+side*5.8,25,z-.42*side),(x-side*4.3,25,z-.5+.33*side),
                    (x-side*4.3,25,z+.5+.33*side)],white)

# Keep the lettering in the same normalized frame as the taller body.
art_group=empty('Poster plane',(12,0,112.4))
bpy.context.view_layer.update()
for o in list(scene.collection.objects):
    if o!=art_group and o.parent is None and o.type in ('MESH','CURVE','EMPTY'):
        parent(o,art_group)
art_group.location=(16.35,0,117.5)
art_group.scale=(1.44,)*3
cam.location=(16.35,218,117.5)
cam.rotation_euler=(Vector((16.35,0,117.5))-cam.location).to_track_quat('-Z','Y').to_euler()

def arm(side,wrist,palm,bend,twist=0):
    # Interpolate the same five seams and twelve sleeves as the game rig.
    sign=-1 if side=='L' else 1
    shoulder=rig['Spine2'].matrix_world@Vector((sign*19.24,1.35-2.11,95.45-90.48))
    hand=rig[side+'Hand']
    def curve(t):
        a=shoulder.lerp(bend,t)
        b=bend.lerp(wrist,t)
        return a.lerp(b,t)
    def align(obj,p,axis,twist=0):
        r=axis.normalized().to_track_quat('Z','Y')@rot(0,0,twist)
        base=obj.parent.matrix_world.inverted()
        place(obj,base@p,base.to_quaternion()@r)
    lengths=[0.]
    for j in range(1,97):
        lengths.append(lengths[-1]+(curve(j/96)-curve((j-1)/96)).length)
    for j in range(13):
        length=lengths[-1]*j/12.
        k=next((k for k in range(1,97) if lengths[k]>=length),96)
        t=(k-1+(length-lengths[k-1])/(lengths[k]-lengths[k-1]))/96
        align(rig[side+'Hose%02d'%j],curve(t),curve(t+.001)-curve(t-.001))
    align(hand,wrist,palm,twist)
def ease(x):
    u=max(0.,min(x,1.))
    return u*u*(3.-2.*u)
def pose(frame):
    s=frame/30
    # A small anticipation, thumb and fingers to the brim, then release.
    raised=ease((s-.18)/.59)-ease((s-1.75)/.58)
    tip=ease((s-.78)/.32)-ease((s-1.28)/.46)
    nod=ease((s-.73)/.41)-ease((s-1.38)/.43)
    rig['Head'].rotation_mode='QUATERNION'
    rig['Head'].rotation_quaternion=rot(2.1-6.2*nod,2.1-5*tip,-18+16*ease(s/.69)-16*ease((s-1.45)/.86))
    rig['Spine2'].rotation_mode='QUATERNION'
    rig['Spine2'].rotation_quaternion=rot(-2.4*nod,-1.4+raised*1.66,-15+2.1*sin(3*s))
    hat.rotation_mode='QUATERNION'
    hat.rotation_quaternion=rot(-4.1*tip,3.4*tip,0)
    hat.location=hat_rest+Vector((0,0,.48*tip))
    gaze=rig['Gaze']
    gaze.location.x=-1.52+.65*ease((s-.15)/.49)-.61*ease((s-1.43)/.32)
    gaze.location.z=16.62+.33*raised-.72*nod
    for key,sign in (('BrowL',1),('BrowR',-1)):
        rig[key].location.z=20.33+.46*sign*sin(4*s)-.56*nod
    left_shutter.hide_render=not 1.015<=s<=1.285
    wink.hide_render=left_shutter.hide_render
    rig['Jaw'].location.z=1.73-1.12*exp(-((s-.54)/.105)**2)-1.24*exp(-((s-1.86)/.12)**2)
    bpy.context.view_layer.update()
    target=hat.matrix_world@Vector((-18.28,16.15,.59))
    aim=Vector((6.1,-3.55,7.28)).normalized()
    wrist=Vector((-24.3,11.88,73.6)).lerp(target-aim*9.19,raised)
    wrist+=Vector((-5.21*sin(pi*raised),7.88*sin(pi*raised),0))
    arm('L',wrist,Vector((-.16,.43,-.96)).lerp(aim,raised),
        Vector((-35-4*sin(pi*raised),3+10*raised,91+5*raised)),-16+112*raised)
    arm('R',Vector((21.85,12.48,81.17)),Vector((-.74,.24,-.65)),Vector((41.2,2.65,79.21)),20)
    for i,o in enumerate(titles):
        a=(s-[.01,.15,.26,.33][i])/.23
        scale=.001+ease(a)*(.999+.085*sin(pi*min(1,max(0,a-.44)))*exp(-2*max(0,a-.86)))
        o.scale=(scale,)*3
    for i,o in enumerate(stars):
        o.scale=(.85+.28*sin(s*5+i*2.5),)*3
        o.rotation_euler.y=.22*sin(3*s+i)
    cam.data.ortho_scale=1.44*(80.-3.6*ease(s/2.33)-1.65*ease((s-2.37)/.21))
    bpy.context.view_layer.update()

def render(path,frame):
    pose(frame)
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

def bake():
    scene.frame_start,scene.frame_end=1,78
    for i in range(78):
        pose(i)
        for obj in (*rig.values(),hat,*titles,*stars):
            for key in ('location','scale','rotation_quaternion' if obj.rotation_mode=='QUATERNION' else 'rotation_euler'):
                obj.keyframe_insert(data_path=key,frame=i+1)
        for o in (left_shutter,wink):
            o.keyframe_insert(data_path='hide_render',frame=i+1)
            o.hide_viewport=o.hide_render
            o.keyframe_insert(data_path='hide_viewport',frame=i+1)
        cam.data.keyframe_insert(data_path='ortho_scale',frame=i+1)
    for name in ('Bangers','Kalam'):
        bpy.data.texts.load(str(root/'assets/controls-book/fonts'/(name+'-OFL.txt')),internal=True)
    for font in (bold,note):font.pack()
    scene.frame_set(35)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.overlay.show_overlays=False
    for o in scene.objects:
        if o.type in ('MESH','FONT','CURVE') and o.active_material:
            tex=next((n for n in o.active_material.node_tree.nodes if n.type=='EMISSION'),None)
            if tex:o.active_material.diffuse_color=tuple(tex.inputs[0].default_value)
    bpy.context.preferences.filepaths.save_version=0
    scene.render.filepath='//EZ-PZ-title-'
    filename='EZ-PZ-Saloon-Title.blend' if saloon else 'EZ-PZ-Goodsprings-Title.blend' if porch else 'Easy-Peasy-Title.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'outputs'/filename),compress=True)

if preview:
    for f in (0,17,34,62,77):render(work/('pose%d.png'%f),f)
elif '--bake' in sys.argv:
    bake()
else:
    pic=work/'title-frame.png'
    dest=work/('saloon-title.mp4' if saloon else 'porch-title.mp4' if porch else 'opener.mp4')
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','image2pipe','-framerate','30','-vcodec','png',
         '-i','pipe:0','-vf','format=yuv420p','-c:v','libx264','-preset','fast','-crf','14',str(dest)]
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for i in range(78):
            render(pic,i)
            enc.stdin.write(pic.read_bytes())
    finally:
        pic.unlink(missing_ok=True)
        enc.stdin.close()
        if enc.wait(timeout=45):raise RuntimeError('Title encoding failed')
