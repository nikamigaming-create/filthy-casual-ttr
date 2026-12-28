"""Bottles, glass, saloon recipes and Easy Pete the robot in the flat game.

    python tests/check-flat-saloon.py ttw
    python tests/check-flat-saloon.py new-vegas --keep

The player drinks and keeps the empty bottles, talks to Pete, lifts a bottle and lets it fall, and opens the workbench. It plays
in a folder of its own, like check-flat-races.py, and holds the grab key inside the game alone. Run it through the lane of the PC turn.
"""
import argparse
import shutil
import sys
import flat_game as flat
import flat_steps as steps
from flat_steps import JOURNEY, MENU, Script, form, hold, number

RECIPE_MOD = flat.ROOT/'build/recipes'               # a plugin alone, from settlement-vr/saloon_recipes.py
PETE = flat.REAL/'mods/Filthy Casual EZ-PZ'
RECIPES, ROBOT = 'Filthy Saloon Supplies.esp', 'FCEasyPeasy.esp'
MODS = flat.ROOT/'work/flat-saloon-mods'
SALOON = 'GSProspectorSaloonInterior'
DRINKS = {'whiskey': ('032C75', '05B6CE'), 'scotch': ('0151A1', '05B6CD'), 'nuka-cola': ('01519E', '022103'),
          'sunset sarsaparilla': ('103B1E', '103B1B')}
WORKBENCH, PETE_REF = '13B2C1', '104C80'             # the recipes of every workbench, and Pete in the saloon
REACH, EYES = 90, 114                                # how far off the bottle is put, and how high the player looks from
GRAB_KEY = 44                                        # Z
LEVEL, MOUSE, MOVES = 12, 3, 20                      # look up to here, with the mouse: a script that turns the player drops the bottle
HAND = 40                                            # a bottle that high above the feet was lifted
BOTTLE, SPOT = 'player.AuxVarGetRef "*FCBottle"', 'player.AuxVarGetRef "*FCSpot"'
ROOM = 10                                            # the direction from Easy Pete's table into the open room
MARKER = '00003B'                                    # the game's invisible marker, for the place below the hand
TALK, RECIPES_MENU = 1009, 1077


def drink(script):
    for name, (full, empty) in DRINKS.items():
        script.do(f'player.AddItem {form(full)} 2 1', number(f'{name} before', f'player.GetItemCount {form(empty)}'))
        script.do(f'player.EquipItem {form(full)} 0 1', wait=6)
        script.do(number(f'{name} after', f'player.GetItemCount {form(empty)}'))


def look_down(height):
    """The lines that look at something ``fcNumber`` away and ``height`` below the eyes. The arctangent, near enough."""
    return f'let fcNumber := fcNumber / ({height})', 'player.SetAngle X (90 - fcNumber * (60.64 - 15.64 * fcNumber))'


def close_menu(script, but=0):
    """Closes a box or page in the way, unless it is the menu with the number ``but``."""
    script.do(f'if GetActiveMenuMode && GetActiveMenuMode != {but}', ' CloseActiveMenu', 'endif')


def look_at(thing, height):
    """The lines that turn the player to ``thing``, which lies ``height`` below the eyes."""
    return (f'let fcThing := {thing}', 'player.SetAngle Z (player.GetAngle Z + player.GetHeadingAngle fcThing)',
            'let fcNumber := player.GetDistance2D fcThing', *look_down(height))


def tap_grab(script, wait):
    """One press picks up what lies under the crosshair, and the next lets go."""
    script.do(hold(GRAB_KEY), wait=1)
    script.do(hold(0), wait=wait)


def lift_and_drop(script):
    """Takes a bottle from the floor, looks up with it as a player does, and lets go."""
    script.do(f'let fcThing := player.PlaceAtMe {form(DRINKS["whiskey"][1])} 1 {REACH} 0', 'player.AuxVarSetRef "*FCBottle" fcThing',
              wait=6)
    script.do(*look_at(BOTTLE, f'player.GetPos Z + {EYES} - fcThing.GetPos Z'))
    script.do(number('bottle under the crosshair', f'GetCrosshairRef == {BOTTLE}'))
    script.shot('bottle on the floor')
    tap_grab(script, wait=4)
    for _ in range(MOVES):
        script.do(f'if (player.GetAngle X) > {LEVEL}', ' '+hold(0, up=MOUSE), 'else', ' '+hold(0), 'endif', wait=1)
    script.do(hold(0))
    script.do(f'let fcThing := {BOTTLE}', f'let fcFriend := fcThing.PlaceAtMe {form(MARKER)} 1', 'player.AuxVarSetRef "*FCSpot" fcFriend',
              number('look down', 'player.GetAngle X'),
              number('bottle in the hand', 'GetPlayerGrabbedRef == fcThing'),
              number('bottle above the feet', 'fcThing.GetPos Z - player.GetPos Z'))
    script.shot('bottle in hand')
    tap_grab(script, wait=1)
    script.do(*look_at(SPOT, EYES), wait=1)          # at once: the glass on the floor fades away in ten seconds
    script.shot('where the bottle broke')
    script.do(hold(0), wait=4)                       # until the dust has settled
    script.shot('the glass on the floor')
    # Nothing can be asked of a bottle that is gone.
    script.do(f'let fcThing := {BOTTLE}', 'let fcNumber := 1', 'if eval fcThing', ' let fcNumber := fcThing.GetDisabled', 'endif',
              number('bottle is broken', 'fcNumber'))
    script.do('player.SetAngle X 0')


def plan():
    script = Script('Play', MENU)
    script.do(f'coc {SALOON}', wait=JOURNEY)
    drink(script)
    script.do(f'player.MoveTo {form(PETE_REF)} 90 0 0', wait=JOURNEY)
    script.do(f'let fcThing := {form(PETE_REF)}', 'player.SetAngle Z (player.GetHeadingAngle fcThing + player.GetAngle Z)', wait=6)
    close_menu(script)                               # four strong drinks can make the player an addict, and the game says so
    script.shot('Easy Pete')
    script.do(f'let fcThing := {form(PETE_REF)}', 'fcThing.Activate player 1', wait=8)
    script.do(number('Easy Pete talks', f'GetActiveMenuMode == {TALK}'))
    script.shot('Easy Pete talks')
    script.do('CloseActiveMenu', wait=6)
    script.do(f'player.SetAngle Z {ROOM}', wait=6)      # a bottle lifted against the wall slips out of the hand
    lift_and_drop(script)
    script.do(f'ShowRecipeMenu {form(WORKBENCH)}', wait=8)
    close_menu(script, but=RECIPES_MENU)             # the game's own page about crafting can come first
    script.do(number('workbench opens', f'GetActiveMenuMode == {RECIPES_MENU}'))
    script.shot('workbench')
    script.finish()
    return script


def expect(numbers):
    """What a game with all three parts has to report."""
    faults = [f'no empty bottle from {name}' for name in DRINKS
              if numbers.get(f'{name} after', 0) != numbers.get(f'{name} before', 0) + 1]
    for name, value in {'Easy Pete talks': 1, 'workbench opens': 1, 'bottle in the hand': 1, 'bottle is broken': 1}.items():
        if numbers.get(name) != value:
            faults.append(f'{name}: {numbers.get(name, "no answer")}, not {value}')
    if numbers.get('bottle above the feet', 0) < HAND:
        faults.append('the bottle was not lifted')
    return faults


def mods():
    """Our own parts as built here, with the assets of the installed ones."""
    shutil.rmtree(MODS, ignore_errors=True)
    plugins = MODS/'Pete/NVSE/Plugins'
    plugins.mkdir(parents=True)
    shutil.copyfile(flat.ROOT/'build/easy-pete/NVSE/Plugins/FCEasyPeasy.dll', plugins/'FCEasyPeasy.dll')
    return {'Pete Part': MODS/'Pete', 'Bottles': flat.ROOT/'build/bottles', 'Recipes': RECIPE_MOD, 'Pete': PETE}


def home(target):
    """Apart from the other flat tests, and from the other game."""
    return flat.ROOT/f'work/flat-saloon-{target}'


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('target', choices=flat.MASTERS)
    a.add_argument('--minutes', type=float, default=5)
    a.add_argument('--keep', action='store_true', help='leave the pictures and the test folder')
    a = a.parse_args()
    flat.HOME = home(a.target)
    script = plan()
    try:
        numbers, faults = steps.play(a.target, mods(), ['Filthy Casual Glass.esp', RECIPES, ROBOT], [script],
                                     a.minutes, a.keep, logs=('FCBottles.log',))
    finally:
        shutil.rmtree(MODS, ignore_errors=True)
    faults += expect(numbers)
    print('faults:', faults or 'none')
    return not faults


if __name__ == '__main__':
    if sys.argv[1:] == ['clean']:
        for game in flat.MASTERS:
            flat.clean(home(game))
        sys.exit()
    sys.exit(0 if main() else 1)
