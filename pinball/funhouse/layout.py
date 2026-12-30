"""The layout of Astr0's Funhouse: the Mojave in miniature. kit.py makes the header for the physics from it, models.py the models.

Everything is in metres on the playfield, as kit.py says.
"""
from math import cos, pi, radians, sin

from kit import *
from kit import LOWER_WALLS, POSTS as SHARED_POSTS, THROW, UPPER_WALLS, ZONES as SHARED_ZONES

NAME = "Astr0's Funhouse"
SCREENS = (*SHARED_SCREENS, 'Rocket', 'Dinky', 'Coaster', 'Vault', 'Dam', 'Nuka')

BUMPERS = [(0.190, 1.195), (0.415, 1.215), (0.300, 1.175)]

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

WALLS = [
    *LOWER_WALLS, *UPPER_WALLS, THROW,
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
    *SHARED_POSTS, *bumpers(BUMPERS),
    Post('coaster post left', (0.186, 0.846), 0.0045), Post('coaster post right', (0.272, 0.836), 0.0050),
    Post('mill post left', (0.450, 0.870), 0.0045), Post('mill post right', (0.507, 0.862), 0.0045),
    Post('repcon post', (0.543, 0.846), 0.0040),
]

SECURITRONS = [Target(f'securitron {k + 1}', (0.3095 + 0.048 * k, 0.930), 0.043, -90, f'Securitron{k + 1}', f'securitron {k + 1}', drops=True) for k in range(3)]
STANDUPS = [
    Target('nuka n', (0.0115, 0.660), 0.036, -4, 'NukaN', 'nuka n'),
    Target('nuka u', (0.0115, 0.605), 0.036, 4, 'NukaU', 'nuka u'),
    Target('nuka k', (0.6785, 0.605), 0.036, 176, 'NukaK', 'nuka k'),
    Target('nuka a', (0.6785, 0.660), 0.036, 184, 'NukaA', 'nuka a'),
    Target('mirror left', (0.1695, 0.8420), 0.029, -90, 'MirrorLeft', 'mirror'),
    Target('mirror right', (0.5250, 0.8500), 0.032, -90, 'MirrorRight', 'mirror'),
]

TARGETS = [*SECURITRONS, *STANDUPS]

ZONES = [
    *SHARED_ZONES,
    Zone('Dinky', DINKY, 0.016, 'Hidden'), Zone('Repcon', REPCON, 0.016, 'Hidden'), Zone('Vault', VAULT, 0.055, 'Seen'),
    Zone('Mill', MILL, 0.012),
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
RAIL = Rail(COASTER, (3, 8), COASTER_WIDE)

# ------------------------------------------------------------------ lamps in the wood: name, place, shape, colour, turn

LAMPS = [
    *shared_lamps('NEW'),
    Lamp('Dinky', (0.140, 0.775), 'arrow', GREEN, 0.020, towards((0.140, 0.775), DINKY)),
    Lamp('Coaster', (0.240, 0.755), 'arrow', RED, 0.022, towards((0.240, 0.755), COASTER_IN)),
    Lamp('Vault', (0.3575, 0.835), 'arrow', AMBER, 0.022),
    Lamp('Mill', (0.470, 0.795), 'arrow', WHITE, 0.020, -4),
    Lamp('Repcon', (0.560, 0.775), 'arrow', RED, 0.020, towards((0.560, 0.775), REPCON)),
    *(Lamp(f'Securitron{k + 1}', (0.3095 + 0.048 * k, 0.893), 'round', BLUE, 0.0085) for k in range(3)),
    Lamp('NukaN', (0.045, 0.655), 'round', RED, 0.0095, says='N'), Lamp('NukaU', (0.045, 0.612), 'round', RED, 0.0095, says='U'),
    Lamp('NukaK', mirror((0.045, 0.612)), 'round', RED, 0.0095, says='K'), Lamp('NukaA', mirror((0.045, 0.655)), 'round', RED, 0.0095, says='A'),
    Lamp('MirrorLeft', (0.1695, 0.808), 'round', WHITE, 0.0085), Lamp('MirrorRight', (0.5190, 0.815), 'round', WHITE, 0.0085),
    # The five places of the Mojave around the last battle, in the middle of the table.
    *(Lamp(name, (MIDDLE + 0.088 * cos(radians(162 - 72 * k)), 0.545 + 0.088 * sin(radians(162 - 72 * k))), 'round', colour, 0.0165, says=says, beside=True)
      for k, (name, colour, says) in enumerate((('ModeGoodsprings', AMBER, 'GOODSPRINGS'), ('ModeStrip', PINK, 'THE STRIP'), ('ModeHelios', WHITE, 'HELIOS ONE'),
                                                 ('ModePrimm', RED, 'PRIMM'), ('ModeNovac', GREEN, 'NOVAC')))),
    Lamp('FinalMode', (MIDDLE, 0.545), 'round', BLUE, 0.030, says='HOOVER DAM', beside=True),
]

# ------------------------------------------------------------------ the Mojave in miniature

STRIP, HELIOS = 'architecture\\Strip\\', 'architecture\\HELIOS_One\\'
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
