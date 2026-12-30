"""The sounds of the machine itself, made here from waves and noise, and the game's own voices, named by their files.

SOUNDS has one entry for each value of ``Sound`` in arcade.hpp, in the same order.
"""
import io
import wave

import numpy as np

RATE = 44100


def silence(seconds):
    return np.zeros(int(RATE * seconds))


def tone(note, seconds, fade, loud=1.0, partials=((1, 1.0),), bend=0.0):
    """A ringing note. ``partials``: how many times its pitch, and how loud. ``bend`` moves the pitch by that share."""
    t = np.arange(int(RATE * seconds)) / RATE
    path = note * (t + bend * t * t / (2 * seconds))
    out = sum(share * np.sin(2 * np.pi * path * times) * np.exp(-t / (fade / times ** .5)) for times, share in partials)
    return loud * out * np.minimum(1, t / .0015)


def hiss(seconds, fade, loud=1.0, low=200, high=6000, seed=1):
    """Noise between two pitches that dies away."""
    n = int(RATE * seconds)
    spectrum = np.fft.rfft(np.random.default_rng(seed).normal(size=n))
    pitch = np.fft.rfftfreq(n, 1 / RATE)
    spectrum *= 1 / (1 + (low / np.maximum(pitch, 1)) ** 4) / (1 + (pitch / high) ** 4)
    out = np.fft.irfft(spectrum, n)
    return loud * out / np.abs(out).max() * np.exp(-np.arange(n) / RATE / fade)


def mix(*pieces):
    """Pieces with their starts in seconds."""
    whole = np.zeros(max(int(at * RATE) + len(piece) for at, piece in pieces))
    for at, piece in pieces:
        start = int(at * RATE)
        whole[start:start + len(piece)] += piece
    return whole


BELL = ((1, 1.0), (2.76, .45), (5.4, .22), (8.9, .08))
CHIME = ((1, 1.0), (2.0, .25), (3.01, .15), (4.2, .08))


def thunk(note, loud=1.0, seed=3):
    """A coil that slams iron against wood."""
    return mix((0, tone(note, .16, .035, .8 * loud, bend=-.5)), (0, hiss(.12, .012, .7 * loud, 300, 4500, seed)))


def chimes(*notes, step=.09, ring=.45, loud=.55):
    return mix(*((k * step, tone(note, ring * 3, ring, loud, CHIME)) for k, note in enumerate(notes) if note))


def brass(note, seconds, loud=.4):
    """A small fanfare horn."""
    t = np.arange(int(RATE * seconds)) / RATE
    shape = np.minimum(1, t / .02) * np.minimum(1, (seconds - t) / .05)
    return loud * shape * sum(np.sin(2 * np.pi * note * k * t * (1 + .002 * np.sin(33 * t))) / k ** 1.2 for k in range(1, 9))


def fanfare(*notes, step=.12, last=.5):
    pieces = [(k * step, brass(note, last if k == len(notes) - 1 else step * .92)) for k, note in enumerate(notes) if note]
    return mix(*pieces)


def buzzer(note, seconds, loud=.4):
    t = np.arange(int(RATE * seconds)) / RATE
    return loud * np.tanh(3 * np.sin(2 * np.pi * note * t) + 1.5 * np.sin(2 * np.pi * note * 1.02 * t)) * np.minimum(1, (seconds - t) / .04)


def growl(seconds, note, loud=.8):
    t = np.arange(int(RATE * seconds)) / RATE
    rough = np.sin(2 * np.pi * note * t + 3 * np.sin(2 * np.pi * 31 * t) + 2 * np.sin(2 * np.pi * 47 * t))
    return loud * rough * np.sin(np.pi * t / seconds) ** .7 + hiss(seconds, seconds, .25, 100, 900, 9) * np.sin(np.pi * t / seconds)


def ratchet(count, step, note):
    return mix(*((k * step, tone(note * (1 + .04 * (k % 2)), .05, .010, .5, BELL) + hiss(.05, .006, .4, 900, 7000, k)) for k in range(count)))


def rocket(seconds):
    t = np.arange(int(RATE * seconds)) / RATE
    push = np.minimum(1, t / .5) * np.minimum(1, (seconds - t) / 1.2)
    return push * (hiss(seconds, 99, .9, 40, 900, 5) + tone(48, seconds, 99, .4))


def horn(seconds):
    """The air horn of a truck: three pipes that do not quite agree."""
    t = np.arange(int(RATE * seconds)) / RATE
    pipes = sum(np.tanh(2.5 * np.sin(2 * np.pi * note * t + .3 * np.sin(2 * np.pi * 5 * t))) for note in (155.6, 185.0, 233.1))
    return .3 * pipes * np.minimum(1, t / .04) * np.minimum(1, (seconds - t) / .15)


def engine(seconds):
    """A big diesel that pulls away."""
    t = np.arange(int(RATE * seconds)) / RATE
    beat = 2 * np.pi * (24 * t + 9 * t * t)
    fires = np.tanh(4 * np.sin(beat)) * .5 + .4 * np.sin(beat / 2) + .25 * np.sin(beat * 3)
    shape = np.minimum(1, t / .15) * np.minimum(1, (seconds - t) / .8)
    return shape * (.7 * fires + hiss(seconds, 99, .35, 60, 700, 50) * (1 + .6 * np.sin(beat)))


def boing(seconds):
    """A long spring that has lost what it held."""
    t = np.arange(int(RATE * seconds)) / RATE
    swing = 2 * np.pi * 170 * t + 5 * np.sin(2 * np.pi * 9 * t) * np.exp(-t / .6)
    return .7 * (np.sin(swing) + .4 * np.sin(2.7 * swing)) * np.exp(-t / .45) * np.minimum(1, t / .003)


def whistle(seconds):
    """A kettle that boils."""
    t = np.arange(int(RATE * seconds)) / RATE
    path = 2 * np.pi * (1500 * t + 330 * t * t - 60 * t ** 3) + .6 * np.sin(2 * np.pi * 17 * t)
    return .35 * np.sin(path) * np.minimum(1, t / .35) * np.minimum(1, (seconds - t) / .2)


C, D, E, F, G, A, B = 523.25, 587.33, 659.26, 698.46, 783.99, 880.0, 987.77
SOUNDS = [
    ('Coin', lambda: mix((0, tone(2100, .4, .07, .5, BELL)), (.07, tone(2650, .5, .09, .5, BELL)), (.2, thunk(140, .6)))),
    ('Start', lambda: fanfare(C / 2, E / 2, G / 2, C, 0, G / 2, C, step=.11, last=.6)),
    ('Plunge', lambda: mix((0, hiss(.25, .05, .5, 900, 7000, 11)), (0, tone(190, .3, .05, .8, BELL)), (.02, tone(430, .5, .09, .3, BELL)))),
    ('FlipperUp', lambda: thunk(165, 1.0, 21)),
    ('FlipperDown', lambda: thunk(110, .45, 22)),
    ('Bumper', lambda: mix((0, thunk(210, 1.0, 23)), (.004, tone(A, .5, .10, .35, CHIME)))),
    ('Sling', lambda: thunk(260, .9, 24)),
    ('Target', lambda: mix((0, thunk(320, .6, 25)), (.01, tone(E * 2, .6, .14, .4, CHIME)))),
    ('TargetsReset', lambda: mix((0, thunk(90, .9, 26)), (.05, thunk(120, .7, 27)))),
    ('Lane', lambda: chimes(G, ring=.25)),
    ('Spinner', lambda: ratchet(9, .055, 1300)),
    ('Rail', lambda: mix((0, hiss(.7, .3, .35, 500, 3000, 28)), (0, tone(240, .7, .25, .3, BELL)))),
    ('Chain', lambda: ratchet(14, .06, 520)),
    ('OverTheTop', lambda: fanfare(G / 2, C, E, G, step=.09, last=.45)),
    ('CoasterEnd', lambda: mix((0, thunk(180, .5, 29)), (.02, tone(300, .5, .12, .3, BELL)))),
    ('DinkyBite', lambda: mix((0, growl(.9, 85)), (.45, thunk(130, .8, 30)))),
    ('DinkyPrize', lambda: chimes(E, G, B, E * 2, step=.08)),
    ('VaultOpen', lambda: mix((0, hiss(1.6, .9, .5, 60, 700, 31)), (.1, tone(70, 1.5, .7, .6, BELL)), (1.1, tone(95, 1.0, .4, .7, BELL)))),
    ('VaultLock', lambda: mix((0, tone(110, 1.1, .4, .8, BELL)), (.2, thunk(80, 1, 32)), (.35, chimes(C, G, step=.1)))),
    ('VaultClang', lambda: tone(150, .9, .22, .7, BELL)),
    ('Countdown', lambda: tone(A / 2, .5, .4, .5, ((1, 1), (2, .5), (3, .3)))),
    ('Launch', lambda: rocket(4.0)),
    ('Jackpot', lambda: mix((0, fanfare(C, E, G, C * 2, G, C * 2, step=.10, last=.7)), (.2, ratchet(16, .05, 2100) * .5))),
    ('SuperJackpot', lambda: mix((0, fanfare(C / 2, G / 2, C, E, G, C * 2, E * 2, step=.11, last=1.0)), (0, ratchet(24, .05, 2100) * .5))),
    ('ModeStart', lambda: fanfare(A / 2, A / 2, D, F, A, step=.11, last=.5)),
    ('ModeDone', lambda: fanfare(D, F, A, D * 2, A, D * 2, step=.10, last=.7)),
    ('Combo', lambda: chimes(C, E, G, step=.05, ring=.2)),
    ('Kickback', lambda: thunk(150, 1.0, 33)),
    ('BallSaved', lambda: chimes(G, C * 2, G, C * 2, step=.07, ring=.25)),
    ('Drain', lambda: mix((0, thunk(75, .8, 34)), (.05, brass(D / 2, .25)), (.32, brass(C / 2, .25)), (.6, brass(A / 4, .6)))),
    ('Warning', lambda: buzzer(120, .45)),
    ('Tilt', lambda: mix((0, buzzer(95, .9)), (.9, tone(90, 1.0, .5, .5, bend=-.8)))),
    ('Bonus', lambda: chimes(C, D, E, F, G, A, B, C * 2, step=.10, ring=.2)),
    ('ExtraBall', lambda: mix((0, thunk(300, 1.0, 35)), (.02, tone(1800, .5, .10, .6, BELL)), (.2, chimes(G, C * 2, E * 2)))),
    ('GameOver', lambda: fanfare(G / 2, F / 2, E / 2, D / 2, C / 2, step=.20, last=.9)),
    ('Record', lambda: fanfare(C, C, C, E, G, 0, E, G, C * 2, step=.12, last=1.2)),
    ('Nudge', lambda: mix((0, tone(60, .3, .07, .9)), (0, hiss(.2, .03, .4, 80, 1200, 36)))),
    ('Horn', lambda: mix((0, horn(1.1)), (1.25, horn(1.6)))),
    ('Engine', lambda: engine(2.6)),
    ('Fuel', lambda: mix(*((.16 * k, tone(1500 + 60 * k, .3, .05, .5, BELL)) for k in range(7)), (0, hiss(1.3, .8, .25, 300, 1800, 48)))),
    ('Brakes', lambda: mix((0, hiss(1.2, .35, .9, 900, 7000, 49)), (.05, tone(1150, .5, .20, .20, bend=-.25)))),
    ('Bell', lambda: mix(*((.23 * k, tone(930, 1.4, .32, .7, BELL)) for k in range(2)))),
    ('Swing', lambda: mix((0, tone(300, .12, .03, .35, BELL, bend=.5)), (.01, hiss(.16, .05, .45, 500, 3500, 51)))),
    ('Clank', lambda: mix((0, thunk(150, 1.0, 52)), (0, tone(610, .5, .09, .5, BELL)), (.004, hiss(.12, .015, .6, 1200, 9000, 53)))),
    ('Clunk', lambda: mix((0, thunk(120, .9, 54)), (0, tone(260, .25, .04, .4, BELL)))),
    ('Parry', lambda: mix((0, tone(1240, .8, .20, .5, BELL)), (0, thunk(210, .7, 55)), (.05, tone(1860, .7, .16, .3, BELL)))),
    ('Neck', lambda: ratchet(4, .035, 700)),
    ('HeadOff', lambda: mix((0, thunk(95, 1.0, 56)), (.02, boing(1.6)), (1.0, tone(520, .5, .10, .5, BELL)), (1.28, tone(560, .4, .08, .35, BELL)), (1.46, tone(590, .4, .07, .25, BELL)))),
    ('Steam', lambda: mix((0, hiss(1.5, .8, .6, 1500, 9000, 57)), (0, whistle(1.4)))),
    ('Toast', lambda: mix((0, thunk(240, .9, 58)), (.01, tone(980, .4, .07, .5, BELL)), (.05, tone(2300, .9, .25, .35, CHIME)))),
    ('Riser', lambda: mix((0, hiss(1.7, 9, .25, 120, 900, 59)), (0, ratchet(17, .09, 330)), (1.65, thunk(100, .9, 60)))),
    # Not told by the game's rules: the view plays these itself.
    ('Roll1', lambda: hiss(.34, 9, .30, 140, 900, 41) * np.hanning(int(RATE * .34))),
    ('Roll2', lambda: hiss(.34, 9, .55, 160, 1500, 42) * np.hanning(int(RATE * .34))),
    ('Wire', lambda: (hiss(.30, 9, .30, 700, 3500, 43) + tone(330, .30, 9, .10, BELL)) * np.hanning(int(RATE * .30))),
    ('Shot', lambda: mix((0, hiss(.25, .018, .9, 500, 9000, 44)), (0, tone(170, .2, .03, .7, bend=-.7)))),
    ('Laser', lambda: tone(2400, .25, .07, .5, ((1, 1), (1.5, .4)), bend=-.85)),
    ('Knock', lambda: thunk(420, .5, 45)),
    ('Boom', lambda: mix((0, hiss(1.1, .22, 1.0, 40, 1400, 46)), (0, tone(62, .8, .16, .9, bend=-.6)), (.02, hiss(.2, .03, .5, 900, 8000, 47)))),
]


def wav(samples):
    """Loudest at three quarters, so that several together do not crackle."""
    whole = np.clip(samples / max(1.0, np.abs(samples).max()) * .75, -1, 1)
    file = io.BytesIO()
    with wave.open(file, 'wb') as out:
        out.setnchannels(1), out.setsampwidth(2), out.setframerate(RATE)
        out.writeframes((whole * 32767).astype('<i2').tobytes())
    return file.getvalue()
