"""What the flat race part does beside the looks: one choice of race, its menu, mutant height and armour, robot repair,
and the MCM page.

    python tests/check-flat-race-rules.py ttw --mcm <unpacked Mod Configuration Menu>
    python tests/check-flat-race-rules.py new-vegas --keep

Uses the races as built here (build/races). The game runs apart from everything the owner plays and no key is pressed: the
race key goes down inside the game only. Run it through the lane of the PC turn.
"""
import argparse
import sys
from pathlib import Path
import flat_game as flat
import flat_steps as steps
from flat_steps import BOX, JOURNEY, LIST, MENU, RACE_KEY, Script, change_race, form, hold, number, press

RACES, PLUGIN = flat.ROOT/'build/races', 'FCPlayableRaces.esp'
MCM = 'The Mod Configuration Menu.esp'
SALOON = 'GSProspectorSaloonInterior'
CELL, STIMPAK = '020772', '015169'             # an energy cell repairs 12 health
STARTER = ('000A00', '000A03', '000A06')       # wrap armour of the mutant kit
PAGE = 'StartMenu/MCM'


def home(target):
    return flat.ROOT/f'work/flat-race-rules-{target}'


def tap(script):
    script.do(hold(RACE_KEY), wait=2)
    script.do(number('the key is down', f'IsKeyPressed {RACE_KEY}'), hold(0))


def kit():
    return ' + '.join(f'player.GetItemCount {form(item, PLUGIN)}' for item in STARTER)


def mutant(script):
    change_race(script, 'Super Mutant')
    script.do(number('mutant scale at first', 'player.GetScale'), number('mutant kit at first', kit()))
    tap(script)
    script.shot('Super Mutant: the race key')
    script.do(press(BOX, 'Stand at human height'), wait=8)
    script.do(number('mutant scale when small', 'player.GetScale'))
    tap(script)
    script.do(press(BOX, 'Stand at full mutant height'), wait=8)
    script.do(number('mutant scale when tall', 'player.GetScale'))
    tap(script)
    script.do(press(BOX, 'Take the mutant starter armor'), wait=8)
    script.do(number('mutant kit when taken', kit()))
    script.shot('Super Mutant: kit taken')


def keep(script, look):
    """The race menu again, as a face changer opens it: the race page is passed over, and the race stays."""
    script.do(number('chosen', 'player.AuxVarGetFlt "_FCRaceChosen"'), 'ShowRaceMenu', wait=8)
    script.do(f'ClickMenuButton "{LIST}/RSM_next_button" 1')
    script.do(number('page after the first', 'GetUIFloat "RaceSexMenu/user0"'))
    script.shot(f'{look}: the menu again')
    script.do(f'ClickMenuButton "{LIST}/RSM_back_button" 1')
    script.do(number('page on the way back', 'GetUIFloat "RaceSexMenu/user0"'))
    for _ in range(3):
        script.do(f'ClickMenuButton "{LIST}/RSM_next_button" 1')
    script.do(press(BOX, 'Yes'), wait=8)
    script.do(number('still a mutant', f'player.HasPerk {form("000851", PLUGIN)}'))
    script.shot(f'{look}: after the menu again')


def robot(script):
    change_race(script, 'Protectron')
    script.do(f'player.AddItem {form(CELL)} 3 1', f'player.AddItem {form(STIMPAK)} 1 1', 'player.DamageAV Health 40')
    script.do(number('robot health when damaged', 'player.GetAV Health'), number('cells at first', f'player.GetItemCount {form(CELL)}'))
    tap(script)
    script.shot('Protectron: the race key')
    script.do(press(BOX, 'Repair chassis (3 power cells)'), wait=8)
    script.do(number('robot health when repaired', 'player.GetAV Health'), number('cells after one repair', f'player.GetItemCount {form(CELL)}'))


def mcm(script):
    """The page as MCM opens it: its own list sets the active mod and asks for the options."""
    script.do('ShowPauseMenu', wait=6)
    script.do(f'SetUIFloat "{PAGE}/visible" 1', f'SetUIFloat "{PAGE}/_Menu" 1', f'SetUIFloat "{PAGE}/_ActiveMod" (GetModIndex "{PLUGIN}")', f'SetUIFloat "{PAGE}/_Reset" 1', wait=6)
    script.do(number('MCM knows the races', f'ListGetFormIndex {form("000AE6", MCM)} {form("000A09", PLUGIN)}'),
              number('MCM repair is there', f'GetUIFloat "{PAGE}/MCM_Options/Option3/_enable"'),
              number('MCM page was drawn', f'(GetUIFloat "{PAGE}/_Reset") == 0'))
    script.shot('MCM page')
    script.do(f'SetUIFloat "{PAGE}/_ActiveOption" 3', f'SetUIFloat "{PAGE}/_NewValue" 1', wait=6)
    script.do(number('cells after a repair in MCM', f'player.GetItemCount {form(CELL)}'))
    script.shot('MCM page after a repair')


def plan(with_mcm):
    script = Script('Play', MENU)
    script.do(f'coc {SALOON}', wait=JOURNEY)
    mutant(script)
    keep(script, 'Super Mutant')
    robot(script)
    if with_mcm:
        mcm(script)
    script.finish()
    return script


def expect(seen, with_mcm):
    checks = {'the first choice is marked': seen.get('chosen') == 1,
              'the race page is passed over': (seen.get('page after the first'), seen.get('page on the way back')) == (2, 0),
              'the race stays': seen.get('still a mutant') == 1,
              'the mutant stands taller at full height': seen.get('mutant scale when tall', 0) > seen.get('mutant scale when small', 9),
              'the kit is handed out once asked': seen.get('mutant kit at first') == 0 and seen.get('mutant kit when taken', 0) > 0,
              'a cell repairs the robot': seen.get('robot health when repaired', 0) > seen.get('robot health when damaged', 1e9),
              'a repair costs one cell': seen.get('cells after one repair') == 2}
    if with_mcm:
        checks |= {'MCM lists the races': seen.get('MCM knows the races', -1) >= 0,
                   'the MCM page is drawn': bool(seen.get('MCM page was drawn') and seen.get('MCM repair is there')),
                   'a repair from MCM costs one cell': seen.get('cells after a repair in MCM') == 1}
    return [f'not seen: {what}' for what, good in checks.items() if not good]


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('target', choices=flat.MASTERS)
    a.add_argument('--mcm', type=Path, help='an unpacked Mod Configuration Menu 1.5')
    a.add_argument('--minutes', type=float, default=5)
    a.add_argument('--keep', action='store_true', help='leave the pictures and the test folder')
    a = a.parse_args()
    flat.HOME = home(a.target)
    script = plan(a.mcm)
    mods, plugins = {'Races': RACES}, [PLUGIN]
    if a.mcm:
        mods['MCM'] = a.mcm.resolve()
        plugins.insert(0, MCM)
    seen, faults = steps.play(a.target, mods, plugins, [script], a.minutes, a.keep,
                              logs=('FCPlayableRaces.log',))
    faults += expect(seen, a.mcm)
    print('faults:', faults or 'none')
    return not faults


if __name__ == '__main__':
    if sys.argv[1:] == ['clean']:
        for game in flat.MASTERS:
            flat.clean(home(game))
        sys.exit()
    sys.exit(0 if main() else 1)
