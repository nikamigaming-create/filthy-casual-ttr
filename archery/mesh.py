"""Original meshes and material swatches for Fallout's 20.2.0.7 NIF dialect.

Units are game units, right-handed X right / Y downrange / Z up. The same
socket names and dimensions are used by the native grip and string solver.
"""
import math
import time
from pathlib import Path
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from tools.book_mesh_normals import rebuild_surface

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'build/archery/Data'
BIN=DATA/'NVSE/Plugins'
MESH=DATA/'meshes/FilthyCasual/Archery'
TEX=DATA/'textures/FilthyCasual/Archery'
ICON=DATA/'textures/interface/icons/FilthyCasual/Archery'
for p in (MESH,TEX,ICON):p.mkdir(exist_ok=True,parents=True)
PI=math.pi
sin,cos=math.sin,math.cos

def vector(a,b):return tuple(x-y for x,y in zip(a,b))
def add(p,d,f=1):return tuple(a+b*f for a,b in zip(p,d))
def dot(u,v):return sum(a*b for a,b in zip(u,v))
def cross(u,v):return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
def unit(v):
    l=math.sqrt(dot(v,v))
    if l<1e-6:raise ValueError(v)
    return tuple(x/l for x in v)
def basis(d):
    d=unit(d)
    a=unit(cross((0,0,1) if abs(d[2])<.92 else (1,0,0),d))
    return a,cross(d,a)

def named(node,name,pos):
    node.name=name.encode('ascii')
    node.flags=14
    node.scale=1
    node.rotation.set_identity()
    node.translation.x,node.translation.y,node.translation.z=pos
    return node

def node(name,parent=None,pos=(0,0,0),world=False):
    out=named(N.BSFadeNode() if world else N.NiNode(),name,pos)
    if parent is not None:parent.add_child(out)
    return out

def save(root,name):
    data=N.Data(version=0x14020007,user_version=11,user_version_2=34)
    data.header.endian_type=1
    data.header.export_info.creator=b'Filthy Casuals'
    data.roots=[root]
    path=MESH/(name+'.nif')
    with path.open('wb') as f:data.write(f)
    return path

def collision(root,half,*,mass=0,material=9):
    # Box centered on the authored reference, in Havok units. The visual
    # target's painted face is the box's near plane, not its center.
    extra=N.BSXFlags()
    extra.name=b'BSX'
    extra.integer_data=2
    root.add_extra_data(extra)
    s=N.bhkBoxShape()
    s.radius=.015
    s.material.material=material
    xyz=[a/7 for a in half]
    s.dimensions.x,s.dimensions.y,s.dimensions.z=xyz
    s.minimum_size=min(xyz)
    rb=N.bhkRigidBody()
    rb.shape=s
    rb.mass=mass
    rb.motion_system=4 if mass else 7
    rb.quality_type=3 if mass else 1
    rb.collision_response=1
    rb.deactivator_type=2
    rb.solver_deactivation=1
    rb.havok_col_filter.layer=4 if mass else 1
    rb.havok_col_filter_copy.layer=rb.havok_col_filter.layer
    rb.friction=.7
    rb.restitution=.04
    rb.penetration_depth=.03
    rb.linear_damping=.15
    rb.angular_damping=.21
    if mass:
        for i in range(3):
            setattr(rb.inertia,f'm_{i+1}{i+1}',mass*(xyz[(i+1)%3]**2+xyz[(i+2)%3]**2)/3)
    col=N.bhkCollisionObject()
    col.target=root
    col.body=rb
    col.flags=1
    root.collision_object=col

# 4 x 4 material atlas — sun-bleached, dusty, rusted Mojave palette.
SWATCH={
 'hickory':(136,88,52),'walnut':(78,48,31),'grip':(58,40,30),'rope':(158,131,90),
 'iron':(54,55,53),'steel':(118,120,113),'copper':(142,95,55),'blade':(168,171,166),
 'sage':(64,89,84),'red':(138,54,38),'bone':(186,172,140),'ochre':(174,126,56),
 'coal':(28,29,29),'blue':(68,112,126),'kelly':(86,128,78),'plank':(96,81,64),
}
def atlas():
    size=256
    rgb=np.zeros((size*4,size*4,3),np.float32)
    norms=np.zeros((size*4,size*4,4),np.uint8)
    gen=np.random.default_rng(71)
    y,x=np.indices((size,size))/size
    for i,(name,color) in enumerate(SWATCH.items()):
        def noise(w,h):
            return np.asarray(Image.fromarray(gen.standard_normal((h,w)).astype(np.float32)).resize(
                (size,size),Image.Resampling.BICUBIC))
        base=noise(256,256)
        wear=noise(18,23)*.65+noise(7,9)+base*.2
        spec=26
        if name in ('hickory','walnut','plank'):
            rings=x+.015*np.sin(10*y+1.4*np.sin(7*x))+.006*noise(13,9)
            grain=np.sin(238*rings)+.65*np.sin(88*rings)+noise(110,6)
            cracks=noise(180,6)+.5*noise(48,8)
            value=1+grain*.105+base*.068+.095*wear
            rough=grain*.11+base*.075+cracks*.06
            if name=='plank':
                value+=noise(86,8)*.15-.14
                value[cracks>2.1]*=.38
                # Sun-bleached gray streaks on weathered desert lumber
                bleach=np.clip((wear-.4)*.35,0,.35)
                color_mix=np.array(color)*(1-bleach[:,:,None])+np.array([118,110,96])*bleach[:,:,None]
                layer=color_mix*value[:,:,None]
            else:
                layer=np.array(color)[None,None,:]*value[:,:,None]
        elif name in ('grip','rope'):
            stitches=np.abs(np.sin((14*y+3*x)*PI))
            value=.85+wear*.08+base*.095+.22*stitches
            rough=.26*stitches+base*.065
            value[stitches<.14]*=.64
            layer=np.array(color)[None,None,:]*value[:,:,None]
        else:
            scratch=noise(150,9)
            value=1+wear*.095+.06*base+scratch*.05
            value[scratch+base*.35>2.05]+=.24
            rough=base*.045+scratch*.06
            spec=72 if name in ('iron','steel','copper','blade') else 22
            layer=np.array(color)[None,None,:]*value[:,:,None]
        sl=np.s_[i//4*size:(i//4+1)*size,i%4*size:(i%4+1)*size]
        if name in ('red','sage','ochre','iron','steel','copper','blue','bone','kelly'):
            rusty=(wear+base*.45)>1.22
            layer[rusty]=np.array([92,56,34])*(1+base[rusty,None]*.16)
            # Dusty Mojave grime settled in crevices
            grime=np.clip((wear+noise(10,12)*.5)*.18,0,.28)
            layer=layer*(1-grime[:,:,None])+np.array([124,108,82])*grime[:,:,None]
        rgb[sl]=layer
        dy,dx=np.gradient(rough)
        normals=np.stack([-dx*2.2,dy*2.2,np.ones_like(dx)],axis=2)
        normals/=np.linalg.norm(normals,axis=2,keepdims=True)
        norms[sl]=np.dstack([127.5*(normals+1),np.clip(spec+wear*9,0,255)]).astype('uint8')
    Image.fromarray(np.clip(rgb,0,255).astype('uint8')).convert('RGBA').save(TEX/'field.dds')
    Image.fromarray(norms).save(TEX/'field_n.dds')
    # Weathered pitted-metal / rough-wood normal map for signs and target faces
    msz=256
    my,mx=np.indices((msz,msz))/msz
    mbase=np.asarray(Image.fromarray(gen.standard_normal((64,64)).astype(np.float32)).resize((msz,msz),Image.Resampling.BICUBIC))
    mgrain=np.asarray(Image.fromarray(gen.standard_normal((16,128)).astype(np.float32)).resize((msz,msz),Image.Resampling.BICUBIC))
    mrough=mbase*.12+mgrain*.09+np.sin(my*90)*.02
    mdy,mdx=np.gradient(mrough)
    mn=np.stack([-mdx*2.4,mdy*2.4,np.ones_like(mdx)],axis=2)
    mn/=np.linalg.norm(mn,axis=2,keepdims=True)
    mnorms=np.dstack([127.5*(mn+1),np.full((msz,msz),14)]).astype('uint8')
    Image.fromarray(mnorms).save(TEX/'matte_n.dds')

class Model:
    def __init__(self,node,tag='Body',texture='field'):
        self.node,self.tag,self.texture=node,tag,texture
        self.vertices=[]
        self.uv=[]
        self.tris=[]
    def vertex(self,pos,mat,u,v):
        if mat is not None:
            k=list(SWATCH).index(mat)
            u,v=((k%4)+.035+u*.93)*.25,((k//4)+.035+v*.93)*.25
        self.vertices.append(pos)
        self.uv.append((u,v))
    def face(self,mat,pts,uv=None,reverse=False):
        start=len(self.vertices)
        if uv is None:uv=[(0,1),(1,1),(1,0),(0,0)]
        if len(pts)!=len(uv):raise ValueError((pts,uv))
        for p,tex in zip(pts,uv):self.vertex(p,mat,*tex)
        for k in range(1,len(pts)-1):
            indices=(start,start+k,start+k+1)
            self.tris.append(indices[::-1] if reverse else indices)
    def block(self,mat,p,dx,dy,dz):
        # dx,dy,dz are oriented half-extents. Keep UV Y along the last axis.
        for n,(x,y,z) in enumerate(((dx,dy,dz),(dy,dz,dx),(dz,dx,dy))):
            for sign in (-1,1):
                a=add(p,z,sign)
                self.face(mat,[add(add(a,x,i),y,j) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],reverse=sign<0)
    def box(self,mat,p,dims):
        a,b,c=[x*.5 for x in dims]
        self.block(mat,p,(a,0,0),(0,b,0),(0,0,c))
    def beam(self,mat,p,q,w,h=None,across=(1,0,0)):
        v=vector(q,p)
        a=unit(cross(v,across))
        b=unit(cross(a,v))
        self.block(mat,add(p,v,.5),add((0,0,0),b,w*.5),add((0,0,0),a,(h or w)*.5),add((0,0,0),v,.5))
    def tube(self,mat,p,q,r,s=None,n=10,ends=True):
        s=r if s is None else s
        v=vector(q,p)
        a,b=basis(v)
        rings=[]
        for i in range(n+1):
            u=i/n
            d=add(add((0,0,0),a,cos(2*PI*u)),b,sin(2*PI*u))
            rings.append((add(p,d,r),add(q,d,s)))
        first=len(self.vertices)
        for i,(l,h) in enumerate(rings):
            self.vertex(l,mat,i/n,1)
            self.vertex(h,mat,i/n,0)
        for i in range(n):
            j=first+2*i
            self.tris.extend(((j,j+2,j+3),(j,j+3,j+1)))
        if ends:
            tex=[(.5+.48*cos(2*PI*i/n),.5+.48*sin(2*PI*i/n)) for i in range(n)]
            for j in (0,1):self.face(mat,[r[j] for r in rings[:-1]],tex,reverse=not j)
    def front(self,x,y,z,width,height):
        self.face(None,[(x-width/2,y,z-height/2),(x+width/2,y,z-height/2),
                        (x+width/2,y,z+height/2),(x-width/2,y,z+height/2)])
    def finish(self):
        if not 3<=len(self.vertices)<64000:raise ValueError((self.tag,len(self.vertices)))
        shape=named(N.NiTriShape(),self.tag,(0,0,0))
        data=N.NiTriShapeData()
        shape.data=data
        data.num_vertices=len(self.vertices)
        data.has_vertices=True
        data.vertices.update_size()
        data.has_normals=True
        data.normals.update_size()
        data.num_uv_sets=1
        data.uv_sets.update_size()
        for p,xyz,t,uv in zip(data.vertices,self.vertices,data.uv_sets[0],self.uv):
            p.x,p.y,p.z=xyz
            t.u,t.v=uv
        data.set_triangles(self.tris)
        data.update_center_radius()
        rebuild_surface(shape)
        mat=N.NiMaterialProperty()
        mat.alpha=1
        mat.glossiness=18 if self.texture=='field' else 3
        for color in (mat.diffuse_color,mat.ambient_color):color.r=color.g=color.b=1
        sh=N.BSShaderPPLightingProperty()
        sh.shader_type=1
        sh.smooth=1
        sh.shader_flags.sf_z_buffer_test=1
        sh.shader_flags_2.sf_2_z_buffer_write=1
        ts=N.BSShaderTextureSet()
        ts.num_textures=6
        ts.textures.update_size()
        for i,t in enumerate((self.texture,'field_n' if self.texture=='field' else 'matte_n')):
            ts.textures[i]=('textures\\FilthyCasual\\Archery\\'+t+'.dds').encode()
        sh.texture_set=ts
        shape.add_property(mat)
        shape.add_property(sh)
        self.node.add_child(shape)
        return shape
