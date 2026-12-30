# Creator bust. Model faces +Y, toward the field projector camera.
stage_frames=[0,12,23,32,48,61,73,92,107] if '--proof' in sys.argv else range(108)
for o in models+balls:o.hide_render=True
creator=empty('astr0n1c',pos)
helmet=empty('Visor pivot',(0,0,.70),creator)
fabric=mat('Charcoal ripstop',(.019,.012,.036),.51,.15,130)
pad=mat('Edge binding',(.013,.008,.025),.42,.28)
shell=mat('Headset alloy',(.042,.045,.079),.29,.88)
glass=mat('Smoked sapphire',(.002,.003,.016),.135,.74)
bs=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Coat Weight'].default_value=.83
bs.inputs['Coat Roughness'].default_value=.08
pink=luminous('Neon rose',(1,.008,.34),3.7)
cyan=luminous('Azure',(.004,.28,1),4.6)
violet=luminous('Violet',(.41,.032,1),2.5)
loft('Jacket',(0,0,0),[(0,.50,.22),(.05,.556,.24),(.19,.50,.255),(.27,.42,.248),(.36,.29,.20),(.52,.19,.145)],fabric,creator,72,.024)
for side,glow in ((1,pink),(-1,cyan)):
    for j in range(3):
        o=loft('Collar fold',(0,0,0),[(.04,.065,.033),(.18,.098,.075),(.36,.099,.095),(.51,.023,.045)],pad if j==1 else fabric,creator,34,.03)
        o.rotation_euler.y=.41*side;o.location=(side*(.066+j*.048),.207-j*.04,0)
    for j in range(2):
        tube([(side*(.405+j*.062),.15,0),(side*(.40+j*.052),.17,.172),(side*(.35+j*.041),.15,.274),(.255*side,.12,.37)],shell,.018,creator)
    for j in range(4):
        box((.43*side,.178,.046+j*.048),(.082,.022,.021),shell,.005,creator)
    tube([(.127*side,.23,0),(.173*side,.248,.152),(.326*side,.194,.406)],shell,.011,creator)
    tube([(.134*side,.235,0),(.18*side,.246,.152),(.327*side,.197,.406)],glow,.002,creator)
    for j in range(4):
        tube([(side*(.405+j*.024),.203,.09),(side*(.405+j*.024),.203,.106)],glow,.003,creator)
# Tailored hood from crown down to the two points of the cowl.
def hood(a,t):
    r=(.326+.024*cos(4*a)*t*t)*(sin(1.59*t)**.74)
    return (r*cos(a),-.01+r*sin(a)*.96,.416*cos(t*1.72)-.28*t**3+.47*max(0,sin(a))**2*t**3)
v=[];f=[]
for j in range(35):
    for k in range(96):
        v.append(hood(k*pi/48,.005+j/34))
        if j:
            i=(j-1)*96+k;u=(j-1)*96+(k+1)%96
            f.append((i,i+96,u+96,u))
o=mesh('Paneled hood',v,f,fabric,helmet)
for p in o.data.polygons:p.use_smooth=True
o.modifiers.new('Lining','SOLIDIFY').thickness=.008
for j in (1,.935):
    tube([hood(k*pi/96,j) for k in range(193)],pad if j==1 else shell,.011 if j==1 else .003,helmet)
for a in (.8,pi/2,pi-.8):
    tube([hood(a,j/40) for j in range(41)],pad,.004,helmet)
mask=sphere((0,.102,-.025),(.267,.248,.324),glass,helmet)
mask.modifiers.new('Optical surface','SUBSURF').render_levels=2
for side,glow in ((1,pink),(-1,cyan)):
    tube([(side*.011,.304,.213),(side*.05,.304,.222),(0,.297,.286),(-side*.012,.307,.267)],pink,.0045,helmet)
    for j,(x,r,thick,m) in enumerate([(.303,.177,.052,pad),(.354,.163,.037,shell),(.386,.143,.011,glow),(.40,.13,.023,shell),(.416,.098,.012,pad)]):
        b.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=thick,location=(x*side,.014,.028),rotation=(0,pi/2,0))
        o=face(b.context.object,m);o.parent=helmet;bevel(o,.004)
for radius,m,r in ((.42,pad,.029),(.45,shell,.009)):
    tube([(radius*.86*cos(k*pi/80),-.03,.018+radius*sin(k*pi/80)) for k in range(81)],m,r,helmet)
for j in range(2):
    tube([(.754*cos((j+.5+k/56)*pi),-.355,.54+.754*sin((j+.5+k/56)*pi)) for k in range(57)],pink if j==0 else cyan,.005,creator)
bars=[]
for i in range(-62,63):
    x=i*.0038
    y=.102+.248*sqrt(1-(x/.267)**2)+.001
    m=pink if i>7 else cyan if i<-7 else violet
    o=box((x,y,-.016),(.0024,.004,.025),m,.0006,helmet)
    bars.append((i,o))
    tube([(x,y,.102),(x,y+.0008,.129)],shell,.00035,helmet)
for o in creator.children_recursive:
    o.select_set(True)
if '--proof' not in sys.argv:
    b.ops.object.select_all(action='DESELECT')
    for o in [creator]+list(creator.children_recursive):o.select_set(True)
    creator.location=(0,0,0)
    for i,o in bars:o.scale.z=.6+3*abs(sin(i*1.6))**11*(.6+.4*cos(i*.14))
    b.ops.export_scene.gltf(filepath=str(scratch/'astr0n1c.glb'),use_selection=True,export_apply=True,export_animations=False)
    (scratch/'astr0n1c.glb').replace(root/'outputs/astr0n1c.glb')
    creator.location=pos
rose=light('Hot pink edge',(.19,-14.36,1.58),(1,.008,.21),18,.3)
azure=light('Electric blue edge',(-1.24,-14.24,1.57),(.01,.15,1),24,.32)
sky(2)
sun.data.energy=.25
key.energy=0
b.data.lights['Ranger key'].energy=18
s.view_settings.exposure=.39
def shot(i):
    t=i/107;u=smooth((t-.07)/.35);zoom=smooth((t-.27)/.56)
    body.location=(.87,-14,.018)
    for o,keys in animated:
        o.data.vertices.foreach_set('co',np.ascontiguousarray(keys[round(15+25*sin(t*pi))],dtype=np.float32).ravel());o.data.update()
    creator.scale=(max(.001,u),)*3
    creator.rotation_euler.z=-1.43+1.39*smooth(t/.87)
    helmet.rotation_euler.z=.22*sin(t*2*pi)
    helmet.rotation_euler.x=-.18+.205*smooth((t-.4)/.45)
    for k,o in bars:
        amp=abs(sin(.69*k+i*.24))**8*(.58+.39*cos(k*.15-i*.21))+.19*abs(sin(.82*k-i*.2))
        o.scale.z=.13+amp*5.55*(1-(k/68)**2)
    rose.energy=(22+7*cos(t*18))*u
    azure.energy=(30+9*sin(t*21))*u
    embers.location=(pos[0],pos[1],.72+1.24*t)
    embers.hide_render=t>.54
    embers.rotation_euler.z=-4*t
    embers.scale=(.76+.43*t,.76+.43*t,max(.001,2.3-4.25*t))
    camera((.48-1.12*zoom,-10.54-1.37*zoom,1.41+.085*zoom),(.04-.56*zoom,-14,1.19+.12*zoom),36+7*zoom)
    b.context.view_layer.update()
