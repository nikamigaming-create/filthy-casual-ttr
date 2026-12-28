"""Builds the table's own models from layout.py: cabinet, playfield, rails, coaster track, flippers, ball, lamps, display.

python models.py <mod folder>       writes meshes and textures there

Everything is built in metres and written in game units. The table is one model with named parts; the plugin moves
those. New Vegas's own miniatures are not in here: the plugin asks the game for them.
"""
import struct
import sys
from dataclasses import dataclass, field, replace
from math import atan2, cos, degrees, pi, radians, sin
from pathlib import Path

import cv2
import numpy as np

import layout as L
import pictures

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wastes.classic import nif

P, U = struct.pack, L.UNITS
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


# ------------------------------------------------------------------ the playfield and what stands on it


def patch(name):
    return pictures.PATCHES[name]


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


def land(outline, height, step=.008, picture='sand', look=GROUND, low=.039, mouth=None):
    """A piece of desert on the islands' roof: ``height(x, y)`` says how high it lies. Its rim reaches down to ``low``,
    but not along ``mouth``, the y of a cave's way in."""
    points, t, rim = filled(outline, step)
    z = height(points[:, 0], points[:, 1])
    v = np.c_[points, z]
    face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    face *= np.sign(face[:, 2:3])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, t[:, k], face)
    left, top, right, bottom = patch(picture)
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
    l2, t2, r2, b2 = patch('rock')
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


NOVAC_LAND = [(.0685, .862), (.147, .862), (.152, .852), (.186, .852), (.192, .905), (.197, 1.079), (.0685, 1.043)]
VAULT_LAND = [(.264, .925), (.281, .935), (.281, 1.013), (.434, 1.013), (.434, .930), (.450, .880), (.450, 1.077), (.330, 1.117), (.262, 1.097)]
REPCON_LAND = [(.5075, .864), (.543, .852), (.548, .862), (.607, .862), (.6215, .800), (.6215, 1.044), (.532, 1.093), (.5075, 1.077)]
STRIP_LAND = [*[p for p in L.ARCH if p[1] > 1.36], (.006, 1.36), (.006, 1.549), (.744, 1.549), (.744, 1.36)]


def vault_height(x, y):
    """The mountain over the vault: steep in front, falling to the bumpers. It stays below the coaster."""
    hill = np.exp(-((x - .3575) / .062) ** 4) * np.clip((y - 1.0) / .012, 0, 1) * np.clip((1.122 - y) / .035, 0, 1)
    return L.ROOF + .080 * hill + bumpy(4, .006)(x, y) * hill


VAULT_MOUTH, VAULT_WAY = 1.013, (.3575, .064, .054)       # where the mountain opens; middle, height and half width of the arch


def vault_way():
    """What is seen when the vault's door has rolled away: rock around an arch, and a lit steel tunnel behind it."""
    middle, spring, half = VAULT_WAY
    back = L.VAULT_BACK - .002
    left, top, right, low = patch('rock')
    x = np.unique(np.r_[np.linspace(.281, .434, 40), middle - half, middle + half])
    under = np.where(np.abs(x - middle) < half, spring + np.sqrt(np.maximum(half ** 2 - (x - middle) ** 2, 0)), 0)
    over = np.maximum(vault_height(x, np.full_like(x, VAULT_MOUTH)), under + .002)
    share = (x - x[0]) / (x[-1] - x[0])
    out = []
    for k in range(len(x) - 1):                             # upright strips from the arch to the mountain's edge
        a, b = under[k], under[k + 1]
        if abs((x[k] + x[k + 1]) / 2 - middle) > half:
            a = b = 0
        corners = [(x[k], VAULT_MOUTH, a), (x[k + 1], VAULT_MOUTH, b), (x[k + 1], VAULT_MOUTH, over[k + 1]), (x[k], VAULT_MOUTH, over[k])]
        uv = [(left + (right - left) * share[k + c], low + (top - low) * min(z / .14, 1)) for c, (_, _, z) in zip((0, 1, 1, 0), corners)]
        out.append(faced(shape(GROUND, corners, np.tile((0, -1, 0), (4, 1)), uv, (.62, .60, .62), [(0, 1, 2), (0, 2, 3)])))
    angles = np.linspace(0, pi, 15)
    arch = np.array([(middle + half, .001), *((middle + half * cos(a), spring + half * sin(a)) for a in angles), (middle - half, .001)])
    for (x0, z0), (x1, z1) in zip(arch, arch[1:]):
        inward = (middle - (x0 + x1) / 2, 0, min(0, spring - (z0 + z1) / 2))
        out.append(faced(shape(Look(shine=.3, glow=.35), [(x0, VAULT_MOUTH, z0), (x1, VAULT_MOUTH, z1), (x1, back, z1), (x0, back, z0)], np.tile(inward, (4, 1)), np.zeros((4, 2)), (.20, .27, .40), [(0, 1, 2), (0, 2, 3)])))
    for y in (VAULT_MOUTH + .003, 1.031, 1.048):
        out.append(tube(METAL, [(px, y, pz) for px, pz in arch], .0024, STEEL, 6))
    fan = np.array([(middle, spring), *arch])
    out.append(faced(shape(PAINT, [(px, back, pz) for px, pz in fan], np.tile((0, -1, 0), (len(fan), 1)), np.zeros((len(fan), 2)), (.13, .20, .38), [(0, k, k % len(arch) + 1) for k in range(1, len(arch) + 1)])))
    out.append(quad(PAINT, (middle - half, back - .001, .046), (2 * half, 0, 0), (0, 0, .010), (.95, .72, .16)))
    for side in (-1, 1):
        out.append(tube(Look(bright=True), [(middle + side * .026, VAULT_MOUTH + .008, .1085), (middle + side * .026, back - .004, .1085)], .0026, (1, .90, .62), 6))
    return out


def islands():
    flat = lambda seed, much: (lambda x, y: L.ROOF + bumpy(seed, much)(x, y))
    out = land(NOVAC_LAND, flat(2, .0022)) + land(REPCON_LAND, flat(3, .0018)) + land(VAULT_LAND, vault_height, .0065, 'rock', mouth=VAULT_MOUTH)
    out += land(STRIP_LAND, lambda x, y: np.full_like(x, L.SKY) + bumpy(6, .001)(x, y), .02, 'sand', low=.0)
    out += vault_way()
    out.append(quad(THINGS, (.006, 1.5485, .02), (.738, 0, 0), (0, 0, .300), WHITE, patch('sky wall')))
    # A launch pad for the rocket.
    out.append(lathe(PAINT, [(.026, .044), (.026, .050), (.023, .051), (0, .051)], (.62, .60, .58), 24, (.5775, .900, 0)))
    out.append(tube(METAL, [(.602, .905, .046), (.602, .905, .150), (.590, .904, .150)], .0016))
    for z in (.07, .095, .12):
        out.append(tube(PAINT, [(.602, .905, z), (.590, .903, z)], .0012, RED))
    return out


def rubber_band(points, z=.020, thick=.0036):
    """A rubber stretched around posts."""
    return tube(Look(shine=.12), [(*p, z) for p in points], thick, (.92, .90, .84), 6)


def field_walls():
    out = []
    for wall in L.WALLS:
        if wall.part in ('VaultDoor', 'LoopGate') or wall.name == 'apron':
            continue
        if wall.name in ('left wall', 'right wall', 'shooter lane inside', 'shooter lane outside'):
            continue
        if wall.part == 'ShooterGate':
            a, b = wall.points
            out.append(tube(METAL, [(*a, .034), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .040), (*b, .034)], .0016))
            continue
        if wall.stuff == 'Rubber':
            out.append(rubber_band(wall.points))
            continue
        out += ribbon(METAL, wall.points, 0, wall.height, .0018)
    # The wood at the sides and between the field and the shooter lane.
    out.append(box(PAINT, (-.001, 0, 0), (L.LEFT_WALL, 1.17, .042), (.20, .09, .12)))
    out.append(box(PAINT, (L.RIGHT_WALL, 0, 0), (L.LANE_WALL, 1.185, .036), (.34, .14, .10), edge=.001))
    out.append(box(PAINT, (L.OUTER, 0, 0), (L.WIDTH + .001, 1.17, .042), (.20, .09, .12)))
    for post in L.POSTS:
        if post.part:
            continue
        out.append(lathe(METAL, [(post.radius * .8, 0), (post.radius * .8, .034), (post.radius * 1.05, .035), (post.radius * 1.05, .039), (post.radius * .5, .041), (0, .041)], WHITE, 12, (*post.at, 0)))
        out.append(lathe(Look(shine=.12), [(post.radius * .7, .0155), (post.radius * 1.0, .018), (post.radius * 1.0, .022), (post.radius * .7, .0245)], (.92, .90, .84), 12, (*post.at, 0)))
    return out


def slings():
    """The kickers above the flippers under their plastics."""
    out = []
    for side, name in ((1, 'left sling'), (-1, 'right sling')):
        flip = (lambda p: p) if side > 0 else L.mirror
        corners = [flip(p) for p in L.SLING]
        out.append(rubber_band([*corners, corners[0]], .021))
        middle = np.mean(corners, axis=0)
        wide = [tuple(middle + (np.array(p) - middle) * 1.10) for p in corners]
        out += plate(THINGS, wide, .0425, .0450, WHITE, (.95, .60, .20), patch(name))
        for p in corners:
            out.append(lathe(METAL, [(.0042, .045), (.0042, .0475), (.002, .049), (0, .049)], WHITE, 10, (*(middle + (np.array(p) - middle) * .92), 0)))
        # The outer guide's plastic.
        a, b = flip(L.GUIDE[0]), flip(L.GUIDE[1])
        out += plate(PAINT, [(a[0] - .005, a[1]), (a[0] + .005, a[1]), (b[0] + .005, b[1] - .004), (b[0] - .005, b[1] - .004)], .0405, .0425, RED)
    return out


def lanes():
    """Red caps on the dividers of the top lanes, and little lights in the walls between them."""
    out = []
    for x in L.LANE_DIVIDERS:
        out += plate(PAINT, [(x - .006, L.LANE_LOW - .003), (x + .006, L.LANE_LOW - .003), (x + .006, L.LANE_HIGH + .003), (x - .006, L.LANE_HIGH + .003)], .034, .0365, RED)
    return out


def bumper_bodies():
    out = []
    for x, y in L.BUMPERS:
        out.append(lathe(PAINT, [(.034, 0), (.034, .006), (.022, .010), (.021, .044), (.030, .047), (.036, .049), (.036, .053), (.031, .056), (0, .056)], CREAM, 28, (x, y, 0)))
        out.append(lathe(METAL, [(.0365, .016), (.0375, .019), (.0375, .021), (.0365, .024), (.024, .030)], WHITE, 28, (x, y, 0)))
    return out


def apron():
    """The dam before the drain, with the two cards."""
    left, right, z = L.LEFT_WALL, L.RIGHT_WALL, .043
    out = plate(PAINT, [(left, 0), (right, 0), (right, .150), (right - .055, .150), (.470, .066), (.220, .066), (left + .055, .150), (left, .150)], z - .004, z, (.13, .10, .16), (.30, .24, .30))
    a, b = np.array((.218, .0665)), np.array((.472, .0665))
    out.append(quad(THINGS, (*a, 0), (*(b - a), 0), (0, -.004, z + .004), WHITE, patch('apron')))
    for x, name, lean in ((.030, 'rules', 0), (.510, 'prices', 0)):
        out.append(quad(THINGS, (x, .012, z + .001), (.150, 0, 0), (0, .087, .004), WHITE, patch(name)))
    out += plate(PAINT, [(L.LANE_WALL, 0), (L.WIDTH, 0), (L.WIDTH, .07), (L.LANE_WALL, .07)], z - .004, z, (.13, .10, .16))
    return out


# ------------------------------------------------------------------ El Diablo


def coaster():
    """Two rails under the ball's way, red ties, a spine, and trestles where they stand in nobody's way."""
    centre = np.array(L.TRACK) + (0, 0, L.BALL)
    way = nif.unit(np.gradient(centre, axis=0))
    up = np.tile((0., 0, 1), (len(centre), 1))
    first = next(k for k, p in enumerate(L.COASTER) if tuple(p) == tuple(LOOP[0])) * L.DENSE
    last = first + (len(LOOP) - 1) * L.DENSE
    middle = np.array((0, .860, .078 + .066 + L.BALL))
    for k in range(first - L.DENSE, last + L.DENSE):
        inward = middle - centre[k]
        inward[0] = 0
        up[k] = inward
    up -= way * (up * way).sum(1, keepdims=True)
    up = nif.unit(up)
    side = nif.unit(np.cross(way, up))
    out = []
    low, half = up * (-L.BALL * .80), .0122
    for hand in (-1, 1):
        out.append(tube(METAL, (centre + low + side * half * hand)[2:], .0020, STEEL, 7, up=up[2:].copy()))
    under = centre - up * (L.BALL + .0085)
    start = 26
    out.append(tube(PAINT, under[start:], .0034, RED, 8, up=up[start:].copy()))
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(centre, axis=0), axis=1))]
    for far in np.arange(gone[start], gone[-1], .017):
        k = int(np.searchsorted(gone, far))
        a, b = centre[k] + low[k] - side[k] * half, centre[k] + low[k] + side[k] * half
        out.append(tube(PAINT, [a, under[k], b], .0014, RED, 5, up=np.tile(way[k], (3, 1))))
    # Trestles of white wood.
    stands = [(np.array(p), z) for p, z in ((NOVAC_LAND, L.ROOF), (VAULT_LAND, L.ROOF), (STRIP_LAND, L.SKY))]
    for far in np.arange(gone[start], gone[-1], .034):
        k = int(np.searchsorted(gone, far))
        x, y, top = under[k]
        if first - 4 <= k <= last + 4 and k > first:
            continue
        for outline, floor in stands:
            if inside(np.array([[x, y]]), outline)[0] and top > floor + .012:
                foot = .009 + .10 * (top - floor)
                for hand in (-1, 1):
                    out.append(tube(PAINT, [(x, y, top), (x + side[k][0] * foot * hand, y + side[k][1] * foot * hand, floor - .002)], .0014, CREAM, 5))
                for z in np.arange(floor + .018, top - .006, .022):
                    wide = foot * (top - z) / (top - floor)
                    out.append(tube(PAINT, [(x - side[k][0] * wide, y - side[k][1] * wide, z), (x + side[k][0] * wide, y + side[k][1] * wide, z)], .0010, CREAM, 5))
                break
        else:
            if x < .05 and top > .05:
                out.append(tube(PAINT, [(.0, y, top), (x, y, top)], .0018, CREAM, 6))
    return out


LOOP = [p for p in L.COASTER if len(p) == 3 and p in L.loop(.030, .068, .078, .066, .860)]

# ------------------------------------------------------------------ what moves


def flipper(side):
    """A bat with a red rubber, lying along x from its pivot."""
    a = np.linspace(pi / 2, 3 * pi / 2, 14)
    big = [(L.FLIPPER_BASE * cos(t), L.FLIPPER_BASE * sin(t)) for t in a]
    small = [(L.FLIPPER_LENGTH - L.FLIPPER_TIP * cos(t), -L.FLIPPER_TIP * sin(t)) for t in a]
    outline = np.array([(x * side, y) for x, y in [*big, *small]])
    middle = np.array((L.FLIPPER_LENGTH / 2 * side, 0))
    out = plate(PAINT, middle + (outline - middle) * (.985, .80), .008, .036, (.96, .95, .92))
    out += plate(PAINT, middle + (outline - middle) * (.93, .55), .036, .038, (.98, .97, .95))
    out += plate(Look(shine=.12), outline, .013, .029, (.82, .10, .07))
    out.append(lathe(METAL, [(.009, .037), (.009, .041), (.004, .043), (0, .043)], WHITE, 16))
    return out


def ball():
    a = np.linspace(-pi / 2, pi / 2, 15)
    return [lathe(BALL, [(L.BALL * max(cos(t), 0), L.BALL * sin(t)) for t in a], (.86, .88, .92), 26)]


def target(thing, picture):
    """A plate that stands at its place and looks along y towards the player before it is turned."""
    half, high = thing.across / 2, .038
    out = [box(PAINT, (-half, 0, 0), (half, .004, high), (.30, .32, .36), edge=.0008)]
    out.append(quad(THINGS, (-half + .001, -.0003, .001), (2 * half - .002, 0, 0), (0, 0, high - .002), WHITE, patch(picture)))
    return Part(thing.part, (*thing.at, 0), 0, [moved(s, turn=thing.faces + 90) for s in out])


def targets():
    names = {'Securitron1': 'securitron 1', 'Securitron2': 'securitron 2', 'Securitron3': 'securitron 3', 'NukaN': 'nuka n', 'NukaU': 'nuka u', 'NukaK': 'nuka k', 'NukaA': 'nuka a', 'MirrorLeft': 'mirror', 'MirrorRight': 'mirror'}
    return [target(t, names[t.part]) for t in (*L.SECURITRONS, *L.STANDUPS)]


def mill():
    """The spinner: a plate on a wire, turning about x."""
    left, top, right, low = patch('mill')
    front = quad(THINGS, (-.024, -.0008, -.016), (.048, 0, 0), (0, 0, .032), WHITE, (left, top, right, low))
    back = quad(THINGS, (.024, .0008, -.016), (-.048, 0, 0), (0, 0, .032), WHITE, (left, top, right, low))
    return Part('Mill', (*L.MILL, .028), 0, [front, back, tube(METAL, [(-.029, 0, 0), (.029, 0, 0)], .0011)])


def loop_gate():
    a, b = next(w.points for w in L.WALLS if w.part == 'LoopGate')
    return Part('LoopGate', (0, 0, 0), 0, [tube(METAL, [(*a, .002), (*a, .030), (*b, .030), (*b, .002)], .0014)])


def vault_disc():
    """The middle of the vault's door: the game's own gear is only the ring around it."""
    left, top, right, low = patch('vault door')
    a = np.linspace(0, 2 * pi, 37)[:-1]
    v = np.c_[.047 * np.cos(a), np.zeros(36), .047 * np.sin(a)]
    uv = np.c_[(left + right) / 2 + (right - left) / 2 * np.cos(a), (top + low) / 2 - (low - top) / 2 * np.sin(a)]
    front = faced(shape(THINGS, np.r_[[(0, 0, 0)], v], np.tile((0, -1, 0), (37, 1)), np.r_[[((left + right) / 2, (top + low) / 2)], uv], WHITE, [(0, k + 1, (k + 1) % 36 + 1) for k in range(36)]))
    return Part('VaultDisc', (.3575, 1.004, .064), 0, [front])


def lamps():
    out = []
    for number, lamp in enumerate(L.LAMPS):
        half = pictures.LAMP_REACH * lamp.size / 2
        x, y = number % 8 / 8, number // 8 / 8
        out.append(Part(f'Lamp{number:02d}', (0, 0, 0), 0, [quad(LAMP, (lamp.at[0] - half, lamp.at[1] - half, .0007), (2 * half, 0, 0), (0, 2 * half, 0), WHITE, (x, y, x + 1 / 8, y + 1 / 8))], hidden=True))
    return Part('Lamps', parts=out)


def glow_patch(name):
    number = 63 - pictures.GLOWS.index(name)
    x, y = number % 8 / 8, number // 8 / 8
    return x, y, x + 1 / 8, y + 1 / 8


def flat_glow(name, at, half, colour='amber', z=.0011, hidden=True):
    return Part(name, (0, 0, 0), 0, [quad(LAMP, (at[0] - half, at[1] - half, z), (2 * half, 0, 0), (0, 2 * half, 0), WHITE, glow_patch(colour))], hidden=hidden)


def glows():
    """Light on the wood when something kicks."""
    out = [flat_glow(f'BumperGlow{k + 1}', at, .085) for k, at in enumerate(L.BUMPERS)]
    for name, corners in (('SlingGlow1', L.SLING), ('SlingGlow2', L.mirrored(L.SLING))):
        out.append(flat_glow(name, np.mean(corners, axis=0), .075, 'red'))
    out.append(flat_glow('BlastGlow', (.345, .80), .55, 'white', .0500))
    return out


SPRITES = {'Fire': 14, 'Smoke': 16, 'Flash': 8}


def sprites():
    """Pictures that always face the player: smoke, fire and the flash of a gun. The plugin places and sizes them."""
    out = []
    for kind, count in SPRITES.items():
        for k in range(count):
            picture = {'Fire': 'fire', 'Smoke': 'smoke', 'Flash': 'flash'}[kind]
            face = quad(LAMP, (-.5, 0, -.5), (1, 0, 0), (0, 0, 1), WHITE, glow_patch(picture))
            out.append(Part(f'{kind}{k:02d}', (0, 0, 0), 0, [face], hidden=True))
    return Part('Sprites', parts=out)


def field_part():
    whole = Part('Field', (-L.WIDTH / 2, 0, FIELD_HIGH), L.SLOPE)
    whole.shapes = [quad(FIELD, (0, 0, 0), (L.WIDTH, 0, 0), (0, L.LENGTH, 0))]
    whole.shapes += field_walls() + slings() + lanes() + bumper_bodies() + islands() + apron() + coaster()
    # The spring of the plunger.
    a = np.linspace(0, 2 * pi * 9, 150)
    whole.shapes.append(tube(METAL, np.c_[L.SHOOTER + .0065 * np.cos(a), .072 + .026 * a / a[-1], .0185 + .0065 * np.sin(a)], .0011, STEEL, 5))
    whole.parts = [Part('FlipperLeft', (*L.FLIPPER_PIVOT, 0), 0, flipper(1)), Part('FlipperRight', (*L.mirror(L.FLIPPER_PIVOT), 0), 0, flipper(-1)),
                   *(Part(f'Ball{k}', (0, 0, 0), 0, ball(), hidden=True) for k in range(BALLS)), *targets(), mill(), loop_gate(), vault_disc(), lamps(), *glows(), sprites(), *(Part(f'Person{k}', hidden=True, keeps=True) for k in range(8)), *(Part(f'Miniature{k:02d}', keeps=True) for k in range(len(L.MINIATURES))),
                   Part('Plunger', (L.SHOOTER, 0, .0185), 0, [tube(METAL, [(0, -.125, 0), (0, .104, 0)], .0040, STEEL, 10), moved(lathe(PAINT, KNOB, (.05, .05, .06), 18), (0, -.105, 0), lean=90),
                                                                moved(lathe(Look(shine=.1), [(0, -.106), (.0055, -.106), (.0055, -.098), (0, -.098)], RUBBER, 12), lean=90)])]
    return whole


KNOB = [(0, .040), (.010, .039), (.0145, .033), (.0145, .026), (.009, .018), (.0055, .010), (.0055, 0)]
BALLS = 6

# ------------------------------------------------------------------ the cabinet

FIELD_HIGH = .80              # the front of the playfield above the floor
OUT = L.WIDTH / 2 + .022      # half the cabinet
FRONT, BACK = -.070, 1.600
RAIL_FRONT, RAIL_BACK = FIELD_HIGH + .115, FIELD_HIGH + .175 + .36
HEAD_FRONT, HEAD_BACK, HEAD_LOW, HEAD_HIGH = 1.570, 1.760, RAIL_BACK - .02, 2.02


def cabinet():
    out, inner = [], OUT - .022
    profile = [(FRONT, .42), (BACK, .50), (BACK, RAIL_BACK), (FRONT, RAIL_FRONT)]
    for side in (-1, 1):
        x = OUT * side
        v = [(x, y, z) for y, z in profile]
        uv = [((y - FRONT) / (BACK - FRONT) if side < 0 else 1 - (y - FRONT) / (BACK - FRONT), 1 - (z - .42) / (RAIL_BACK - .42)) for y, z in profile]
        # The picture stands level; the player sees its title from either side.
        uv = [(1 - u if side < 0 else 1 - u, w) for u, w in uv]
        out.append(faced(shape(SIDE, v, np.tile((side, 0, 0), (4, 1)), uv, WHITE, [(0, 1, 2), (0, 2, 3)])))
        out.append(faced(shape(Look(shine=.2, glow=.5), [(inner * side, y, z) for y, z in profile], np.tile((-side, 0, 0), (4, 1)), np.zeros((4, 2)), (.20, .11, .30), [(0, 1, 2), (0, 2, 3)])))
        # A steel rail on the upper edge.
        a, b = np.array((x - .010 * side, FRONT, RAIL_FRONT)), np.array((x - .010 * side, BACK, RAIL_BACK))
        out.append(tube(METAL, [a, a * .5 + b * .5, b], .0125, STEEL, 10))
        out.append(moved(lathe(PAINT, [(.0, .014), (.013, .013), (.013, .006), (.018, .005), (.018, 0)], RED, 20), (0, 0, 0), 0, 0))
        knob = out.pop()
        knob.v, knob.n = knob.v[:, [2, 0, 1]] * (side, 1, 1) + (x, .035, FIELD_HIGH + .045), knob.n[:, [2, 0, 1]] * (side, 1, 1)
        out.append(faced(knob))
        # Legs of bent steel with round feet.
        for y, low in ((FRONT + .03, .60), (BACK - .03, .66)):
            lean = -.02 if y < 1 else .02
            out.append(tube(METAL, [(x + .004 * side, y, low), (x + .016 * side, y + lean, .05)], .017, STEEL, 6))
            out.append(lathe(METAL, [(0, 0), (.026, .0), (.026, .008), (.008, .016), (.008, .052)], STEEL, 16, (x + .016 * side, y + lean, 0)))
    # Front, back and bottom.
    out.append(box(PAINT, (-OUT, FRONT - .001, .42), (OUT, FRONT + .02, RAIL_FRONT - .012), (.16, .05, .13)))
    out.append(quad(THINGS, (-.17, FRONT - .003, .45), (.34, 0, 0), (0, 0, .34), WHITE, patch('coin door')))
    for z in (.435, .845):
        out.append(tube(PAINT, [(-OUT, FRONT - .003, z), (OUT, FRONT - .003, z)], .0035, (.90, .62, .20), 6))
    out.append(box(PAINT, (-OUT, FRONT, .42), (OUT, BACK, .50), (.08, .05, .07)))
    out.append(box(PAINT, (-OUT, BACK - .015, .50), (OUT, BACK, RAIL_BACK), (.08, .05, .07)))
    out.append(box(METAL, (-OUT - .006, FRONT - .014, RAIL_FRONT - .020), (OUT + .006, FRONT + .045, RAIL_FRONT + .008), STEEL, edge=.005))
    # The button that starts a game, and the plate the plunger comes through.
    ring = lathe(METAL, [(.021, 0), (.021, .006), (.016, .008)], STEEL, 22)
    out.append(moved(ring, (-.29, FRONT - .001, .845 - .03), lean=90))
    out.append(quad(THINGS, (-.305, FRONT - .0075, .80), (.030, 0, 0), (0, 0, .030), WHITE, patch('start')))
    out.append(box(METAL, (L.SHOOTER - L.WIDTH / 2 - .026, FRONT - .004, FIELD_HIGH - .020), (L.SHOOTER - L.WIDTH / 2 + .026, FRONT, FIELD_HIGH + .050), STEEL, edge=.002))
    return out


def head():
    """The box at the back: the glass, the display under it, and bulbs around both."""
    x, front = OUT + .012, HEAD_FRONT
    out = [box(PAINT, (-x, front + .012, HEAD_LOW), (x, HEAD_BACK, HEAD_HIGH), (.10, .05, .15), edge=.004)]
    frame = (.20, .08, .16)
    for low, high in (((-x, front - .008, HEAD_LOW), (-x + .030, front + .02, HEAD_HIGH)), ((x - .030, front - .008, HEAD_LOW), (x, front + .02, HEAD_HIGH)),
                      ((-x, front - .008, HEAD_HIGH - .030), (x, front + .02, HEAD_HIGH)), ((-x, front - .008, HEAD_LOW + .165), (x, front + .02, HEAD_LOW + .195)), ((-x, front - .008, HEAD_LOW), (x, front + .02, HEAD_LOW + .022))):
        out.append(box(PAINT, low, high, frame, edge=.004))
    wide, low, high = x - .030, HEAD_LOW + .195, HEAD_HIGH - .030
    out.append(quad(GLASS, (-wide, front + .004, low), (2 * wide, 0, 0), (0, 0, high - low)))
    out.append(quad(PAINT, (-wide, front + .010, HEAD_LOW + .02), (2 * wide, 0, 0), (0, 0, .15), INK))
    return out


def bulbs():
    """Two chains of small lamps around the glass, that take turns."""
    x, places = OUT - .003, []
    for k in range(26):
        places.append((-x + 2 * x * k / 25, HEAD_HIGH - .015))
        places.append((-x + 2 * x * k / 25, HEAD_LOW + .180))
    for k in range(1, 15):
        z = HEAD_LOW + .180 + (HEAD_HIGH - HEAD_LOW - .195) * k / 15
        places += [(-x, z), (x, z)]
    dome = [(.0062, 0), (.0058, .003), (.0035, .0056), (0, .0066)]
    parts = []
    for turn in range(2):
        shapes = [moved(lathe(Look(bright=True), dome, (1, .78, .36), 8), (px, HEAD_FRONT - .008, pz), lean=90) for k, (px, pz) in enumerate(places) if (k // 2 if k < 52 else k // 2 + 1) % 2 == turn]
        parts.append(Part(f'Bulbs{turn + 1}', shapes=shapes))
    dark = [moved(lathe(PAINT, dome, (.45, .30, .16), 8), (px, HEAD_FRONT - .0075, pz), lean=90) for px, pz in places]
    return [Part('BulbsOff', shapes=dark), *parts]


CELLS, DIGITS = 16, 12


def display():
    """Two rows of small lamps: every place holds every letter, and the plugin shows one of them."""
    wide, front = .560, HEAD_FRONT + .008
    base = HEAD_LOW + .026

    def row(name, count, low, share):
        cell = wide / count
        high = cell * share * pictures.GLYPH[1] / pictures.GLYPH[0]
        cells = []
        for k in range(count):
            left = -wide / 2 + cell * (k + (1 - share) / 2)
            letters = []
            for number, letter in enumerate(pictures.LETTERS):
                u, w = number % 10 * pictures.GLYPH[0] / 1024, number // 10 * pictures.GLYPH[1] / 1024
                letters.append(Part(f'{name}{k:02d}{number:02d}', shapes=[quad(LETTER, (left, front, low), (cell * share, 0, 0), (0, 0, high), WHITE, (u, w, u + pictures.GLYPH[0] / 1024, w + pictures.GLYPH[1] / 1024))], hidden=number > 0))
            cells.append(Part(f'{name}{k:02d}', parts=letters))
        return Part(name, parts=cells), high
    score, high = row('Score', DIGITS, base, 1.0)
    line, _ = row('Line', CELLS, base + high + .010, 1.0)
    tall = wide * pictures.SCREEN[1] / pictures.SCREEN[0]
    screens = [Part(f'Screen{k + 1}', shapes=[quad(SCREEN, (-wide / 2, front - .001, base + (high - tall) / 2), (wide, 0, 0), (0, 0, tall), WHITE, (0, k * 256 / 2048, 1, (k * 256 + pictures.SCREEN[1] * 8) / 2048))], hidden=True) for k in range(8)]
    return Part('Display', parts=[line, score, Part('Screens', parts=screens)])


# ------------------------------------------------------------------ into the game's own format

STILL = P('<12ff', 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1)


def picture_path(name):
    return f'textures\\{FOLDER}\\{name}.dds'


def write_shape(file, name, s, hidden):
    look = s.look
    diffuse = picture_path(look.picture).encode()
    if look.bright:
        props = [file.add('BSShaderNoLightingProperty', P('<iIi', -1, 0, -1) + P('<HIIIfI', 1, 33, 0x82000000, 0x21, 1., 3) + P('<I', len(diffuse)) + diffuse + P('<4f', 0, 0, 1, 1))]
    else:
        files = (diffuse, picture_path(look.bumps).encode(), diffuse if look.glow else b'', b'', CHROME.encode() if look.chrome else b'', b'')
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


def write_part(file, part):
    """A part with one shape and no place of its own is that shape; others are nodes."""
    shapes = [piece for s in merged(part.shapes) for piece in halves(s)]
    if len(shapes) == 1 and not part.keeps and not part.parts and part.at == (0, 0, 0) and not part.lean:
        return write_shape(file, part.name, shapes[0], part.hidden)
    own = [write_shape(file, f'{part.name}:{k}', s, False) for k, s in enumerate(shapes)] + [write_part(file, p) for p in part.parts]
    a = radians(part.lean)
    place = P('<12ff', *(U * v for v in part.at), 1, 0, 0, 0, cos(a), -sin(a), 0, sin(a), cos(a), 1)
    return file.add('NiNode', P('<iIiHH', file.text(part.name), 0, -1, 15 if part.hidden else 14, 8) + place + P('<Ii', 0, -1) + P('<I', len(own)) + b''.join(P('<i', k) for k in own) + P('<I', 0))


def halves(s):
    """The game counts corners in 16 bits."""
    whole = nif.Mesh(None, s.v, s.n, s.uv, s.c, s.t)
    return [Shape(s.look, m.v, m.n, m.uv, m.c, m.t) for m in nif.split(whole)]


def write(name, parts, solid):
    file = nif.File()
    file.blocks.append(None)
    top = [write_part(file, p) for p in parts]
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


def body():
    """What stops people: the cabinet up to its glass, its legs' room and the head. The game offers to play where a look meets this."""
    cabinet_ = box(PAINT, (-OUT, FRONT, 0), (OUT, BACK, RAIL_FRONT))
    cabinet_.v[(cabinet_.v[:, 1] == BACK) & (cabinet_.v[:, 2] == RAIL_FRONT), 2] = RAIL_BACK
    blocks = [cabinet_, box(PAINT, (-OUT, HEAD_FRONT, .4), (OUT, HEAD_BACK, HEAD_HIGH))]
    whole = merged(blocks)[0]
    return whole.v * U, whole.t


def table():
    """All parts of the machine."""
    return [Part('Cabinet', shapes=cabinet() + head()), *bulbs(), display(), field_part()]


def header():
    """What the plugin in the game must know of the models."""
    text = ['// Made by models.py. Change the models there.', '#pragma once', '', 'namespace pinball::model {', '',
            f'constexpr char Letters[] = "{pictures.LETTERS}";', f'constexpr int LineCells = {CELLS}, ScoreCells = {DIGITS}, ShownBalls = {BALLS};',
            f'constexpr float UnitsPerMetre = {float(U)}f, FieldHeight = {FIELD_HIGH}f;',
            f'constexpr int FireCount = {SPRITES["Fire"]}, SmokeCount = {SPRITES["Smoke"]}, FlashCount = {SPRITES["Flash"]};', '',
            '// New Vegas\'s own models, by name. The game reads them from the player\'s files.',
            'struct Miniature { const char* path; float x, y, z, turn, scale; const char* mover; };', 'constexpr Miniature Miniatures[] = {']
    for m in L.MINIATURES:
        path = m.model.replace('\\', '\\\\')
        text.append(f'    {{"{path}", ' + ', '.join(L.number(v) for v in m.place) + f', {float(m.turn):.1f}f, {m.scale:.7f}f, "{m.mover}"}},')
    return '\n'.join([*text, '};', '', '}', ''])


def main():
    folder = Path(sys.argv[1])
    Path(__file__).with_name('model_data.hpp').write_text(header(), encoding='utf-8')
    images = pictures.everything()
    for kind in ('meshes', 'textures'):
        (folder / kind / FOLDER).mkdir(parents=True, exist_ok=True)
    for name, (picture, clear) in images.items():
        (folder / 'textures' / FOLDER / f'{name}.dds').write_bytes(pictures.dds(picture, clear))
    raw = write('Pinball', table(), body())
    (folder / 'meshes' / FOLDER / 'Pinball.nif').write_bytes(raw)
    print(f'Pinball.nif {len(raw) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
