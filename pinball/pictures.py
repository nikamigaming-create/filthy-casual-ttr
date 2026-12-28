"""Draws every picture on the table: playfield, backglass, cabinet, lamps, letters of the score display.

python pictures.py <folder>     writes them as .dds; with --look also as .png

All of it is our own drawing, made from layout.py. Nothing here comes from the game.
"""
import io
import struct
import sys
from math import atan2, cos, degrees, pi, radians, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import layout as L

INK, PAPER, GOLD, RUST = (24, 14, 26), (250, 232, 196), (247, 178, 60), (178, 60, 34)
FONTS = dict(title='MAGNETOB.TTF', deco='BROADW.TTF', plain='bahnschrift.ttf', bold='impact.ttf', show='SHOWG.TTF')


def font(kind, size):
    return ImageFont.truetype(FONTS[kind], max(6, int(size)))


# ------------------------------------------------------------------ files the game reads


def dds(image, alpha=False):
    """A compressed texture with all its smaller copies."""
    kind = 'DXT5' if alpha else 'DXT1'
    levels, picture = [], image.convert('RGBA')
    while True:
        file = io.BytesIO()
        padded = picture if min(picture.size) >= 4 else picture.resize((max(4, picture.width), max(4, picture.height)))
        padded.save(file, 'DDS', pixel_format=kind)
        levels.append(file.getvalue()[128:])
        if max(picture.size) == 1:
            break
        picture = picture.resize((max(1, picture.width // 2), max(1, picture.height // 2)), Image.BOX)
    head = struct.pack('<4s7I44x', b'DDS ', 124, 0xA1007, image.height, image.width, len(levels[0]), 0, len(levels))
    return head + struct.pack('<2I4s5I', 32, 4, kind.encode(), 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0, 0, 0, 0) + b''.join(levels)


def noise(high, wide, cells, seed, octaves=5):
    """Soft unevenness between 0 and 1."""
    dice, total, weight = np.random.default_rng(seed), np.zeros((high, wide), 'f4'), 0
    for k in range(octaves):
        n = cells * 2 ** k
        grid = Image.fromarray(dice.random((max(2, n * high // wide), n)).astype('f4'))
        total += np.asarray(grid.resize((wide, high), Image.BICUBIC)) * .55 ** k
        weight += .55 ** k
    return total / weight


def blend(stops, at):
    """Colours along a scale."""
    places = [s[0] for s in stops]
    return np.stack([np.interp(at, places, [s[1][k] for s in stops]) for k in range(3)], -1)


def star(at, radius, inner, points=5, turn=-90):
    return [(at[0] + (radius if k % 2 == 0 else inner) * cos(radians(turn + 180 * k / points)),
             at[1] + (radius if k % 2 == 0 else inner) * sin(radians(turn + 180 * k / points))) for k in range(2 * points)]


def words(draw, at, text, face, fill, stroke=0, anchor='mm', stroke_fill=INK):
    draw.text(at, text, font=face, fill=fill, anchor=anchor, stroke_width=int(stroke), stroke_fill=stroke_fill)


def machine_name(draw, at, text, face, fill, stroke=0, stroke_fill=INK, slash=.10):
    """The machine is spelled with a zero. It is crossed, as on an old computer, so that nobody takes it for an O."""
    words(draw, at, text, face, fill, stroke, stroke_fill=stroke_fill)
    before = text[:text.index('0')]
    start = at[0] - face.getlength(text) / 2 + face.getlength(before)
    left, top, right, bottom = draw.textbbox((start, at[1]), '0', font=face, anchor='lm')
    across, down = (right - left) * .20, (bottom - top) * .16
    draw.line([(left + across, bottom - down), (right - across, top + down)], fill=stroke_fill, width=max(2, int((bottom - top) * slash)))


def words_on_arc(image, middle, radius, text, face, fill, start, inside=False, stroke=0):
    """Letters around a circle; ``start`` is the angle of their middle, 0 at the top, clockwise."""
    widths = [face.getlength(c) * 1.06 for c in text]
    turn = start - (-1 if inside else 1) * degrees(sum(widths) / 2 / radius)
    for c, wide in zip(text, widths):
        step = degrees(wide / radius) * (-1 if inside else 1)
        turn += step / 2
        size = int(face.size * 2)
        tile = Image.new('RGBA', (size, size))
        words(ImageDraw.Draw(tile), (size / 2, size / 2), c, face, fill, stroke)
        tile = tile.rotate(-turn + (180 if inside else 0), Image.BICUBIC)
        at = middle[0] + radius * sin(radians(turn)), middle[1] - radius * cos(radians(turn))
        image.paste(tile, (int(at[0] - size / 2), int(at[1] - size / 2)), tile)
        turn += step / 2


# ------------------------------------------------------------------ shapes of the Mojave, for all pictures


def ridge(draw, wide, base, high, seed, fill, line=None, step=9, mesas=True):
    """A line of hills or table mountains from edge to edge."""
    dice = np.random.default_rng(seed)
    x, y, points = -20, base, [(-20, base + 4000)]
    while x < wide + 40:
        flat = mesas and dice.random() < .3
        goal = base - high * dice.random()
        if flat:
            points += [(x, goal), (x + step * 9, goal + dice.normal() * 3)]
            x += step * 10
        else:
            points.append((x, (y + goal) / 2))
            y = goal
            x += step * (1 + 2 * dice.random())
    draw.polygon([*points, (wide + 60, base + 4000)], fill=fill)
    if line:
        draw.line(points[1:], fill=line, width=max(2, step // 5), joint='curve')


def cactus(draw, at, size, fill):
    x, y = at
    w = size * .13
    draw.rounded_rectangle((x - w, y - size, x + w, y), w, fill=fill)
    for side, low, high in ((-1, .35, .72), (1, .50, .86)):
        a = x + side * size * .30
        draw.rounded_rectangle((min(x, a) - w * .7, y - size * low - w * .8, max(x, a) + w * .7, y - size * low + w * .8), w * .7, fill=fill)
        draw.rounded_rectangle((a - w * .75, y - size * high, a + w * .75, y - size * low + w * .7), w * .7, fill=fill)


def tower_38(draw, x, base, size, fill, light):
    """A casino tower with a round crown, of our own drawing."""
    draw.polygon([(x - size * .045, base), (x - size * .03, base - size * .78), (x + size * .03, base - size * .78), (x + size * .045, base)], fill=fill)
    draw.ellipse((x - size * .13, base - size * .90, x + size * .13, base - size * .76), fill=fill)
    draw.ellipse((x - size * .08, base - size * .96, x + size * .08, base - size * .84), fill=fill)
    draw.line((x, base - size * .95, x, base - size * 1.12), fill=fill, width=max(2, int(size * .012)))
    for k in range(-5, 6):
        a = x + k * size * .022
        draw.ellipse((a - size * .006, base - size * .835, a + size * .006, base - size * .823), fill=light)
    for k in range(11):
        y = base - size * (.08 + .06 * k)
        draw.line((x - size * .012, y, x + size * .012, y), fill=light, width=max(1, int(size * .008)))


def skyline(draw, middle, base, size, fill, lights, seed=3):
    dice = np.random.default_rng(seed)
    for k in range(-13, 14):
        wide, high = size * (.05 + .05 * dice.random()), size * (.18 + .42 * dice.random()) * (1 - abs(k) / 26)
        x = middle + k * size * .095
        draw.rectangle((x - wide / 2, base - high, x + wide / 2, base + 4), fill=fill)
        if dice.random() < .4:
            draw.polygon([(x - wide / 2, base - high), (x, base - high * 1.25), (x + wide / 2, base - high)], fill=fill)
        for row in range(int(high / (size * .03))):
            for column in range(int(wide / (size * .016))):
                if dice.random() < .5:
                    a, b = x - wide / 2 + (column + .35) * size * .016, base - high + (row + .6) * size * .03
                    draw.rectangle((a, b, a + size * .006, b + size * .012), fill=lights[dice.integers(len(lights))])
    tower_38(draw, middle, base, size, fill, lights[0])


def coaster_drawn(draw, left, right, base, size, rail, wood, thick):
    """A big dipper with a loop, before the hills."""
    x = np.linspace(left, right, 400)
    s = (x - left) / (right - left)
    y = base - size * (.18 + .75 * np.exp(-((s - .24) / .11) ** 2) + .42 * np.exp(-((s - .56) / .09) ** 2) + .24 * np.exp(-((s - .85) / .07) ** 2))
    for k in range(0, 400, 7):
        draw.line((x[k], y[k], x[k], base), fill=wood, width=max(1, thick // 3))
        if k + 7 < 400:
            for low in np.arange(y[k] + size * .05, base, size * .14):
                draw.line((x[k], low, x[k + 7], low + size * .12), fill=wood, width=max(1, thick // 4))
    draw.line(list(zip(x, y)), fill=rail, width=thick, joint='curve')
    ring = size * .25
    at = left + (right - left) * .70, base - size * .20 - ring
    draw.ellipse((at[0] - ring, at[1] - ring, at[0] + ring, at[1] + ring), outline=rail, width=thick)


def rocket(draw, at, size, turn, body=(236, 226, 204), fins=(196, 44, 32), flame=True):
    c, s = cos(radians(turn)), sin(radians(turn))

    def place(points):
        return [(at[0] + size * (px * c - py * s), at[1] + size * (px * s + py * c)) for px, py in points]
    if flame:
        draw.polygon(place([(-.09, .42), (-.13, .62), (-.05, .58), (0, .92), (.05, .58), (.13, .62), (.09, .42)]), fill=(255, 170, 50))
        draw.polygon(place([(-.05, .42), (0, .72), (.05, .42)]), fill=(255, 244, 190))
    draw.polygon(place([(-.10, .10), (-.27, .50), (-.10, .40)]), fill=fins, outline=INK)
    draw.polygon(place([(.10, .10), (.27, .50), (.10, .40)]), fill=fins, outline=INK)
    hull = [(.13 * sin(pi * min(1, k / 13)) ** .7 if k < 14 else .10, -.55 + .98 * k / 20) for k in range(21)]
    hull = [(max(w, .004 + .13 * sin(pi / 2 * min(1, (y + .55) / .45))) if y < -.1 else .13 - .05 * (y + .1), y) for w, y in hull]
    draw.polygon(place([(-w, y) for w, y in hull] + [(w, y) for w, y in reversed(hull)]), fill=body, outline=INK)
    draw.polygon(place([(-w, y) for w, y in hull[:6]] + [(w, y) for w, y in reversed(hull[:6])]), fill=fins, outline=INK)
    window = place([(0, -.10)])[0]
    r = size * .055
    draw.ellipse((window[0] - r, window[1] - r, window[0] + r, window[1] + r), fill=(90, 190, 220), outline=INK, width=max(1, int(size * .012)))


def night(wide, high, stops, seed, stars=.00045):
    """An evening sky as numbers, with stars where it is dark."""
    y = np.linspace(0, 1, high)[:, None] + (noise(high, wide, 5, seed) - .5) * .10
    sky = blend(stops, y).astype('f4')
    dice = np.random.default_rng(seed)
    for k in range(int(wide * high * stars)):
        a, b = dice.integers(wide), int(high * .62 * dice.random() ** 1.6)
        size = dice.random() ** 6 * 3
        sky[max(0, int(b - size)):int(b + size) + 1, max(0, int(a - size / 3)):int(a + size / 3) + 1] = (255, 244, 214)
    return sky


def grain(image, seed, much=9):
    """Print on old paper: a little speckle and wear."""
    pixels = np.asarray(image.convert('RGB'), 'f4')
    dice = np.random.default_rng(seed)
    speckle = dice.normal(0, much, pixels.shape[:2])[..., None] + (noise(*pixels.shape[:2], 9, seed) - .5)[..., None] * 34
    return Image.fromarray((pixels + speckle).clip(0, 255).astype('u1'))


# ------------------------------------------------------------------ the playfield

FIELD = (2048, 4096)
PX, PY = FIELD[0] / L.WIDTH, FIELD[1] / L.LENGTH


def spot(point):
    return point[0] * PX, (L.LENGTH - point[1]) * PY


def disc(draw, at, radius, **look):
    x, y = spot(at)
    draw.ellipse((x - radius * PX, y - radius * PY, x + radius * PX, y + radius * PY), **look)


def insert_shape(lamp, grow=1.0):
    """The outline of a lamp in the wood, in metres about its place."""
    r = lamp.size * grow
    if lamp.shape == 'arrow':
        a, c, s = r * 1.05, cos(radians(lamp.turn)), sin(radians(lamp.turn))
        points = [(0, 1.25 * a), (.72 * a, .10 * a), (.36 * a, .10 * a), (.36 * a, -.95 * a), (-.36 * a, -.95 * a), (-.36 * a, .10 * a), (-.72 * a, .10 * a)]
        return [(x * c - y * s, x * s + y * c) for x, y in points]
    return [(r * cos(2 * pi * k / 40), r * sin(2 * pi * k / 40)) for k in range(40)]


def lamp_words(draw, at, lamp, scale, fill):
    if not lamp.says or lamp.name.startswith('Mode') or lamp.name == 'FinalMode':
        return
    lines = lamp.says.split(' ')
    longest = max(len(w) for w in lines)
    size = lamp.size * scale * (1.35 if longest == 1 else 1.0 if longest == 2 else 2.6 / longest)
    for k, line in enumerate(lines):
        words(draw, (at[0], at[1] + (k - (len(lines) - 1) / 2) * size * .95), line, font('bold', size), fill)


def desert():
    """The ground of the playfield: evening over the Mojave at the top, the hot sand towards the player."""
    wide, high = FIELD
    y = np.linspace(L.LENGTH, 0, high)[:, None] + (noise(high, wide, 4, 11) - .5) * .16
    ground = blend([(0, (96, 30, 34)), (.16, (176, 62, 34)), (.38, (232, 128, 46)), (.60, (248, 178, 84)), (.80, (214, 92, 74)), (.98, (118, 44, 104)), (1.18, (44, 30, 92)), (1.55, (12, 14, 44))], y).astype('f4')
    # Rays from the middle of the ring.
    a = (np.arange(wide) / PX)[None, :] - L.MIDDLE
    b = (L.LENGTH - np.arange(high) / PY)[:, None] - .545
    way, far = np.arctan2(b, a), np.hypot(a, b)
    ray = np.clip(np.sin(way * 18) * 9, -1, 1) * np.clip((.62 - far) / .34, 0, 1)
    ground += ray[..., None] * np.array((26, 22, 10), 'f4')
    # Wind lines in the sand.
    ripple = np.sin((b * 260 + 5 * np.sin(a * 13) + noise(high, wide, 6, 5) * 14)) > .92
    ground[(ripple & (b < .2) & (far > .19))] *= .86
    return ground


def playfield():
    pixels = desert()
    dice = np.random.default_rng(8)
    for _ in range(900):
        x, y = dice.integers(FIELD[0]), dice.integers(int(FIELD[1] * .30))
        r = dice.integers(1, 4)
        pixels[y:y + r, x:x + r] = (255, 246, 220)
    image = Image.fromarray(pixels.clip(0, 255).astype('u1'))
    draw = ImageDraw.Draw(image)
    m = PX

    # The river on the right and the road through the middle.
    river = [(.690, .62), (.640, .55), (.665, .46), (.610, .37), (.640, .30), (.560, .22), (.585, .12), (.52, 0)]
    curve = [p[:2] for p in L.smooth([(*p, 0) for p in river], 14)]
    draw.line([spot(p) for p in curve], fill=INK, width=int(.040 * m), joint='curve')
    draw.line([spot(p) for p in curve], fill=(44, 120, 160), width=int(.034 * m), joint='curve')
    draw.line([spot((x - .006, y)) for x, y in curve], fill=(110, 190, 206), width=int(.005 * m), joint='curve')
    road = [(.10, .0), (.16, .12), (.115, .24), (.175, .36), (.150, .50), (.215, .63), (.300, .70), (.345, .78), (.3575, .92)]
    curve = [p[:2] for p in L.smooth([(*p, 0) for p in road], 14)]
    draw.line([spot(p) for p in curve], fill=INK, width=int(.036 * m), joint='curve')
    draw.line([spot(p) for p in curve], fill=(74, 62, 70), width=int(.031 * m), joint='curve')
    for k in range(0, len(curve) - 3, 5):
        draw.line([spot(p) for p in curve[k:k + 3]], fill=GOLD, width=int(.0028 * m))
    for at, size in (((.245, .455), .045), ((.450, .465), .040), ((.055, .545), .032), ((.600, .690), .038), ((.115, .665), .036), ((.300, .260), .030), ((.420, .245), .026)):
        x, y = spot(at)
        cactus(draw, (x + 5, y + 5), size * m, INK)
        cactus(draw, (x, y), size * m, (60, 104, 66))
    rocket(draw, spot((.505, .620)), .085 * m, 24)

    # Where each shot leads: a dashed way and its name.
    ways = [('Dinky', L.DINKY, 'DINKY', (150, 230, 110)), ('Coaster', L.COASTER_IN, 'EL DIABLO', (255, 90, 60)), ('Vault', (.3575, .93), 'THE VAULT', GOLD),
            ('Mill', L.MILL, 'THE MILL', PAPER), ('Repcon', L.REPCON, 'REPCON', (255, 120, 70)), ('LeftLoop', (.0365, .90), 'LOOP', (110, 190, 255)), ('RightLoop', (.6535, .90), 'LOOP', (110, 190, 255))]
    lamps = {lamp.name: lamp for lamp in L.LAMPS}
    for name, goal, text, colour in ways:
        lamp = lamps[name]
        a, b = np.array(lamp.at), np.array(goal)
        way = (b - a) / np.linalg.norm(b - a)
        for k in range(4):
            p, q = a - way * (.045 + .020 * k), a - way * (.056 + .020 * k)
            draw.line([spot(p), spot(q)], fill=INK, width=int((.0115 - .0018 * k) * m))
            draw.line([spot(p), spot(q)], fill=colour, width=int((.0080 - .0018 * k) * m))
        tile = Image.new('RGBA', (int(.13 * m), int(.03 * m)))
        words(ImageDraw.Draw(tile), (tile.width / 2, tile.height / 2), text, font('deco', .0135 * m), PAPER, .0016 * m)
        side = -lamp.turn if abs(lamp.turn) > 1 else 0
        tile = tile.rotate(-side, Image.BICUBIC, expand=True)
        x, y = spot(b - way * (.075 if name == 'Vault' else .030) if 'Loop' not in name else a + way * .042)
        image.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)

    ring_of_places(image, draw)
    # Under the bumpers, the lanes and in the shooter lane.
    for x, y in L.BUMPERS:
        for r, fill in ((.062, INK), (.059, GOLD), (.052, INK), (.050, RUST)):
            disc(draw, (x, y), r, fill=fill)
        for k in range(16):
            a = 2 * pi * k / 16
            disc(draw, (x + .0555 * cos(a), y + .0555 * sin(a)), .0024, fill=PAPER)
    words(draw, spot((L.MIDDLE + .012, 1.262)), 'VEGAS', font('title', .030 * m), PAPER, .003 * m)
    for k in range(11):
        y = .20 + .085 * k
        draw.polygon([spot(p) for p in ((L.SHOOTER, y + .03), (L.SHOOTER + .012, y), (L.SHOOTER, y + .008), (L.SHOOTER - .012, y))], fill=GOLD, outline=INK)
    for number, power in enumerate(('GOODSPRINGS', 'PRIMM', 'NOVAC', 'VEGAS')):
        tile = Image.new('RGBA', (int(.14 * m), int(.02 * m)))
        words(ImageDraw.Draw(tile), (tile.width / 2, tile.height / 2), power, font('plain', .012 * m), PAPER, .0012 * m)
        tile = tile.rotate(90, expand=True)
        x, y = spot((L.SHOOTER, .30 + .24 * number))
        image.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)
    machine_name(draw, spot((L.MIDDLE, .218)), "Astr0's", font('title', .044 * m), PAPER, .0036 * m)
    words(draw, spot((L.MIDDLE, .184)), 'FUNHOUSE', font('deco', .017 * m), GOLD, .0026 * m)

    # The lamps when they are dark: coloured glass in a brass rim.
    for lamp in L.LAMPS:
        x, y = spot(lamp.at)
        rim = [(x + a * PX, y - b * PY) for a, b in insert_shape(lamp, 1.22)]
        glass = [(x + a * PX, y - b * PY) for a, b in insert_shape(lamp, 1.04)]
        draw.polygon(rim, fill=INK)
        draw.polygon([(x + a * PX, y - b * PY) for a, b in insert_shape(lamp, 1.15)], fill=(214, 170, 92))
        draw.polygon(glass, fill=tuple(int(255 * (.10 + .34 * c)) for c in lamp.colour))
        lamp_words(draw, (x, y), lamp, PX, tuple(int(255 * (.30 + .5 * c)) for c in lamp.colour))
    return grain(image, 2, 5)


def ring_of_places(image, draw):
    """The five places of the Mojave around the dam: the heart of the table."""
    m, at = PX, (L.MIDDLE, .545)
    for r, fill in ((.134, INK), (.131, GOLD), (.127, INK), (.124, (92, 34, 62)), (.052, INK), (.050, GOLD), (.046, (32, 60, 104))):
        disc(draw, at, r, fill=fill)
    x, y = spot(at)
    for k in range(10):
        a = radians(18 + 36 * k)
        draw.line((x + .053 * m * cos(a), y + .053 * m * sin(a), x + .123 * m * cos(a), y + .123 * m * sin(a)), fill=(124, 52, 70) if k % 2 else (74, 24, 54), width=int(.010 * m))
    for lamp in L.LAMPS:
        if lamp.name.startswith('Mode'):
            turn = degrees(atan2(lamp.at[0] - at[0], lamp.at[1] - at[1]))
            low = abs(turn) > 100
            words_on_arc(image, (x, y), (.1155 if not low else .1115) * m, lamp.says, font('deco', .0112 * m), PAPER, turn, inside=low, stroke=.0009 * m)
    words_on_arc(image, (x, y), .0405 * m, 'HOOVER', font('bold', .0085 * m), PAPER, 0)
    words_on_arc(image, (x, y), .0385 * m, 'DAM', font('bold', .0085 * m), PAPER, 180, inside=True)


def lamps_lit():
    """Every lamp as it shines, with its glow around it: a sheet of 8 by 8 squares, each 3.4 lamps wide."""
    side = 256
    sheet = Image.new('RGBA', (8 * side, 8 * side))
    for number, lamp in enumerate(L.LAMPS):
        scale = side / (LAMP_REACH * lamp.size)
        middle = side / 2
        outline = [(middle + a * scale, middle - b * scale) for a, b in insert_shape(lamp, 1.04)]
        shape = Image.new('L', (side, side))
        ImageDraw.Draw(shape).polygon(outline, fill=255)
        glow = np.asarray(shape.filter(ImageFilter.GaussianBlur(side * .085)), 'f4') / 255
        core = np.asarray(shape.filter(ImageFilter.GaussianBlur(1.2)), 'f4') / 255
        edge = np.minimum.outer(np.minimum(np.arange(side), side - 1 - np.arange(side)), np.minimum(np.arange(side), side - 1 - np.arange(side))) / (side * .12)
        colour = np.array(lamp.colour) * 255
        hot = np.asarray(shape.filter(ImageFilter.GaussianBlur(side * .06)), 'f4')[..., None] / 255
        pixels = colour + (255 - colour) * (hot ** 3 * .62)
        alpha = np.maximum(core, glow * .80 * np.clip(edge, 0, 1)) * 255
        tile = Image.fromarray(np.dstack([pixels, alpha]).clip(0, 255).astype('u1'))
        lamp_words(ImageDraw.Draw(tile), (middle, middle), lamp, scale, (60, 16, 10, 255))
        sheet.paste(tile, (number % 8 * side, number // 8 * side))
    for k, name in enumerate(GLOWS):
        sheet.paste(soft_light(name, side), ((63 - k) % 8 * side, (63 - k) // 8 * side))
    return sheet


LAMP_REACH = 4.4
GLOWS = ('amber', 'red', 'white', 'fire', 'smoke', 'flash')     # at the end of the sheet, backwards


def soft_light(name, side):
    """Soft light, fire, smoke and the flash of a gun."""
    y, x = np.mgrid[0:side, 0:side] / (side / 2) - 1 + 1 / side
    far, rough = np.hypot(x, y), noise(side, side, 4, 90 + len(name))
    fall = np.clip(1 - far, 0, 1)
    if name in ('amber', 'red', 'white'):
        colour = np.array(dict(amber=(255, 170, 50), red=(255, 70, 40), white=(255, 236, 190))[name], 'f4')
        return Image.fromarray(np.dstack([np.broadcast_to(colour, (side, side, 3)), 235 * fall ** 1.6]).clip(0, 255).astype('u1'))
    if name == 'flash':
        turn = np.arctan2(y, x)
        spikes = np.clip(1 - far / (.45 + .50 * np.abs(np.cos(turn * 3)) ** 8), 0, 1)
        return Image.fromarray(np.dstack([np.full((side, side), 255.), 200 + 55 * spikes, 90 + 160 * spikes, 255 * np.clip(spikes * 2.2, 0, 1)]).clip(0, 255).astype('u1'))
    body = np.clip((fall * 1.5 - (rough - .3) * 1.1) * 2.2, 0, 1)
    lit = np.clip(.55 - .45 * y + (rough - .5) * 1.3, 0, 1)
    if name == 'smoke':
        colour = blend([(0, (58, 44, 44)), (.6, (150, 118, 100)), (1, (232, 206, 176))], lit)
    else:
        colour = blend([(0, (150, 26, 8)), (.35, (250, 110, 20)), (.7, (255, 206, 90)), (1, (255, 252, 226))], np.clip(fall * 1.3 + (rough - .5) * .8, 0, 1))
    return Image.fromarray(np.dstack([colour, 255 * body]).clip(0, 255).astype('u1'))


# ------------------------------------------------------------------ backglass and cabinet

DUSK = [(0, (8, 10, 40)), (.35, (40, 26, 92)), (.60, (150, 46, 98)), (.78, (240, 112, 60)), (.90, (255, 196, 96)), (1, (255, 226, 150))]


def title(image, middle, top, size, second=True):
    """The name of the machine, with a shadow like an old sign."""
    glow = Image.new('RGBA', image.size)
    machine_name(ImageDraw.Draw(glow), (middle, top), "Astr0's", font('title', size), (255, 90, 40, 255), size * .10, stroke_fill=(255, 70, 30, 255))
    image.paste(glow.filter(ImageFilter.GaussianBlur(size * .16)), (0, 0), glow.filter(ImageFilter.GaussianBlur(size * .16)))
    draw = ImageDraw.Draw(image)
    machine_name(draw, (middle + size * .05, top + size * .06), "Astr0's", font('title', size), INK, size * .07)
    machine_name(draw, (middle, top), "Astr0's", font('title', size), (255, 236, 190), size * .045, stroke_fill=(196, 40, 30))
    if second:
        words(draw, (middle + size * .04, top + size * .86), 'FUNHOUSE', font('show', size * .72), INK, size * .06)
        words(draw, (middle, top + size * .82), 'FUNHOUSE', font('show', size * .72), GOLD, size * .035, stroke_fill=(120, 26, 40))


def backglass():
    wide, high = 2048, 1024
    image = Image.fromarray(night(wide, high, DUSK, 21).clip(0, 255).astype('u1'))
    draw = ImageDraw.Draw(image)
    draw.ellipse((1500, 90, 1720, 310), fill=(255, 240, 206))
    draw.ellipse((1560, 70, 1760, 270), fill=(34, 24, 84))
    skyline(draw, 1024, 800, 520, (30, 16, 60), [(255, 214, 120), (255, 120, 90), (130, 220, 255), (255, 130, 200)])
    ridge(draw, wide, 830, 90, 4, (92, 34, 60), INK)
    coaster_drawn(draw, 1180, 2060, 900, 470, (232, 52, 40), (230, 200, 160), 13)
    ridge(draw, wide, 905, 50, 9, (150, 56, 44), INK)
    # Our own long-necked friend, waving from the left.
    body = [(120, 1000), (150, 820), (210, 700), (225, 560), (200, 470), (240, 400), (340, 380), (440, 420), (450, 470), (350, 490), (330, 560), (360, 660), (420, 800), (440, 1000)]
    draw.polygon(body, fill=(74, 150, 84), outline=INK, width=9)
    draw.polygon([(250, 560), (320, 580), (360, 760), (370, 1000), (240, 1000), (230, 760)], fill=(214, 214, 130))
    draw.ellipse((300, 405, 340, 445), fill=PAPER, outline=INK, width=5)
    draw.ellipse((316, 418, 330, 432), fill=INK)
    for k in range(6):
        draw.polygon([(345 + 17 * k, 474 - k), (353 + 17 * k, 492 - k), (361 + 17 * k, 472 - k)], fill=PAPER)
    draw.line((370, 690, 450, 640, 480, 570), fill=INK, width=40, joint='curve')
    draw.line((370, 690, 450, 640, 480, 570), fill=(74, 150, 84), width=26, joint='curve')
    rocket(draw, (640, 330), 330, 32)
    ridge(draw, wide, 975, 26, 14, (66, 24, 40), INK, mesas=False)
    for x, size in ((560, 120), (930, 90), (1240, 130), (1800, 110)):
        cactus(draw, (x, 1000), size, (22, 40, 40))
    title(image, 1090, 200, 250)
    words(draw, (1100, 958), 'THE MOJAVE IN MINIATURE', font('deco', 62), PAPER, 7)
    return grain(image, 5, 4)


def cabinet_side():
    """Both sides wear this picture. The glass cuts its upper corner off, the left one on one side and the right one on
    the other, so whatever has to be read stays in the middle or below 470."""
    wide, high = 2048, 1024
    image = Image.fromarray(night(wide, high, [(0, (20, 18, 66)), (.4, (110, 34, 96)), (.66, (232, 96, 56)), (.8, (252, 180, 84)), (1, (120, 40, 40))], 31).clip(0, 255).astype('u1'))
    draw = ImageDraw.Draw(image)
    sun = 1640, 640
    for k in range(24):
        a = radians(15 * k)
        draw.polygon([sun, (sun[0] + 2400 * cos(a), sun[1] + 2400 * sin(a)), (sun[0] + 2400 * cos(a + .11), sun[1] + 2400 * sin(a + .11))], fill=(246, 140, 70))
    for r, fill in ((250, (255, 170, 80)), (215, (255, 208, 120)), (180, (255, 236, 180))):
        draw.ellipse((sun[0] - r, sun[1] - r, sun[0] + r, sun[1] + r), fill=fill)
    ridge(draw, wide, 640, 130, 41, (120, 40, 84), INK)
    coaster_drawn(draw, 60, 1240, 800, 520, (226, 40, 34), (92, 30, 50), 15)
    ridge(draw, wide, 790, 80, 44, (168, 56, 48), INK)
    ridge(draw, wide, 890, 40, 47, (84, 26, 42), INK, mesas=False)
    for x, size in ((300, 190), (1130, 150), (1700, 230), (1930, 150)):
        cactus(draw, (x, 940), size, (20, 26, 34))
    rocket(draw, (1640, 560), 300, 40)
    title(image, 960, 480, 230)
    draw.rectangle((0, 985, wide, high), fill=INK)
    draw.line((0, 980, wide, 980), fill=GOLD, width=10)
    return grain(image, 6, 7)


# ------------------------------------------------------------------ the score display: small lamps in rows

LETTERS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789,.:'%+-!?"
DOTS = {
    'A': '01110 10001 10001 11111 10001 10001 10001', 'B': '11110 10001 10001 11110 10001 10001 11110', 'C': '01110 10001 10000 10000 10000 10001 01110',
    'D': '11110 10001 10001 10001 10001 10001 11110', 'E': '11111 10000 10000 11110 10000 10000 11111', 'F': '11111 10000 10000 11110 10000 10000 10000',
    'G': '01110 10001 10000 10111 10001 10001 01110', 'H': '10001 10001 10001 11111 10001 10001 10001', 'I': '01110 00100 00100 00100 00100 00100 01110',
    'J': '00111 00010 00010 00010 00010 10010 01100', 'K': '10001 10010 10100 11000 10100 10010 10001', 'L': '10000 10000 10000 10000 10000 10000 11111',
    'M': '10001 11011 10101 10101 10001 10001 10001', 'N': '10001 11001 10101 10101 10011 10001 10001', 'O': '01110 10001 10001 10001 10001 10001 01110',
    'P': '11110 10001 10001 11110 10000 10000 10000', 'Q': '01110 10001 10001 10001 10101 10010 01101', 'R': '11110 10001 10001 11110 10100 10010 10001',
    'S': '01111 10000 10000 01110 00001 00001 11110', 'T': '11111 00100 00100 00100 00100 00100 00100', 'U': '10001 10001 10001 10001 10001 10001 01110',
    'V': '10001 10001 10001 10001 10001 01010 00100', 'W': '10001 10001 10001 10101 10101 11011 10001', 'X': '10001 10001 01010 00100 01010 10001 10001',
    'Y': '10001 10001 01010 00100 00100 00100 00100', 'Z': '11111 00001 00010 00100 01000 10000 11111',
    '0': '01110 10001 10011 10101 11001 10001 01110', '1': '00100 01100 00100 00100 00100 00100 01110', '2': '01110 10001 00001 00110 01000 10000 11111',
    '3': '11110 00001 00001 01110 00001 00001 11110', '4': '00010 00110 01010 10010 11111 00010 00010', '5': '11111 10000 11110 00001 00001 10001 01110',
    '6': '00110 01000 10000 11110 10001 10001 01110', '7': '11111 00001 00010 00100 01000 01000 01000', '8': '01110 10001 10001 01110 10001 10001 01110',
    '9': '01110 10001 10001 01111 00001 00010 01100', ',': '00000 00000 00000 00000 00110 00100 01000', '.': '00000 00000 00000 00000 00000 01100 01100',
    ':': '00000 01100 01100 00000 01100 01100 00000', "'": '00110 00100 01000 00000 00000 00000 00000', '%': '11001 11010 00010 00100 01000 01011 10011',
    '+': '00000 00100 00100 11111 00100 00100 00000', '-': '00000 00000 00000 11111 00000 00000 00000', '!': '00100 00100 00100 00100 00100 00000 00100',
    '?': '01110 10001 00001 00010 00100 00000 00100', ' ': '00000 00000 00000 00000 00000 00000 00000'}
GLYPH = (96, 128)              # pixels of one letter: 6 by 8 dots of 16
LIT, UNLIT = (255, 128, 22), (52, 20, 6)


def dots(rows, pitch=16):
    """Rows of 0 to 1 as lamps behind a dark screen."""
    rows = np.asarray(rows, 'f4')
    high, wide = rows.shape
    y, x = np.mgrid[0:high * pitch, 0:wide * pitch]
    far = np.hypot(x % pitch - pitch / 2 + .5, y % pitch - pitch / 2 + .5) / (pitch / 2)
    lamp = np.clip((.86 - far) * 6, 0, 1) * (1 - .35 * far)
    much = np.repeat(np.repeat(rows, pitch, 0), pitch, 1)[..., None]
    colour = np.array(UNLIT, 'f4') * (1 - much) + np.array(LIT, 'f4') * much
    return Image.fromarray((colour * lamp[..., None] * 1.12).clip(0, 255).astype('u1'))


def letters():
    """The letters in rows of ten, each with the free column and row that follow it."""
    sheet = Image.new('RGB', (1024, 1024))
    for number, letter in enumerate(LETTERS):
        rows = np.zeros((8, 6))
        rows[:7, :5] = [[int(c) for c in row] for row in DOTS[letter].split()]
        sheet.paste(dots(rows), (number % 10 * GLYPH[0], number // 10 * GLYPH[1]))
    return sheet


SCREEN = (128, 24)             # dots of a whole picture on the display


def screen_pictures():
    """The pictures of the display, one below the other, in the order of the enum Picture without None."""
    sheet = Image.new('RGB', (1024, 2048))
    for number, name in enumerate(('Title', 'Rocket', 'Dinky', 'Coaster', 'Vault', 'Dam', 'Nuka', 'Tilt')):
        big = Image.new('L', (SCREEN[0] * 8, SCREEN[1] * 8))
        draw_on_screen(name, ImageDraw.Draw(big))
        rows = np.asarray(big.resize(SCREEN, Image.BOX), 'f4') / 255
        sheet.paste(dots(np.clip(rows * 1.5 - .2, 0, 1), 8), (0, number * 256))
    return sheet


def draw_on_screen(name, draw):
    white, wide, high = 255, SCREEN[0] * 8, SCREEN[1] * 8

    def text(words_, x, size, face='bold'):
        draw.text((x, high / 2), words_, font=font(face, size), fill=white, anchor='mm')
    if name == 'Title':
        machine_name(draw, (wide / 2, high / 2), "ASTR0'S FUNHOUSE", font('bold', 118), white, stroke_fill=0, slash=.21)
    elif name == 'Rocket':
        for x in (150, 880):
            draw.polygon([(x - 60, 96), (x + 30, 62), (x + 92, 96), (x + 30, 130)], fill=white)
            draw.polygon([(x - 60, 96), (x - 100, 50), (x - 30, 74)], fill=white), draw.polygon([(x - 60, 96), (x - 100, 142), (x - 30, 118)], fill=white)
            draw.polygon([(x - 70, 80), (x - 140, 96), (x - 70, 112)], fill=150)
        text('LIFT OFF', wide / 2, 130)
    elif name == 'Dinky':
        draw.polygon([(60, 190), (80, 110), (110, 70), (100, 30), (130, 10), (210, 14), (216, 44), (160, 54), (150, 90), (180, 130), (190, 190)], fill=white)
        draw.ellipse((132, 20, 146, 34), fill=0)
        for k in range(5):
            draw.polygon([(160 + 11 * k, 46), (165 + 11 * k, 62), (170 + 11 * k, 46)], fill=0)
        text('DINKY', 620, 160)
    elif name == 'Coaster':
        x = np.linspace(20, wide - 20, 300)
        y = 160 - 130 * np.exp(-((x - 160) / 90) ** 2) - 84 * np.exp(-((x - 900) / 80) ** 2)
        draw.line(list(zip(x, y)), fill=white, width=12)
        for k in range(0, 300, 9):
            draw.line((x[k], y[k], x[k], 190), fill=120, width=4)
        draw.ellipse((330, 16, 470, 160), outline=white, width=12)
        draw.text((650, 74), 'EL DIABLO', font=font('bold', 92), fill=white, anchor='mm')
    elif name == 'Vault':
        for x in (120, 904):
            draw.polygon(star((x, 96), 96, 76, 12), fill=white), draw.ellipse((x - 50, 46, x + 50, 146), fill=0), draw.ellipse((x - 34, 62, x + 34, 130), fill=white)
        text('THE VAULT', wide / 2, 130)
    elif name == 'Dam':
        draw.polygon([(20, 20), (330, 20), (300, 190), (90, 190)], fill=white)
        for x in (90, 150, 210, 270):
            draw.rectangle((x - 8, 0, x + 8, 60), fill=255), draw.line((x, 60, x - 6, 190), fill=0, width=8)
        text('HOOVER DAM', 680, 116)
    elif name == 'Nuka':
        draw.rounded_rectangle((60, 60, 130, 190), 16, fill=white), draw.rectangle((82, 10, 108, 70), fill=white), draw.line((60, 122, 130, 122), fill=0, width=22)
        text('ALL SCORES X2', 590, 124)
    elif name == 'Tilt':
        text('T I L T', wide / 2, 180)


# ------------------------------------------------------------------ small painted things, all on one sheet

PATCHES = {}                   # name: its corner places on the sheet, 0 to 1, as left, top, right, bottom


def small_things():
    """Target faces, cards, plastics and signs. Fills PATCHES."""
    side = 2048
    sheet = Image.new('RGB', (side, side), (40, 36, 40))
    x = y = row = 0

    def patch(name, wide, high, paint):
        nonlocal x, y, row
        if x + wide > side:
            x, y, row = 0, y + row + 4, 0
        tile = Image.new('RGB', (wide, high), INK)
        paint(tile, ImageDraw.Draw(tile), wide, high)
        sheet.paste(tile, (x, y))
        PATCHES[name] = ((x + 1) / side, (y + 1) / side, (x + wide - 1) / side, (y + high - 1) / side)
        x, row = x + wide + 4, max(row, high)

    for k, mood in enumerate(('cop', 'army', 'grin')):
        patch(f'securitron {k + 1}', 256, 272, lambda i, d, w, h, mood=mood: securitron(d, w, h, mood))
    for letter, name in zip('NUKA', 'nuka'):
        patch(f'nuka {name}', 200, 200, lambda i, d, w, h, c=letter: (d.rectangle((0, 0, w, h), fill=PAPER), d.ellipse((8, 8, w - 8, h - 8), fill=(196, 28, 26), outline=INK, width=6),
                                                                       words(d, (w / 2, h / 2), c, font('show', 130), (255, 246, 226), 6)))
    patch('mirror', 200, 200, mirror_face)
    patch('mill', 360, 200, mill_face)
    patch('rules', 620, 360, rules_card)
    patch('prices', 620, 360, scores_card)
    patch('coin door', 512, 512, coin_door)
    patch('sky wall', 1500, 300, sky_wall)
    patch('left sling', 300, 420, lambda i, d, w, h: sling_plastic(i, d, w, h, 'cactus'))
    patch('right sling', 300, 420, lambda i, d, w, h: sling_plastic(i, d, w, h, 'rocket'))
    patch('vault door', 512, 512, vault_door)
    patch('start', 128, 128, lambda i, d, w, h: (d.rectangle((0, 0, w, h), fill=(250, 190, 60)), words(d, (w / 2, h / 2), 'START', font('bold', 48), INK)))
    patch('sand', 768, 768, lambda i, d, w, h: i.paste(ground_tile(w, h, [(0, (150, 74, 42)), (.5, (206, 118, 62)), (1, (238, 168, 96))], 71)))
    patch('rock', 256, 256, lambda i, d, w, h: i.paste(ground_tile(w, h, [(0, (74, 34, 34)), (.5, (150, 66, 44)), (1, (206, 116, 72))], 72, True)))
    patch('apron', 1024, 360, apron)
    return sheet


def ground_tile(wide, high, stops, seed, layers=False):
    value = noise(high, wide, 6, seed)
    if layers:
        value = value * .6 + .4 * (np.sin(np.linspace(0, 40, high)[:, None] + value * 6) * .5 + .5)
    value = (value - value.min()) / np.ptp(value)
    return Image.fromarray(blend(stops, value).clip(0, 255).astype('u1'))


def securitron(draw, wide, high, mood):
    """A robot's screen on a drop target, our own faces."""
    draw.rectangle((0, 0, wide, high), fill=(70, 92, 116))
    draw.rectangle((6, 6, wide - 6, high - 6), outline=(150, 176, 196), width=6)
    draw.rounded_rectangle((28, 26, wide - 28, 206), 26, fill=(10, 22, 34), outline=INK, width=6)
    glow = {'cop': (110, 220, 255), 'army': (130, 255, 150), 'grin': (255, 190, 90)}[mood]
    for y in range(34, 200, 8):
        draw.line((36, y, wide - 36, y), fill=(16, 40, 56), width=2)
    draw.ellipse((78, 88, 104, 118), fill=glow), draw.ellipse((152, 88, 178, 118), fill=glow)
    if mood == 'cop':
        draw.polygon([(66, 76), (190, 76), (176, 48), (80, 48)], fill=glow), draw.line((58, 78, 198, 78), fill=glow, width=8)
        draw.line((100, 162, 156, 162), fill=glow, width=8)
    elif mood == 'army':
        draw.arc((62, 34, 194, 128), 180, 360, fill=glow, width=12), draw.line((94, 158, 128, 150, 162, 158), fill=glow, width=8)
        draw.line((106, 140, 150, 140), fill=glow, width=5)
    else:
        draw.arc((78, 104, 178, 184), 15, 165, fill=glow, width=10), draw.line((70, 76, 106, 70), fill=glow, width=7), draw.line((150, 70, 186, 76), fill=glow, width=7)
    for k in range(3):
        draw.ellipse((60 + 54 * k, 222, 86 + 54 * k, 248), fill=(220, 60, 40) if k == 1 else (230, 200, 90), outline=INK, width=4)


def mirror_face(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(150, 170, 186))
    for k in range(-high, wide, 40):
        draw.polygon([(k, high), (k + high, 0), (k + high + 16, 0), (k + 16, high)], fill=(206, 222, 232))
    draw.polygon(star((wide / 2, high / 2), 74, 26, 8), fill=(255, 214, 90), outline=INK)
    draw.rectangle((3, 3, wide - 3, high - 3), outline=(70, 80, 92), width=8)


def mill_face(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(196, 44, 34))
    draw.rectangle((8, 8, wide - 8, high - 8), outline=PAPER, width=8)
    words(draw, (wide / 2, high / 2), 'MILL', font('show', 110), PAPER, 6)


def rules_card(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(246, 234, 206)), draw.rectangle((10, 10, wide - 10, high - 10), outline=RUST, width=5)
    machine_name(draw, (wide / 2, 42), "ASTR0'S FUNHOUSE", font('deco', 38), RUST)
    lines = ['RIDE EL DIABLO: the red ramp. More for each ride.', 'DROP 3 GUARDS to open THE VAULT. Lock a ball there,',
             'then hit REPCON for LIFT OFF and more balls.', 'REPCON starts a PLACE. Play all 5, then HOLD THE DAM.', 'DINKY swallows the ball and spits out a prize.',
             'N-U-K-A doubles every score.  Do not tilt.']
    for k, line in enumerate(lines):
        words(draw, (34, 88 + 42 * k), line, font('plain', 22.5), INK, anchor='lm')


def scores_card(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(246, 234, 206)), draw.rectangle((10, 10, wide - 10, high - 10), outline=RUST, width=5)
    words(draw, (wide / 2, 64), '1 CAP', font('show', 72), RUST)
    words(draw, (wide / 2, 124), '3 BALLS', font('deco', 44), INK)
    for k, line in enumerate(('1 cap back for every 100,000 points', 'Best five scores stay in the machine', 'Filthy Casuals, Goodsprings, Nevada')):
        words(draw, (wide / 2, 196 + 46 * k), line, font('plain', 30), INK)


def coin_door(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(34, 34, 40)), draw.rounded_rectangle((14, 14, wide - 14, high - 14), 26, outline=(150, 154, 164), width=12)
    for x in (150, 362):
        draw.rounded_rectangle((x - 62, 90, x + 62, 250), 14, fill=(196, 34, 26), outline=(170, 174, 184), width=8)
        words(draw, (x, 146), '1 CAP', font('bold', 42), PAPER), draw.rectangle((x - 5, 180, x + 5, 236), fill=INK)
        draw.rounded_rectangle((x - 56, 330, x + 56, 440), 10, fill=(12, 12, 16), outline=(150, 154, 164), width=8)


def vault_door(image, draw, wide, high):
    image.paste(Image.fromarray(np.asarray(steel().resize((wide, high)))))
    for r, fill in ((250, (120, 104, 84)), (206, (92, 82, 72)), (170, (146, 126, 96)), (120, (84, 76, 70))):
        draw.ellipse((256 - r, 256 - r, 256 + r, 256 + r), outline=INK, fill=fill, width=5)
    for k in range(12):
        x, y = 256 + 228 * cos(pi * k / 6), 256 + 228 * sin(pi * k / 6)
        draw.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(186, 164, 120), outline=INK, width=3)
    words(draw, (256, 252), '21', font('bold', 170), GOLD, 8)


def sky_wall(image, draw, wide, high):
    image.paste(Image.fromarray(night(wide, high, [(0, (6, 8, 34)), (.55, (30, 22, 78)), (1, (120, 40, 104))], 51, .0012).clip(0, 255).astype('u1')))
    ridge(ImageDraw.Draw(image), wide, high - 40, 60, 52, (40, 18, 56))


def sling_plastic(image, draw, wide, high, what):
    image.paste(ground_tile(wide, high, [(0, (16, 92, 110)), (1, (54, 170, 176))], 61))
    draw.ellipse((90, 40, 250, 200), fill=(255, 206, 110))
    draw.rectangle((0, 0, wide, high), outline=INK, width=12)
    if what == 'cactus':
        cactus(draw, (150, 340), 220, INK), cactus(draw, (144, 334), 220, (52, 110, 70))
    else:
        rocket(draw, (150, 190), 260, -16)


def apron(image, draw, wide, high):
    """The dam before the drain."""
    image.paste(ground_tile(wide, high, [(0, (118, 112, 106)), (1, (182, 172, 158))], 81))
    for k in range(17):
        x = wide * k / 16
        draw.line((x, 0, wide / 2 + (x - wide / 2) * .8, high), fill=(96, 90, 88), width=5)
    draw.rectangle((0, 0, wide, 34), fill=(206, 196, 180)), draw.line((0, 36, wide, 36), fill=INK, width=6)
    for k in range(4):
        x = wide * (.2 + .2 * k)
        draw.rectangle((x - 26, 40, x + 26, 150), fill=(206, 196, 180), outline=INK, width=5)
    words(draw, (wide / 2, 236), 'HOOVER DAM', font('deco', 66), PAPER, 7)


def bumps(high, wide, seed, much):
    """A normal map for metal and rock; its alpha says how much it shines."""
    value = noise(high, wide, 12, seed)
    slope = np.stack([np.roll(value, 1, 1) - np.roll(value, -1, 1), np.roll(value, 1, 0) - np.roll(value, -1, 0)], -1) * much
    way = np.dstack([slope, np.ones((high, wide))])
    way /= np.linalg.norm(way, axis=2, keepdims=True)
    return Image.fromarray(np.dstack([127.5 + 127.5 * way, np.full((high, wide), 255.)]).clip(0, 255).astype('u1'))


def steel():
    value = 178 + 50 * (noise(256, 256, 10, 91) - .5) + np.random.default_rng(3).normal(0, 7, (256, 1))
    return Image.fromarray(np.repeat(value[..., None], 3, 2).clip(0, 255).astype('u1'))


def everything():
    """name: (picture, whether it has see-through parts)"""
    return dict(field=(playfield(), False), lamps=(lamps_lit(), True), backglass=(backglass(), False), side=(cabinet_side(), False), letters=(letters(), False),
                screen=(screen_pictures(), False), things=(small_things(), False), white=(Image.new('RGB', (8, 8), (255, 255, 255)), False), steel=(steel(), False),
                flat_n=(Image.new('RGBA', (8, 8), (128, 128, 255, 255)), True), rough_n=(bumps(256, 256, 7, 7.), True))


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for name, (picture, clear) in everything().items():
        if '--look' in sys.argv:
            picture.save(folder / f'{name}.png')
        else:
            (folder / f'{name}.dds').write_bytes(dds(picture, clear))


if __name__ == '__main__':
    main()
