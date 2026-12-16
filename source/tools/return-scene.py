"""Return to Goodsprings. Metre scale. No screen plates."""
from pathlib import Path
exec((Path(__file__).parent/'threshold.py').read_text().split('# A tunnel')[0])
proof='--proof' in sys.argv
s.render.resolution_percentage=32 if proof else 75
s.cycles.samples=3 if proof else 6
s.render.image_settings.quality=95
s.cycles.transparent_max_bounces=7
s.cycles.volume_step_rate=3
s.cycles.volume_max_steps=54
s.cycles.volume_bounces=0
cam.data.dof.aperture_fstop=4
for o in list(s.objects):
    if o.name.startswith('Mesa') and o.location.y<0:o.scale*=.42
    if o.name=='Mojave':
        for v in o.data.vertices:
            if v.co.y<-42:v.co.y= -42+(v.co.y+42)*5

        for v in o.data.vertices:
            x,y,z=v.co
            if -44<y<-19 and abs(x)<25:v.co.z*=1-smooth((-19-y)/5)
    if o.name.startswith('NVN') and o.location.y<-20:o.hide_render=True
for j in range(220):
    o=b.data.objects['NVN_RockCanyon05:1'].copy();s.collection.objects.link(o)
    x=R(9,67)*(-1 if j%2 else 1);y=R(-121,-50);span=R(.27,1.84)+.12*(abs(x)-9)
    o.location=(x,y,land(x,y)-.17);o.rotation_euler.z=R(0,6.28);o.scale=(span,span,span*R(.55,1.1))
for j in range(45):
    o=b.data.objects['NVN_RockCanyon05:1'].copy();s.collection.objects.link(o);o.scale=(.13,.095,.08)
    x=R(-23,23);y=R(-101,-48)
    o.location=(x,y,land(x,y)-.08);o.rotation_euler.z=R(0,6.28)
# Three strata of distant bluffs, fading into the sunlit dust.
if '--ridge' in sys.argv or '--pickup' not in sys.argv:
    for h in range(3):
        distant=mat('Distant sandstone',[(.23,.093,.061),(.3,.119,.09),(.38,.178,.14)][h],.89,0,39)
        bs=next(n for n in distant.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Emission Color'].default_value=(.36,.168,.118,1)
        bs.inputs['Emission Strength'].default_value=.105+h*.193
        for j in range(33):
            a=2.19+.111*j
            rad=77+h*44+R(-5,5)
            x=cos(a)*rad;y=-72+sin(a)*rad
            z=R(6,18)+h*9+6*sin(j*.58+h)
            w=R(9,18)+h*4
            loft('Basin',(x,y,-2),[(0,1.6*w,w*1.6),(.42*z,w,w),(.48*z,w*.76,w*.81),(.91*z,.65*w,.68*w),(.94*z,.58*w,.61*w),(z,w*.48,w*.49)],distant,n=23,ruffle=.12)
    for j in range(35):
        o=b.data.objects['NVN_RockCanyon05:1'].copy();s.collection.objects.link(o)
        x=R(-31,22);y=R(-151,-107)
        span=R(.91,4.1);o.location=(x,y,-.34);o.scale=(span,span,span*.74)
town=empty('Occupied',(0,-32,0))
groups={}
with np.load(scratch/'town.npz') as db:
    for k in db.files:
        if not k.endswith('_v'):continue
        name=k[:-2];tag=name.rstrip('0123456789')
        if tag not in groups:groups[tag]=empty(tag,parent=town)
        m=mat(name,(.3,.3,.3),.71)
        tree=m.node_tree;sh=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        for slot,file in enumerate(db[name+'_tex']):
            if not file:continue
            tex=tree.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(scratch/file))
            if slot:
                tex.image.colorspace_settings.name='Non-Color';tex.image.alpha_mode='CHANNEL_PACKED'
                nm=tree.nodes.new('ShaderNodeNormalMap');nm.inputs[0].default_value=.62
                tree.links.new(tex.outputs[0],nm.inputs[1]);tree.links.new(nm.outputs[0],sh.inputs['Normal'])
            else:
                tree.links.new(tex.outputs[0],sh.inputs['Base Color'])
                if tag in ('flag','globe','tower','sign','hut','saloon'):tree.links.new(tex.outputs[1],sh.inputs['Alpha'])
        o=mesh(name,db[k].tolist(),db[name+'_tri'].tolist(),m,groups[tag])
        uv=db[name+'_uv'];layer=o.data.uv_layers.new()
        for ln in o.data.loops:layer.data[ln.index].uv=uv[ln.vertex_index]
def place(tag,x,y,z=0,a=0,scale=1):
    g=groups[tag];g.location=(x,y,z);g.rotation_euler.z=a;g.scale=(scale,)*3
    return g
def duplicate(tag,x,y,z,a):
    g=empty(tag,(x,y,z),town);g.rotation_euler.z=a
    for src in groups[tag].children:
        obj=src.copy();obj.parent=g;s.collection.objects.link(obj)
    return g
place('saloon',-6,19,0,0)
place('tower',-8,3,0,0,.78)
place('hut',10,6,2.85,-.15,.87)
place('tank',14,13)
place('sign',-3.9,-6)
place('bag',-4,-3,0,pi/2)
for x in (-13,-8,5,9,13):duplicate('bag',x,-3,0,pi/2)
for x in (-14,15):
    for y in (0,4,8):duplicate('bag',x,y,0,0)
flag=place('flag',-8,3,13,0,.87)
tube([(-8,3,9),(-8,3,14.9)],boot,.061,town)
for x in (-2.2,2.2):
    box((x,-3,2.43),(.23,.27,5),wood,.02,town)
    box((x,-3,4.92),(.31,.32,.13),seed,.02,town)
# The occupiers' painted crossbar breaks apart at the gate.
gate=empty('Gate',(0,-3,0),town)
planks=[]
for j in range(9):
    o=box((0,0,.24+j*.47),(4.27,.13,.445),wood,.015,gate);planks.append(o)
for sign in (-1,1):
    o=box((0,-.11,2.2),(.31,.08,5.27),rust,.012,gate);o.rotation_euler.y=.72*sign;planks.append(o)
rest=[(o.location.copy(),o.rotation_euler.copy(),Vector((R(-4,4),R(1,7),R(4,12))),R(-6,6)) for o in planks]
# Full airframe, with space made for a bunk and a chart desk.
plane=empty('Home')
pivots=[empty('Rotor',(x,-.65,2.58),plane) for x in (-4,4)]
with b.data.libraries.load(str(root/'assets/original-vertibird/FC-27-original-aircraft.blend')) as (src,dst):
    dst.objects=list(src.objects)
for o in dst.objects:
    if not o or o.type not in ('MESH','FONT','CURVE'):continue
    if o.name.startswith(('Troop','Studio floor')):continue
    origin=o.parent.location.copy() if o.parent else Vector((0,0,0))
    s.collection.objects.link(o);o.parent=plane
    from mathutils import Matrix
    o.matrix_parent_inverse=Matrix.Identity(4)
    o.location+=origin
    if o.get('group') in ('FCRotorLeft','FCRotorRight'):
        o.parent=pivots[int(o.get('group')=='FCRotorRight')];o.location-=o.parent.location
cot=place('cot',-.65,-1.14,.04,pi/2,.85);cot.parent=plane
box((.77,-1.16,.68),(.64,1.72,.075),wood,.02,plane)
for y in (-1.89,-.43):box((.78,y,.34),(.47,.07,.67),boot,.02,plane)
globe=place('globe',.68,-1.05,.72,-pi/2);globe.parent=plane
# Clear curved front over the miniature.
g=b.data.objects['globe103']
for v in g.data.vertices:
    if v.co.z>.052:v.co.z=.051
glass=mat('Blown glass',(.5,.76,.84),.12,.52)
gs=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
gs.inputs['Alpha'].default_value=.135
sphere((0,0,.066),(.145,.092,.177),glass,globe)
for tag,x,y,k in [('tower',-.043,0,.009),('hut',.044,0,.012),('bag',0,-.043,.019)]:
    mini=duplicate(tag,x,y,.055 if tag!='hut' else .097,0 if tag!='bag' else pi/2)
    mini.parent=globe;mini.scale=(k,)*3
for j in range(48):
    a=R(0,2*pi);r=R(.015,.106)
    sphere((r*cos(a),-.043,R(.067,.172)),(.00079,)*3,trim,globe)
for y in (-1.71,-1.46):
    box((.72,y,.749),(.27,.21,.056),hide,.012,plane)
    box((.72,y,.752),(.275,.214,.035),trim,.004,plane)
for i,(pos,c,p) in enumerate([((.44,-1.12,1.29),(1,.51,.2),10),((-.44,-.21,1.58),(.21,.53,1),12),((0,1.65,1.47),(.16,1,.67),6)]):
    lp=light('Cabin'+str(i),pos,c,p,.23);b.data.objects[lp.name].parent=plane
# Animated embers with individual ballistic trajectories.
fire=light('Blast',(0,-36,2),(1,.18,.026),1,1.7)
fill=light('Dawn',(-4,-41,4),(1,.54,.28),470,3)
search=light('Beacon',(0,0,0),(.32,.69,1),0,.86)
b.data.objects['Beacon'].parent=plane;b.data.objects['Beacon'].location=(0,2.8,-.62)
coals=[];faces=[]
for j in range(1350):
    coals.append([R(-5,5),R(-3,4),R(.5,8)])
    faces.append((3*j,3*j+1,3*j+2))
coals=np.array(coals)
sparks=mesh('Cinders',np.zeros((len(coals)*3,3)).tolist(),faces,seed,town)
def rain(t):
    xyz=coals*t;xyz[:,2]+=2-4.3*t*t
    v=np.stack([xyz,xyz+[.025,0,0],xyz-coals*.025],axis=1)
    sparks.data.vertices.foreach_set('co',v.astype('f').ravel());sparks.data.update()
    sparks.location=(0,-3,0)
# Turbulent volume, with an incandescent core.
cloud=[]
for j in range(9):
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=3)
    o=b.context.object;o.parent=town
    for v in o.data.vertices:v.co*=R(.85,1.16)
    m=b.data.materials.new('Smoke');m.use_nodes=True;face(o,m)
    tree=m.node_tree;nodes=tree.nodes;links=tree.links
    nodes.clear()
    sh=nodes.new('ShaderNodeVolumePrincipled');out=nodes.new('ShaderNodeOutputMaterial')
    links.new(sh.outputs[0],out.inputs['Volume'])
    sh.inputs['Color'].default_value=(.12,.078,.049,1)
    sh.inputs['Emission Color'].default_value=(1,R(.11,.4),.024,1)
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=5
    density=nodes.new('ShaderNodeMapRange');density.inputs[1].default_value=.36;density.inputs[2].default_value=.7;density.inputs[4].default_value=5
    links.new(noise.outputs[0],density.inputs[0]);links.new(density.outputs[0],sh.inputs['Density'])
    power=nodes.new('ShaderNodeMath');power.operation='MULTIPLY';links.new(density.outputs[0],power.inputs[0]);links.new(power.outputs[0],sh.inputs['Emission Strength'])
    sh=power
    cloud.append((o,sh,Vector((R(-2,2),R(-1,1),R(0,4))),R(.42,1.21)))
def visible(group,on):
    for o in group.children_recursive:o.hide_render=not on
def scene(i):
    t=i/24
    s.view_settings.exposure=1.2;cam.data.dof.aperture_fstop=6
    townOn=t<6 or t>=17
    visible(town,townOn);visible(book,9<=t<12 or 14<=t<17)
    visible(body,6<=t<14 or t>=26)
    visible(plane,12<=t<30)
    sky(2 if t<6 or 9<=t<17 else 1 if t<9 or t>=23 else 3)
    plane.rotation_euler=(0,0,0);plane.location=(0,-14,1)
    body.rotation_euler.z=0;spirit.energy=0;search.energy=0
    for j,piv in enumerate(pivots):piv.rotation_euler.z=t*(1-2*j)*16
    flag.location.z=13 if t>=26 else -6
    dt=t-23
    fire.energy=(630+180*sin(t*19)) if t<6 else 5200*math.exp(-dt*3) if dt>=0 else 0
    for o,(loc,rot,vel,w) in zip(planks,rest):
        o.location=loc;o.rotation_euler=rot;o.hide_render=not townOn or dt>2
        if dt>=0:
            o.location+=vel*dt;o.location.z-=5*dt*dt;o.rotation_euler.y+=w*dt
    sparks.hide_render=not 0<dt<2
    if not sparks.hide_render:rain(dt)
    for o,sh,v,r in cloud:
        o.hide_render=not 0<dt<2.95
        if not o.hide_render:
            o.location=Vector((0,-3,1.75))+v*math.sqrt(dt)+Vector((dt*dt,0,dt*dt))
            o.scale=(r*min(1,dt*6)*(1+dt*.5),)*3
            sh.inputs[1].default_value=9*math.exp(-dt*6*r)
    if 14<=t<17:cam.data.dof.aperture_fstop=9
    if t<3:
        camera((-6.6+t*.84,-44+t*.49,1.31),(-3.7,-38,1.54),42)
    elif t<6:
        p=t-3;camera((2+p*1.3,-46+p*1.7,6.9-1.42*p),(0,-35,3),31)
    elif t<9:
        y=-23+1.18*(t-6);walk(y,1,0)
        camera((1.91-.15*(t-6),y+.81,.26+.11*(t-6)),(0,y,.36),34)
    elif t<12:
        p=t-9;walk(-.78,0,1)
        book.location=(0,-.1,.015);book.rotation_euler=(0,0,-.23)
        hinge.rotation_euler.y=-pi*smooth((p-.6)/1.3)
        spirit.energy=.2+5*smooth((p-1.2)/1.8)
        camera((.34-p*.14,-.73+.19*p,.41+.134*p),(-.11*smooth(p/2),-.1,.051),42)
    elif t<14:
        p=t-12;walk(-14,0,0)
        plane.location=(-3,-4-p*3,5-p*1.25);plane.rotation_euler.z=pi
        search.energy=630
        camera((1.12,-16+p*.44,1.4),(-1.35,-10,3.37),26)
    elif t<17:
        p=t-14;plane.location=(0,-18,1)
        book.parent=plane;book.location=(.76,-.64,.72);book.rotation_euler=(0,0,pi/2);hinge.rotation_euler.y=0
        camera((.18-.09*p,-19.32-.225*p,1.94+.143*p),(.67-.295*p,-19.05+.225*p,1.835-.032*p),37-p*6.8)
    elif t<20:
        p=t-17;plane.location=(-4,-85+9*p,6.4+.73*p);plane.rotation_euler.y=.14*cos(p)
        camera(Vector(plane.location)+Vector((11-1.74*p,10+1.5*p,4-p*1.7)),Vector(plane.location)+Vector((0,0,.81)),34)
    elif t<23:
        p=t-20;plane.location=(-4+1.25*p,-58+7*p,8.59+.98*p)
        plane.rotation_euler=(.04,.14*cos(p),-.11)
        camera(Vector(plane.location)+Vector((-6+p, -12,5.6)),(0,-34,4.1),28)
    elif t<26:
        plane.location=(-1,-37+11*dt,11.53+dt*3)
        camera((4-dt*1.46,-44-1.6*dt,1.52+dt*.75),(0,-35,2.7+dt*.86),34)
    else:
        p=t-26;y=-39+1.18*p;walk(y,1,0)
        plane.location=(12,-41,1.34);plane.rotation_euler.z=2.71
        camera((-.75+p*2.58,y-3-p*5,1.22+p*p*1.14),(p*.94,-31,1.83+p*.63),30)
    b.context.view_layer.update()
if plane:
    box((-.65,-1.14,.307),(.814,1.72,.316),cloth,.061,plane)
    box((-.64,-1.74,.515),(.66,.39,.177),trim,.082,plane).rotation_euler.z=.082
    for j in range(3):
        box((-.65,-.89,.481+j*.042),(.756,.594,.051),rust,.019,plane).rotation_euler.z=.03*j
    for x in (-.91,-.862,-.425,-.377):
        box((x,-.89,.593),(.021,.571,.006),trim,.002,plane).rotation_euler.z=.06
    l=light('Reading lamp',(-.41,-1.46,1.12),(1,.51,.18),6,.17)
    b.data.objects[l.name].parent=plane
def pickup(i):
    p=(i%60)/59
    if i<780:
        scene(375)
        camera((.23,-18.26-.14*p,2.43),(-.55+.14*p,-19.43,1.49+.19*p),23)
    elif i<840:
        scene(480+p*65)
        cam.data.dof.aperture_fstop=13
        camera(Vector(plane.location)+Vector((.575-.038*p,1.095+.21*p,1.50+.061*p)),Vector(plane.location)+Vector((.35-p*.54,5,.76+.54*p)),21)
    else:
        scene(719)
        y=-34.42+p*2.95;walk(y,1,0)
        camera((1.16-1.48*p,y+3.17-p*1.29,1.18+.38*p),(0,y,1.28+.27*p),47)
        fill.energy=125
        b.data.objects['Dawn'].location=(-1.24,y+1.94,2.45)
    b.context.view_layer.update()
frames=([720,751,779,780,815,839,840,867,899] if proof else range(720,900)) if '--pickup' in sys.argv else range(720)
if '--ridge' in sys.argv:frames=range(408,480)
for i in frames:
    if i%24==0 and sum(p.stat().st_size for p in scratch.iterdir())>850000000:raise RuntimeError("Scratch limit")
    if i>=720:pickup(i)
    else:scene(i)
    s.render.filepath=str(scratch/f'{i:04}.jpg')
    b.ops.render.render(write_still=True)
