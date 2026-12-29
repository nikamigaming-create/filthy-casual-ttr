"""Makes the two saves of the Core headset playtest, and loads both with the installed Core in the headset simulator.

    python -B tests/make-core-saves.py

The start is a clean save in Goodsprings that needs no plugin beyond Tale of Two Wastelands. The flat game adds
weapons, food and favorites and saves twice, by day and by night. Then the game starts with TTWVR and the
Core files that the headset will use, once for each save. The account of the player has to be the same, and each
drink has to leave its empty bottle.
"""
import shutil
import sys
from importlib import import_module

import flat_game as flat
import flat_steps as steps
import usvfs_launch
from flat_steps import JOURNEY, MENU, Script, form, number

sys.path.insert(0, str(flat.ROOT/'tools'))
import core_headset as core
from regular_flashlight import save as CLEAN

trip = import_module('check-flat-race-trip')
saloon = import_module('check-flat-saloon')
VR, LOD = 'TTWVR 1.3.1', 'TTWVR LOD Medium'
START = 'FCCoreStart'
HOURS = dict(zip(core.SAVES, (10, 22)))
STOCK = {'10mm pistol': ('00434F', 1), '9mm pistol': ('0E3778', 1), '10mm rounds': ('004241', 120), 'stimpaks': ('015169', 10),
         'scotch': ('0151A1', 10), 'whiskey': ('032C75', 5), 'Nuka-Cola': ('01519E', 10),
         'sarsaparilla': ('103B1E', 5)}
FAVORITES = {3: '00434F', 5: '0E3778'}
ASKED = {**{name: f'player.GetItemCount {form(item)}' for name, (item, _) in STOCK.items()},
         **{f'favorite {slot} is right': f'(GetHotkeyItem {slot}) == {form(item)}' for slot, item in FAVORITES.items()},
         'outdoors': 'player.IsInInterior == 0', 'health': 'player.GetAV Health'}


def account(script):
    script.do(*(number(name, asked) for name, asked in ASKED.items()), number('hour', 'GameHour'))


def loading(save, then):
    begin, loaded = Script('Begin', MENU), Script('Loaded', JOURNEY)
    begin.end(f'Console "load {save}"')
    then(loaded)
    loaded.finish()
    return [begin, loaded], {'gr_test': flat.clock(begin.name, flat.TICKS), 'ln_test': flat.clock(loaded.name, flat.TICKS)}


def stock(script):
    script.do(*(f'player.AddItem {form(item)} {count} 1' for item, count in STOCK.values()))
    script.do(*(f'SetHotkeyItem {slot} {form(item)}' for slot, item in FAVORITES.items()), 'player.SetWeaponOut 0')
    account(script)
    for save, hour in HOURS.items():
        script.do(f'set GameHour to {hour}', wait=8)
        script.shot(save)
        script.do(f'Console "save {save}"', wait=10)


def seen_in_headset(script):
    account(script)
    saloon.drink(script)      # no picture: the test's camera sees only the flat window, which stays black here


def main():
    core.check()
    flat.HOME = flat.ROOT/'work/flat-core-saves'
    documents = usvfs_launch.my_documents_falloutnv()
    held = {name: (documents/name).read_bytes() for name in trip.KEPT if (documents/name).is_file()}
    simulator = dict(XR_RUNTIME_JSON=str(flat.ROOT/'xrsim/runtime.json'), BVR_XRSIM_DIR=str(flat.HOME/'simulator'),
                     SEATED_TEST_DIR=str(flat.HOME/'simulator'), XR_API_LAYER_PATH='', XR_ENABLE_API_LAYERS='', FC_XRSIM_DELIVERY='2')
    games = [('flat', loading(START, stock), {})]
    games += [(save, loading(save, seen_in_headset), simulator) for save in core.SAVES]
    first, faults = {}, []
    try:
        mods = {core.NAME: core.MOD, LOD: flat.REAL/'mods'/LOD, VR: flat.REAL/'mods'/VR, 'Picture': steps.camera()}
        profile = flat.organizer('ttw', mods, ['TTWVR LOD.esp'], {}, {}, wishes=steps.AWAY)
        for kind in ('.fos', '.nvse'):
            shutil.copyfile(CLEAN.with_suffix(kind), profile/'saves'/(START+kind))
        for folder in ('simulator', 'shots'):
            (flat.HOME/folder).mkdir()
        order = profile/'modlist.txt'
        everything = order.read_text()
        for title, (scripts, starts), environment in games:
            print(title, flush=True)
            order.write_text(everything if environment else everything.replace('+'+core.NAME, '-'+core.NAME).replace('+'+VR, '-'+VR))
            flat.scripts(steps.written(scripts), starts)
            seen, wrong = steps.watch('ttw', title, 5, **environment)
            first = first or seen
            faults += [f'{title}: {fault}' for fault in wrong]
            faults += [f'{title}: {name} was {first.get(name)} and is {seen.get(name)}' for name in ASKED
                       if name not in seen or seen[name] != first.get(name)]
            faults += [f'{title}: {drink} left {seen.get(drink+" after", 0)-seen.get(drink+" before", 0):g} empty bottles'
                       for drink in saloon.DRINKS if environment and seen.get(drink+' after', 0)-seen.get(drink+' before', 0) != 1]
            if environment and abs(seen.get('hour', -99)-HOURS[title]) > .5:
                faults.append(f'{title}: the hour is {seen.get("hour")}')
            if faults:
                break
        faults += [f'{name}: {first.get(name)}' for name, (_, least) in STOCK.items() if first.get(name, 0) < least]
        faults += [name for name in ('favorite 3 is right', 'favorite 5 is right', 'outdoors') if first.get(name) != 1]
        if not faults:
            for save in core.SAVES:
                for kind in ('.fos', '.nvse'):
                    shutil.copyfile(profile/'saves'/(save+kind), core.PROFILE/'saves'/(save+kind))
    finally:
        for name, data in held.items():
            (documents/name).write_bytes(data)
        shots = flat.ROOT/'work/core-saves-shots'
        shutil.rmtree(shots, ignore_errors=True)
        if (flat.HOME/'shots').is_dir():
            shutil.copytree(flat.HOME/'shots', shots)
        flat.clean(flat.HOME)
    core.check()
    print('faults:', faults or 'none')
    return not faults


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
