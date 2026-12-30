"""Looks at a machine without New Vegas: our models, with the game's own miniatures read from the installed game.

python preview.py <machine's folder> <picture> <view>...      views: player, above, left, strip, cabinet, bottom, ring, faces, gallery
"""
import sys
from math import cos, radians, sin
from pathlib import Path

import numpy as np
from PIL import Image

import kit
import models
import paint

VIEWS = {  # eye, what it looks at (metres, standing upright: x right, y away, z up), how wide in degrees
    'gallery': ((0, -.614, 1.56), (0, 4.12, 1.395), 57),
    'player': ((0, -.62, 1.70), (0, .68, .93), 62), 'above': ((0, .55, 2.75), (0, .7601, .88), 46), 'left': ((-.75, .25, 1.55), (-.05, .95, 1.0), 55),
    'strip': ((.10, .62, 1.42), (-.02, 1.45, 1.08), 52), 'cabinet': ((-1.75, -1.35, 1.55), (0, .75, 1.05), 50), 'bottom': ((0, -.12, 1.32), (0, .30, .82), 60),
    'islands': ((0, .42, 1.22), (0, 1.0, .95), 50), 'ring': ((0, -.62, 1.70), (0, .43, 1.05), 45), 'faces': ((-.42, -.05, 1.30), (0, .43, .98), 40)}
SIZE = (1200, 900)


def placed(part, junk, shown=(), turn=np.eye(3), at=np.zeros(3)):
    """Every visible shape of a part and all below it, in upright metres. ``junk``: the game's own models, for their places."""
    if part.hidden and part.name not in shown:
        return
    at = at + turn @ np.array(part.at, 'f8')
    turn = turn @ part.turn * part.size              # grown parts keep their turn: only its length changes
    if part.keeps and part.name.startswith("Miniature"):
        yield from miniature(junk[int(part.name[-2:])], turn, at)
    for s in part.shapes:
        yield s.v @ turn.T + at, s.n @ turn.T / np.linalg.norm(turn[0]), s.uv, s.c, s.t, s.look
    for p in part.parts:
        yield from placed(p, junk, shown, turn, at)


def miniature(m, turn, at):
    import game_models
    a = radians(m.turn)
    own = np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])
    for v, t, uv, tint, picture, bright in game_models.shapes(m.model):
        w = ((v * m.scale / kit.UNITS) @ own.T + m.place) @ turn.T + at
        n = np.zeros_like(w)
        face = np.cross(w[t[:, 1]] - w[t[:, 0]], w[t[:, 2]] - w[t[:, 0]])
        for k in range(3):
            np.add.at(n, t[:, k], face)
        yield w, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), uv, np.ones((len(v), 3)) if tint is None else tint[:, :3], t, (picture, bright)


def sheet(look, own):
    if isinstance(look, tuple):
        import game_models
        file = game_models.picture(look[0])
        return np.asarray(Image.open(file).convert('RGBA'), 'f4') / 255 if file else np.ones((1, 1, 4), 'f4') * .6
    return np.asarray(own[look.picture][0].convert('RGBA'), 'f4') / 255


def draw(view, things, sheets):
    eye, aim, wide = VIEWS[view]
    eye, aim = np.array(eye), np.array(aim)
    ahead = (aim - eye) / np.linalg.norm(aim - eye)
    right = np.cross(ahead, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, ahead)
    reach = SIZE[0] / 2 / np.tan(radians(wide / 2))
    colour, depth = np.full((SIZE[1] * SIZE[0], 3), .05, 'f4'), np.full(SIZE[0] * SIZE[1], 1e9, 'f4')
    dice = np.random.default_rng(1)
    for v, n, uv, c, t, look in things:
        q = np.stack([(v - eye) @ right, (v - eye) @ up, (v - eye) @ ahead], 1)
        far = np.maximum(q[:, 2:3], .02)
        p = q[:, :2] / far * reach
        tri = p[t]
        seen = (q[t][:, :, 2] > .03).all(1) & (np.abs(tri[:, :, 0]).min(1) < SIZE[0]) & (np.abs(tri[:, :, 1]).min(1) < SIZE[1])
        t, tri = t[seen], tri[seen]
        area = np.abs(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])) / 2
        count = np.ceil(np.minimum(area, SIZE[0] * SIZE[1] * 2) * 3.2 + .4).astype(int)
        for part in np.array_split(np.arange(len(t)), max(1, int(count.sum() // 3e6))):
            who = np.repeat(part, count[part])
            w = dice.random((len(who), 2), 'f4')
            over = w.sum(1) > 1
            w[over] = 1 - w[over]
            w = np.c_[1 - w.sum(1), w]
            z = 1 / (w / far[t[who], 0]).sum(1)
            w = w / far[t[who], 0] * z[:, None]
            place = np.einsum('ij,ijk->ik', w, q[t[who]])
            x, y = (place[:, 0] / place[:, 2] * reach + SIZE[0] / 2).astype(int), (SIZE[1] / 2 - place[:, 1] / place[:, 2] * reach).astype(int)
            ok = (x >= 0) & (x < SIZE[0]) & (y >= 0) & (y < SIZE[1])
            who, w, z, at = who[ok], w[ok], z[ok], (y * SIZE[0] + x)[ok]
            ok = z <= depth[at] + 1e-5
            who, w, z, at = who[ok], w[ok], z[ok], at[ok]
            picture = sheets[look]
            spot = np.einsum('ij,ijk->ik', w, uv[t[who]])
            pixel = picture[(spot[:, 1] % 1 * picture.shape[0]).astype(int) % picture.shape[0], (spot[:, 0] % 1 * picture.shape[1]).astype(int) % picture.shape[1]]
            tone = pixel[:, :3] * np.einsum('ij,ijk->ik', w, c[t[who]])
            way = np.einsum('ij,ijk->ik', w, n[t[who]])
            way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
            bright = look[1] if isinstance(look, tuple) else look.bright
            if not bright:
                light = .30 + .75 * np.clip(way @ np.array((-.35, -.45, .82)), 0, 1)
                glow = 0 if isinstance(look, tuple) else look.glow
                tone = tone * (light + glow)[:, None]
                if not isinstance(look, tuple) and look.chrome:
                    tone += (.30 * look.chrome * np.clip(way @ np.array((.2, -.5, .84)), 0, 1) ** 12)[:, None]
            ok = pixel[:, 3] > .35
            order = np.argsort(-z[ok])
            z, at, tone = z[ok][order], at[ok][order], tone[ok][order]
            depth[at] = z
            keep = z <= depth[at] + 1e-6
            colour[at[keep]] = tone[keep]
    return Image.fromarray((colour.reshape(SIZE[1], SIZE[0], 3).clip(0, 1) ** .8 * 255).astype('u1'))


def main():
    made = models.machine_in(sys.argv[1])
    own = {**paint.shared(), **made.pictures.everything()}
    shown = {f'Lamp{k:02d}' for k in range(0, len(made.layout.LAMPS), 2)}
    things = [t for part in made.parts() for t in placed(part, made.layout.MINIATURES, shown)]
    sheets = {t[5]: sheet(t[5], own) for t in things}
    for view in sys.argv[3:]:
        file = Path(sys.argv[2])
        draw(view, things, sheets).save(file.with_name(f'{file.stem}-{view}.png'))


if __name__ == '__main__':
    main()
