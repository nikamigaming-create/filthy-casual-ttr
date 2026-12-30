"""Authored saloon scoreboard, natural slate and native movable chalk tools."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORLD=np.array([22.,-169.,3549.])
TOOL_Z=-32.45
TALLIES=60
MARKS=TALLIES+512
BOXES=[
 ("Case",(-1.5,-60,-36),(1.5,60,36)),
 ("Crown",(-4,-62,34),(1,62,38)),
 ("LeftEdge",(-4,57,-35),(1,61,35)),
 ("RightEdge",(-4,-61,-35),(1,-57,35)),
 ("Ledge",(-11,-61,-36),(1,61,-34.3)),
 ("BallShelf",(-32.,-55.,-53.),(1.,55.,-50.)),
 ("ShelfBraceL",(-26.,-49.,-58.),(1.,-46.,-53.)),
 ("ShelfBraceR",(-26.,46.,-58.),(1.,49.,-53.)),
 ("Lip",(-11.3,-61,-34.3),(-9.8,61,-32.5))
]
TEX="FilthyCasualPool/Equipment"
def texture(mod,name,base,noise=5,size=(128,128)):
    rng=np.random.default_rng(sum(map(ord,name)))
    w,h=size
    pixels=np.fromiter(base,dtype=float)[None,None,:]+rng.normal(0,noise,(h,w,1))
    # Weathered Fallout slate: corner grime vignette + faint chalk dust smears
    yy,xx=np.mgrid[0:h,0:w]
    edge=np.maximum(np.abs(xx/max(w-1,1)-.5),np.abs(yy/max(h-1,1)-.5))*2.
    pixels*=(1.-.26*np.clip((edge-.55)/.45,0,1)**1.6)[:,:,None]
    if w>=256:
        smear=rng.normal(0,1,(h//8,w//8))
        smear_im=np.array(Image.fromarray(np.clip(128+smear*42,0,255).astype(np.uint8)).resize((w,h),Image.Resampling.BILINEAR),dtype=float)-128.
        pixels+=smear_im[:,:,None]*0.22
    im=Image.fromarray(np.clip(pixels,0,255).astype(np.uint8),"RGB")
    path=mod/"textures"/TEX/(name+".dds");path.parent.mkdir(parents=True,exist_ok=True)
    return im,path

def shape(api,nm,vertices,normals,tris,uv,texture):
    N=api.N
    obj=N.NiTriShape();obj.name=nm.encode();obj.flags=14;obj.scale=1;obj.rotation.set_identity()
    dat=N.NiTriShapeData();obj.data=dat
    dat.num_vertices=len(vertices);dat.has_vertices=True;dat.vertices.update_size()
    dat.has_normals=True;dat.normals.update_size();dat.num_uv_sets=1;dat.uv_sets.update_size()
    for t,v in zip(dat.vertices,vertices):api.vector(t,v)
    for t,v in zip(dat.normals,normals):api.vector(t,v)
    for t,v in zip(dat.uv_sets[0],uv):t.u,t.v=v
    dat.set_triangles(tris);dat.update_center_radius()
    mat=N.NiMaterialProperty();mat.alpha=1
    shader=N.BSShaderNoLightingProperty();shader.shader_type=33
    shader.shader_flags.sf_z_buffer_test=1;shader.shader_flags_2.sf_2_z_buffer_write=1;shader.shader_flags_2.sf_2_no_fade=1
    shader.file_name=("textures/"+TEX+"/"+texture+".dds").replace("/","\\").encode()
    shader.falloff_start_opacity=shader.falloff_stop_opacity=1
    obj.add_property(mat);obj.add_property(shader);return obj

def box(api,name,lo,hi,tex):
    v=[];norm=[];uv=[];tris=[]
    for axis in range(3):
        for sign in (-1,1):
            n=np.zeros(3);n[axis]=sign
            other=[j for j in range(3) if j!=axis];corners=[]
            for a,b in ((0,0),(1,0),(1,1),(0,1)):
                p=list(lo);p[axis]=(hi if sign==1 else lo)[axis]
                p[other[0]]=(hi if a else lo)[other[0]];p[other[1]]=(hi if b else lo)[other[1]];corners.append(p)
            if np.dot(np.cross(np.subtract(corners[1],corners[0]),np.subtract(corners[2],corners[0])),n)<0:corners.reverse()
            i=len(v);v.extend(corners);norm.extend([n]*4);uv.extend(((0,1),(1,1),(1,0),(0,0)))
            tris.extend(((i,i+1,i+2),(i,i+2,i+3)))
    return shape(api,name,v,norm,tris,uv,tex)

def panel(api,name,left,right,bottom,top,depth,tex):
    v=[(-depth,-x,y) for x,y in [(left,bottom),(right,bottom),(right,top),(left,top)]]
    return shape(api,name,v,[(-1,0,0)]*4,[(0,1,2),(0,2,3)],[(0,1),(1,1),(1,0),(0,0)],tex)

def board(api,wood_raw,hull_raw,mod):
    import cue_storage
    N=api.N
    data,meta=cue_storage.create(api,wood_raw,hull_raw,boxes_override=BOXES)
    root=data.roots[0];root.name=b"FCSaloonChalkboard"
    slate,path=texture(mod,"slate",(38,44,37),5,(1024,576))
    d=ImageDraw.Draw(slate)
    d.line((512,113,512,534),fill=(102,104,88),width=3)
    d.line((43,170,976,170),fill=(92,96,80),width=3)
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",45)
    d.text((512,42),"PROSPECTOR SALOON",anchor="mm",font=font,fill=(196,190,162),stroke_width=0)
    d.text((512,92),"R A C K S",anchor="mm",font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",26),fill=(164,162,139))
    # Faint chalk-eraser streaks and scratches on the worn saloon board
    rng=np.random.default_rng(4207)
    for _ in range(18):
        x0,y0=int(rng.integers(55,960)),int(rng.integers(180,530))
        d.line((x0,y0,x0+int(rng.integers(-50,50)),y0+int(rng.integers(-14,14))),fill=(64,69,59),width=2)
    slate.save(path)
    root.add_child(panel(api,"Slate",-57,57,-34.3,34,1.56,"slate"))
    for tag,label,c in [("You","YOU",-1),("Sunny","SUNNY",1),("P1","PLAYER 1",-1),("P2","PLAYER 2",1)]:
        im,path=texture(mod,"label-"+tag,(40,49,41),2,(256,60))
        ImageDraw.Draw(im).text((128,30),label,anchor="mm",font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",42),fill=(224,218,189))
        im.save(path)
        p=panel(api,"FC_Label_"+tag,28*c-21,28*c+21,14,22,1.65,"label-"+tag)
        if tag.startswith("P"):p.flags|=1
        root.add_child(p)
    im,path=texture(mod,"mark",(226,220,191),12,(64,16));im.save(path)
    for i in range(MARKS):
        # A valid rigid bound when the NIF loads, then the runtime relocates it.
        # Independent geometry prevents a shared correction while slots move.
        if i<TALLIES:
            obj=box(api,f"FC_Chalk_{i:03}",(0,-.065,-.003),(1,.065,.003),"mark")
        elif i==TALLIES:
            angles=np.arange(10)*2*np.pi/10
            rim=[(0.,-np.cos(a),np.sin(a)) for a in angles]
            obj=shape(api,f"FC_Brush_{i:03}",[(0.,0.,0.)]+rim,[(-1.,0.,0.)]*11,
                      [(0,1+j,1+(j+1)%10) for j in range(10)],
                      [(.5,.5)]+[(.5+.5*np.cos(a),.5+.5*np.sin(a)) for a in angles],"mark")
            brush=obj
        else:
            obj=N.NiTriShape();obj.name=f"FC_Brush_{i:03}".encode();obj.flags=14
            obj.scale=1;obj.rotation.set_identity();obj.data=brush.data
            for prop in brush.get_properties():obj.add_property(prop)
        obj.flags|=1
        api.vector(obj.translation,(.8,0.,0.))
        root.add_child(obj)
    meta.update({"world_board":WORLD.tolist(),"drawable_face_depth":1.56,"editable_marks":MARKS})
    return data,meta

def tool(api,donor_raw,mod,erase):
    N=api.N
    data=api.read_nif(donor_raw);root=N.BSFadeNode();root.flags=14;root.name=b"FCEraser" if erase else b"FCWhiteChalk";data.roots=[root]
    colors={"eraserwood":(106,78,45),"eraserfelt":(48,43,36),"whitechalk":(211,202,167),"chalkwrap":(129,112,75)}
    for name in (("eraserwood","eraserfelt") if erase else ("whitechalk","chalkwrap")):
        im,path=texture(mod,name,colors[name],7);im.save(path)
    if erase:
        half=np.array([5.2,2.5,1.45])
        root.add_child(box(api,"Worn maple",(-5.15,-2.45,-.28),(5.15,2.45,1.45),"eraserwood"))
        root.add_child(box(api,"Felt",(-5.2,-2.5,-1.45),(5.2,2.5,-.29),"eraserfelt"))
    else:
        half=np.array([.72,.72,1.55])
        root.add_child(box(api,"Chalk",(-.66,-.66,-1.55),(.66,.66,1.55),"whitechalk"))
        root.add_child(box(api,"Paper wrap",(-.72,-.72,-1.45),(.72,.72,.30),"chalkwrap"))
    shape=N.bhkBoxShape();shape.material.material=0
    shape.radius=.014;shape.minimum_size=float(half.min()/api.HAVOK_SCALE)
    api.vector(shape.dimensions,half/api.HAVOK_SCALE)
    mass=.07 if erase else .025
    phys=half/api.HAVOK_SCALE;tensor=np.diag(mass*(np.sum(phys**2)-phys**2)/3)
    api.add_body(data,donor_raw,shape,mass,np.zeros(3),tensor)
    return data
