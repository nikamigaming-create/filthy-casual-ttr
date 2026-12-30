"""Original paint for a roadside gallery. No pictures or fonts are copied into source."""
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw

from paint import font, grain, noise, screen_sheet, words

PETROL = (19, 66, 70)
INK = (36, 26, 25)
VERMILION = (195, 53, 35)
AMBER = (252, 177, 46)
IVORY = (255, 232, 172)


def star(draw, x, y, radius):
    points = []
    for index in range(10):
        angle = pi * index / 5
        r = radius * (.45 if index % 2 else 1)
        points.append((x + r * sin(angle), y - r * cos(angle)))
    draw.polygon(points, fill=AMBER, outline=INK, width=4)


def enamel():
    image = Image.new("RGB", (1024, 256), PETROL)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((9, 9, 1014, 246), 42, outline=AMBER, width=9)
    draw.rounded_rectangle((24, 24, 999, 231), 36, outline=IVORY, width=2)
    for x in (89, 935):
        star(draw, x, 113, 49)
        for y in (38, 218):
            draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=INK, outline=IVORY, width=2)
    words(draw, (517, 108), "BOTTLE ROW", font("bold", 145), VERMILION, 7)
    words(draw, (512, 99), "BOTTLE ROW", font("bold", 145), IVORY, 3)
    draw.polygon([(135, 192), (512, 184), (889, 192), (874, 221), (150, 221)], fill=VERMILION)
    words(draw, (512, 201), "ONE CAP     /     TWENTY SHOTS", font("plain", 35), IVORY, 1)
    return grain(image, 174)


def payout():
    image = Image.new("RGB", (1024, 256), (80, 20, 19))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((6, 6, 1017, 249), 26, outline=IVORY, width=7)
    for x, label, value in ((171, "CAN", "100"), (512, "BOTTLE", "150"), (853, "TIN", "250")):
        words(draw, (x, 52), label, font("plain", 58), IVORY, 1)
        words(draw, (x, 155), value, font("bold", 158), AMBER, 4)
    for x in (341, 683):
        draw.line((x, 26, x, 230), fill=IVORY, width=3)
    return grain(image, 175)


def canvas():
    high = 256
    y, x = np.mgrid[:high, :high]
    weave = np.sin(x * pi / 2) * np.cos(y * pi / 2)
    shade = noise(high, high, 8, 199) * .28 + .68 + .085 * weave
    return Image.fromarray((shade[..., None] * [224, 198, 147]).clip(0, 255).astype("uint8"))


def planks():
    image = Image.new("RGB", (512, 512))
    grain_map = noise(512, 512, 8, 241)
    y, _ = np.mgrid[:512, :512]
    shading = .66 + grain_map * .3 + .1 * np.sin((y + 11 * grain_map) * .89)
    image.paste(Image.fromarray((shading[..., None] * [191, 119, 79]).clip(0, 255).astype("uint8")))
    draw = ImageDraw.Draw(image)
    for line in range(0, 512, 128):
        draw.line((0, line, 511, line), fill=INK, width=3)
        draw.line((0, line + 3, 511, line + 3), fill=(220, 160, 105), width=1)
    return grain(image, 54, 3)


def title(_, draw):
    words(draw, (512, 94), "BOTTLE ROW", font("bold", 166), 255)


def everything():
    return {
        "enamel": (enamel(), False),
        "payout": (payout(), False),
        "canvas": (canvas(), False),
        "planks": (planks(), False),
        "screen": (screen_sheet(("Title",), title), False),
    }
