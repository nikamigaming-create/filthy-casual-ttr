"""What stands in the middle of Night Haul: the pumps, the dock, the diner, the overpass, and the road behind the arch."""
from math import cosh

from machine import *
from . import layout as L
from . import pictures


def patch(name):
    return pictures.SHEET.patches[name]


CONCRETE, TEAL = (.66, .65, .62), (.10, .52, .54)
PUMP_LAND = [L.by_pumps(.02, -.016), L.by_pumps(.98, -.016), (.1955, .850), (.1955, 1.083), (.0685, 1.043)]
DOCK_LAND = [(.2695, .854), (.3165, .860), (.3195, .930), (.3955, .930), (.3985, .860), (.4455, .868), (.4485, .917), (.4485, 1.096), (.2695, 1.057)]
DINER_LAND = [(.5085, .917), (.5115, .864), (.5425, .849), (.5465, .863), (.5465, .917), (.6085, .917), (.6085, .863), (.6205, .800), (.6205, 1.044), (.5085, 1.078)]


def islands():
    flat = lambda seed, much: (lambda x, y: L.ROOF + bumpy(seed, much)(x, y))
    out = []
    for seed, outline in enumerate((PUMP_LAND, DOCK_LAND, DINER_LAND), 2):
        out += land(outline, flat(seed, .0015), patch('ground'), patch('rock'))
    return out


def dock():
    """The building over the hole in the middle: a gate for the trucks, with its sign."""
    left, right, front, back, top = .3205, .3945, .930, .934, .094
    out = [box(PAINT, (left, front, L.ROOF), (right, back, top), CONCRETE, edge=.001), quad(THINGS, (left + .006, front - .001, .074), (right - left - .012, 0, 0), (0, 0, .016), WHITE, patch('dock sign'))]
    for k in range(5):                                       # the shutter
        out.append(box(METAL, (left + .010, front - .0014, .0475 + .005 * k), (right - .010, front, .0515 + .005 * k), STEEL))
    for x in (left - .002, right + .002):
        out.append(tube(PAINT, [(x, front - .002, .040), (x, front - .002, .066)], .0024, (.95, .74, .12), 8))
    return out


def road():
    """The way from coast to coast behind the arch, the arch of St. Louis and the Capital."""
    out = [quad(THINGS, (.030, L.ROAD - .012, L.SKY + .0024), (.640, 0, 0), (0, .024, 0), WHITE, patch('road'))]
    middle, half, high = .425, .046, .112
    x = np.linspace(-half, half, 27)
    z = high * (1 - (np.cosh(x / half * 1.9) - 1) / (cosh(1.9) - 1))
    out.append(tube(METAL, np.c_[middle + x, np.full_like(x, 1.510), L.SKY + z], .0042, WHITE, 8))
    out += capital((.612, 1.515, L.SKY))
    return out


def capital(at):
    """A white house with a dome, for the end of the road."""
    marble = Look(shine=.25, gloss=30, glow=.45)
    out = [box(marble, (-.040, -.012, 0), (.040, .014, .026), CREAM, edge=.001), box(marble, (-.017, -.017, 0), (.017, .014, .031), CREAM, edge=.001)]
    for x in np.linspace(-.036, .036, 13):
        out.append(tube(marble, [(x, -.0135 if abs(x) > .017 else -.0185, 0), (x, -.0135 if abs(x) > .017 else -.0185, .025)], .0012, CREAM, 6))
    a = np.linspace(0, pi / 2, 8)
    out.append(lathe(marble, [(.0145, .031), (.0145, .040), (.0125, .040), (.0125, .046), *((.0125 * cos(t), .046 + .0150 * sin(t)) for t in a[:-1]), (.0024, .061), (.0024, .067), (0, .070)], CREAM, 20))
    return [moved(s, at) for s in out]


def overpass():
    """The road over the table, on pillars wherever there is ground under it."""
    centre = np.array(L.RAIL.track) + (0, 0, L.BALL)
    start = 20
    out, under, side = rails(centre, TEAL, start)
    for k in every(centre, start, .058):
        x, y, top = under[k]
        for outline in (PUMP_LAND, DOCK_LAND, DINER_LAND):
            if inside(np.array([[x, y]]), outline)[0] and top > L.ROOF + .012:
                out.append(tube(PAINT, [(x, y, top - .003), (x, y, L.ROOF - .002)], .0030, CONCRETE, 8))
                out.append(tube(PAINT, [(x - side[k][0] * .013, y - side[k][1] * .013, top - .003), (x + side[k][0] * .013, y + side[k][1] * .013, top - .003)], .0026, CONCRETE, 6))
    return out


def stands():
    return islands() + horizon(MACHINE) + dock() + road() + overpass()


def moves():
    return [spinner(L.ODOMETER, patch('odometer'))]


MACHINE = Table('night_haul', 'NightHaul', L, pictures, stands, moves)
