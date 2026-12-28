"""The headset plugins stay out of the way in the flat game.

    python tests/check-headset-parts-flat.py            builds them and loads each one without the game
    python tests/check-headset-parts-flat.py --play     starts flat Tale of Two Wastelands with the ones built before

A plugin that refuses to load leaves xNVSE's plugin numbers wrong, and JohnnyGuitar stops the start with a message. The
builds have a folder of their own, so the ones for the headset stay as they were tested. Run ``--play`` through the lane.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import flat_game as flat
import flat_steps as steps

PARTS = {'SeatedControls': ('plugin.cpp', 'plugin.def'),
         'FilthyFieldComfort': ('comfort-vr/plugin.cpp', 'comfort-vr/plugin.def'),
         'FilthyCasualEnclave': ('enclave-vr/plugin.cpp', 'enclave-vr/plugin.def'),
         'FilthyCasualPool': ('pool-vr/plugin.cpp', 'pool-vr/plugin.def'),
         'FilthyCasualSettlements': ('settlement-vr/plugin.cpp', 'settlement-vr/plugin.def'),
         'FilthyCasualVehicles': ('vehicle-vr/plugin.cpp', 'vehicle-vr/plugin.def')}
BUILD = flat.ROOT/'build/headset-parts'
PLUGINS = BUILD/'NVSE/Plugins'
WORK = BUILD/'compile'
OWNERS_PARTS = 'FC Headset Test 1.3'                 # the settings and assets that belong to the plugins
WRONG = ('Assertion failed', 'Failed to get JIP LN plugin info')


def compile_(name, sources, *options):
    """One program or plugin with the project's own compiler settings."""
    command = ['cl', '/nologo', '/std:c++17', '/EHsc', '/W4', '/O2', '/MD', '/Ithird_party/openxr/include/openxr',
               *sources, f'/Fo:{WORK/name}.obj', *options]
    run = subprocess.run(f'call "{flat.ROOT/"msvc32.cmd"}" && {subprocess.list2cmdline(map(str, command))}',
                         shell=True, cwd=flat.ROOT, capture_output=True, text=True, errors='replace')
    if run.returncode:
        print(f'{name}:\n{run.stdout}{run.stderr}')
    return run.returncode == 0


def plugin(name):
    source, exports = PARTS[name]
    return compile_(name, [source], '/LD', f'/Fe:{PLUGINS/name}.dll', '/link', f'/DEF:{exports}', f'/IMPLIB:{WORK/name}.lib',
                    'gdi32.lib', 'user32.lib')


def build():
    PLUGINS.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(exist_ok=True)
    unknown = WORK/'unknown-host.cpp'
    unknown.write_text('extern "C" __declspec(dllexport) void host(){}\n')
    with ThreadPoolExecutor(3) as pool:              # a few at a time: other work runs on this PC
        jobs = [pool.submit(plugin, name) for name in PARTS]
        jobs.append(pool.submit(compile_, 'loader', ['tests/headset-parts-flat.cpp'], f'/Fe:{WORK/"loader.exe"}'))
        jobs.append(pool.submit(compile_, 'unknown-host', [unknown], '/LD', f'/Fe:{WORK/"TTWVR.dll"}'))
        return all([job.result() for job in jobs])


def play(minutes, keep):
    flat.HOME = flat.ROOT/'work/flat-headset-parts'
    script = steps.Script('Play', steps.MENU)
    script.do('coc GSProspectorSaloonInterior', wait=steps.JOURNEY)
    script.shot('in the saloon')
    script.finish()
    mods = {'Headset Parts': BUILD, OWNERS_PARTS: flat.REAL/'mods'/OWNERS_PARTS}
    _, faults = steps.play('ttw', mods, [], [script], minutes, keep)
    said = (flat.GAME/'nvse.log').read_text(errors='replace')
    faults += [f'nvse.log: {line}' for line in said.splitlines() if any(wrong in line for wrong in WRONG)]
    faults += [f'{name} did not load' for name in PARTS
               if not any(f'{name}.dll (' in line and 'loaded correctly' in line for line in said.splitlines())]
    print('\n'.join(line for line in said.splitlines() if 'loaded correctly' in line or 'incompatible' in line))
    print('faults:', faults or 'none')
    return not faults


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--play', action='store_true')
    a.add_argument('--minutes', type=float, default=3)
    a.add_argument('--keep', action='store_true', help='leave the picture and the test folder')
    a = a.parse_args()
    if a.play:
        return play(a.minutes, a.keep)
    return build() and subprocess.run([WORK/'loader.exe', *(PLUGINS/f'{name}.dll' for name in PARTS)]).returncode == 0


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
