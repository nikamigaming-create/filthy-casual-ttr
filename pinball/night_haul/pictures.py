"""Draws every picture on Night Haul: playfield, backglass, cabinet and small things.

All of it is our own drawing, made from layout.py. Nothing here comes from the game.
"""
from paint import *
from . import layout as L

SHEET = Sheet()
TEAL, ORANGE, ASPHALT, CHROME, DUSK = (40, 190, 196), (255, 122, 40), (38, 40, 54), (206, 214, 226), (24, 30, 74)
SKY = [(0, (5, 8, 28)), (.45, (14, 26, 74)), (.72, (54, 40, 110)), (.90, (168, 62, 96)), (1, (250, 146, 70))]

# ------------------------------------------------------------------ the truck and its road


def truck_ahead(draw, at, size, paint=(196, 40, 30)):
    """A long-nosed truck that comes straight at you. ``at`` is the ground below its middle, ``size`` its height."""
    x, y = at
    k = size / 100

    def block(left, top, right, low, fill, round_=3, line=INK):
        draw.rounded_rectangle((x + left * k, y + top * k, x + right * k, y + low * k), round_ * k, fill=fill, outline=line, width=max(1, int(1.2 * k)))
    for side in (-1, 1):                                                                  # chimneys and mirrors
        block(side * 33 - 2.4, -99, side * 33 + 2.4, -30, CHROME, 2)
        block(side * 40 - 3, -76, side * 40 + 3, -58, CHROME, 1)
        draw.line((x + side * 27 * k, y - 68 * k, x + side * 38 * k, y - 68 * k), fill=CHROME, width=max(1, int(1.4 * k)))
        block(side * 32 - 7, -22, side * 32 + 7, 0, (16, 16, 20), 3)                       # tyres
    block(-28, -88, 28, -40, paint, 7)                                                     # cab
    for side in (-1, 1):
        block(side * 13 - 11.5, -78, side * 13 + 11.5, -58, (150, 214, 226), 3)             # windows
    for n in range(-2, 3):
        block(n * 10 - 2, -93, n * 10 + 2, -88, (255, 190, 70), 1)
    draw.polygon([(x - 38 * k, y - 14 * k), (x - 35 * k, y - 40 * k), (x - 18 * k, y - 48 * k), (x + 18 * k, y - 48 * k), (x + 35 * k, y - 40 * k), (x + 38 * k, y - 14 * k)], fill=paint, outline=INK)
    block(-16, -54, 16, -12, CHROME, 5)                                                    # grille
    for n in range(-5, 6):
        draw.line((x + n * 2.7 * k, y - 50 * k, x + n * 2.7 * k, y - 16 * k), fill=(70, 78, 96), width=max(1, int(1.1 * k)))
    for side in (-1, 1):
        draw.ellipse((x + (side * 26 - 7) * k, y - 37 * k, x + (side * 26 + 7) * k, y - 23 * k), fill=(255, 246, 200), outline=CHROME, width=max(1, int(1.6 * k)))
    block(-41, -14, 41, -5, CHROME, 3)                                                     # bumper


def truck_aside(draw, at, size, paint=(196, 40, 30), box=(222, 214, 196)):
    """The same truck from its side, going right. ``at`` is the ground below its tail, ``size`` its height."""
    x, y = at
    k = size / 100

    def place(points):
        return [(x + a * k, y - b * k) for a, b in points]
    draw.rectangle((*place([(0, 100)])[0], *place([(230, 24)])[0]), fill=box, outline=INK, width=max(1, int(2 * k)))
    draw.rectangle((*place([(0, 24)])[0], *place([(330, 17)])[0]), fill=(60, 62, 74))
    draw.polygon(place([(242, 17), (242, 90), (284, 90), (294, 60), (330, 54), (336, 17)]), fill=paint, outline=INK)
    draw.polygon(place([(258, 62), (258, 82), (280, 82), (287, 62)]), fill=(150, 214, 226), outline=INK)
    draw.rectangle((*place([(235, 112)])[0], *place([(240, 20)])[0]), fill=CHROME, outline=INK)
    draw.rectangle((*place([(326, 46)])[0], *place([(338, 22)])[0]), fill=CHROME, outline=INK)
    draw.ellipse((*place([(320, 48)])[0], *place([(332, 36)])[0]), fill=(255, 246, 200), outline=INK)
    for wheel in (24, 50, 200, 226, 258, 312):
        for r, fill in ((15, (14, 14, 18)), (8, CHROME), (3, INK)):
            draw.ellipse((*place([(wheel - r, 14 + r)])[0], *place([(wheel + r, 14 - r)])[0]), fill=fill)


def beams(image, at, size, way, wide=.42):
    """Headlights in the night: light that fades out along ``way``."""
    light = Image.new('L', image.size)
    draw = ImageDraw.Draw(light)
    a = radians(way)
    for k in range(14):
        far, spread = size * (1 - k / 14), wide * (1 - k / 20)
        draw.polygon([at, (at[0] + far * cos(a - spread), at[1] + far * sin(a - spread)), (at[0] + far * cos(a + spread), at[1] + far * sin(a + spread))], fill=14 + 9 * k)
    image.paste(Image.new('RGB', image.size, (255, 238, 176)), (0, 0), light.filter(ImageFilter.GaussianBlur(size * .03)))


def highway(draw, line, wide, middle=GOLD):
    """A road along a line, with its dashes."""
    draw.line(line, fill=INK, width=int(wide * 1.22), joint='curve')
    draw.line(line, fill=(228, 226, 214), width=int(wide * 1.08), joint='curve')
    draw.line(line, fill=ASPHALT, width=int(wide), joint='curve')
    for k in range(0, len(line) - 3, 6):
        draw.line(line[k:k + 4], fill=middle, width=max(2, int(wide * .09)))


def pylon(draw, at, size, fill):
    x, y = at
    for side in (-1, 1):
        draw.line((x + side * size * .12, y, x + side * size * .03, y - size), fill=fill, width=max(2, int(size * .02)))
    for high, wide in ((.98, .20), (.84, .26), (.70, .20)):
        draw.line((x - size * wide, y - size * high, x + size * wide, y - size * high), fill=fill, width=max(2, int(size * .022)))
    for k in range(6):
        a, b = .12 - .015 * k, .12 - .015 * (k + 1)
        draw.line((x - size * a, y - size * k / 6, x + size * b, y - size * (k + 1) / 6), fill=fill, width=max(1, int(size * .012)))


def shield(draw, at, size, text, fill=(222, 214, 196), ink=INK):
    """A road sign of our own."""
    x, y = at
    points = [(-.42, -.46), (-.20, -.52), (0, -.44), (.20, -.52), (.42, -.46), (.48, -.05), (.30, .32), (0, .54), (-.30, .32), (-.48, -.05)]
    draw.polygon([(x + a * size * 1.12, y + b * size * 1.12) for a, b in points], fill=INK)
    draw.polygon([(x + a * size, y + b * size) for a, b in points], fill=fill)
    draw.line([(x - .46 * size, y - .20 * size), (x + .46 * size, y - .20 * size)], fill=ink, width=max(2, int(size * .035)))
    words(draw, (x, y - .32 * size), 'NIGHT', font('bold', size * .17), ink)
    words(draw, (x, y + .07 * size), text, font('bold', size * .46), ink)


# ------------------------------------------------------------------ the playfield


def night_country():
    """The ground of the playfield: dark prairie, warm light around the map, dawn over the last towns."""
    wide, high = FIELD
    y = np.linspace(L.LENGTH, 0, high)[:, None] + (noise(high, wide, 4, 111) - .5) * .14
    ground = blend([(0, (16, 14, 34)), (.22, (22, 34, 70)), (.42, (26, 74, 104)), (.62, (30, 96, 116)), (.82, (24, 58, 104)), (1.05, (30, 30, 84)), (1.30, (16, 18, 58)), (1.55, (6, 8, 30))], y).astype('f4')
    a, b = (np.arange(wide) / PX)[None, :], (L.LENGTH - np.arange(high) / PY)[:, None]
    furrows = np.sin(b * 420 + 6 * np.sin(a * 11) + noise(high, wide, 5, 105) * 16) > .90
    ground[furrows & (b < 1.0)] *= .82
    dawn = np.clip((a - .30) / .45, 0, 1) * np.clip((b - .95) / .30, 0, 1)
    return ground + dawn[..., None] * np.array((96, 34, 24), 'f4')


def curved(points):
    return [spot(p[:2]) for p in L.smooth([(*p, 0) for p in points], 16)]


def playfield():
    pixels = night_country()
    dice = np.random.default_rng(18)
    for _ in range(1500):
        x, y, r = dice.integers(FIELD[0]), dice.integers(int(FIELD[1] * .34)), dice.integers(1, 5)
        pixels[y:y + r, x:x + r] = (255, 248, 226)
    image = Image.fromarray(pixels.clip(0, 255).astype('u1'))
    draw, m = ImageDraw.Draw(image), PX

    # Two roads from the flippers to the shots, and a truck on each.
    highway(draw, curved([(.05, .02), (.13, .14), (.10, .26), (.17, .37), (.130, .50), (.135, .62), (.200, .72), (.2325, .84), (.2325, 1.05)]), .034 * m)
    highway(draw, curved([(.64, .02), (.55, .14), (.60, .26), (.52, .37), (.570, .50), (.555, .60), (.500, .70), (.4785, .84)]), .034 * m)
    beams(image, spot((.118, .235)), .16 * m, -104)
    truck_ahead(draw, spot((.118, .205)), .062 * m, (206, 52, 36))
    truck_ahead(draw, spot((.578, .205)), .062 * m, (40, 120, 170))
    for at, size in (((.055, .545), .060), ((.640, .560), .060), ((.215, .735), .050)):
        pylon(draw, spot(at), size * m, (12, 18, 44))
    the_map(image, draw)
    gauge(draw)

    ways = [('Fuel', L.by_pumps(.5, .012), 'GAS', ORANGE), ('Odometer', (.2325, .885), 'MILES', PAPER), ('Dock', (.3575, .890), 'THE DOCK', GOLD),
            ('Overpass', (.4785, .860), 'OVERPASS', (130, 240, 150)), ('Diner', L.DINER, 'DINER', (255, 130, 180)), ('LeftLoop', (.0365, .90), 'WEST', (110, 190, 255)), ('RightLoop', (.6535, .90), 'EAST', (110, 190, 255))]
    shot_ways(image, draw, L.LAMPS, ways, {'Fuel': .115, 'Dock': .050})

    # Under the bumpers: wheels.
    for x, y in L.BUMPERS:
        for r, fill in ((.062, INK), (.060, (30, 30, 36)), (.046, CHROME), (.042, (90, 98, 116))):
            disc(draw, (x, y), r, fill=fill)
        for k in range(24):
            a = 2 * pi * k / 24
            draw.line([spot((x + .0615 * cos(a), y + .0615 * sin(a))), spot((x + .054 * cos(a), y + .054 * sin(a)))], fill=(80, 82, 92), width=int(.004 * m))
    words(draw, spot((L.MIDDLE, 1.262)), 'NIGHT LINES', font('title', .023 * m), PAPER, .003 * m)
    shooter_lane(image, draw, ('NEVADA', 'TEXAS', 'MISSOURI', 'THE SEA'))
    words(draw, spot((L.MIDDLE, .218)), 'Night Haul', font('title', .040 * m), PAPER, .0036 * m)
    words(draw, spot((L.MIDDLE, .184)), 'COAST TO COAST', font('deco', .0135 * m), GOLD, .0024 * m)
    dark_lamps(draw, L.LAMPS)
    return grain(image, 12, 5)


COAST = [(.150, .640), (.158, .672), (.215, .668), (.290, .662), (.362, .668), (.392, .652), (.420, .672), (.452, .660), (.500, .676), (.530, .690), (.538, .660), (.512, .632), (.514, .600), (.500, .568),
         (.470, .545), (.486, .512), (.468, .508), (.446, .540), (.395, .538), (.375, .528), (.345, .512), (.318, .540), (.285, .520), (.262, .546), (.215, .552), (.178, .560), (.160, .590)]


def the_map(image, draw):
    """The land from the Mojave to the Capital, with the road and its five towns: the heart of the table."""
    m = PX
    outline = curved([*COAST, COAST[0]])
    draw.polygon([(x + .004 * m, y + .005 * m) for x, y in outline], fill=(4, 8, 26))
    draw.polygon(outline, fill=(214, 164, 92))
    draw.line(outline, fill=INK, width=int(.0040 * m), joint='curve')
    draw.line(outline, fill=PAPER, width=int(.0016 * m), joint='curve')
    river = curved([(.372, .660), (.352, .625), (.362, .585), (.350, .550), (.366, .525)])
    draw.line(river, fill=(54, 120, 160), width=int(.0045 * m), joint='curve')
    for at in ((.205, .625), (.222, .642), (.236, .620), (.250, .640)):
        x, y = spot(at)
        draw.polygon([(x - .010 * m, y), (x, y - .016 * m), (x + .010 * m, y)], fill=(150, 96, 60), outline=INK)
    road = curved([L.START, *[at for _, _, at in L.STOPS]])
    draw.line(road, fill=INK, width=int(.0120 * m), joint='curve')
    draw.line(road, fill=(196, 44, 32), width=int(.0085 * m), joint='curve')
    for k in range(0, len(road) - 3, 6):
        draw.line(road[k:k + 3], fill=PAPER, width=int(.0016 * m))
    disc(draw, L.START, .0085, fill=INK), disc(draw, L.START, .0065, fill=GOLD)
    towns = [('MOJAVE', L.START, -.020), *((lamp.says, lamp.at, .024 if k % 2 else -.024) for k, lamp in enumerate(lamp for lamp in L.LAMPS if lamp.name in [s[0] for s in L.STOPS]))]
    for name, (x, y), away in towns:
        words(draw, spot((x, y + away)), name, font('bold', .0112 * m), PAPER, .0016 * m)
    words(draw, spot((.345, .528)), 'THE LONG HAUL', font('bold', 6), INK)


def gauge(draw):
    """The dial of the tank around its five lamps."""
    m, at = PX, (L.MIDDLE, .438)
    x, y = spot(at)
    for grow, fill in ((1.0, INK), (.96, CHROME), (.90, INK), (.87, (20, 26, 48))):
        w, h = .092 * m * grow, .076 * m * grow
        draw.pieslice((x - w, y - h, x + w, y + h), 172, 368, fill=fill)
    words(draw, spot((L.MIDDLE - .034, .452)), 'E', font('bold', .017 * m), (255, 90, 70))
    words(draw, spot((L.MIDDLE + .034, .452)), 'F', font('bold', .017 * m), (120, 240, 140))
    words(draw, spot((L.MIDDLE, .450)), 'FUEL', font('deco', .0125 * m), PAPER)


# ------------------------------------------------------------------ backglass and cabinet


def title(image, at, size):
    """The name as a neon sign."""
    for colour, wide, soft in (((255, 70, 40), .13, .16), ((255, 140, 60), .06, .05)):
        glow = Image.new('RGBA', image.size)
        words(ImageDraw.Draw(glow), at, 'Night Haul', font('title', size), (*colour, 255), size * wide, stroke_fill=(*colour, 255))
        glow = glow.filter(ImageFilter.GaussianBlur(size * soft))
        image.paste(glow, (0, 0), glow)
    draw = ImageDraw.Draw(image)
    words(draw, (at[0] + size * .04, at[1] + size * .05), 'Night Haul', font('title', size), INK, size * .07)
    words(draw, at, 'Night Haul', font('title', size), (255, 240, 204), size * .040, stroke_fill=(206, 40, 26))


def backglass():
    wide, high = 2048, 1024
    image = Image.fromarray(night(wide, high, SKY, 121).clip(0, 255).astype('u1'))
    draw = ImageDraw.Draw(image)
    draw.ellipse((1560, 70, 1800, 310), fill=(255, 246, 220))
    for x, y, r in ((1630, 150, 26), (1700, 220, 38), (1720, 130, 16)):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(228, 214, 186))
    ridge(draw, wide, 700, 130, 124, (30, 24, 66), INK)
    for x, size in ((150, 330), (420, 250), (640, 200), (1830, 330), (1600, 240), (1410, 190)):
        pylon(draw, (x, 760), size, (14, 14, 40))
    ridge(draw, wide, 760, 50, 129, (60, 30, 66), INK, mesas=False)
    draw.polygon([(940, 735), (1110, 735), (2150, 1040), (-100, 1040)], fill=ASPHALT, outline=INK)
    draw.polygon([(960, 735), (968, 735), (60, 1040), (-40, 1040)], fill=PAPER), draw.polygon([(1082, 735), (1090, 735), (2090, 1040), (1990, 1040)], fill=PAPER)
    # Signs of the trip on both sides.
    draw.rectangle((330, 700, 344, 960), fill=(30, 26, 34)), shield(draw, (336, 660), 190, '66')
    draw.rectangle((1700, 700, 1714, 960), fill=(30, 26, 34)), draw.rounded_rectangle((1530, 560, 1890, 740), 16, fill=(24, 96, 70), outline=PAPER, width=8)
    words(draw, (1710, 608), 'THE CAPITAL', font('plain', 48), PAPER), words(draw, (1710, 682), '2470 MILES', font('plain', 48), PAPER)
    beams(image, (870, 830), 760, 62, .34), beams(image, (1180, 830), 760, 118, .34)
    truck_ahead(ImageDraw.Draw(image), (1025, 985), 560)
    title(image, (1024, 215), 300)
    words(ImageDraw.Draw(image), (1024, 408), 'COAST TO COAST BEFORE DAWN', font('deco', 54), GOLD, 7)
    return grain(image, 15, 4)


def cabinet_side():
    """Both sides wear this picture. The glass cuts its upper corners off, so what has to be read stays in the middle."""
    wide, high = 2048, 1024
    image = Image.fromarray(night(wide, high, [(0, (6, 10, 34)), (.42, (24, 34, 92)), (.68, (128, 48, 104)), (.80, (250, 132, 64)), (1, (40, 22, 44))], 131).clip(0, 255).astype('u1'))
    draw = ImageDraw.Draw(image)
    ridge(draw, wide, 700, 110, 141, (44, 26, 74), INK)
    for x, size in ((120, 330), (430, 270), (1660, 290), (1930, 340)):
        pylon(draw, (x, 800), size, (16, 14, 40))
    for k, colour in enumerate(((196, 40, 30), ORANGE, GOLD)):
        draw.rectangle((0, 846 + 24 * k, wide, 866 + 24 * k), fill=colour)
    draw.rectangle((0, 920, wide, high), fill=ASPHALT), draw.line((0, 918, wide, 918), fill=PAPER, width=8)
    for x in range(-40, wide, 170):
        draw.rectangle((x, 966, x + 96, 978), fill=GOLD)
    beams(image, (1650, 880), 560, 3, .20)
    truck_aside(ImageDraw.Draw(image), (420, 950), 350)
    title(image, (980, 420), 210)
    words(ImageDraw.Draw(image), (822, 730), 'NIGHT LINES', font('deco', 84), (196, 40, 30), 0)
    return grain(image, 16, 7)


# ------------------------------------------------------------------ the display's pictures


def draw_on_screen(name, draw):
    white, wide, high = 255, SCREEN[0] * 8, SCREEN[1] * 8

    def text(words_, x, size, face='bold'):
        draw.text((x, high / 2), words_, font=font(face, size), fill=white, anchor='mm')
    if name == 'Title':
        text('NIGHT HAUL', wide / 2, 170)
    elif name == 'Tilt':
        text('T I L T', wide / 2, 180)
    elif name == 'Fuel':
        draw.rounded_rectangle((60, 30, 150, 186), 12, fill=white), draw.rectangle((78, 48, 132, 88), fill=0)
        draw.line((150, 70, 190, 90, 190, 160), fill=white, width=14, joint='curve')
        text('THE TANK', 620, 140)
    elif name == 'Delivered':
        draw.rectangle((40, 40, 190, 176), outline=white, width=14), draw.line((40, 108, 190, 108), fill=white, width=12), draw.line((115, 40, 115, 176), fill=white, width=12)
        text('DELIVERED', 620, 140)
    elif name in ('Convoy', 'LongHaul'):
        for k in range(3 if name == 'Convoy' else 1):
            x = 20 + 118 * k
            draw.rectangle((x, 60, x + 66, 140), fill=white), draw.polygon([(x + 72, 140), (x + 72, 80), (x + 92, 80), (x + 108, 112), (x + 108, 140)], fill=white)
            for wheel in (18, 48, 92):
                draw.ellipse((x + wheel - 14, 134, x + wheel + 14, 162), fill=white)
        text('CONVOY' if name == 'Convoy' else 'THE LONG HAUL', 700 if name == 'Convoy' else 590, 150 if name == 'Convoy' else 126)
    elif name == 'Diner':
        draw.rounded_rectangle((50, 80, 160, 180), 18, fill=white), draw.ellipse((146, 100, 200, 156), outline=white, width=14)
        for x in (80, 110, 140):
            draw.line((x, 66, x + 10, 44, x, 20), fill=white, width=8, joint='curve')
        text('LAST DINER', 620, 140)
    elif name == 'Overpass':
        draw.arc((20, 40, 380, 330), 180, 360, fill=white, width=20)
        for x in (90, 200, 310):
            draw.rectangle((x - 9, 60, x + 9, 190), fill=white)
        text('OVERPASS', 700, 130)


# ------------------------------------------------------------------ small painted things


def small_things():
    """Target faces, cards, plastics and signs."""
    SHEET.clear()
    for letter in 'FUEL':
        SHEET.add(f'pump {letter}', 200, 240, lambda i, d, w, h, c=letter: pump_face(d, w, h, c))
    for k in range(4):
        SHEET.add(f'rider {k + 1}', 200, 200, lambda i, d, w, h, k=k: thumb(d, w, h, k))
    SHEET.add('odometer', 360, 200, odometer)
    SHEET.add('rules', 620, 360, rules_card)
    SHEET.add('prices', 620, 360, scores_card)
    SHEET.add('coin door', 512, 512, coin_door)
    SHEET.add('sky wall', 1500, 300, sky_wall)
    SHEET.add('left sling', 300, 420, lambda i, d, w, h: sling_plastic(i, d, w, h, '66'))
    SHEET.add('right sling', 300, 420, lambda i, d, w, h: sling_plastic(i, d, w, h, '40'))
    SHEET.add('start', 128, 128, start_button)
    SHEET.add('ground', 768, 768, lambda i, d, w, h: i.paste(ground_tile(w, h, [(0, (30, 44, 48)), (.5, (62, 82, 66)), (1, (126, 124, 84))], 171)))
    SHEET.add('rock', 256, 256, lambda i, d, w, h: i.paste(ground_tile(w, h, [(0, (30, 32, 48)), (.5, (62, 66, 84)), (1, (112, 112, 122))], 172, True)))
    SHEET.add('road', 1024, 64, road_strip)
    SHEET.add('dock sign', 400, 90, lambda i, d, w, h: (d.rectangle((0, 0, w, h), fill=(24, 96, 70)), d.rectangle((6, 6, w - 6, h - 6), outline=PAPER, width=5), words(d, (w / 2, h / 2), 'DOCK 1', font('bold', 62), PAPER)))
    SHEET.add('apron', 1024, 360, apron)
    return SHEET.image


def pump_face(draw, wide, high, letter):
    """A gas pump with one letter."""
    draw.rectangle((0, 0, wide, high), fill=(196, 40, 30)), draw.rectangle((5, 5, wide - 5, high - 5), outline=PAPER, width=8)
    draw.rounded_rectangle((44, 22, wide - 44, 66), 8, fill=(20, 26, 40)), words(draw, (wide / 2, 45), '0 0 0', font('bold', 32), GOLD)
    draw.ellipse((28, 78, wide - 28, 78 + wide - 56), fill=PAPER, outline=INK, width=6)
    words(draw, (wide / 2, 152), letter, font('show', 118), (196, 40, 30), 5)


def thumb(draw, wide, high, number):
    """A thumb that asks for a ride, before four different skies."""
    draw.rectangle((0, 0, wide, high), fill=((40, 120, 170), (70, 150, 90), (210, 120, 40), (130, 60, 140))[number])
    draw.rectangle((5, 5, wide - 5, high - 5), outline=PAPER, width=7)
    skin = (244, 204, 164)
    draw.rounded_rectangle((58, 24, 92, 112), 16, fill=skin, outline=INK, width=6)
    draw.rounded_rectangle((44, 88, 140, 168), 22, fill=skin, outline=INK, width=6)
    for k in range(3):
        draw.line((96, 108 + 19 * k, 138, 108 + 19 * k), fill=INK, width=5)
    draw.rectangle((136, 84, wide - 8, 172), fill=(60, 70, 96), outline=INK, width=6)


def odometer(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(24, 26, 34)), draw.rectangle((8, 8, wide - 8, high - 8), outline=CHROME, width=8)
    for k, digit in enumerate('2470'):
        draw.rectangle((26 + 78 * k, 46, 96 + 78 * k, 154), fill=PAPER if k < 3 else (196, 40, 30), outline=INK, width=4)
        words(draw, (61 + 78 * k, 100), digit, font('bold', 88), INK if k < 3 else PAPER)


def card(draw, wide, high, colour):
    draw.rectangle((0, 0, wide, high), fill=(236, 232, 214)), draw.rectangle((10, 10, wide - 10, high - 10), outline=colour, width=5)


def rules_card(image, draw, wide, high):
    card(draw, wide, high, (28, 80, 120))
    words(draw, (wide / 2, 42), 'NIGHT HAUL', font('deco', 38), (28, 80, 120))
    lines = ['The DINER gives you a HAUL to the next town.', 'MILES: the loops, the OVERPASS, the odometer, the tyres.', 'Mind the tank! Shoot F-U-E-L to fill it. A full tank',
             'also opens THE DOCK. Park 2 rigs there for a CONVOY.', 'Four riders double every score.', 'Five towns, then THE LONG HAUL.  Do not tilt.']
    for k, line in enumerate(lines):
        words(draw, (34, 88 + 42 * k), line, font('plain', 22.5), INK, anchor='lm')


def scores_card(image, draw, wide, high):
    card(draw, wide, high, (28, 80, 120))
    words(draw, (wide / 2, 64), '1 CAP', font('show', 72), (196, 40, 30))
    words(draw, (wide / 2, 124), '3 BALLS', font('deco', 44), INK)
    for k, line in enumerate(('1 cap back for every 100,000 points', 'Built from three dead trucks', 'by the drivers of this stop')):
        words(draw, (wide / 2, 196 + 46 * k), line, font('plain', 30), INK)


def sky_wall(image, draw, wide, high):
    """Night in the west, dawn in the east."""
    west = np.asarray(night(wide, high, [(0, (4, 6, 26)), (.6, (18, 24, 70)), (1, (44, 34, 96))], 151, .0016))
    east = blend([(0, (40, 34, 92)), (.55, (170, 66, 96)), (1, (255, 168, 84))], np.linspace(0, 1, high)[:, None] + (noise(high, wide, 5, 152) - .5) * .12)
    share = np.clip((np.linspace(0, 1, wide)[None, :, None] - .45) / .5, 0, 1)
    image.paste(Image.fromarray((west * (1 - share) + east * share).clip(0, 255).astype('u1')))
    ridge(ImageDraw.Draw(image), wide, high - 36, 46, 153, (20, 18, 46))


def road_strip(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=ASPHALT)
    for y in (4, high - 8):
        draw.rectangle((0, y, wide, y + 4), fill=PAPER)
    for x in range(0, wide, 64):
        draw.rectangle((x, high / 2 - 3, x + 36, high / 2 + 3), fill=GOLD)


def sling_plastic(image, draw, wide, high, number):
    image.paste(ground_tile(wide, high, [(0, (14, 24, 62)), (1, (40, 66, 120))], 161))
    draw.rectangle((0, 0, wide, high), outline=INK, width=12)
    shield(draw, (150, 236), 190, number)


def apron(image, draw, wide, high):
    """The front of a truck before the drain: bumper, lights and a number plate."""
    image.paste(ground_tile(wide, high, [(0, (120, 124, 134)), (1, (196, 202, 212))], 181))
    draw.rectangle((0, 0, wide, 26), fill=(232, 236, 242)), draw.line((0, 28, wide, 28), fill=INK, width=6)
    for x in (110, 914):
        draw.ellipse((x - 86, 74, x + 86, 246), fill=(255, 244, 200), outline=INK, width=12), draw.ellipse((x - 60, 100, x + 60, 220), outline=(226, 200, 130), width=6)
    draw.rounded_rectangle((262, 88, 762, 262), 18, fill=(24, 60, 110), outline=PAPER, width=10)
    words(draw, (512, 130), 'THE LONG HAUL', font('plain', 38), GOLD), words(draw, (512, 206), 'NITE 1', font('bold', 104), PAPER)


def everything():
    """The table's own pictures. name: (picture, whether it has see-through parts)"""
    return dict(field=(playfield(), False), lamps=(lamps_lit(L.LAMPS), True), backglass=(backglass(), False), side=(cabinet_side(), False), screen=(screen_sheet(L.SCREENS, draw_on_screen), False), things=(small_things(), False))
