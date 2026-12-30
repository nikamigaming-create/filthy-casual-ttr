"""Physical inserts for Return to Goodsprings."""
from pathlib import Path
from math import sin,cos,pi
exec((Path(__file__).parent/'portal-blender.py').read_text().split('dirt=mat(')[0].replace("work=root/'work/portal'","work=root/'work/return-to-goodsprings'"))
s.render.resolution_x=1440;s.render.resolution_y=810;s.render.threads=2;s.render.fps=24
s.cycles.samples=6;s.cycles.max_bounces=2
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
R=random.uniform
ink=mat('Letterpress',(.023,.014,.009),.8)
red=mat('Vermilion',(.39,.014,.005),.64,0,32)
wood=mat('Timber',(.19,.066,.023),.88,0,22)
steel=mat('Gunmetal',(.093,.075,.064),.47,.73,33)
paper=mat('Pulp',(.71,.54,.31),.92,0,8)
gold=mat('Brass',(.83,.39,.074),.28,.65,44)
ivory=mat('Ivory enamel',(.92,.71,.35),.34,.16,34)
enamel=mat('Viridian',(.009,.052,.039),.36,.61,55)
for m in (paper,red,ivory,enamel,gold,wood):
    for n in m.node_tree.nodes:
        if n.type=='BUMP':n.inputs['Strength'].default_value=.085
        if n.type=='VALTORGB':
            for e in n.color_ramp.elements:
                e.color=tuple(.36*c+.64*v for c,v in zip(e.color, next(node for node in m.node_tree.nodes if node.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value))
for j in range(-6,7):
    box((0,j*.91,-.17),(13,.895,.32),wood,.022)
for sign in (-1,1):box((0,0,.04),(.67,11,.11),red,.01).rotation_euler.z=.72*sign
def words(x,y,z,label,width,material,font,deep=.002):
    obj=text(label,(x,y,z),1,material,font,deep)
    obj.data.bevel_depth=.0005 if deep<.01 else .004
    b.context.view_layer.update()
    obj.scale=(width/obj.dimensions.x,)*3
    return obj
# Torn margins on a sun-bleached sheet.
vs=[(0,0,.117)];faces=[]
for x,y,dx,dy in [(-2.31,-1.54,4.62,0),(2.31,-1.54,0,3.08),(2.31,1.54,-4.62,0),(-2.31,1.54,0,-3.08)]:
    for j in range(120):
        u=j/120
        vs.append((x+u*dx+R(-.024,.024),y+u*dy+R(-.023,.023),.116+R(-.003,.006)))
for j in range(480):faces.append((0,j+1,(j+1)%480+1))
data=b.data.meshes.new('Stock');data.from_pydata(vs,[],faces)
o=b.data.objects.new('Posting',data);s.collection.objects.link(o);face(o,paper)
for y in (-1.337,1.33,.46,.41,-.27):box((0,y,.127),(4.24,.016,.004),ink,0)
for x in (-2.12,2.12):box((x,0,.127),(.019,2.67,.004),ink,0)
words(0,.934,.13,'EVICTION',3.66,red,'ROCKEB')
words(0,.087,.13,'GOODSPRINGS  /  LOT 07',3.48,ink,'courbd')
words(0,-.633,.13,'OUT BY SUNDOWN',3.83,ink,'ROCKB')
words(0,-1.09,.13,'P O W D E R    G A N G E R S',2.91,red,'courbd')
for x,y in [(-1.94,1.21),(1.96,1.2),(-1.97,-1.21)]:
    b.ops.mesh.primitive_cylinder_add(vertices=12,radius=.087,depth=.046,location=(x,y,.148))
    face(b.context.object,steel);bevel(b.context.object,.007)
    box((x,y,.172),(.112,.012,.003),ink,0).rotation_euler.z=x
# Weathered maker's plate on the opposite end of the board.
box((15,0,-.08),(20,11,.26),steel,.09)
for size,z,m in [((7.44,3.36,.16),.13,gold),((7.33,3.25,.14),.18,enamel),((7.05,2.97,.1),.23,gold),((7,2.92,.1),.24,enamel)]:box((15,0,z),size,m,.06)
for x in (11.77,18.23):
    for y in (-1.24,1.24):
        b.ops.mesh.primitive_cylinder_add(vertices=6,radius=.132,depth=.09,location=(x,y,.326))
        bevel(face(b.context.object,gold),.01)
words(15,1.01,.30,'F I L T H Y   C A S U A L S',3.69,gold,'ROCKB',.037)
words(15,.516,.30,'R E T U R N   T O',1.82,ivory,'ROCKB',.021)
words(15,-.197,.30,'GOODSPRINGS',6.35,ivory,'BERNHC',.039)
words(15,-1.048,.30,'astr0n1c',1.48,gold,'ROCKB',.027)
for x in (13.02,16.98):
    for y in (.531,-1.05):box((x,y,.31),(1.62,.019,.03),gold,.006)
key=light('Lamp',(-2,2,4),(1,.64,.36),524,1.75)
rim=light('Back',(3,2,2),(.29,.58,1),144,1)
b.ops.object.camera_add();cam=b.context.object;s.camera=cam
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=1.9;cam.data.lens=50
for j in ([0,69,72,143] if '--proof' in sys.argv else range(144)):
    p=(j%72)/71;end=j>=72;cx=15 if end else 0
    pos=Vector((15.6-p*.85,-2.7+p*2.5,12.66+p)) if end else Vector((-1.72+p*1.85,.69-p*.94,10.12-p*1.28))
    vec=Vector((cx,0,.35 if end else .127))-pos
    cam.location=pos;cam.rotation_euler=Vector((0,0,-1)).rotation_difference(vec.normalized()).to_euler();cam.rotation_euler.z+=.036*(1-p)
    cam.data.dof.focus_distance=vec.length
    b.data.objects['Lamp'].location=(cx-3+4*p,2.1,4.42);b.data.objects['Back'].location=(cx+3,-1.3,2.55)
    key.energy=710 if end else 485+33*sin(p*28)
    rim.energy=335 if end else 131
    s.render.filepath=str(work/f'plate{j:03}.jpg');b.ops.render.render(write_still=True)
