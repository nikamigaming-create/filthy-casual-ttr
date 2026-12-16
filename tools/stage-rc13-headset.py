import argparse
import configparser
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import zipfile


repo = Path(r'D:\code\ttwvr-seated-controls')
mo = Path(r'D:\TTWVR\MO2')
profile = mo/'profiles/TTWVR - RC12 Fleet Test'
old_mod = 'Filthy Casual TTR - RC12 Fleet Candidate'
new_mod = 'Filthy Casual TTR - RC13 Fleet Candidate'
asset_mod = 'Filthy Casual Vehicles - Local Assets'
staged = mo/'mods'/new_mod
feature_ini = profile/'Fleet-Play.ini.features.ini'
feature_names = (
    'SeatedHeight WeaponWheel ConsumableWheel FingerGestures Sprint WorldPanels Hints '
    'ReloadMode SeatedPouch RecoveredMagazines WeaponTutorial MouthConsumption EmptyBottles '
    'GlassImpacts WristLight Driving Flight Riding Pool Workshop Command ControllerRemapping ControlsBook'
).split()
off = {'Hints', 'WristLight', 'Flight', 'Riding', 'Pool', 'Workshop', 'Command'}


def stage():
    archive = repo/'outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.13.zip'
    with zipfile.ZipFile(archive) as package:
        manifest = json.loads(package.read('manifest.json'))
        if manifest['version'] != '1.8.0-beta.4-rc.13':
            raise ValueError('Wrong candidate version')
        if b'FC_TEST_CONFIG' not in package.read('NVSE/Plugins/SeatedControls.dll'):
            raise ValueError('Expected profile-local configuration support')
        paths = {row['path'] for row in manifest['files']}
        if paths | {'manifest.json'} != set(package.namelist()):
            raise ValueError('Unexpected files in the candidate')
        for name in paths | {'manifest.json'}:
            path = PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts:
                raise ValueError(f'Unexpected package path {name}')
            dest = staged.joinpath(*path.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(package.read(name))
        for entry in manifest['files']:
            value = hashlib.sha256((staged/entry['path']).read_bytes()).hexdigest()
            if value != entry['sha256'].lower():
                raise ValueError(f"Package validation failed for {entry['path']}")


def select():
    ini = profile/'Fleet-Play.ini'
    if not ini.exists():
        plugins = mo/'mods'/old_mod/'NVSE/Plugins'
        preferences = mo/'overwrite/NVSE/Plugins/SeatedControls.ini'
        shutil.copy2(preferences if preferences.exists() else plugins/'SeatedControls.ini', ini)

    # Preserve comments and saved seat values while disabling the experimental
    # grip-pressure, smoothing, and optional walking overrides in this profile.
    options = {('Hands', 'CustomGrip'): False, ('Hands', 'Smoothing'): False,
               ('Hands', 'IndexFingers'): True, ('Walking', 'Enabled'): False,
               ('Walking', 'AutoWalk'): False}
    text = ini.read_text(encoding='utf-8-sig')
    for (section, key), value in sorted(options.items()):
        line = f'{key}={int(value)}\n'
        marker = re.compile(rf'(?ms)(^\[{section}\][^\n]*\n)(.*?)(?=^\[|\Z)')
        match = marker.search(text)
        if match is None:
            text += f'\n[{section}]\n{line}'
        else:
            body, found = re.subn(rf'(?m)^{key}[ \t]*=.*$', line.rstrip(), match[2])
            if not found:
                body = line + body
            text = text[:match.start(2)] + body + text[match.end(2):]
    ini.write_text(text, encoding='utf-8')
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.read(ini, encoding='utf-8')
    if any(config.getboolean(section,key) != value for (section,key),value in options.items()):
        raise ValueError('Controller defaults do not match the headset profile')
    if not feature_ini.exists():
        text = '[Setup]\nVersion=1\n[Features]\n'
        text += ''.join(f'{key}={int(key not in off)}\n' for key in feature_names)
        feature_ini.write_text(text, encoding='utf-8')

    mods = profile/'modlist.txt'
    lines = mods.read_text(encoding='utf-8-sig').splitlines()
    remove = {old_mod, new_mod, asset_mod, 'Improved Bullet Tracers - ESPless'}
    mods.write_text('\n'.join(['+'+new_mod, '+'+asset_mod, '-'+old_mod, '-Improved Bullet Tracers - ESPless'] +
                              [line for line in lines if line[1:] not in remove])+'\n', encoding='utf-8')

    launcher = repo/'Play All Cars Test.cmd'
    previous = launcher.read_text(encoding='utf-8')
    config = f'set "FC_TEST_CONFIG={ini}"'
    updated, count = re.subn(r'^set "FC_TEST_CONFIG=.*"$', lambda _: config, previous, flags=re.M)
    if count != 1:
        raise ValueError('Launcher profile configuration entry changed')
    launcher.write_text(updated, encoding='utf-8')
    print(feature_ini.read_text(encoding='utf-8'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--select', action='store_true')
    args = parser.parse_args()
    if args.select:
        select()
    else:
        stage()
