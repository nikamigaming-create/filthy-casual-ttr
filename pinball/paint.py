"""How the tables are painted: letters, skies, hills, lamps, the display's dots, and the files the game reads.

All of it is our own drawing. Nothing here comes from the game.
"""
import io
import struct
from math import cos, degrees, pi, radians, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import kit as L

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

# ------------------------------------------------------------------ drawing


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


def grain(image, seed, much=9):
    """Print on old paper: a little speckle and wear."""
    pixels = np.asarray(image.convert('RGB'), 'f4')
    dice = np.random.default_rng(seed)
    speckle = dice.normal(0, much, pixels.shape[:2])[..., None] + (noise(*pixels.shape[:2], 9, seed) - .5)[..., None] * 34
    return Image.fromarray((pixels + speckle).clip(0, 255).astype('u1'))


def ground_tile(wide, high, stops, seed, layers=False):
    value = noise(high, wide, 6, seed)
    if layers:
        value = value * .6 + .4 * (np.sin(np.linspace(0, 40, high)[:, None] + value * 6) * .5 + .5)
    value = (value - value.min()) / np.ptp(value)
    return Image.fromarray(blend(stops, value).clip(0, 255).astype('u1'))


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

# ------------------------------------------------------------------ hills and plants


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
    if not lamp.says or lamp.beside:
        return
    lines = lamp.says.split(' ')
    longest = max(len(w) for w in lines)
    size = lamp.size * scale * (1.35 if longest == 1 else 1.0 if longest == 2 else 2.6 / longest)
    for k, line in enumerate(lines):
        words(draw, (at[0], at[1] + (k - (len(lines) - 1) / 2) * size * .95), line, font('bold', size), fill)



def shot_ways(image, draw, lamps, ways, back={}):
    """Where each shot leads: a dashed way from its lamp, and its name. ``ways``: lamp, goal, words, colour; ``back`` says
    how far before its goal a name stands."""
    m, lamps = PX, {lamp.name: lamp for lamp in lamps}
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
        x, y = spot(b - way * back.get(name, .030) if 'Loop' not in name else a + way * .042)
        image.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)


def shooter_lane(image, draw, places):
    """Arrows for the ball, and how far each pull of the plunger goes."""
    m = PX
    for k in range(11):
        y = .20 + .085 * k
        draw.polygon([spot(p) for p in ((L.SHOOTER, y + .03), (L.SHOOTER + .012, y), (L.SHOOTER, y + .008), (L.SHOOTER - .012, y))], fill=GOLD, outline=INK)
    for number, power in enumerate(places):
        tile = Image.new('RGBA', (int(.14 * m), int(.02 * m)))
        words(ImageDraw.Draw(tile), (tile.width / 2, tile.height / 2), power, font('plain', .012 * m), PAPER, .0012 * m)
        tile = tile.rotate(90, expand=True)
        x, y = spot((L.SHOOTER, .30 + .24 * number))
        image.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)


def dark_lamps(draw, lamps):
    """The lamps when they are dark: coloured glass in a brass rim."""
    for lamp in lamps:
        x, y = spot(lamp.at)
        rim = [(x + a * PX, y - b * PY) for a, b in insert_shape(lamp, 1.22)]
        glass = [(x + a * PX, y - b * PY) for a, b in insert_shape(lamp, 1.04)]
        draw.polygon(rim, fill=INK)
        draw.polygon([(x + a * PX, y - b * PY) for a, b in insert_shape(lamp, 1.15)], fill=(214, 170, 92))
        draw.polygon(glass, fill=tuple(int(255 * (.10 + .34 * c)) for c in lamp.colour))
        lamp_words(draw, (x, y), lamp, PX, tuple(int(255 * (.30 + .5 * c)) for c in lamp.colour))


# ------------------------------------------------------------------ lamps


def lamps_lit(lamps):
    """Every lamp as it shines, with its glow around it: a sheet of 8 by 8 squares, each 3.4 lamps wide."""
    side = 256
    sheet = Image.new('RGBA', (8 * side, 8 * side))
    for number, lamp in enumerate(lamps):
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

# ------------------------------------------------------------------ small painted things, all of a table's on one sheet


class Sheet:
    """Paints things side by side and remembers where: ``patches`` has the corners of each, 0 to 1, as left, top, right, bottom."""
    side = 2048

    def __init__(self):
        self.patches = {}
        self.clear()

    def clear(self):
        self.image = Image.new('RGB', (self.side, self.side), (40, 36, 40))
        self.x = self.y = self.row = 0

    def add(self, name, wide, high, paint):
        """``paint(image, draw, wide, high)`` paints one thing."""
        if self.x + wide > self.side:
            self.x, self.y, self.row = 0, self.y + self.row + 4, 0
        tile = Image.new('RGB', (wide, high), INK)
        paint(tile, ImageDraw.Draw(tile), wide, high)
        self.image.paste(tile, (self.x, self.y))
        self.patches[name] = ((self.x + 1) / self.side, (self.y + 1) / self.side, (self.x + wide - 1) / self.side, (self.y + high - 1) / self.side)
        self.x, self.row = self.x + wide + 4, max(self.row, high)


def coin_door(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(34, 34, 40)), draw.rounded_rectangle((14, 14, wide - 14, high - 14), 26, outline=(150, 154, 164), width=12)
    for x in (150, 362):
        draw.rounded_rectangle((x - 62, 90, x + 62, 250), 14, fill=(196, 34, 26), outline=(170, 174, 184), width=8)
        words(draw, (x, 146), '1 CAP', font('bold', 42), PAPER), draw.rectangle((x - 5, 180, x + 5, 236), fill=INK)
        draw.rounded_rectangle((x - 56, 330, x + 56, 440), 10, fill=(12, 12, 16), outline=(150, 154, 164), width=8)


def start_button(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(250, 190, 60)), words(draw, (wide / 2, high / 2), 'START', font('bold', 48), INK)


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

# ------------------------------------------------------------------ metal


def screen_sheet(names, draw_on):
    """The pictures of the display, one below the other, in the order of a table's SCREENS. ``draw_on(name, draw)`` draws one."""
    sheet = Image.new('RGB', (1024, 2048))
    for number, name in enumerate(names):
        big = Image.new('L', (SCREEN[0] * 8, SCREEN[1] * 8))
        draw_on(name, ImageDraw.Draw(big))
        rows = np.asarray(big.resize(SCREEN, Image.BOX), 'f4') / 255
        sheet.paste(dots(np.clip(rows * 1.5 - .2, 0, 1), 8), (0, number * 256))
    return sheet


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


def shared():
    """The pictures that all tables use. name: (picture, whether it has see-through parts)"""
    return dict(letters=(letters(), False), white=(Image.new('RGB', (8, 8), (255, 255, 255)), False), steel=(steel(), False),
                flat_n=(Image.new('RGBA', (8, 8), (128, 128, 255, 255)), True), rough_n=(bumps(256, 256, 7, 7.), True))
