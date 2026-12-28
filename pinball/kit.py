"""What every pinball table of the Funhouse shares: its size, the flippers, slings, side lanes, arch and shooter lane, and
how a table is described. A table's own layout.py takes these and adds what stands in its middle.

python kit.py        writes table_sizes.hpp and the table_data.hpp of every table anew

Everything is in metres on the playfield: x to the right, y away from the player, z up from the wood. The surface leans
by SLOPE towards the player. The left and right halves mirror each other around the middle between the flippers.
"""
import importlib
from dataclasses import dataclass, field
from math import atan2, cos, degrees, radians, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLES = ('funhouse', 'night_haul')           # the folders; plugin.cpp and build.py go by the same order

UNITS = 70.0              # game units to the metre
SLOPE = 6.5               # degrees
WIDTH, LENGTH = 0.75, 1.55
BALL = 0.0185             # radius
MIDDLE = 0.345            # between the flippers; the shooter lane lies to the right of the mirrored part

LEFT_WALL, RIGHT_WALL = 0.005, 0.685
LANE_WALL = 0.690         # between the playfield and the shooter lane
SHOOTER = 0.7175          # the middle of the shooter lane
OUTER = 0.745
BALL_REST = 0.125         # where the ball waits for the plunger
DRAIN = 0.075

FLIPPER_PIVOT = (0.217, 0.235)
FLIPPER_LENGTH = 0.111
FLIPPER_BASE, FLIPPER_TIP = 0.0165, 0.0105        # radii
FLIPPER_REST, FLIPPER_UP = -35.0, 25.0            # degrees, for the left one

ROOF, SKY = 0.046, 0.031  # the ground of the islands, which a ball rolls under, and of the land behind the arch


def mirror(point):
    return (2 * MIDDLE - point[0], *point[1:])


def mirrored(points):
    return [mirror(p) for p in points]


def ellipse(middle, wide, high, start, end, steps):
    angles = [radians(start + (end - start) * k / steps) for k in range(steps + 1)]
    return [(middle[0] + wide * cos(a), middle[1] + high * sin(a)) for a in angles]


def towards(at, aim):
    """The turn of an arrow at one place that points to another."""
    return degrees(atan2(at[0] - aim[0], aim[1] - at[1]))


# ------------------------------------------------------------------ what a table is made of


@dataclass
class Wall:
    """A line the ball bounces off. ``part`` names something that can be there or not, or that wants to know of a hit."""
    name: str
    points: list
    stuff: str = 'Steel'          # Steel, Rubber or Wood
    part: str = ''
    one_way: bool = False         # stops only a ball on the left of its direction
    height: float = 0.040


@dataclass
class Post:
    name: str
    at: tuple
    radius: float
    part: str = ''                # a post with a part kicks the ball away


@dataclass
class Zone:
    """A place that notices a ball: a round spot on the wood. ``holds`` is Hidden or Seen for a hole that keeps it."""
    name: str
    at: tuple
    radius: float
    holds: str = 'No'


@dataclass
class Target:
    """A plate the ball hits. ``across`` is its width, ``faces`` the way it looks, in degrees."""
    name: str
    at: tuple
    across: float
    faces: float
    part: str = field(default='')
    picture: str = ''             # on the sheet of small things
    drops: bool = False


@dataclass
class Lamp:
    name: str
    at: tuple
    shape: str               # round, arrow, box
    colour: tuple
    size: float = 0.013
    turn: float = 0.0        # degrees; an arrow with 0 points away from the player
    says: str = ''
    beside: bool = False     # its words stand beside it and not on it


@dataclass
class Miniature:
    """One of New Vegas's own models, named here and never copied: the game loads it from the player's own files.

    ``high`` is how tall it stands on the table, ``box`` the model's own low and high corner in game units.
    ``mover`` names those that the plugin moves."""
    model: str
    at: tuple
    high: float
    box: tuple
    turn: float = 0.0        # degrees, seen from above, against the clock
    mover: str = ''
    middle: bool = False     # ``at`` is its middle instead of the ground under it

    @property
    def scale(self):
        return self.high * UNITS / (self.box[1][2] - self.box[0][2])

    @property
    def place(self):
        """Where the model's own zero lies, in metres on the table."""
        low, high = self.box
        c, s = cos(radians(self.turn)), sin(radians(self.turn))
        x, y = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
        z = (low[2] + high[2]) / 2 if self.middle else low[2]
        k = self.scale / UNITS
        return self.at[0] - (x * c - y * s) * k, self.at[1] - (x * s + y * c) * k, self.at[2] - z * k


@dataclass
class Rail:
    """A way through the air that takes a ball at its first point. ``lift`` are the two points a chain pulls between."""
    points: list
    lift: tuple
    half: float = 0.036      # half the width of the way in
    dense: int = 12

    @property
    def track(self):
        return smooth(self.points, self.dense)


def smooth(points, dense=12):
    """A curve through all points that keeps an even pace (centripetal Catmull-Rom)."""
    def between(a, b, u, v, w):
        return tuple(p + (q - p) * (w - u) / (v - u) for p, q in zip(a, b))
    first = tuple(2 * a - b for a, b in zip(points[0], points[1]))
    last = tuple(2 * a - b for a, b in zip(points[-1], points[-2]))
    whole, out = [first, *points, last], []
    for k in range(1, len(whole) - 2):
        p = whole[k - 1:k + 3]
        t = [0.0]
        for a, b in zip(p, p[1:]):
            t.append(t[-1] + sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.25)
        for step in range(dense):
            w = t[1] + (t[2] - t[1]) * step / dense
            a, b, c = (between(p[i], p[i + 1], t[i], t[i + 1], w) for i in range(3))
            d, e = between(a, b, t[0], t[2], w), between(b, c, t[1], t[3], w)
            out.append(between(d, e, t[1], t[2], w))
    return [*out, tuple(points[-1])]


# ------------------------------------------------------------------ the bottom of every table: flippers, slings, lanes

GUIDE = [(0.068, 0.478), (0.068, 0.3605), (0.199, 0.2690)]     # its slope runs on, without a step, into the resting flipper
SLING = [(0.137, 0.482), (0.137, 0.393), (0.203, 0.347)]

LOWER_WALLS = [
    Wall('left wall', [(LEFT_WALL, 0.0), (LEFT_WALL, 1.170)], 'Wood'),
    Wall('right wall', [(RIGHT_WALL, 1.170), (RIGHT_WALL, 0.0)], 'Wood'),
    Wall('shooter lane inside', [(LANE_WALL, 0.0), (LANE_WALL, 1.170)], 'Wood'),
    Wall('shooter lane outside', [(OUTER, 1.170), (OUTER, 0.0)], 'Wood'),
    Wall('left guide', GUIDE),
    Wall('right guide', mirrored(GUIDE)),
    Wall('left sling back', SLING, 'Rubber'),
    Wall('right sling back', mirrored(SLING), 'Rubber'),
    Wall('left sling', [SLING[2], SLING[0]], 'Rubber', part='LeftSling'),
    Wall('right sling', [mirror(SLING[0]), mirror(SLING[2])], 'Rubber', part='RightSling'),
]

# ------------------------------------------------------------------ the top of every table: the arch and three lanes

ARCH_MIDDLE, ARCH_WIDE, ARCH_HIGH = (0.375, 1.170), 0.370, 0.270
ARCH = ellipse(ARCH_MIDDLE, ARCH_WIDE, ARCH_HIGH, 0, 180, 40)
INNER_LEFT = [(0.068, 1.215), (0.076, 1.262), (0.100, 1.306), (0.140, 1.342), (0.205, 1.372)]
LANE_DIVIDERS = [0.210, 0.300, 0.390, 0.480]
LANE_LOW, LANE_HIGH = 1.305, 1.372

UPPER_WALLS = [
    Wall('arch', ARCH),
    Wall('inner arch left', INNER_LEFT),
    Wall('inner arch right', mirrored(INNER_LEFT)),
    # Whatever comes down on the right is led past the shooter lane; whatever comes out of the lane passes.
    Wall('shooter gate', [(LANE_WALL - 0.002, 1.182), (OUTER - 0.004, 1.262)], part='ShooterGate', one_way=True),
    # Closed for a plunged ball, so that it falls into the top lanes; open for a ball that comes round from a flipper.
    Wall('loop gate', [(0.207, 1.374), (0.200, 1.408)], 'Rubber', part='LoopGate'),
    *(Wall(f'lane divider {number}', [(x, LANE_LOW), (x, LANE_HIGH)], height=0.030) for number, x in enumerate(LANE_DIVIDERS)),
]

# The right loop's lane ends right above the outer lane, which would swallow every slow ball. A slanted rubber throws it back.
THROW = Wall('right throw', [(RIGHT_WALL, 0.570), (0.660, 0.530), (RIGHT_WALL, 0.505)], 'Rubber')

BUMPER = 0.036            # radius of what the ball touches

POSTS = [
    Post('left guide top', GUIDE[0], 0.0045), Post('right guide top', mirror(GUIDE[0]), 0.0045),
    *(Post(f'left sling {k}', at, 0.006) for k, at in enumerate(SLING)),
    *(Post(f'right sling {k}', mirror(at), 0.006) for k, at in enumerate(SLING)),
    *(Post(f'lane {k} {end}', (x, y), 0.0045) for k, x in enumerate(LANE_DIVIDERS) for end, y in (('low', LANE_LOW), ('high', LANE_HIGH))),
    Post('left loop post', (0.068, 0.725), 0.0045), Post('right loop post', (0.622, 0.725), 0.0045),
]



def bumpers(places):
    return [Post(f'bumper {k + 1}', at, BUMPER, part=f'Bumper{k + 1}') for k, at in enumerate(places)]


ZONES = [
    *(Zone(f'TopLane{k + 1}', ((LANE_DIVIDERS[k] + LANE_DIVIDERS[k + 1]) / 2, 1.338), 0.014) for k in range(3)),
    Zone('LeftOutlane', (0.0365, 0.390), 0.018), Zone('LeftInlane', (0.1025, 0.420), 0.018),
    Zone('RightInlane', mirror((0.1025, 0.420)), 0.018), Zone('RightOutlane', mirror((0.0365, 0.390)), 0.018),
    Zone('LeftLoop', (0.0365, 0.900), 0.018), Zone('RightLoop', mirror((0.0365, 0.900)), 0.018),
    Zone('Kickback', (0.0365, 0.215), 0.020),
    Zone('ShooterTop', (SHOOTER, 1.150), 0.020),
]

# ------------------------------------------------------------------ the lamps every table has

AMBER, RED, BLUE, GREEN, WHITE, PINK = (1.0, .62, .12), (1.0, .16, .08), (.18, .55, 1.0), (.25, 1.0, .30), (1.0, .94, .80), (1.0, .30, .62)


def shared_lamps(lanes, combo=(0.510, 0.700), extra=(0.180, 0.700)):
    """``lanes`` are the three letters of the top lanes."""
    return [
        *(Lamp(f'TopLane{k + 1}', ((LANE_DIVIDERS[k] + LANE_DIVIDERS[k + 1]) / 2, 1.300), 'round', AMBER, 0.014, says=lanes[k]) for k in range(3)),
        Lamp('LeftLoop', (0.047, 0.690), 'arrow', BLUE, 0.020, 8), Lamp('RightLoop', mirror((0.047, 0.690)), 'arrow', BLUE, 0.020, -8),
        Lamp('Kickback', (0.0365, 0.330), 'arrow', GREEN, 0.017), Lamp('LeftInlane', (0.1025, 0.375), 'round', AMBER, 0.011),
        Lamp('RightInlane', mirror((0.1025, 0.375)), 'round', AMBER, 0.011), Lamp('RightOutlane', mirror((0.0365, 0.330)), 'round', RED, 0.012),
        Lamp('ShootAgain', (MIDDLE, 0.135), 'round', AMBER, 0.017, says='SHOOT AGAIN'),
        *(Lamp(f'Bonus{n}', (MIDDLE + 0.040 * (k - 2), 0.400 - 0.006 * abs(k - 2)), 'round', PINK, 0.0110, says=f'{n}X') for k, n in enumerate((2, 3, 4, 5, 6))),
        Lamp('DoubleScore', (MIDDLE, 0.330), 'round', RED, 0.0165, says='2X'),
        Lamp('ExtraBall', extra, 'round', PINK, 0.0125, says='EXTRA BALL'),
        Lamp('Combo', combo, 'round', GREEN, 0.0125, says='COMBO'),
    ]


# ------------------------------------------------------------------ the headers for the physics

# layout.hpp counts these in the same order. A table's own names follow them.
SHARED_PARTS = ('LeftSling', 'RightSling', 'ShooterGate', 'LoopGate', 'Bumper1', 'Bumper2', 'Bumper3')
SHARED_SCREENS = ('Title', 'Tilt')


def number(value):
    return f'{value:.5f}f'


def pair(point):
    return '{' + ', '.join(number(v) for v in point) + '}'


def target_line(target):
    along = radians(target.faces + 90)
    half = target.across / 2
    a = (target.at[0] - half * cos(along), target.at[1] - half * sin(along))
    b = (target.at[0] + half * cos(along), target.at[1] + half * sin(along))
    return a, b


def parts(table):
    """Everything that can move, vanish or be hit, in one list."""
    names = [*SHARED_PARTS, *(thing.part for thing in (*table.POSTS, *table.TARGETS, *table.WALLS) if thing.part)]
    return list(dict.fromkeys(names))


def sizes_header():
    constants = dict(Slope=SLOPE, Width=WIDTH, Length=LENGTH, BallRadius=BALL, Drain=DRAIN, ShooterX=SHOOTER, BallRest=BALL_REST, LaneWall=LANE_WALL,
                     LeftPivotX=FLIPPER_PIVOT[0], PivotY=FLIPPER_PIVOT[1], RightPivotX=mirror(FLIPPER_PIVOT)[0],
                     FlipperLength=FLIPPER_LENGTH, FlipperBase=FLIPPER_BASE, FlipperTip=FLIPPER_TIP, FlipperRest=FLIPPER_REST, FlipperUp=FLIPPER_UP)
    return '\n'.join(['// Made by kit.py. Change the tables there.', '#pragma once', '', 'namespace pinball::data {', '',
                      *(f'constexpr float {name} = {number(value)};' for name, value in constants.items()), '', '}', ''])


def table_header(folder, table):
    """The walls, holes and lamps of one table, for the program."""
    lines = [f'// Made by kit.py from {folder}/layout.py. Change the table there.', '#pragma once', '#include "../layout.hpp"', '', f'namespace pinball::{folder} {{', '']
    lines += ['enum class Part { None, ' + ', '.join(parts(table)) + ', Count };', '']
    lines += ['enum class Zone { ' + ', '.join(z.name for z in table.ZONES) + ', Count };', '']
    lines += ['enum class Lamp { ' + ', '.join(l.name for l in table.LAMPS) + ', Count };', '']
    lines += ['enum class Picture { None, ' + ', '.join(table.SCREENS) + ', Count };', '']
    lines.append('constexpr data::Line Lines[] = {')
    for wall in table.WALLS:
        for a, b in zip(wall.points, wall.points[1:]):
            lines.append(f'    {{{pair(a)}, {pair(b)}, data::Stuff::{wall.stuff}, int(Part::{wall.part or "None"}), {str(wall.one_way).lower()}}},  // {wall.name}')
    for target in table.TARGETS:
        a, b = target_line(target)
        lines.append(f'    {{{pair(a)}, {pair(b)}, data::Stuff::Rubber, int(Part::{target.part}), false}},  // {target.name}')
    lines += ['};', '', 'constexpr data::Round Rounds[] = {']
    lines += [f'    {{{pair(post.at)}, {number(post.radius)}, int(Part::{post.part or "None"})}},  // {post.name}' for post in table.POSTS]
    lines += ['};', '', 'constexpr data::Place Places[] = {  // in the order of Zone']
    lines += [f'    {{{pair(zone.at)}, {number(zone.radius)}, data::Holds::{zone.holds}}},  // {zone.name}' for zone in table.ZONES]
    lines += ['};', '', 'constexpr data::Spot Track[] = {']
    lines += [f'    {pair(spot)},' for spot in table.RAIL.track]
    start = table.RAIL.points[0]
    rail = f'{{Track, {number(start[0])}, {number(start[1])}, {number(table.RAIL.half)}, {table.RAIL.lift[0] * table.RAIL.dense}, {table.RAIL.lift[1] * table.RAIL.dense}}}'
    lines += ['};', '', f'constexpr data::Layout Layout{{Lines, Rounds, Places, {rail}, int(Lamp::Count)}};', '', '}', '']
    return '\n'.join(lines)


def main():
    (HERE / 'table_sizes.hpp').write_text(sizes_header(), encoding='utf-8')
    for folder in TABLES:
        table = importlib.import_module(f'{folder}.layout')
        (HERE / folder / 'table_data.hpp').write_text(table_header(folder, table), encoding='utf-8')
        track = table.RAIL.track
        length = sum(sum((a - b) ** 2 for a, b in zip(p, q)) ** 0.5 for p, q in zip(track, track[1:]))
        print(f'{folder}: {len(table.WALLS)} walls, {len(table.POSTS)} posts, {len(table.ZONES)} zones, {len(table.LAMPS)} lamps, rail {length:.2f} m')


if __name__ == '__main__':
    main()
