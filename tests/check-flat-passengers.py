"""Sunny and Rex ride along in a car of the separate driving mod, in the flat game.

    python tests/check-flat-passengers.py ttw
    python tests/check-flat-passengers.py new-vegas --keep

They get in with the player, stay in their seats while the car drives, and get out with the player. The game runs apart from
everything the owner plays, like check-flat-races.py, and the key that drives is held inside the game alone. Run it through
the lane of the PC turn.
"""
import argparse
import sys
import flat_game as flat
import flat_steps as steps
from flat_steps import JOURNEY, MENU, Script, form, hold, number

CARS, DRIVING = flat.REAL/'mods/Uhmatt Drivable Cars 8b', 'UmDrivingVIIIb.esp'
NAMES = 'JohnnyGuitar NVSE'                          # tells the part who follows and who waits; Tale of Two Wastelands has it already
JEEP, OPENER, OPENERS = '008966', '000AE0', 200      # the item that the car's script asks for
FORWARD = 17                                         # W
FRIENDS = {'Sunny': '104E85', 'Rex': '10D8DF'}
ASIDE = (70, 70)                                     # two turns of the head, to see who rides along
NEAR = 200                                           # still in the car, in game units


def home(target):
    return flat.ROOT/f'work/flat-passengers-{target}'


def friends(script, when):
    script.do('let fcThing := player.AuxVarGetRef "*FCCar"',
              *(line for name, friend in FRIENDS.items()
                for line in (f'let fcFriend := {form(friend)}',
                             number(f'{name} {when}: distance', 'fcFriend.GetDistance fcThing'),
                             number(f'{name} {when}: restrained', 'fcFriend.GetRestrained'))),
              number(f'car {when}: driving', 'fcThing.GetVariable "Driving"'),
              number(f'car {when}: x', 'fcThing.GetPos X'), number(f'car {when}: y', 'fcThing.GetPos Y'))


def gather(script, wait):
    """Puts both friends beside the car as hired ones, who stay close to the player."""
    script.do('let fcThing := player.AuxVarGetRef "*FCCar"', *(line for friend, side in zip(FRIENDS.values(), (120, -120))
                for line in (f'let fcFriend := {form(friend)}', f'fcFriend.MoveTo fcThing {side} 0 0',
                             'fcFriend.SetPlayerTeammate 1',
                             'fcFriend.AddScriptPackage DefaultFollowPlayerClose')), wait=wait)


def plan():
    script = Script('Play', MENU)
    script.do('coc Goodsprings', wait=JOURNEY)
    script.do(f'let fcThing := player.PlaceAtMe {form(JEEP, DRIVING)} 1 220 0', 'player.AuxVarSetRef "*FCCar" fcThing',
              f'fcThing.AddItem {form(OPENER, DRIVING)} {OPENERS}', wait=8)
    script.do(*(line for friend in FRIENDS.values() for line in (f'let fcFriend := {form(friend)}', 'fcFriend.Enable')))
    gather(script, wait=10)
    script.shot('before boarding')
    gather(script, wait=3)                           # close by, whatever they did in the meantime
    friends(script, 'before')
    script.do('let fcThing := player.AuxVarGetRef "*FCCar"', 'fcThing.Activate player 1', wait=14)
    friends(script, 'aboard')
    script.shot('aboard')
    for turn in ASIDE:
        script.do(f'player.SetAngle Z (player.GetAngle Z + {turn})', wait=2)
        script.shot('aboard, a look aside')
    script.do('ToggleFirstPerson 0')
    script.shot('aboard, from outside')
    script.do(hold(FORWARD), wait=6)
    script.shot('driving')
    script.do(hold(0), wait=6)
    friends(script, 'after the drive')
    script.shot('after the drive')
    script.do('let fcThing := player.AuxVarGetRef "*FCCar"', 'fcThing.SetVariable "Dismount" 1', wait=14)
    friends(script, 'outside')
    script.shot('outside')
    script.finish()
    return script


def expect(seen):
    faults = []
    for name in FRIENDS:
        for when in ('aboard', 'after the drive'):
            if not (seen.get(f'{name} {when}: restrained') and seen.get(f'{name} {when}: distance', 1e9) < NEAR):
                faults.append(f'{name} is not in the car {when}')
        if seen.get(f'{name} outside: restrained', 1):
            faults.append(f'{name} did not get out')
    travelled = max(abs(seen.get(f'car after the drive: {axis}', 0) - seen.get(f'car aboard: {axis}', 0)) for axis in 'xy')
    if travelled < NEAR:
        faults.append(f'the car only moved {travelled:.0f}')
    return faults


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('target', choices=flat.MASTERS)
    a.add_argument('--minutes', type=float, default=5)
    a.add_argument('--keep', action='store_true', help='leave the pictures and the test folder')
    a = a.parse_args()
    flat.HOME = home(a.target)
    script = plan()
    mods = {'Passengers': flat.ROOT/'build/passengers', 'Cars': CARS}
    if a.target == 'new-vegas':
        mods[NAMES] = flat.REAL/'mods'/NAMES
    numbers, faults = steps.play(a.target, mods, [DRIVING], [script], a.minutes, a.keep, logs=('FCPassengers.log',))
    faults += expect(numbers)
    print('faults:', faults or 'none')
    return not faults


if __name__ == '__main__':
    if sys.argv[1:] == ['clean']:
        for game in flat.MASTERS:
            flat.clean(home(game))
        sys.exit()
    sys.exit(0 if main() else 1)
