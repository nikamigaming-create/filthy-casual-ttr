import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile


repo = Path(r'D:\code\ttwvr-seated-controls')
mo = Path(r'D:\TTWVR\MO2')
source = mo / 'profiles/TTWVR - Filthy Casuals Vehicle Test'
profile = mo / 'profiles/TTWVR - RC12 Fleet Test'
mod_name = 'Filthy Casual TTR - RC12 Fleet Candidate'
mod = mo / 'mods' / mod_name
archive = repo / 'outputs/Filthy-Casual-TTR-1.8.0-beta.4-rc.12.zip'
host = 'TTWVR 1.1.7 - Compatibility Test'
save_name = 'FC_All_Cars_RC12'


def install_candidate():
    with zipfile.ZipFile(archive) as package:
        manifest = json.loads(package.read('manifest.json'))
        if manifest['version'] != '1.8.0-beta.4-rc.12':
            raise ValueError('Wrong candidate version')
        for name in package.namelist():
            relative = PurePosixPath(name)
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError(f'Unexpected package path {name}')
            destination = mod.joinpath(*relative.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(package.read(name))
        for item in manifest['files']:
            if hashlib.sha256((mod/item['path']).read_bytes()).hexdigest() != item['sha256'].lower():
                raise ValueError(f"Checksum mismatch for {item['path']}")


def prepare_profile():
    profile.mkdir(exist_ok=True)
    for name in ('Fallout.ini', 'FalloutPrefs.ini', 'FalloutCustom.ini', 'archives.txt',
                 'settings.ini', 'savepath.ini', 'plugins.txt', 'loadorder.txt'):
        if (source/name).is_file() and not (profile/name).exists():
            shutil.copy2(source/name, profile/name)
    source_lines = (source/'modlist.txt').read_text(encoding='utf-8-sig').splitlines()
    isolated = {mod_name, host}
    disabled = {'Filthy Casual TTR', 'TTWVR - Local Graphics', 'Filthy Casual Vehicles - Local Assets'}
    lines = [('-'+line[1:] if line.startswith('+') and line[1:] in disabled else line)
             for line in source_lines if line[1:] not in isolated]
    (profile/'modlist.txt').write_text('\n'.join(['+'+mod_name, '+'+host]+lines)+'\n', encoding='utf-8')


def copy_verified_save():
    qa = mo/'profiles/TTWVR - Addon QA/saves'
    saves = profile/'saves'
    saves.mkdir(exist_ok=True)
    pair = [qa/(save_name + ext) for ext in ('.fos', '.nvse')]
    if not all(path.is_file() and path.stat().st_size for path in pair):
        raise ValueError('Verified fleet save or NVSE companion file is missing')
    for path in pair:
        target = saves/path.name
        shutil.copy2(path, target)
        if hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(path.read_bytes()).digest():
            raise ValueError(f'Save copy verification failed for {path.name}')
    print(f'Installed {save_name} in {profile}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--save-only', action='store_true')
    args = parser.parse_args()
    if args.save_only:
        copy_verified_save()
    else:
        install_candidate()
        prepare_profile()
