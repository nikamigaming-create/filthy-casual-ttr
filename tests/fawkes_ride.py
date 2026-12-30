"""Film the actual TTW Fawkes reference in the isolated simulator.

Run each view in a fresh FC Private Playtest using run-race-regression.ps1.
Only the photography fixture changes AI, inventory and teammate status.
"""
import json
import math
import subprocess
import sys
import time

FAWKES = 0x0602D9CF


def ride(q, mounted=True):
    report = q.state('bighorner-state.json')
    if (report.get('ref') != FAWKES or report.get('species') != 'supermutant'
            or report.get('active') != mounted or report.get('menu')
            or (mounted and (not report.get('controlled') or report.get('buck')))):
        raise RuntimeError(('Fawkes ride state', report))
    return report


def check(q):
    checks = {'MQ08FawkesRef.GetBaseObject': '0003D34E',
              'MQ08FawkesRef.GetDead': 0, 'MQ08FawkesRef.GetDisabled': 0,
              'MQ08FawkesRef.GetPlayerTeammate': 1, 'MQ08FawkesRef.IsInCombat': 0,
              'GetActiveMenuMode': 0}
    for query, expected in checks.items():
        q.check(query, expected)


def standing_height(q):
    """Compare the actual rendered head with the actor root on uneven ground."""
    inbox, path = q.session/'game-command.txt', q.session/'rig-state.json'
    old = path.stat().st_mtime_ns if path.exists() else None
    temp = inbox.with_suffix('.pending')
    with temp.open('x') as f:
        f.write('sc_rig_snapshot')
    try:
        temp.rename(inbox)
    finally:
        temp.unlink(missing_ok=True)
    limit = time.monotonic() + 3
    while time.monotonic() < limit:
        time.sleep(.04)
        if inbox.exists() or not path.exists() or path.stat().st_mtime_ns == old:
            continue
        nodes = q.state(path.name)
        if nodes:
            z = {node['name']: node['world'][11] for node in nodes}
            return z['Bip01 Head'] - z['Bip01']
    raise RuntimeError('Missing fresh on-foot pose')


def prepare(q, outside):
    q.neutral()
    q.check('GetFormFromMod "Fallout3.esm" "02D9CF"', f'{FAWKES:08X}')
    q.check('player.GetRace', '00000019')
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0', '00000000')
    q.go('player.AddItem 00020420 1 1', 'player.EquipItem 00020420 0 1',
         'set GameHour to 14.15' if outside else 'set GameHour to 9.9',
         'set timescale to 1', 'tdetect', 'tcai',
         'player.MoveTo 06027FB9 5934 -1707 12' if outside else 'player.MoveTo 06027FB9 6084 -1707 12')
    time.sleep(5.4)
    q.dismiss()
    q.go('player.SetAngle Z -90', 'MQ08FawkesRef.SetPlayerTeammate 1',
         'MQ08FawkesRef.SetRestrained 1', 'MQ08FawkesRef.MoveTo player -58 0 4')
    time.sleep(1.7)
    q.go('MQ08FawkesRef.UnequipItem 0607843F 1 1', 'MQ08FawkesRef.SetAngle Z 270')
    q.pose('head pose 0 1.14 0 0 6 0', delay=1)
    check(q)
    approach(q)
    return standing_height(q)


def approach(q):
    x, y, z = ride(q, False)['back']
    if not (abs(x) < .12 and 1.18 < y < 1.62 and -.98 < z < -.70):
        raise RuntimeError(('Unexpected approach in tracking space', x, y, z))
    return x, y, z


def mount(q, *, release_fixture=False):
    x, y, z = approach(q)
    yaw = math.degrees(math.atan2(-x, -z))
    distance = max(.01, math.hypot(x, z))
    hands, sim = q.core()['nativeGripTracking'], q.state()
    moves = []
    for i, side in enumerate('lr'):
        p = sim['hand'+side.upper()]['pos']
        reach = 1 - .35/distance
        aim = [x*reach + (.22 if i else -.22), y-.19, z*reach]
        target = [a+b-d for a, b, d in zip(p, aim, hands[i])]
        roll = 9 if i else -9
        moves.append('hand '+side+' to grip '+' '.join(map(str, target))+f' {yaw} 74 {roll} 1050')
    q.pose(*moves, delay=1.14)
    if release_fixture:
        # He must be free when both grips close for the ride to own the
        # temporary restraint. The vendor case checks the resulting lease.
        q.go('MQ08FawkesRef.SetRestrained 0')
    try:
        q.pose('grip l 1', 'grip r 1', delay=.36)
        ride(q)
    finally:
        q.xr('grip l 0', 'grip r 0')
    q.pose('head to 0 1.14 0 0 -35 0 1120',
           'hand l to grip -.237 .477 -.085 5 49 -32 810',
           'hand r to grip .237 .477 -.085 -5 49 32 810', delay=1.15)
    ride(q)


def camera(q, pose=None):
    flag = q.session/'external-eye.flag'
    if pose:
        flag.touch()
        q.pose('spectator pose '+pose, delay=.5)
    else:
        flag.unlink(missing_ok=True)
        q.pose('spectator off', delay=.5)


def verify_fit(q, info, outside, *, drumming=False):
    """Check the rendered joints during this take, including frames between samples."""
    meta = json.loads(info.read_text())
    frames = meta['frames']
    count = 540 if drumming else 600 if outside else 720
    if (meta['pid'] != q.pid or meta['source'] != 'private simulator final composited stereo'
            or meta['eye'] != 'right' or meta['transportVersion'] != 2 or meta['ffmpegExit']
            or len(frames) != count or any(f['projectionViews'] != 2 or f['readRetryExhausted'] for f in frames)
            or len({f['sourceFrame'] for f in frames}) < count * .99):
        raise RuntimeError('Incomplete final-eye feed')
    start, end = frames[0]['sourceQpc'], frames[-1]['sourceQpc']
    freq = frames[0]['qpcFrequency']
    poses = []
    # The plugin flushes every 30 poses. Ignore the in-progress tail after the take.
    for line in (q.session/'shoulder-seat.csv').read_text().splitlines():
        if not line:
            continue
        stamp = int(line.partition(',')[0])
        if stamp > end:
            break
        if stamp >= start:
            poses.append(tuple(map(float, line.split(','))))
    if (len(poses) < 480 or poses[0][0] - start > freq * (.2 if outside or drumming else 3.7)
            or end - poses[-1][0] > .2 * freq
            or any(not 0 < b[0] - a[0] < .2 * freq for a, b in zip(poses, poses[1:]))):
        raise RuntimeError(('Missing seat coverage', len(poses)))
    # Adult stock human lengths, in game units. An old world lock stretched one
    # toe from 13.135 to 31 during a sprint, despite a correctly placed ankle.
    lengths = (27.17, 24.70, 13.135) * 2 + (16.574,)
    for p in poses:
        if (len(p) != 16 or not all(map(math.isfinite, p)) or p[1] != FAWKES
                or p[2] not in (-1, 0, 1, 2) or not 0 <= p[6] < .05
                or any(abs(a-b) > .1 for a, b in zip(p[7:14], lengths))
                or (not drumming and p[2] > 0 and p[14:] != (1, 1))):
            raise RuntimeError(('Shoulder attachment, grip or limb length', p))
    run = [p for p in poses if p[2] == 2]
    if drumming:
        if (sum(p[2] == 1 and p[14:] == (0, 0) for p in poses) < (400 if outside else 270)
                or not any(p[2] == 0 for p in poses)
                or not any(p[14:] == (1, 1) for p in poses)):
            raise RuntimeError('Missing shoulder grips or hands-free walking')
    elif (len(run) < 120 or sum(p[2] == 1 for p in poses) < 120
            or not any(p[2] == 0 for p in poses)
            or max(p[3] for p in run) - min(p[3] for p in run) < 5
            or max(p[4] for p in run) - min(p[4] for p in poses) < 10):
        raise RuntimeError('Missing animated seat travel through walk and run')
    print('Fawkes', len(poses), 'poses, max seat error', max(p[6] for p in poses),
          'ankle to toe', min(min(p[9], p[12]) for p in poses),
          max(max(p[9], p[12]) for p in poses), flush=True)


def record(q, outside):
    check(q)
    ride(q, outside)
    samples = []

    def action():
        start = time.monotonic()

        def at(seconds, *cmds):
            while time.monotonic()-start < seconds:
                samples.append(ride(q))
                time.sleep(.055)
            if cmds:
                q.xr(*cmds)

        if outside:
            at(.3, 'spectator to -.91 .11 -1.91 -158 -6 0 3740',
               'head to -.02 1.14 -.06 7 -14 0 2860')
            at(1.2, 'stick l 0 .405')
            at(4.1, 'stick l 0 .445', 'spectator to -2.07 .29 -.47 -106 -9 0 4490',
               'head to 0 1.13 -.065 0 -12 0 2420')
            at(7.2, 'stick l 0 .655')
            at(8.65, 'spectator to -1.39 .70 1.75 -42 -18 0 3880')
            # Leave room for the independent camera to pass in front of
            # the rider without entering the rocks at the end of the Mall.
            at(12.6, 'stick l 0 .395', 'spectator to -2.03 .20 .12 -94 -6 0 3080',
               'head to .01 1.14 -.058 -8 -14 0 2540')
            at(15.75, 'stick l 0 0', 'spectator to -.95 .26 -1.38 -151 1 0 3600')
            at(17.8, 'head to 0 1.14 -.05 0 -11 0 1150')
            at(19.84)
        else:
            q.pose('head to 0 1.14 0 0 7 0 980', delay=1.05)
            mount(q)
            at(4.65, 'grip l 1', 'grip r 1', 'head to -.012 1.14 -.03 4 -56 0 1650')
            at(5.55, 'stick l 0 .425')
            at(6.5, 'head to .01 1.14 0 -3 -22 0 2250')
            at(8.85, 'stick l 0 .51', 'head to .025 1.14 0 -16 -24 0 2020')
            at(11, 'head to 0 1.14 -.01 0 -34 0 2060')
            at(12.5, 'stick l 0 .66')
            at(13.2, 'head to -.016 1.14 0 5 -41 0 1720')
            at(15.1, 'head to .01 1.14 0 -4 -22 0 2540')
            at(17.9, 'head to 0 1.14 0 0 -34 0 2270')
            at(20.15, 'stick l 0 .45', 'head to -.014 1.14 0 4 -40 0 1660')
            at(22, 'head to 0 1.14 0 0 -27 0 1770')
            at(22.65, 'stick l 0 0')
            at(23.84)
        moving = [s for s in samples if s['gait'] in (1, 2)]
        delta = math.dist(samples[0]['position'], samples[-1]['position'])
        if (len(moving) < 135 or any(s['held'] != [1, 1] for s in moving)
                or {s['gait'] for s in samples} != {0, 1, 2}
                or samples[-1]['speed'] or delta < 1800
                or (outside and min(s['position'][0] for s in samples) < 49950)):
            raise RuntimeError(('Incomplete ride', len(moving), delta))
        print('Controlled Fawkes ride', len(moving), samples[0]['position'],
              samples[-1]['position'], 'travel', round(delta), flush=True)

    try:
        if outside:
            q.pose('grip l 0', 'grip r 0', 'head pose 0 1.14 -.052 0 -12 0',
                   'hand l grip pose -.237 .477 -.085 5 49 -32',
                   'hand r grip pose .237 .477 -.085 -5 49 32')
            q.pose('grip l 1', 'grip r 1')
            camera(q, '-.88 .32 -1.29 -153 3 0')
        else:
            camera(q)
            q.pose('head pose 0 1.14 0 0 2 0',
                   'hand l grip pose -.252 .795 -.335 -2 30 -13',
                   'hand r grip pose .252 .795 -.335 2 30 13')
        q.film('fawkes-third' if outside else 'fawkes-vr', 20 if outside else 24, action, sound=True)
        check(q)
    finally:
        q.xr('stick l 0 0', 'stick r 0 0', 'grip l 0', 'grip r 0')
        camera(q)


def dismount(q, baseline=None):
    ride(q)
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0', f'{FAWKES:08X}')
    q.pose('btn b press 325', delay=1.25)
    q.check('player.AuxVarGetRef "_FC_CreatureRide" 0', '00000000')
    q.check('MQ08FawkesRef.GetRestrained', 1)
    check(q)
    state = q.state('bighorner-state.json')
    if state.get('active') is not False or q.core()['seatContext'] != 0:
        raise RuntimeError(('Still mounted after B', state))
    if baseline is not None:
        # Same tracked head as before mounting. A stale attached camera
        # overrides native standing height even after the ride lease clears.
        q.neutral()
        q.pose('head pose 0 1.14 0 0 6 0', delay=1)
        for _ in range(5):
            height = standing_height(q)
            if not math.isfinite(height) or not abs(height - baseline) < 3:
                raise RuntimeError(('Standing height changed after B', baseline, height))
            time.sleep(.5)
        print('On-foot head height before/after', round(baseline, 2), round(height, 2), flush=True)
    print('Dismounted, teammate alive and out of combat, ride lease cleared', flush=True)


def film_ride(q, outside, *, drumming=False):
    name = 'fawkes-third' if outside else 'fawkes-vr'
    if drumming:
        name = 'fawkes-bongos' if outside else 'fawkes-bongos-vr'
    clip = q.root/'work/race-showcase/shots'/(name+'.mp4')
    info = clip.with_suffix('.json')
    if clip.exists() or info.exists():
        raise RuntimeError('Review the current Fawkes take first')
    title = 'Third person - independent XR camera' if outside else 'First person - full VR simulator right eye'
    output = q.root/'outputs'/('FC-Fawkes-Third-Person.mp4' if outside else 'FC-Fawkes-VR.mp4')
    if drumming:
        title = 'Shoulder bongos - ' + title
        output = q.root/'outputs'/('FC-Fawkes-Bongos.mp4' if outside else 'FC-Fawkes-Bongos-VR.mp4')
    temp = q.session/(name+'.mp4')
    try:
        baseline = prepare(q, outside)
        if outside or drumming:
            mount(q)
        if drumming:
            import runpy
            bongos = runpy.run_path(str(q.root/'tests/fawkes_bongos.py'))
            bongos['record'](q, camera, ride, check, info, clip, outside)
        else:
            record(q, outside)
        verify_fit(q, info, outside, drumming=drumming)
        dismount(q, baseline)
        # Keep the original frame size and the synchronized game audio.
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(clip), '-map', '0:v:0', '-map', '0:a:0',
                        '-c', 'copy', '-movflags', '+faststart', '-metadata', f'title=Fawkes | {title} | TTWVR 1.3h4',
                        '-metadata', f'comment=FC Core Plus private simulator. {title}. Staged teammate ride on the National Mall.',
                        '-metadata:s:v:0', 'handler_name='+title, '-metadata:s:a:0', 'handler_name=Fallout New Vegas game audio',
                        str(temp)], check=True, timeout=20)
        output.parent.mkdir(exist_ok=True)
        temp.replace(output)
        print('Published', output, flush=True)
    finally:
        temp.unlink(missing_ok=True)
        info.unlink(missing_ok=True)
        clip.unlink(missing_ok=True)


def run(q, mode, *args):
    if (q.session.resolve() != q.root.resolve()/'work/private-playtest'
            or not {'--qa-only', '--races', '--combined-slot'}.issubset(sys.argv)
            or '--the-long-haul' in sys.argv):
        raise ValueError('Private simulator only')
    if mode in ('fawkes-vr', 'fawkes-third', 'fawkes-bongos', 'fawkes-bongos-vr'):
        film_ride(q, not mode.endswith('-vr'), drumming='bongos' in mode)
    elif mode in ('fawkes-bongos-controls', 'check-bongos'):
        import runpy
        if mode == 'fawkes-bongos-controls':
            baseline = prepare(q, True)
            mount(q)
        runpy.run_path(str(q.root/'tests/fawkes_bongos.py'))['check_controls'](q, ride, check)
        if mode == 'fawkes-bongos-controls':
            dismount(q, baseline)
    elif mode == 'vendor':
        import runpy
        runpy.run_path(str(q.root/'tests/fawkes_vendor.py'))['run'](q, ride, mount, *args)
    elif mode in ('mutant','buttercup'):
        import runpy
        runpy.run_path(str(q.root/f'tests/{mode}_ride.py'))['run'](q, *args)
    elif mode in ('stage-vr', 'stage-third'):
        prepare(q, mode == 'stage-third')
    elif mode == 'mount':
        check(q)
        mount(q)
    elif mode == 'dismount':
        dismount(q)
    elif mode == 'camera':
        camera(q, *args)
    elif mode in ('third', 'vr'):
        record(q, mode == 'third')
    else:
        raise ValueError(mode)
