"""A plan of the table, straight from layout.py, with the paths of balls over it.

python draw_plan.py <picture> [trace file from pinball-table.exe trace ...]
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import layout as L

SCALE, EDGE = 900, 30
NAMES = [  # what stands where, for people
    ('EL DIABLO', (.075, 1.532), 'red'), ('way up', (.229, .826), 'red'), ('loop', (.049, .935), 'red'), ('Lucky 38 and the Strip', (.345, 1.495), 'pink'),
    ('bottle caps', (.300, 1.243), 'orange'), ('Dinky', (.1165, .930), 'lightgreen'), ('Securitrons', (.3575, .955), 'violet'), ('the vault', (.3575, 1.040), 'gold'),
    ('mill', (.4785, 1.030), 'white'), ('REPCON rocket', (.5775, .930), 'tomato'), ('HELIOS mirrors', (.440, .765), 'white'), ('Nuka-Cola', (.080, .632), 'red'),
    ('the five places', (.345, .655), 'orange'), ('Hoover Dam', (.345, .545), 'deepskyblue'), ('plunger', (.7175, .070), 'white'), ('kickback', (.0365, .275), 'lightgreen'),
    ('flippers', (.345, .200), 'white'), ('N  E  W', (.345, 1.283), 'orange')]
STUFF = {'Steel': (150, 170, 190), 'Rubber': (230, 120, 60), 'Wood': (150, 100, 60)}


def spot(point):
    return EDGE + point[0] * SCALE, EDGE + (L.LENGTH - point[1]) * SCALE


def ring(draw, at, radius, **look):
    x, y = spot(at)
    r = radius * SCALE
    draw.ellipse((x - r, y - r, x + r, y + r), **look)


def paths(size, file):
    """How often a ball was at each place, as light: on the wood blue, on the rail red."""
    rows = np.loadtxt(file)
    glow = np.zeros((size[1], size[0], 3))
    x, y = spot((rows[:, 0], rows[:, 1]))
    x, y = x.astype(int).clip(0, size[0] - 1), y.astype(int).clip(0, size[1] - 1)
    for kind, colour in ((1, (.35, .7, 1)), (2, (1, .35, .3)), (3, (.4, 1, .4))):
        here = rows[:, 3] == kind
        np.add.at(glow, (y[here], x[here]), colour)
    return np.minimum(glow, 1.4) * 130


def main():
    size = (int(L.WIDTH * SCALE) + 2 * EDGE, int(L.LENGTH * SCALE) + 2 * EDGE)
    ground = np.full((size[1], size[0], 3), 18.0)
    if len(sys.argv) > 2:
        ground += paths(size, sys.argv[2])
    image = Image.fromarray(ground.clip(0, 255).astype('u1'))
    draw = ImageDraw.Draw(image)
    for lamp in L.LAMPS:
        ring(draw, lamp.at, lamp.size, outline=tuple(int(c * 255) for c in lamp.colour))
    for zone in L.ZONES:
        ring(draw, zone.at, zone.radius, outline=(70, 110, 70))
    for wall in L.WALLS:
        draw.line([spot(p) for p in wall.points], fill=(240, 220, 60) if wall.part else STUFF[wall.stuff], width=3)
    for target in (*L.SECURITRONS, *L.STANDUPS):
        draw.line([spot(p) for p in L.target_line(target)], fill=(255, 80, 200), width=5)
    for post in L.POSTS:
        ring(draw, post.at, post.radius, outline=(230, 120, 60), width=2)
    draw.line([spot(p) for p in L.TRACK], fill=(230, 60, 60), width=3)
    for side in (1, -1):
        pivot = L.FLIPPER_PIVOT if side > 0 else L.mirror(L.FLIPPER_PIVOT)
        for angle, colour in ((L.FLIPPER_REST, (240, 240, 240)), (L.FLIPPER_UP, (90, 90, 90))):
            tip = (pivot[0] + side * L.FLIPPER_LENGTH * L.cos(L.radians(angle)), pivot[1] + L.FLIPPER_LENGTH * L.sin(L.radians(angle)))
            draw.line([spot(pivot), spot(tip)], fill=colour, width=int(2 * L.FLIPPER_TIP * SCALE))
    letters = ImageFont.truetype('bahnschrift.ttf', 19)
    for words, at, colour in NAMES:
        draw.text(spot(at), words, font=letters, fill=colour, anchor='mm', stroke_width=3, stroke_fill=(18, 18, 18))
    image.save(sys.argv[1])


if __name__ == '__main__':
    main()
