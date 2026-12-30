"""Read New Vegas's own models from the installed game, to measure them and to preview the table.

Nothing read here is ever put into the mod: the plugin only names these models. What is kept lies in art/, which git ignores.
"""
import io
import pickle
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / 'pool-vr')]
from equipment_assets import N, read_nif
from wastes.cinematic.crossing_assets import BSA

DATA = Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data')
ART = HERE / 'art'


@lru_cache(None)
def archives(kind):
    return [BSA(path) for path in sorted(DATA.glob(f'Fallout - {kind}*.bsa'))]


def read(kind, name):
    """One file of the game, or nothing when it has none of that name."""
    name = name.replace('\\', '/').lower()
    for archive in archives(kind):
        if name in archive.index:
            return archive.read(name)
    return None


def hidden(block):
    return bool(getattr(block, 'flags', 0) & 1)


def picture_of(block):
    """The colour texture a shape is drawn with, and whether it shines by itself."""
    for item in block.properties:
        if isinstance(item, N.BSShaderPPLightingProperty) and item.texture_set:
            return bytes(item.texture_set.textures[0]).decode('cp1252'), False
        if isinstance(item, N.BSShaderNoLightingProperty):
            return bytes(item.file_name).decode('cp1252'), True
    return '', False


@lru_cache(None)
def shapes(model):
    """Every visible shape of a model: points, triangles, places on the texture, colours, texture, shining."""
    kept = ART / 'models' / (model.replace('\\', '_').lower() + '.pkl')
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    raw = read('Meshes', 'meshes/' + model)
    if raw is None:
        raise FileNotFoundError(model)
    data = read_nif(raw)
    found = []
    for block in data.get_global_iterator():
        if not isinstance(block, N.NiTriBasedGeom) or not block.data or hidden(block):
            continue
        triangles = np.array(list(block.data.get_triangles()), 'i4')
        if not len(triangles):
            continue
        points = np.array([(p.x, p.y, p.z, 1) for p in block.data.vertices])
        place = np.array(block.get_transform(relative_to=data.roots[0]).as_list())
        spots = np.array([(q.u, q.v) for q in block.data.uv_sets[0]]) if len(block.data.uv_sets) else np.zeros((len(points), 2))
        tints = np.array([(c.r, c.g, c.b, c.a) for c in block.data.vertex_colors]) if block.data.has_vertex_colors else None
        found.append(((points @ place)[:, :3], triangles, spots, tints, *picture_of(block)))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps(found))
    return found


def bounds(model):
    points = np.concatenate([shape[0] for shape in shapes(model)])
    return points.min(0), points.max(0)


def picture(name):
    """A texture of the game as a file Blender can read, or nothing."""
    from PIL import Image
    if not name:
        return None
    name = name.replace('\\', '/').lower()
    kept = ART / 'textures' / (name.replace('/', '_') + '.png')
    if not kept.exists():
        raw = read('Textures', name)
        if raw is None:
            return None
        image = Image.open(io.BytesIO(raw)).convert('RGBA')
        image.thumbnail((512, 512))
        kept.parent.mkdir(parents=True, exist_ok=True)
        image.save(kept)
    return kept
