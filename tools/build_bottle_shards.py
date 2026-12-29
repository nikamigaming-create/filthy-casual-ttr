"""Cut the four empty bottles into glass shards, one model for each bottle.

    python -B tools/build_bottle_shards.py

The shapes are drawn here from a bottle's outline. The colours and labels are the game's own textures, named by path
and never copied. Every shard is one node: its local Z is its thin side, so bottle_shards.hpp can lay it flat.
"""
import math
import random
import time
from pathlib import Path

import numpy as np

time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'build/bottle-shards/meshes/FilthyCasual/Glass'
THICK = .32                                          # of the glass, in game units: 70 to a metre
AROUND = 28                                          # steps round the neck and the base
WALLS, SLIVERS = 13, 12                              # pieces of the body, and crumbs
FULL = 2*math.pi
JUNK, LIQUOR = r'textures\clutter\junk', r'textures\clutter\liquorbottles'
SHINY, DULL = r'textures\effects\ShinyBright_e.dds', r'textures\effects\ShinyDull_e.dds'

# An outline is (height, half width, half depth, texture v). ``cut`` is where the base ends and the neck begins.
BOTTLES = {
    'NukaCola': dict(
        outline=[(-11.1, 3.96, 3.96, .62), (-9.1, 4.38, 4.38, .56), (-5.5, 3.45, 3.45, .47), (-2.3, 3.72, 3.72, .40),
                 (1.3, 4.31, 4.31, .31), (7, 3.85, 3.85, .18), (11.1, 2.22, 2.22, .07), (14.5, 1.81, 1.81, .01), (16.9, 1.9, 1.9, .005)],
        cut=(-7.5, 9.5), u=(.01, .71), mirror=False, clear=False,
        textures=[JUNK+r'\SodaBottle01.dds', JUNK+r'\SodaBottle01_n.dds', SHINY, JUNK+r'\SodaBottle01_m.dds']),
    'Sunset': dict(
        outline=[(0, 3.3, 3.2, .98), (1.3, 3.89, 3.7, .94), (4.5, 3.59, 3.41, .84), (13.1, 3.8, 3.61, .54), (17.6, 3.85, 3.65, .39),
                 (20.1, 2.21, 2.1, .30), (22.7, 2.11, 2.01, .21), (24.5, 1.5, 1.4, .15), (28.7, 1.7, 1.6, .02)],
        cut=(3.6, 19), u=(.02, .78), mirror=False, clear=False,
        textures=[JUNK+r'\SSBottle_D.dds', JUNK+r'\SSBottle_N.dds', SHINY, JUNK+r'\SSBottle_M.dds']),
    'Whiskey': dict(
        outline=[(0, 4, 1.4, .92), (.8, 4.44, 1.69, .90), (10.8, 4.44, 1.69, .49), (12.4, 2.4, 1.6, .42), (13.3, 1.43, 1.24, .38),
                 (15.5, 1.34, 1.17, .30), (17.6, 1.25, 1.09, .28), (19, 1.13, .99, .25)],
        cut=(2.4, 11.4), u=(.02, .35), mirror=True, clear=True, label=(2.6, 10),
        textures=[LIQUOR+r'\WhiskeyBottle01.dds', LIQUOR+r'\WhiskeyBottle01_n.dds', DULL]),
    'Scotch': dict(
        outline=[(0, 2.52, 2.52, .985), (.8, 3.02, 3.02, .97), (12.5, 3.02, 3.02, .63), (13.3, 2.52, 2.52, .61), (13.9, 1.52, 1.52, .58),
                 (19.5, 1.28, 1.28, .41), (21.6, 1.15, 1.15, .40), (23, 1.1, 1.1, .39)],
        cut=(2.4, 12.6), u=(.02, .29), mirror=True, clear=True, label=(2.6, 10),
        textures=[LIQUOR+r'\WhiskeyBottle02.dds', LIQUOR+r'\WhiskeyBottle01_n.dds', DULL]),
}
LABEL_U, LABEL_V = (.375, .67), (.64, .30)           # the paper on the front of both liquor bottles
FRONT = (1.25*math.pi, 1.75*math.pi)                 # the bottles face -Y


class Surface:
    """A bottle's skin: from an angle and a height to a point, a normal and a place in the texture."""
    def __init__(self, bottle):
        self.table = np.array(bottle['outline'], float)
        self.u, self.mirror = bottle['u'], bottle['mirror']

    def at(self, angle, height, inward=0.):
        z, rx, ry, _ = self.table.T
        a, b = np.interp(height, z, rx)-inward, np.interp(height, z, ry)-inward
        return np.array([a*math.cos(angle), b*math.sin(angle), height])

    def uv(self, angle, height):
        t = angle/FULL % 1 if angle not in (0, FULL) else angle/FULL
        if self.mirror:
            t = 1-abs(1-2*t)
        return self.u[0]+(self.u[1]-self.u[0])*t, float(np.interp(height, self.table[:, 0], self.table[:, 3]))


class Mesh:
    def __init__(self):
        self.points, self.uvs, self.triangles = [], [], []

    def sheet(self, corners, triangles, flip=False):
        """Corners that share their normals. ``corners`` is a list of (point, uv)."""
        base = len(self.points)
        self.points += [p for p, _ in corners]
        self.uvs += [uv for _, uv in corners]
        self.triangles += [(base+a, base+c, base+b) if flip else (base+a, base+b, base+c) for a, b, c in triangles]

    def arrays(self):
        points, triangles = np.array(self.points), np.array(self.triangles)
        normals = np.zeros_like(points)
        face = np.cross(points[triangles[:, 1]]-points[triangles[:, 0]], points[triangles[:, 2]]-points[triangles[:, 0]])
        for corner in range(3):
            np.add.at(normals, triangles[:, corner], face)
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        return points, normals, np.array(self.uvs), triangles


def clip(polygon, point, normal):
    """The part of a convex polygon on the far side of a line from its normal."""
    out = []
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        da, db = np.dot(a-point, normal), np.dot(b-point, normal)
        if da <= 0:
            out.append(a)
        if da*db < 0:
            out.append(a+(b-a)*da/(da-db))
    return out


def cells(rng, width, low, high, count):
    """Splits the unrolled body into sharp convex pieces of uneven size."""
    seeds = []
    while len(seeds) < count:
        seed = np.array([rng.uniform(0, width), rng.uniform(low, high)])
        if all(np.linalg.norm(seed-s) > .55*math.sqrt(width*(high-low)/count) for s in seeds):
            seeds.append(seed)
    box = [np.array(p) for p in ((0, low), (width, low), (width, high), (0, high))]
    for seed in seeds:
        cell = box
        for other in seeds:
            if other is not seed:
                cell = clip(cell, (seed+other)/2, other-seed)
        yield cell


def split(polygon, rounds=2):
    """Triangles small enough to follow the curve of the glass, and the outline they leave."""
    points = [sum(polygon)/len(polygon), *polygon]
    triangles = [(0, i+1, (i+1) % len(polygon)+1) for i in range(len(polygon))]
    for _ in range(rounds):
        middle, finer = {}, []

        def half(a, b):
            key = min(a, b), max(a, b)
            if key not in middle:
                middle[key] = len(points)
                points.append((points[a]+points[b])/2)
            return middle[key]
        for a, b, c in triangles:
            d, e, f = half(a, b), half(b, c), half(c, a)
            finer += [(a, d, f), (d, b, e), (f, e, c), (d, e, f)]
        triangles = finer
    edges = {(a, b) for t in triangles for a, b in zip(t, t[1:]+t[:1])}
    return points, triangles, [(a, b) for a, b in edges if (b, a) not in edges]


def shell(mesh, surface, points, triangles, rim):
    """Glass with two faces and a broken edge. ``points`` are (angle, height)."""
    outer = [(surface.at(*p), surface.uv(*p)) for p in points]
    inner = [(surface.at(*p, THICK), surface.uv(*p)) for p in points]
    mesh.sheet(outer, triangles)
    mesh.sheet(inner, triangles, flip=True)
    for a, b in rim:
        mesh.sheet([outer[a], outer[b], inner[b], inner[a]], [(0, 2, 1), (0, 3, 2)])


def wall(surface, polygon, radius):
    mesh = Mesh()
    points, triangles, rim = split([np.array([p[0]/radius, p[1]]) for p in polygon])
    shell(mesh, surface, points, triangles, rim)
    return mesh


def paper(surface, polygon, radius, heights):
    """The bit of label that stays on a piece, or nothing."""
    for point, normal in (((FRONT[0]*radius, 0), (-1, 0)), ((FRONT[1]*radius, 0), (1, 0)), ((0, heights[0]), (0, -1)), ((0, heights[1]), (0, 1))):
        polygon = clip(polygon, np.array(point), np.array(normal))
        if len(polygon) < 3:
            return None
    mesh = Mesh()
    points, triangles, _ = split([np.array([p[0]/radius, p[1]]) for p in polygon], 1)
    corners = []
    for angle, height in points:
        across, up = (angle-FRONT[0])/(FRONT[1]-FRONT[0]), (height-heights[0])/(heights[1]-heights[0])
        corners.append((surface.at(angle, height, -.06), (LABEL_U[0]+(LABEL_U[1]-LABEL_U[0])*across, LABEL_V[0]+(LABEL_V[1]-LABEL_V[0])*up)))
    mesh.sheet(corners, triangles)
    return mesh


def band(rng, surface, low, high, jagged, levels, closed):
    """The neck or the base: a whole ring with one torn edge, and a floor when ``closed``."""
    tear = [rng.uniform(-1, 1)*(high-low)*(.42 if i % 2 else .12) for i in range(AROUND)]
    points = []
    for level in range(levels+1):
        for i in range(AROUND+1):
            bottom = low+(tear[i % AROUND] if jagged == 'low' else 0)
            top = high+(tear[i % AROUND] if jagged == 'high' else 0)
            points.append((FULL*i/AROUND, bottom+(top-bottom)*level/levels))
    row = AROUND+1
    triangles, rim = [], []
    for level in range(levels):
        for i in range(AROUND):
            a = level*row+i
            triangles += [(a, a+1, a+row+1), (a, a+row+1, a+row)]
    last = levels*row
    rim += [(i, i+1) for i in range(AROUND)]+[(last+i+1, last+i) for i in range(AROUND)]
    mesh = Mesh()
    shell(mesh, surface, points, triangles, rim)
    if closed:
        for lift, inward, flip in ((0, 0, True), (THICK, THICK, False)):
            ring = [(surface.at(FULL*i/AROUND, low+lift, inward), surface.uv(FULL*i/AROUND, low+lift)) for i in range(AROUND)]
            middle = (np.array([0, 0, low+lift+.25]), surface.uv(1., low+lift))
            mesh.sheet([middle, *ring], [(0, i+1, (i+1) % AROUND+1) for i in range(AROUND)], flip)
    return mesh


def sliver(rng, surface, width, radius, low, high):
    middle = np.array([rng.uniform(.8, width-.8), rng.uniform(low, high)])
    size, start = rng.uniform(.35, 1.05), rng.uniform(0, FULL)
    corners = [middle+size*rng.uniform(.45, 1.2)*np.array([math.cos(start+k*FULL/3), math.sin(start+k*FULL/3)]) for k in range(3)]
    return wall(surface, corners, radius)


def frame(thin):
    """A turn whose third column is ``thin``."""
    z = np.array(thin, float)/np.linalg.norm(thin)
    x = np.cross([0, 0, 1] if abs(z[2]) < .9 else [1, 0, 0], z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def pieces(name, bottle):
    """Each piece as (meshes, thin side). The first mesh is glass and the second, if any, is paper."""
    rng = random.Random(name)
    surface = Surface(bottle)
    low, high = bottle['cut']
    bottom, top = bottle['outline'][0][0], bottle['outline'][-1][0]
    radius = float(np.mean([(rx+ry)/2 for z, rx, ry, _ in bottle['outline'] if low <= z <= high]))
    width = FULL*radius
    yield [band(rng, surface, high, top, 'low', 5, False)], (1, 0, 0)
    yield [band(rng, surface, bottom, low, 'high', 3, True)], (0, 0, 1)
    for cell in cells(rng, width, low, high, WALLS):
        angle = sum(cell)[0]/len(cell)/radius
        label = paper(surface, cell, radius, bottle['label']) if 'label' in bottle else None
        middle = surface.at(angle, (low+high)/2)
        yield [m for m in (wall(surface, cell, radius), label) if m], (middle[0], middle[1], 0)
    for _ in range(SLIVERS):
        mesh = sliver(rng, surface, width, radius, low, high)
        centre = np.mean(mesh.points, axis=0)
        yield [mesh], (centre[0], centre[1], 0)


def geometry(mesh, turn, centre, bottle, paper):
    points, normals, uvs, triangles = mesh.arrays()
    points, normals = (points-centre)@turn, normals@turn
    shape = N.NiTriShape()
    shape.name = b'Label' if paper else b'Glass'
    shape.flags, shape.scale = 14, 1
    shape.rotation.set_identity()
    data = shape.data = N.NiTriShapeData()
    data.num_vertices = len(points)
    data.has_vertices = data.has_normals = True
    data.vertices.update_size()
    data.normals.update_size()
    data.num_uv_sets = 1
    data.uv_sets.update_size()
    for i, (p, n, uv) in enumerate(zip(points, normals, uvs)):
        data.vertices[i].x, data.vertices[i].y, data.vertices[i].z = map(float, p)
        data.normals[i].x, data.normals[i].y, data.normals[i].z = map(float, n)
        data.uv_sets[0][i].u, data.uv_sets[0][i].v = map(float, uv)
    data.set_triangles([tuple(map(int, t)) for t in triangles])
    data.update_center_radius()
    shape.update_tangent_space()
    material = N.NiMaterialProperty()
    material.alpha, material.glossiness = 1, 10 if paper else 50
    for channel in 'rgb':
        setattr(material.specular_color, channel, 0 if paper else .8)
    shader = N.BSShaderPPLightingProperty()
    shader.shader_type = 1
    flags = shader.shader_flags
    flags.sf_specular = flags.sf_remappable_textures = flags.sf_z_buffer_test = 1
    shader.shader_flags_2.sf_2_z_buffer_write = 1
    flags.sf_environment_mapping = 0 if paper else 1
    shader.environment_map_scale = 1
    shader.texture_set = N.BSShaderTextureSet()
    shader.texture_set.num_textures = 6
    shader.texture_set.textures.update_size()
    normal_map = bottle['textures'][1]
    slots = {0: bottle['textures'][0], 1: normal_map}
    if not paper:
        slots[4] = bottle['textures'][2]
        if len(bottle['textures']) > 3:
            slots[5] = bottle['textures'][3]
    for slot, path in slots.items():
        shader.texture_set.textures[slot] = path.encode()
    shape.add_property(material)
    shape.add_property(shader)
    if bottle['clear']:
        flags.sf_alpha_texture = 1
        alpha = N.NiAlphaProperty()
        alpha.flags, alpha.threshold = (4844, 127) if paper else (4333, 0)   # paper is cut out, glass is seen through
        shape.add_property(alpha)
    return shape


def model(name, bottle):
    data = N.Data(version=0x14020007, user_version=11, user_version_2=34)
    data.header.endian_type = 1
    root = N.BSFadeNode()
    root.name = f'FCShards{name}'.encode()
    root.flags, root.scale = 14, 1
    root.rotation.set_identity()
    data.roots = [root]
    corners = count = 0
    for meshes, thin in pieces(name, bottle):
        turn, centre = frame(thin), np.mean(meshes[0].points, axis=0)
        node = N.NiNode()
        node.name = f'FCShard{count:02}'.encode()
        node.flags, node.scale = 14, 1
        for row in range(3):
            for column in range(3):
                # The file keeps a turn by columns.
                setattr(node.rotation, f'm_{column+1}{row+1}', float(turn[row, column]))
        node.translation.x, node.translation.y, node.translation.z = map(float, centre)
        for i, mesh in enumerate(meshes):
            node.add_child(geometry(mesh, turn, centre, bottle, i == 1))
            corners += len(mesh.points)
        root.add_child(node)
        count += 1
    OUT.mkdir(parents=True, exist_ok=True)
    file = OUT/f'Shards-{name}.nif'
    with file.open('wb') as f:
        data.write(f)
    print(file.name, count, 'pieces', corners, 'corners', file.stat().st_size >> 10, 'KB')


if __name__ == '__main__':
    for name, bottle in BOTTLES.items():
        model(name, bottle)
