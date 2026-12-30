"""Set up or play the Core ZIP in outputs, every module on, in a Mod Organizer profile of its own.

    python -B tools/core_headset.py --install     with Mod Organizer closed; keeps the saves of an earlier one
    python -B tests/make-core-saves.py            the two test saves
    python -B tools/core_headset.py --play        in the headset

Every start compares the installed files with the ZIP first, so that what is tested is what people will download.
"""
import hashlib
import shutil
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import regular_flashlight as headset
from fc_fomod import CONFIG, file_map, resolve_files, simulate
from fc_player import OPTIONS, OUT
from regular_flashlight import mo, require

NAME = 'FC Core Playtest 1.3.1'
CANDIDATE = 'e8d36cda6e6423c639e249385b56c8b260e28fa204ca3ba268879921309c36e7'     # the next download, with smashing bottles
MOD, PROFILE = mo/'mods'/NAME, mo/'profiles'/NAME
SAVES = ('FC_Core_Day', 'FC_Core_Night')
MADE_BY_ORGANIZER = {'meta.ini'}


def candidate_files():
    """The files that the installer gives for these choices, by their place in the mod. Windows does not tell case apart."""
    require(hashlib.sha256(OUT.read_bytes()).hexdigest() == CANDIDATE, 'This is not the Core ZIP to be tested')
    with ZipFile(OUT) as archive:
        folders, _, ticked = simulate(ET.fromstring(archive.read(CONFIG)), 'custom', OPTIONS, active_plugins=())
        require(ticked == set(OPTIONS), 'The installer does not offer these choices')
        members = resolve_files(file_map(archive.namelist()), folders)
        return {name.split('/', 1)[1].casefold(): archive.read(name) for name in members.values()}


def install():
    """The flashlight's profile has the clean load order that Core asks for. Only the mod and the saves differ."""
    files = candidate_files()
    shutil.rmtree(MOD, ignore_errors=True)
    for place, data in files.items():
        path = MOD/place
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if PROFILE.exists():
        return
    (PROFILE/'saves').mkdir(parents=True)
    for source in headset.profile.iterdir():
        if source.is_file():
            shutil.copyfile(source, PROFILE/source.name)
    order = (PROFILE/'modlist.txt').read_text('utf-8').splitlines()
    require(order.count('+'+headset.name) == 1, 'Review the flashlight profile')
    at = order.index('+'+headset.name)
    order[at:at+1] = ['+'+NAME, '-'+headset.name]
    (PROFILE/'modlist.txt').write_bytes(('\r\n'.join(order)+'\r\n').encode('utf-8'))


def check():
    wanted = candidate_files()
    found = {path.relative_to(MOD).as_posix().casefold(): path for path in MOD.rglob('*') if path.is_file()}
    require(found.keys()-MADE_BY_ORGANIZER == wanted.keys(), 'Installed files are missing or added')
    changed = [place for place, data in wanted.items() if found[place].read_bytes() != data]
    require(not changed, f'Changed since the install: {changed}')
    enabled = [row[1:] for row in (PROFILE/'modlist.txt').read_text('utf-8').splitlines() if row.startswith('+')]
    require(enabled[0] == NAME and not any(mod.startswith(('FC ', 'Filthy')) for mod in enabled[1:]),
            f'Another Filthy Casuals mod is on: {enabled}')
    print(len(wanted), 'files match the Core ZIP.')
    headset.check(NAME, SAVES[0])


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        install()
    check()
    if sys.argv[1:] == ['--play']:
        require(all((PROFILE/'saves'/f'{save}.{kind}').is_file() for save in SAVES for kind in ('fos', 'nvse')),
                'The test saves are missing. Run tests/make-core-saves.py')
        sys.exit(headset.play(NAME))
