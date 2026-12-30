"""Desert pilgrimage. Blender background render, metre scale."""
import bpy as b,math,sys,random,json
from math import sin,cos,pi,sqrt
from pathlib import Path
from mathutils import Vector
from mathutils.noise import noise_vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
exec((root/'tools/portal-blender.py').read_text().split('dirt=mat(')[0])
s.render.resolution_percentage=82
s.cycles.samples=4
s.render.fps=24
random.seed(841)
R=random.uniform
def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def empty(name,p=(0,0,0),parent=None):
    o=b.data.objects.new(name,None);s.collection.objects.link(o);o.parent=parent;o.location=p;return o
def mesh(name,verts,faces,m,parent=None):
    data=b.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    o=b.data.objects.new(name,data);s.collection.objects.link(o);o.parent=parent
    return face(o,m)
def loft(name,p,rows,m,parent=None,n=32,ruffle=0):
    v=[];f=[]
    for j,(z,rx,ry) in enumerate(rows):
        for k in range(n):
            a=2*pi*k/n;l=1+ruffle*(sin(9*a+.2*j)+.4*sin(14*a))
            v.append((rx*l*cos(a),ry*l*sin(a),z))
            if j:
                q=(j-1)*n+k;r=(j-1)*n+(k+1)%n
                f.append([q,r,r+n,q+n])
    f.extend([list(reversed(range(n))),list(range(len(v)-n,len(v)))])
    o=mesh(name,v,f,m,parent);o.location=p
    for poly in o.data.polygons:poly.use_smooth=len(poly.vertices)==4
    return o
def sphere(p,size,m,parent=None):
    b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14)
    o=face(b.context.object,m);o.parent=parent;o.location=p;o.scale=size
    for poly in o.data.polygons:poly.use_smooth=True
    return o
def tube(pts,m,r=.012,parent=None):
    c=b.data.curves.new('cord','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=2
    sp=c.splines.new('POLY');sp.points.add(len(pts)-1)
    for v,p in zip(sp.points,pts):v.co=(*p,1)
    o=b.data.objects.new('wire',c);o.parent=parent;s.collection.objects.link(o);return face(o,m)
def luminous(name,col,power):
    m=mat(name,col)
    n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    n.inputs['Emission Color'].default_value=(*col,1)
    n.inputs['Emission Strength'].default_value=power
    return m
dust=mat('Ochre',(.56,.298,.135),.91,0,550)
clay=mat('Ironstone',(.32,.096,.042),.9,0,21)
rock=mat('Scoria',(.17,.084,.042),.92,0,9)
scrub=mat('Agave',(.117,.133,.028),.85,0,10)
wood=mat('Timber',(.094,.052,.027),.8,0,20)
cloth=mat('Twill',(.063,.08,.083),.9,0,36)
hide=mat('Cowhide',(.089,.034,.012),.66,0,19)
canvas=mat('Pack',(.195,.144,.058),.85,0,36)
boot=mat('Boots',(.026,.013,.008),.49,0,13)
rust=mat('Ochre wool',(.49,.051,.014),.85,0,72)
brass=mat('Brass',(.76,.38,.063),.37,.64)
trim=mat('Bone',(.76,.56,.29),.6)
blue=luminous('Ion arc',(.05,1,.66),6)
seed=luminous('Hot flecks',(1,.51,.068),6)
# Layered eroded terrain, access road and mineral shelves.
def land(x,y):
    f=max(0,abs(x)-.48)
    return min(1,f*.48)*(.17*sin(x*.79+y*.54)+.13*cos(y*1.1-x*.37)+.047*sin(y*3.6+x*2.7))+min(f*.054,3)*(.65+.55*sin(x*.29+y*.094))
v=[];f=[];N=147
for a in range(N):
    for j in range(N):
        x=(j-73)*.46;y=(a-73)*.81
        v.append((x,y,land(x,y)))
        if a*j:
            i=a*N+j;f.append([i-N-1,i-N,i,i-1])
ground=mesh('Mojave',v,f,dust)
for p in ground.data.polygons:p.use_smooth=True
b.ops.mesh.primitive_plane_add(size=1800,location=(0,0,-.17));face(b.context.object,dust)
for j in range(70):
    a=R(-pi,pi);r=R(52,140);x,y=r*cos(a),r*sin(a)
    h=R(.055,.24)*r;w=R(.35,1.2)*h
    loft('Mesa',(x,y,-1),[(0,2.1*w,w*2),(.33*h,w,w),(.4*h,w*.8,w*.9),(.88*h,w*.68,w*.76),(.9*h,w*.75,w*.79),(h,w*.5,w*.65)],clay if j%3 else rock,n=11,ruffle=.15)
def chunks(m,N,tall=False):
    v=[];f=[]
    for i in range(N):
        x,y=R(-17,17),R(-38,25)
        if abs(x)<.52:continue
        z=land(x,y);r=R(.033,.29)*min(1,abs(x)*.55)
        if tall:
            for _ in range(13):
                a,h=R(0,6.28),R(.43,1.6)*r
                k=len(v);v.extend([(x-.022,y,z-.05),(x+.019,y+.012,z-.05),(x+cos(a)*r,y+sin(a)*r,z+h)])
                f.append([k,k+1,k+2])
        else:
            k=len(v)
            h=r*R(.18,.71)
            for j in range(6):
                a=j*pi/3;v.append((x+cos(a)*r,y+sin(a)*r*.8,z-R(.02,.08)))
            for j in range(6):
                a=j*pi/3+.26;v.append((x+cos(a)*r*R(.3,.78),y+sin(a)*r*.48,z+h*R(.58,1.15)))
            for j in range(6):f.append([k+j,k+(j+1)%6,k+6+(j+1)%6,k+6+j])
            f.append(list(range(k+6,k+12)))
    mesh('Shale and brush',v,f,m)
chunks(rock,1430);chunks(scrub,740,True)
for i in range(-3,7):
    y=i*14+4;x=5
    box((x,y,2.5),(.177,.17,5.55),wood)
    box((x,y,4.97),(2.4,.135,.16),wood)
    for dx in [-.96,.96]:
        box((x+dx,y,5.12),(.102,.11,.23),cloth)
        tube([(x+dx,y+j,5.2-.7*sin(j*pi/14)) for j in range(15)],boot,.016)
for x,y in [(-3,-18),(-5,-6),(3.5,-9),(-7,6),(6,8),(-8,17),(2.68,2.33),(-4,-29),(6,-25)]:
    z=land(x,y)
    for dx in (-1,1):
        tube([(x,y,z-.24),(x-.05,y,z+1.31),(x+dx*.65,y,z+1.53),(x+dx*.72,y,z+2.14)],scrub,.108)
    tube([(x,y,z),(x-.08,y,z+2.77)],scrub,.145)
# Traveler in a red serape, bedroll, webbing, leather boots and a battered hat.
body=empty('Traveler')
torso=empty('Chest',parent=body)
loft('Jacket',(0,0,0),[(-.15,.19,.13),(.08,.17,.125),(.35,.214,.147),(.49,.228,.109),(.54,.132,.097)],cloth,torso,ruffle=.032)
loft('Belt',(0,0,0),[(-.028,.201,.141),(.036,.197,.138)],hide,torso)
for side in [-1,1]:
    box((side*.175,-.052,-.019),(.103,.145,.14),hide,.018,torso)
    box((side*.176,-.123,.003),(.095,.022,.072),canvas,.01,torso)
    box((side*.178,-.139,.001),(.022,.013,.021),brass,.004,torso)
sphere((0,.032,.628),(.113,.119,.151),boot,torso)
for j in range(3):
    loft('Scarf',(0,.025,.491+j*.039),[(0,.159,.143),(.042,.155,.126),(.065,.115,.108)],rust,torso,ruffle=.038)
hat=empty('Hat',(0,.04,.731),torso);hat.rotation_euler.x=-.105
loft('Brim',(0,0,0),[(0,.229,.216),(.011,.228,.218),(.021,.148,.161),(.027,.121,.141),(.113,.106,.116),(.123,.096,.111)],hide,hat,ruffle=.017)
loft('Hat band',(0,0,0),[(.029,.124,.142),(.055,.119,.137)],boot,hat)
loft('Poncho',(0,0,0),[(.255,.313,.213),(.276,.319,.21),(.438,.286,.18),(.501,.241,.135),(.532,.121,.11)],rust,torso,ruffle=.031)
for z in [.284,.309]:loft('Woven band',(0,0,z),[(0,.322,.215),(.009,.319,.214)],trim,torso,ruffle=.031)
box((0,-.183,.241),(.36,.216,.436),canvas,.057,torso)
box((0,-.285,.337),(.346,.063,.159),hide,.028,torso)
box((0,-.303,.156),(.279,.08,.152),canvas,.022,torso)
roll=loft('Blanket',(0,-.22,.495),[(-.244,.074,.078),(.244,.074,.078)],cloth,torso,ruffle=.02)
roll.rotation_euler.y=pi/2
for x in [-.115,.115]:
    box((x,-.346,.244),(.025,.016,.338),hide,.005,torso)
    box((x,-.362,.274),(.042,.012,.048),brass,.005,torso)
    ring=loft('Strap',(x,-.22,.495),[(-.013,.08,.083),(.013,.08,.083)],hide,torso);ring.rotation_euler.y=pi/2
limbs=[]
for side in [-1,1]:
    thigh=empty('Thigh',parent=body);shin=empty('Shin',parent=body);foot=empty('Foot',parent=body)
    loft('Denim',(0,0,0),[(-.46,.071,.079),(-.38,.084,.09),(-.12,.095,.11),(0,.08,.085)],cloth,thigh,ruffle=.03)
    loft('Gaiter',(0,0,0),[(-.45,.064,.071),(-.245,.076,.087),(-.205,.084,.094),(-.16,.069,.08),(0,.064,.074)],hide,shin,ruffle=.02)
    sphere((0,0,0),(.073,.079,.082),cloth,shin)
    box((0,.045,0),(.139,.273,.137),boot,.046,foot)
    box((0,.047,-.055),(.145,.281,.036),boot,.012,foot)
    upper=empty('Sleeve',(side*.202,0,.428),torso)
    lower=empty('Forearm',(side*.054,0,-.287),upper)
    loft('Sleeve',(side*.038,0,0),[(-.319,.064,.075),(-.215,.079,.085),(-.09,.082,.093),(0,.068,.07)],cloth,upper,ruffle=.032)
    loft('Cuff',(0,0,0),[(-.257,.048,.047),(-.21,.055,.065),(-.09,.062,.071),(0,.065,.068)],hide,lower)
    sphere((0,.018,-.301),(.049,.064,.088),boot,lower)
    sphere((-side*.028,.069,-.292),(.023,.029,.046),boot,lower)
    limbs.append((side,thigh,shin,foot,upper,lower))
def q(o,a,c):
    o.location=a;o.rotation_euler=(Vector(c)-Vector(a)).to_track_quat('-Z','Y').to_euler()
def walk(y,amount,lean):
    phase=y/1.32
    body.location=(0,y,0)
    hip=.945-.035*amount*cos(4*pi*phase)-.038*lean
    torso.location=(.019*sin(phase*2*pi),0,hip)
    torso.rotation_euler=(-.09-.44*lean,.035*amount*sin(phase*2*pi),.11*amount*cos(phase*2*pi))
    for side,thigh,shin,foot,upper,lower in limbs:
        t=(phase+(.5 if side>0 else 0))%1
        u=max(0,(t-.58)/.42)
        ahead=(.3828-1.32*t+1.32*smooth(u))*amount
        h=Vector((.102*side,0,hip))
        p=Vector((side*.11,ahead,.075+.146*amount*sin(u*pi)**2))
        v=p-h;mid=(h+p)*.5
        knee=mid+Vector((0,-v.z,v.y)).normalized()*sqrt(max(.0001,.46**2-v.length_squared/4))
        q(thigh,h,knee);q(shin,knee,p);foot.location=p;foot.rotation_euler.x=-.29*sin(2*pi*u)*amount
        upper.rotation_euler.x=-.47*amount*cos(2*pi*(t-.08))+.12+lean*.63
        lower.rotation_euler.x=.29+.112*amount*sin(2*pi*t)+.5*lean
# A world shader with a horizon band, cloud streaks, and a changing sun position.
s.world.use_nodes=True
tree=s.world.node_tree
def node(t):return tree.nodes.new(t)
def link(a,b):tree.links.new(a,b)
bg=next(n for n in tree.nodes if n.type=='BACKGROUND')
coords=node('ShaderNodeTexCoord').outputs['Normal']
sep=node('ShaderNodeSeparateXYZ');link(coords,sep.inputs[0])
scale=node('ShaderNodeMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=-2.6;link(sep.outputs[2],scale.inputs[0])
ramp=node('ShaderNodeValToRGB');link(scale.outputs[0],ramp.inputs[0])
ramp.color_ramp.elements.new(.46)
cloud=node('ShaderNodeTexNoise');cloud.inputs['Scale'].default_value=4;cloud.inputs['Detail'].default_value=6
vec=node('ShaderNodeVectorMath');vec.operation='MULTIPLY';vec.inputs[1].default_value=(1,1,6);link(coords,vec.inputs[0]);link(vec.outputs[0],cloud.inputs[0])
cr=node('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.51;cr.color_ramp.elements[1].position=.69
link(cloud.outputs[0],cr.inputs[0])
mix=node('ShaderNodeMixRGB');link(cr.outputs[0],mix.inputs[0]);link(ramp.outputs[0],mix.inputs[1]);link(mix.outputs[0],bg.inputs[0])
b.ops.object.light_add(type='SUN');sun=b.context.object;sun.data.angle=.065
sunmat=luminous('Sunlight',(1,.64,.26),8)
disc=sphere((0,0,0),(5,5,5),sunmat)
palettes=[
((1.42,1.04,.63),(.31,.59,.85),(.057,.193,.437),(.84,.8,.78),(1,.83,.61),6.4,(-.7,.42,.72),.032),
((1.84,.58,.09),(.42,.083,.048),(.018,.021,.099),(.61,.105,.034),(1,.38,.09),7.2,(.24,1,.19),.067),
((.121,.233,.446),(.036,.077,.18),(.011,.023,.072),(.068,.102,.192),(.39,.64,1),1.95,(-.17,1,.245),.035),
((1.21,.464,.13),(.35,.12,.119),(.041,.102,.205),(.57,.21,.132),(1,.53,.23),5.6,(-.34,1,.23),.049),
((.67,.23,.088),(.14,.066,.128),(.012,.038,.097),(.23,.108,.115),(1,.49,.21),5.1,(.51,1,.15),.061)]
def sky(j):
    low,mid,hi,cl,col,energy,pos,sz=palettes[j]
    for el,c in zip(ramp.color_ramp.elements,[low,mid,hi]):el.color=(*c,1)
    mix.inputs[2].default_value=(*cl,1)
    sun.data.energy=energy;sun.data.color=col
    sun.rotation_euler=Vector(pos).to_track_quat('Z','Y').to_euler()
    disc.location=Vector(pos).normalized()*185
    disc.scale=(185*sz,)*3
    sh=next(n for n in sunmat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    sh.inputs['Emission Color'].default_value=(*col,1)
    sh.inputs['Emission Strength'].default_value=3 if j==2 else 13
# Actual Kupo book plates from the locally installed archive.
book=empty('Kupo',(0,-.1,.012));book.rotation_euler.z=-.23
box((0,0,.012),(.282,.375,.025),hide,.006,book)
box((0,0,.031),(.269,.358,.026),trim,.004,book)
def page(i,p,parent):
    m=mat('Book '+str(i),(.6,.5,.3))
    tr=m.node_tree;tex=tr.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(work/f'page{i}.dds'));tex.image.pack()
    tr.links.new(tex.outputs[0],next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'])
    b.ops.mesh.primitive_plane_add(size=2)
    o=face(b.context.object,m);o.parent=parent;o.location=p;o.scale=(.138,.185,1)
    return o
cover=page(0,(0,0,.045),book)
other=page(2,(0,0,.0449),book)
inside=page(1,(-.276,0,.043),book)
glow=light('Under the cover',(0,-.02,.134),(.13,1,.57),0,.095)
arch=empty('Door',(0,.5,1.42))
def ring(rad,n,r,offset,m):
    pts=[]
    for i in range(241):
        a=2*pi*i/240;rr=rad+.015*sin(n*a+offset)
        pts.append((rr*cos(a),.046*sin(a*6+offset),rr*sin(a)))
    tube(pts,m,r,arch)
ring(1.35,5,.021,0,blue);ring(1.42,7,.008,1,seed);ring(1.375,9,.009,2,blue)
ring(1.485,4,.004,1,blue)
for k in range(40):
    a=k*pi/20
    box((1.46*cos(a),0,1.46*sin(a)),(.075,.025,.016 if k%5 else .054),seed,.005,arch).rotation_euler.y=-a
vortex=luminous('Veil',(.06,.43,.32),2)
tr=vortex.node_tree;sh=next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED')
n=tr.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=4;n.inputs['Detail'].default_value=7;n.inputs['Distortion'].default_value=1.4
vr=tr.nodes.new('ShaderNodeValToRGB');vr.color_ramp.elements[0].color=(.001,.013,.025,1);vr.color_ramp.elements[0].position=.34
vr.color_ramp.elements[1].position=.672;vr.color_ramp.elements.new(.545).color=(.005,.68,.534,1)
tr.links.new(n.outputs[0],vr.inputs[0]);tr.links.new(vr.outputs[0],sh.inputs['Emission Color'])
sphere((0,.036,0),(1.351,.026,1.351),vortex,arch)
aura=light('Portal spill',(0,.15,1.35),(.035,.96,.72),0,1.2)
for m in [blue,seed]:
    v=[];f=[]
    for _ in range(480):
        a=R(0,2*pi);r=1.35+random.random()**2*.95;u=R(.001,.01)
        x,z=cos(a)*r,sin(a)*r;y=R(-.67,.27)
        i=len(v);v.extend([(x-u,y,z),(x+u,y,z),(x-u*5*sin(a),y,z+u*5*cos(a))]);f.append((i,i+1,i+2))
    mesh('Motes',v,f,m,arch)
b.ops.object.camera_add();cam=b.context.object;s.camera=cam
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=4.5
def camera(p,aim,lens):
    cam.location=p;ref=Vector(aim)-Vector(p)
    cam.rotation_euler=ref.to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens;cam.data.dof.focus_distance=ref.length
def shot(i):
    t=i/24
    # Different legs of the same journey. Screen direction stays consistent.
    phase=0;lean=0;stride=1;show=False
    if i<108:
        sky(0);y=-28+t*1.2
        camera((2.9-.25*t,y-7+t*.51,1.54+.3*sin(.38*t)),(0,y+1,.96),42)
    elif i<204:
        sky(1);u=t-4.5;y=-21+u*1.15
        camera((-.97+u*.36,y-3.56,.32+u*.13),(0,y,1.05),34)
    elif i<300:
        sky(2);u=t-8.5;y=-16+u*1.26
        camera((1.94-.56*u,y-7.1,1.06),(0,y+1,1.39),40)
    elif i<390:
        sky(0);u=t-12.5;y=-11+u*1.16
        camera((2.1,y-1.14+.38*u,.28),(0,y,.43),42)
    elif i<534:
        sky(3);u=t-16.25
        y=-.89-5.69*max(0,1-u/5.25)**1.22;stride=min(1,max(0,5.25-u)*1.25)
        p=smooth((u-.8)/5)
        lean=.97*smooth((u-4.6)/1.39)
        camera((1.29-.76*p,y-2.22+2.87*p,1.3-.16*p),(0,y+.5+.26*p,1.04-p*.975),40+14*p)
        glow.energy=1.95*smooth((u-2)/3)*(1+.4*sin(t*7))
    else:
        sky(4);show=True;u=t-22.25;phase=smooth(u/3.25)
        glow.energy=2.2+sin(t*5)
        lean=1-smooth(u/2.9)
        y=-.89+max(0,u-4.7)*.96
        stride=smooth((u-4.65)/.54)
        p=smooth((u-4.54)/4.31)
        camera((1.55-1.55*p,-4.72+5.18*p,1.48-.57*sin(u*.85)*(1-p)),(0,.43,.54+.84*phase),41-10*p)
    # Hide the tiny discovery props until the reveal.
    book.hide_render=i<390
    cover.hide_render=show
    inside.hide_render=other.hide_render=not show
    arch.scale=(max(.0001,phase),max(.0001,phase),max(.0001,phase))
    arch.location.z=.065+phase*1.36
    arch.rotation_euler.y=-u*.51 if show else 0
    aura.energy=phase*118
    n.inputs['W'].default_value=t*.35
    walk(y,stride,lean)
    b.context.view_layer.update()
def render(i):
    s.render.filepath=str(work/f'trek{i:04}.jpg')
    b.ops.render.render(write_still=True)
if '--proof' in sys.argv:
    for i in (45,145,260,345,465,525,560,626,671,708,727):shot(i);render(i)
else:
    s.frame_end=744
    # The scene driver is bundled so the saved file stays editable.
    b.data.texts.load(str(Path(__file__).resolve()))
    shot(627)
    b.ops.wm.save_as_mainfile(filepath=str(out/'FC-Wanderer.blend'))
    for i in range(744):
        if i>=723:break
        shot(i);render(i)
