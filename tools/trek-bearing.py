"""The lost bearing. Background Cycles macro inserts, decimetres."""
from pathlib import Path
from math import sin,cos,pi,exp
import sys
d=Path(sys.argv[-1])
exec((Path(__file__).parent/'portal-blender.py').read_text().split('dirt=mat(')[0].replace("work=root/'work/portal'","work=d"))
d=work
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.threads=4
s.cycles.samples=12
s.render.fps=24
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
br=mat('Tarnish',(.54,.28,.072),.34,.86,24)
gold=mat('Machined brass',(.78,.46,.15),.27,.87)
dark=mat('Patina',(.018,.066,.056),.44,.48,48)
dial=mat('Enamel',(.012,.024,.029),.32,.24)
red=mat('Vermilion',(.63,.034,.008),.27,.36)
bone=mat('Old ivory',(.91,.72,.39),.42,.23)
glow=mat('Radium',(.11,.62,.44))
sh=next(n for n in glow.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
sh.inputs['Emission Color'].default_value=(.08,1,.58,1)
sand=mat('Gravel',(.22,.11,.05),.94,0,145)
tr=sand.node_tree
tex=tr.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(d/'ground.dds'))
tr.links.new(tex.outputs[0],next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'])
b.ops.mesh.primitive_plane_add(size=5);face(b.context.object,sand)
R=random.uniform
for j in range(245):
    a=R(-pi,pi);r=R(.544,1.95);u=R(.009,.078)
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=u,location=(r*sin(a),r*cos(a),0))
    o=face(b.context.object,sand);o.scale=(R(.7,1.5),1,R(.47,1.24));o.rotation_euler.z=a
def disk(r,z,h,m):
    b.ops.mesh.primitive_cylinder_add(vertices=128,radius=r,depth=h,location=(0,0,z))
    bevel(face(b.context.object,m),min(.008,h*.23))
def ring(r,z,w,m,y=0):
    b.ops.mesh.primitive_torus_add(major_segments=128,minor_segments=12,major_radius=r,minor_radius=w,location=(0,y,z))
    face(b.context.object,m)
disk(.55,.056,.12,br);disk(.566,.061,.06,dark);disk(.537,.115,.05,gold)
disk(.51,.14,.017,dark);disk(.47,.148,.015,dial)
ring(.535,.133,.018,br);ring(.474,.153,.009,gold);ring(.452,.156,.002,bone)
ring(.365,.156,.002,gold);ring(.261,.156,.003,br);ring(.225,.157,.002,glow)
ring(.11,.051,.023,br,.651)
box((0,.55,.071),(.132,.121,.086),gold)
for j in range(120):
    a=j*pi/60
    for r,z,w,l,m in [(.563,.061,.011,.021,br),(.416,.158,.009 if j%5 else .015,.03 if j%5 else .065,bone if j%5 else glow)]:
        box((r*sin(a),r*cos(a),z),(w,l,.004 if r<.5 else .055),m,0).rotation_euler.z=-a
for j,c in enumerate('NESW'):
    a=j*pi/2
    text(c,(.317*sin(a),.317*cos(a),.16),.087,glow if j==0 else bone,depth=.001)
def point(a,l,w,z,m,parent=None):
    data=b.data.meshes.new('Facet')
    data.from_pydata([(-w,0,0),(0,l,0),(w,0,0),(0,.048,.016)],[],[(0,3,1),(1,3,2)])
    o=b.data.objects.new('Rose',data);s.collection.objects.link(o);o.parent=parent;o.location.z=z;o.rotation_euler.z=a;face(o,m)
for j in range(16):point(j*pi/8,.239 if j%2==0 else .153,.046,.158,br if j%2==0 else dark)
b.ops.object.empty_add();needle=b.context.object
point(0,.39,.044,.186,red,needle);point(pi,.343,.044,.186,bone,needle)
disk(.056,.193,.04,gold);disk(.034,.216,.009,dark);disk(.022,.222,.006,glow)
light('Dusk',(-2,1,.87),(1,.43,.17),144,.62)
light('Sky',(1,.6,1.25),(.23,.52,1),52,.8)
pulse=light('Signal',(0,.16,.46),(.07,1,.65),0,.24)
b.ops.object.camera_add();cam=b.context.object;s.camera=cam
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=.62
cam.data.lens=59
for i in ([0,43,48,95] if '--test' in sys.argv else range(96)):
    p=i/96
    needle.rotation_euler.z=-2.25+15.13*(1-exp(-5*p))+1.1*sin(25*p)*exp(-3*p)
    v=min(1,p*4)*(.78+.22*cos(16*p))
    sh.inputs['Emission Strength'].default_value=5*v
    pulse.energy=3*v
    cam.location=(.84-p*1.7,-1.86+p*.39,1.09+.56*p) if i<48 else (-.38+.46*p,-.81+.73*p,2.94-1.35*p)
    vec=Vector((0,0,.17))-cam.location
    cam.rotation_euler=vec.to_track_quat('-Z','Y').to_euler()
    cam.data.dof.focus_distance=vec.length
    s.render.filepath=str(d/f'{i:03}.jpg')
    b.ops.render.render(write_still=True)
