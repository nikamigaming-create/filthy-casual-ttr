"""Slow scripts for flat tests: steps that the game takes by itself, each at its own moment, with a picture after them."""
import re
import subprocess
import time
from dataclasses import dataclass, field
from PIL import Image
import flat_game as flat

AWAY = (('iLocation X', 8000),)               # beside every screen, so that nobody clicks into the test
LIST = 'RaceSexMenu/NOGLOW_BRANCH/RSM_Background'
BOX = 'MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_ButtonList/MM_Button'
WISH = 'FCTestPicture.txt'                   # where the test asks the picture plugin for a picture
KEYS = 'FCTestKeys.txt'                      # where a script writes the key it holds and how the mouse moves
CAMERA = flat.ROOT/'build/test-picture'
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

    def functions(self):
        """The function that counts, and one for each step: a line that does not compile then spoils its own step only,
        and the game names it at the start."""
        count = f'*FC{self.name}'
        rows = ['float fcStep', 'begin function {}',
                f'let fcStep := 1 + player.AuxVarGetFlt "{count}"', f'player.AuxVarSetFlt "{count}" fcStep']
        steps = {}
        for at, lines in self.steps:
            name = f'{self.name}Step{at:04}'
            rows += [f'if fcStep == {at}', f' Call ({function(name)})', 'endif']
            steps[name] = '\n'.join(['float fcNumber', 'string_var fcText', 'ref fcThing', 'ref fcFriend', 'begin function {}', *lines, 'end', ''])
        return {self.name: '\n'.join([*rows, 'end', '']), **steps}


def written(scripts):
    """Every function that these scripts need, by name."""
    return {name: text for script in scripts for name, text in script.functions().items()} | FUNCTIONS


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
# Presses the row or button that carries this text, wherever the game put it in its list. The game puts a
# variable into a string only when the variable is all of it.
PRESS = f'''string_var fcList
string_var fcLabel
int fcRow
int fcDone
string_var fcTile
string_var fcText
string_var fcSaid
begin function {{fcList,fcLabel}}
 while fcRow < 200 && fcDone == 0
  let fcTile := fcList + ":" + $fcRow
  let fcText := fcTile + "/string"
  let fcSaid := GetUIString "$fcText"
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


def hold(key, up=0):
    """Holds one key of the keyboard, by its scan code. 0 lets go. ``up``: how far the mouse moves in every frame."""
    return f'WriteStringToFile "{KEYS}" 0 "{key} {up}"'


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


def compile_cpp(name, work, sources, *options):
    """One program or plugin with the project's own compiler settings."""
    command = ['cl', '/nologo', '/std:c++17', '/EHsc', '/W4', '/O2', '/MD', '/I.', '/Ithird_party/openxr/include/openxr',
               *sources, f'/Fo:{work/name}.obj', *options]
    run = subprocess.run(f'call "{flat.ROOT/"msvc32.cmd"}" && {subprocess.list2cmdline(map(str, command))}',
                         shell=True, cwd=flat.ROOT, capture_output=True, text=True, errors='replace')
    if run.returncode:
        print(f'{name}:\n{run.stdout}{run.stderr}')
    return run.returncode == 0


def camera():
    """The mod with the plugin that takes the pictures, built when its source is newer."""
    source, plugin = flat.ROOT/'tests/flat-picture.cpp', CAMERA/'NVSE/Plugins/FCTestPicture.dll'
    if not plugin.is_file() or plugin.stat().st_mtime < source.stat().st_mtime:
        work = CAMERA.with_name(CAMERA.name+'-obj')
        plugin.parent.mkdir(parents=True, exist_ok=True)
        work.mkdir(exist_ok=True)
        if not compile_cpp('flat-picture', work, [source], '/LD', f'/Fe:{plugin}', '/link', f'/IMPLIB:{work/"flat-picture.lib"}', 'dinput8.lib', 'dxguid.lib', 'user32.lib'):
            raise SystemExit('The picture plugin does not build')
    return CAMERA


def picture(path):
    """What the game itself has drawn, as a .png. What Windows shows of its window can be black."""
    wish, drawn = flat.GAME/WISH, path.with_suffix('.bmp')
    wish.write_text(str(drawn))
    end = time.time()+3
    while wish.exists() and time.time() < end:
        time.sleep(.05)
    wish.unlink(missing_ok=True)
    if not drawn.is_file():
        return False
    with Image.open(drawn) as shown:
        shown.convert('RGB').save(path)
    drawn.unlink()
    return True


def uncompiled():
    """The test's own functions that the game refused, with their text."""
    refused = re.findall(rf'Failed to precompile script file at .*{flat.HERE}.(\w+)\.txt', (flat.GAME/'nvse.log').read_text(errors='replace'))
    folder = flat.HOME/f'mods/Test/NVSE/user_defined_functions/{flat.HERE}'
    return [f'{name} does not compile: {(folder/name).with_suffix(".txt").read_text()}' for name in refused]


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
            if not picture(flat.HOME/f'shots/{title}-{count:02}.png'):
                faults.append(f'no picture {count:02}')
            if race := re.search(r'\| race (\w+) ', line):
                numbers['race'] = int(race[1], 16)
    if flat.DONE not in flat.play(target, minutes, told, **environment):
        faults.append('the game did not get to the end')
    faults += uncompiled()
    return numbers, faults


def beginning(target, script):
    """What sets the first script going, as functions and starts. The plain game cannot leave its main menu with coc: it
    travels into the Mojave first."""
    if target == 'new-vegas':
        # That beginning goes on closing every box, also the ones the script waits for. So its next turn never comes.
        script.steps.insert(0, (1, ['player.AuxVarSetFlt "*FCBeginEvery" 1000000']))
        return flat.beginning(script.name, flat.TICKS)
    return {}, {'gr_test': flat.clock(script.name, flat.TICKS)}


def play(target, mods, plugins, scripts, minutes, keep, logs=(), starts=None):
    """One game with these mods and scripts, and what ``watch`` saw. The first script begins by itself, the others by
    ``starts``. ``logs``: files of the game's folder to show."""
    begin, first = beginning(target, scripts[0])
    functions = {**written(scripts), **begin}
    try:
        flat.organizer(target, {**mods, 'Picture': camera()}, plugins, functions, {**first, **(starts or {})}, wishes=AWAY)
        (flat.HOME/'shots').mkdir()
        for name in (*logs, 'FCTestPicture.log'):
            (flat.GAME/name).unlink(missing_ok=True)     # what an earlier game wrote there says nothing about this one
        seen = watch(target, target, minutes)
        for name in (*logs, 'FCTestPicture.log'):
            path = flat.GAME/name
            print(f'--- {name}\n' + (path.read_text(errors='replace')[-3000:] if path.is_file() else 'absent'))
        return seen
    finally:
        if not keep:
            flat.clean(flat.HOME)
