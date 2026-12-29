"""Bounded actions against the actual standalone Core ZIP in the private 1.3.1 simulator."""
import argparse
import contextlib
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

from installer_checks import METHODS, run, require
from installer_take import RAW, GAME, ROOT, read, run as record
sys.path.insert(0, str(ROOT / 'tools'))
import fc_player as core
from fc_fomod import simulate, file_map, resolve_files, ET, CONFIG

# Each selection starts with its own fresh copy of FC_Stocked. No reader,
# support logger, Tour or Roadside add-on. Keep each clip below 90 MB.
CASES = {
    'quick': [
        ('arm', 'navigate arm tabs tracked', 'right'),
        ('full', 'navigate full tabs'),
        ('arm-editor', 'navigate arm editor tracked'),
        ('full-editor', 'navigate full editor tracked'),
        ('gear', 'navigate full gear'),
        ('wheels', 'wheels'),
        ('fingers', 'field fingers'),
        ('day', 'core outdoors'),
        ('save', 'core controls'),
        ('layout', 'core armory set'),
        ('favorites', 'core favorites'),
        ('pocket', 'core motion holster 3 attempt', 'stereo'),
        ('gun', 'core wheel gun'),
        ('clear-gun', 'core wheel clear'),
        ('aid-1', 'core wheel aid center', 'stereo'),
        ('clear-1', 'core wheel clear'),
        ('aid-2', 'core wheel aid arc'),
        ('clear-2', 'core wheel clear'),
        ('aid-3', 'core wheel aid center'),
        ('clear-3', 'core wheel clear'),
        ('aid-4', 'core wheel aid look'),
        ('clear-4', 'core wheel clear'),
        ('aid-5', 'core wheel aid left'),
        ('clear-5', 'core wheel clear'),
        ('lost', 'core wheel soda guardlost'),
        ('missing', 'core wheel soda missing'),
        ('clear-end', 'core wheel clear'),
        ('night', 'core outdoors night'),
        ('lamp', 'lamp', 'stereo'),
    ],
    'extended': [
        ('arm', 'navigate arm tabs tracked'), ('full', 'navigate full tabs'),
        ('gear', 'navigate arm gear'), ('day', 'core outdoors'),
        ('sip', 'core wheel soda center', 'stereo'),
        ('clear', 'core wheel clear'),
        ('safe', 'core gun_switch stow'), ('ready', 'core pistol ready'),
        ('auto', 'core fire auto 3'), ('manual', 'core enable_manual'),
        ('raise', 'core pistol ready'), ('fire', 'core fire manual 1'),
        ('mag', 'core motion fetch'), ('seat', 'core motion seat test .083 .798 -.338 -60 6 -91', 'stereo'),
    ],
    'custom': [
        ('arm', 'navigate arm tabs tracked'), ('full', 'navigate full tabs'),
        ('height', 'core height'), ('grip', 'core pressure'),
        ('day', 'core outdoors'), ('gait', 'core gait'), ('turn', 'core turn'),
        ('reset', 'core outdoors'), ('sip', 'core wheel soda stow', 'stereo'),
        ('clear', 'core wheel clear'),
        ('drop', 'core wheel soda drop', 'right'),
        ('throw', 'core wheel soda throw'),
        ('low', 'core wheel soda low'),
    ],
}


def verify(live, route):
    manifest = read(core.REVIEW / 'Manifest.json')
    require(live.get('edition') == 'Core' and live['host'] == '1.3.1' and live['route'] == route
            and not live['compact'] and not live['plugins'] and not any(
                k in live for k in ('reader','tour','bikes')), 'Expected a standalone Core session')
    require(live['archive'] == manifest['sha256'] == hashlib.sha256(core.OUT.read_bytes()).hexdigest()
            and live['hostSha'] == manifest['ttwvrSha256']
            and live['exe'] == '518c87f58a6c4d9826e9ef8fbb7f4213882fa70822675610d45aea2464502a57',
            'Wrong Core release, game or VR host')
    selected = set(filter(None, live['choices'].split(',')))
    require(selected == (set(core.OPTIONS) if route == 'custom' else set()), 'Unexpected feature selection')
    with ZipFile(core.OUT) as z:
        doc = ET.fromstring(z.read(CONFIG))
        folders, _, checked = simulate(doc, route, selected, active_plugins=())
        require(checked == selected, 'Custom options did not apply')
        files = resolve_files(file_map(z.namelist()), folders)
        native = {Path(p).name:hashlib.sha256(z.read(n)).hexdigest() for p,n in files.items() if p.endswith('.dll')}
    native['ttwvr.dll'] = manifest['ttwvrSha256']
    native['bvr_xrsim32.dll'] = hashlib.sha256((ROOT/'xrsim/build/bvr_xrsim32.dll').read_bytes()).hexdigest()
    require(live['modules'] == native, 'Unexpected runtime plugin hashes')
    # 1.3.1 SeatedControls bit indices in feature_setup.hpp. Height, walking
    # response and grip pressure run in the separate FieldComfort layer.
    bits = {1,2,3,14,21}
    if route in ('extended','custom'):bits.update({7,10,11})
    if route=='custom':bits.update({12,13})
    require(live['mask']==sum(1<<n for n in bits), 'Wrong Core feature mask')


def plan(route):
    actions = {}
    for name, action, *view in CASES[route]:
        require(name not in actions and action.split()[0] in METHODS and view in ([], ['right'], ['stereo']), name)
        actions[name] = (action, view[0] if view else '')
    return actions


def key(route, name, retry=''):
    return 'core-' + route + '-' + name + ('-' + retry if retry else '')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('route', choices=CASES)
    cli.add_argument('--play', action='store_true')
    cli.add_argument('--start')
    cli.add_argument('--through')
    cli.add_argument('--retry', default='')
    args = cli.parse_args()
    if args.retry and not re.fullmatch('[a-z][a-z0-9-]{0,10}', args.retry):
        cli.error('Use a short lower-case retry tag')
    route = args.route
    steps = plan(route)
    names = list(steps)
    names = names[names.index(args.start) if args.start else 0:names.index(args.through)+1 if args.through else None]
    require(names, 'No actions')
    if args.play:
        live = read(GAME/'live.json')
        verify(live, route)
    for name in names:
        action, eye = steps[name]
        label = key(route, name, args.retry)
        # Start the continuous sprint farther back on the road. From
        # the normal mark the quicker sim reaches a tree mid-sprint.
        if args.play and route=='custom' and name=='gait':
            with contextlib.redirect_stdout(io.StringIO()):
                run('core outdoors runway', key(route,'approach',args.retry), 150)
        print(label, action, eye, flush=True)
        if not args.play:
            continue
        require(read(GAME/'live.json') == live, 'Private game changed')
        if eye:
            method, *params = action.split()
            record(label, method, params, 114, 20, 5800, eye, 'h264_nvenc', True, source_check=method == 'lamp')
        else:
            with contextlib.redirect_stdout(io.StringIO()):
                result = run(action, label, 175)
            print(round(result['markers'][-1]['t'], 2), 'seconds', flush=True)


if __name__ == '__main__':
    main()
