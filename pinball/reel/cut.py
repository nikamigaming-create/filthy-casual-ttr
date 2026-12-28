"""Cuts the film: a little glow around bright lamps, the captions, and the sounds the machine made at those moments.

python reel/cut.py shots              turns finished pictures into one file a shot and deletes the pictures
python reel/cut.py film <file>        joins the shots, with sound and captions
"""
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
import pictures

STORE, FPS, RATE = HERE / 'art/reel', 24, 44100
ORDER = ['zero', 'plunger', 'bumpers', 'flipper', 'coaster', 'dinky', 'fight', 'strip', 'glide', 'score', 'vault', 'away', 'around', 'ending']
NOTE = 'Rendered in Blender from the models of the mod. Not footage of the game.'


def plan():
    """The shots of film.py, without Blender: when each begins, its paces and its length."""
    text = (Path(__file__).with_name('film.py')).read_text(encoding='utf-8')
    found = {}
    for name, begin, paces in re.findall(r"^    '(\w+)': Shot\(\w+, ([\d.]+), \((\(.*?\),?)\)[,)]", text, re.M):
        found[name] = (float(begin), [tuple(float(v) for v in p.split(',')) for p in re.findall(r'\(([\d., ]+)\)', paces)])
    return found


SHOTS = plan()


def length(name):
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
        draw.text((size[0] / 2 if low is None else low, y), text, font=ImageFont.truetype(pictures.FONTS[face], high), fill=(255, 244, 222, 255), anchor='mm' if low is None else 'lm', stroke_width=max(1, high // 16), stroke_fill=(10, 6, 14, 210))
    return np.asarray(image, 'f4')


def laid(picture, words, share):
    alpha = words[:, :, 3:] / 255 * share
    return (picture * (1 - alpha) + words[:, :, 2::-1] * alpha).astype('u1')


def heard():
    """Every sound of the machine in its place in the film."""
    events = []
    for line in (STORE / 'list1.txt').read_text().splitlines():
        at, what = line.split()[:2]
        events.append((float(at), what))
    voices = {}
    def sound(name):
        if name not in voices:
            with wave.open(str(HERE / f'build/mod/sound/fx/FilthyCasual/Pinball/{name}.wav')) as file:
                raw = np.frombuffer(file.readframes(file.getnframes()), 'i2').astype('f4') / 32768
                voices[name] = np.interp(np.arange(0, len(raw), file.getframerate() / RATE), np.arange(len(raw)), raw)
        return voices[name]
    whole = np.zeros(int(RATE * (sum(map(length, ORDER)) / FPS + 4)), 'f4')

    def put(name, at, loud=1., slow=1.):
        wave_ = sound(name)
        if slow < 1:                                            # slowed pictures sound lower and longer
            wave_ = np.interp(np.arange(0, len(wave_) - 1, max(.45, slow)), np.arange(len(wave_)), wave_)
        start = int(at * RATE)
        wave_ = wave_[:max(0, len(whole) - start)]
        whole[start:start + len(wave_)] += loud * wave_
    film = 0.
    for name in ORDER:
        now, at = SHOTS[name][0], film
        for seconds, speed in SHOTS[name][1]:
            for when, what in events:
                if not now <= when < now + seconds * speed:
                    continue
                spot = at + (when - now) / speed
                if what in ('LetGo', 'BigNuke', 'MiniNuke'):
                    if what != 'LetGo':
                        put('Boom', spot, 1.6, .5), put('Boom', spot + .06, 1.2, .8)
                    continue
                put(what, spot, .75, speed)
            now, at = now + seconds * speed, at + seconds
        if name in ('coaster', 'glide', 'away', 'plunger'):     # a ball that rolls
            for k in range(int(sum(s for s, _ in SHOTS[name][1]) / .16)):
                put('Wire' if name == 'coaster' else 'Roll1', film + k * .16, .5)
        film += length(name) / FPS
    put('Coin', .45, .7), put('Start', 1.25, .8)
    put('Record', film - 3.4, .8)
    whole = np.tanh(whole * .8)
    whole *= .89 / max(np.abs(whole).max(), 1e-6)
    with wave.open(str(STORE / 'film.wav'), 'wb') as file:
        file.setnchannels(1), file.setsampwidth(2), file.setframerate(RATE)
        file.writeframes((whole[:int(film * RATE)] * 32767).astype('i2').tobytes())


def film(file):
    heard()
    note = caption((1920, 1080), [(NOTE, 'plain', 25, 1040)], 34)
    end = caption((1920, 1080), [('by Filthy Casuals', 'show', 74, 975)], None)
    out = video(file, 16, ('-i', str(STORE / 'film.wav'), '-c:a', 'aac', '-b:a', '192k', '-shortest'))
    total, done = sum(map(length, ORDER)), 0
    for name in ORDER:
        clip = cv2.VideoCapture(str(STORE / f'{name}.mp4'))
        for k in range(length(name)):
            good, picture = clip.read()
            if not good:
                raise SystemExit(f'{name} ends too soon')
            picture = glowing(picture)
            picture = laid(picture, note, .85)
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
    shots() if sys.argv[1] == 'shots' else film(sys.argv[2])
