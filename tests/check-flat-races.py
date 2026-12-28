"""Play the races in the flat game and photograph them: menu, hands, third person, armour, sitting, talking, saving, dying.

    python tests/check-flat-races.py ttw
    python tests/check-flat-races.py new-vegas --looks "Super Mutant" Protectron
    python tests/check-flat-races.py ttw --opening --looks "Super Mutant"
    python tests/check-flat-races.py clean

The game runs in a Mod Organizer folder of its own, made of links, with its own saves. A script inside the game acts for
the player, so no key is pressed and no focus is taken. What the script reads goes to the terminal, one line for each
picture; the pictures stay in work/flat-races-<game>/shots with --keep. Run it through the lane of the PC turn.
"""
import argparse
import sys
from pathlib import Path
import flat_game as flat
import flat_steps as steps
from flat_steps import JOURNEY, MENU, Script, both_views, change_race, form

RACES = flat.REAL/'mods/Filthy Casual Playable Races'
PLUGIN = 'FCPlayableRaces.esp'
LOOKS = ('Wasteland Ghoul', 'Super Mutant', 'Protectron')
SAVE = 'FCFlatRace'
SAVED = 'FCFlatRaceSaved'                    # a mark in the save: only its load starts the second script
SALOON = 'GSProspectorSaloonInterior'
# The quest and its step at which the game itself asks who you are: the Gene Projector, and Doc Mitchell's Reflectron.
OPENING = {'ttw': ('01F388', 60), 'new-vegas': ('104C1C', 36)}
PISTOL, RIFLE = '0E3778', '07EA24'
LEATHER, COMBAT = '020423', '020420'


def hands(script, look):
    script.do('player.UnequipItem (player.GetEquippedObject 5) 0 1', 'player.SetWeaponOut 1')
    both_views(script, look+': fists')
    for name, weapon in (('pistol', PISTOL), ('rifle', RIFLE)):
        script.do(f'player.AddItem {form(weapon)} 1 1', f'player.EquipItem {form(weapon)} 0 1', 'player.SetWeaponOut 1', wait=6)
        both_views(script, f'{look}: {name}')
    script.do('player.SetWeaponOut 0')


def armour(script, look):
    for name, suit in (('leather armor', LEATHER), ('combat armor', COMBAT)):
        script.do(f'player.AddItem {form(suit)} 1 1', f'player.EquipItem {form(suit)} 0 1', wait=6)
        both_views(script, f'{look}: {name}')
    script.do(f'player.UnequipItem {form(COMBAT)} 0 1')


def company(script, look):
    """A chair, and a talk with whoever is nearest in the saloon."""
    script.do('let fcThing := GetFirstRef 39 0', 'fcThing.Activate player 1', wait=10)
    both_views(script, look+': sitting')
    script.do('let fcThing := GetFirstRef 39 0', 'fcThing.Activate player 1', wait=10)
    script.do('let fcThing := GetFirstRef 42 0', 'fcThing.Activate player 1', wait=8)
    script.shot(look+': talking')
    script.do('CloseActiveMenu', wait=6)


def die(script, look):
    script.do('ToggleFirstPerson 0', 'player.Kill', wait=3)
    script.shot(look+': dead')


def plan(target, looks):
    """One script up to the save, one from its load. The console of the plain game neither saves nor loads. But whoever
    dies there wakes up in the last save, so the death comes first and brings the load."""
    before, after = Script('Before', MENU), Script('After', JOURNEY)
    before.do(f'coc {SALOON}', wait=JOURNEY)
    for look in looks:
        change_race(before, look)
        for part in (hands, armour, company):
            part(before, look)
    plain = target == 'new-vegas'
    before.do(f'player.AuxVarSetFlt "{SAVED}" 1', 'Autosave' if plain else f'Console "save {SAVE}"', wait=8)
    if plain:
        die(before, looks[-1])
        before.end()
    else:
        before.end(f'Console "load {SAVE}"')
    both_views(after, looks[-1]+': loaded')
    if not plain:
        die(after, looks[-1])
    after.finish()
    return [before, after]


def opening(target, look):
    """The start of a new game: the race is chosen where the story asks for it."""
    script = Script('Before', MENU)
    script.do(f'coc {SALOON}', wait=JOURNEY)
    quest, stage = OPENING[target]
    change_race(script, look, f'let fcThing := {form(quest)}', f'SetStage fcThing {stage}')
    both_views(script, look+': chosen at the start')
    script.finish()
    return [script]


def home(target):
    """Apart from the other flat tests, and from the other game."""
    return flat.ROOT/f'work/flat-races-{target}'


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('target', choices=flat.MASTERS)
    a.add_argument('--looks', nargs='+', default=LOOKS)
    a.add_argument('--opening', action='store_true', help='only the choice at the start of a new game')
    a.add_argument('--races', type=Path, default=RACES, help='the built mod')
    a.add_argument('--minutes', type=float, default=8)
    a.add_argument('--keep', action='store_true', help='leave the pictures and the test folder')
    a = a.parse_args()
    flat.HOME = home(a.target+('-opening' if a.opening else ''))
    scripts = opening(a.target, a.looks[0]) if a.opening else plan(a.target, a.looks)
    _, faults = steps.play(a.target, {'Races': a.races.resolve()}, [PLUGIN], scripts,
                           a.minutes, a.keep, logs=('FCPlayableRaces.log',),
                           starts={'ln_test': flat.clock('After', flat.TICKS, SAVED)} if len(scripts) > 1 else None)
    print('faults:', faults or 'none')
    return not faults


if __name__ == '__main__':
    if sys.argv[1:] == ['clean']:
        for game in flat.MASTERS:
            flat.clean(home(game))
            flat.clean(home(game+'-opening'))
        sys.exit()
    sys.exit(0 if main() else 1)
