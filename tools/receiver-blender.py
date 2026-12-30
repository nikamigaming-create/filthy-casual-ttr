"""A Bakelite and enamel radio receiver with an open picture gate."""
from pathlib import Path
import bpy as b, math
root=Path(__file__).resolve().parents[1]
out=root/'outputs';work=root/'work/portal'
exec((root/'tools/portal-blender.py').read_text().split('box((0,0,-.22)')[0])
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.cycles.samples=28
dark=mat('Blackened steel',(.023,.024,.019),.5,.75,37)
paint=mat('Worn petrol enamel',(.034,.118,.093),.39,.56,42)
brass=mat('Aged brass',(.49,.245,.067),.35,.79,16)
red=mat('Oxide red',(.47,.041,.01),.38,.2,18)
cream=mat('Dial card',(.81,.61,.28),.6,.07)
amber=mat('Tungsten',(.8,.31,.035))
mint=mat('Phosphor',(.08,.59,.27))
for g,c in [(mint,(.29,1,.54,1)),(amber,(1,.4,.09,1))]:
    shader=next(n for n in g.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Emission Color'].default_value=c;shader.inputs['Emission Strength'].default_value=2.6
def disk(x,y,z,r,d,m,k=72):
    b.ops.mesh.primitive_cylinder_add(vertices=k,radius=r,depth=d,location=(x,y,z))
    o=face(b.context.object,m);bevel(o,min(.035,d*.23));return o
def screw(x,y,z):
    disk(x,y,z,.099,.06,brass,10)
    box((x,y,z+.036),(.13,.022,.011),dark,.003).rotation_euler.z=3*x-y
def ribbed(x,y,z,r):
    disk(x,y,z,r*1.25,.1,brass)
    disk(x,y,z+.14,r,.32,black)
    disk(x,y,z+.31,r*.76,.07,dark)
    for k in range(32):
        a=k*math.pi/16
        box((x+r*math.sin(a),y+r*math.cos(a),z+.14),(.043,.027,.25),dark,.01).rotation_euler.z=-a
    box((x,y+.6*r,z+.35),(.055,.54*r,.015),ivory)
def led(x,y,z,m):
    disk(x,y,z,.122,.075,dark);disk(x,y,z+.055,.075,.06,m)
box((0,0,-.56),(21.5,12,.85),dark,.13)
box((0,0,-.12),(19.06,10.8,.32),paint,.15)
for size,z,m in [(10.09,.09,brass),(9.91,.14,dark),(9.66,.22,black),(9.35,.27,brass),(9.23,.3,dark)]:
    box((0,0,z),(size,size+.62,.15),m,.075)
for x in (-7.135,7.135):
    box((x,0,.12),(3.84,9.96,.19),dark,.094)
    box((x,0,.19),(3.71,9.83,.15),paint,.072)
    for sign in (-1,1):
        for v in [-4.62,4.62]:screw(x+1.56*sign,v,.3)
    for k in range(8):
        box((x,4.48-.115*k,.28),(2.48,.055,.05),dark,.024)
    for k in range(13):
        y=-4.4+k*.138
        box((x,y,.267),(2.75,.091,.048),black,.023)
        box((x,y+.054,.293),(2.74,.024,.047),brass,.009)
x=-7.135
for r,z,m in [(1.46,.31,dark),(1.34,.39,brass),(1.2,.45,black),(1.12,.5,cream)]:disk(x,1.75,z,r,.13,m)
for k in range(31):
    a=(k-15)*.087
    box((x+.887*math.sin(a),1.75+.887*math.cos(a),.57),(.022,.2 if k%5==0 else .1,.012),red if k>23 else black,.003).rotation_euler.z=-a
text('VU',(x,2.03,.58),.26,black,'FRADM',.01)
box((x+.18,1.76,.604),(.036,1.38,.02),red,.008).rotation_euler.z=-.35
disk(x,1.23,.61,.136,.06,black)
for k in range(7):led(x+(k-3)*.35,-.12,.28,mint if k<4 else amber if k<6 else red)
ribbed(x,-1.47,.33,.695)
x=7.135
box((x,2.28,.34),(3.1,1.52,.18),brass,.08)
box((x,2.28,.435),(2.95,1.39,.08),black,.038)
for k in range(41):
    box((x+(k-20)*.065,2.27,.49),(.014,.37 if k%5==0 else .13,.014),amber,.002)
for k,v in enumerate(('54','70','90','120','160')):
    text(v,(x+(k-2)*.56,2.69,.498),.156,cream,'FRADM',.005)
box((x-.46,2.28,.517),(.039,1.12,.019),red)
text('AM   •   FM',(x,1.854,.496),.173,ivory,'FRADM',.003)
ribbed(x-.79,.55,.33,.478);ribbed(x+.79,.55,.33,.478)
for k in range(4):
    xx=x+(k-1.5)*.675
    box((xx,-1.3,.328),(.55,1.485,.145),dark,.064)
    box((xx,-1.28,.463),(.415,1.13,.25),red if k==0 else black,.055).rotation_euler.x=.19 if k==0 else -.18
    box((xx,-1.1,.64),(.245,.042,.029),ivory)
    led(xx,-2.25,.3,amber if k==0 else dark)
light('Strip',(-6,6,7),(1,.66,.32),765,2.5)
light('Signal',(0,-1,2),(.21,1,.55),335,1.9)
light('Dial glow',(7,2.5,1.5),(1,.39,.07),38,.95)
light('Bounce',(7,-4,5),(.29,.64,.78),524,2.4)
b.ops.object.camera_add(location=(0,0,22));cam=b.context.object;s.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=19.2
s.render.filepath='//FC-Receiver.png'
b.ops.wm.save_as_mainfile(filepath=str(out/'FC-Receiver.blend'))
s.render.filepath=str(work/'receiver.png')
b.ops.render.render(write_still=True)
