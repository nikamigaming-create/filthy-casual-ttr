"""A short live performance. Only the spectator and tracked poses are scripted."""
import json
import math
import subprocess
import time

import numpy as np


# Eighth notes at 112.5 BPM. Lowercase taps use a slower, shorter stroke.
BARS = ('L.R.lrL.', 'L.rlR.lr', 'LrL.R.lr', 'L.rlR.Lr', 'LrlrL.R.', 'LrlrLrL.')
SCORE = ''.join(BARS)
RIDER_SCORE = 'L.l.L...R.r.R...' + ''.join(BARS[2:])


def hands(side, up, accent, ms):
    direction = -1 if side == 'l' else 1
    if up:
        x, y, z, yaw, pitch = (.123, .862, -.128, 53, 25) if accent else (.101, .782, -.115, 54, 17)
    else:
        x, y, z, yaw, pitch = .049, .579, -.075, 54, -2
    return f'hand {side} to grip {x*direction} {y} {z} {yaw*direction} {pitch} {-86*direction} {ms}'


def check_controls(q, ride, check):
    """Check a two-hand chord, still hands and a deliberate miss outside the films."""
    check(q)
    ride(q)
    health = {k:q.expr(k) for k in ('player.GetAV Health', 'MQ08FawkesRef.GetAV Health')}
    raised = [hands(h, True, True, 540) for h in 'lr']
    low = [hands(h, False, True, 145) for h in 'lr']

    def delivered():
        state = q.state()
        return state['handPulses'], [divmod(v, 256) for v in state['lastVibration']]

    try:
        q.pose('head to 0 1.14 -.023 0 -78 0 800', *raised, delay=.95)
        initial, _ = delivered()
        q.pose('stick l 0 .41', delay=2.1)
        if delivered()[0] != initial:
            raise RuntimeError('Walking alone triggered feedback')
        q.pose(*low, delay=2.4)
        expected = [n+1 for n in initial]
        received, signal = delivered()
        if received != expected or any(ms != 35 or level <= 0 for ms, level in signal):
            raise RuntimeError(('Double tap or held palm', initial, received, signal))
        q.pose(*raised, delay=.65)
        q.pose('hand l to grip -.28 .55 -.14 -53 2 86 150',
               'hand r to grip .28 .55 -.14 53 2 -86 150', delay=.42)
        q.pose(*raised, delay=.65)
        q.pose('stick l 0 .67', delay=3.25)
        if ride(q)['gait'] != 2:
            raise RuntimeError('Sprint was not reached')
        q.pose('stick l 0 0', delay=1.1)
        check(q)
        for query, value in health.items():
            q.check(query, value)
        if delivered()[0] != expected:
            raise RuntimeError('False pulses on a miss or during sprint')
        trace = [tuple(map(float, line.split(','))) for line in
                 (q.session/'bongo.csv').read_text().splitlines() if line]
        hits = [r for r in trace if r[8]]
        if (len(hits) != 2 or [r[3] for r in hits] != [0, 1] or any(r[9] != 1 for r in hits)
                or abs(hits[0][0]-hits[1][0]) > 400000):
            raise RuntimeError(('Expected one simultaneous hit per free hand', hits))
        sprint = [r for r in trace if r[2] == 2]
        if len(sprint) < 200 or not all(0 <= r[13] < 2 for r in trace):
            raise RuntimeError(('Hand alignment during gait change', len(sprint), max(r[13] for r in trace)))
        print('Both hands together', signal, 'no repeated notes, no hits on misses or sprint.',
              'Sprint samples', len(sprint), 'max free palm error', max(r[13] for r in trace), flush=True)
    finally:
        q.xr('stick l 0 0', 'grip l 0', 'grip r 0')


def gestures(outside):
    moves = [
        (.1, 'spectator to -.26 .30 -1.04 -165 1 0 3410'),
        (.35, 'stick l 0 .41'),
        (.69, 'grip l 0', 'grip r 0', 'head to 0 1.14 -.04 0 -33 0 910'),
        (.85, hands('l', True, True, 610), hands('r', True, True, 790)),
        (3.62, 'spectator to -1.02 .34 -.39 -110 -1 0 4090'),
        (5.1, 'head to .012 1.14 -.045 -9 -24 0 1980'),
        (7.85, 'spectator to -.64 .27 -.84 -144 2 0 3070'),
        (9.1, 'head to -.008 1.14 -.032 4 -30 0 1680'),
        (11.02, 'spectator to -.12 .26 -.90 -173 3 0 3150'),
        (14.32, 'spectator to -1.35 .35 -1.62 -140 -4 0 3400'),
        (14.94, 'head to 0 1.14 -.033 0 -10 0 1600',
         'hand l to grip -.237 .477 -.085 5 49 -32 610',
         'hand r to grip .237 .477 -.085 -5 49 32 610'),
        (15.79, 'grip l 1', 'grip r 1'),
        (16.52, 'stick l 0 0'),
        (17.86,)
    ]
    score = SCORE if outside else RIDER_SCORE
    if not outside:
        # Demonstrate each hand while the other still holds the collar.
        moves = [
            (.14, 'head to 0 1.14 -.015 0 -68 0 1420'),
            (.35, 'stick l 0 .41'),
            (.77, 'grip l 0'),
            (.94, hands('l', True, True, 690)),
            (3.32, 'hand l to grip -.237 .477 -.085 5 49 -32 402', 'grip r 0'),
            (3.42, hands('r', True, True, 472)),
            (3.83, 'grip l 1'),
            (5.38, 'grip l 0', 'head to -.014 1.14 -.024 3 -73 0 1500'),
            (5.49, hands('l', True, True, 538)),
            (9.32, 'head to .014 1.14 -.013 -2 -61 0 1620'),
            (12.27, 'head to 0 1.14 -.01 0 -67 0 950'),
            (16.61, 'head to .012 1.14 -.029 6 -6 0 1320'),
            *[m for m in moves if m[0] >= 14.94]
        ]
    for i, mark in enumerate(score):
        if mark == '.':
            continue
        side = mark.lower()
        duration = 122 if mark.isupper() else 179
        next_mark = next((v for v in score[i+1:] if v.lower() == side), 'l')
        beat = 1.96 + i * (8 / 30)
        moves.append((beat-duration/1000, hands(side, False, mark.isupper(), duration)))
        moves.append((beat+.057, hands(side, True, next_mark.isupper(), 186)))
    return sorted(moves)


def record(q, camera, ride, check, info, clip, outside):
    check(q)
    health = ('MQ08FawkesRef.GetAV Health', 'player.GetAV Health')
    initial = [q.expr(query) for query in health]
    origin = ride(q)['position']
    pulses = []

    def perform():
        start = time.monotonic()
        finish = {}
        for when, *lines in gestures(outside):
            # A late XR batch must finish its downstroke before a lift.
            # The simulator replaces an in-flight motion on that hand.
            motions = [line.split() for line in lines if line.startswith('hand ')]
            for motion in motions:
                when = max(when, finish.get(motion[1], 0))
            while True:
                remaining = when - (time.monotonic() - start)
                if remaining <= 0:
                    break
                state = q.state()
                # Count changes after releasing the grips and before re-gripping.
                if .99 < time.monotonic() - start < 15.4:
                    current = state['handPulses']
                    if not pulses or current != pulses[-1][0]:
                        pulses.append((current, state['lastVibration']))
                time.sleep(min(.012, remaining))
            if lines:
                q.xr(*lines)
                for motion in motions:
                    finish[motion[1]] = time.monotonic() - start + int(motion[-1]) / 1000

    try:
        q.pose('head pose 0 1.14 -.03 0 -12 0', 'grip l 1', 'grip r 1')
        camera(q, '-1.26 .34 -1.50 -140 -4 0' if outside else None)
        q.film(clip.stem, 18, perform, sound=True)
        end = ride(q)
        check(q)
        if (math.dist(origin, end['position']) < 1350 or end['position'][0] < 49950
                or end['speed'] or end['held'] != [1, 1]):
            raise RuntimeError(('Incomplete ride or lost grips', end))
        for query, before in zip(health, initial):
            q.check(query, before)
        verify(q, info, clip, pulses, outside)
        print('Travel', round(math.dist(origin, end['position'])), 'health unchanged', initial, flush=True)
    finally:
        q.xr('stick l 0 0', 'grip l 0', 'grip r 0')
        camera(q)


def verify(q, info, clip, pulses, outside):
    frames = json.loads(info.read_text())['frames']
    start, end = frames[0]['sourceQpc'], frames[-1]['sourceQpc']
    freq = frames[0]['qpcFrequency']
    hits, distances = [], []
    for line in (q.session/'bongo.csv').read_text().splitlines():
        if not line or not start <= int(line.partition(',')[0]) <= end:
            continue
        row = tuple(map(float, line.split(',')))
        distances.append(row[13])
        if row[8] > 0:
            hits.append(row)
    if len(distances) < 600 or not all(0 <= d < 2 for d in distances):
        raise RuntimeError(('Lost controller alignment', len(distances), max(distances, default=None)))
    print('Free palms', len(distances), 'max target distance', max(distances), flush=True)
    keys = ''.join('lr'[int(h[3])] for h in hits)
    expected = (SCORE if outside else RIDER_SCORE).replace('.', '').lower()
    if keys != expected:
        raise RuntimeError(('Missing or unexpected taps', keys, expected))
    if any(h[1] != 0x0602D9CF or h[2] != 1 or h[9] != 1 or not .18 <= h[8] <= 1
           or not 9.8 <= math.hypot(*h[10:13]) <= 10.9 for h in hits):
        raise RuntimeError(('Incorrect head contact', hits))
    if not outside:
        pairs = [line.split(',') for line in (q.session/'shoulder-seat.csv').read_text().splitlines()
                 if line and start <= int(line.partition(',')[0]) <= end]
        for i, hit in enumerate(hits):
            nearest = min(pairs, key=lambda p: abs(int(p[0])-hit[0]))
            wanted = (0, 1) if i < 3 else (1, 0) if i < 6 else (0, 0)
            if abs(int(nearest[0])-hit[0]) > freq * .025 or tuple(map(int, nearest[14:])) != wanted:
                raise RuntimeError(('Grip handoff', i, nearest))

    # Check what the simulator actually received on each XR subaction path.
    observed = []
    for (prev, _), (cur, packed) in zip(pulses, pulses[1:]):
        diff = [b-a for a, b in zip(prev, cur)]
        if diff not in ([1, 0], [0, 1]):
            raise RuntimeError(('Unexpected vibration', diff))
        hand = diff.index(1)
        observed.append((hand, *divmod(packed[hand], 256)))
    wanted = [(int(h[3]), 35, int(38+96*h[8]+.5)) for h in hits]
    if len(observed) != len(wanted) or any(a[:2] != b[:2] or abs(a[2]-b[2]) > 1
                                            for a, b in zip(observed, wanted)):
        raise RuntimeError(('Haptic mismatch', observed, wanted))
    print('Bongo hits', keys, 'XR pulses', len(observed), 'amplitudes',
          min(v[2] for v in observed), max(v[2] for v in observed), flush=True)
    verify_sound(clip, hits, start, freq)


def verify_sound(clip, hits, start, freq):
    # Look for the actual rising edge of the falling-pitch drum in the game
    # mix. Do not infer audible playback from the plugin's submit result.
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(clip),
                                   '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], timeout=15)
    wave = np.frombuffer(raw, '<f4')
    t = np.arange(2400) / 48000
    offsets, scores = [], []
    for hit in hits:
        center = round((hit[0] - start) * 48000 / freq)
        span = wave[center-1920-480:center+5760+len(t)]
        hz = 318 if hit[3] else 211
        best = (0, 0, 0)
        levels = np.cumsum(np.r_[0., span.astype(float)**2])
        width = len(t)+480
        rms = np.sqrt(np.maximum(levels[width:]-levels[:-width], 1e-12))
        for tuning in (.999, 1.012, .991, 1.004):
            u = t * (tuning*(.985+.028*hit[8]))
            phase = 2*np.pi*hz*(u+.0016*(1-np.exp(-87*u)))
            decay = u * (1.22 if hit[3] else 1.)
            signal = (.64*np.sin(phase)*np.exp(-17*decay)
                      + .31*np.sin(1.59*phase+.25)*np.exp(-29*decay)
                      + .19*np.sin(2.16*phase+.59)*np.exp(-36*decay)
                      + .14*np.sin(2.67*phase)*np.exp(-47*decay)
                      + .12*np.sin(3.5*phase)*np.exp(-79*decay))
            # Include 10 ms before impact and favor the attack over the
            # decaying tail, which can be a clean sinusoid in a busy mix.
            signal = np.r_[np.zeros(480), np.tanh(1.18*signal)].astype('f')
            score = np.correlate(span, signal) / (np.linalg.norm(signal) * rms)
            evidence = score * np.sqrt(rms)
            index = int(np.argmax(evidence))
            best = max(best, (float(evidence[index]), float(score[index]), (index-1920)/48))
        scores.append(best[1])
        offsets.append(best[2])
    print('Bongo audio match', round(min(scores), 3), 'contact to sound ms',
          np.round(np.percentile(offsets, (0, 50, 100)), 1).tolist(), flush=True)
    if min(scores) < .43 or min(offsets) < -30 or max(offsets) > 100:
        raise RuntimeError(('Review tap audio', list(zip(scores, offsets))))
