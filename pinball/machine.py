"""The machine that every table of the Funhouse has: cabinet, glass, display, flippers, slings, lanes, lamps, ball, rails.

A table brings its layout, its pictures and what stands in its middle; Table says how. The plugin moves the named parts
and hangs New Vegas's own miniatures into the empty places that are kept for them.
"""
from dataclasses import dataclass
from math import cos, pi, sin
from types import ModuleType
from typing import Callable

import numpy as np

import kit as L
import paint
from solids import *


@dataclass
class Table:
    """One table: its folder here and in the mod, what describes it, and what it adds to the machine."""
    folder: str                        # of its source
    name: str                          # of its model and its pictures' folder
    layout: ModuleType
    pictures: ModuleType
    stands: Callable                   # shapes fixed on the field
    moves: Callable                    # named parts of its own

    def patch(self, name):
        return self.pictures.SHEET.patches[name]

    def parts(self):
        return [Part('Cabinet', shapes=cabinet(self) + head()), *bulbs(), display(), field_part(self)]

    def body(self):
        return body()

    # The corners of the whole machine, in metres.
    @property
    def bounds(self):
        return (-OUT, FRONT, 0), (OUT, HEAD_BACK, HEAD_HIGH)


# ------------------------------------------------------------------ the playfield and what stands on it


def rubber_band(points, z=.020, thick=.0036):
    """A rubber stretched around posts."""
    return tube(Look(shine=.12), [(*p, z) for p in points], thick, (.92, .90, .84), 6)


def field_walls(table):
    out = []
    for wall in table.layout.WALLS:
        if wall.stuff == 'Wood' or (wall.part and wall.part not in L.SHARED_PARTS) or wall.part == 'LoopGate':
            continue                                       # the sides are boxes, see below; what moves is a part of its own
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
    for post in table.layout.POSTS:
        if post.part:
            continue
        out.append(lathe(METAL, [(post.radius * .8, 0), (post.radius * .8, .034), (post.radius * 1.05, .035), (post.radius * 1.05, .039), (post.radius * .5, .041), (0, .041)], WHITE, 12, (*post.at, 0)))
        out.append(lathe(Look(shine=.12), [(post.radius * .7, .0155), (post.radius * 1.0, .018), (post.radius * 1.0, .022), (post.radius * .7, .0245)], (.92, .90, .84), 12, (*post.at, 0)))
    return out


def slings(table):
    """The kickers above the flippers under their plastics."""
    out = []
    for side, name in ((1, 'left sling'), (-1, 'right sling')):
        flip = (lambda p: p) if side > 0 else L.mirror
        corners = [flip(p) for p in L.SLING]
        out.append(rubber_band([*corners, corners[0]], .021))
        middle = np.mean(corners, axis=0)
        wide = [tuple(middle + (np.array(p) - middle) * 1.10) for p in corners]
        out += plate(THINGS, wide, .0425, .0450, WHITE, (.95, .60, .20), table.patch(name))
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


def bumper_bodies(table):
    out = []
    for x, y in table.layout.BUMPERS:
        out.append(lathe(PAINT, [(.034, 0), (.034, .006), (.022, .010), (.021, .044), (.030, .047), (.036, .049), (.036, .053), (.031, .056), (0, .056)], CREAM, 28, (x, y, 0)))
        out.append(lathe(METAL, [(.0365, .016), (.0375, .019), (.0375, .021), (.0365, .024), (.024, .030)], WHITE, 28, (x, y, 0)))
    return out


CARD = (.56, .55, .52)          # grey, because dark rooms make everything white under the glass shine


def apron(table):
    """The cover of the drain, with the two cards."""
    left, right, z = L.LEFT_WALL, L.RIGHT_WALL, .043
    out = plate(PAINT, [(left, 0), (right, 0), (right, .150), (right - .055, .150), (.470, .066), (.220, .066), (left + .055, .150), (left, .150)], z - .004, z, (.13, .10, .16), (.30, .24, .30))
    a, b = np.array((.218, .0665)), np.array((.472, .0665))
    out.append(quad(THINGS, (*a, 0), (*(b - a), 0), (0, -.004, z + .004), WHITE, table.patch('apron')))
    for x, name, lean in ((.030, 'rules', 0), (.510, 'prices', 0)):
        out.append(quad(THINGS, (x, .012, z + .001), (.150, 0, 0), (0, .087, .004), CARD, table.patch(name)))
    out += plate(PAINT, [(L.LANE_WALL, 0), (L.WIDTH, 0), (L.WIDTH, .07), (L.LANE_WALL, .07)], z - .004, z, (.13, .10, .16))
    return out


BACK_LAND = [*[p for p in L.ARCH if p[1] > 1.36], (.006, 1.36), (.006, 1.549), (.744, 1.549), (.744, 1.36)]


def horizon(table):
    """The land behind the arch, and the sky behind it."""
    return [*land(BACK_LAND, lambda x, y: np.full_like(x, L.SKY) + bumpy(6, .001)(x, y), table.patch('ground'), table.patch('rock'), .02, low=.0),
            quad(THINGS, (.006, 1.5485, .02), (.738, 0, 0), (0, 0, .300), WHITE, table.patch('sky wall'))]


# ------------------------------------------------------------------ rails through the air


def rails(centre, colour, start, up=None):
    """Two rails under the ball's way, ties and a spine that begins at the point ``start``. ``centre`` is where the
    ball's middle goes, ``up`` where its rails do not lie below it. Says too where the spine runs and what is beside it."""
    way = nif.unit(np.gradient(centre, axis=0))
    up = np.tile((0., 0, 1), (len(centre), 1)) if up is None else up
    up = nif.unit(up - way * (up * way).sum(1, keepdims=True))
    side = nif.unit(np.cross(way, up))
    out = []
    low, half = up * (-L.BALL * .80), .0122
    for hand in (-1, 1):
        out.append(tube(METAL, (centre + low + side * half * hand)[2:], .0020, STEEL, 7, up=up[2:].copy()))
    under = centre - up * (L.BALL + .0085)
    out.append(tube(PAINT, under[start:], .0034, colour, 8, up=up[start:].copy()))
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(centre, axis=0), axis=1))]
    for far in np.arange(gone[start], gone[-1], .017):
        k = int(np.searchsorted(gone, far))
        a, b = centre[k] + low[k] - side[k] * half, centre[k] + low[k] + side[k] * half
        out.append(tube(PAINT, [a, under[k], b], .0014, colour, 5, up=np.tile(way[k], (3, 1))))
    return out, under, side


def every(points, start, step):
    """The numbers of points along a line, one for each step."""
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    return [int(np.searchsorted(gone, far)) for far in np.arange(gone[start], gone[-1], step)]


# ------------------------------------------------------------------ what moves


IVORY = (.68, .67, .64)


def flipper(side):
    """A bat with a red rubber, lying along x from its pivot."""
    a = np.linspace(pi / 2, 3 * pi / 2, 14)
    big = [(L.FLIPPER_BASE * cos(t), L.FLIPPER_BASE * sin(t)) for t in a]
    small = [(L.FLIPPER_LENGTH - L.FLIPPER_TIP * cos(t), -L.FLIPPER_TIP * sin(t)) for t in a]
    outline = np.array([(x * side, y) for x, y in [*big, *small]])
    middle = np.array((L.FLIPPER_LENGTH / 2 * side, 0))
    out = plate(PAINT, middle + (outline - middle) * (.985, .80), .008, .036, IVORY)
    out += plate(PAINT, middle + (outline - middle) * (.93, .55), .036, .038, IVORY)
    out += plate(Look(shine=.12), outline, .013, .029, (.82, .10, .07))
    out.append(lathe(METAL, [(.009, .037), (.009, .041), (.004, .043), (0, .043)], WHITE, 16))
    return out


def ball():
    a = np.linspace(-pi / 2, pi / 2, 15)
    return [lathe(BALL, [(L.BALL * max(cos(t), 0), L.BALL * sin(t)) for t in a], (.86, .88, .92), 26)]


def target(thing, patch):
    """A plate that stands at its place and looks along y towards the player before it is turned."""
    half, high = thing.across / 2, .038
    out = [box(PAINT, (-half, 0, 0), (half, .004, high), (.30, .32, .36), edge=.0008)]
    out.append(quad(THINGS, (-half + .001, -.0003, .001), (2 * half - .002, 0, 0), (0, 0, high - .002), WHITE, patch))
    return Part(thing.part, (*thing.at, 0), 0, [moved(s, turn=thing.faces + 90) for s in out])


def targets(table):
    return [target(t, table.patch(t.picture)) for t in table.layout.TARGETS]


def spinner(at, patch):
    """The spinner: a plate on a wire, turning about x."""
    left, top, right, low = patch
    front = quad(THINGS, (-.024, -.0008, -.016), (.048, 0, 0), (0, 0, .032), WHITE, (left, top, right, low))
    back = quad(THINGS, (.024, .0008, -.016), (-.048, 0, 0), (0, 0, .032), WHITE, (left, top, right, low))
    return Part('Spinner', (*at, .028), 0, [front, back, tube(METAL, [(-.029, 0, 0), (.029, 0, 0)], .0011)])


def loop_gate():
    a, b = next(w.points for w in L.UPPER_WALLS if w.part == 'LoopGate')
    return Part('LoopGate', (0, 0, 0), 0, [tube(METAL, [(*a, .002), (*a, .030), (*b, .030), (*b, .002)], .0014)])


def lamps(table):
    out = []
    for number, lamp in enumerate(table.layout.LAMPS):
        half = paint.LAMP_REACH * lamp.size / 2
        x, y = number % 8 / 8, number // 8 / 8
        out.append(Part(f'Lamp{number:02d}', (0, 0, 0), 0, [quad(LAMP, (lamp.at[0] - half, lamp.at[1] - half, .0007), (2 * half, 0, 0), (0, 2 * half, 0), WHITE, (x, y, x + 1 / 8, y + 1 / 8))], hidden=True))
    return Part('Lamps', parts=out)


def glow_patch(name):
    number = 63 - paint.GLOWS.index(name)
    x, y = number % 8 / 8, number // 8 / 8
    return x, y, x + 1 / 8, y + 1 / 8


def flat_glow(name, at, half, colour='amber', z=.0011, hidden=True):
    return Part(name, (0, 0, 0), 0, [quad(LAMP, (at[0] - half, at[1] - half, z), (2 * half, 0, 0), (0, 2 * half, 0), WHITE, glow_patch(colour))], hidden=hidden)


def glows(table):
    """Light on the wood when something kicks."""
    out = [flat_glow(f'BumperGlow{k + 1}', at, .085) for k, at in enumerate(table.layout.BUMPERS)]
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


KNOB = [(0, .040), (.010, .039), (.0145, .033), (.0145, .026), (.009, .018), (.0055, .010), (.0055, 0)]
BALLS = 6


def field_part(table):
    whole = Part('Field', (-L.WIDTH / 2, 0, FIELD_HIGH), L.SLOPE)
    whole.shapes = [quad(FIELD, (0, 0, 0), (L.WIDTH, 0, 0), (0, L.LENGTH, 0))]
    whole.shapes += field_walls(table) + slings(table) + lanes() + bumper_bodies(table) + apron(table) + table.stands()
    # The spring of the plunger.
    a = np.linspace(0, 2 * pi * 9, 150)
    whole.shapes.append(tube(METAL, np.c_[L.SHOOTER + .0065 * np.cos(a), .072 + .026 * a / a[-1], .0185 + .0065 * np.sin(a)], .0011, STEEL, 5))
    whole.parts = [Part('FlipperLeft', (*L.FLIPPER_PIVOT, 0), 0, flipper(1)), Part('FlipperRight', (*L.mirror(L.FLIPPER_PIVOT), 0), 0, flipper(-1)),
                   *(Part(f'Ball{k}', (0, 0, 0), 0, ball(), hidden=True) for k in range(BALLS)), *targets(table), loop_gate(), *table.moves(), lamps(table), *glows(table), sprites(),
                   *(Part(f'Miniature{k:02d}', keeps=True) for k in range(len(table.layout.MINIATURES))),
                   Part('Plunger', (L.SHOOTER, 0, .0185), 0, [tube(METAL, [(0, -.125, 0), (0, .104, 0)], .0040, STEEL, 10), moved(lathe(PAINT, KNOB, (.05, .05, .06), 18), (0, -.105, 0), lean=90),
                                                                moved(lathe(Look(shine=.1), [(0, -.106), (.0055, -.106), (.0055, -.098), (0, -.098)], RUBBER, 12), lean=90)])]
    return whole

# ------------------------------------------------------------------ the cabinet

FIELD_HIGH = .80              # the front of the playfield above the floor
OUT = L.WIDTH / 2 + .022      # half the cabinet
FRONT, BACK = -.070, 1.600
RAIL_FRONT, RAIL_BACK = FIELD_HIGH + .115, FIELD_HIGH + .175 + .36
HEAD_FRONT, HEAD_BACK, HEAD_LOW, HEAD_HIGH = 1.570, 1.760, RAIL_BACK - .02, 2.02


def cabinet(table):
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
    out.append(quad(THINGS, (-.17, FRONT - .003, .45), (.34, 0, 0), (0, 0, .34), WHITE, table.patch('coin door')))
    for z in (.435, .845):
        out.append(tube(PAINT, [(-OUT, FRONT - .003, z), (OUT, FRONT - .003, z)], .0035, (.90, .62, .20), 6))
    out.append(box(PAINT, (-OUT, FRONT, .42), (OUT, BACK, .50), (.08, .05, .07)))
    out.append(box(PAINT, (-OUT, BACK - .015, .50), (OUT, BACK, RAIL_BACK), (.08, .05, .07)))
    out.append(box(METAL, (-OUT - .006, FRONT - .014, RAIL_FRONT - .020), (OUT + .006, FRONT + .045, RAIL_FRONT + .008), STEEL, edge=.005))
    # The button that starts a game, and the plate the plunger comes through.
    ring = lathe(METAL, [(.021, 0), (.021, .006), (.016, .008)], STEEL, 22)
    out.append(moved(ring, (-.29, FRONT - .001, .845 - .03), lean=90))
    out.append(quad(THINGS, (-.305, FRONT - .0075, .80), (.030, 0, 0), (0, 0, .030), WHITE, table.patch('start')))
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


def bulbs_at(row, column, front):
    """Two chains of small lamps that take turns, and the same lamps dark. ``row`` and ``column``: places as x and height, two
    by two."""
    dome = [(.0062, 0), (.0058, .003), (.0035, .0056), (0, .0066)]
    parts = []
    for turn in range(2):
        lit = [p for k, p in enumerate(row) if k // 2 % 2 == turn] + [p for k, p in enumerate(column) if (k // 2 + 1) % 2 == turn]
        parts.append(Part(f'Bulbs{turn + 1}', shapes=[moved(lathe(Look(bright=True), dome, (1, .78, .36), 8), (x, front, z), lean=90) for x, z in lit]))
    dark = [moved(lathe(PAINT, dome, (.45, .30, .16), 8), (x, front + .0005, z), lean=90) for x, z in (*row, *column)]
    return [Part('BulbsOff', shapes=dark), *parts]


def bulbs():
    """Around the glass."""
    x = OUT - .003
    row = [(-x + 2 * x * k / 25, z) for k in range(26) for z in (HEAD_HIGH - .015, HEAD_LOW + .180)]
    column = [(side * x, HEAD_LOW + .180 + (HEAD_HIGH - HEAD_LOW - .195) * k / 15) for k in range(1, 15) for side in (-1, 1)]
    return bulbs_at(row, column, HEAD_FRONT - .008)


CELLS, DIGITS = 16, 12


def display(front=HEAD_FRONT + .008, base=HEAD_LOW + .026, wide=.560):
    """Two rows of small lamps: every place holds every letter, and the plugin shows one of them. ``base`` is the height of its foot."""

    def row(name, count, low, share):
        cell = wide / count
        high = cell * share * paint.GLYPH[1] / paint.GLYPH[0]
        cells = []
        for k in range(count):
            left = -wide / 2 + cell * (k + (1 - share) / 2)
            letters = []
            for number, letter in enumerate(paint.LETTERS):
                u, w = number % 10 * paint.GLYPH[0] / 1024, number // 10 * paint.GLYPH[1] / 1024
                letters.append(Part(f'{name}{k:02d}{number:02d}', shapes=[quad(LETTER, (left, front, low), (cell * share, 0, 0), (0, 0, high), WHITE, (u, w, u + paint.GLYPH[0] / 1024, w + paint.GLYPH[1] / 1024))], hidden=number > 0))
            cells.append(Part(f'{name}{k:02d}', parts=letters))
        return Part(name, parts=cells), high
    score, high = row('Score', DIGITS, base, 1.0)
    line, _ = row('Line', CELLS, base + high + .010, 1.0)
    low, top = base - .016, base + high + .009          # a picture covers the large figure and ends below the small line
    tall = top - low
    across = tall * paint.SCREEN[0] / paint.SCREEN[1]
    screens = [Part(f'Screen{k + 1}', shapes=[quad(SCREEN, (-across / 2, front - .001, low), (across, 0, 0), (0, 0, tall), WHITE, (0, k * 256 / 2048, 1, (k * 256 + paint.SCREEN[1] * 8) / 2048))], hidden=True) for k in range(8)]
    return Part('Display', parts=[line, score, Part('Screens', parts=screens)])

# ------------------------------------------------------------------ the whole


def body():
    """What stops people: the cabinet up to its glass, its legs' room and the head. The game offers to play where a look meets this."""
    cabinet_ = box(PAINT, (-OUT, FRONT, 0), (OUT, BACK, RAIL_FRONT))
    cabinet_.v[(cabinet_.v[:, 1] == BACK) & (cabinet_.v[:, 2] == RAIL_FRONT), 2] = RAIL_BACK
    blocks = [cabinet_, box(PAINT, (-OUT, HEAD_FRONT, .4), (OUT, HEAD_BACK, HEAD_HIGH))]
    whole = merged(blocks)[0]
    return whole.v * U, whole.t

