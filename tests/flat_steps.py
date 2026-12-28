"""Slow scripts for flat tests: steps that the game takes by itself, each at its own moment, with a picture after them."""
import re
import time
from dataclasses import dataclass, field
import flat_game as flat

LIST = 'RaceSexMenu/NOGLOW_BRANCH/RSM_Background'
BOX = 'MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_ButtonList/MM_Button'
RACE_KEY = 65                                # F7, the race part's own default
MENU, JOURNEY, MOMENT = 24, 24, 4            # steps until the main menu, a new place, and a change are ready


def form(number, plugin='FalloutNV.esm'):
    return f'(GetFormFromMod "{plugin}" "{number}")'


def function(name):
    return f'CompileScript "{flat.HERE}/{name}.txt"'


def number(name, value):
    """Writes one number into the report."""
    return f'Call ({function("Number")}) "{name}" ({value})'


@dataclass
class Script:
    name: str
    at: int
    steps: list = field(default_factory=list)

    def do(self, *lines, wait=MOMENT):
        self.steps.append((self.at, lines))
        self.at += wait

    def shot(self, name):
        self.do(f'Call ({function("Say")}) "{name}"', wait=2)

    def end(self, *lines):
        """The last step. The function is taken off the clock first, so that nothing is done twice."""
        self.do(flat.stop(self.name), *lines)

    def finish(self):
        self.end(f'WriteStringToFile "{flat.REPORT}" 1 "{flat.DONE}"', 'Console "qqq"')

    def text(self):
        count = f'*FC{self.name}'
        rows = ['float fcStep', 'float fcNumber', 'ref fcThing', 'ref fcFriend', 'begin function {}',
                f'let fcStep := 1 + player.AuxVarGetFlt "{count}"', f'player.AuxVarSetFlt "{count}" fcStep']
        for at, lines in self.steps:
            rows += [f'if fcStep == {at}', *(f' {line}' for line in lines), 'endif']
        return '\n'.join([*rows, 'end', ''])


SAY = f'''string_var fcName
float fcHealth
float fcScale
int fcMenu
int fcOut
ref fcRace
begin function {{fcName}}
 let fcRace := player.GetRace
 let fcMenu := GetActiveMenuMode
 let fcHealth := player.GetAV Health
 let fcScale := player.GetScale
 let fcOut := player.IsWeaponOut
 WriteStringToFile "{flat.REPORT}" 1 "%z | race %i menu %.0f health %.0f scale %.2f weapon out %.0f" fcName fcRace fcMenu fcHealth fcScale fcOut
end
'''
NUMBER = f'''string_var fcName
float fcValue
begin function {{fcName,fcValue}}
 WriteStringToFile "{flat.REPORT}" 1 "= %z %g" fcName fcValue
end
'''
# Presses the row or button that carries this text, wherever the game put it in its list.
PRESS = f'''string_var fcList
string_var fcLabel
int fcRow
int fcDone
string_var fcTile
string_var fcSaid
begin function {{fcList,fcLabel}}
 while fcRow < 200 && fcDone == 0
  let fcTile := fcList + ":" + $fcRow
  let fcSaid := GetUIString "$fcTile/string"
  if eval fcSaid == fcLabel
   let fcDone := 1 + ClickMenuButton "$fcTile" 1
  endif
  let fcRow += 1
 loop
 if fcDone != 2
  WriteStringToFile "{flat.REPORT}" 1 "FAULT no button %z" fcLabel
 endif
end
'''
FUNCTIONS = {'Say': SAY, 'Number': NUMBER, 'Press': PRESS}


def press(place, label):
    return f'Call ({function("Press")}) "{place}" "{label}"'


def change_race(script, look, *opening):
    """Through the game's own menu, as a player does it. ``opening``: the lines that bring the menu up.

    A race is chosen once, so the mark comes off first: each choice is that of a new character."""
    script.do('player.AuxVarErase "_FCRaceChosen"', *(opening or ('ShowRaceMenu',)), wait=8)
    script.shot(f'{look}: menu, first page')
    script.do(f'ClickMenuButton "{LIST}/RSM_next_button" 1')
    script.do(press(LIST+'/RSM_list_item', look))
    script.shot(f'{look}: menu, chosen')
    for page in ('face', 'hair', 'question'):
        script.do(f'ClickMenuButton "{LIST}/RSM_next_button" 1')
        script.shot(f'{look}: menu, {page}')
    script.do(press(BOX, 'Yes'), wait=8)


def both_views(script, name):
    script.do('ToggleFirstPerson 1')
    script.shot(name+', first person')
    script.do('ToggleFirstPerson 0')
    script.shot(name+', third person')


def watch(target, title, minutes, **environment):
    """One start of the game in a folder that is ready. Returns the numbers it reported and what went wrong."""
    numbers, faults = {}, []

    def told(line, count):
        print(f'  {time.strftime("%H:%M:%S")} {count:02} {line}', flush=True)
        if line.startswith('FAULT'):
            faults.append(line)
        elif line.startswith('= '):
            name, value = line[2:].rsplit(' ', 1)
            numbers[name] = float(value)
        else:
            flat.picture(flat.HOME/f'shots/{title}-{count:02}.png')
            if race := re.search(r'\| race (\w+) ', line):
                numbers['race'] = int(race[1], 16)
    if flat.DONE not in flat.play(target, minutes, told, **environment):
        faults.append('the game did not get to the end')
    return numbers, faults


def beginning(target, script):
    """What sets the first script going, as functions and starts. The plain game cannot leave its main menu with coc: it
    travels into the Mojave first."""
    if target == 'new-vegas':
        return flat.beginning(script.name, flat.TICKS)
    return {}, {'gr_test': flat.clock(script.name, flat.TICKS)}


def play(target, mods, plugins, scripts, minutes, keep, logs=(), starts=None):
    """One game with these mods and scripts, and what ``watch`` saw. The first script begins by itself, the others by
    ``starts``. ``logs``: files of the game's folder to show."""
    begin, first = beginning(target, scripts[0])
    functions = {**{s.name: s.text() for s in scripts}, **FUNCTIONS, **begin}
    try:
        flat.organizer(target, mods, plugins, functions, {**first, **(starts or {})})
        (flat.HOME/'shots').mkdir()
        seen = watch(target, target, minutes)
        for name in logs:
            path = flat.GAME/name
            print(f'--- {name}\n' + (path.read_text(errors='replace')[-3000:] if path.is_file() else 'absent'))
        return seen
    finally:
        if not keep:
            flat.clean(flat.HOME)
