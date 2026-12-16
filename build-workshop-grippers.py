"""Author the ED-E service jaws. The NIF references installed Fallout textures."""

from pathlib import Path
import argparse
import time

import numpy as np
from PIL import Image

time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N


def node(name):
    obj = N.NiNode()
    obj.name = name.encode()
    obj.flags = 14
    obj.scale = 1
    obj.rotation.set_identity()
    return obj


def part(name, lo, hi, rubber=False):
    vertices, normal, uv, faces = [], [], [], []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (-1, 1):
            face = []
            for p, q in ((0, 0), (1, 0), (1, 1), (0, 1)):
                point = list(lo)
                point[axis] = (hi if side > 0 else lo)[axis]
                point[u] = (hi if p else lo)[u]
                point[v] = (hi if q else lo)[v]
                face.append(point)
            if side < 0:
                face.reverse()
            start = len(vertices)
            vertices.extend(face)
            normal.extend([np.eye(3)[axis] * side] * 4)
            lo_u, lo_v = (.25, .45) if rubber else (.65, .55)
            uv.extend([(lo_u, lo_v), (lo_u+.10, lo_v), (lo_u+.10, lo_v+.09), (lo_u, lo_v+.09)])
            faces.extend([(start, start+1, start+2), (start, start+2, start+3)])

    obj = N.NiTriShape()
    obj.name = name.encode()
    obj.flags = 14
    obj.scale = 1
    obj.rotation.set_identity()
    data = N.NiTriShapeData()
    obj.data = data
    data.num_vertices = len(vertices)
    data.has_vertices = data.has_normals = True
    data.vertices.update_size()
    data.normals.update_size()
    data.num_uv_sets = 1
    data.uv_sets.update_size()
    for dest, coords in zip(data.vertices, vertices):
        dest.x, dest.y, dest.z = map(float, coords)
    for dest, coords in zip(data.normals, normal):
        dest.x, dest.y, dest.z = map(float, coords)
    for dest, coords in zip(data.uv_sets[0], uv):
        dest.u, dest.v = coords
    data.set_triangles(faces)
    data.update_center_radius()

    mat = N.NiMaterialProperty()
    mat.alpha = 1
    shader = N.BSShaderPPLightingProperty()
    shader.shader_type = 1
    shader.smooth = 1
    shader.shader_flags.sf_z_buffer_test = 1
    shader.shader_flags_2.sf_2_z_buffer_write = 1
    textures = N.BSShaderTextureSet()
    textures.num_textures = 6
    textures.textures.update_size()
    textures.textures[0] = b'textures\\creatures\\nvede\\NVEdeA.dds'
    textures.textures[1] = b'textures\\creatures\\nvede\\NVEdeA_N.dds'
    shader.texture_set = textures
    obj.add_property(mat)
    obj.add_property(shader)
    return obj


def build(path):
    root = node('FCServiceGrippers')
    for name in ('L', 'R'):
        for segment, width, height in (('Upper', 1.85, 1.65), ('Lower', 1.35, 1.25)):
            link = node(name+segment)
            # +Y follows the two published joint endpoints.
            link.add_child(part('Link', (-width, 0, -height), (width, 13, height)))
            root.add_child(link)
        palm = node(name+'Palm')
        palm.add_child(part('Clamp housing', (-2.9,-2.1,-1.95), (2.9,2.15,1.95)))
        for i in (-1, 1):
            jaw = node(name+('JawA' if i < 0 else 'JawB'))
            jaw.add_child(part('Jaw', (-.76,0,-.92), (.76,3.1,.92)))
            tip_lo, tip_hi = (-1.7, .58) if i > 0 else (-.58, 1.7)
            jaw.add_child(part('Grip pad', (tip_lo,2.8,-.96), (tip_hi,3.65,.96), rubber=True))
            palm.add_child(jaw)
        root.add_child(palm)
    data = N.Data(version=0x14020007, user_version=11, user_version_2=34)
    data.header.endian_type = 1
    data.roots = [root]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as stream:
        data.write(stream)
    with path.open('rb') as stream:
        check = N.Data()
        check.read(stream)
    assert len(check.roots[0].children) == 6

    # Curved glass in front of the ordinary lit 3D weapon miniature.
    axis = (np.indices((96,96)) - 47.5) / 46.0
    radius = np.hypot(*axis)
    rim = np.exp(-((radius-.90)/.065)**2)
    glare = np.exp(-((axis[0]+.61)**2/.011+(axis[1]+.48)**2/.033))
    opacity = np.where(radius < 1, 13*(1-radius)+166*rim+155*glare, 0)
    pixels = np.empty((96,96,4),dtype=np.uint8)
    pixels[:,:,:3] = (213,177,248)
    pixels[:,:,3] = opacity.astype(np.uint8)
    texture = path.parents[2] / 'Textures' / 'FilthyCasual' / 'HolsterPreviewOrb.dds'
    texture.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(pixels,'RGBA').save(texture)
    halo = node('FCHolsterPreviewOrb')
    plane = N.NiTriShape()
    plane.name = b'Preview glass'
    plane.flags = 14
    plane.scale = 1
    plane.rotation.set_identity()
    verts = N.NiTriShapeData()
    plane.data = verts
    ring_count, segments = 5, 32
    verts.num_vertices = 1 + ring_count*segments
    verts.has_vertices = verts.has_normals = True
    verts.vertices.update_size()
    verts.normals.update_size()
    verts.num_uv_sets = 1
    verts.uv_sets.update_size()
    angles = np.linspace(0,2*np.pi,segments,endpoint=False)
    coords = [(0.,0.)]+[(ring/ring_count*np.cos(t),ring/ring_count*np.sin(t))
                        for ring in range(1,ring_count+1) for t in angles]
    for index, (x,z) in enumerate(coords):
        bulge = np.sqrt(max(0.,1.-x*x-z*z))
        vert = verts.vertices[index]
        vert.x, vert.y, vert.z = float(x*5),float(-5*bulge),float(z*5)
        normal = verts.normals[index]
        normal.x,normal.y,normal.z = float(x),float(-bulge),float(z)
        verts.uv_sets[0][index].u, verts.uv_sets[0][index].v = float((x+1)*.5),float((1-z)*.5)
    triangles = [(0,1+j,1+(j+1)%segments) for j in range(segments)]
    for ring in range(1,ring_count):
        prev, this = 1+(ring-1)*segments, 1+ring*segments
        for j in range(segments):
            k = (j+1)%segments
            triangles.extend([(prev+j,this+j,this+k),(prev+j,this+k,prev+k)])
    verts.set_triangles(triangles)
    verts.update_center_radius()
    unlit = N.BSShaderNoLightingProperty()
    unlit.shader_type = 33
    unlit.shader_flags.sf_z_buffer_test = 1
    unlit.shader_flags_2.sf_2_no_fade = 1
    unlit.file_name = b'textures\\FilthyCasual\\HolsterPreviewOrb.dds'
    unlit.falloff_start_opacity = unlit.falloff_stop_opacity = 1
    alpha = N.NiAlphaProperty()
    alpha.flags = 237
    plane.add_property(unlit)
    plane.add_property(alpha)
    halo.add_child(plane)
    data.roots = [halo]
    with path.with_name('HolsterPreviewOrb.nif').open('wb') as stream:
        data.write(stream)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('output', type=Path)
    build(ap.parse_args().output)
