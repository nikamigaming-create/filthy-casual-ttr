"""Makes the mod: models, pictures, sounds, plugin file and the program, as one folder for Mod Organizer 2.

python build.py [folder]        without a folder: build/mod
python build.py pack            what players get, from build/mod: build/Astr0sFunhouse.zip
"""
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import models
import sounds
import voices
from solids import FOLDER, U
from wastes.crosscountry.records import children, group, rec, ref, sub
from wastes.plugin_records import body, fields, records

P = struct.pack
GAME = Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data/FalloutNV.esm')
PLUGIN, NAME = 'FCPinball.esp', "Astr0's Funhouse"
OWN = 1 << 24                                   # the plugin has one master
IN_SALOON, MCM_LIST, LAMP = (OWN | k for k in (0x801, 0x802, 0x803))       # the lamp is hung over each machine by plugin.cpp
# By model name. The numbers of older placements, sounds and high scores stay fixed.
MACHINES = {
    'Funhouse': (OWN | 0x800, 'FCPinballTable'),
    'NightHaul': (OWN | 0x806, 'FCPinballNightHaul'),
    'ScrapBoxers': (OWN | 0x807, 'FCPinballScrapBoxers'),
    'BottleRow': (OWN | 0x808, 'FCPinballBottleRow'),
}
FIRST_SOUND, FIRST_VOICE = OWN | 0x900, OWN | 0xA00
SALOON = 0x106185                               # GSProspectorSaloonInterior
PLACE, TURN = (52.0, -17.0, 3456.0), 0.0        # the free corner beside the pool table; the player looks north


def sound_record(form, name, file, near, far, quieter=0.0):
    """``near`` and ``far`` in game units, ``quieter`` in decibels."""
    shape = P('<BBbBIhBB5hhiii', round(near / 5), round(far / 100), 0, 0, 0, round(quieter * 100), 0, 0, 100, 50, 20, 5, 0, 60, 128, 0, 0)
    return rec('SOUN', form, sub('EDID', name) + sub('OBND', bytes(12)) + sub('FNAM', file) + sub('RNAM', b'\0') + sub('SNDD', shape))


def saloon():
    """The saloon as the game has it, with the first table in it."""
    raw = GAME.read_bytes()
    kept = next(list(fields(body(raw, flags, at, size))) for tag, form, flags, at, size, _ in records(raw, tops=(b'CELL',)) if tag == b'CELL' and form == SALOON)
    cell = rec('CELL', SALOON, b''.join(sub(tag.decode(), data) for tag, data in kept))
    ours = ref(IN_SALOON, MACHINES['Funhouse'][0], PLACE, TURN, persist=True)
    inside = group(SALOON, 6, group(SALOON, 8, ours))
    block, part = SALOON % 10, SALOON // 10 % 10
    return group('CELL', 0, group(block, 2, group(part, 3, cell + inside)))


def activator(made):
    """What the player uses: one machine, wherever it is put."""
    form, name = MACHINES[made.name]
    corners = [round(v * U) for corner in made.bounds for v in corner]
    return rec('ACTI', form, sub('EDID', name) + sub('OBND', P('<6h', *corners)) + sub('FULL', made.layout.NAME)
               + sub('MODL', f'{FOLDER}\\{made.name}.nif') + sub('XATO', 'Play'))


def plugin():
    lamp = rec('LIGH', LAMP, sub('EDID', 'FCPinballGlow') + sub('OBND', bytes(12)) + sub('DATA', P('<iI4BIffIf', -1, 150, 255, 176, 110, 0, 0, 1.0, 90.0, 0, 0.0)) + sub('FNAM', P('<f', 0.42)))
    # MCM lists the items of a form list of its own. This one only carries the name.
    page = rec('MISC', MCM_LIST, sub('EDID', 'FCPinballMCM') + sub('OBND', bytes(12)) + sub('FULL', NAME) + sub('DATA', P('<if', 0, 0.0)))
    heard = b''.join(sound_record(FIRST_SOUND + k, f'FCPinball{name}', f'fx\\{FOLDER}\\{name}.wav', 120, 1500, quiet(name)) for k, (name, _) in enumerate(sounds.SOUNDS))
    said = b''.join(sound_record(FIRST_VOICE + k, f'FCPinballSays{voice[0]}', voices.file(voice), 160, 1800) for k, voice in enumerate(voices.VOICES))
    data = b''.join((group('SOUN', 0, heard + said), group('ACTI', 0, b''.join(activator(models.machine_in(folder)) for folder in models.FOLDERS)), group('MISC', 0, page), group('LIGH', 0, lamp), saloon()))
    head = sub('HEDR', P('<fII', 1.34, count(data), 0xB00)) + sub('CNAM', 'Filthy Casuals') + sub('SNAM', f'{NAME}: pinball for the Prospector Saloon, and more machines wherever they are put') + sub('MAST', 'FalloutNV.esm') + sub('DATA', bytes(8))
    return rec('TES4', 0, head) + data


def quiet(name):
    """Sounds that come very often stay in the background."""
    return dict(FlipperUp=5, FlipperDown=9, Bumper=5, Sling=6, Target=4, Lane=6, Spinner=8, Engine=4, Horn=2, Roll1=14, Roll2=10, Wire=10, Shot=6, Laser=8, Knock=9, Swing=11, Clunk=6, Riser=6).get(name, 3)


def count(data):
    total, at = 0, 0
    while at < len(data):
        tag, size = struct.unpack_from('<4sI', data, at)
        total += 1
        if tag == b'GRUP':
            total += count(data[at + 24:at + size])
        at += size if tag == b'GRUP' else size + 24
    return total


def names_header():
    """The numbers of the forms, for the program."""
    numbers = {**{name: form for name, (form, _) in MACHINES.items()}, 'FirstSound': FIRST_SOUND, 'FirstVoice': FIRST_VOICE}
    text = ['// Made by build.py.', '#pragma once', '', 'namespace pinball::forms {', '', 'constexpr unsigned ' + ', '.join(f'{name} = 0x{form & 0xFFFFFF:X}' for name, form in numbers.items()) + ';', '',
            'enum class Voice { ' + ', '.join(v[0] for v in voices.VOICES) + ', Count };', '', '}', '']
    (HERE / 'forms.hpp').write_text('\n'.join(text), encoding='utf-8')


def pack():
    mod, file = HERE / 'build/mod', HERE / 'build/Astr0sFunhouse.zip'
    with zipfile.ZipFile(file, 'w', zipfile.ZIP_DEFLATED) as out:
        for part in sorted(p for p in mod.rglob('*') if p.is_file()):
            out.write(part, part.relative_to(mod).as_posix())
        out.write(HERE / 'install.txt', "Astr0's Funhouse - read me.txt")
    print('packed', file, f'{file.stat().st_size / 1e6:.1f} MB')


def main():
    if sys.argv[1:] == ['pack']:
        return pack()
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'build/mod'
    for old in ('meshes', 'textures', 'sound'):              # nothing of an earlier build stays in the mod
        shutil.rmtree(folder / old, ignore_errors=True)
    folder.mkdir(parents=True, exist_ok=True)
    names_header()
    drawing = subprocess.Popen([sys.executable, str(HERE / 'models.py'), str(folder)])
    heard = folder / 'sound/fx' / FOLDER.replace('\\', '/')
    heard.mkdir(parents=True, exist_ok=True)
    for name, make in sounds.SOUNDS:
        (heard / f'{name}.wav').write_bytes(sounds.wav(make()))
    (folder / PLUGIN).write_bytes(plugin())
    if drawing.wait():
        raise SystemExit('The models were not made')
    page = folder / 'NVSE/user_defined_functions/FilthyCasual/Pinball'
    page.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / 'McmPage.txt', page / 'McmPage.txt')
    if subprocess.run(['cmd', '/c', str(HERE / 'build.cmd')]).returncode:
        raise SystemExit('The program was not made')
    programs = folder / 'NVSE/Plugins'
    programs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / 'build/FCPinball.dll', programs / 'FCPinball.dll')
    (programs / 'FCPinball').mkdir(exist_ok=True)
    shutil.copyfile(HERE / 'build/FCPinballInput.dll', programs / 'FCPinball/FCPinballInput.dll')
    shutil.copyfile(HERE / 'FCPinballInput.json', programs / 'FCPinball/FCPinballInput.json')
    print('made', folder)


if __name__ == '__main__':
    main()
