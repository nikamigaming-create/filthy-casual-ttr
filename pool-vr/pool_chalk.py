"""Original small pool-chalk mesh and texture; native physics added by importer."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def create(api, template, mod):
    N=api.N
    data=api.read_nif(template)
    root=N.BSFadeNode();root.name=b'FCPoolChalk';root.flags=14
    data.roots=[root]
    # About 22mm square. Separate vertices preserve the paper-box hard edges.
    half=(.78,.78,.70)
    vertices=[];normals=[];uvs=[];triangles=[]
    for axis in range(3):
      for sign in (-1,1):
        other=[i for i in range(3) if i!=axis]
        normal=np.zeros(3);normal[axis]=sign
        face=[]
        for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
          v=np.zeros(3);v[axis]=sign*half[axis];v[other[0]]=a*half[other[0]];v[other[1]]=b*half[other[1]];face.append(v)
        if np.dot(np.cross(face[1]-face[0],face[2]-face[0]),normal)<0:face=face[::-1]
        start=len(vertices);vertices.extend(face);normals.extend([normal]*4)
        top=axis==2 and sign==1
        u0,u1=(.51,.99) if top else (.01,.49)
        uvs.extend(((u0,.01),(u1,.01),(u1,.99),(u0,.99)))
        triangles.extend(((start,start+1,start+2),(start,start+2,start+3)))
    shape=N.NiTriShape();shape.name=b'Wrapped pool chalk';shape.flags=14;shape.scale=1;shape.rotation.set_identity();d=N.NiTriShapeData();shape.data=d
    d.num_vertices=len(vertices);d.has_vertices=True;d.vertices.update_size();d.has_normals=True;d.normals.update_size();d.num_uv_sets=1;d.uv_sets.update_size()
    for dst,v in zip(d.vertices,vertices):api.vector(dst,v)
    for dst,v in zip(d.normals,normals):api.vector(dst,v)
    for dst,v in zip(d.uv_sets[0],uvs):dst.u,dst.v=v
    d.set_triangles(triangles);d.update_center_radius();shape.update_tangent_space()
    mat=N.NiMaterialProperty();mat.alpha=1;mat.glossiness=4
    shader=N.BSShaderPPLightingProperty();shader.shader_type=1;shader.smooth=1;shader.shader_flags.sf_z_buffer_test=1;shader.shader_flags_2.sf_2_z_buffer_write=1
    tex=N.BSShaderTextureSet();tex.num_textures=6;tex.textures.update_size();tex.textures[0]=b'textures\\FilthyCasualPool\\Equipment\\chalk.dds';shader.texture_set=tex
    shape.add_property(mat);shape.add_property(shader);root.add_child(shape)
    rng=np.random.default_rng(311);noise=rng.normal(0,5,(128,256,1))
    pixels=np.zeros((128,256,3));pixels[:,:128]=(169,157,114);pixels[:,128:]=(35,89,107)
    pixels=np.clip(pixels+noise,0,255).astype(np.uint8)
    image=Image.fromarray(pixels,'RGB');draw=ImageDraw.Draw(image)
    draw.rectangle((5,5,122,122),outline=(69,59,40),width=3)
    draw.ellipse((29,18,98,87),fill=(45,72,70),outline=(83,75,50),width=2)
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',19)
    draw.text((32,91),'CHALK',font=font,fill=(51,47,32))
    draw.ellipse((160,32,224,96),outline=(24,66,82),width=6)
    path=mod/'textures/FilthyCasualPool/Equipment/chalk.dds';path.parent.mkdir(parents=True,exist_ok=True);image.save(path)
    return data,np.array(half)
