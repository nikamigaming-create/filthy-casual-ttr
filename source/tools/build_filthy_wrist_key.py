"""Author the fourth key with local references to the stock Pip-Boy atlas."""
from math import cos, sin, sqrt, tau
from pathlib import Path
import time


time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N


STOCK_ATLAS = b'textures\\pipboy3000\\xbox\\english\\PipBoyArm01.dds'
STOCK_NORMAL = b'textures\\pipboy3000\\xbox\\PipBoyArm01_n.dds'
STOCK_GLOW = b'textures\\pipboy3000\\PipBoyBtnGlow01.dds'


def make_key(root):
    models = root / 'meshes/FilthyCasual'
    models.mkdir(parents=True, exist_ok=True)


    root_node = N.NiNode()
    root_node.name = b'FCFilthyWristKey'
    root_node.flags = 14
    root_node.scale = 1
    root_node.rotation.set_identity()

    def add_shape(name, vertices, triangles, uv, texture, *, cap=False, glow=False):
        shape = N.NiTriShape()
        shape.name = name.encode()
        shape.flags = 15 if glow else 14
        shape.scale = .001 if glow else 1
        shape.rotation.set_identity()
        geometry = N.NiTriShapeData()
        shape.data = geometry
        geometry.num_vertices = len(vertices)
        geometry.has_vertices = True
        geometry.vertices.update_size()
        geometry.num_uv_sets = 1
        geometry.uv_sets.update_size()
        for vertex, point, texel, coord in zip(geometry.vertices, vertices, geometry.uv_sets[0], uv):
            vertex.x, vertex.y, vertex.z = point
            texel.u, texel.v = coord
        geometry.set_triangles(triangles)
        geometry.update_center_radius()
        geometry.has_normals = True
        geometry.normals.update_size()
        normals = [[0., 0., 0.] for _ in vertices]
        for a, b, c in triangles:
            x, y, z = (vertices[b][i] - vertices[a][i] for i in range(3))
            u, v, w = (vertices[c][i] - vertices[a][i] for i in range(3))
            cross = (y*w-z*v, z*u-x*w, x*v-y*u)
            for index in (a, b, c):
                for axis, value in enumerate(cross):
                    normals[index][axis] += value
        for normal, values in zip(geometry.normals, normals):
            length = sqrt(sum(value*value for value in values)) or 1.
            normal.x, normal.y, normal.z = (value/length for value in values)

        material = N.NiMaterialProperty()
        material.alpha = 1
        material.glossiness = 70 if texture == STOCK_ATLAS else 10
        emission = 1 if glow else .16 if cap else 0
        material.emissive_color.r = material.emissive_color.g = material.emissive_color.b = emission
        shape.add_property(material)

        if not glow:
            shader = N.BSShaderPPLightingProperty()
            shader.shader_type = 1
            shader.smooth = 1
            shader.shader_flags.sf_specular = 1 if texture == STOCK_ATLAS and not cap else 0
            textureset = N.BSShaderTextureSet()
            textureset.num_textures = 6
            textureset.textures.update_size()
            textureset.textures[0] = texture
            textureset.textures[1] = STOCK_NORMAL if texture == STOCK_ATLAS else b'textures\\FilthyCasual\\lamp-flat_n.dds'
            shader.texture_set = textureset
        else:
            alpha = N.NiAlphaProperty()
            alpha.flags = 4109
            shape.add_property(alpha)
            shader = N.BSShaderNoLightingProperty()
            shader.shader_type = 33
            shader.file_name = texture
            shader.falloff_start_opacity = 1
            shader.falloff_stop_opacity = 0
        shader.shader_flags.sf_remappable_textures = 1
        shader.shader_flags.sf_z_buffer_test = 1
        shader.shader_flags_2.sf_2_z_buffer_write = 1
        shape.add_property(shader)
        shape.update_tangent_space()
        root_node.add_child(shape)

    def round_key(name, rings, uv, *, cap=False):
        sides = 16
        vertices = [(radius*cos(tau*i/sides),radius*sin(tau*i/sides),height)
                    for radius,height in rings for i in range(sides)]
        top = (len(rings)-1)*sides
        faces = [(top,top+i,top+i+1) for i in range(1,sides-1)]
        for start in range(0,top,sides):
            for i in range(sides):
                a,b=start+i,start+(i+1)%sides
                faces += [(a,b,b+sides),(a,b+sides,a+sides)]
        add_shape(name,vertices,faces,[uv(*vertex) for vertex in vertices],STOCK_ATLAS,cap=cap)

    # The stock bezel is embossed in the case. Sample the atlas region around
    # that emboss here, including its metal normal map and weathering.
    round_key('Stock finish seat',[(.301,-.29),(.301,-.105),(.249,-.070),(.190,-.036)],
              lambda x,y,z: (.87452+x*.085-.005*y,.17217-y*.085-.005*x))
    round_key('Stock finish keycap',[(.199,-.035),(.165,.035)],
              lambda x,y,z: (.63869+x*(.155 if z<0 else .121),.49979-y*(.159 if z<0 else .124)),cap=True)

    quad = [(0,1,2),(0,2,3)]
    uv = [(0,1),(1,1),(1,0),(0,0)]
    add_shape('FCFilthyKeyLit',[(-.40,-.40,.066),(.40,-.40,.066),(.40,.40,.066),(-.40,.40,.066)],
              quad,uv,STOCK_GLOW,glow=True)
    data = N.Data(version=0x14020007, user_version=11, user_version_2=34)
    data.header.endian_type = 1
    data.header.export_info.creator = b'Filthy Casual TTR'
    data.roots = [root_node]
    with (models / 'filthy-wrist-key.nif').open('wb') as output:
        data.write(output)


if __name__ == '__main__':
    make_key(Path(__file__).resolve().parents[1] / 'build/wrist-light-assets')
