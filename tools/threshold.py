"""Background Blender shot. Run via tools/render-threshold.py."""
from pathlib import Path
import sys,zipfile
root=Path(__file__).resolve().parents[1]
scratch=Path(sys.argv[sys.argv.index('--')+1])
lib=(root/'tools/wanderer-blender.py').read_text()
exec((lib[:lib.index("for x,y in [(-3,-18)")] + lib[lib.index("# A world shader"):lib.index("cover=page(")]).replace("work/f'page","scratch/f'page"))
exec(lib[lib.index('b.ops.object.camera_add();cam='):lib.index('def shot(i):')])
import numpy as np
body=empty('Ranger')
# World-space gravel with UV density independent of terrain bounds.
tr=dust.node_tree
base=next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED')
coord=tr.nodes.new('ShaderNodeTexCoord')
scale=tr.nodes.new('ShaderNodeVectorMath');scale.operation='SCALE'
scale.inputs['Scale'].default_value=.52
tr.links.new(coord.outputs['Object'],scale.inputs[0])
for suffix in ('','_n'):
    tex=tr.nodes.new('ShaderNodeTexImage')
    tex.image=b.data.images.load(str(scratch/('pebblesdirtwasteland01'+suffix+'.dds')))
    tr.links.new(scale.outputs[0],tex.inputs[0])
    if not suffix:tr.links.new(tex.outputs[0],base.inputs['Base Color'])
    else:
        tex.image.colorspace_settings.name='Non-Color'
        n=tr.nodes.new('ShaderNodeNormalMap');n.space='OBJECT';n.inputs['Strength'].default_value=.64
        tr.links.new(tex.outputs[0],n.inputs[1]);tr.links.new(n.outputs[0],base.inputs['Normal'])
light('Passing headlamp',(1.75,-9.7,2.28),(1,.51,.26),118,1.35)
light('Moon edge',(-1.46,-13.87,2.7),(.27,.51,1),140,1.12)
animated=[]
def skin(name,texture,uv,tri,motion):
    material=mat(name,(.35,.29,.21),.63)
    tr=material.node_tree;tex=tr.nodes.new('ShaderNodeTexImage')
    tex.image=b.data.images.load(str(scratch/texture),check_existing=True)
    shader=next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED')
    tr.links.new(tex.outputs[0],shader.inputs['Base Color'])
    for slot in ('normal','glow'):
        path=scratch/(name.replace(':','-')+slot+'.dds')
        if not path.exists():continue
        node=tr.nodes.new('ShaderNodeTexImage')
        node.image=b.data.images.load(str(path))
        if slot=='normal':
            node.image.colorspace_settings.name='Non-Color'
            node.image.alpha_mode='CHANNEL_PACKED'
            normal=tr.nodes.new('ShaderNodeNormalMap')
            normal.inputs['Strength'].default_value=.8
            # Convert the original DirectX tangent-space green channel.
            flip=tr.nodes.new('ShaderNodeVectorMath');flip.operation='MULTIPLY_ADD'
            flip.inputs[1].default_value=(1,-1,1);flip.inputs[2].default_value=(0,1,0)
            tr.links.new(node.outputs[0],flip.inputs[0])
            tr.links.new(flip.outputs[0],normal.inputs['Color'])
            tr.links.new(normal.outputs[0],shader.inputs['Normal'])
            rough=tr.nodes.new('ShaderNodeMapRange')
            rough.inputs['To Min'].default_value=.81;rough.inputs['To Max'].default_value=.29
            tr.links.new(node.outputs[1],rough.inputs['Value'])
            tr.links.new(rough.outputs[0],shader.inputs['Roughness'])
        else:
            color=tr.nodes.new('ShaderNodeVectorMath');color.operation='MULTIPLY'
            color.inputs[1].default_value=(1,.026,.004)
            tr.links.new(node.outputs[0],color.inputs[0])
            tr.links.new(color.outputs[0],shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value=2.5
    if name.startswith('Helmet'):
        shader.inputs['Metallic'].default_value=.49
        shader.inputs['Coat Weight'].default_value=.14
    if name.startswith('Yucca'):tr.links.new(tex.outputs[1],shader.inputs['Alpha'])
    o=mesh(name,motion[0].tolist(),tri.tolist(),material)
    layer=o.data.uv_layers.new()
    for loop in o.data.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    for p in o.data.polygons:p.use_smooth=True
    if len(motion)>1:
        o.parent=body;animated.append((o,motion))
    elif name.startswith('Canyon'):
        o.location=(0,2.1,-.53);o.scale=(.55,)*3
    else:
        coords=[(-3,-18),(-5,-6),(3.5,-9),(-7,6),(6,8),(-8,17),(2.68,2.33),(-4,-29),(6,-25),(-1.7,-3),(2,-15)]
        rocks=name.startswith('NVN')
        if rocks:coords=[(-2.2,-.3),(2.6,.5),(-1.6,1.9),(1.5,2.8),(-2,-8),(3,-12),(-4,-21),(4,-23),(-4,-6),(-.66,.31),(.48,-.25)]
        for j,(x,y) in enumerate(coords):
            obj=o if not j else o.copy()
            if j:s.collection.objects.link(obj)
            obj.location=(x,y,land(x,y)-.03)
            obj.rotation_euler.z=1.71*j
            obj.scale=((.13 if j>=9 else 1.5) if rocks else .69+.17*(j%4),)*3
with np.load(scratch/'scene.npz',allow_pickle=False) as db:
    for key in db.files:
        if key.endswith('_tex'):
            name=key[:-4];skin(name,str(db[key]),*[db[name+suffix] for suffix in ('_uv','_tri','_pos')])
def walk(y,amount,lean):
    f=((y+.78)/1.48%1)*72
    i=int(f);w=f-i
    body.location=(0,y,.018)
    for o,keys in animated:
        v=keys[i]*(1-w)+keys[i+1]*w
        if lean:
            a=np.clip((v[:,2]-.95)*1.2,0,1)*lean
            v[:,1]+=.21*a*a
            v[:,2]-=.076*a*a
        o.data.vertices.foreach_set('co',np.ascontiguousarray(v,dtype=np.float32).ravel())
        o.data.update()
light('Embers on the sand',(.33,-.2,.62),(1,.48,.14),8,.37)
light('Cave rim',(-1.25,-.35,1.3),(.38,.71,1),32,.6)

s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.resolution_percentage=75 if '--proof' in sys.argv else 100
# Scatter the same eroded rock in the long lens background.
for obj in list(s.objects):
    if obj.name.startswith('Mesa'):
        obj.data=b.data.objects['NVN_RockCanyon05:1'].data
        span=R(6,20)
        obj.scale=(span*1.3,span,span*.73)
        obj.rotation_euler.z=R(0,6.28)
s.render.threads=4
s.view_settings.view_transform='AgX'
s.cycles.samples=5 if '--proof' in sys.argv else 12
s.cycles.max_bounces=2
s.render.image_settings.quality=97
s.render.fps=24
cam.data.clip_start=.003
cam.data.dof.aperture_fstop=7
hinge=empty('Binding',(-.138,0,.046),book)
lid=box((.138,0,.003),(.282,.375,.006),hide,.002,hinge)
cover=page(0,(.138,0,.0065),hinge)
inner=page(1,(.138,0,-.0004),hinge)
inner.rotation_euler.y=pi
inside=page(2,(0,0,.045),book)
spirit=light('Page light',(0,-.21,.42),(.055,1,.65),0,.16)
door=empty('Through the paper',(0,0,.046),book)
# A tunnel of floating printer's rules in the plane of the open page.
for j in range(28):
    z=.001+j*.018
    r=.12+.011*sin(j*.97)
    outline=[]
    for k in range(129):
        a=k*pi/64
        x,y=cos(a),sin(a)
        outline.append((r*math.copysign(abs(x)**.43,x),r*1.34*math.copysign(abs(y)**.43,y),z))
    tube(outline,seed if j%6==0 else blue,.0012 if j%5==0 else .00036,door).rotation_euler.z=j*.031
dustcloud=empty('Cinders',parent=door)
for m in (blue,seed):
    v=[];f=[]
    for j in range(1250):
        a=R(0,2*pi);r=R(.077,.24);z=R(0,.56);x=r*cos(a);y=r*sin(a)
        i=len(v);sz=R(.00024,.0012)
        v.extend([(x-sz,y,z),(x+sz,y,z),(x,y+sz,z+R(.0005,.012))])
        f.append((i,i+1,i+2))
    mesh('Sparks',v,f,m,dustcloud)
# Real game view printed in light on the open page.
b.ops.mesh.primitive_plane_add(size=2)
window=b.context.object;window.parent=book;window.location=(0,0,.0464)
window.scale=(.119,.127,1)
m=luminous('Beyond the book',(1,1,1),1.55);face(window,m)
tree=m.node_tree;tex=tree.nodes.new('ShaderNodeTexImage')
tex.image=b.data.images.load(str(scratch/'arrival.png'))
shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
tree.links.new(tex.outputs[0],shader.inputs['Emission Color'])
shader.inputs['Base Color'].default_value=(0,0,0,1)
def shot(i):
    t=i/24
    for part in body.children_recursive:part.hide_render=t>=9
    s.view_settings.exposure=1.35-1.21*smooth((t-10.3)/1.4)
    book.location=(0,-.1,.012)
    book.rotation_euler=(0,0,-.23)
    op=smooth((t-10.15)/1.15)
    hinge.rotation_euler.y=-pi*op
    u=smooth((t-11.1)/1.12)
    door.scale=(max(.00001,u),)*3
    window.hide_render=t<11.1
    window.scale=(.119*u,.127*u,1)
    dustcloud.rotation_euler.z=t*1.6
    spirit.energy=.1+smooth((t-6)/2)*.54+u*3.3
    b.data.objects['Page light'].location=(.06,-.33,.45+.4*smooth((t-9)/1.75))
    if t<3:
        sky(1); y=-23+t*1.18;walk(y,1,0)
        camera((-2.8+.3*t,y-8+.42*t,.68+.21*t),(0,y+1,1.1),46)
    elif t<5.5:
        sky(2);y=-13+(t-3)*1.18;walk(y,1,0)
        camera((-1.14+.21*(t-3),y+2.6,1.48),(0,y,1.46),56)
    elif t<9:
        sky(3);p=(t-5.5)/3.5;y=-.78-3.45*(1-p)**1.16
        walk(y,min(1,(1-p)*5),smooth((p-.76)/.24))
        camera((1.53-p*.94,y-2.7+3.03*p,1.56-.69*p),(0,y+1.03-.38*p,1.05-.99*p),36+12*p)
    else:
        sky(3);walk(-.78,0,1)
        lift=smooth((t-9)/1.75)
        book.location=(.088*lift,-.1,.012+.43*lift)
        book.rotation_euler=(.47*lift,0,-.23*(1-lift))
        b.context.view_layer.update()
        push=smooth((t-11.84)/2.16)
        target=book.matrix_world@Vector((-.096*op*(1-push),0,.046))
        eye=book.matrix_world@Vector((.04*(1-lift)-.06*op*(1-push),-.38*(1-lift)-.001,.046+(.87+.05*lift)*(1-push)+.196*push))
        camera(eye,target,37)
    b.context.view_layer.update()
if '--ranger' in sys.argv:
    exec((root/'tools/ranger-stage.py').read_text())
if '--credit' in sys.argv:
    exec((root/'tools/astr0n1c.py').read_text())
for i in (stage_frames if '--ranger' in sys.argv else ([47,89,122,146,177,198,218,260,319] if '--proof' in sys.argv else range(336))):
    shot(i)
    s.render.filepath=str(scratch/f'{i:04}.jpg')
    b.ops.render.render(write_still=True)
