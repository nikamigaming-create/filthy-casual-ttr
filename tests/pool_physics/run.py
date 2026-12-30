"""Offline x86 pool checks. Run with python -B tests/pool_physics/run.py."""
import argparse
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRATCH = ROOT / 'work/release-audit/review-pool'
EXE = SCRATCH / 'pool-audit.exe'
DT = 1 / 120
FREE_DISTANCE, ENDPOINT, REST_TIME = 1.5, 3., .060  # table units, table units, seconds
ANGLE, TRANSFER = 1., .02                        # degrees, fraction of requested speed
SCALE = 2.54 / 1000                              # metres per normalized table unit


class Result(NamedTuple):
    seconds: float
    moving: float
    x: float
    y: float
    tx: float
    ty: float
    banks: float
    white_pocket: float
    target_pocket: float
    first_time: float
    departure: float  # 999 if no object-ball contact before a bank or scratch


def probe(action, cases):
    lines = [' '.join([action] + [str(-1 if x is None else x) for x in case]) for case in cases]
    output = subprocess.run([str(EXE)], input='\n'.join(lines) + '\n', text=True,
                            stdout=subprocess.PIPE, check=True, timeout=120).stdout
    rows = [list(map(float, line.split())) for line in output.splitlines()]
    if len(rows) != len(lines) or any(not math.isfinite(v) for row in rows for v in row):
        raise RuntimeError('Incomplete or nonfinite probe output')
    return [Result(*row) for row in rows] if action in ('play', 'first', 'world') else rows


def free_roll(speed, scale=SCALE):
    # PoolVR centre strike, initially sliding with zero spin. A solid sphere
    # starts rolling after losing 2/7 of its initial translational velocity.
    slide, roll = .21 * 9.81 / scale, .016 * 9.81 / scale
    v = speed * 5 / 7
    return ((speed**2 - v**2) / (2*slide) + v**2 / (2*roll),
            (speed-v) / slide + v / roll)


def check_reference(path, saloon=False):
    pinned = json.loads((HERE / ('saloon.json' if saloon else 'target.json')).read_text())
    scale = 1/315 if saloon else SCALE
    ref = json.loads(path.read_text()) if path else pinned
    if ref['revision'] != pinned['revision'] or ref['inputs'] != pinned['inputs']:
        raise ValueError('PoolVR revision or input vectors differ from the benchmark')
    if ref.get('metresPerUnit', SCALE) != scale:
        raise ValueError('Mismatched benchmark table dimensions')
    shots = ref['inputs']
    if len(ref['runs']) != len(shots) or len(shots) != 10:
        raise ValueError('Expected ten complete reference shots')
    runs = probe('world', [s[1:]+[1.] for s in shots]) if saloon else probe('play', [s[1:] for s in shots])
    for (name, x, y, speed, _, tx, _), target, run in zip(shots, ref['runs'], runs):
        if target['name'] != name:
            raise ValueError('Incorrect reference shot order')
        events = target['events']
        if not events:
            distance, seconds = free_roll(speed, scale)
            if math.dist(target['final'][0], (x+distance, y)) > .001 or abs(target['seconds']-seconds) > .0001:
                raise ValueError(f'Free roll calibration failed for {name}')
        final = [(run.x, run.y)] if tx is None else [(run.x, run.y), (run.tx, run.ty)]
        if len(target['final']) != len(final):
            raise ValueError(f'Incorrect reference ball count for {name}')
        delta = max(math.dist(a, b) for a, b in zip(final, target['final']))
        time_error = abs(run.seconds - target['seconds'])
        first_error = abs(run.first_time - (events[0][0] if events else -1))
        turn = abs(run.departure - target.get('depart', 999))
        banks = sum(event == 'SegmentCollisionEvent' for _, event in events)
        passed = (not run.moving and run.white_pocket == run.target_pocket == -1
                  and delta <= (ENDPOINT if events else FREE_DISTANCE) and time_error <= REST_TIME
                  and first_error <= DT+.00001 and turn <= ANGLE and run.banks == banks)
        yield passed, (f'{name} max end error {delta:.3f}u, rest error {time_error:.4f}s, '
                       f'first event error {first_error:.4f}s, angle error {turn:.2f} deg, '
                       f'banks {run.banks:g}/{banks}')


def check_world():
    # Same physical cue speed must give equal energy, metres and elapsed
    # seconds before a rail, including at different table root scales.
    cases = list(itertools.product((.10, .25, .40, .50, .625), (.75, 1., 1.25)))
    inputs = probe('transfer', cases)
    runs = probe('world', [(100, 175, speed, 0, None, None, scale)
                           for (tip, scale), (speed, _) in zip(cases, inputs)])
    for (tip, scale), shot in zip(cases, runs):
        distance, duration = free_roll(tip * 2 / (1 + .1406 / .54), 1.)
        metres = (shot.x - 100) * scale / 315
        yield (not shot.moving and shot.banks == 0 and shot.white_pocket < 0 and
               abs(metres - distance) < .0001 and abs(duration - shot.seconds) <= DT+.00001), (
                   f'tip={tip:g} m/s, scale={scale:g}, length={metres:.4f}/{distance:.4f} m, '
                   f'rest={shot.seconds:.4f}/{duration:.4f} s')


def check_cuts():
    # Slide the initial position across one full tick at maximum power.
    # The correct object-ball angle is determined solely by the impact offset.
    angles = [0] + [s*a for a in (15, 30, 45, 60, 75) for s in (1, -1)]
    for speed in (430, 750, 1600):
        starts = [200 + i/10 for i in range(134)] + [201.33]
        tests = [(x, a) for a in angles for x in starts]
        rows = probe('first', [(x, 175, speed, 0, 420, 175+24*math.sin(math.radians(a))) for x, a in tests])
        errors = [abs(r.departure-a) for (_, a), r in zip(tests, rows) if r.departure != 999]
        print(f'  {speed} u/s  {len(rows)-len(errors)}/{len(rows)} missed first contacts, '
              f'largest departure error {max(errors, default=math.nan):.3f} deg on hits')
        for (x, expected), r in zip(tests, rows):
            yield abs(r.departure-expected) <= ANGLE, (
                f'v={speed}, x={x:g}, cut={expected} deg, '
                + ('no first contact' if r.departure == 999 else f'departure={r.departure:.3f} deg'))
    # Guard against making all thin cuts "work" by inflating the ball radius.
    misses = [(x, 175, 1600, 0, 420, 175+s*24.1) for x in starts for s in (-1, 1)]
    for case, r in zip(misses, probe('first', misses)):
        yield r.departure == 999 and r.banks > 0, f'false contact at {case}'


def check_pockets():
    # Installed MatchPhysics.txt has a flat mouth from 474 through 534.
    # A ball at x=478 must enter, even when a tick overshoots the pocket circle.
    cases = list(itertools.product((475, 478, 504, 530, 533), (180, 750, 1600)))
    for (x, v), (pocket, ex, ey) in zip(cases, probe('pocket', cases)):
        yield pocket == 1, f'x={x}, speed={v}, expected side pocket 1, got {pocket:g} at ({ex:.2f},{ey:.2f})'


def check_transfer():
    cases = list(itertools.product((.10, .20, .35, .50, 1., 1.5, 2., 3., 4.), (.75, 1., 1.25)))
    rows = probe('transfer', cases)
    print('Speed source', 'poolcue::ballSpeed' if rows[0][1] else 'legacy plugin.cpp formula (mirrored)')
    for (tip, scale), (actual, _) in zip(cases, rows):
        # Physical game units differ from the normalized reference cloth.
        expected = min(1600., tip * 70 * 4.5 / scale * 2 / (1 + .1406 / .54))
        yield math.isclose(actual, expected, rel_tol=TRANSFER) and actual <= 1600., (
            f'tip={tip:g} m/s, scale={scale:g}, actual={actual:.2f}, expected={expected:.2f} u/s')


def check_controls():
    fast, slow, held, shallow = probe('squeeze', [(.77, 10, 0), (.77, 100, 0), (.77, 10, 63), (.18, 10, 0)])
    yield all(row[1] == 0 for row in (fast, slow, held, shallow)), 'duplicate release fired'
    yield fast[0] > slow[0] > shallow[0] == 0, 'trigger rise time or dead zone'
    yield abs(fast[0]-held[0]) < 1e-5 and abs(held[0]-2.61744) < .001, 'hold changed .77 squeeze pace'
    yield 0 < slow[2] < fast[2] < 1600, f'trigger saturation, slow={slow[2]:.2f}, fast={fast[2]:.2f}'
    radius = (2.66666675+.51)/70
    sides = [0, radius-.001, -radius+.001, radius+.001, -radius-.001]
    cases = list(itertools.product((.15, .50, 1.2, 2.4, 3.6), (30, 72, 90, 120), sides))
    for case, (count, measured) in zip(cases, probe('stroke', cases)):
        speed, hz, side = case
        want = int(abs(side) < radius)
        yield count == want and math.isclose(measured, speed*want, rel_tol=.01), (
            f'{speed:g} m/s at {hz} Hz, offset={side:.5f} m, hits={count:g}, pace={measured:.4f}')


def check_measured_strokes():
    # Replays of 1.3.1 native saloon samples. The first pair uses the same
    # 330 ms controller command with different rendering and capture cadence.
    traces=json.loads(Path(__file__).with_name('strokes.json').read_text())['traces']
    good={'stick_330_pause','stick_330_video','trigger_310','free_340'}
    bad={'side_sweep','near_correction','resting_bridge'}
    if set(traces) != good|bad:raise ValueError('Review the replay set')
    rows=[]
    for frames in traces.values():
        if len(frames)<2 or any(len(f)!=7 for f in frames):raise ValueError('Short trace')
        rows.append([len(frames),*itertools.chain.from_iterable(frames)])
    speeds={}
    for name,(hits,v) in zip(traces,probe('trace',rows)):
        speeds[name]=v
        want=int(name in good)
        yield hits==want and (.85<v<1.8 if want else v==0),f'{name} {hits:g} hits, {v:.3f} m/s'
    a,b=speeds['stick_330_pause'],speeds['stick_330_video']
    yield abs(a-b)<=.12*max(a,b),f'Identical swing duration measured {a:.3f} vs {b:.3f} m/s'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--headers', type=Path, default=ROOT/'pool-vr', help='alternate pool-vr header directory')
    parser.add_argument('--reference', type=Path, help='fresh JSON from tests/pool_reference.py')
    parser.add_argument('--saloon', type=Path, help='fresh JSON from tests/pool_reference.py --saloon')
    parser.add_argument('--skip-jaws', action='store_true', help='omit installed flat-opening contract')
    parser.add_argument('--verbose', action='store_true', help='show all reference errors and failed cases')
    args = parser.parse_args()
    checks = [('PoolVR shots', check_reference(args.reference)), ('Saloon shots', check_reference(args.saloon, True)),
              ('World scale', check_world()), ('Cut sweep', check_cuts()),
              ('Cue transfer', check_transfer()), ('Cue controls', check_controls()), ('Measured VR strokes', check_measured_strokes())]
    if not args.skip_jaws:
        checks.append(('Pocket mouths', check_pockets()))
    headers = args.headers.resolve(strict=True)
    for name in ('planner.hpp', 'cue.hpp', 'shot_input.hpp'):
        if not (headers/name).is_file():
            raise FileNotFoundError(headers/name)
    if SCRATCH.resolve() != SCRATCH:
        raise RuntimeError('Unexpected scratch path')
    SCRATCH.mkdir(exist_ok=True, parents=True)
    generated = (EXE, EXE.with_suffix('.obj'))
    if any(p.exists() for p in generated):
        raise RuntimeError('Probe output already exists, refusing to overwrite')
    total = failed = 0
    try:
        print('Headers', headers, flush=True)
        subprocess.run([str(HERE/'build.cmd')], cwd=SCRATCH, check=True, timeout=120,
                       env=dict(os.environ, POOL_AUDIT_HEADERS=str(headers)))
        for name, suite in checks:
            rows = list(suite)
            failures = [detail for passed, detail in rows if not passed]
            total += len(rows)
            failed += len(failures)
            print(f'{name}  {len(rows)-len(failures)}/{len(rows)} passed')
            if args.verbose and name in ('PoolVR shots', 'Saloon shots'):
                for passed, detail in rows:
                    print('  OK' if passed else '  FAIL', detail)
            else:
                for detail in failures if args.verbose else failures[:3]:
                    print('  FAIL', detail)
    finally:
        for path in generated:
            path.unlink(missing_ok=True)
    print(f'Offline x86 checks  {total-failed}/{total} passed, {failed} failed')
    if args.skip_jaws:
        print('Pocket mouths skipped')
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
