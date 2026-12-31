"""The headset plugins stay out of the way in the flat game.

    python tests/check-headset-parts-flat.py            builds them and loads each one without the game
    python tests/check-headset-parts-flat.py --play     starts flat Tale of Two Wastelands with the ones built before
      --unknown-host     with a TTWVR.dll beside them that no plugin knows, as after an update of TTWVR
      --mod FOLDER       with this unpacked mod instead, such as a published ZIP

A plugin that refuses to load leaves xNVSE's plugin numbers wrong, and JohnnyGuitar stops the start with a message. The
builds have a folder of their own, so the ones for the headset stay as they were tested. Run ``--play`` through the lane.
"""
import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import flat_game as flat
import flat_steps as steps
from flat_steps import compile_cpp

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


def plugin(name):
    source, exports = PARTS[name]
    return compile_cpp(name, WORK, [source], '/LD', f'/Fe:{PLUGINS/name}.dll', '/link', f'/DEF:{exports}', f'/IMPLIB:{WORK/name}.lib',
                    'gdi32.lib', 'user32.lib')


def build():
    PLUGINS.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(exist_ok=True)
    unknown = WORK/'unknown-host.cpp'
    unknown.write_text('extern "C" __declspec(dllexport) bool NVSEPlugin_Query(const void*,void* info){\n'
                       ' static_cast<unsigned*>(info)[0]=1;static_cast<const char**>(info)[1]="TTWVR";static_cast<unsigned*>(info)[2]=1;return true;}\n'
                       'extern "C" __declspec(dllexport) bool NVSEPlugin_Load(const void*){return true;}\n')
    with ThreadPoolExecutor(3) as pool:              # a few at a time: other work runs on this PC
        jobs = [pool.submit(plugin, name) for name in PARTS]
        jobs.append(pool.submit(compile_cpp, 'loader', WORK, ['tests/headset-parts-flat.cpp'], f'/Fe:{WORK/"loader.exe"}'))
        jobs.append(pool.submit(compile_cpp, 'unknown-host', WORK, [unknown], '/LD', f'/Fe:{WORK/"TTWVR.dll"}'))
        return all([job.result() for job in jobs])


def play(minutes, keep, mod, unknown_host):
    flat.HOME = flat.ROOT/'work/flat-headset-parts'
    script = steps.Script('Play', steps.MENU)
    script.do('coc GSProspectorSaloonInterior', wait=steps.JOURNEY)
    script.shot('in the saloon')
    script.finish()
    mods = {'Core': mod} if mod else {'Headset Parts': BUILD, OWNERS_PARTS: flat.REAL/'mods'/OWNERS_PARTS}
    parts = [path.stem for path in (mod/'NVSE/Plugins').glob('*.dll')] if mod else PARTS
    if unknown_host:
        host = WORK/'host/NVSE/Plugins'
        host.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(WORK/'TTWVR.dll', host/'TTWVR.dll')
        mods = {'Unknown host': WORK/'host', **mods}
    _, faults = steps.play('ttw', mods, [], [script], minutes, keep)
    said = (flat.GAME/'nvse.log').read_text(errors='replace')
    faults += [f'nvse.log: {line}' for line in said.splitlines() if any(wrong in line for wrong in WRONG)]
    faults += [f'{name} did not load' for name in parts
               if not any(f'{name}.dll (' in line and 'loaded correctly' in line for line in said.splitlines())]
    print('\n'.join(line for line in said.splitlines() if 'loaded correctly' in line or 'incompatible' in line or 'disabled' in line))
    print('faults:', faults or 'none')
    return not faults


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--play', action='store_true')
    a.add_argument('--minutes', type=float, default=3)
    a.add_argument('--keep', action='store_true', help='leave the picture and the test folder')
    a.add_argument('--mod', type=Path)
    a.add_argument('--unknown-host', action='store_true')
    a = a.parse_args()
    if a.play:
        return play(a.minutes, a.keep, a.mod and a.mod.resolve(), a.unknown_host)
    return build() and subprocess.run([WORK/'loader.exe', *(PLUGINS/f'{name}.dll' for name in PARTS)]).returncode == 0


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
