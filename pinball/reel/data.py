"""Gathers what the film of the table needs: our models, New Vegas's own miniatures and people, and the saloon it stands in.

python reel/data.py          writes art/reel/scene.pkl and the textures beside it

All of it stays in art/, which git ignores: the game's things are read from the installed game each time.
"""
import mmap
import pickle
import re
import struct
import sys
from math import cos, radians, sin
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import game_models
import machine as M
import paint
from funhouse import layout as L
from funhouse.models import MACHINE as FUNHOUSE
from equipment_assets import N, read_nif
from wastes.plugin_records import body, fields, records

OUT = HERE / 'art/reel'
SALOON, TABLE = 'GSProspectorSaloonInterior', np.array((52., -17., 3456.))
UNSEEN = re.compile(r'marker|lightray|glowbillboard|fxglow|sound|powd|collision|mist|dust', re.I)
kept = {}


def texture(name):
    """One of the game's pictures, copied beside the scene as it is."""
    name = name.replace('\\', '/').lower()
    if name not in kept:
        raw = game_models.read('Textures', name) if name else None
        kept[name] = None
        if raw:
            kept[name] = name.replace('/', '_')
            (OUT / 'textures' / kept[name]).write_bytes(raw)
    return kept[name]


def cloth_of(block):
    """How the game draws a shape: colour, bumps, shining, holes."""
    look = dict(picture=None, bumps=None, bright=False, clear='', glow=None)
    for item in block.properties:
        if isinstance(item, N.BSShaderPPLightingProperty) and item.texture_set:
            names = [bytes(t).decode('cp1252') for t in item.texture_set.textures]
            look.update(picture=texture(names[0]), bumps=texture(names[1]), glow=texture(names[2]))
        elif isinstance(item, N.BSShaderNoLightingProperty):
            look.update(picture=texture(bytes(item.file_name).decode('cp1252')), bright=True)
        elif isinstance(item, N.NiAlphaProperty):
            look['clear'] = 'blend' if item.flags & 1 else 'cut' if item.flags & 512 else ''
    return look


def bone(name):
    """The bones of figure.hpp for the game's names."""
    if not name.startswith('Bip01 '):
        return 0
    name = name[6:]
    if name in ('Spine', 'Spine1'):
        return 1 + (name == 'Spine1')
    if name in ('Head', 'Neck1'):
        return 4
    if name.startswith(('Spine2', 'Neck')) or 'Clavicle' in name or 'Pauldron' in name:
        return 3
    for words, number in ((('UpArm', 'UpperArm'), 5), (('Fore',), 7), (('Hand', 'Finger', 'Thumb'), 9), (('Thigh',), 11), (('Calf',), 13), (('Foot', 'Toe'), 15)):
        if any(word in name for word in words):
            return number + (name[0] == 'R')
    return 0


def solid(block, root, skinned=False):
    """A shape as numbers: points, normals, places on the picture, colours, triangles, look and, for people, the weight of each bone."""
    data = block.data
    points = np.array([(p.x, p.y, p.z, 1) for p in data.vertices])
    triangles = np.array(list(data.get_triangles()), 'i4')
    if not len(triangles):
        return None
    spots = np.array([(q.u, q.v) for q in data.uv_sets[0]]) if len(data.uv_sets) else np.zeros((len(points), 2))
    tints = np.array([(c.r, c.g, c.b, c.a) for c in data.vertex_colors]) if data.has_vertex_colors else None
    weights = None
    if block.skin_instance:
        weights, sums = np.zeros((len(points), 17)), np.zeros((len(points), 3))
        for k, part in enumerate(block.skin_instance.data.bone_list):
            node = block.skin_instance.bones[k]
            place = np.array(part.get_transform().as_list()) @ np.array(node.get_transform(relative_to=root).as_list())
            there, which = (points @ place)[:, :3], bone(node.name.decode('cp1252'))
            for pair in part.vertex_weights:
                weights[pair.index, which] += pair.weight
                sums[pair.index] += there[pair.index] * pair.weight
        total = np.maximum(weights.sum(1, keepdims=True), 1e-6)
        points, weights = sums / total, weights / total
    else:
        points = (points @ np.array(block.get_transform(relative_to=root).as_list()))[:, :3]
    return dict(v=points.astype('f4'), t=triangles, uv=spots.astype('f4'), c=None if tints is None else tints.astype('f4'), look=cloth_of(block), w=weights)


def wounded(block):
    name = block.name.decode('cp1252').lower()
    return any(word in name for word in ('meat', 'gorecap', 'limbcap', 'bodycap'))


read = {}


def model(path):
    path = path.replace('/', '\\').lower()
    if path not in read:
        raw = game_models.read('Meshes', 'meshes/' + path)
        found = []
        if raw:
            data = read_nif(raw)
            shapes = [b for b in data.get_global_iterator() if isinstance(b, N.NiTriBasedGeom) and b.data and not game_models.hidden(b) and not wounded(b)]
            found = [s for s in (solid(b, data.roots[0]) for b in shapes) if s]
        read[path] = found
    return path if read[path] else None


def own(part):
    """Our own model as a tree of the same names that the plugin moves."""
    shapes = [dict(v=s.v.astype('f4'), n=s.n.astype('f4'), uv=s.uv.astype('f4'), c=s.c.astype('f4'), t=s.t, look=vars(s.look)) for s in M.merged(part.shapes)]
    return dict(name=part.name, at=part.at, lean=radians(part.lean), hidden=part.hidden, shapes=shapes, parts=[own(p) for p in part.parts])


def saloon():
    """Everything that stands in the Prospector Saloon, and its lights, in metres around the table."""
    forms = {r[1]: r for r in pickle.loads((HERE / 'art/forms.pkl').read_bytes())}
    file = open(game_models.DATA / 'FalloutNV.esm', 'rb')
    data = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)
    lamps = {}
    for tag, number, flags, at, size, _ in records(data, tops=(b'LIGH',)):
        if tag == b'LIGH':
            lamps[number] = dict(fields(body(data, flags, at, size)))[b'DATA']
    things, lights = [], []
    for _, base, (x, y, z, rx, ry, rz), scale, flags, tag in pickle.loads((HERE / f'art/{SALOON}.pkl').read_bytes())[1]:
        form = forms.get(base)
        at = (np.array((x, y, z)) - TABLE) / L.UNITS
        if base in lamps:
            _, reach, red, green, blue = struct.unpack_from('<iI3B', lamps[base])
            lights.append(dict(at=at, reach=reach / L.UNITS, colour=(red / 255, green / 255, blue / 255)))
        if not form or not form[3] or tag != b'REFR' or UNSEEN.search(form[2] + form[3]) or flags & 0x820:
            continue
        path = model(form[3])
        if path:
            things.append(dict(model=path, name=form[2], at=at, turn=(-rx, -ry, -rz), scale=scale / L.UNITS))
    return things, lights


def people():
    """The wardrobe of funhouse/people.hpp: suit, head, hands, hat and gun for every part in the stories."""
    text = (HERE / 'funhouse/people.hpp').read_text(encoding='utf-8')
    words = {a: b.replace('\\\\', '\\') for a, b in re.findall(r'\*(\w+) = "([^"]+)"', text)}
    everybody = []
    for row in re.findall(r'^        \{(".*)\},\s*// (\w+)', text, re.M):
        cells = [c.strip() for c in row[0].split(',')]
        paths = [c.strip('"').replace('\\\\', '\\') if c.startswith('"') else words.get(c) for c in cells[:4]]
        woman, robot = 'true' in cells[4:5], 'true' in cells[5:6]
        size = float(cells[6].rstrip('f')) if len(cells) > 6 else 1.
        hands = [f'characters\\_male\\{"female" * woman}{side}hand.nif' for side in ('left', 'right')] if paths[1] else []
        everybody.append(dict(name=row[1], robot=robot, size=size, body=[model(p) for p in (paths[0], paths[1], *hands) if p], hat=model(paths[2]) if paths[2] else None, gun=model(paths[3]) if paths[3] else None))
    return everybody


def main():
    (OUT / 'textures').mkdir(parents=True, exist_ok=True)
    for name, (picture, clear) in {**paint.shared(), **FUNHOUSE.pictures.everything()}.items():
        picture.save(OUT / 'textures' / f'own_{name}.png')
    miniatures = [dict(model=model(m.model), at=m.place, turn=radians(m.turn), scale=m.scale / L.UNITS, mover=m.mover) for m in L.MINIATURES]
    things, lights = saloon()
    scene = dict(table=[own(p) for p in FUNHOUSE.parts()], miniatures=miniatures, saloon=things, lights=lights, people=people(), models=read,
                 letters=paint.LETTERS, slope=radians(L.SLOPE), size=(L.WIDTH, L.LENGTH), field=(-L.WIDTH / 2, 0, M.FIELD_HIGH), head=(M.HEAD_FRONT, M.HEAD_LOW, M.HEAD_HIGH, M.OUT),
                 shooter=L.SHOOTER, pivots=(L.FLIPPER_PIVOT, L.mirror(L.FLIPPER_PIVOT)))
    (OUT / 'scene.pkl').write_bytes(pickle.dumps(scene))
    print(len(things), 'things in the saloon,', len(lights), 'lights,', len(scene['people']), 'people,', sum(1 for r in read.values() if not r), 'models not found:', [k for k, r in read.items() if not r][:8])


if __name__ == '__main__':
    main()
