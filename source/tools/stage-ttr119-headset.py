"""Stage the verified TTR and LOD archives, then prepare a separate MO2 profile."""

import argparse
import hashlib
import re
import shutil
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


MO2 = Path(r'D:\TTWVR\MO2')
BASE_MOD = 'TTWVR 1.1.9 - Native RT'
LOD_MOD = 'TTWVR LOD Medium'
WRIST_MOD = 'Filthy Casuals - 1.1.9 Wrist'
DATA_MOD = 'Filthy Casuals - 1.1.9 Legacy Data'
LEGACY_PROFILE = 'FC Flashlight Headset'
PROFILE = f'{LEGACY_PROFILE} 1.1.9'
LOD_PLUGIN = 'TTWVR LOD.esp'
BASE_SHA = '1370b1446621be455d96b7c57d60a337d1f0880d4cf9c3472a78df348d87db11'
LOD_SHA = 'c806822d4a10261e9f14a5f35758ba90eb4a2901fd8edc68a9de14b5569e0d8d'
TTR_DLL = 'NVSE/Plugins/TTWVR.dll'
TTR_SHA = '1cffc5d2387d9745cfb5fd52512071bb5b58533e39be7d79ca3a5813d876624d'
BASE_120_SHA = '19cbc89f2d70a3c825c1b2acc9d479c1a1efc953399dbd27c245ec1b87ae1418'
TTR_120_SHA = '31625212d1d9e9a70f427d18435bdc1cf38b7f7c6c5079795f9b21b3fdfc6950'
TTR_INI = 'NVSE/Plugins/TTWVR/TTWVR.ini'
WRIST_DLL = 'NVSE/Plugins/SeatedControls.dll'
LEGACY_DATA = (
    'Filthy Casual TTR - RC17 Release Candidate',
    'Filthy Casual TTR - RC18 Settings Test Override',
)
DISABLED = {
    'TTWVR', 'FC Flashlight - Native rendering', 'FC Play - Flashlight shadows',
    'FC Play - Arcade vehicles', 'FC Play - Holsters only',
    'Filthy Casuals - Wrist Category 1.1.7', 'FC Showcase options',
    'FC Showcase - Equipment and repair', *LEGACY_DATA,
}


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_lines(path):
    return path.read_text(encoding='utf-8-sig').splitlines()


def write_lines(path, lines):
    path.write_text(''.join(f'{line}\n' for line in lines), encoding='utf-8')


def remove_pending(path):
    if path.exists():
        if path.resolve() != path or path.parent not in {MO2 / 'mods', MO2 / 'profiles'}:
            raise ValueError(f'Unexpected pending directory {path}')
        shutil.rmtree(path)


def install(source, destination, expected_sha=None, configure=None):
    digest = sha256(source)
    if expected_sha and digest != expected_sha:
        raise ValueError(f'Unexpected SHA-256 for {source.name}: {digest}')
    marker = destination / '.fc-source-sha256'
    if destination.exists():
        if not marker.is_file() or marker.read_text().strip() != digest:
            raise FileExistsError(destination)
        if destination.name == BASE_MOD and sha256(destination / TTR_DLL) != TTR_SHA:
            raise ValueError('Installed TTR DLL changed after import')
        return
    stage = destination.with_name(destination.name + ' - pending')
    stage.mkdir()
    try:
        with ZipFile(source) as archive:
            seen = set()
            for entry in archive.infolist():
                name = entry.filename.rstrip('/')
                path = PurePosixPath(name)
                key = name.casefold()
                if (any(part in ('', '.', '..') or part.endswith(('.', ' '))
                        or Path(part).is_reserved() for part in name.split('/'))
                        or '\\' in name or ':' in name or key in seen):
                    raise ValueError(f'Unsafe archive path {name!r}')
                seen.add(key)
                if entry.is_dir():
                    continue
                target = stage.joinpath(*path.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as reader, target.open('xb') as writer:
                    shutil.copyfileobj(reader, writer, length=2**20)
        if configure:
            configure(stage)
        (stage / marker.name).write_text(digest + '\n', encoding='ascii')
        stage.rename(destination)
    finally:
        remove_pending(stage)


def configure_ttr(stage, expected=TTR_SHA):
    if sha256(stage / TTR_DLL) != expected:
        raise ValueError('Unexpected TTR DLL')
    ini = stage / TTR_INI
    options = {
        'Resolution': '100%', 'Upscaler': 'DLSS', 'Upscaler Level': 'Quality',
        'Ray Tracing': 'On', 'Fov Render': '100%', 'Frame Gen': 'Off',
    }
    lines = read_lines(ini)
    if not options.keys() <= {line.partition('=')[0] for line in lines}:
        raise ValueError('TTR INI is missing expected options')
    updated = []
    for line in lines:
        key = line.partition('=')[0]
        updated.append(f'{key}={options[key]}' if key in options else line)
    write_lines(ini, updated)


def prepare_profile(mods, profiles):
    destination = profiles / PROFILE
    stage = profiles / (PROFILE + ' - pending')
    data_stage = mods / (DATA_MOD + ' - pending')
    if (mods / DATA_MOD).exists() or destination.exists():
        raise FileExistsError('The upgraded profile or its legacy data already exists')
    if stage.exists() or data_stage.exists():
        raise FileExistsError('A pending upgraded profile is already present')
    try:
        data_stage.mkdir()
        for mod in LEGACY_DATA:
            for path in (mods / mod).iterdir():
                if path.name.lower() in {'meshes', 'textures'}:
                    shutil.copytree(path, data_stage / path.name.lower(), dirs_exist_ok=True)
                elif path.name == 'licenses' and path.is_dir():
                    shutil.copytree(path, data_stage / path.name, dirs_exist_ok=True)
                elif path.name in {'LICENSE', 'THIRD_PARTY.md'} and path.is_file():
                    shutil.copy2(path, data_stage / path.name)
                elif path.is_file() and path.suffix.lower() in {'.esp', '.esm'}:
                    shutil.copy2(path, data_stage / path.name)
        source = profiles / LEGACY_PROFILE
        shutil.copytree(source, stage)
        modlist = stage / 'modlist.txt'
        mods_to_add = [LOD_MOD, WRIST_MOD, BASE_MOD, DATA_MOD]
        previous = [line for line in read_lines(modlist) if line[1:] not in mods_to_add]
        comments = [line for line in previous if line.startswith('#')]
        enabled = [f'+{name}' for name in mods_to_add]
        other = ['-' + line[1:] if line.startswith('+') and line[1:] in DISABLED else line
                 for line in previous if not line.startswith('#')]
        write_lines(modlist, comments + enabled + other)
        for filename in ('plugins.txt', 'loadorder.txt'):
            path = stage / filename
            write_lines(path, [line for line in read_lines(path) if line != LOD_PLUGIN] + [LOD_PLUGIN])
        (mods / WRIST_MOD / WRIST_DLL).stat()
        (mods / LOD_MOD / LOD_PLUGIN).stat()
        (mods / BASE_MOD / TTR_DLL).stat()
        for plugin in read_lines(stage / 'plugins.txt'):
            if plugin.startswith(('Filthy Casual ', 'RobCo Eyebot')) and not (data_stage / plugin).is_file():
                raise ValueError(f'Missing legacy save dependency {plugin}')
        data_stage.rename(mods / DATA_MOD)
        stage.rename(destination)
    finally:
        for pending in (stage, data_stage):
            remove_pending(pending)


def select_profile():
    path = MO2 / 'ModOrganizer.ini'
    original = path.read_bytes()
    target = f'selected_profile=@ByteArray({PROFILE})'.encode('ascii')
    old = f'selected_profile=@ByteArray({LEGACY_PROFILE})'.encode('ascii')
    updated, count = re.subn(rb'(?m)^' + re.escape(old) + rb'(?=\r?$)', target, original)
    if count != 1:
        raise ValueError('MO2 no longer has the original headset profile selected')
    temp = path.with_name('ModOrganizer.ini.fc119.tmp')
    with temp.open('xb') as stream:
        stream.write(updated)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def stage_120(args):
    mods, profiles = MO2 / 'mods', MO2 / 'profiles'
    base, wrist = 'TTWVR 1.2', 'Filthy Casuals - 1.2 Wrist'
    raster = 'TTWVR 1.2 - Raster Settings'
    install(args.base, mods / base, BASE_120_SHA, lambda stage: configure_ttr(stage, TTR_120_SHA))
    if sha256(mods / base / TTR_DLL) != TTR_120_SHA:
        raise ValueError('Installed TTR 1.2 DLL differs from the release')
    install(args.lod, mods / LOD_MOD, LOD_SHA)
    install(args.wrist, mods / wrist)
    with ZipFile(args.wrist) as archive:
        if sha256(mods / wrist / WRIST_DLL) != hashlib.sha256(archive.read(WRIST_DLL)).hexdigest():
            raise ValueError('Installed wrist DLL differs from the selected package')
    if not (mods / raster).exists():
        stage = mods / (raster + ' - pending')
        stage.mkdir()
        try:
            source = read_lines(mods / base / TTR_INI)
            if source.count('Ray Tracing=On') != 1:
                raise ValueError('Expected the configured 1.2 RT setting')
            ini = stage / TTR_INI
            ini.parent.mkdir(parents=True)
            write_lines(ini, ['Ray Tracing=Off' if line == 'Ray Tracing=On' else line for line in source])
            stage.rename(mods / raster)
        finally:
            remove_pending(stage)
    for mode in ('RT', 'Raster'):
        name = f'{LEGACY_PROFILE} 1.2 {mode}'
        destination = profiles / name
        if destination.exists():
            print(f'Preserving existing profile {name}')
            continue
        stage = profiles / (name + ' - pending')
        stage.mkdir()
        try:
            shutil.copytree(profiles / PROFILE, stage, dirs_exist_ok=True)
            modlist = stage / 'modlist.txt'
            lines = read_lines(modlist)
            if lines.count('+' + BASE_MOD) != 1 or lines.count('+' + WRIST_MOD) != 1:
                raise ValueError('Expected the 1.1.9 headset profile as the source')
            replacements = {'+' + BASE_MOD: '+' + base, '+' + WRIST_MOD: '+' + wrist}
            lines = [replacements.get(line, line) for line in lines if line[1:] not in {base, wrist, raster}]
            lines.insert(lines.index('+' + base), ('+' if mode == 'Raster' else '-') + raster)
            write_lines(modlist, lines)
            stage.rename(destination)
        finally:
            remove_pending(stage)
        print(f'Staged {name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--lod', type=Path, required=True)
    parser.add_argument('--wrist', type=Path)
    parser.add_argument('--release120', action='store_true', help='Create 1.2 RT and raster profiles from the 1.1.9 headset profile')
    args = parser.parse_args()
    if args.release120:
        if not args.wrist:
            parser.error('--release120 requires the 1.2 wrist package')
        stage_120(args)
        return
    mods = MO2 / 'mods'
    install(args.base, mods / BASE_MOD, BASE_SHA, configure_ttr)
    install(args.lod, mods / LOD_MOD, LOD_SHA)
    print(f'Staged {BASE_MOD} and {LOD_MOD}', flush=True)
    if args.wrist:
        install(args.wrist, mods / WRIST_MOD)
        prepare_profile(mods, MO2 / 'profiles')
        select_profile()
        print(f'Selected {PROFILE}')


if __name__ == '__main__':
    main()
