"""Cuts the film: a little glow around bright lamps, the captions, and the sounds the machine made at those moments.

python reel/cut.py shots              turns finished pictures into one file a shot and deletes the pictures
python reel/cut.py film <file>        joins the shots, with sound and captions
python reel/cut.py game <file>        the same shots as New Vegas shows them, from art/real, with the player's own hands among them
"""
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import game_models
import paint
import voices

STORE, FPS, RATE = HERE / 'art/reel', 24, 44100
ORDER = ['zero', 'plunger', 'bumpers', 'flipper', 'coaster', 'dinky', 'fight', 'strip', 'glide', 'score', 'vault', 'away', 'around', 'ending']
NOTE = 'Rendered in Blender from the models of the mod. Not footage of the game.'

GAME = HERE / 'art/real'
GAME_ORDER = ['zero', 'hands', 'rally', 'bumpers', 'flipper', 'coaster', 'plunger', 'dinky', 'fight', 'strip', 'glide', 'score', 'vault', 'away', 'around', 'ending']
GAME_NOTE = 'Fallout: New Vegas, ray traced. The camera flies free: the game stops for every picture.'
HANDS_NOTE = 'Fallout: New Vegas, ray traced, played live with both hands in a simulated VR headset.'
LIVE = {'hands': (1.6, 5.2), 'rally': (17.3, 7.3)}      # the parts of the live take, hands.mp4: from, seconds
SOUND_NAMES = ['Coin', 'Start', 'Plunge', 'FlipperUp', 'FlipperDown', 'Bumper', 'Sling', 'Target', 'TargetsReset', 'Lane', 'Spinner', 'Rail', 'Chain', 'OverTheTop', 'CoasterEnd', 'DinkyBite', 'DinkyPrize',
               'VaultOpen', 'VaultLock', 'VaultClang', 'Countdown', 'Launch', 'Jackpot', 'SuperJackpot', 'ModeStart', 'ModeDone', 'Combo', 'Kickback', 'BallSaved', 'Drain', 'Warning', 'Tilt', 'Bonus', 'ExtraBall',
               'GameOver', 'Record', 'Nudge', 'Horn', 'Engine', 'Fuel', 'Brakes', 'Roll1', 'Roll2', 'Wire', 'Shot', 'Laser', 'Knock', 'Boom']                  # as speaker.hpp counts them


def plan():
    """The shots of film.py, without Blender: when each begins, its paces and its length."""
    text = (Path(__file__).with_name('film.py')).read_text(encoding='utf-8')
    found = {}
    for name, begin, paces in re.findall(r"^    '(\w+)': Shot\(\w+, ([\d.]+), \((\(.*?\),?)\)[,)]", text, re.M):
        found[name] = (float(begin), [tuple(float(v) for v in p.split(',')) for p in re.findall(r'\(([\d., ]+)\)', paces)])
    return found


SHOTS = plan()


def length(name):
    if name in LIVE:
        return round(LIVE[name][1] * FPS)
    return round(sum(seconds for seconds, _ in SHOTS[name][1]) * FPS)


def glowing(picture):
    """Bright lamps bleed a little, as in a lens."""
    light = picture.astype('f4') / 255
    bright = np.clip(light.max(2, keepdims=True) - .72, 0, 1) / .28 * light
    small = cv2.resize(bright, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    halo = .55 * cv2.GaussianBlur(small, (0, 0), 3) + .30 * cv2.GaussianBlur(small, (0, 0), 11) + .15 * cv2.GaussianBlur(small, (0, 0), 32)
    halo = cv2.resize(halo, (picture.shape[1], picture.shape[0]), interpolation=cv2.INTER_LINEAR)
    out = 1 - (1 - light) * (1 - np.clip(halo * .55, 0, 1))
    return (out * 255 + .5).clip(0, 255).astype('u1')


def video(file, quality, more=()):
    return subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', str(FPS), '-i', '-', *more,
                             '-c:v', 'libx264', '-preset', 'medium', '-crf', str(quality), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(file)], stdin=subprocess.PIPE)


def shots():
    for name in ORDER:
        frames = sorted((STORE / 'frames').glob(f'{name}-*.png'))
        if len(frames) < length(name):
            continue
        out = video(STORE / f'{name}.mp4', 8)
        for frame in frames:
            out.stdin.write(cv2.imread(str(frame)).tobytes())
        out.stdin.close()
        if out.wait():
            raise SystemExit(f'{name} was not written')
        for frame in frames:
            frame.unlink()
        print(name, len(frames))


def caption(size, lines, low):
    """White words with a soft shadow on nothing."""
    image = Image.new('RGBA', size)
    draw = ImageDraw.Draw(image)
    for text, face, high, y in lines:
        draw.text((size[0] / 2 if low is None else low, y), text, font=ImageFont.truetype(paint.FONTS[face], high), fill=(255, 244, 222, 255), anchor='mm' if low is None else 'lm', stroke_width=max(1, high // 16), stroke_fill=(10, 6, 14, 210))
    return np.asarray(image, 'f4')


def laid(picture, words, share):
    alpha = words[:, :, 3:] / 255 * share
    return (picture * (1 - alpha) + words[:, :, 2::-1] * alpha).astype('u1')


def own_sound(name):
    with wave.open(str(HERE / f'build/mod/sound/fx/FilthyCasual/Pinball/{name}.wav')) as file:
        raw = np.frombuffer(file.readframes(file.getnframes()), 'i2').astype('f4') / 32768
        return np.interp(np.arange(0, len(raw), file.getframerate() / RATE), np.arange(len(raw)), raw)


def spoken(number):
    """One of New Vegas's own voices, read from the game itself and kept nowhere."""
    file = game_models.read('Voices', 'sound/' + voices.file(voices.VOICES[number]))
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', '-', '-f', 'f32le', '-ac', '1', '-ar', str(RATE), '-'], input=file, stdout=subprocess.PIPE, check=True).stdout
    line = np.frombuffer(raw, 'f4')
    return line * .5 / max(np.abs(line).max(), 1e-6)


class Track:
    """The sound of a whole film."""
    def __init__(self, seconds):
        self.whole = np.zeros(int(RATE * (seconds + 4)), 'f4')
        self.sounds, self.silent_at = {}, 0.

    def lay(self, line, at, loud):
        start = int(at * RATE)
        line = line[:max(0, len(self.whole) - start)]
        self.whole[start:start + len(line)] += loud * line

    def put(self, name, at, loud=1., slow=1.):
        if name not in self.sounds:
            self.sounds[name] = own_sound(name)
        line = self.sounds[name]
        if slow < 1:                                            # slowed pictures sound lower and longer
            line = np.interp(np.arange(0, len(line) - 1, max(.45, slow)), np.arange(len(line)), line)
        self.lay(line, at, loud)

    def say(self, number, at):
        """One voice at a time, as at the table."""
        if at < self.silent_at:
            return
        line = spoken(number)
        self.lay(line, at, 1.5)
        self.silent_at = at + len(line) / RATE + .2

    def write(self, file, seconds):
        whole = np.tanh(self.whole * .8)
        whole *= .89 / max(np.abs(whole).max(), 1e-6)
        with wave.open(str(file), 'wb') as out:
            out.setnchannels(1), out.setsampwidth(2), out.setframerate(RATE)
            out.writeframes((whole[:int(seconds * RATE)] * 32767).astype('i2').tobytes())


def recorded():
    """What the recorded game was heard to do: when, what, and the number of the voice if somebody speaks."""
    events = []
    for line in (STORE / 'list.txt').read_text().splitlines():
        words = line.split()
        events.append((float(words[0]), words[1], int(words[2]) if words[1] == 'Voice' else 0))
    return events


def hear_shot(track, name, film, events):
    now, at = SHOTS[name][0], film
    for seconds, speed in SHOTS[name][1]:
        for when, what, number in events:
            if not now <= when < now + seconds * speed or what == 'LetGo':
                continue
            spot = at + (when - now) / speed
            if what == 'Voice':
                track.say(number, spot)
            elif what in ('BigNuke', 'MiniNuke'):
                track.put('Boom', spot, 1.6, .5), track.put('Boom', spot + .06, 1.2, .8)
            else:
                track.put(what, spot, .75, speed)
        now, at = now + seconds * speed, at + seconds
    if name in ('coaster', 'glide', 'away', 'plunger'):         # a ball that rolls
        for k in range(int(sum(s for s, _ in SHOTS[name][1]) / .16)):
            track.put('Wire' if name == 'coaster' else 'Roll1', film + k * .16, .5)


def hear_live(track, name, film):
    """A part of the live take: what the game itself played, at the times it wrote down."""
    begin, seconds = LIVE[name]
    began = json.loads((GAME / 'hands.ready.json').read_text())['startQpcSeconds'] + begin
    for line in (GAME / 'hands.heard.txt').read_text().splitlines():
        when, kind, number = line.split()
        spot = film + float(when) - began
        if not film <= spot < film + seconds:
            continue
        if kind == 'voice':
            track.say(int(number), spot)
        else:
            track.put(SOUND_NAMES[int(number)], spot, .5 if SOUND_NAMES[int(number)].startswith('Roll') else .75)


def heard(order, file):
    """Every sound of the machine in its place in the film."""
    seconds = sum(map(length, order)) / FPS
    track, events, film = Track(seconds), recorded(), 0.
    track.put('Coin', .45, .7), track.put('Start', 1.25, .8)
    for name in order:
        hear_live(track, name, film) if name in LIVE else hear_shot(track, name, film, events)
        film += length(name) / FPS
    track.put('Record', film - 3.4, .8)
    track.write(file, film)


def film(file, store, order, words, glow):
    """``words``: the note on every shot, by its name, and '' for all the others."""
    sound = store / 'film.wav'
    heard(order, sound)
    notes = {name: caption((1920, 1080), [(text, 'plain', 25, 1040)], 34) for name, text in words.items()}
    end = caption((1920, 1080), [('by Filthy Casuals', 'show', 74, 872)], None)
    out = video(file, 18, ('-i', str(sound), '-c:a', 'aac', '-b:a', '192k', '-shortest'))
    total, done = sum(map(length, order)), 0
    for name in order:
        clip = cv2.VideoCapture(str(store / ('hands.mp4' if name in LIVE else f'{name}.mp4')))
        if name in LIVE:
            clip.set(cv2.CAP_PROP_POS_FRAMES, round(LIVE[name][0] * FPS))
        for k in range(length(name)):
            good, picture = clip.read()
            if not good:
                raise SystemExit(f'{name} ends too soon')
            if glow:
                picture = glowing(picture)
            picture = laid(picture, notes.get(name, notes['']), .85)
            if name == 'ending':
                picture = laid(picture, end, min(1., max(0., (k - 20) / 18)))
            left = total - done
            picture = (picture * min(1., (done + 1) / 6, left / 14)).astype('u1')
            out.stdin.write(picture.tobytes())
            done += 1
    out.stdin.close()
    if out.wait():
        raise SystemExit('The film was not written')
    print(file, f'{total / FPS:.1f} s')


if __name__ == '__main__':
    what, *file = sys.argv[1:]
    if what == 'shots':
        shots()
    elif what == 'film':
        film(file[0], STORE, ORDER, {'': NOTE}, True)
    else:
        film(file[0], GAME, GAME_ORDER, {'': GAME_NOTE, **{name: HANDS_NOTE for name in LIVE}}, False)
