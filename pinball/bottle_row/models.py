"""Bottle Row, built entirely from turned, bent and cut pieces in metres."""
from dataclasses import replace
from math import cos, pi, sin

import numpy as np

from machine import display
from solids import (BRASS, CREAM, INK, PAINT, RED, STEEL, TEAL, U, WHITE, Look,
                    Part, box, lathe, merged, moved, plate, quad, tube)
from . import layout as L
from . import pictures

IRON = Look("steel", shine=.72, gloss=48, glow=.13)
PINE = Look("planks", shine=.1, glow=.22)
SACK = Look("canvas", shine=.03, glow=.25)
PAINTED = Look("enamel", glow=.60)
POINTS = Look("payout", glow=.60)
GLAZE = Look(shine=.84, gloss=64, glow=.32)
BULB = Look(bright=True)
AMBER = (.98, .56, .08)
DARK = (.16, .19, .20)
AQUA = (.06, .84, .68)
CHERRY = (.80, .085, .045)


def disk(at, radius, colour, look=PAINT, thick=.004):
    """A round face on a board, pointing towards the firing line."""
    face = lathe(look, [(radius, 0), (radius, thick), (0, thick)], colour, 16)
    return moved(face, at, lean=90)


def target(index):
    kind = L.ORDER[index]
    profile = L.PROFILES[kind]
    parts = []
    if kind == "Tin":
        outline = [(half, z) for z, half in profile]
        outline += [(-half, z) for z, half in reversed(profile)]
        for shape in plate(IRON, outline, -.018, .018, STEEL):
            parts.append(moved(shape, lean=90))
        parts += [
            box(PAINT, (-.129, -.025, .332), (.129, .018, .351), DARK),
            box(PAINT, (-.070, -.025, .282), (.070, -.018, .318), INK),
            box(PAINT, (-.077, -.025, .255), (.077, -.018, .279), CHERRY),
        ]
        for side in (-1, 1):
            parts.append(disk((side * .032, -.026, .30), .011, AMBER, BULB))
            parts.append(disk((side * .108, -.020, .18), .009, BRASS))
        for layer, colour in enumerate((RED, CREAM, RED)):
            parts.append(disk((0, -.021 - .006 * layer, .115), .099 - .032 * layer, colour))
    else:
        rows = [(0, 0), *((half, z) for z, half in profile), (0, profile[-1][0])]
        parts.append(lathe(GLAZE, rows, CHERRY if kind == "Can" else AQUA, 16))
        if kind == "Can":
            for z in (.008, .205):
                parts.append(lathe(IRON, [(.092, z), (.104, z), (.104, z + .012), (.093, z + .012)], STEEL, 16))
            parts.append(lathe(PAINT, [(.101, .08), (.101, .155)], CREAM, 16))
            parts.append(disk((0, -.102, .118), .032, CHERRY))
        else:
            parts.append(lathe(PAINT, [(.078, .07), (.078, .16)], AMBER, 16))
            parts.append(lathe(IRON, [(.045, .357), (.045, .381), (0, .381)], BRASS, 16))
            parts.append(disk((0, -.078, .115), .035, TEAL))
    shoe = [box(IRON, (-.101, -.05, -.04), (.101, .05, 0), DARK),
            disk((0, -.05, -.018), .013, BRASS)]
    return Part(f"Carrier{index}", L.origin(index), shapes=shoe,
                parts=[Part(f"Target{index}", shapes=parts)])


def chains():
    out = []
    for row in range(L.LANES):
        z = L.LOW_RAIL + row * L.PITCH - .056
        links = []
        for k in range(-21, 21):
            x = k * .10
            loop = [(x + .056 * cos(a), L.RANGE - .04, z + .024 * sin(a))
                    for a in np.arange(12) * pi / 6]
            links.append(tube(IRON, loop, .008, STEEL if k % 2 else BRASS, 6, closed=True))
        out.append(Part(f"Chain{row}", shapes=links, keeps=True))
    return out


def rifle():
    """A tethered arcade gun. Its axis is the turntable on the counter."""
    pieces = [
        box(PINE, (-.042, -.315, -.091), (.042, .27, -.015), edge=.008),
        box(IRON, (-.049, -.318, -.093), (.049, -.291, -.010), DARK),
        box(IRON, (-.045, -.15, -.037), (.045, .225, .039), DARK, edge=.007),
        box(PINE, (-.048, -.155, -.044), (.048, .30, -.031)),
        box(IRON, (-.008, .538, .013), (.008, .555, .048), DARK),
        box(PAINT, (-.005, .535, .042), (.005, .55, .052), AMBER),
        tube(IRON, [(0, 0, .01), (0, .61, .01)], .024, DARK, 14),
        tube(IRON, [(0, .56, .01), (0, .59, .01)], .026, BRASS, 14),
        tube(IRON, [(.02, -.08, .025), (.093, -.071, .045)], .012, STEEL),
        lathe(PAINT, [(0, -.018), (.017, -.01), (.017, .01), (0, .018)], BRASS, 10,
              (.093, -.071, .045)),
    ]
    for x in (-.025, .025):
        pieces.append(box(IRON, (x - .007, -.085, .034), (x + .007, -.055, .059), BRASS))
    for y in (.11, .235):
        pieces.append(box(IRON, (-.047, y, -.093), (.047, y + .019, -.012), BRASS))
    flash = []
    for k in range(8):
        angle = k * pi / 4
        end = (.077 * cos(angle), .71 + .087 * (k % 2), .01 + .077 * sin(angle))
        flash.append(tube(BULB, [(0, .61, .01), end], .011, AMBER, 5))
    return Part("Rifle", L.AXLE, shapes=pieces, parts=[Part("Flash", shapes=flash, hidden=True)])


def bench():
    out = [
        box(PINE, (-L.OUTER, 0, 0), (L.OUTER, .39, .83)),
        box(IRON, (-L.OUTER, -.065, .83), (L.OUTER, .49, .901), TEAL, edge=.012),
        box(IRON, (-L.OUTER, -.08, .81), (L.OUTER, -.067, .845), BRASS),
        quad(PAINTED, (-.86, -.004, .215), (1.72, 0, 0), (0, 0, .43)),
        lathe(IRON, [(.15, .901), (.15, .927), (.073, .94), (.055, 1.10)], DARK, 24,
              (0, L.AXLE[1], 0)),
    ]
    for side in (-1, 1):
        x = side * (L.OUTER - .075)
        for y in (.25, 1.54, 2.79, L.DEPTH - .08):
            out.append(box(PINE, (x - .072, y - .07, 0), (x + .072, y + .07, 1.12)))
        for z in (.42, 1.044):
            out.append(box(IRON, (x - .06, .15, z), (x + .06, L.DEPTH - .01, z + .075), TEAL))
        for x in (.98 * side, 1.72 * side):
            out.append(disk((x, -.003, .39), .036, BRASS, IRON))
        for k in range(7):
            x = side * (.37 + k * .068)
            out.append(lathe(IRON, [(.024, .901), (.024, .923), (.020, .936), (.020, .96), (0, .966)],
                             BRASS, 10, (x, .16, 0)))
    # Slack links between the bolted base and its steel tether.
    for k in range(15):
        t = k / 14
        x = .063 + .397 * t
        y = .24 - .145 * sin(pi * t)
        z = .925 + .10 * (1 - t) ** 3
        loop = [(x + .022 * cos(a), y + .013 * sin(a) * (k % 2), z + .013 * sin(a) * (1 - k % 2))
                for a in np.arange(12) * pi / 6]
        out.append(tube(IRON, loop, .004, STEEL, 5, closed=True))
    return out


def sandbags():
    """Overlapping sacks with staggered seams at the back of the range."""
    sack = lathe(SACK, [(0, -.50), (.75, -.49), (.99, -.30), (1, .26), (.75, .49), (0, .50)], WHITE, 12)
    out = []
    for row in range(9):
        count = 6 + row % 2
        pitch = 4.44 / count
        scale = np.array([pitch * .52, .155, .255])
        normal = sack.n / scale
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
        for k in range(count):
            at = ((k + .5) * pitch - 2.22, 4.75, .13 + row * .243)
            out.append(replace(sack, v=sack.v * scale + at, n=normal))
    return out


def panel():
    board = [box(PAINT, (-L.OUTER, 3.98, 2.07), (L.OUTER, 4.76, L.HEIGHT), TEAL, edge=.02),
             box(PAINT, (-.635, 3.954, 2.12), (.635, 3.982, 2.58), INK),
             quad(PAINTED, (-2.16, 3.958, 2.223), (1.44, 0, 0), (0, 0, .36)),
             quad(POINTS, (.72, 3.958, 2.223), (1.44, 0, 0), (0, 0, .36))]
    for z in (2.09, 2.60):
        board.append(box(IRON, (-2.28, 3.949, z), (2.28, 4, z + .025), BRASS))
    for x in (-2.075, 2.075):
        board.append(box(PINE, (x - .225, 3.89, .05), (x + .225, 4.88, 2.09)))
        for z in (.25, .84, 1.4, 1.96):
            board.append(disk((x, 3.885, z), .08, BRASS, IRON))
            board.append(disk((x, 3.874, z), .044, DARK))
    for row in range(L.LANES):
        z = L.LOW_RAIL + row * L.PITCH - .06
        board.append(box(IRON, (-2.05, 4.1, z - .045), (2.05, 4.30, z + .03), DARK))
    lamps = []
    for k, x in enumerate(L.LAMPS):
        board.append(disk((x, 3.96, 2.165), .044, DARK))
        lamp = disk((x, 3.951, 2.165), .034, AMBER, BULB)
        lamps.append(Part(f"Lamp{k:02d}", shapes=[lamp]))
    for k in range(2):
        bulbs = [disk((x, 3.93, 2.632), .014, CREAM, BULB) for x in np.arange(-2.12 + .12 * k, 2.12, .24)]
        lamps.append(Part(f"Bulbs{k + 1}", shapes=bulbs))
    return [Part("Cabinet", shapes=board + bench() + sandbags()), *lamps,
            display(front=3.941, base=2.183, wide=1.15)]


def feedback():
    sight = []
    hit = []
    for k in range(4):
        dx, dz = cos(k * pi / 2), sin(k * pi / 2)
        sight.append(tube(BULB, [(.023 * dx, 0, .023 * dz), (.065 * dx, 0, .065 * dz)], .005, CREAM, 6))
        dx, dz = cos((k + .5) * pi / 2), sin((k + .5) * pi / 2)
        hit.append(tube(BULB, [(.05 * dx, 0, .05 * dz), (.138 * dx, 0, .138 * dz)], .012, AMBER, 6))
    sight.append(disk((0, -.001, 0), .008, RED, BULB))
    return [Part("Sight", shapes=sight, hidden=True), Part("Hit", shapes=hit, hidden=True),
            Part("Miss", shapes=[disk((0, 0, 0), .04, DARK)], hidden=True)]


class BottleRow:
    folder = "bottle_row"
    name = "BottleRow"
    layout = L
    pictures = pictures
    bounds = ((-L.OUTER, -.08, 0), (L.OUTER, L.DEPTH, L.HEIGHT))

    def parts(self):
        carriers = [target(index) for index in range(len(L.ORDER))]
        field = Part("Field", parts=[*chains(), *carriers, rifle(), *feedback()])
        return [*panel(), field]

    def body(self):
        blocks = [
            box(PAINT, (-L.OUTER, -.08, 0), (L.OUTER, .49, .901)),
            box(PAINT, (-L.OUTER, 3.89, 0), (L.OUTER, L.DEPTH, L.HEIGHT)),
            box(PAINT, (-.1, .08, .9), (.1, .45, 1.19)),
        ]
        for x in (-L.OUTER + .075, L.OUTER - .075):
            blocks.append(box(PAINT, (x - .075, .49, 0), (x + .075, 3.89, 1.12)))
        whole = merged(blocks)[0]
        return whole.v * U, whole.t


MACHINE = BottleRow()
