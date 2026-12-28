"""The one description of the table. The physics (table_data.hpp) and the models are both made from it.

python layout.py        writes table_data.hpp anew

Everything is in metres on the playfield: x to the right, y away from the player, z up from the wood. The surface leans
by SLOPE towards the player. The left and right halves mirror each other around the middle between the flippers.
"""
from dataclasses import dataclass, field
from math import cos, pi, radians, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent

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


def mirror(point):
    return (2 * MIDDLE - point[0], *point[1:])


def mirrored(points):
    return [mirror(p) for p in points]


def ellipse(middle, wide, high, start, end, steps):
    angles = [radians(start + (end - start) * k / steps) for k in range(steps + 1)]
    return [(middle[0] + wide * cos(a), middle[1] + high * sin(a)) for a in angles]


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
    part: str = ''


@dataclass
class Zone:
    """A place that notices a ball: a round spot on the wood."""
    name: str
    at: tuple
    radius: float


@dataclass
class Target:
    """A plate the ball hits. ``across`` is its width, ``faces`` the way it looks, in degrees."""
    name: str
    at: tuple
    across: float
    faces: float
    part: str = field(default='')


# ------------------------------------------------------------------ the bottom: flippers, slings, lanes

GUIDE = [(0.068, 0.478), (0.068, 0.3605), (0.199, 0.2690)]     # its slope runs on, without a step, into the resting flipper
SLING = [(0.137, 0.482), (0.137, 0.393), (0.203, 0.347)]

WALLS = [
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

# ------------------------------------------------------------------ the top: the arch, the lanes, the bumpers

ARCH_MIDDLE, ARCH_WIDE, ARCH_HIGH = (0.375, 1.170), 0.370, 0.270
ARCH = ellipse(ARCH_MIDDLE, ARCH_WIDE, ARCH_HIGH, 0, 180, 40)
INNER_LEFT = [(0.068, 1.215), (0.076, 1.262), (0.100, 1.306), (0.140, 1.342), (0.205, 1.372)]
LANE_DIVIDERS = [0.210, 0.300, 0.390, 0.480]
LANE_LOW, LANE_HIGH = 1.305, 1.372

WALLS += [
    Wall('arch', ARCH),
    Wall('inner arch left', INNER_LEFT),
    Wall('inner arch right', mirrored(INNER_LEFT)),
    # Whatever comes down on the right is led past the shooter lane; whatever comes out of the lane passes.
    Wall('shooter gate', [(LANE_WALL - 0.002, 1.182), (OUTER - 0.004, 1.262)], part='ShooterGate', one_way=True),
    # Closed for a plunged ball, so that it falls into the top lanes; open for a ball that comes round from a flipper.
    Wall('loop gate', [(0.207, 1.374), (0.200, 1.408)], 'Rubber', part='LoopGate'),
]
for number, x in enumerate(LANE_DIVIDERS):
    WALLS.append(Wall(f'lane divider {number}', [(x, LANE_LOW), (x, LANE_HIGH)], height=0.030))

BUMPER = 0.036            # radius of what the ball touches
BUMPERS = [(0.190, 1.195), (0.415, 1.215), (0.300, 1.175)]

# The loop's lane ends right above the outer lane, which would swallow every slow ball. A slanted rubber throws it back.
THROW = [(RIGHT_WALL, 0.570), (0.660, 0.530), (RIGHT_WALL, 0.505)]
WALLS.append(Wall('right throw', THROW, 'Rubber'))

# ------------------------------------------------------------------ the middle: Dinky, El Diablo, the vault, the mill, REPCON

MOUTH = 0.862             # where the two holes begin
DINKY = (0.1165, 0.885)
REPCON = (0.5775, 0.885)
VAULT = (0.3575, 1.055)   # a ball that passes the door is caught
VAULT_DOOR, VAULT_BACK = 1.012, 1.066
COASTER_IN = (0.229, 0.846)
COASTER_WIDE = 0.036      # half the width of the way in
MILL = (0.4785, 0.955)    # the spinner in the lane to the bumpers

LEFT_ISLAND = [(0.068, 0.725), (0.068, 1.045), (0.330, 1.118), (0.450, 1.078)]
RIGHT_ISLAND = [(0.507, 1.078), (0.532, 1.094), (0.622, 1.045), (0.622, 0.725)]

WALLS += [
    Wall('left loop guide', LEFT_ISLAND[:2]),
    Wall('left island top', LEFT_ISLAND[1:], 'Rubber'),
    Wall('right island top', RIGHT_ISLAND[:3], 'Rubber'),
    Wall('right loop guide', RIGHT_ISLAND[2:]),
    # Dinky's hole.
    Wall('dinky left', [(0.068, 0.785), (0.086, MOUTH), (0.086, 0.915), (0.147, 0.915), (0.147, MOUTH)]),
    Wall('dinky right', [(0.147, MOUTH), (0.153, 0.846)], 'Rubber'),
    # The way up onto the coaster: the rail takes the ball between the posts.
    Wall('coaster way in', [(0.186, 0.846), (0.194, 0.905), (0.264, 0.905), (0.272, 0.836)]),
    # The vault, behind the three Securitrons.
    Wall('vault', [(0.272, 0.836), (0.281, 0.925), (0.281, VAULT_BACK), (0.434, VAULT_BACK), (0.434, 0.925), (0.450, 0.870), (0.450, 1.078)]),
    Wall('vault door', [(0.281, VAULT_DOOR), (0.434, VAULT_DOOR)], part='VaultDoor'),
    # The lane past the windmill, then REPCON's launch hole.
    Wall('mill right', [(0.507, 1.078), (0.507, 0.862)]),
    Wall('repcon left', [(0.543, 0.846), (0.548, MOUTH), (0.548, 0.915), (0.607, 0.915), (0.607, MOUTH), (0.622, 0.785)]),
]

POSTS = [
    *(Post(f'bumper {k + 1}', at, BUMPER, part=f'Bumper{k + 1}') for k, at in enumerate(BUMPERS)),
    Post('left guide top', GUIDE[0], 0.0045), Post('right guide top', mirror(GUIDE[0]), 0.0045),
    *(Post(f'left sling {k}', at, 0.006) for k, at in enumerate(SLING)),
    *(Post(f'right sling {k}', mirror(at), 0.006) for k, at in enumerate(SLING)),
    *(Post(f'lane {k} {end}', (x, y), 0.0045) for k, x in enumerate(LANE_DIVIDERS) for end, y in (('low', LANE_LOW), ('high', LANE_HIGH))),
    Post('left loop post', (0.068, 0.725), 0.0045), Post('right loop post', (0.622, 0.725), 0.0045),
    Post('coaster post left', (0.186, 0.846), 0.0045), Post('coaster post right', (0.272, 0.836), 0.0050),
    Post('mill post left', (0.450, 0.870), 0.0045), Post('mill post right', (0.507, 0.862), 0.0045),
    Post('repcon post', (0.543, 0.846), 0.0040),
]

SECURITRONS = [Target(f'securitron {k + 1}', (0.3095 + 0.048 * k, 0.930), 0.043, -90, f'Securitron{k + 1}') for k in range(3)]
STANDUPS = [
    Target('nuka n', (0.0115, 0.660), 0.036, -4, 'NukaN'),
    Target('nuka u', (0.0115, 0.605), 0.036, 4, 'NukaU'),
    Target('nuka k', (0.6785, 0.605), 0.036, 176, 'NukaK'),
    Target('nuka a', (0.6785, 0.660), 0.036, 184, 'NukaA'),
    Target('mirror left', (0.1695, 0.8420), 0.029, -90, 'MirrorLeft'),
    Target('mirror right', (0.5250, 0.8500), 0.032, -90, 'MirrorRight'),
]

ZONES = [
    *(Zone(f'TopLane{k + 1}', ((LANE_DIVIDERS[k] + LANE_DIVIDERS[k + 1]) / 2, 1.338), 0.014) for k in range(3)),
    Zone('LeftOutlane', (0.0365, 0.390), 0.018), Zone('LeftInlane', (0.1025, 0.420), 0.018),
    Zone('RightInlane', mirror((0.1025, 0.420)), 0.018), Zone('RightOutlane', mirror((0.0365, 0.390)), 0.018),
    Zone('LeftLoop', (0.0365, 0.900), 0.018), Zone('RightLoop', mirror((0.0365, 0.900)), 0.018),
    Zone('Kickback', (0.0365, 0.215), 0.020),
    Zone('Dinky', DINKY, 0.016), Zone('Repcon', REPCON, 0.016), Zone('Vault', VAULT, 0.055),
    Zone('Mill', MILL, 0.012),
    Zone('ShooterTop', (SHOOTER, 1.150), 0.020),
]

# ------------------------------------------------------------------ El Diablo


def loop(start, end, floor, radius, middle, steps=16):
    """A loop in the upright plane, ridden towards the player. ``start`` and ``end`` are its two places across."""
    turns = [2 * pi * k / steps for k in range(1, steps)]
    return [(start + (end - start) * a / (2 * pi), middle - radius * sin(a), floor + radius * (1 - cos(a))) for a in turns]


# The middle of the ball less its radius, so that a rail lying on the wood has height 0.
COASTER = [
    (0.229, 0.846, 0.000), (0.229, 0.890, 0.010), (0.229, 0.950, 0.042), (0.231, 1.020, 0.086),
    (0.255, 1.110, 0.132), (0.325, 1.205, 0.172), (0.420, 1.295, 0.212), (0.515, 1.380, 0.250), (0.585, 1.440, 0.268),
    (0.622, 1.486, 0.268), (0.600, 1.518, 0.262), (0.540, 1.526, 0.245),
    (0.440, 1.527, 0.205), (0.345, 1.527, 0.172), (0.240, 1.526, 0.136), (0.140, 1.516, 0.112),
    (0.070, 1.478, 0.104), (0.040, 1.410, 0.108), (0.034, 1.320, 0.130), (0.033, 1.225, 0.156), (0.033, 1.130, 0.150),
    (0.032, 1.040, 0.112), (0.031, 0.950, 0.084), (0.030, 0.880, 0.078),
    *loop(0.030, 0.068, 0.078, 0.066, 0.860),
    (0.068, 0.840, 0.078), (0.069, 0.770, 0.077), (0.073, 0.700, 0.073), (0.085, 0.630, 0.066), (0.098, 0.570, 0.056), (0.1025, 0.520, 0.044),
]
LIFT = (3, 8)             # the chain pulls between these two points of the coaster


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


DENSE = 12
TRACK = smooth(COASTER, DENSE)

# ------------------------------------------------------------------ lamps in the wood: name, place, shape, colour, turn

AMBER, RED, BLUE, GREEN, WHITE, PINK = (1.0, .62, .12), (1.0, .16, .08), (.18, .55, 1.0), (.25, 1.0, .30), (1.0, .94, .80), (1.0, .30, .62)


@dataclass
class Lamp:
    name: str
    at: tuple
    shape: str               # round, arrow, box
    colour: tuple
    size: float = 0.013
    turn: float = 0.0        # degrees; an arrow with 0 points away from the player
    says: str = ''


def towards(at, aim):
    from math import atan2, degrees
    return degrees(atan2(at[0] - aim[0], aim[1] - at[1]))


LAMPS = [
    *(Lamp(f'TopLane{k + 1}', ((LANE_DIVIDERS[k] + LANE_DIVIDERS[k + 1]) / 2, 1.300), 'round', AMBER, 0.014, says='NEW'[k]) for k in range(3)),
    Lamp('LeftLoop', (0.047, 0.690), 'arrow', BLUE, 0.020, 8),
    Lamp('Dinky', (0.140, 0.775), 'arrow', GREEN, 0.020, towards((0.140, 0.775), DINKY)),
    Lamp('Coaster', (0.240, 0.755), 'arrow', RED, 0.022, towards((0.240, 0.755), COASTER_IN)),
    Lamp('Vault', (0.3575, 0.835), 'arrow', AMBER, 0.022),
    Lamp('Mill', (0.470, 0.795), 'arrow', WHITE, 0.020, -4),
    Lamp('Repcon', (0.560, 0.775), 'arrow', RED, 0.020, towards((0.560, 0.775), REPCON)),
    Lamp('RightLoop', mirror((0.047, 0.690)), 'arrow', BLUE, 0.020, -8),
    *(Lamp(f'Securitron{k + 1}', (0.3095 + 0.048 * k, 0.893), 'round', BLUE, 0.0085) for k in range(3)),
    Lamp('NukaN', (0.045, 0.655), 'round', RED, 0.0095, says='N'), Lamp('NukaU', (0.045, 0.612), 'round', RED, 0.0095, says='U'),
    Lamp('NukaK', mirror((0.045, 0.612)), 'round', RED, 0.0095, says='K'), Lamp('NukaA', mirror((0.045, 0.655)), 'round', RED, 0.0095, says='A'),
    Lamp('MirrorLeft', (0.1695, 0.808), 'round', WHITE, 0.0085), Lamp('MirrorRight', (0.5190, 0.815), 'round', WHITE, 0.0085),
    Lamp('Kickback', (0.0365, 0.330), 'arrow', GREEN, 0.017), Lamp('LeftInlane', (0.1025, 0.375), 'round', AMBER, 0.011),
    Lamp('RightInlane', mirror((0.1025, 0.375)), 'round', AMBER, 0.011), Lamp('RightOutlane', mirror((0.0365, 0.330)), 'round', RED, 0.012),
    Lamp('ShootAgain', (MIDDLE, 0.135), 'round', AMBER, 0.017, says='SHOOT AGAIN'),
    # The five places of the Mojave around the last battle, in the middle of the table.
    *(Lamp(name, (MIDDLE + 0.088 * cos(radians(162 - 72 * k)), 0.545 + 0.088 * sin(radians(162 - 72 * k))), 'round', colour, 0.0165, says=says)
      for k, (name, colour, says) in enumerate((('ModeGoodsprings', AMBER, 'GOODSPRINGS'), ('ModeStrip', PINK, 'THE STRIP'), ('ModeHelios', WHITE, 'HELIOS ONE'),
                                                 ('ModePrimm', RED, 'PRIMM'), ('ModeNovac', GREEN, 'NOVAC')))),
    Lamp('FinalMode', (MIDDLE, 0.545), 'round', BLUE, 0.030, says='HOOVER DAM'),
    *(Lamp(f'Bonus{n}', (MIDDLE + 0.040 * (k - 2), 0.400 - 0.006 * abs(k - 2)), 'round', PINK, 0.0110, says=f'{n}X') for k, n in enumerate((2, 3, 4, 5, 6))),
    Lamp('NukaDouble', (MIDDLE, 0.330), 'round', RED, 0.0165, says='2X'),
    Lamp('ExtraBall', (0.180, 0.700), 'round', PINK, 0.0125, says='EXTRA BALL'),
    Lamp('Combo', (0.510, 0.700), 'round', GREEN, 0.0125, says='COMBO'),
]

# ------------------------------------------------------------------ the Mojave in miniature

ROOF = 0.046              # the islands' ground: a ball rolls under it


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


STRIP, HELIOS, SKY = 'architecture\\Strip\\', 'architecture\\HELIOS_One\\', 0.031
TOY = ((-7.4, -14.5, -.3), (7.6, 9.3, 20.5))
WINDMILL = ((-98.1, -129.5, 0), (247.1, 133.6, 605.4))
YUCCA, PEAR = ((-66.1, -73.2, -2.5), (63, 74.8, 166.7)), ((-39.4, -71.4, -2.4), (37.4, 37.1, 78.1))
REFLECTOR = ((-103.6, -115, 0), (103.6, 103.3, 187.5))
MACHINE = ((-45.3, -36, 0), (45.3, 36, 184.8))
MINIATURES = [
    # The Strip, behind the arch.
    Miniature(STRIP + 'Lucky38_WL.NIF', (.345, 1.478, SKY), .225, ((-2308, -2306, 738), (2303, 2307, 9772))),
    Miniature(STRIP + 'NV_TheTops-WL.NIF', (.225, 1.490, SKY), .100, ((-2744, -2725, 688), (1260, 486, 4992))),
    Miniature(STRIP + 'UltraLuxHotel_WL.NIF', (.465, 1.488, SKY), .105, ((-2453, -4302, 553), (2482, -145, 5085))),
    Miniature(STRIP + 'Gamorrah01_WL.NIF', (.555, 1.478, SKY), .075, ((-2048, -1554, 494), (1483, 1554, 3565))),
    Miniature(STRIP + 'Lucky38Sign.NIF', (.405, 1.462, SKY), .075, ((-829, -60, 0), (829, 60, 3307))),
    Miniature(STRIP + 'NV_TheTops-Sign.NIF', (.270, 1.462, SKY), .060, ((-507, -117, 0), (507, 117, 2261))),
    Miniature(STRIP + 'NV_Vault21_Sign.NIF', (.505, 1.455, SKY), .062, ((-375, -95, 0), (379, 95, 2052))),
    Miniature('clutter\\SignNV\\BSSign.NIF', (.150, 1.462, SKY), .090, ((-235, -42, 0), (204, 40, 1172))),
    Miniature(STRIP + 'NewVegasSign.nif', (.090, .945, ROOF), .055, ((-97.3, -47.3, 0), (325.7, 77.8, 649)), 10),
    # Novac on the left island: Dinky over his hole, the motel's sign, the water tower.
    Miniature('clutter\\dinoToy.nif', (.1165, .905, ROOF), .105, TOY, 180, 'Dinky'),
    Miniature('architecture\\NoVac\\NoVac_Sign.nif', (.168, .900, ROOF), .052, ((-99, -225, -228), (99, 225, 186)), 90),
    Miniature('Architecture\\Wasteland\\WaterTower01.NIF', (.178, 1.050, ROOF), .085, ((-597, -618, -1010), (597, 618, 1010))),
    Miniature('landscape\\trees\\YuccaANV.NIF', (.170, .935, ROOF), .030, YUCCA),
    Miniature('trees\\prickly_pear_cactus\\NV_pricklypearcactus01.NIF', (.078, .905, ROOF), .020, PEAR),
    # The vault's door under its mountain, and the Securitrons of the House on top.
    Miniature('dungeons\\vaultruined\\doors\\vgeardoorr03b.NIF', (.3575, 1.006, .064), .126, ((-150.2, -29.6, -121.3), (156.6, 34.4, 180.9)), 0, 'VaultDoor', True),
    Miniature('creatures\\Securitron\\Securitron_STATIC.nif', (.366, 1.055, .124), .036, ((-362, -53, -61), (72, 322, 186)), 180),
    # REPCON and HELIOS One on the right island.
    Miniature('architecture\\Repcon\\RepRoctoy.nif', (.5775, .900, ROOF), .120, ((-4.6, -4.6, 0), (4.6, 4.6, 31.3)), 0, 'Rocket'),
    Miniature(HELIOS + 'proxy_SolarTower.NIF', (.577, 1.020, ROOF), .150, ((-1244, -1240, -32), (1806, 1613, 7310))),
    *(Miniature(HELIOS + 'HeliosOne_SolarReflector.NIF', (.577 + .036 * cos(radians(a)), 1.008 + .036 * sin(radians(a)), ROOF), .020, REFLECTOR, a - 90, f'Mirror{k + 1}')
      for k, a in enumerate((175, 215, 255, 295, 335))),
    Miniature('architecture\\Goodsprings\\NV_ProspectorSaloon.nif', (.126, 1.004, ROOF), .029, ((-738.5, -608, -16.6), (1202, 586, 622)), 0),
    Miniature('clutter\\farm\\windmill_NV.nif', (.524, .955, ROOF), .120, WINDMILL, 0),
    # Cars, and the machines along the wall.
    Miniature('architecture\\Primm\\ElDiabloCar.NIF', (.655, 1.485, SKY), .020, ((-20.7, -321.5, -13.1), (117.2, 213.6, 89.7)), 70),
    Miniature('Vehicles\\Car03.NIF', (.112, 1.032, ROOF), .013, ((-277, -102, -59), (277, 106, 48)), 4),
    Miniature('Clutter\\QuestItems\\NukaVendingMachineClean01.NIF', (.0, .575, .052), .055, MACHINE, 90),
    Miniature('Clutter\\QuestItems\\NukaVendingMachineClean01.NIF', (.0, .690, .052), .055, MACHINE, 90),
    # A bottle cap on each bumper.
    *(Miniature('Clutter\\Junk\\NukaColaCap.NIF', (*at, .0465), .0205, ((-2.2, -2.2, -1.0), (2.2, 2.2, .3))) for at in BUMPERS),
    # Hoover Dam's towers beside the drain.
    *(Miniature('architecture\\HooverDam\\NV_HooverDam_Tower.NIF', (x, .100, .012), .075, ((-336, -325, -1225), (336, 325, 1225))) for x in (.055, .635)),
]

# ------------------------------------------------------------------ the header for the physics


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


def parts():
    """Everything that can move, vanish or be hit, in one list."""
    names = [thing.part for thing in (*POSTS, *SECURITRONS, *STANDUPS, *WALLS) if thing.part]
    return list(dict.fromkeys(names))


def header():
    lines = ['// Made by layout.py. Change the table there.', '#pragma once', '', 'namespace pinball::data {', '']
    names = parts()
    lines += ['enum class Part { None, ' + ', '.join(names) + ', Count };', '']
    lines += ['enum class Zone { ' + ', '.join(z.name for z in ZONES) + ', Count };', '']
    lines += ['enum class Lamp { ' + ', '.join(l.name for l in LAMPS) + ', Count };', '']
    lines += ['enum class Stuff { Steel, Rubber, Wood };', '']
    lines += ['struct Point { float x, y; };', 'struct Spot { float x, y, z; };',
              'struct Line { Point a, b; Stuff stuff; Part part; bool oneWay; };', 'struct Round { Point at; float radius; Part part; };',
              'struct Place { Point at; float radius; };', '']
    constants = dict(Slope=SLOPE, Width=WIDTH, Length=LENGTH, BallRadius=BALL, Drain=DRAIN, ShooterX=SHOOTER, BallRest=BALL_REST, LaneWall=LANE_WALL,
                     LeftPivotX=FLIPPER_PIVOT[0], PivotY=FLIPPER_PIVOT[1], RightPivotX=mirror(FLIPPER_PIVOT)[0],
                     FlipperLength=FLIPPER_LENGTH, FlipperBase=FLIPPER_BASE, FlipperTip=FLIPPER_TIP, FlipperRest=FLIPPER_REST, FlipperUp=FLIPPER_UP,
                     CoasterX=COASTER_IN[0], CoasterY=COASTER_IN[1], CoasterHalf=COASTER_WIDE)
    lines += [f'constexpr float {name} = {number(value)};' for name, value in constants.items()] + ['']
    lines.append('constexpr Line Lines[] = {')
    for wall in WALLS:
        for a, b in zip(wall.points, wall.points[1:]):
            lines.append(f'    {{{pair(a)}, {pair(b)}, Stuff::{wall.stuff}, Part::{wall.part or "None"}, {str(wall.one_way).lower()}}},  // {wall.name}')
    for target in (*SECURITRONS, *STANDUPS):
        a, b = target_line(target)
        lines.append(f'    {{{pair(a)}, {pair(b)}, Stuff::Rubber, Part::{target.part}, false}},  // {target.name}')
    lines += ['};', '', 'constexpr Round Rounds[] = {']
    lines += [f'    {{{pair(post.at)}, {number(post.radius)}, Part::{post.part or "None"}}},  // {post.name}' for post in POSTS]
    lines += ['};', '', 'constexpr Place Places[] = {  // in the order of Zone']
    lines += [f'    {{{pair(zone.at)}, {number(zone.radius)}}},  // {zone.name}' for zone in ZONES]
    lines += ['};', '', f'constexpr int LiftStart = {LIFT[0] * DENSE}, LiftEnd = {LIFT[1] * DENSE};', 'constexpr Spot Track[] = {']
    lines += [f'    {pair(spot)},' for spot in TRACK]
    lines += ['};', '', '}', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    (HERE / 'table_data.hpp').write_text(header(), encoding='utf-8')
    length = sum(sum((a - b) ** 2 for a, b in zip(p, q)) ** 0.5 for p, q in zip(TRACK, TRACK[1:]))
    print(f'{len(WALLS)} walls, {len(POSTS)} posts, {len(ZONES)} zones, {len(LAMPS)} lamps, coaster {length:.2f} m')
