"""Original axial cue assemblies. All distances use the pool solver's NIF frame.
Each sliding part has its own pivot. The registered contact point never scales.
"""
from collections import defaultdict
import io
import math
from math import sin,cos,tau
from pathlib import Path
import struct
import time
import numpy as np
from PIL import Image,ImageDraw,ImageFont
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
from .cues import COLOR,UNITS
from .catalog import check

TIP=-50.66993332
LENGTH=102.83071332
BUTT=TIP+LENGTH
GRIP=TIP+LENGTH*.867154979
DIR='textures/FilthyCasual/PrizeCues/'
SHEET=DIR+'foundry.dds'
NORMAL=DIR+'foundry_n.dds'
MODEL='meshes/FilthyCasual/PrizeCues/'
STOCK={'steel':'697372','nickel':'b2bdaf','iron':'333734','brass':'c48a44','copper':'ab6141',
       'ebony':'211f1b','wax':'71bbbc','wood':'7a4f34','leather':'563529','ivory':'e7ddc1',
       'yellow':'efb548','stripe':'3c3c32','white':'fff9e7','rim':'c6eeef','glass':'68a8af',
       'core':'e6fff6','heat':'ff5429','black':'131f20','amber':'ffe08f'}
PALETTE={**STOCK,**{f'f{j}':c for j,c in enumerate(COLOR)}}
for key,v in UNITS.items():
    PALETTE[key]=v.trim
    PALETTE[key+'2']=v.trim2
    PALETTE[key+'+']=v.light
    PALETTE[key+'-']=''.join(f'{round(c*.37):02x}' for c in bytes.fromhex(v.light))
KEYS=list(PALETTE)
check(len(KEYS)<=64,'Palette full')


def dds(im):
    """Write explicit BGRA levels down to a single texel. No external art."""
    w,h=im.size
    levels=1+int(math.log2(max(w,h)))
    header=[124,0x2100f,h,w,w*4,0,levels]+[0]*11+[32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000,
                                              0x401008,0,0,0,0]
    raw=bytearray(b'DDS '+struct.pack('<31I',*header))
    for _ in range(levels):
        raw+=im.tobytes('raw','BGRA')
        im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.Resampling.BOX)
    return bytes(raw)


def sheets(cues):
    # Shared swatches. Patina is drawn in texture space, not baked highlights.
    atlas=Image.new('RGBA',(1024,2048),(50,46,40,255))
    normal=Image.new('RGBA',atlas.size,(128,128,255,68))
    rng=np.random.default_rng(71931)
    y,x=np.mgrid[0:128,0:128]
    for i,(key,hx) in enumerate(PALETTE.items()):
        pure=key.endswith('+') or key in ('white','heat','core','amber','rim','glass')
        grain=rng.normal(0,3,(128,128))+rng.normal(0,2,(128,1))
        color=np.array(list(bytes.fromhex(hx)),float)
        field=np.broadcast_to(color,(128,128,3)).copy()
        spec=109
        if key in ('leather','ebony','wood'):
            grain+=np.sin(x*.32+1.6*np.sin(y*.1))*9
            spec=25
        elif key=='stripe':
            field[(x+y)%36<17]=(226,160,59)
        elif not pure:
            for _ in range(32):
                a,b=rng.integers(0,128,size=2)
                grain[a:a+1,b:b+int(rng.integers(1,15))]+=rng.integers(9,39)
            # Worn enamel on the edges of the colored collars.
            if key not in ('steel','nickel','iron','brass'):
                loss=((np.minimum(y,127-y)<9+rng.normal(0,2,(128,128)))| (grain>28))
                field[loss]=(.60*color+.40*np.array([169,155,132]))
        if pure:grain*=0
        rgb=Image.fromarray(np.clip(field+grain[:,:,None],0,255).astype('uint8'))
        g,h=np.gradient(grain)
        norm=np.stack((128+h*.84,128+g*.84,np.full_like(g,253),np.full_like(g,spec)),axis=-1)
        at=(128*(i%8),128*(i//8))
        atlas.paste(rgb,at)
        normal.paste(Image.fromarray(np.clip(norm,0,255).astype('uint8')),at)
    d=ImageDraw.Draw(atlas)
    for c in cues:
        j=c.serial-1
        x0=256*(j%4)
        y0=1024+42*(j//4)
        d.rectangle((x0,y0,x0+255,y0+41),fill='#362e21')
        d.rounded_rectangle((x0+2,y0+2,x0+253,y0+39),6,outline='#ca984d',width=2,fill='#202c2b')
        title=c.name.removesuffix(' Cue').upper()
        label=c.number+'   '+title
        for size in range(23,9,-1):
            f=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',size)
            if f.getlength(label)<235:break
        d.text((x0+128,y0+19),label,anchor='mm',fill='#f0d89b',font=f)
    return {SHEET:dds(atlas),NORMAL:dds(normal)}


def uv(key,a,b):
    if isinstance(key,int):
        j=key-1
        return ((256*(j%4)+3+a*250)/1024,(1024+42*(j//4)+2+b*38)/2048)
    i=KEYS.index(key)
    return ((128*(i%8)+5+a*118)/1024,(128*(i//8)+5+b*118)/2048)


class Batch:
    def __init__(self):
        self.v=[]
        self.faces=[]

    def ring(self,key,lo,hi,r,s=None,*,n=12,ox=0,oz=0,angle=0,cap=False):
        """Sidewall in the native long axis. Taper and seam have explicit normals."""
        if s is None:s=r
        check(hi>lo and min(r,s)>.001,(lo,hi,r,s))
        slope=(r-s)/(hi-lo)
        mag=math.hypot(1,slope)
        start=len(self.v)
        for i in range(n+1):
            th=angle+i*tau/n
            x,z=cos(th),sin(th)
            for y,rad,t in ((lo,r,0.),(hi,s,1.)):
                self.v.append((ox+rad*x,y,oz+rad*z,x/mag,slope/mag,z/mag,*uv(key,t,i/n)))
            if i<n:
                a=start+2*i
                self.faces.extend(((a,a+1,a+2),(a+2,a+1,a+3)))
        if cap:
            for y,rad,ny in ((lo,r,-1),(hi,s,1)):
                start=len(self.v)
                for i in range(n):
                    th=angle+i*tau/n
                    x,z=cos(th),sin(th)
                    self.v.append((ox+rad*x,y,oz+rad*z,0,ny,0,*uv(key,.5+.46*x,.5+.46*z)))
                for i in range(1,n-1):
                    p=(start,start+i,start+i+1)
                    self.faces.append(p if ny<0 else p[::-1])

    def strip(self,key,y1,y2,r,theta,angle,n=6):
        # Maker's inset plate or a patch spanning part of the barrel.
        start=len(self.v)
        for i in range(n+1):
            t=theta+angle*(i/n-.5)
            x,z=cos(t),sin(t)
            for j,y in enumerate((y1,y2)):
                self.v.append((r*x,y,r*z,x,0,z,*uv(key,j,i/n)))
            if i<n:
                a=start+i*2
                self.faces.extend(((a,a+1,a+2),(a+2,a+1,a+3)))

    def pipe(self,key,a,b,r,s=None,n=6):
        """Tapered line in any direction. Used for wire, teeth and discharge arcs."""
        s=r if s is None else s
        d=np.subtract(b,a)
        d=d/np.linalg.norm(d)
        u=np.cross(d,(0.,1.,0.) if abs(d[1])<.8 else (1.,0.,0.))
        u/=np.linalg.norm(u)
        w=np.cross(u,d)
        start=len(self.v)
        for i in range(n+1):
            nh=cos(tau*i/n)*u+sin(tau*i/n)*w
            for j,(o,rad) in enumerate(((a,r),(b,s))):
                self.v.append((*map(float,np.add(o,nh*rad)),*map(float,nh),*uv(key,j,i/n)))
            if i<n:
                p=start+2*i
                self.faces.extend(((p,p+1,p+2),(p+2,p+1,p+3)))


# Front edges measured in the unlocked weapon's frame. Each sleeve has a
# shorter diameter and its own register. The butt shortens independently.
EDGE=(31.84,20.53,9.48,-2.05,-13.55,-25.05,-36.55,TIP)
TRAVEL=tuple(EDGE[0]-.30*i-x for i,x in enumerate(EDGE))+(-4.72,)
RADIUS=(1.395,1.287,1.176,1.025,.876,.741,.607,.458)


class Piece:
    def __init__(self):
        self.body,self.glass,self.lamp,self.idle,self.live,self.pulse=[Batch()for _ in range(6)]


def design(c):
    p=[Piece()for i in TRAVEL]
    family=c.family
    paint='f'+str(c.inlay)
    light=family+'+'
    trim=family+'2'
    low=family+'-'
    beam=family=='laser'
    bottle=family in ('laser','plasma','arc')
    # The load-bearing hilt never translates, regardless of weapon position.
    h=p[0].body
    h.ring('iron',31.84,46.82,1.361,1.375,n=16)
    h.ring('nickel',31.84,32.31,1.475,n=16)
    h.ring('brass',32.31,32.61,1.428,n=16)
    h.ring(('ebony','leather','wood')[c.wrap],32.57,46.27,1.397,n=18)
    for i in range(12):
        y=32.84+i*1.095
        if c.wrap==0:h.ring('iron',y,y+.61,1.422,n=14)
        elif c.wrap==1:h.ring('copper' if i%3==0 else 'ebony',y,y+.145,1.414,n=16)
        elif i in (0,1,5,6,10,11):h.ring('brass',y,y+.193,1.419,n=16)
    h.ring('nickel',46.17,46.83,1.463,n=16)
    p[0].lamp.ring(light,32.03,32.21,1.502,n=16)
    # Sliding counterweight, with one, two or three luminous grade marks.
    tail=p[8]
    b=tail.body.ring
    b('iron',46.57,51.58,1.24,n=12)
    for i in range(1+c.level):
        y=47.27+.72*i
        b(paint,y,y+.51,1.27)
        tail.lamp.ring(light,y+.02,y+.31,1.285)
    b('brass',49.77,50.26,1.29)
    b(trim,50.26,51.41,1.30,1.26,n=7+2*c.butt)
    b('ebony',51.37,BUTT,1.422,.94,n=14,cap=True)
    # Wide metal collar and enamel maker's plates adjacent to the grip.
    name=p[1]
    b=name.body.ring
    b('iron',20.53,32.29,1.229)
    b(paint,21.36,30.79,1.252,1.263,n=18)
    for phase in (math.pi/2,3*math.pi/2,0,math.pi):
        name.body.strip(c.serial,21.86,30.12,1.272,phase,1.19,8)
    for y in (20.53,21.14,30.45,31.09):
        b('brass',y,y+.29,1.287,n=16)
    name.lamp.ring(light,20.84,21.09,1.29,n=16)
    # A moving power cell behind a window or a vented pneumatic jacket.
    cell=p[2]
    b=cell.body.ring
    b('brass',9.48,10.07,1.172,n=16)
    b('iron',9.9,20.97,.66 if bottle else 1.028,n=16)
    b('brass',19.92,20.27,1.16,n=16)
    cell.lamp.ring(light,9.69,9.89,1.198,n=16)
    if bottle:
        cell.glass.ring('rim',10.,19.94,1.09,n=18)
        cell.idle.ring(low,10.,19.94,.776,n=12)
        cell.live.ring(light,10.,19.94,.82,n=12)
        for k in range(3):
            a=k*tau/3+.4
            b('nickel',10.,19.99,.091,n=7,ox=1.082*cos(a),oz=1.082*sin(a))
        if family=='plasma':
            for k in range(9):
                y=10.35+k
                b('iron',y,y+.168,1.114,n=14)
                cell.pulse.ring('core',y+.22,y+.57,.91)
        elif family=='arc':
            for k in range(3):
                a=tau*k/3
                last=None
                for j in range(12):
                    t=a+(.36 if j%2 else -.27)
                    v=(.984*cos(t),10.15+j*.87,.984*sin(t))
                    if last:cell.pulse.pipe('white',last,v,.090,n=5)
                    last=v
        else:
            for y in (10.8,12.6,14.4,16.2,18.):
                b('nickel',y,y+.29,1.104)
                cell.pulse.ring('core',y+.4,y+.82,.96)
    else:
        b(family,10.,19.97,1.055)
        for y in (10.54,18.9):b('steel',y,y+.454,1.161)
        b('stripe',13.,16.,1.077)
        for k in range(4):
            a=k*tau/4
            x,z=cos(a),sin(a)
            b('brass',10.79,19.1,.111,n=7,ox=1.065*x,oz=1.065*z)
            cell.live.ring(light,12.,17.36,.063,n=6,ox=1.123*x,oz=1.123*z)
            cell.pulse.ring('amber',13.,14.01,.073,n=6,ox=1.134*x,oz=1.134*z)
    # Four thin telescopic tubes. No vertex or texture scaling. Laser has
    # translucent capillaries and a continuous beam, other tubes are blued
    # tool steel or copper with visible sliding lands and ceramic bushings.
    for i in range(3,7):
        part=p[i]
        lo,hi=EDGE[i],EDGE[i-1]
        r=RADIUS[i]
        b=part.body.ring
        if beam:
            part.glass.ring('glass',lo,hi+.23,r-.083,n=12)
            part.idle.ring('laser-',lo,hi+.08,.144,n=9)
            part.live.ring('core',lo,hi+.05,.232,n=10)
            for k in range(3):
                a=k*tau/3
                part.live.ring(light,lo,hi+.03,.106,n=6,ox=.271*cos(a),oz=.271*sin(a))
            if i==3:
                b('iron',5.05,9.56,.93)
                for y in (4.92,6.1,7.54):b('nickel',y,y+.46,1.024)
        else:
            b('copper' if family in ('plasma','flame') and i%2 else 'steel',lo,hi+.41,r-.061,r-.043,n=16)
            b(paint,lo+.76,lo+1.56,r-.033)
            for k in range(3):
                part.body.strip(trim,lo+1.52,hi-.76,r-.032,k*tau/3+.13,.24,3)
            if family in ('plasma','arc'):
                for k in range(3):
                    part.live.strip(light,lo+1.67,hi-.89,r-.022,k*tau/3+.13,.105,3)
        b('brass' if i%2 else 'nickel',lo,lo+.204,r,n=14)
        b('iron',lo+.233,lo+.62,r-.009)
        b('nickel',hi-.578,hi-.27,r-.018)
        part.lamp.ring(light,lo+.27,lo+.48,r+.006,n=14)
    # Dry point, suspended tip and last coupling. Fold-out parts only appear
    # after full lock in combat, and retract before any sleeve moves back.
    front=p[7]
    b=front.body.ring
    b('wax',TIP,TIP+.45,.325,.372,n=14,cap=True)
    b('ivory',TIP+.45,-48.68,.372,.397)
    b('brass',-48.72,-48.4,.466,cap=True)
    front.lamp.ring(light,-48.76,-48.51,.481,n=14)
    if beam:
        front.glass.ring('glass',-48.54,-36.47,.442,.509,n=16,cap=True)
        b('nickel',-44.2,-43.69,.523,n=14)
        front.idle.ring('laser-',-48.55,-36.49,.144,n=9)
        front.live.ring('core',-48.5,-36.52,.229,n=10)
        for k in range(3):
            a=k*tau/3
            front.live.ring(light,-47.4,-36.51,.103,n=6,ox=.267*cos(a),oz=.267*sin(a))
        for y in (-47.9,-47.28,-46.75,-45.28,-44.72):
            front.pulse.ring(light,y,y+.125,.409,n=10)
    else:
        b('steel',-48.55,-36.25,.399,.481,n=16)
        b(paint,-45.72,-43.23,.455,.476)
        b('brass',-43.25,-42.78,.511)
        if family=='plasma':
            front.glass.ring('rim',-43.11,-37.32,.514,n=16)
            for k in range(6):
                y=-42.99+k*.903
                b('nickel',y,y+.19,.539,n=14)
                front.live.ring(light,y+.244,y+.84,.498)
                front.pulse.ring('core',y+.406,y+.55,.502)
        elif family=='arc':
            for k in range(5):
                b('copper',-41.8+k*.79,-41.53+k*.79,.537)
                front.live.ring(light,-41.42+k*.79,-41.12+k*.79,.509)
        elif family=='air':
            for i in range(5):
                y=-42.6+i*1.143
                b('steel',y,y+.55,.547,n=10)
                front.pulse.ring(light,y+.612,y+1.01,.494)
            front.live.ring('amber',-45.8,-43.38,.475)
        elif family=='spike':
            for i in range(3):
                y=-42.3+2.22*i
                b('iron',y-.32,y+.32,.544)
                for j in range(5):
                    a=j*tau/5+i*.64
                    r=2.61-i*.19
                    front.live.pipe('nickel',(.46*cos(a),y,.46*sin(a)),(r*cos(a),y-1.03,r*sin(a)),.414,.036,n=7)
                front.pulse.ring(light,y-.12,y+.12,.55)
        elif family=='flame':
            b('iron',-43.,-38.2,.517)
            for i in range(5):
                a=tau*i/5
                x,z=cos(a),sin(a)
                b('brass',-43.12,-38.8,.064,n=6,ox=.481*x,oz=.481*z)
                length=(3.8,5.97,4.63,5.62,3.27)[i]
                f=(.487*x,-42.64,.487*z)
                t=(1.54*x,-44.61,1.54*z)
                front.live.pipe('heat',f,t,.318,.48,n=7)
                front.pulse.pipe(light,t,(1.19*x,-42.9-length,1.19*z),.52,.028,n=6)
                front.live.pipe('amber',f,(1.95*x,-45.68,1.95*z),.275,.052,n=6)
    return p


def node(cls,name,hidden=False):
    v=cls()
    v.name=name.encode('ascii')
    v.flags=14+int(hidden)
    v.scale=1
    v.rotation.set_identity()
    return v


def shape(name,batch,kind='base'):
    check(0<len(batch.v)<65535,'Geometry budget')
    s=node(N.NiTriShape,name)
    a=N.NiTriShapeData()
    s.data=a
    a.num_vertices=len(batch.v)
    a.has_vertices=a.has_normals=True
    a.vertices.update_size()
    a.normals.update_size()
    a.num_uv_sets=1
    a.uv_sets.update_size()
    for v,n,t,row in zip(a.vertices,a.normals,a.uv_sets[0],batch.v,strict=True):
        v.x,v.y,v.z=row[:3]
        n.x,n.y,n.z=row[3:6]
        t.u,t.v=row[6:]
    a.set_triangles(batch.faces)
    a.update_center_radius()
    s.update_tangent_space()
    mat=N.NiMaterialProperty()
    mat.alpha=1
    mat.glossiness=26
    for col in (mat.diffuse_color,mat.ambient_color):col.r=col.g=col.b=1
    if kind=='light':
        mat.emissive_color.r=mat.emissive_color.g=mat.emissive_color.b=1
        mat.emit_multi=1.7
        sh=N.BSShaderNoLightingProperty()
        sh.shader_type=33
        sh.shader_flags.sf_z_buffer_test=1
        sh.shader_flags_2.sf_2_z_buffer_write=1
        sh.shader_flags_2.sf_2_no_fade=1
        sh.file_name=SHEET.replace('/','\\').encode()
        sh.falloff_start_opacity=sh.falloff_stop_opacity=1
    else:
        sh=N.BSShaderPPLightingProperty()
        sh.shader_type=1
        sh.smooth=1
        sh.shader_flags.sf_z_buffer_test=1
        sh.shader_flags_2.sf_2_z_buffer_write=int(kind!='glass')
        sh.shader_flags.sf_specular=1
        mat.specular_color.r=mat.specular_color.g=mat.specular_color.b=.50
        ts=N.BSShaderTextureSet()
        ts.num_textures=6
        ts.textures.update_size()
        ts.textures[0]=SHEET.replace('/','\\').encode()
        ts.textures[1]=NORMAL.replace('/','\\').encode()
        sh.texture_set=ts
    s.add_property(mat)
    s.add_property(sh)
    if kind=='glass':
        mat.alpha=.29
        alpha=N.NiAlphaProperty()
        alpha.flags=4845 & ~512
        alpha.threshold=0
        s.add_property(alpha)
    return s


def assemble(c):
    f=N.Data(version=0x14020007,user_version=11,user_version_2=34)
    f.header.endian_type=1
    f.header.export_info.creator=b'Filthy Casuals'
    root=node(N.BSFadeNode,'PoolCue')
    f.roots=[root]
    flags=N.BSXFlags()
    flags.name=b'BSX'
    flags.integer_data=66
    root.add_extra_data(flags)
    prn=N.NiStringExtraData()
    prn.name=b'Prn'
    prn.string_data=b'Weapon'
    root.add_extra_data(prn)
    # A loose cue lies fully extended with its power off. TTWVR measures
    # the weapon when loading the model, before the grip drives the slides.
    # A short bind pose registers a short melee weapon even at full extension.
    # Keep the world capsule and native attachment at the true working length.
    tube=N.bhkCapsuleShape()
    tube.material.material=9
    radius=1.09
    tube.radius=tube.radius_1=tube.radius_2=radius/7
    tube.first_point.y=(GRIP-BUTT+radius)/7
    tube.second_point.y=(GRIP-TIP-radius)/7
    body=N.bhkRigidBody()
    body.shape=tube
    body.mass=1
    body.center.y=(2*GRIP-TIP-BUTT)/14
    body.motion_system,body.quality_type,body.collision_response=4,3,1
    body.deactivator_type,body.solver_deactivation=2,1
    body.havok_col_filter.layer=body.havok_col_filter_copy.layer=4
    body.friction,body.restitution,body.penetration_depth=.52,.025,.015
    body.linear_damping,body.angular_damping=.15,.2
    body.inertia.m_11=body.inertia.m_33=((BUTT-TIP)/7)**2/12+(radius/7)**2/4
    body.inertia.m_22=(radius/7)**2/2
    col=N.bhkCollisionObject()
    col.target,col.body,col.flags=root,body,1
    root.collision_object=col
    # The native melee attachment sits at the hand and points down +Y.
    # The pool solver measures the face down -Y relative to the shaft centre.
    # Keep that exact leaf frame for strokes. Place the whole assembly on the
    # hilt in melee, including the tip, bottle, accents and idle guide.
    assembly=node(N.NiNode,'FC_PrizeFrame')
    assembly.rotation.m_11=assembly.rotation.m_22=-1
    assembly.translation.y=GRIP
    root.add_child(assembly)
    root=assembly
    for i,part in enumerate(design(c)):
        stage=root if i==0 else node(N.NiNode,'FC_Slide'+str(i))
        if i:
            # The draw starts compact in prize_runtime and ends at this bind pose.
            stage.translation.y=0
            root.add_child(stage)
        for batch,title,kind,dark in (
                (part.body,'PoolCue:0' if not i else 'FC_Tube'+str(i),'base',False),
                (part.glass,'FC_Vitreous' if i==2 else 'FC_Lens'+str(i),'glass',False),
                (part.lamp,'FC_Lock'+str(i),'light',True),
                (part.idle,'FC_PrizeGuide' if i==2 else 'FC_Fibre'+str(i),'light',True),
                (part.live,'FC_Discharge' if i==2 else 'FC_Live'+str(i),'light',True),
                (part.pulse,'FC_PrizePulse' if i==2 else 'FC_Pilot'+str(i),'light',True)):
            if not batch.faces:continue
            elem=shape(title,batch,kind)
            if title=='FC_Discharge':
                live=node(N.NiNode,'FC_PrizeLive',True)
                live.add_child(elem)
                stage.add_child(live)
            else:
                if dark:elem.flags=15
                stage.add_child(elem)
    data=io.BytesIO()
    f.write(data)
    return data.getvalue()


def validate(raw,c):
    f=N.Data()
    f.read(io.BytesIO(raw))
    root,=f.roots
    check(root.name==b'PoolCue' and root.collision_object.body.shape.radius>0,c.model)
    nodes={s.name:s for s in f.blocks if isinstance(s,N.NiAVObject)}
    arm=nodes[b'FC_PrizeFrame']
    check(arm in root.children and nodes[b'PoolCue:0'] in arm.children and
          arm.rotation.m_11==arm.rotation.m_22==-1 and arm.rotation.m_33==1 and
          abs(arm.translation.y-GRIP)<.0001 and GRIP-TIP>85 and BUTT-GRIP<15,c.name)
    shaft=root.collision_object.body.shape
    check(abs(shaft.first_point.y*7-1.09-(GRIP-BUTT))<.0001 and
          abs(shaft.second_point.y*7+1.09-(GRIP-TIP))<.0001,'Working capsule moved')
    check(nodes[b'PoolCue:0'].flags==14 and nodes[b'FC_PrizeLive'].flags==15 and
          nodes[b'FC_PrizePulse'].flags==15 and b'FC_Discharge' in nodes,(c.name,'switch'))
    if c.family in ('laser','plasma','arc'):
        check(b'FC_PrizeGuide' in nodes and b'FC_Vitreous' in nodes,c.name)
    for i,d in enumerate(TRAVEL):
        section=nodes[('FC_Slide'+str(i)).encode()] if i else arm
        if i:check(section in arm.children and abs(section.translation.y)<.00001,'Register shifted')
        lamp=nodes[('FC_Lock'+str(i)).encode()]
        check(lamp in section.children and lamp.flags==15,'Unsafe lock lamp')
        body=nodes[('FC_Tube'+str(i)).encode()] if i else nodes[b'PoolCue:0']
        check(body in section.children and body.flags==14,'Missing sleeve')
        for part in section.children:
            if not isinstance(part,N.NiTriShape) or part.flags&1:continue
            yy=[v.y+d for v in part.data.vertices]
            check(min(yy)>=EDGE[0]-2.11 and max(yy)<=BUTT+TRAVEL[-1]+.01,(c.name,'pocket length',i,part.name,min(yy),max(yy)))
    shapes=[s for s in f.blocks if isinstance(s,N.NiTriShape)]
    for s in shapes:
        check(len(s.data.vertices)>0 and s.data.num_triangles>0 and s.data.has_normals
              and len(s.data.uv_sets)==1,(c.name,s.name))
    vs=[p.y for s in shapes for p in s.data.vertices]
    check(abs(min(vs)-TIP)<.0001 and abs(max(vs)-BUTT)<.0001,(c.name,'stroke extent'))
    check(max(math.hypot(p.x,p.z)for s in shapes for p in s.data.vertices)<2.8,(c.name,'envelope'))
    return sum(s.data.num_triangles for s in shapes)


def build_one(c):
    data=assemble(c)
    count=validate(data,c)
    return 'meshes/'+c.model.replace('\\','/'),data,count
