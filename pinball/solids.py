"""Solids, what they look like, and how they become a model that the game reads.

Everything is built in metres and written in game units.
"""
import struct
from dataclasses import dataclass, field, replace
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import cv2
import numpy as np

import kit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wastes.classic import nif

P, U = struct.pack, kit.UNITS
FOLDER = 'FilthyCasual\\Pinball'
CHROME = 'textures\\effects\\chrome_e.dds'         # New Vegas's own reflections, by name
WHITE, STEEL, BRASS, RED, INK = (1, 1, 1), (.80, .82, .86), (.86, .64, .28), (.80, .10, .07), (.05, .04, .06)
CREAM, WOOD, RUBBER, TEAL = (.95, .88, .74), (.42, .23, .11), (.10, .09, .10), (.10, .42, .44)

# ------------------------------------------------------------------ how a surface looks


@dataclass(frozen=True)
class Look:
    """``glow`` shines by itself by that much; ``chrome`` mirrors the room; ``bright`` is a lamp; ``clear`` is see-through."""
    picture: str = 'white'
    bumps: str = 'flat_n'
    shine: float = .2
    gloss: float = 20.
    glow: float = 0.
    chrome: float = 0.
    bright: bool = False
    clear: bool = False


PAINT = Look(shine=.35, gloss=40, glow=.30)
METAL = Look('steel', shine=.9, gloss=60, chrome=.55)
BALL = Look(shine=1., gloss=90, chrome=1.0)
FIELD = Look('field', shine=.25, gloss=50, glow=.50)
THINGS = Look('things', shine=.2, gloss=30, glow=.42)
GROUND = Look('things', shine=.05, gloss=10, glow=.28)
SIDE = Look('side', shine=.18, gloss=30, glow=.10)
GLASS = Look('backglass', shine=.3, gloss=60, glow=.95)
LAMP = Look('lamps', bright=True, clear=True)
LETTER, SCREEN = Look('letters', bright=True), Look('screen', bright=True)


@dataclass
class Shape:
    """Triangles with one look, in metres."""
    look: Look
    v: np.ndarray
    n: np.ndarray
    uv: np.ndarray
    c: np.ndarray
    t: np.ndarray


@dataclass
class Part:
    """A named piece of the model with its own place, that may move or vanish."""
    name: str
    at: tuple = (0, 0, 0)
    lean: float = 0.0                 # degrees around x
    shapes: list = field(default_factory=list)
    parts: list = field(default_factory=list)
    hidden: bool = False
    keeps: bool = False               # an empty place for something the plugin hangs there
    turned: np.ndarray = None         # a whole turn, instead of the lean
    size: float = 1.0                 # how many times as large as it was built

    @property
    def turn(self):
        if self.turned is not None:
            return self.turned
        a = radians(self.lean)
        return np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])


def shape(look, v, n, uv, colour, t):
    v = np.asarray(v, 'f8').reshape(-1, 3)
    c = np.broadcast_to(np.asarray(colour, 'f8'), (len(v), 3))
    return Shape(look, v, nif.unit(np.asarray(n, 'f8').reshape(-1, 3)), np.asarray(uv, 'f8').reshape(-1, 2), np.array(c), np.asarray(t, 'i8').reshape(-1, 3))


def faced(s):
    """Turns every triangle so that it is seen from the side its normals point to."""
    a, b, c = (s.v[s.t[:, k]] for k in range(3))
    wrong = (np.cross(b - a, c - a) * s.n[s.t].sum(1)).sum(1) < 0
    s.t[wrong] = s.t[wrong][:, ::-1]
    return s


def merged(shapes):
    """One shape for each look, so that the game draws little."""
    out = []
    for look in dict.fromkeys(s.look for s in shapes):
        same = [s for s in shapes if s.look == look]
        starts = np.cumsum([0] + [len(s.v) for s in same])
        out.append(Shape(look, *(np.concatenate([getattr(s, k) for s in same]) for k in ('v', 'n', 'uv', 'c')), np.concatenate([s.t + at for s, at in zip(same, starts)])))
    return out


def moved(s, at=(0, 0, 0), turn=0.0, lean=0.0):
    """Leaned around x, then turned around z, then set in place. Degrees."""
    a, b = radians(lean), radians(turn)
    m = np.array([[cos(b), -sin(b), 0], [sin(b), cos(b), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])
    return replace(s, v=s.v @ m.T + np.asarray(at, 'f8'), n=s.n @ m.T, t=s.t.copy())

# ------------------------------------------------------------------ simple solids


def quad(look, corner, along, up, colour=WHITE, patch=(0, 0, 1, 1)):
    """A flat piece. ``patch`` is its part of the picture: left, top, right, bottom."""
    corner, along, up = (np.asarray(k, 'f8') for k in (corner, along, up))
    left, top, right, low = patch
    return shape(look, [corner, corner + along, corner + along + up, corner + up], np.tile(np.cross(along, up), (4, 1)), [(left, low), (right, low), (right, top), (left, top)], colour, [(0, 1, 2), (0, 2, 3)])


def box(look, low, high, colour=WHITE, tile=.25, edge=.0):
    """A box; ``edge`` cuts its edges, so that they catch the light."""
    low, high = np.asarray(low, 'f8'), np.asarray(high, 'f8')
    v, n, uv, t = [], [], [], []
    for axis in range(3):
        a, b = [k for k in range(3) if k != axis]
        for side in (0, 1):
            start = len(v)
            for p, q in ((0, 0), (1, 0), (1, 1), (0, 1)):
                corner = np.empty(3)
                corner[axis] = (low, high)[side][axis]
                corner[a], corner[b] = (low[a] + edge, high[a] - edge)[p], (low[b] + edge, high[b] - edge)[q]
                v.append(corner)
                n.append(np.eye(3)[axis] * (2 * side - 1))
                uv.append((corner[a] / tile, corner[b] / tile))
            t += [(start, start + 1, start + 2), (start, start + 2, start + 3)]
    whole = [faced(shape(look, v, n, uv, colour, t))]
    if edge:
        for axis in range(3):
            a, b = [k for k in range(3) if k != axis]
            for sa in (0, 1):
                for sb in (0, 1):
                    ends = []
                    for end in (low[axis] + edge, high[axis] - edge):
                        for da, db in ((0, edge), (edge, 0)):
                            p = np.empty(3)
                            p[axis] = end
                            p[a] = low[a] + da if sa == 0 else high[a] - da
                            p[b] = low[b] + db if sb == 0 else high[b] - db
                            ends.append(p)
                    way = np.zeros(3)
                    way[a], way[b] = 2 * sa - 1, 2 * sb - 1
                    whole.append(faced(shape(look, ends, np.tile(way, (4, 1)), np.zeros((4, 2)), np.minimum(np.asarray(colour) * 1.12, 1), [(0, 1, 3), (0, 3, 2)])))
    return merged(whole)[0]


def lathe(look, rows, colour=WHITE, sides=20, at=(0, 0, 0), smooth=True):
    """Something round and upright: rows of radius and height."""
    rows = np.asarray(rows, 'f8')
    a = np.linspace(0, 2 * pi, sides + 1)
    ring = np.c_[np.cos(a), np.sin(a), np.zeros(sides + 1)]
    v, n, uv, t = [], [], [], []
    slopes = np.diff(rows, axis=0)
    sides_out = np.c_[slopes[:, 1], -slopes[:, 0]]
    sides_out /= np.maximum(np.linalg.norm(sides_out, axis=1, keepdims=True), 1e-9)
    gone = np.r_[0, np.cumsum(np.linalg.norm(slopes, axis=1))]
    for k in range(len(rows) - 1):
        for end in (0, 1):
            way = sides_out[k]
            other = k - 1 if end == 0 else k + 1
            if smooth and 0 <= other < len(sides_out) and sides_out[other] @ way > .6:
                way = way + sides_out[other]
            v.append(ring * rows[k + end, 0] + (0, 0, rows[k + end, 1]))
            n.append(ring * way[0] + (0, 0, way[1]))
            uv.append(np.c_[a / (2 * pi) * 2, np.full(sides + 1, gone[k + end] * 6)])
        s, i = 2 * k * (sides + 1), np.arange(sides)
        t += [np.c_[s + i, s + i + 1, s + i + sides + 2], np.c_[s + i, s + i + sides + 2, s + i + sides + 1]]
    whole = faced(shape(look, np.concatenate(v), np.concatenate(n), np.concatenate(uv), colour, np.concatenate(t)))
    return moved(whole, at)


def tube(look, points, radius, colour=WHITE, sides=8, closed=False, up=None):
    """A pipe along a line."""
    p = np.asarray(points, 'f8')
    if closed:
        p = np.r_[p, p[:1]]
    way = np.gradient(p, axis=0)
    if closed:
        way[0] = way[-1] = p[1] - p[-2]
    way = nif.unit(way)
    lift = np.tile((0., 0, 1), (len(p), 1)) if up is None else np.asarray(up, 'f8')
    flat = np.linalg.norm(np.cross(way, lift), axis=1) < .05
    lift[flat] = (0, 1, 0)
    side = nif.unit(np.cross(way, lift))
    lift = np.cross(side, way)
    a = np.linspace(0, 2 * pi, sides + 1)
    ring = side[:, None] * np.cos(a)[None, :, None] + lift[:, None] * np.sin(a)[None, :, None]
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    uv = np.stack(np.broadcast_arrays(a[None] / (2 * pi), gone[:, None] * 8), -1)
    i = (np.arange(len(p) - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel()
    s = shape(look, (p[:, None] + ring * radius).reshape(-1, 3), ring.reshape(-1, 3), uv.reshape(-1, 2), colour, np.r_[np.c_[i, i + 1, i + sides + 2], np.c_[i, i + sides + 2, i + sides + 1]])
    return faced(s)


def ears(points):
    """Triangles that fill an outline."""
    p, left, out = np.asarray(points, 'f8'), list(range(len(points))), []
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        left.reverse()

    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 3:
        for k in range(len(left)):
            i, j, m = left[k - 1], left[k], left[(k + 1) % len(left)]
            if turn(p[i], p[j], p[m]) <= 1e-12:
                continue
            if any(turn(p[i], p[j], p[q]) >= 0 and turn(p[j], p[m], p[q]) >= 0 and turn(p[m], p[i], p[q]) >= 0 for q in left if q not in (i, j, m)):
                continue
            out.append((i, j, m))
            left.pop(k)
            break
        else:
            break
    return [*out, tuple(left[:3])]


def plate(look, outline, low, high, colour=WHITE, side=None, patch=None, side_look=PAINT, tile=.2):
    """A flat piece of any outline with a thickness. The picture lies over it, whole or as tiles."""
    p = np.asarray(outline, 'f8')
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
        p = p[::-1]
    lo, hi = p.min(0), p.max(0)
    left, top, right, bottom = patch or (0, 0, 1, 1)
    share = (p - lo) / (hi - lo) if patch else (p / tile) % 1
    uv = np.c_[left + (right - left) * share[:, 0], bottom + (top - bottom) * share[:, 1]]
    lid = faced(shape(look, np.c_[p, np.full(len(p), high)], np.tile((0, 0, 1), (len(p), 1)), uv, colour, ears(p)))
    q = np.roll(p, -1, 0)
    n = np.repeat(np.c_[(q - p)[:, 1], -(q - p)[:, 0], np.zeros(len(p))], 4, 0)
    v = np.stack([np.c_[p, np.full(len(p), low)], np.c_[q, np.full(len(p), low)], np.c_[q, np.full(len(p), high)], np.c_[p, np.full(len(p), high)]], 1).reshape(-1, 3)
    i = np.arange(len(p)) * 4
    rim = faced(shape(side_look, v, n, np.zeros((len(v), 2)), side or colour, np.r_[np.c_[i, i + 1, i + 2], np.c_[i, i + 2, i + 3]]))
    return [lid, rim]


def ribbon(look, points, low, high, thick, colour=WHITE):
    """A strip of metal or wood that stands along a line."""
    p = np.asarray(points, 'f8')
    way = np.diff(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    out = np.c_[-way[:, 1], way[:, 0]]
    corner = np.r_[out[:1], out[:-1] + out[1:], out[-1:]]
    corner /= np.maximum((corner * np.r_[out[:1], out]).sum(1, keepdims=True), .35)
    a, b = p + corner * thick / 2, p - corner * thick / 2
    ring = np.r_[a, b[::-1]]
    whole = plate(look, ring, low, high, colour, side_look=look)
    # A strip this thin has a top that ears() can always fill.
    return whole

# ------------------------------------------------------------------ uneven ground


def inside(points, outline):
    """Which points lie in an outline."""
    p, q = np.asarray(outline, 'f8'), np.roll(np.asarray(outline, 'f8'), -1, 0)
    x, y = points[:, 0:1], points[:, 1:2]
    crosses = (p[:, 1] > y) != (q[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        at = (q[:, 0] - p[:, 0]) * (y - p[:, 1]) / (q[:, 1] - p[:, 1]) + p[:, 0]
    return (crosses & (x < at)).sum(1) % 2 == 1


def filled(outline, step):
    """An outline filled with a net of points: places and triangles."""
    p = np.asarray(outline, 'f8')
    edge = np.concatenate([a + (b - a) * np.linspace(0, 1, max(1, int(np.linalg.norm(b - a) / step)), endpoint=False)[:, None] for a, b in zip(p, np.roll(p, -1, 0))])
    lo, hi = p.min(0), p.max(0)
    net = np.stack(np.meshgrid(np.arange(lo[0] + step / 2, hi[0], step), np.arange(lo[1] + step / 2, hi[1], step)), -1).reshape(-1, 2)
    net = net + np.random.default_rng(1).uniform(-.22, .22, net.shape) * step
    net = net[inside(net, p)]
    near = np.min(np.linalg.norm(net[:, None] - edge[None], axis=2), axis=1) if len(net) else np.zeros(0)
    points = np.r_[edge, net[near > step * .45]]
    scaled = ((points - lo + step) * 4000).astype('f4')
    plan = cv2.Subdiv2D((0, 0, int(scaled[:, 0].max()) + 50, int(scaled[:, 1].max()) + 50))
    for q in scaled:
        plan.insert((float(q[0]), float(q[1])))
    corners = plan.getTriangleList().reshape(-1, 3, 2)
    corners = corners[(corners >= -1).all((1, 2)) & (corners <= scaled.max() + 60).all((1, 2))]
    far = np.linalg.norm(corners[:, :, None] - scaled[None, None], axis=3)
    t, near = far.argmin(2), far.min(2).max(1) < 2
    t = t[near]
    t = t[inside(points[t].mean(1), p)]
    return points, t, len(edge)


def land(outline, height, ground, rock, step=.008, look=GROUND, low=.039, mouth=None):
    """A piece of land on the islands' roof: ``height(x, y)`` says how high it lies, ``ground`` and ``rock`` are the
    patches for its top and its rim. The rim reaches down to ``low``, but not along ``mouth``, the y of a cave's way in."""
    points, t, rim = filled(outline, step)
    z = height(points[:, 0], points[:, 1])
    v = np.c_[points, z]
    face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    face *= np.sign(face[:, 2:3])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, t[:, k], face)
    left, top, right, bottom = ground
    share = np.clip((points - (0, .80)) / .75, 0, 1) * .96 + .02      # one picture over the whole table: where it turned back, the light would go wrong
    uv = np.c_[left + (right - left) * share[:, 0], top + (bottom - top) * share[:, 1]]
    tint = np.clip(.72 + (z - z.min())[:, None] * 5, 0, 1.15) * np.ones(3)
    whole = [faced(shape(look, v, n, uv, np.minimum(tint, 1), t))]
    ring, after = np.arange(rim), np.roll(np.arange(rim), -1)
    a, b = v[ring], v[after]
    way = np.c_[(b - a)[:, 1], -(b - a)[:, 0], np.zeros(rim)]
    area = np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])
    way = np.repeat(way * np.sign(area), 4, 0)
    corners = np.stack([a * (1, 1, 0) + (0, 0, low), b * (1, 1, 0) + (0, 0, low), b, a], 1).reshape(-1, 3)
    ends = np.cumsum(np.linalg.norm(b - a, axis=1))
    starts = np.r_[0, ends[:-1]]
    u = np.stack([starts, ends, ends, starts], 1) / ends[-1]
    l2, t2, r2, b2 = rock
    uv = np.stack([l2 + (r2 - l2) * u, np.tile([b2, b2, t2, t2], (rim, 1))], -1).reshape(-1, 2)
    i = ring * 4
    if mouth:
        i = i[np.abs(a[:, 1] - mouth) + np.abs(b[:, 1] - mouth) > 1e-6]
    whole.append(faced(shape(look, corners, way, uv, (.8, .8, .8), np.r_[np.c_[i, i + 1, i + 2], np.c_[i, i + 2, i + 3]])))
    return whole


def bumpy(seed, much):
    """Uneven ground, always the same."""
    dice = np.random.default_rng(seed)
    waves = dice.uniform(-1, 1, (7, 2)) * 90
    turns = dice.uniform(0, 6.28, 7)
    return lambda x, y: much * sum(np.sin(x * a + y * b + c) for (a, b), c in zip(waves, turns)) / 7

# ------------------------------------------------------------------ into the game's own format

STILL = P('<12ff', 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1)


SHARED = ('letters', 'white', 'steel', 'flat_n', 'rough_n')          # pictures that all tables use; the others are each table's own


def picture_path(folder, name):
    return f'textures\\{FOLDER}\\{name}.dds' if name in SHARED else f'textures\\{FOLDER}\\{folder}\\{name}.dds'


def write_shape(file, folder, name, s, hidden):
    look = s.look
    diffuse = picture_path(folder, look.picture).encode()
    if look.bright:
        props = [file.add('BSShaderNoLightingProperty', P('<iIi', -1, 0, -1) + P('<HIIIfI', 1, 33, 0x82000000, 0x21, 1., 3) + P('<I', len(diffuse)) + diffuse + P('<4f', 0, 0, 1, 1))]
    else:
        files = (diffuse, picture_path(folder, look.bumps).encode(), diffuse if look.glow else b'', b'', CHROME.encode() if look.chrome else b'', b'')
        cloth = file.add('BSShaderTextureSet', P('<I', 6) + b''.join(P('<I', len(x)) + x for x in files))
        flags = 0x82000000 | (1 if look.shine else 0) | (0x80 if look.chrome else 0)
        shader = file.add('BSShaderPPLightingProperty', P('<iIi', -1, 0, -1) + P('<HIIIfIififf', 1, 1, flags, 0x21, look.chrome or 1., 3, cloth, 0., 0, 4., 1.))
        stuff = file.add('NiMaterialProperty', P('<iIi', -1, 0, -1) + P('<3f3f3f', *[look.shine] * 3, *[look.glow] * 3, look.gloss, 1., 1.))
        props = [stuff, shader]
    if look.clear:
        props.append(file.add('NiAlphaProperty', P('<iIiHB', -1, 0, -1, 4845, 0)))
    made = nif.Mesh(None, s.v * U, s.n, s.uv, np.c_[np.clip(s.c, 0, 1), np.ones(len(s.v))], s.t)
    data = file.add('NiTriShapeData', nif.shape_data(made))
    head = P('<iIiHH', file.text(name), 0, -1, 15 if hidden else 14, 8) + STILL + P('<I', len(props)) + b''.join(P('<i', p) for p in props) + P('<i', -1)
    return file.add('NiTriShape', head + P('<iiIiB', data, -1, 0, -1, 0))


def write_part(file, folder, part):
    """A part with one shape and no place of its own is that shape; others are nodes."""
    shapes = [piece for s in merged(part.shapes) for piece in halves(s)]
    if len(shapes) == 1 and not part.keeps and not part.parts and part.at == (0, 0, 0) and not part.lean and part.turned is None:
        return write_shape(file, folder, part.name, shapes[0], part.hidden)
    own = [write_shape(file, folder, f'{part.name}:{k}', s, False) for k, s in enumerate(shapes)] + [write_part(file, folder, p) for p in part.parts]
    place = P('<12ff', *(U * v for v in part.at), *part.turn.ravel(), part.size)
    return file.add('NiNode', P('<iIiHH', file.text(part.name), 0, -1, 15 if part.hidden else 14, 8) + place + P('<Ii', 0, -1) + P('<I', len(own)) + b''.join(P('<i', k) for k in own) + P('<I', 0))


def halves(s):
    """The game counts corners in 16 bits."""
    whole = nif.Mesh(None, s.v, s.n, s.uv, s.c, s.t)
    return [Shape(s.look, m.v, m.n, m.uv, m.c, m.t) for m in nif.split(whole)]


def write(name, parts, solid):
    """A whole model. Its own pictures lie in the folder of its name."""
    file = nif.File()
    file.blocks.append(None)
    top = [write_part(file, name, p) for p in parts]
    data, (origin, scale, code, stuff) = nif.collision(*solid)
    one = file.add('hkPackedNiTriStripsData', data)
    two = file.add('bhkPackedNiTriStripsShape', P('<IIfI3fff3ffi', 0, 0, .1, 0, 1, 1, 1, 0, .1, 1, 1, 1, 0, one))
    three = file.add('bhkMoppBvTreeShape', P('<iI', two, stuff) + bytes(8) + P('<f', 1.) + P('<I3ff', len(code), *origin, scale) + code)
    fixed = bytearray(nif.body()['bhkRigidBody'])
    fixed[:4] = P('<i', three)
    hit = file.add('bhkCollisionObject', P('<iHi', 0, 1, file.add('bhkRigidBody', fixed)))
    flags = file.add('BSXFlags', P('<iI', file.text('BSX'), 2))
    file.blocks[0] = ('BSFadeNode', P('<iIiiHH', file.text(name), 1, flags, -1, 14, 8) + STILL + P('<Ii', 0, hit) + P('<I', len(top)) + b''.join(P('<i', k) for k in top) + P('<I', 0))
    raw = file.bytes()
    tidy = nif.check(raw)[1]
    if len(tidy) != len(raw):
        raise SystemExit('The model lost something on its way through the reader')
    return tidy
