"""How a bottle breaks, in the flat game: lifted, let go, and looked at while the pieces fly and after they lie still.

    python tests/check-flat-bottles.py ttw
    python tests/check-flat-bottles.py ttw whiskey --keep

A second bottle is picked up a little and let go at once. It has to stay whole.
"""
import argparse
import sys
import flat_game as flat
import flat_steps as steps
from flat_steps import JOURNEY, MENU, Script, form, hold, number
from importlib import import_module

saloon = import_module('check-flat-saloon')


def lift(script, base):
    script.do(f'let fcThing := player.PlaceAtMe {form(base)} 1 {saloon.REACH} 0', 'player.AuxVarSetRef "*FCBottle" fcThing', wait=6)
    script.do(*saloon.look_at(saloon.BOTTLE, f'player.GetPos Z + {saloon.EYES} - fcThing.GetPos Z'))
    saloon.tap_grab(script, wait=4)
    for _ in range(saloon.MOVES):
        script.do(f'if (player.GetAngle X) > {saloon.LEVEL}', ' '+hold(0, up=saloon.MOUSE), 'else', ' '+hold(0), 'endif', wait=1)
    script.do(hold(0))


def gone(name):
    return (f'let fcThing := {saloon.BOTTLE}', 'let fcNumber := 1', 'if eval fcThing', ' let fcNumber := fcThing.GetDisabled', 'endif',
            number(name, 'fcNumber'))


def drop(script, name, base):
    """Lifted to the eyes and let go: it breaks."""
    lift(script, base)
    script.do(f'let fcThing := {saloon.BOTTLE}', f'let fcFriend := fcThing.PlaceAtMe {form(saloon.MARKER)} 1',
              'player.AuxVarSetRef "*FCSpot" fcFriend', number(f'{name} in the hand', 'GetPlayerGrabbedRef == fcThing'))
    saloon.tap_grab(script, wait=1)
    script.do(*saloon.look_at(saloon.SPOT, saloon.EYES), wait=1)
    script.shot(f'{name} flying')
    script.shot(f'{name} lying')
    script.do(*gone(f'{name} dropped is broken'), wait=2)


def put_down(script, base):
    """Taken off the floor and let go at once: it stays whole."""
    script.do(f'let fcThing := player.PlaceAtMe {form(base)} 1 {saloon.REACH} 0', 'player.AuxVarSetRef "*FCBottle" fcThing', wait=6)
    script.do(*saloon.look_at(saloon.BOTTLE, f'player.GetPos Z + {saloon.EYES} - fcThing.GetPos Z'))
    saloon.tap_grab(script, wait=2)
    script.do(number('last one in the hand', f'GetPlayerGrabbedRef == {saloon.BOTTLE}'),
              f'let fcThing := {saloon.BOTTLE}', number('put down from', 'fcThing.GetPos Z - player.GetPos Z'))
    saloon.tap_grab(script, wait=6)
    script.do(*gone('last one put down is broken'))
    script.shot('put down')


def plan(drinks):
    script = Script('Play', MENU)
    script.do(f'coc {saloon.SALOON}', wait=JOURNEY)
    script.do(f'player.MoveTo {form(saloon.PETE_REF)} 90 0 0', wait=JOURNEY)
    script.do(f'player.SetAngle Z {saloon.ROOM}', wait=6)
    for name in drinks:
        drop(script, name, saloon.DRINKS[name][1])
        script.do('player.SetAngle X 0', f'player.SetAngle Z {saloon.ROOM}')
    put_down(script, saloon.DRINKS[drinks[0]][1])
    script.finish()
    return script


def expect(numbers, drinks):
    wanted = {f'{name} {what}': 1 for name in drinks for what in ('in the hand', 'dropped is broken')}
    wanted |= {'last one in the hand': 1, 'last one put down is broken': 0}
    return [f'{name}: {numbers.get(name, "no answer")}, not {value}' for name, value in wanted.items() if numbers.get(name) != value]


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('target', choices=flat.MASTERS)
    a.add_argument('drinks', nargs='*', help='all four without any: '+', '.join(saloon.DRINKS))
    a.add_argument('--minutes', type=float, default=5)
    a.add_argument('--keep', action='store_true', help='leave the pictures and the test folder')
    a = a.parse_args()
    drinks = a.drinks or [*saloon.DRINKS]
    flat.HOME = flat.ROOT/f'work/flat-bottles-{a.target}'
    numbers, faults = steps.play(a.target, {'Bottles': flat.ROOT/'build/bottles'}, [], [plan(drinks)],
                                 a.minutes, a.keep, logs=('FCBottles.log',))
    faults += expect(numbers, drinks)
    print('faults:', faults or 'none')
    return not faults


if __name__ == '__main__':
    if sys.argv[1:] == ['clean']:
        for game in flat.MASTERS:
            flat.clean(flat.ROOT/f'work/flat-bottles-{game}')
        sys.exit()
    sys.exit(0 if main() else 1)
