"""The layout of Night Haul: coast to coast in one night. kit.py makes the header for the physics from it, models.py the models.

Everything is in metres on the playfield, as kit.py says. West is on the left, where the trip begins.
"""
from math import cos, radians, sin

from kit import *
from kit import LOWER_WALLS, POSTS as SHARED_POSTS, THROW, UPPER_WALLS, ZONES as SHARED_ZONES

NAME = 'Night Haul'
SCREENS = (*SHARED_SCREENS, 'Fuel', 'Delivered', 'Convoy', 'Diner', 'Overpass', 'LongHaul')

BUMPERS = [(0.150, 1.190), (0.310, 1.175), (0.450, 1.210)]

# ------------------------------------------------------------------ the middle: pumps, odometer, dock, overpass, diner

DOCK = (0.3575, 0.902)
DINER = (0.5775, 0.885)
OVERPASS_IN = (0.4785, 0.850)
ODOMETER = (0.2325, 0.955)                     # the spinner in the lane to the bumpers
MOUTH = 0.862                                 # where the diner's hole begins

# The four pumps stand in a slanted row that looks at the right flipper.
PUMPS = (0.070, 0.768), (0.188, 0.831)
PUMPS_FACE = degrees(atan2(PUMPS[1][1] - PUMPS[0][1], PUMPS[1][0] - PUMPS[0][0])) - 90


def by_pumps(share, before=0.0):
    """A place along the row of pumps, or so far before it."""
    (x0, y0), (x1, y1) = PUMPS
    return x0 + (x1 - x0) * share + before * cos(radians(PUMPS_FACE)), y0 + (y1 - y0) * share + before * sin(radians(PUMPS_FACE))


WALLS = [
    *LOWER_WALLS, *UPPER_WALLS, THROW,
    # Left: the pumps, with a wall right behind them.
    Wall('left loop guide', [(0.068, 0.725), (0.068, 1.045)]),
    Wall('behind the pumps', [(0.068, 0.768), by_pumps(0, -.010), by_pumps(1, -.010), (0.197, 0.846)], 'Rubber'),
    Wall('odometer left', [(0.197, 0.846), (0.197, 1.085)]),
    Wall('left island top', [(0.068, 1.045), (0.197, 1.085)], 'Rubber'),
    # The dock in the middle.
    Wall('odometer right', [(0.268, 0.852), (0.268, 1.057)]),
    Wall('dock front left', [(0.268, 0.852), (0.318, 0.858)], 'Rubber'),
    Wall('dock', [(0.318, 0.858), (0.321, 0.928), (0.394, 0.928), (0.397, 0.858)]),
    Wall('dock front right', [(0.397, 0.858), (0.4465, 0.866)], 'Rubber'),
    # The way up to the overpass, and the diner.
    Wall('overpass way in', [(0.4465, 0.866), (0.450, 0.915), (0.507, 0.915), (0.5105, 0.862)]),
    Wall('diner front', [(0.5105, 0.862), (0.5430, 0.846)], 'Rubber'),
    Wall('diner', [(0.543, 0.846), (0.548, MOUTH), (0.548, 0.915), (0.607, 0.915), (0.607, MOUTH), (0.622, 0.785)]),
    Wall('middle island top', [(0.268, 1.057), (0.450, 1.098), (0.622, 1.045)], 'Rubber'),
    Wall('right loop guide', [(0.622, 1.045), (0.622, 0.725)]),
]

POSTS = [
    *SHARED_POSTS, *bumpers(BUMPERS),
    Post('odometer post left', (0.197, 0.846), 0.0050), Post('odometer post right', (0.268, 0.852), 0.0050),
    Post('odometer top left', (0.197, 1.085), 0.0045), Post('odometer top right', (0.268, 1.057), 0.0045),
    Post('dock post left', (0.318, 0.858), 0.0045), Post('dock post right', (0.397, 0.858), 0.0045),
    Post('overpass post left', (0.4465, 0.866), 0.0045), Post('overpass post right', (0.5105, 0.862), 0.0045),
    Post('diner post', (0.543, 0.846), 0.0040),
]

TARGETS = [
    *(Target(f'pump {letter}', by_pumps((k + .5) / 4), 0.031, PUMPS_FACE, f'Pump{letter}', f'pump {letter}', drops=True) for k, letter in enumerate('FUEL')),
    *(Target(f'rider {k + 1}', at, 0.036, faces, f'Rider{k + 1}', f'rider {k + 1}')
      for k, (at, faces) in enumerate((((0.0115, 0.660), -4), ((0.0115, 0.605), 4), ((0.6785, 0.605), 176), ((0.6785, 0.660), 184)))),
]

ZONES = [
    *SHARED_ZONES,
    Zone('Dock', DOCK, 0.026, 'Hidden'), Zone('Diner', DINER, 0.016, 'Hidden'), Zone('Odometer', ODOMETER, 0.022),
]

# ------------------------------------------------------------------ the overpass: up, over the bumpers, and down a cloverleaf

LEAF, LEAF_WIDE = (0.128, 1.010), 0.062


def cloverleaf(high, low, steps=12):
    """Once around clockwise, sinking evenly."""
    turns = [360 * k / steps for k in range(steps + 1)]
    return [(LEAF[0] + LEAF_WIDE * cos(radians(-a)), LEAF[1] + LEAF_WIDE * sin(radians(-a)), high + (low - high) * a / 360) for a in turns]


OVERPASS = [
    (*OVERPASS_IN, 0.000), (0.4785, 0.900, 0.012), (0.4785, 0.960, 0.036), (0.4780, 1.030, 0.064), (0.4700, 1.110, 0.092),
    (0.4400, 1.190, 0.110), (0.3850, 1.240, 0.117), (0.3200, 1.250, 0.118), (0.2550, 1.225, 0.117), (0.2120, 1.160, 0.114), (0.1940, 1.085, 0.111),
    *cloverleaf(0.106, 0.066),
    (0.1870, 0.940, 0.063), (0.1720, 0.860, 0.061), (0.1480, 0.770, 0.060), (0.1240, 0.680, 0.057), (0.1080, 0.600, 0.052), (0.1025, 0.520, 0.044),
]
RAIL = Rail(OVERPASS, (7, 7), 0.030)           # no chain: only a good shot gets over

# ------------------------------------------------------------------ lamps in the wood

STOPS = [('Flagstaff', 'FLAGSTAFF', (0.232, 0.580)), ('Amarillo', 'AMARILLO', (0.290, 0.568)), ('StLouis', 'ST LOUIS', (0.352, 0.606)),
         ('Pittsburgh', 'PITTSBURGH', (0.428, 0.632)), ('Capital', 'THE CAPITAL', (0.482, 0.604))]
START = (0.176, 0.594)                         # the Mojave, on the map in the middle

LAMPS = [
    *shared_lamps('RIG', combo=(0.100, 0.690), extra=(0.592, 0.695)),
    Lamp('Fuel', (0.170, 0.735), 'arrow', RED, 0.020, towards((0.170, 0.735), by_pumps(.5))),
    Lamp('Odometer', (0.242, 0.760), 'arrow', WHITE, 0.020, towards((0.242, 0.760), ODOMETER)),
    Lamp('Dock', (0.3575, 0.800), 'arrow', AMBER, 0.022),
    Lamp('Overpass', (0.468, 0.775), 'arrow', GREEN, 0.022, towards((0.468, 0.775), OVERPASS_IN)),
    Lamp('Diner', (0.560, 0.775), 'arrow', PINK, 0.020, towards((0.560, 0.775), DINER)),
    *(Lamp(f'Pump{letter}', by_pumps((k + .5) / 4, .026), 'round', RED, 0.0085) for k, letter in enumerate('FUEL')),
    *(Lamp(f'Rider{k + 1}', at, 'round', GREEN, 0.0095) for k, at in enumerate(((0.045, 0.655), (0.045, 0.612), mirror((0.045, 0.612)), mirror((0.045, 0.655))))),
    *(Lamp(name, at, 'round', AMBER, 0.0120, says=says, beside=True) for name, says, at in STOPS),
    *(Lamp(f'Gauge{k + 1}', (MIDDLE + 0.066 * cos(radians(162 - 36 * k)), 0.438 + 0.052 * sin(radians(162 - 36 * k))), 'round', RED if k == 0 else GREEN, 0.0090, beside=True) for k in range(5)),
    Lamp('LongHaul', (MIDDLE, 0.528), 'round', BLUE, 0.0190, says='LONG HAUL'),
]

# ------------------------------------------------------------------ the road in miniature

CAB, TRAILER = ((-301, -123, -2), (301, 123, 228)), ((-502, -85, -7), (502, 188, 312))
PYLON = ((-259, -254, -964), (254, 254, 221))
TIRE = ((-34, -34, -14), (33, 34, 6))
ROAD = 1.468                                  # the road behind the arch that the little truck drives along
WEST, EAST = 0.075, 0.610                     # its ends
MINIATURES = [
    # The truck that shows how far the trip has come.
    Miniature('Clutter\\QuestItems\\NukaTruck01.NIF', (WEST, ROAD, SKY + .002), .026, ((-6, -21, -9), (6, 21, 9)), -90, 'Truck'),
    # Behind the road, from west to east. The arch of St. Louis and the Capital are our own models.
    Miniature('architecture\\Strip\\Lucky38_WL.NIF', (.066, 1.515, SKY), .130, ((-2308, -2306, 738), (2303, 2307, 9772))),
    Miniature('clutter\\SignNV\\BSSign.NIF', (.128, 1.500, SKY), .078, ((-235, -42, 0), (204, 40, 1172))),
    Miniature('Architecture\\Wasteland\\ElectricityPylon03.NIF', (.190, 1.522, SKY), .100, PYLON),
    Miniature('clutter\\billboards\\billboard05cv2.nif', (.245, 1.512, SKY), .042, ((-467, -152, -234), (479, 102, 254))),
    Miniature('Architecture\\Wasteland\\ElectricityPylon03.NIF', (.330, 1.522, SKY), .100, PYLON),
    Miniature('Architecture\\Wasteland\\WastelandChurch01.NIF', (.525, 1.516, SKY), .070, ((-416, -604, 0), (416, 912, 1324)), 180),
    Miniature('creatures\\brahmin\\brahmin.nif', (.300, 1.500, SKY), .018, ((-36, -66, 0), (34, 77, 91)), 65),
    # The pumps' station inside the cloverleaf.
    Miniature('architecture\\NoVac\\NoVac_GasStationANV.nif', (.128, 1.010, ROOF), .0240, ((-685, -466, -10), (476, 260, 389))),
    Miniature('architecture\\generic\\PoseidonGasStationSign.NIF', (.092, .868, ROOF), .085, ((-151, -68, -10), (147, 77, 699))),
    Miniature('Vehicles\\Car01.NIF', (.110, .930, ROOF), .0105, ((-235, -100, -56), (235, 100, 51)), 25),
    # The rig at the dock: its trailer's doors look at the player.
    Miniature('vehicles\\TruckTrailer01.NIF', (.3575, 1.004, ROOF), .0400, TRAILER, 90),
    Miniature('Vehicles\\Truck05.NIF', (.293, .960, ROOF), .0320, CAB, 100),
    Miniature('vehicles\\motorcycle01.nif', (.415, .905, ROOF), .0140, ((-101, -23, 0), (103, 36, 82)), 60),
    # The last diner before the road.
    Miniature('Architecture\\Diner\\DinerNoSign.NIF', (.5775, .952, ROOF), .0480, ((-368, -761, -218), (318, 751, 228)), 180),
    Miniature('dungeons\\NV_CAsino_TOPS\\NV_TOPS_Diner_Sign.NIF', (.5775, .868, .110), .036, ((-33, -3, 0), (33, 3, 59)), 0, '', True),
    Miniature('clutter\\SignNV\\NV_HighwaySign01.NIF', (.560, 1.055, ROOF), .050, ((-59, -376, -7), (59, 376, 477)), 80),
    # Tyres on the bumpers.
    *(Miniature('Clutter\\Junk\\Tire01Static.NIF', (*at, .0560), .0185, TIRE) for at in BUMPERS),
]
