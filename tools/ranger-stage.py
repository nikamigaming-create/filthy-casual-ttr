# Executed in the threshold scene. The projector has a fixed world-space
# scan plane, so the vehicle can rotate or lift through it.
stage_frames=[1,16,36,60,86,115,135,158,184] if '--proof' in sys.argv else range(192)
for obj in book.children_recursive:obj.hide_render=True
s.cycles.samples=5 if '--proof' in sys.argv else 9
s.cycles.transparent_max_bounces=64
for obj in list(s.objects):
    if obj.name.startswith('Mesa') and obj.location.y<-14:obj.scale*=.22
body.location=(.87,-14,.018)
pos=(-.52,-14,.68)
steel=mat('Worn enamel',(.061,.093,.079),.44,.72,65)
brass=mat('Brass rim',(.52,.24,.055),.35,.7)
for rad,z,h,m in [(.55,.095,.19,steel),(.36,.37,.38,steel),(.48,.54,.06,brass),(.58,.605,.08,steel),(.52,.656,.02,steel)]:
    b.ops.mesh.primitive_cylinder_add(vertices=64,radius=rad,depth=h,location=(pos[0],pos[1],z))
    obj=b.context.object;face(obj,m)
    edgemod=obj.modifiers.new('Cast edges','BEVEL');edgemod.width=.009;edgemod.segments=3
for j in range(24):
    a=j*pi/12
    box((pos[0]+.52*cos(a),pos[1]+.52*sin(a),.654),(.05,.028,.024),brass,.004).rotation_euler.z=a
for rad in (.18,.36,.49):
    tube([(pos[0]+rad*cos(k*pi/64),pos[1]+rad*sin(k*pi/64),.672) for k in range(129)],blue,.002)
bits=[];tris=[]
for k in range(650):
    a=R(0,2*pi);r=R(.33,.77);x=r*cos(a);y=r*sin(a);z=R(-.13,.11)
    n=len(bits);bits.extend([(x-.002,y,z),(x+.002,y,z),(x,y,z+R(.002,.025))]);tris.append((n,n+1,n+2))
embers=mesh('Copper sparks',bits,tris,seed)
projection=mat('Phosphor',(.009,.079,.065),.28,.52)
tree=projection.node_tree
def node(kind):return tree.nodes.new('ShaderNode'+kind)
def link(x,y):tree.links.new(x,y)
def op(kind,x,y):
    n=node('Math');n.operation=kind
    for j,v in enumerate((x,y)):
        if type(v) in (int,float):n.inputs[j].default_value=v
        else:link(v,n.inputs[j])
    return n.outputs[0]
xyz=node('SeparateXYZ');link(node('NewGeometry').outputs['Position'],xyz.inputs[0])
height=xyz.outputs['Z'];limit=node('Value').outputs[0]
show=op('LESS_THAN',height,limit)
band=op('LESS_THAN',op('ABSOLUTE',op('SUBTRACT',height,limit),0),.028)
rim=op('POWER',op('SUBTRACT',1,node('LayerWeight').outputs['Facing']),2)
lines=op('GREATER_THAN',op('SINE',op('MULTIPLY',height,262),0),.89)
sh=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
sh.inputs['Emission Color'].default_value=(.045,.77,.56,1)
link(op('ADD',op('ADD',op('MULTIPLY',rim,.155),op('MULTIPLY',lines,.14)),op('MULTIPLY',band,7)),sh.inputs['Emission Strength'])
projMix=node('MixShader');link(show,projMix.inputs[0]);link(node('BsdfTransparent').outputs[0],projMix.inputs[1]);link(sh.outputs[0],projMix.inputs[2])
link(projMix.outputs[0],next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])
models=[]
with np.load(scratch/'props.npz') as props:
    for j in range(4):
        models.append(mesh('Display '+str(j),props['v'+str(j)].tolist(),props['f'+str(j)].tolist(),projection))
balls=[]
table=models[2]
for k in range(10):
    row=(0,1,1,2,2,2,3,3,4)[k-1] if k else 0
    x=.24+(row-2)*.071 if k else -.31
    y=(k-1-(0,1,3,6,8)[row]-(1,2,3,2,1)[row]*.5+.5)*.081 if k else -.06
    b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.038,location=(x,y,table.dimensions.z+.009))
    orb=b.context.object;orb.parent=table
    face(orb,seed if k in (1,9) else blue if k!=8 else steel);balls.append(orb)
key=light('Projector bounce',(-.03,-13.6,1.14),(.11,.98,.74),12,.43)
light('Ranger key',(1.3,-12.3,2.25),(1,.58,.27),52,.9)
light('Silhouette',(.85,-14.85,2.3),(.32,.7,1),86,.66)
def shot(i):
    j=i//48;p=(i%48)/47
    sky(1 if j!=2 else 2)
    key.energy=8+36*sin(min(1,p*1.8)*pi)
    embers.location=(pos[0],pos[1],.72+p*1.26)
    embers.rotation_euler.z=p*1.95
    embers.hide_render=p>.84
    embers.scale=(min(1,p*5),)*2+(max(.001,1.4-p*1.67),)
    s.view_settings.exposure=1.36
    f=72*(.065+.68*p)
    for o,keys in animated:
        idx=int(f);v=keys[idx]*(1-f+idx)+keys[idx+1]*(f-idx)
        o.data.vertices.foreach_set('co',np.ascontiguousarray(v,dtype=np.float32).ravel());o.data.update()
    for k,o in enumerate(models):o.hide_render=k!=j
    obj=models[j];obj.location=pos
    if j==3:obj.location.z+=.41*smooth((p-.35)/.65)
    obj.rotation_euler.z=[-.84,-.53,.32,.66][j]+p*(.68 if j!=2 else -.59)
    limit.default_value=.665+1.19*smooth((p-.045)/.50)
    obj.hide_render=p<.065
    for k,orb in enumerate(balls):
        orb.hide_render=j!=2 or p<.26
        if j==2:orb.scale=(max(.001,smooth((p-.26-k*.012)*9)),)*3
    camera(((.8,-.83,-.3,1.0)[j]+p*(.62 if j%2 else -.72),-10.67-.53*p,1.17+(.96 if j==2 else .17)*p),
           (.02-.18*p,-14,1.18 if j!=2 else 1.03),36)
    b.context.view_layer.update()
