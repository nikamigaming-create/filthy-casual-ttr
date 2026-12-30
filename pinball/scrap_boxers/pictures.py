"""Draws every picture on Scrap Boxers: the mat, the crowd, the poster and the small things.

All of it is our own drawing. Nothing here comes from the game.
"""
from paint import *
from . import layout as L

SHEET = Sheet()
MAT, TAR, TEAL, MUSTARD, BLOOD = (186, 168, 130), (34, 26, 28), (34, 128, 126), (226, 164, 52), (176, 44, 28)
TIN, IRONWARE, BRASSY, DUST = (176, 184, 188), (96, 104, 104), (196, 142, 70), (120, 84, 60)
OUTLINE = (22, 14, 18)

# ------------------------------------------------------------------ the four boxers as a poster painter sees them


class Figure:
    """Draws in hundredths of a boxer's height; the ground lies below ``at``. ``way`` 1 looks to the right, -1 to the left."""

    def __init__(self, draw, at, size, way):
        self.draw, self.at, self.k, self.way = draw, at, size / 100, way

    def spot(self, x, y):
        return self.at[0] + x * self.k * self.way, self.at[1] - y * self.k

    def shape(self, points, fill, line=1.5):
        points = [self.spot(*p) for p in points]
        self.draw.polygon(points, fill=fill)
        self.draw.line([*points, points[0], points[1]], fill=OUTLINE, width=max(2, int(line * self.k)), joint='curve')

    def round(self, x, y, wide, high, fill, line=1.5):
        (a, b), (c, d) = self.spot(x - wide, y + high), self.spot(x + wide, y - high)
        self.draw.ellipse((min(a, c), b, max(a, c), d), fill=fill, outline=OUTLINE, width=max(2, int(line * self.k)))

    def rod(self, points, thick, fill):
        points = [self.spot(*p) for p in points]
        self.draw.line(points, fill=OUTLINE, width=int((thick + 2.4) * self.k), joint='curve')
        self.draw.line(points, fill=fill, width=int(thick * self.k), joint='curve')

    def spring(self, x, low, high, wide=5, turns=5):
        points = [(x + (wide if k % 2 else -wide), low + (high - low) * k / (2 * turns)) for k in range(2 * turns + 1)]
        self.rod(points, 1.7, TIN)

    def eyes(self, x, y, apart, fill, angry):
        for side in (-1, 1):
            self.round(x + side * apart, y, 3.0, 3.4, fill, 1)
            if angry:
                self.rod([(x + side * (apart + 3.6), y + 6.0), (x + side * (apart - 2.8), y + 3.2)], 1.2, OUTLINE)

    def arm(self, shoulder, elbow, fist, draw_fist):
        self.rod([shoulder, elbow, fist], 3.6, IRONWARE)
        self.round(*elbow, 3.2, 3.2, BRASSY)
        draw_fist(*fist)

    def foot(self):
        self.rod([(0, 0), (0, 26)], 5, TIN)
        self.shape([(-13, 0), (13, 0), (10, 5), (-10, 5)], IRONWARE)


def kid(draw, at, size, way=1, up=0):
    f = Figure(draw, at, size, way)
    f.foot()
    f.arm((-15, 52), (-24, 42), (-8, 58), lambda x, y: baseball(f, x, y))
    f.shape([(-18, 22), (18, 22), (18, 60), (-18, 60)], (92, 132, 164))
    f.shape([(-14, 26), (14, 26), (14, 56), (-14, 56)], (222, 200, 130))
    f.round(0, 41, 9, 9, MUSTARD), f.rod([(-6, 41), (6, 41)], 1.6, OUTLINE), f.rod([(0, 35), (0, 47)], 1.6, OUTLINE)
    f.spring(0, 60, 67 + up)
    y = 67 + up
    f.rod([(-10, y + 26), (-19, y + 24), (-19, y + 8)], 3, (40, 38, 42))
    f.shape([(-11, y), (11, y), (9, y + 30), (-9, y + 30)], TIN)
    f.shape([(8, y + 14), (19, y + 26), (9, y + 24)], TIN)
    f.shape([(-11, y + 30), (11, y + 30), (4, y + 36), (-4, y + 36)], IRONWARE), f.round(0, y + 38, 2.6, 2.6, OUTLINE)
    f.eyes(2, y + 17, 5, (150, 236, 255), False)
    f.arm((15, 52), (28, 40), (42, 60), lambda x, y: baseball(f, x, y))


def baseball(f, x, y):
    f.round(x, y, 8, 8, (240, 232, 210))
    f.rod([(x - 3, y + 6), (x - 1, y), (x - 3, y - 6)], .9, BLOOD), f.rod([(x + 3, y + 6), (x + 1, y), (x + 3, y - 6)], .9, BLOOD)


def mort(draw, at, size, way=-1, up=0):
    f = Figure(draw, at, size, way)

    def glove(x, y):
        f.shape([(x - 6, y - 9), (x + 6, y - 9), (x + 9, y + 4), (x + 5, y + 11), (x - 1, y + 12), (x - 7, y + 9), (x - 11, y + 1)], (112, 62, 38))
        f.rod([(x - 1, y + 9), (x, y - 1)], .9, OUTLINE)
    f.foot()
    f.arm((-17, 48), (-28, 42), (-16, 62), glove)
    f.rod([(-12, 56), (-26, 84)], .9, IRONWARE), f.rod([(12, 56), (24, 82)], .9, IRONWARE)
    f.shape([(-21, 24), (21, 24), (21, 57), (-21, 57)], (104, 66, 40)), f.shape([(-17, 28), (17, 28), (17, 53), (-17, 53)], (228, 208, 166))
    f.round(0, 43, 9, 6, MUSTARD), f.rod([(-12, 32), (12, 32)], 2, OUTLINE)
    f.shape([(-6, 57), (0, 53), (6, 57), (6, 50), (0, 53), (-6, 50)], OUTLINE)                    # a bow tie
    f.spring(0, 57, 64 + up)
    y = 64 + up
    f.shape([(-18, y), (18, y), (16, y + 8), (-16, y + 8)], IRONWARE), f.shape([(-14, y + 8), (14, y + 8), (14, y + 31), (-14, y + 31)], (178, 204, 220))
    f.rod([(-7, y + 31), (-7, y + 37), (7, y + 37), (7, y + 31)], 1.6, IRONWARE)
    for x in (-7, 7):
        f.shape([(x - 5, y + 29), (x + 5, y + 29), (x + 5, y + 36), (x - 5, y + 36)], (206, 142, 74), 1)
    f.eyes(1, y + 19, 6, (255, 214, 110), False)
    f.arm((17, 48), (30, 38), (38, 58), glove)


def kettle(draw, at, size, way=-1, up=0):
    f = Figure(draw, at, size, way)

    def iron(x, y):
        f.shape([(x - 11, y - 6), (x + 8, y - 6), (x + 15, y), (x + 8, y + 2), (x - 11, y + 2)], TIN)
        f.shape([(x - 9, y + 2), (x + 5, y + 2), (x, y + 7), (x - 9, y + 7)], (60, 62, 66)), f.rod([(x - 7, y + 7), (x - 6, y + 12), (x + 3, y + 11)], 2.4, OUTLINE)
    f.foot()
    f.arm((-14, 52), (-26, 44), (-16, 64), iron)
    f.shape([(-15, 20), (15, 20), (13, 28), (13, 56), (15, 62), (-15, 62), (-13, 56), (-13, 28)], (142, 92, 56))
    for k in range(3):
        f.rod([(-9, 50 - 5 * k), (0, 46 - 5 * k), (9, 50 - 5 * k)], 2, MUSTARD)                  # sergeant's stripes
    f.spring(0, 62, 69 + up)
    y = 69 + up
    f.rod([(-15, y + 18), (-34, y + 20)], 4, (40, 38, 42))
    f.shape([(-13, y), (13, y), (18, y + 19), (-18, y + 19)], TIN), f.shape([(-20, y + 19), (20, y + 19), (15, y + 25), (-15, y + 25)], IRONWARE)
    f.round(0, y + 28, 3, 3, OUTLINE)
    for k, x in enumerate((-9, 1, 10)):
        f.draw.ellipse((*f.spot(x - (4 + k) * way, y + 46 + 5 * k), *f.spot(x + (4 + k) * way, y + 34 + 5 * k)), fill=(226, 216, 206)) if way > 0 else f.draw.ellipse(
            (*f.spot(x + 4 + k, y + 46 + 5 * k), *f.spot(x - 4 - k, y + 34 + 5 * k)), fill=(226, 216, 206))
    f.eyes(2, y + 10, 6.5, (255, 92, 40), True)
    f.arm((14, 52), (28, 42), (42, 66), iron)


def auditor(draw, at, size, way=-1, up=0):
    f = Figure(draw, at, size, way)

    def eight(x, y):
        f.round(x, y, 8.5, 8.5, (26, 24, 30)), f.round(x, y, 4, 4, PAPER, 1), words(f.draw, f.spot(x, y), '8', font('bold', 7 * f.k), OUTLINE)
    f.foot()
    f.arm((-16, 48), (-28, 40), (-14, 60), eight)
    f.shape([(-20, 20), (20, 20), (20, 36), (15, 40), (13, 60), (-13, 60), (-15, 40), (-20, 36)], (190, 176, 160))
    f.shape([(-17, 23), (17, 23), (17, 33), (-17, 33)], (40, 36, 40))
    for row in range(3):
        for k in range(5):
            f.round(-9 + 4.5 * k, 41 + 5 * row, 1.5, 1.5, (BLOOD, MUSTARD, TEAL)[row], .5)
    f.spring(0, 60, 67 + up)
    y = 67 + up
    f.shape([(-11, y), (8, y), (8, y + 20), (-11, y + 20)], (62, 78, 70)), f.round(-1, y + 10, 5.5, 5.5, (30, 34, 38)), f.round(-1, y + 10, 2.4, 2.4, (170, 206, 220), .5)
    f.round(9, y + 27, 13, 13, TIN), f.round(9, y + 27, 6, 6, (255, 246, 200), 1)
    f.arm((16, 48), (30, 36), (40, 58), eight)


# ------------------------------------------------------------------ the poster over the ring

POSTER = (1024, 512)


def rays(wide, high, middle, dark, bright, count=22):
    y, x = np.mgrid[0:high, 0:wide]
    turn = np.arctan2(y - middle[1], x - middle[0]) * count / (2 * pi)
    far = np.hypot(x - middle[0], y - middle[1]) / wide
    odd = (turn % 1 < .5)[..., None]
    return (np.where(odd, dark, bright) * (1.12 - .55 * far)[..., None]).clip(0, 255)


def poster():
    wide, high = POSTER
    image = Image.fromarray(rays(wide, high, (wide / 2, high * .72), np.array((148, 40, 26)), np.array((214, 96, 34))).astype('u1'))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, high - 64, wide, high), fill=(56, 34, 34)), draw.line((0, high - 64, wide, high - 64), fill=OUTLINE, width=6)
    auditor(draw, (930, high - 58), 176, -1), kettle(draw, (836, high - 40), 214, -1), mort(draw, (700, high - 22), 262, -1)
    kid(draw, (300, high - 14), 306, 1, up=5)
    draw.polygon(star((492, 330), 74, 32, 9, 12), fill=OUTLINE), draw.polygon(star((492, 330), 64, 28, 9, 12), fill=PAPER)
    words(draw, (492, 330), 'CLONK!', font('show', 27), BLOOD)
    for shift, fill in ((7, OUTLINE), (0, MUSTARD)):
        words(draw, (wide / 2 + shift - 3, 72 + shift), 'SCRAP BOXERS', font('show', 104), fill, 5 if not shift else 7)
    words(draw, (16, 158), 'ONE COIN.  THREE ROUGH CUSTOMERS.', font('bold', 27), PAPER, 3, 'lm')
    words(draw, (16, 194), 'KEEP YOUR HEAD ON.', font('bold', 27), PAPER, 3, 'lm')
    draw.rectangle((4, 4, wide - 5, high - 5), outline=(246, 196, 88), width=6)
    return grain(image, 401)


# ------------------------------------------------------------------ the crowd behind the ropes

CROWD = (1024, 448)


def onlooker(draw, x, y, size, dice, tone):
    """Somebody in the smoke, seen against the light."""
    cloth = tuple(int(c * tone) for c in dice.choice([(112, 74, 52), (66, 84, 80), (128, 98, 54), (84, 52, 62), (70, 66, 88)]))
    skin = tuple(int(c * tone) for c in dice.choice([(196, 142, 104), (142, 94, 66), (112, 146, 92), (180, 168, 150)]))
    draw.ellipse((x - size * .62, y - size * .10, x + size * .62, y + size * 1.7), fill=cloth)
    draw.ellipse((x - size * .27, y - size * .66, x + size * .27, y + size * .04), fill=skin)
    hat = dice.integers(5)
    if hat == 0:
        draw.rounded_rectangle((x - size * .25, y - size * .92, x + size * .25, y - size * .48), size * .08, fill=cloth), draw.ellipse((x - size * .50, y - size * .58, x + size * .50, y - size * .42), fill=cloth)
    elif hat == 1:
        draw.pieslice((x - size * .30, y - size * .76, x + size * .30, y - size * .12), 180, 360, fill=(int(150 * tone), int(140 * tone), int(110 * tone)))
    elif hat == 2:
        for k in range(5):
            draw.polygon([(x + size * (-.08 + .04 * k), y - size * .60), (x + size * (-.12 + .06 * k), y - size * 1.02), (x + size * (.02 + .03 * k), y - size * .60)], fill=(int(190 * tone), int(60 * tone), int(40 * tone)))
    draw.arc((x - size * .13, y - size * .30, x + size * .13, y - size * .06), 0, 180, fill=INK, width=max(2, int(size * .06)))
    if dice.random() < .45:
        side = dice.choice([-1, 1])
        draw.line((x + side * size * .42, y + size * .3, x + side * size * .62, y - size * .55), fill=cloth, width=int(size * .20))
        a, b = x + side * size * .62, y - size * .66
        draw.ellipse((a - size * .13, b - size * .13, a + size * .13, b + size * .13), fill=skin)
        if dice.random() < .5:
            draw.rectangle((a - size * .17, b - size * .38, a + size * .17, b - size * .12), fill=(int(230 * tone), int(214 * tone), int(150 * tone)))


def crowd():
    wide, high = CROWD
    y = np.linspace(0, 1, high)[:, None] + (noise(high, wide, 5, 411) - .5) * .5
    image = Image.fromarray(blend([(0, (24, 14, 24)), (.5, (96, 48, 34)), (1, (52, 26, 26))], y).clip(0, 255).astype('u1'))
    draw = ImageDraw.Draw(image)
    dice = np.random.default_rng(23)
    for row in range(5):
        size, base = 50 + 13 * row, 110 + 82 * row
        for k in range(int(wide / size / .92) + 2):
            onlooker(draw, (k - .5 * (row % 2)) * size * .95 + dice.normal() * 5, base + dice.normal() * 8, size, dice, .42 + .13 * row)
    light = Image.new('L', (wide, high))
    beam = ImageDraw.Draw(light)
    for x, lean in ((170, 250), (854, -250)):
        beam.polygon([(x - 14, 0), (x + 14, 0), (x + lean + 150, high), (x + lean - 150, high)], fill=70)
    image.paste(Image.new('RGB', (wide, high), (255, 226, 160)), (0, 0), light.filter(ImageFilter.GaussianBlur(22)))
    draw = ImageDraw.Draw(image)
    for x, name in ((56, 'TEMPER'), (wide - 56, 'DOWN')):                          # the boards for the lamps, see layout.py
        x = wide - x
        draw.rounded_rectangle((x - 48, 8, x + 48, high - 8), 16, fill=(30, 22, 28), outline=(214, 170, 92), width=5)
        words(draw, (x, 40), name, font('bold', 29), PAPER)
    for lamp in L.LAMPS:
        x, y = wide / 2 + lamp.at[0] * wide / WALL[0], high - (lamp.at[1] - WALL[1]) * high / WALL[2]
        r = lamp.size * wide / WALL[0]
        for k, fill in ((1.3, INK), (1.18, (214, 170, 92)), (1.0, tuple(int(255 * (.10 + .34 * c)) for c in lamp.colour))):
            draw.ellipse((x - r * k, y - r * k, x + r * k, y + r * k), fill=fill)
    return grain(image, 402, 5)


WALL = (.760, .012, .332)         # the crowd's picture: how wide, its foot above the mat, how high

# ------------------------------------------------------------------ the mat


def mat():
    side = 1024
    image = ground_tile(side, side, [(0, (150, 128, 96)), (.5, MAT), (1, (204, 188, 150))], 420)
    draw, k = ImageDraw.Draw(image), side / (2 * L.RING)
    lid = .052 * L.SIZE * k
    for inset, wide, fill in ((14, 16, TEAL), (38, 5, BLOOD)):
        draw.rectangle((inset, inset, side - inset, side - inset), outline=fill, width=wide)
    x, y = side / 2, side / 2                                                      # a gear with two fists
    for n in range(16):
        a = 2 * pi * n / 16
        draw.line((x, y, x + 172 * cos(a), y + 172 * sin(a)), fill=TEAL, width=34)
    draw.ellipse((x - 152, y - 152, x + 152, y + 152), fill=TEAL), draw.ellipse((x - 124, y - 124, x + 124, y + 124), fill=MAT)
    draw.ellipse((x - 114, y - 114, x + 114, y + 114), outline=TEAL, width=5)
    words(draw, (x, y - 26), 'SCRAP', font('show', 60), BLOOD), words(draw, (x, y + 34), 'BOXERS', font('show', 48), BLOOD)
    for at, fill in ((L.KID_AT, (54, 104, 150)), (L.RIVAL_AT, BLOOD)):             # the lids they come up through
        a, b = side / 2 + at[0] * k, side / 2 - at[1] * k
        for grown, colour in ((1.12, fill), (1, (118, 112, 106))):
            draw.ellipse((a - lid * grown, b - lid * grown, a + lid * grown, b + lid * grown), fill=colour)
        for n in range(8):
            c, d = a + lid * .88 * cos(n * pi / 4), b + lid * .88 * sin(n * pi / 4)
            draw.ellipse((c - 6, d - 6, c + 6, d + 6), fill=TAR)
        draw.rectangle((a - lid, b - 3, a + lid, b + 3), fill=TAR)
    dice = np.random.default_rng(6)
    stains = Image.new('L', (side, side))
    pen = ImageDraw.Draw(stains)
    for _ in range(26):                                                            # oil, and where feet have been
        a, b, r = dice.integers(60, side - 60), dice.integers(60, side - 60), dice.integers(4, 26)
        pen.ellipse((a - r, b - r * dice.uniform(.5, 1), a + r, b + r), fill=int(dice.integers(50, 150)))
        for _ in range(4):
            c, d = a + dice.normal() * r * 1.6, b + dice.normal() * r * 1.6
            pen.ellipse((c - 3, d - 3, c + 3, d + 3), fill=150)
    for _ in range(70):
        a, b, t = dice.integers(80, side - 80), dice.integers(80, side - 80), dice.uniform(0, 6.28)
        pen.line((a, b, a + 60 * cos(t), b + 60 * sin(t)), fill=46, width=3)
    image.paste(Image.new('RGB', (side, side), TAR), (0, 0), stains.filter(ImageFilter.GaussianBlur(1.6)))
    return grain(image, 403, 7)


# ------------------------------------------------------------------ what the bench is made of


def planks():
    """Boards that a mechanic has worked on for years."""
    side = 512
    grain_ = noise(side, side, 3, 430) * .5 + .5 * np.repeat(np.random.default_rng(431).random((side, 1)), side, 1) * noise(side, side, 40, 432)
    pixels = blend([(0, (52, 32, 22)), (.5, (112, 74, 46)), (1, (150, 106, 68))], (grain_ - grain_.min()) / np.ptp(grain_)).astype('f4')
    for k in range(4):
        pixels[k * 128:k * 128 + 128] *= (.92, 1.06, .85, 1.0)[k]
        pixels[k * 128:k * 128 + 4] *= .3
    image = Image.fromarray(pixels.clip(0, 255).astype('u1'))
    stains = Image.new('L', (side, side))
    dice = np.random.default_rng(433)
    for _ in range(14):
        a, b, r = dice.integers(20, side - 20), dice.integers(20, side - 20), dice.integers(6, 30)
        ImageDraw.Draw(stains).ellipse((a - r, b - r, a + r, b + r), fill=int(dice.integers(40, 130)))
    image.paste(Image.new('RGB', (side, side), (20, 14, 14)), (0, 0), stains.filter(ImageFilter.GaussianBlur(5)))
    return image


def enamel():
    """White paint that has chipped off the iron, to be coloured by whatever wears it."""
    side = 256
    wear = noise(side, side, 9, 440)
    pixels = np.full((side, side, 3), 232, 'f4') + (noise(side, side, 5, 441)[..., None] - .5) * 60
    pixels[wear > .66] = (128, 104, 92)
    pixels[wear > .69] = (82, 66, 60)
    return Image.fromarray(pixels.clip(0, 255).astype('u1'))


# ------------------------------------------------------------------ the sides of the stand and small things


def side():
    wide, high = 1024, 512
    image = Image.fromarray(rays(wide, high, (wide * .5, high * .5), np.array((20, 70, 74)), np.array((30, 104, 102)), 18).astype('u1'))
    draw = ImageDraw.Draw(image)
    kid(draw, (330, high - 16), 380, 1, up=22)
    kettle(draw, (740, high - 16), 372, -1)
    draw.polygon(star((536, 196), 84, 36, 9, 12), fill=OUTLINE), draw.polygon(star((536, 196), 72, 32, 9, 12), fill=MUSTARD)
    words(draw, (536, 196), 'DONK!', font('show', 34), BLOOD)
    draw.rectangle((6, 6, wide - 7, high - 7), outline=MUSTARD, width=8)
    return grain(image, 404)


def name_plate(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(120, 34, 24)), draw.rectangle((8, 8, wide - 9, high - 9), outline=MUSTARD, width=6)
    words(draw, (wide / 2, high / 2), 'SCRAP BOXERS', font('show', high * .56), PAPER, 5)


def rules(image, draw, wide, high):
    draw.rectangle((0, 0, wide, high), fill=(206, 190, 154)), draw.rectangle((8, 8, wide - 9, high - 9), outline=TAR, width=4)
    words(draw, (wide / 2, 34), 'HOUSE RULES', font('deco', 34), BLOOD)
    for k, line in enumerate(('LEVER FORWARD: HIT.  LEVER BACK: GUARD.', 'WIND UP. A HURRIED FIST IS A SOFT FIST.', 'GUARD AT THE LAST MOMENT AND HE STANDS OPEN.', 'IF HE BOILS OVER, HOLD ON. THEN HIT HIM.', 'NO REFUNDS FOR LOST HEADS.')):
        words(draw, (wide / 2, 76 + 31 * k), line, font('bold', 25), TAR)


def panel(image, draw, wide, high):
    """The board in front of the levers: hazard stripes and wear."""
    draw.rectangle((0, 0, wide, high), fill=(62, 60, 64))
    for k in range(-2, wide // 24 + 2):
        draw.polygon([(k * 48, high), (k * 48 + 24, high), (k * 48 + 54, 0), (k * 48 + 30, 0)], fill=MUSTARD)
    image.paste(grain(image, 405, 12))


def cards():
    SHEET.clear()
    SHEET.add('name', 1024, 160, name_plate)
    SHEET.add('rules', 640, 232, rules)
    SHEET.add('panel', 1024, 72, panel)
    SHEET.add('coin door', 512, 512, coin_door)
    SHEET.add('start', 128, 128, start_button)
    return SHEET.image


# ------------------------------------------------------------------ the display


def shown(name, draw):
    wide, high = 1024, 192
    if name == 'Title':
        words(draw, (wide / 2, high / 2), 'SCRAP BOXERS', font('bold', 150), 255, 0)
        return
    who = dict(Mort=mort, Kettle=kettle, Auditor=auditor)
    if name in who:
        text = dict(Mort='A BUTLER', Kettle='ALL STEAM', Auditor='YOU OWE HIM')[name]
        words(draw, (24, high / 2), 'NEXT:', font('bold', 88), 255, 0, 'lm'), words(draw, (250, high / 2), text, font('bold', 132), 255, 0, 'lm')
    elif name == 'Headless':
        words(draw, (wide / 2, high / 2), 'LOST: 1 HEAD', font('bold', 140), 255, 0)
    else:
        words(draw, (wide / 2, high / 2), 'LAST HEAD ON', font('bold', 140), 255, 0)


def everything():
    """name: (picture, whether it has see-through parts)"""
    return dict(field=(mat(), False), backglass=(poster(), False), crowd=(crowd(), False), side=(side(), False), planks=(planks(), False), enamel=(enamel(), False), things=(cards(), False),
                lamps=(lamps_lit(L.LAMPS), True), screen=(screen_sheet(L.SCREENS, shown), False))


cards()                # so that the patches are known without drawing everything
