"""The cameras of the film. Run it in Blender:

blender -b --factory-startup -P reel/film.py -- stills [shot...]      three small pictures of each shot, in art/reel/stills
blender -b --factory-startup -P reel/film.py -- pair [shot...]        two full pictures after one another, to judge grain and time
blender -b --factory-startup -P reel/film.py -- film [shot...]        every picture of those shots, in art/reel/frames; goes on where it stopped
blender -b --factory-startup -P reel/film.py -- paths                 only where the camera is, in art/reel/paths.json, for the film made in New Vegas

One game, played by the machine, moves everything: play.cpp has recorded the moments named here.
"""
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as S
from scene import FPS, STORE, on_field

SAMPLES = 40                              # rays for a point of the finished picture, before the cleaning
GAME = 1                                  # the seed of the game that is filmed


@dataclass
class View:
    eye: Vector
    aim: Vector
    lens: float = 35.
    sharp: Vector = None                  # what is in focus; else what it looks at
    stop: float = 5.6
    up: Vector = Vector((0, 0, 1))


def ease(u, low=0., high=1.):
    u = min(1., max(0., (u - low) / (high - low)))
    return u * u * (3 - 2 * u)


def between(a, b, share):
    return Vector(a).lerp(Vector(b), share)


def along(points, share):
    """A smooth way through some points."""
    points = [Vector(p) for p in points]
    spot = min(share, .99999) * (len(points) - 1)
    k, t = int(spot), spot % 1
    a, b, c, d = points[max(k - 1, 0)], points[k], points[k + 1], points[min(k + 2, len(points) - 1)]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


FRONT, LOW, HIGH, _ = S.SCENE['head']
GLASS_LOW, GLASS_HIGH = LOW + .195, HIGH - .030


def on_backglass(x, y):
    """A place on the backglass, 0 to 1 from its left upper corner."""
    return Vector((-.379 + .758 * x, FRONT, GLASS_HIGH - y * (GLASS_HIGH - GLASS_LOW)))


# ------------------------------------------------------------------ the shots


def zero(u, s, played):
    at = on_backglass(.648, .20)
    return View(between(at + Vector((-.17, -.24, -.035)), at + Vector((.035, -.30, .01)), ease(u)), between(at + Vector((-.05, 0, 0)), at, ease(u)), 50, at, 2.0)


def plunger(u, s, played):
    ball = s.balls[0][1] if s.balls[0][0] else Vector((S.SCENE['shooter'], .115, .0135))
    chase = max(0., ball.y - .115)
    x = S.SCENE['shooter']
    eye = on_field(x - .006, .012 + min(.40, chase * .55), .040)
    return View(eye, on_field(x, max(.16, min(ball.y, 1.15)), .012), 20, on_field(*ball), 9.)


def bumpers(u, s, played):
    return View(between(on_field(.560, 1.265, .062), on_field(.525, 1.285, .070), ease(u)), on_field(.300, 1.190, .026), 26, on_field(.36, 1.20, .03), 11.)


def flipper(u, s, played):
    """Along the flipper from beyond its end: the ball rolls down to it, and goes."""
    ball = s.balls[0][1]
    aim = between((.258, .250, .014), (.262, min(ball.y, .75), .014), ease(u, .42, .95))
    return View(between(on_field(.372, .150, .030), on_field(.345, .135, .046), ease(u)), on_field(*aim), 27, on_field(*ball), 11.)


def coaster(u, s, played):
    """Right behind the ball. Up is where the seat of a rider would press: out of the loop's middle, or the sky."""
    def ball(seconds):
        state = played.at(seconds)
        return next(at for seen, at in state.balls if seen)
    def smooth(seconds):
        return sum((ball(seconds + d * .012) for d in range(-3, 4)), Vector()) / 7
    now, step = float(s.now), .03
    a, b, c = smooth(now - step), smooth(now), smooth(now + step)
    press = (a + c - 2 * b) / step ** 2 + Vector((0, 0, 9.81))
    up = press.normalized()
    ahead = (c - a).normalized()
    up = (up - ahead * up.dot(ahead)).normalized()
    eye = smooth(now - .055) - ahead * .055 + up * .034
    turn = S.FIELD.to_3x3()
    return View(on_field(*eye), on_field(*(b + ahead * .06 + up * .006)), 20, on_field(*b), 5.6, turn @ up)


def strip(u, s, played):
    return View(between(on_field(.545, 1.375, .050), on_field(.250, 1.375, .056), u), between(on_field(.42, 1.485, .080), on_field(.31, 1.485, .110), u), 22, on_field(.36, 1.46, .08), 13.)


def dinky(u, s, played):
    return View(between(on_field(.190, .735, .118), on_field(.150, .765, .128), ease(u)), on_field(.1165, .890, .122), 34, on_field(.1165, .868, .125), 18.)


def vault(u, s, played):
    """From the gear door back out through the glass, until the whole machine stands in its room."""
    way = [on_field(.3575, .885, .060), on_field(.355, .86, .066), on_field(.36, .66, .13), on_field(.42, .22, .50), Vector((.62, -1.15, 1.72)), Vector((1.15, -2.55, 1.62))]
    share = ease(u, .22, 1.) if u > .22 else 0
    aims = [on_field(.3575, 1.004, .062), on_field(.3575, 1.004, .060), on_field(.3575, .98, .05), Vector((0, .75, 1.0)), Vector((0, .62, 1.05))]
    return View(along(way, share), along(aims, share), 24 + 6 * ease(u, .6, 1), None, 8.)


def fight(u, s, played):
    return View(between(on_field(.395, .285, .088), on_field(.420, .275, .096), ease(u)), between(on_field(.525, .50, .062), on_field(.515, .52, .058), ease(u)), 28, on_field(.53, .43, .07), 14.)


def glide(u, s, played):
    e = ease(u) * .35 + u * .65
    return View(along([on_field(.30, -.06, .21), on_field(.34, .30, .23), on_field(.40, .72, .27), on_field(.36, 1.02, .40)], e), along([on_field(.35, .30, .0), on_field(.36, .66, .0), on_field(.35, 1.08, .02), on_field(.345, 1.46, .09)], e), 24, None, 8.)


def score(u, s, played):
    at = Vector((0, FRONT, LOW + .10))
    return View(between(Vector((-.24, 1.02, 1.62)), Vector((-.10, .86, 1.60)), ease(u)), between(at + Vector((-.02, 0, .0)), at + Vector((0, 0, .06)), ease(u)), 32, at, 5.6)


def away(u, s, played):
    """From the ball at the flipper up and back, until the whole table shows."""
    e = ease(u, .10, 1.)
    return View(along([on_field(.30, .10, .085), on_field(.32, .02, .16), Vector((.02, -.35, 1.45)), Vector((.0, -.80, 1.92))], e), along([on_field(.36, .27, .01), on_field(.36, .40, .01), Vector((0, .62, .92)), Vector((0, .80, .98))], e), 26, None, 5.6)


def around(u, s, played):
    """Around the cabinet, while the last stand ends as it must."""
    e = ease(u) * .5 + u * .5
    return View(along([(1.55, 1.15, 1.55), (1.75, .10, 1.50), (1.25, -1.35, 1.50), (.10, -1.95, 1.62), (-.36, -1.85, 1.75)], e), along([(0, .85, 1.02), (0, .75, 1.05), (0, .70, 1.10), (0, .75, 1.18), (0, .80, 1.22)], e), 24, None, 8.)


def ending(u, s, played):
    middle = on_backglass(.5, .5)
    return View(between(middle + Vector((-.06, -1.02, -.10)), middle + Vector((0, -.80, .02)), ease(u)), middle, 35, None, 5.6)


def lights_up(u):
    """The lamps catch one after the other, as old ones do."""
    if u < .16:
        return 0.
    flicker = 1. if u > .42 else float(int(u * 60) % 3 != 0) * (.35 + u)
    return flicker


@dataclass
class Shot:
    camera: object
    begin: float                          # the second of the recorded game
    pace: tuple                           # pieces of (seconds of film, speed of the game)
    lights: object = staticmethod(lambda u: 1.)
    release: tuple = None                 # when the plunger is let go in the game, and how far it was drawn

    @property
    def count(self):
        return round(sum(seconds for seconds, _ in self.pace) * FPS)

    def moment(self, picture):
        now, left = self.begin, picture / FPS
        for seconds, speed in self.pace:
            now += min(left, seconds) * speed
            left -= min(left, seconds)
        return now


SHOTS = {
    'zero': Shot(zero, 111.2, ((3.1, .7),), lights_up),
    'plunger': Shot(plunger, .70, ((1.3, .74), (1.5, .42)), release=(1.637, .71)),
    'bumpers': Shot(bumpers, 3.80, ((2.6, .48),)),
    'flipper': Shot(flipper, 35.93, ((2.6, .19),)),
    'coaster': Shot(coaster, 37.45, ((1.0, 1.), (2.4, .38))),
    'strip': Shot(strip, 152.9, ((2.2, 1.),)),
    'dinky': Shot(dinky, 65.25, ((2.2, .9),)),
    'fight': Shot(fight, 142.45, ((2.6, 1.1),)),
    'vault': Shot(vault, 131.35, ((1.4, .6), (3.6, .85))),
    'glide': Shot(glide, 157.1, ((4.2, 1.),)),
    'score': Shot(score, 286.80, ((2.2, 1.25),)),
    'away': Shot(away, 288.35, ((.8, .35), (3.0, .85))),
    'around': Shot(around, 310.2, ((4.4, .87),)),
    'ending': Shot(ending, 111.3, ((3.4, .7),)),
}


def played_for(name):
    """The part of the game that a shot shows, recorded for it."""
    shot, file = SHOTS[name], STORE / f'{name}.bin'
    ends = shot.moment(shot.count) + .3
    subprocess.run([str(S.HERE / 'build/play.exe'), 'film', str(GAME), str(shot.begin - .4), str(ends), str(file)], check=True, stdout=subprocess.DEVNULL)
    played = S.Played(file)
    file.unlink()
    return played


def drawn(shot, now):
    """How far the plunger is out."""
    if not shot.release:
        return 0.
    at, pull = shot.release
    if now < at:
        return pull * ease((now - at + .75) / .6)
    return pull * max(0., 1 - (now - at) / .035)


def look(camera, view, frame):
    way = view.aim - view.eye
    back = -way.normalized()
    side = view.up.cross(back).normalized()
    matrix = Matrix((side, back.cross(side), back)).transposed().to_4x4()
    matrix.translation = view.eye
    camera.matrix_world = matrix
    lens = camera.data
    lens.lens = view.lens
    lens.dof.focus_distance = max(.02, ((view.sharp or view.aim) - view.eye).length)
    lens.dof.aperture_fstop = view.stop
    for path in ('location', 'rotation_quaternion'):
        camera.keyframe_insert(path, frame=frame)
    for path in ('lens', 'dof.focus_distance', 'dof.aperture_fstop'):
        lens.keyframe_insert(path, frame=frame)


def eyes():
    camera = S.thing('Camera', bpy.data.cameras.new('Camera'))
    camera.data.clip_start, camera.data.clip_end, camera.data.sensor_width = .004, 60, 36
    camera.data.dof.use_dof = True
    bpy.context.scene.camera = camera
    return camera


def shoot(name, machine, camera, wanted, folder, first):
    """Draws the wanted pictures of a shot. Everything is moved through all of them, so that things that sink or glow are right."""
    shot = SHOTS[name]
    played = machine.recordings[name]
    scene = bpy.context.scene
    field = S.FIELD.inverted()
    step = 1 / FPS

    def view(k):
        now = shot.moment(max(0, k))
        return now, shot.camera(min(1., max(0., k / (shot.count - 1))), played.at(now), played)
    states = []
    for k in range(-1, shot.count + 1):
        now, seen = view(k)
        state = played.at(now)
        states.append((k, now, state, seen))
    began = time.time()
    for spot, (k, now, state, seen) in enumerate(states):
        frame = first + k
        before = states[max(0, spot - 1)][1]
        machine.show(state, frame, max(now - before, 0), drawn(shot, now), field @ seen.eye, shot.lights(k / shot.count) if k >= 0 else shot.lights(0))
        look(camera, seen, frame)
        if k not in wanted:
            continue
        file = folder / f'{name}-{k:04d}.png'
        if file.exists():
            continue
        # What moves, set one picture ahead for the blur, then everything that has no blur put back to this moment.
        _, later, after, there = states[spot + 1]
        sunk = list(machine.sunk)
        machine.show(after, frame + 1, max(later - now, 0), drawn(shot, later), field @ there.eye, 1.)
        machine.sunk = sunk
        look(camera, there, frame + 1)
        machine.show(state, frame, 0, drawn(shot, now), field @ seen.eye, shot.lights(max(0, k) / shot.count))
        look(camera, seen, frame)
        scene.frame_set(frame)
        scene.render.filepath = str(file)
        started = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'{name} {k + 1}/{shot.count}  {time.time() - started:.1f} s, {time.time() - began:.0f} s in all', flush=True)


def write_paths(names):
    """For every picture: the second of the game, how far the plunger is drawn, and the camera in metres from the foot of the cabinet."""
    found = {}
    for name in names:
        shot, played = SHOTS[name], played_for(name)
        rows = found[name] = []
        for k in range(shot.count):
            now = shot.moment(k)
            view = shot.camera(k / (shot.count - 1), played.at(now), played)
            rows.append({'now': now, 'pull': drawn(shot, now), 'eye': list(view.eye), 'aim': list(view.aim), 'up': list(view.up), 'lens': view.lens})
    (STORE / 'paths.json').write_text(json.dumps(found))


def main():
    how, *names = sys.argv[sys.argv.index('--') + 1:]
    names = names or list(SHOTS)
    if how == 'paths':
        return write_paths(names)
    small = how == 'stills'
    folder = STORE / {'stills': 'stills', 'pair': 'pairs', 'film': 'frames'}[how]
    folder.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)        # Blender starts with a cube, a lamp and a camera of its own
    S.prepare(48 if small else SAMPLES, (960, 540) if small else (1920, 1080))
    recordings = {name: played_for(name) for name in names}
    first = SHOTS[names[0]]
    machine = S.Machine(recordings[names[0]], [first.moment(k) for k in range(0, first.count, 3)])
    machine.recordings = recordings
    S.saloon()
    S.light_everything()
    S.world()
    S.glass((-.05, .915), (1.56, 1.32))
    camera = eyes()
    for number, name in enumerate(names):
        shot = SHOTS[name]
        for holder, soft, _ in machine.people.values():
            for item in (*[i[0] for i in soft], holder):
                bpy.data.objects.remove(item)
        machine.dress(recordings[name], [shot.moment(k) for k in range(0, shot.count, 2)])
        machine.sunk = [0. if there else 1. for there in recordings[name].at(shot.begin).there[:3]]
        wanted = {int(shot.count * u) for u in (.06, .5, .94)} if small else {shot.count // 2, shot.count // 2 + 1} if how == 'pair' else set(range(shot.count))
        shoot(name, machine, camera, wanted, folder, 1000 * number + 10)


if __name__ == '__main__':
    main()
