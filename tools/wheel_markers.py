"""Build the optional selector backplates from original geometry and colors."""
from pathlib import Path
import hashlib
import math
import time
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
from PIL import Image, ImageDraw
from book_mesh_normals import rebuild_surface
from book_textures import write_book_texture

output = Path(__file__).resolve().parents[1] / 'build/wheel-markers'
mesh = Path('meshes/FilthyCasual/wheel-guide.nif')
brass = Path('textures/FilthyCasual/wheel-guide.dds')


def face():
    # Inset metal lip, four short enamel arcs and a broad, quiet middle.
    image = Image.new('RGB',(1024,1024),(23,20,14))
    draw = ImageDraw.Draw(image)
    def bounds(r):
        return (512-r,512-r,511+r,511+r)
    def disk(r,ink):
        draw.ellipse(bounds(r),fill=ink)
    disk(488,(25,21,17))
    disk(481,(121,88,52))
    disk(472,(35,29,22))
    disk(434,(230,177,87))
    disk(425,(57,42,31))
    for r in range(412,0,-1):
        v=(1-(r/412)**2)**.48
        disk(r,(round(92+78*v),round(72+69*v),round(50+41*v)))
    for a in range(0,360,90):
        draw.arc(bounds(471),a+7,a+83,fill=(255,205,118),width=24)
        draw.arc(bounds(469),a-2,a+2,fill=(235,167,73),width=40)
    return image


def plate(slot):
    """Use an opaque, single-sided fan facing the player in the XZ plane."""
    shape = N.NiTriShape()
    shape.name = ('FCWheel%d'%slot).encode()
    shape.flags = 14
    shape.scale = 1
    shape.rotation.set_identity()
    radius = 6.32 if slot<6 else 5.48
    angle = slot*math.tau/6
    cx,cz = (14*math.sin(angle),14*math.cos(angle)) if slot<6 else (0,0)
    shape.translation.x,shape.translation.z=cx,cz
    fan = [(0,0)] + [(math.cos(i*math.tau/48),math.sin(i*math.tau/48)) for i in range(48)]
    data = N.NiTriShapeData()
    shape.data = data
    data.num_vertices = len(fan)
    data.has_vertices = data.has_normals = data.has_vertex_colors = True
    data.num_uv_sets = 1
    for array in (data.vertices,data.normals,data.vertex_colors,data.uv_sets):
        array.update_size()
    for i,(x,z) in enumerate(fan):
        p,uv,c = data.vertices[i],data.uv_sets[0][i],data.vertex_colors[i]
        p.x,p.y,p.z = radius*x,0,radius*z
        uv.u,uv.v = .5+.479*x,.5-.479*z
        c.r=c.g=c.b=.38
        c.a=1
    data.set_triangles([(0,1+i,1+(i+1)%48) for i in range(48)])
    data.update_center_radius()
    rebuild_surface(shape)
    material,shader=finish()
    shape.add_property(material)
    shape.add_property(shader)
    return shape


def finish():
    material=N.NiMaterialProperty()
    material.alpha=1
    material.glossiness=4
    light=material.emissive_color
    light.r=light.g=light.b=.90
    shader=N.BSShaderPPLightingProperty()
    shader.shader_type=shader.smooth=1
    shader.shader_flags.sf_z_buffer_test=1
    shader.shader_flags_2.sf_2_z_buffer_write=1
    shader.shader_flags_2.sf_2_vertex_colors=1
    textures=N.BSShaderTextureSet()
    textures.num_textures=6
    textures.textures.update_size()
    textures.textures[0]=str(brass).replace('/','\\').encode()
    textures.textures[1]=b'textures\\FilthyCasual\\Book\\flat_n.dds'
    shader.texture_set=textures
    return material,shader


def geometry():
    scene = N.Data(version=0x14020007,user_version=11,user_version_2=34)
    scene.header.endian_type=1
    scene.header.export_info.creator=b'Filthy Casuals'
    root=N.NiNode()
    root.name=b'FCWheelFaces'
    root.flags=14
    root.scale=1
    root.rotation.set_identity()
    scene.roots=[root]
    for slot in range(7):
        root.add_child(plate(slot))
    return scene


def build():
    for path in (mesh,brass):
        (output/path).parent.mkdir(parents=True,exist_ok=True)
    write_book_texture(face(),output/brass,256)
    with (output/mesh).open('wb') as stream:
        geometry().write(stream)
    check=N.Data()
    with (output/mesh).open('rb') as stream:
        check.read(stream)
    shapes=check.roots[0].children
    assert [s.name for s in shapes]==[b'FCWheel%d'%i for i in range(7)]
    assert len({s.properties[1] for s in shapes})==7, 'The renderer needs a shader per plate'
    assert all(s.data.num_triangles==48 and s.data.normals[0].y<-.99
               and s.collision_object is None for s in shapes)
    for path in (mesh,brass):
        print(path,hashlib.sha256((output/path).read_bytes()).hexdigest())


if __name__=='__main__':
    build()
