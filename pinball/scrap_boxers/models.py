"""Builds Scrap Boxers: a mechanic's test bench with a ring on it, two levers in front, a crowd behind it, and four boxers.

The boxers are put together from New Vegas's own things, each in a place that is kept for it. Their posts, springs, arms
and eyes are ours. The plugin moves the named parts; here they stand ready to fight.
"""
from math import acos, cos, pi, radians, sin, sqrt

import numpy as np

import paint
from machine import KNOB, bulbs_at, display, flat_glow, glow_patch, sprites
from solids import *
from . import layout as L
from . import pictures

CROWD = Look('crowd', shine=.05, gloss=10, glow=.42)
PLANKS, ENAMEL = Look('planks', shine=.10, gloss=15, glow=.22), Look('enamel', shine=.35, gloss=35, glow=.24)
OUT, FRONT, BACK, LOW = .400, 0.0, .850, .420          # the bench
TOP = L.FIELD[2]
SHELF = -.100                                          # how far the board with the levers stands out
BOARD_FRONT, BOARD_BACK, BOARD_HIGH = .800, .900, 1.830
SHOWN = TOP + .346                                     # the display's foot
POSTER_LOW = SHOWN + .172
DARK, OLIVE, ROPES = (.13, .12, .14), (.24, .30, .25), (RED, (.92, .86, .72), TEAL)


def patch(name):
    return pictures.SHEET.patches[name]

# ------------------------------------------------------------------ the bench and the board behind it


def legs():
    out = []
    for x in (-OUT + .03, OUT - .03):
        for y in (.045, BACK - .045):
            out.append(box(METAL, (x - .018, y - .018, .02), (x + .018, y + .018, LOW), STEEL, edge=.003))
            out.append(lathe(METAL, [(0, 0), (.032, 0), (.032, .008), (.012, .020), (.012, .03)], STEEL, 16, (x, y, 0)))
    for y in (.045, BACK - .045):
        out.append(tube(METAL, [(-OUT + .03, y, .16), (OUT - .03, y, .16)], .009, STEEL, 8))
    return out


def bench():
    out = [box(ENAMEL, (-OUT, FRONT, LOW), (OUT, BACK, TOP - .012), OLIVE, edge=.004), box(PLANKS, (-OUT - .012, FRONT - .012, TOP - .034), (OUT + .012, BACK, TOP - .010), (.66, .66, .70), tile=.4, edge=.004)]
    for x, side in ((-OUT, -1), (OUT, 1)):
        out.append(quad(SIDE, (x + .0015 * side, BACK - .012 if side < 0 else FRONT + .012, LOW + .012), (0, (FRONT - BACK + .024) * (1 if side < 0 else -1), 0), (0, 0, TOP - LOW - .058)))
    out.append(quad(THINGS, (-.36, FRONT - .0015, .690), (.72, 0, 0), (0, 0, .1125), WHITE, patch('name')))
    out.append(quad(THINGS, (-.125, FRONT - .0015, LOW + .012), (.250, 0, 0), (0, 0, .250), WHITE, patch('coin door')))
    for x in (-.29, .29):                                                      # drawers, for spare heads
        for k in range(2):
            z = LOW + .020 + .122 * k
            out.append(box(ENAMEL, (x - .085, FRONT - .006, z), (x + .085, FRONT + .01, z + .108), (.30, .37, .31), edge=.002))
            out.append(tube(METAL, [(x - .030, FRONT - .006, z + .060), (x - .030, FRONT - .020, z + .056), (x + .030, FRONT - .020, z + .056), (x + .030, FRONT - .006, z + .060)], .0036, STEEL, 6))
    return out


def shelf():
    """The board with the levers: it stands out in front, on two brackets."""
    z = TOP + L.LEVER[2]
    out = [box(METAL, (-OUT, SHELF, z - .030), (OUT, FRONT, z), (.62, .62, .66), edge=.004), quad(THINGS, (-OUT + .006, SHELF - .0012, z - .026), (2 * OUT - .012, 0, 0), (0, 0, .022), WHITE, patch('panel'))]
    out.append(quad(THINGS, (-.105, SHELF + .008, z + .0012), (.160, 0, 0), (0, .058, 0), (.8, .8, .8), patch('rules')))
    out.append(lathe(METAL, [(.024, 0), (.024, .006), (.018, .009)], STEEL, 22, (.090, SHELF + .037, z)))
    out.append(quad(THINGS, (.0745, SHELF + .0215, z + .0095), (.031, 0, 0), (0, .031, 0), WHITE, patch('start')))
    for x in (-.30, .30):
        out.append(tube(METAL, [(x, SHELF + .02, z - .028), (x, FRONT - .001, z - .110)], .008, STEEL, 8))
    for x in (-L.LEVER[0], L.LEVER[0]):                                        # the slot each lever moves in
        out.append(box(METAL, (x - .024, SHELF + .006, z), (x + .024, FRONT - .012, z + .005), (.86, .68, .32), edge=.0015))
        out.append(quad(PAINT, (x - .009, SHELF + .012, z + .0056), (.018, 0, 0), (0, .068, 0), INK))
    return out


def board():
    """Behind the ring: the crowd, the display, the poster."""
    x, front = OUT + .012, BOARD_FRONT
    frame = (.36, .12, .10)
    out = [box(PAINT, (-x, front + .010, LOW), (x, BOARD_BACK, BOARD_HIGH), (.12, .08, .10), edge=.004)]
    bars = [((-x, TOP - .01), (-x + .030, BOARD_HIGH)), ((x - .030, TOP - .01), (x, BOARD_HIGH)), ((-x, BOARD_HIGH - .028), (x, BOARD_HIGH)), ((-x, POSTER_LOW - .024), (x, POSTER_LOW)), ((-x, SHOWN - .018), (x, SHOWN + .002))]
    for (left, low), (right, high) in bars:
        out.append(box(ENAMEL, (left, front - .012, low), (right, front + .016, high), frame, edge=.004))
    out.append(quad(CROWD, (-pictures.WALL[0] / 2, front + .004, TOP + pictures.WALL[1]), (pictures.WALL[0], 0, 0), (0, 0, pictures.WALL[2])))
    out.append(quad(PAINT, (-x + .03, front + .009, SHOWN), (2 * x - .06, 0, 0), (0, 0, POSTER_LOW - SHOWN), INK))
    out.append(quad(GLASS, (-x + .030, front + .004, POSTER_LOW), (2 * x - .060, 0, 0), (0, 0, BOARD_HIGH - .028 - POSTER_LOW)))
    return out


def ring():
    """Four posts, three ropes and the edge of the mat, in the field's own place."""
    r = L.RING
    out = [quad(FIELD, (-r, -r, 0), (2 * r, 0, 0), (0, 2 * r, 0), (.66, .66, .70)), box(PAINT, (-r - .030, -r - .030, -.022), (r + .030, r + .030, -.0006), (.20, .30, .32), edge=.004)]
    corners = [(-r, -r), (r, -r), (r, r), (-r, r)]
    for k, (x, y) in enumerate(corners):
        out.append(tube(METAL, [(x, y, -.01), (x, y, .128)], .0095, STEEL, 12))
        out.append(lathe(PAINT, [(.0095, .126), (.0150, .130), (.0150, .137), (.009, .144), (0, .146)], RED if k % 2 == 0 else TEAL, 16, (x, y, 0)))
    for z, colour in zip((.040, .074, .108), ROPES):
        for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
            t = np.linspace(0, 1, 9)
            out.append(tube(Look(shine=.12, glow=.25), np.c_[a + (c - a) * t, b + (d - b) * t, z - .004 * np.sin(pi * t)], .0032, colour, 7))
    return out


# ------------------------------------------------------------------ the boxers


def kept(junk, number):
    """An empty place for one of the game's own things."""
    return Part(f'{junk.model.rsplit(chr(92), 1)[-1][:-4]}{number}', junk.at, junk.lean, parts=[Part(f'Miniature{number:02d}', keeps=True)])


def coil(wide, high, turns=5, thick=.0019):
    a = np.linspace(0, 2 * pi * turns, 24 * turns)
    return tube(METAL, np.c_[wide * np.cos(a), wide * np.sin(a), high * a / a[-1]], thick, STEEL, 6)


def rod(colour):
    """Half an arm, along y from its joint."""
    return [tube(METAL, [(0, 0, 0), (0, L.BONE, 0)], .0052, STEEL, 10), tube(ENAMEL, [(0, .018, 0), (0, L.BONE - .022, 0)], .0078, colour, 10),
            moved(lathe(PAINT, [(0, -.0095), (.0070, -.0080), (.0095, 0), (.0070, .0080), (0, .0095)], BRASS, 14))]


def eyes(build, colour, bright):
    """Dark ones that are always there, or bright ones that lie around them when they shine."""
    out = []
    for at, size in build.eyes:
        size *= 1.12 if bright else 1
        dome = [(size, 0), (size * .92, size * .30), (size * .60, size * .62), (0, size * .78)]
        out.append(moved(lathe(Look(bright=True) if bright else PAINT, dome, colour, 16), at, lean=-90))
        if not bright:
            out.append(moved(lathe(METAL, [(size * 1.35, -.001), (size * 1.35, size * .22), (size * 1.13, size * .26)], STEEL, 16), at, lean=-90))
    return out


def frame(build):
    """Post, foot, shoulders: what holds the things together."""
    out = [tube(METAL, [(0, 0, -.060), (0, 0, .085)], .0105, STEEL, 14), lathe(ENAMEL, [(.044, 0), (.044, .005), (.034, .010), (.016, .013), (.016, .020)], build.colour, 24)]
    out.append(coil(.0165, .044, 4, .0022))
    out[-1] = moved(out[-1], (0, 0, .018))
    out.append(tube(METAL, [(-build.wide, 0, L.SHOULDER), (build.wide, 0, L.SHOULDER)], .0060, STEEL, 10))
    for side in (-1, 1):
        out.append(lathe(ENAMEL, [(0, -.0135), (.0095, -.0095), (.0135, 0), (.0095, .0095), (0, .0135)], build.colour, 16, (build.wide * side, 0, L.SHOULDER)))
    out.append(lathe(METAL, [(.020, -.012), (.020, -.002), (.013, 0), (0, 0)], STEEL, 18, (0, 0, build.neck)))
    return out


def towards(way):
    """The turn that lays y along a direction."""
    y = np.asarray(way, 'f8') / np.linalg.norm(way)
    x = np.cross(y, (0, 0, 1))
    x /= np.linalg.norm(x)
    return np.c_[x, y, np.cross(x, y)]


def arm(build, side):
    """Where the halves of an arm lie when it is ready. The plugin does the same sum for every other moment, see view.hpp."""
    hand = 2 * side - 1
    shoulder, fist = np.array((build.wide * hand, 0, L.SHOULDER)), np.array((.046 * hand, .088, .182))
    way = fist - shoulder
    far = np.linalg.norm(way)
    out = np.array((.75 * hand, -.2, -.65))
    out -= way * (out @ way) / far ** 2
    elbow = (shoulder + fist) / 2 + out / np.linalg.norm(out) * sqrt(max(L.BONE ** 2 - far ** 2 / 4, 0))
    return shoulder, elbow, fist


def toast():
    """Two slices, out of sight in the toaster until its temper goes."""
    crust, crumb = (.48, .27, .12), (.80, .56, .29)
    out = []
    for x in (-.0165, .0165):
        out += [box(PAINT, (x - .0125, -.0035, .044), (x + .0125, .0035, .070), crust, edge=.0012), box(PAINT, (x - .0105, -.0040, .046), (x + .0105, .0040, .068), crumb)]
    return Part('MortToast', shapes=out, turned=np.eye(3))


def boxer(number, build):
    first = 4 * number                                       # of its things in layout.MINIATURES
    head = Part(f'{build.name}Head', (0, 0, build.neck + L.SPRING), parts=[
        kept(build.head, first + 1), Part(f'{build.name}Sockets', shapes=eyes(build, (.10, .09, .11), False)),
        Part(f'{build.name}Calm', shapes=eyes(build, (.45, .92, 1.0) if number == 0 else (1.0, .80, .36), True)), Part(f'{build.name}Angry', shapes=eyes(build, (1.0, .14, .05), True), hidden=True)])
    if build.name == 'Mort':
        head.parts.append(toast())
    parts = [kept(build.body, first), head, Part(f'{build.name}Spring', (0, 0, build.neck), shapes=[coil(.0115, L.SPRING)], turned=np.eye(3))]
    for side in (0, 1):
        shoulder, elbow, fist = arm(build, side)
        cuff = moved(lathe(ENAMEL, [(.0078, -.030), (.0125, -.026), (.0125, -.012), (.0080, -.008)], build.colour, 14), lean=-90)
        parts += [Part(f'{build.name}Upper{side}', tuple(shoulder), shapes=rod(build.colour), turned=towards(elbow - shoulder)), Part(f'{build.name}Fore{side}', tuple(elbow), shapes=rod(build.colour), turned=towards(fist - elbow)),
                  Part(f'{build.name}Fist{side}', tuple(fist), shapes=[cuff], parts=[kept(build.fist, first + 2 + side)])]
    kid = number == 0
    a = radians(-L.AXIS if kid else 180 - L.AXIS)
    turned = np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])
    return Part(build.name, L.KID_AT if kid else L.RIVAL_AT, shapes=frame(build), parts=parts, turned=turned, size=L.SIZE, hidden=number > 1)


def lever(side):
    x, y, z = L.LEVER
    rod_ = [tube(METAL, [(0, 0, -.01), (0, 0, L.LEVER_LONG)], .0062, STEEL, 12), lathe(METAL, [(0, -.012), (.011, -.008), (.013, 0), (.011, .008), (0, .012)], STEEL, 16), lathe(METAL, [(.0062, L.LEVER_LONG - .034), (.0115, L.LEVER_LONG - .028), (.0115, L.LEVER_LONG - .021), (0, L.LEVER_LONG - .018)], STEEL, 16)]
    return Part(f'Lever{side}', (x * (2 * side - 1), y, z), shapes=rod_, parts=[Part(f'Miniature{4 * len(L.BUILDS) + side:02d}', keeps=True)], turned=np.eye(3))


# ------------------------------------------------------------------ lamps and light


def lamps():
    """They hang on the crowd's picture, and not on the field as those of a pinball table."""
    out = []
    y = BOARD_FRONT - L.FIELD[1] + .0025
    for number, lamp in enumerate(L.LAMPS):
        half = paint.LAMP_REACH * lamp.size / 2
        u, w = number % 8 / 8, number // 8 / 8
        out.append(Part(f'Lamp{number:02d}', shapes=[quad(LAMP, (lamp.at[0] - half, y, lamp.at[1] - half), (2 * half, 0, 0), (0, 0, 2 * half), WHITE, (u, w, u + 1 / 8, w + 1 / 8))], hidden=True))
    return Part('Lamps', parts=out)


def places_of_bulbs():
    """Around the poster."""
    x = OUT - .003
    row = [(-x + 2 * x * k / 21, z) for k in range(22) for z in (BOARD_HIGH - .014, POSTER_LOW - .012)]
    column = [(side * x, POSTER_LOW + (BOARD_HIGH - .014 - POSTER_LOW) * k / 9) for k in range(1, 9) for side in (-1, 1)]
    return row, column


class ScrapBoxers:
    """The machine for models.py: what machine.Table is for a pinball table."""
    folder, name, layout, pictures = 'scrap_boxers', 'ScrapBoxers', L, pictures
    bounds = (-OUT - .012, SHELF, 0), (OUT + .012, BOARD_BACK, BOARD_HIGH)

    def parts(self):
        field_ = Part('Field', L.FIELD, shapes=ring(), parts=[*(boxer(k, build) for k, build in enumerate(L.BUILDS)), lever(0), lever(1), lamps(), flat_glow('BlastGlow', (0, 0), .40, 'white', .002), sprites()])
        return [Part('Bench', shapes=legs() + bench() + shelf() + board()), *bulbs_at(*places_of_bulbs(), BOARD_FRONT - .012), display(BOARD_FRONT + .006, SHOWN + .020), field_]

    def body(self):
        """What stops people, and where the game offers to play: the bench, the board, and the air over the ring."""
        blocks = [box(PAINT, (-OUT, FRONT, 0), (OUT, BACK, TOP)), box(PAINT, (-OUT, SHELF, TOP - .10), (OUT, FRONT, TOP)), box(PAINT, (-OUT, BOARD_FRONT, .4), (OUT, BOARD_BACK, BOARD_HIGH)),
                  box(PAINT, (-L.RING, L.FIELD[1] - L.RING, TOP), (L.RING, L.FIELD[1] + L.RING, TOP + .12))]
        whole = merged(blocks)[0]
        return whole.v * U, whole.t


MACHINE = ScrapBoxers()
