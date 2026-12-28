"""A race goes from a flat save to the headset simulator and back.

    python tests/check-flat-race-trip.py --look "Super Mutant"

The game starts three times in a folder of its own: flat, where the race is chosen and saved; with the VR mod in the headset
simulator, where that save is loaded and saved again; and flat once more. Each time the player's race, size, health, perks
and kit are written down, and the three accounts have to agree. Uses the races, the core plugin and the other
headset plugins as built here (the last by check-headset-parts-flat.py). Run it through the lane of the PC turn.
"""
import argparse
import shutil
import sys
import flat_game as flat
import flat_steps as steps
import usvfs_launch
from flat_steps import BOX, JOURNEY, MENU, RACE_KEY, Script, change_race, form, hold, number, press

RACES, PLUGIN = flat.ROOT/'build/races', 'FCPlayableRaces.esp'
KIT, VR = 'FC Headset Test 1.3', 'TTWVR 1.3.1'
CORE = flat.ROOT/'build/easy-pete-core/SeatedControls.dll'
PARTS = flat.ROOT/'build/headset-parts'              # a kit with older plugins would refuse the flat game and stop its start
SALOON = 'GSProspectorSaloonInterior'
SAVES = ('FCTripFlat', 'FCTripHeadset')
STARTER = '000A00'
ASKED = {'scale': 'player.GetScale', 'health': 'player.GetBaseAV Health',
         'mutant perk': f'player.HasPerk {form("000851", PLUGIN)}', 'robot perk': f'player.HasPerk {form("000852", PLUGIN)}',
         'kit': f'player.GetItemCount {form(STARTER, PLUGIN)}', 'kit was given': 'player.AuxVarGetFlt "_FCMutantKit"'}
# What the VR program keeps in the game's own folder. It is put back as it was.
KEPT = ('TTWVR.state', 'NVVR-crosshairs.txt', 'FilthyCasualHolsterLayouts.dat', 'TTWVR.log', 'TTWVR-prev.log')


def account(script):
    script.do(*(number(name, asked) for name, asked in ASKED.items()))


def first(look):
    script = Script('First', MENU)
    script.do(f'coc {SALOON}', wait=JOURNEY)
    change_race(script, look)
    if look == 'Super Mutant':
        script.do(hold(RACE_KEY), wait=2)
        script.do(hold(0))
        script.do(press(BOX, 'Take the mutant starter armor'), wait=8)
    account(script)
    script.shot(f'{look} chosen flat')
    script.do(f'Console "save {SAVES[0]}"', wait=8)
    script.finish()
    return [script], {'gr_test': flat.clock(script.name, flat.TICKS)}


def again(source, target=None):
    begin, loaded = Script('Begin', MENU), Script('Loaded', 2*JOURNEY)
    begin.end(f'Console "load {source}"')
    account(loaded)
    loaded.shot(f'{source} loaded')
    if target:
        loaded.do(f'Console "save {target}"', wait=8)
    loaded.finish()
    return [begin, loaded], {'gr_test': flat.clock(begin.name, flat.TICKS), 'ln_test': flat.clock(loaded.name, flat.TICKS)}


def tick(profile, vr):
    """Ticks or unticks the VR mod, and nothing else."""
    path = profile/'modlist.txt'
    rows = [('+' if vr else '-')+VR if row[1:] == VR else row for row in path.read_text().splitlines()]
    path.write_text('\n'.join(rows)+'\n')


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--look', default='Super Mutant')
    a.add_argument('--minutes', type=float, default=5, help='for each of the three games')
    a.add_argument('--keep', action='store_true', help='leave the pictures and the test folder')
    a = a.parse_args()
    flat.HOME = home()
    core = flat.HOME.with_name(flat.HOME.name+'-core')
    documents = usvfs_launch.my_documents_falloutnv()
    held = {name: (documents/name).read_bytes() for name in KEPT if (documents/name).is_file()}
    simulator = dict(XR_RUNTIME_JSON=str(flat.ROOT/'xrsim/runtime.json'), BVR_XRSIM_DIR=str(flat.HOME/'simulator'),
                     SEATED_TEST_DIR=str(flat.HOME/'simulator'), XR_API_LAYER_PATH='', XR_ENABLE_API_LAYERS='', FC_XRSIM_DELIVERY='2')
    games = (('flat', False, first(a.look), {}), ('headset', True, again(*SAVES), simulator), ('flat again', False, again(SAVES[1]), {}))
    accounts, faults = [], []
    try:
        (core/'NVSE/Plugins').mkdir(parents=True)
        shutil.copyfile(CORE, core/'NVSE/Plugins'/CORE.name)
        mods = {'Core': core, 'Races': RACES, 'Headset Parts': PARTS, KIT: flat.REAL/'mods'/KIT, VR: flat.REAL/'mods'/VR,
                'Picture': steps.camera()}
        profile = flat.organizer('ttw', mods, [PLUGIN], {}, {}, wishes=steps.AWAY)
        (flat.HOME/'simulator').mkdir()
        (flat.HOME/'shots').mkdir()
        for title, vr, (scripts, starts), environment in games:
            print(title, flush=True)
            tick(profile, vr)
            flat.scripts(steps.written(scripts), starts)
            seen, wrong = steps.watch('ttw', title, a.minutes, **environment)
            print((flat.GAME/'FCPlayableRaces.log').read_text(errors='replace'))
            accounts.append(seen)
            faults += [f'{title}: {fault}' for fault in wrong]
            if wrong:
                break
            faults += [f'{title}: {name} was {accounts[0][name]:g} and is {seen.get(name)}' for name in ('race', *ASKED)
                       if abs(seen.get(name, 1e9)-accounts[0][name]) > .01]
    finally:
        for name, data in held.items():
            (documents/name).write_bytes(data)
        if not a.keep:
            flat.clean(flat.HOME)
        shutil.rmtree(core, ignore_errors=True)
    print('faults:', faults or 'none')
    return not faults


def home():
    return flat.ROOT/'work/flat-race-trip'


if __name__ == '__main__':
    if sys.argv[1:] == ['clean']:
        sys.exit(flat.clean(home()))
    sys.exit(0 if main() else 1)
