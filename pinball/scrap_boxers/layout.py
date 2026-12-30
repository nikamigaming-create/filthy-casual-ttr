"""Where everything stands on Scrap Boxers: the ring, the boxers and what they are made of, the levers and the lamps.

python -m scrap_boxers.layout        writes ring_data.hpp anew

In metres. The field's zero is the middle of the mat: x to the right, y away from the player, z up. A boxer has a frame of
its own: x to its right, y towards the other one, z up from the mat. All of a boxer is measured there, SIZE times smaller
than it stands in the ring.
"""
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path

from kit import AMBER, GREEN, RED, Lamp, Miniature, number

NAME = 'Scrap Boxers'

FIELD = (0, .430, .860)       # the middle of the mat, from the floor below the middle of the stand's front
RING = .300                   # half the mat
SIZE = 1.50
APART = .130 * SIZE           # of each boxer from the middle
AXIS = 45.0                   # degrees: they stand in two corners, so that the player sees the other one's face past their own
KID_AT = (-APART * sin(radians(AXIS)), -APART * cos(radians(AXIS)), 0)
RIVAL_AT = (-KID_AT[0], -KID_AT[1], 0)

NECK = .055                   # how far a head comes up before it leaves its spring
SPRING = .016                 # the spring's length when the head sits firmly
BONE = .108                   # each half of an arm
SHOULDER = .152               # height
LEVER = (.170, -.475, -.030)  # where the right one turns; the left one mirrors it
LEVER_LONG = .150


@dataclass
class Junk:
    """One of New Vegas's own things as a part of a boxer: turned around z, then leaned around x. ``at`` is its foot in the
    part's own frame, or its middle."""
    model: str
    at: tuple
    high: float               # of the thing itself, as it stands in the game
    box: tuple
    turn: float = 0.0
    lean: float = 0.0
    middle: bool = False


@dataclass
class Build:
    """What a boxer is made of."""
    name: str
    body: Junk
    head: Junk
    fist: Junk
    neck: float               # height of the spring's foot
    wide: float               # from the middle to a shoulder
    eyes: list                # on the head: place and size of each
    colour: tuple


BASEBALL = Junk('clutter\\sportsequipment\\baseball.nif', (0, 0, 0), .044, ((-3.8, -3.8, -3.8), (3.8, 3.8, 3.8)), middle=True)
GLOVE = Junk('clutter\\sportsequipment\\baseballglove.nif', (0, 0, 0), .066, ((-8.4, -6.4, -10.6), (8.4, 6.4, 10.6)), middle=True)
IRON = Junk('clutter\\junk\\iron01.nif', (0, .004, 0), .072, ((-5.1, -5.9, -12.3), (5.1, 5.9, 12.3)), 180, -90, True)
EIGHT = Junk('clutter\\billiards\\pool8ball.nif', (0, 0, 0), .046, ((-3.5, -3.5, -3.5), (3.5, 3.5, 3.5)), 0, 90, True)

BUILDS = [
    Build('Kid', Junk('clutter\\junk\\lunchbox.nif', (0, 0, .130), .052, ((-3.5, -11.2, 0), (11.4, 4.0, 7.3)), -90, 90, True),
          Junk('clutter\\junk\\coffeepot01.nif', (0, 0, 0), .086, ((-8.9, -13.5, -15.4), (8.9, 13.5, 15.4)), 180), BASEBALL,
          .184, .064, [((-.013, .0245, .052), .0062), ((.013, .0245, .052), .0062)], (.22, .44, .66)),
    Build('Mort', Junk('clutter\\vintageradio\\vintageradio01.nif', (.011, 0, .072), .150, ((-16.7, -10.3, -.2), (22.7, 11.5, 42.5)), 180),
          Junk('clutter\\toaster\\toaster.nif', (0, 0, 0), .084, ((-14.3, -6.1, -.1), (14.3, 6.1, 30.7)), 180), GLOVE,
          .176, .074, [((-.017, .0168, .045), .0064), ((.017, .0168, .045), .0064)], (.60, .47, .31)),
    Build('Kettle', Junk('clutter\\junk\\coffeeurn01.nif', (0, 0, .062), .128, ((-18.1, -20.2, -32.4), (18.1, 20.2, 32.4))),
          Junk('clutter\\junk\\pressurecooker01.nif', (0, -.026, 0), .064, ((-10.7, -17.2, -8.0), (10.7, 17.2, 7.6)), 180), IRON,
          .190, .058, [((-.016, .0365, .034), .0072), ((.016, .0365, .034), .0072)], (.42, .56, .30)),
    Build('Auditor', Junk('clutter\\grocery\\cashregister01.nif', (0, 0, .070), .112, ((-14.7, -19.1, 0), (14.4, 10.0, 33.7)), 180),
          Junk('clutter\\junk\\camera01.nif', (-.018, 0, 0), .096, ((-7.0, -12.8, -15.6), (7.0, 12.8, 15.6)), 90), EIGHT,
          .184, .066, [((-.0325, .016, .070), .0130)], (.52, .50, .46)),
]


# The game's own things in the order of their places in the model: for each boxer its body, its head and both fists.
# Each hangs in a part that has its place and its lean, see models.py.
MINIATURES = [Miniature(junk.model, (0, 0, 0), junk.high, junk.box, junk.turn, middle=junk.middle) for build in BUILDS for junk in (build.body, build.head, build.fist, build.fist)]

# The knobs of the levers.
KNOBS = [Miniature(f'clutter\\billiards\\pool{number}ball.nif', (0, 0, LEVER_LONG), .046, ((-3.5, -3.5, -3.5), (3.5, 3.5, 3.5)), middle=True) for number in (2, 5)]
MINIATURES += KNOBS

# On the board behind the ring: how hot the other one's temper is, and which of the three lie beaten. ``at`` is x and the
# height above the mat.
TEMPER, WINS = 6, 3
LAMPS = [
    *(Lamp(f'Temper{k + 1}', (.340, .066 + .043 * k), 'round', (AMBER, AMBER, AMBER, (1.0, .40, .08), (1.0, .28, .08), RED)[k], .0155) for k in range(TEMPER)),
    *(Lamp(f'Beaten{k + 1}', (-.340, .080 + .085 * k), 'round', GREEN, .0200) for k in range(WINS)),
]

SCREENS = ('Title', 'Mort', 'Kettle', 'Auditor', 'Headless', 'Champion')


def header():
    lines = ['// Made by scrap_boxers/layout.py. Change it there.', '#pragma once', '', 'namespace pinball::scrap_boxers {', '']
    lines += ['enum class Lamp { ' + ', '.join(l.name for l in LAMPS) + ', Count };', 'enum class Picture { None, ' + ', '.join(SCREENS) + ', Count };', '']
    sizes = dict(RingHalf=RING, Size=SIZE, Apart=APART, Axis=radians(AXIS), NeckRise=NECK, SpringLength=SPRING, Bone=BONE, ShoulderHigh=SHOULDER, LeverX=LEVER[0], LeverY=LEVER[1], LeverZ=LEVER[2], LeverLong=LEVER_LONG)
    lines += [f'constexpr float {name} = {number(value)};' for name, value in sizes.items()]
    lines += ['', '// What a boxer is made of, as far as its moves need to know. The first one is the player\'s.', 'struct Build { const char* name; float neck, wide; };',
              'constexpr Build Builds[] = {' + ', '.join(f'{{"{b.name}", {number(b.neck)}, {number(b.wide)}}}' for b in BUILDS) + '};', '', '}', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    (Path(__file__).resolve().parent / 'ring_data.hpp').write_text(header(), encoding='utf-8', newline='\n')
