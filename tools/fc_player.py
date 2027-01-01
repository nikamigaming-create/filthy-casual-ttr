"""Produce the standalone VR Core installer from one reviewed, local playtest build and the bottles' newer parts.

No local-only directory or plugin is a packaging input. When the parent changes
review the selected payloads and notices again before updating REVIEWED.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from fc_catalog import MODS, MODES, QUICK, PAGES, Mod, folders, resolve
from fc_fomod import config, file_map, require, resolve_files, simulate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/Filthy Casuals TTWVR 1.3.1 - Core.zip'
REVIEW = ROOT / 'outputs/FC-Core-1.3.1'
REVIEWED = '02bd3f3acd8a8f4488c346c8868ca6ba3d6142995bb9bd0318c1b59bb505b55e'
TITLE = 'Filthy Casuals - Core - TTWVR 1.3.1'
EXPANDED = QUICK + ('MouthConsumption', 'ReloadMode', 'WeaponTutorial')
OPTIONS = EXPANDED + ('Height', 'Grip', 'Walking', 'Bottles')
ROUTES = {
    'quick': MODES['quick'],
    'extended': Mod('Expanded', 'Quick start plus eating and drinking by hand, a reload switch and manual reload guides. Keeps movement and height unchanged.', 'stack', 'HANDS ON'),
    'custom': Mod('Choose my modules', 'Pick by group. Shared files follow your choices. Select nothing for the install guide alone.', 'sliders', 'CUSTOM INSTALL'),
}
GUIDE = 'Readme/docs/Filthy-field-install.txt'
MANUAL = 'Reference/docs/Filthy-Casuals-1.3.1.md'
NORMAL = 'GameCore/textures/FilthyCasual/Book/flat_n.dds'
LICENSE = 'Readme/licenses/Filthy-Casuals-LICENSE.txt'
PLUGINS = ('FilthyMenu/NVSE/Plugins/FilthyCasualNativeSettings.dll', 'Standard/NVSE/Plugins/SeatedControls.dll', 'FieldRuntime/NVSE/Plugins/FilthyFieldComfort.dll')
SHARDS = tuple(f'Shards-{name}.nif' for name in ('NukaCola', 'Sunset', 'Whiskey', 'Scotch'))


def pages():
    result = []
    for page, sections in PAGES[:3]:
        items = []
        for label, choices in sections:
            keys = tuple(k for k in choices if k in OPTIONS)
            if 'ControlsBook' in choices:
                keys += ('Reference',)
            if keys:
                items.append((label, keys))
        if items:
            result.append((page, tuple(items)))
    seen = [k for _, groups in result for _, options in groups for k in options]
    require(sorted(seen) == sorted(OPTIONS) and len(set(seen)) == 15, 'Core catalog changed')
    require(resolve(OPTIONS) == set(OPTIONS) and not any(MODS[k].masters for k in OPTIONS), 'Unreviewed dependency')
    return tuple(result)


def choose(mode, checked=(), active=()):
    require(mode in ROUTES and set(checked) <= set(OPTIONS), 'Unknown Core option')
    return set({'quick': QUICK, 'extended': EXPANDED, 'custom': checked}[mode])


def newer():
    """What is newer here than in the reviewed archive: the three headset plugins and the glass of broken bottles.
    ``build.cmd core-release`` makes them, from sources that must not have changed since."""
    built = {path: ROOT/'build/core-release'/PurePosixPath(path).name for path in PLUGINS}
    require(all(p.is_file() for p in built.values()), 'Run build.cmd core-release first')
    oldest = min(p.stat().st_mtime for p in built.values())
    sources = [p for folder in (ROOT, ROOT/'comfort-vr', ROOT/'eyebot') for p in folder.iterdir()
               if p.suffix.lower() in {'.cpp', '.hpp', '.inl', '.def'}]
    late = [p.name for p in sources if p.stat().st_mtime > oldest]
    require(not late, 'Run build.cmd core-release again. Newer: ' + ', '.join(late[:6]))
    files = {path: p.read_bytes() for path, p in built.items()}
    for name in SHARDS:
        files['Bottles/meshes/FilthyCasual/Glass/'+name] = (ROOT/'build/bottle-shards/meshes/FilthyCasual/Glass'/name).read_bytes()
    return files


def assemble():
    from fc_panels import panel
    from installer import CONFIG, INFO
    from terminal_installer import OUT as parent
    allowed = folders(OPTIONS)
    with parent.open('rb') as source:
        require(hashlib.sha256(source.read()).hexdigest() == REVIEWED, 'Review the new input archive first')
        with ZipFile(source) as z:
            info = ET.fromstring(z.read(INFO))
            data = {n: z.read(n) for n in z.namelist() if n.partition('/')[0] in allowed}
    require(NORMAL not in data and LICENSE not in data and all(path in data for path in PLUGINS), 'Unexpected shared file')
    data.update(newer())
    data[NORMAL] = data['WeaponTutorial/textures/FilthyCasual/Tutorial/flat_n.dds']
    data[LICENSE] = data['Flashlight/LICENSE']
    info.find('Name').text = TITLE
    info.find('Version').text = '1.3.1'
    info.find('Description').text = 'Filthy Casuals for VR. Choose Quick start, Expanded or 15 individual options. Requires TTWVR 1.3.1.'
    data[INFO] = ET.tostring(info, encoding='utf-8', xml_declaration=True)
    data[CONFIG], panels = config((), {}, pages=pages(), modes=ROUTES, quick=QUICK,
                                  expanded=EXPANDED, title=TITLE)
    for name, params in panels.items():
        data[name] = panel(*params)
    data[GUIDE] = (ROOT/'docs/CORE-131.md').read_text('utf-8').replace('\n', '\r\n').encode('utf-8')
    controls = data[MANUAL].decode('utf-8').replace('\r\n', '\n')
    require('### Giving a squad an order' in controls, 'Review the new controls manual')
    first = controls.split('## First five minutes', 1)[1].split('### Giving a squad an order')[0]
    heading = '## Getting around FILTHY'
    current = (ROOT/'docs/CONTROLS-131.md').read_text('utf-8')
    first = first.split(heading, 1)[0] + heading + current.split(heading, 1)[1].split('### Giving a squad an order', 1)[0]
    reload_tip, = [line for line in controls.splitlines() if line.startswith('- **Reload guides**')]
    data[MANUAL] = ('# Filthy Casuals Core for TTWVR 1.3.1\n\n[Install guide](Filthy-field-install.txt)\n\n'
                    '## First five minutes' + first + '## Expanded or custom reloads\n\n' + reload_tip + '\n').encode('utf-8')
    return data


def verify(archive, data):
    from installer import CONFIG, SECRET
    with ZipFile(archive) as z:
        names = z.namelist()
        require(len(set(n.casefold() for n in names)) == len(names), 'Duplicate file')
        require(names == sorted(data), 'Unexpected Core file list')
        for name in names:
            p = PurePosixPath(name)
            require(not SECRET.search(name) and not p.is_absolute() and str(p) == name and
                    '..' not in p.parts and not set(name).intersection('\\:'), 'Unsafe path ' + name)
            require(p.suffix.lower() not in {'.esp', '.esm', '.esl', '.bsa', '.exe', '.pdb'}, 'Excluded ' + name)
            require(z.read(name) == data[name], 'Payload mismatch ' + name)
        require({PurePosixPath(n).name for n in names if n.lower().endswith('.dll')} == {
            'SeatedControls.dll', 'SeatedInput.dll', 'FilthyCasualNativeSettings.dll',
            'FilthyFieldComfort.dll'}, 'Native payload changed')
        doc = ET.fromstring(z.read(CONFIG))
    mapping = file_map(names)
    require(set(mapping) == folders(OPTIONS) | {'fomod'}, 'Unexpected root')
    # All possible selections are subsets. No duplicate destination can be
    # introduced by removing a folder from the full, collision-free mapping.
    resolve_files(mapping, folders(OPTIONS))
    def check(route, keys=()):
        selected, visible, checked = simulate(doc, route, keys, active_plugins=())
        require(selected == folders(choose(route, keys)), 'Wrong folders ' + str((route, keys)))
        require(checked == set(keys) and len(visible) == (4 if route == 'custom' else 1), 'Unreachable module')
        return tuple(sorted(selected))
    routes = {}
    for route, keys in [('quick', ()), ('extended', ()), ('custom', OPTIONS)]:
        disk = resolve_files(mapping, check(route, keys))
        routes[route] = {'files': len(disk), 'dlls': {p: hashlib.sha256(data[n]).hexdigest()
                          for p, n in sorted(disk.items()) if p.endswith('.dll')}}
        print(route, len(disk), 'files', len(routes[route]['dlls']), 'DLLs', flush=True)
    cases = 1 << len(OPTIONS)
    outputs = {check('custom', tuple(k for i, k in enumerate(OPTIONS) if mask & (1 << i)))
               for mask in range(cases)}
    return {'archive': OUT.name, 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
            'bytes': archive.stat().st_size, 'members': len(names), 'presetsAndAll': routes,
            'customSelections': cases, 'distinctCustomFileSets': len(outputs), 'options': OPTIONS,
            'ttwvr': '1.3.1', 'ttwvrSha256': '08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'}


def build(verify_only=False):
    data = assemble()
    temp = OUT.with_suffix('.pending')
    require(not temp.exists() and not temp.is_symlink() and not OUT.is_symlink(), 'Unsafe or busy output')
    if verify_only:
        receipt = verify(OUT, data)
    else:
        with temp.open('xb') as stream:
            try:
                with ZipFile(stream, 'w') as z:
                    for path in sorted(data):
                        info = ZipInfo(path, (2026, 1, 1, 0, 0, 0))
                        info.create_system = 0
                        info.external_attr = 32
                        z.writestr(info, data[path], ZIP_DEFLATED, compresslevel=5)
                stream.close()
                receipt = verify(temp, data)
                temp.replace(OUT)
            finally:
                stream.close()
                temp.unlink(missing_ok=True)
    require(REVIEW.resolve() == REVIEW, 'Linked output')
    REVIEW.mkdir(exist_ok=True)
    for name, content in [('Manifest.json', json.dumps(receipt, indent=2) + '\n'),
                          ('SHA256.txt', receipt['sha256'] + '  ' + OUT.name + '\n')]:
        target = REVIEW / name
        require(not target.is_symlink(), 'Linked receipt')
        if verify_only:
            require(target.read_text('utf-8') == content, 'Stale ' + name)
        else:
            target.write_text(content, encoding='utf-8', newline='\n')
    print(receipt['customSelections'], 'custom selections,', receipt['distinctCustomFileSets'],
          'distinct file sets,', receipt['members'], 'members, SHA-256', receipt['sha256'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--verify', action='store_true')
    build(cli.parse_args().verify)
