"""Original FC enamel motorway badge. Render after portal-blender.py."""
from pathlib import Path
import math
import bpy as b
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
work=root/'work/portal';out=root/'outputs'
code=(root/'tools/portal-blender.py').read_text()
exec(code[:code.index('box((0,0,-.22)')])
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.resolution_percentage=90
s.cycles.samples=12
teal=mat('Petrol enamel',(.006,.073,.07),.32,.32)
orange=mat('Vermilion',(.87,.086,.014),.32,.31)
yellow=mat('Butterscotch',(1,.51,.04),.25,.24)
def plate(shape,z,m,width=.04):
    mesh=b.data.meshes.new('Pressing')
    mesh.from_pydata([(x,y,z) for x,y in shape],[],[list(range(len(shape)))])
    o=b.data.objects.new('Highway sign',mesh);s.collection.objects.link(o);face(o,m)
    o.modifiers.new('Steel','SOLIDIFY').thickness=.07;bevel(o,width)
    return o
for sign in (-1,1):
    for i in range(3):
        x=4.66-.33*i;y=.43-.27*i
        vv=[(sign*p,q) for p,q in [(2.46,y-.22),(x-.25,y+.12),(x,y+.4),(2.46,y+.05)]]
        plate(vv if sign==1 else vv[::-1],0,ivory if i==1 else yellow)
def badge(r,z,m):
    plate([(x*r,y*r) for x,y in [(-3,-.83),(-2.67,-1.12),(0,-1.55),(2.67,-1.12),(3,-.83),(3,.86),(2.77,1.07),(0,1.45),(-2.77,1.07),(-3,.86)]],z,m)
badge(1,.09,orange);badge(.964,.17,ivory);badge(.931,.25,teal)
for x in [-2.56,2.56]:
    for y in [-.72,.72]:
        b.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.06,location=(x,y,.28))
        face(b.context.object,gold)
def letters(word,y,w,f,m):
    o=text(word,(0,y,.32),1,m,f,.056)
    b.context.view_layer.update()
    o.scale*=w/o.dimensions.x
    return o
letters('FILTHY',.48,3.52,'ROCKEB',ivory)
letters('CASUALS',-.51,4.72,'ROCKEB',yellow)
for sign in [-1,1]:
    pts=[]
    for k in range(8):
        a=k*math.pi/4
        r=.335 if k%2==0 else .088
        pts.append((sign*2.17+r*math.cos(a),.44+r*math.sin(a)))
    plate(pts,.34,orange)
for k in range(3):
    b.ops.mesh.primitive_torus_add(major_radius=.67,minor_radius=.026,major_segments=72,minor_segments=8,location=(0,1.68,.32))
    ring=face(b.context.object,yellow);ring.scale.y=.39;ring.rotation_euler.z=math.pi*k/3
b.ops.mesh.primitive_uv_sphere_add(radius=.133,location=(0,1.68,.32))
face(b.context.object,ivory)
light('Warm key',(-3,3,6),(1,.82,.58),1550,3)
light('Ice rim',(4,-2,3),(.41,.73,1),740,2.4)
light('Gilt',(-1,-4,1),(1,.38,.08),450,1)
sweep=light('Moving reflection',(-4,2,2),(1,.85,.65),150,.9)
b.ops.object.camera_add();cam=b.context.object;s.camera=cam;cam.data.lens=49
for i in range(91):
    t=i/90;u=1-(1-min(t*1.65,1))**4
    cam.location=(6*(1-u),-3*(1-u),8+5.55*u+.36*t)
    cam.rotation_euler=(Vector((0,.32,.18))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=i+1);cam.keyframe_insert('rotation_euler',frame=i+1)
    sweep.users
    ob=b.data.objects['Moving reflection'];ob.location.x=-8+16*t;ob.keyframe_insert('location',frame=i+1)
s.frame_end=91
s.render.filepath='//FC-Logo-'
s.frame_set(91)
b.ops.wm.save_as_mainfile(filepath=str(out/'FC-Logo.blend'))
for i in [90]+list(range(90)):
    s.frame_set(i+1)
    s.render.filepath=str(out/'FC-Logo.png' if i==90 else work/f'logo{i:03}.png')
    b.ops.render.render(write_still=True)
