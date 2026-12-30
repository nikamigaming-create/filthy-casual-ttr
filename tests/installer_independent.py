"""Offline black-box checks of the 1.3.1 terminal ZIP. No MO2, profile, or extraction.

Run python -B tests/installer_independent.py [path-to-zip]. The expected module
closures and TES4 master checks deliberately do not import the installer tools.
"""
import argparse
import hashlib
import itertools
import json
import posixpath
import struct
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

DEFAULT = Path(__file__).resolve().parents[1] / 'outputs/Filthy Casuals TTWVR 1.3.1 - Terminal.zip'
MODULES = set("""
Flashlight WeaponWheel ConsumableWheel MouthConsumption HolsterLayer FingerGestures
FilthyMenu ControllerRemapping WorldPanels ReloadMode WeaponTutorial ControlsBook
Height Grip Walking Bottles Recipes Pool SaloonNine EasyPeasy Archery GroundVehicles
VertibirdFlight CreatureRiding Settlements CityPlans FactionCompany TroopCommand
EyebotRecorder Reference Support
""".split())
QUICK = set('Flashlight WeaponWheel ConsumableWheel FingerGestures HolsterLayer FilthyMenu ControllerRemapping Reference'.split())
EXPANDED = MODULES - {'Height', 'Grip', 'Walking', 'WorldPanels', 'Support'}
VEHICLE = {'GroundVehicles', 'VertibirdFlight', 'CreatureRiding'}
COMFORT = {'Height', 'Grip', 'Walking', 'Bottles'}
PASSIVE = {'Reference', 'Recipes', 'Support', 'EasyPeasy'}
MENU = VEHICLE | set("""Flashlight WeaponWheel ConsumableWheel HolsterLayer ControllerRemapping ReloadMode
WeaponTutorial EyebotRecorder Settlements TroopCommand Pool Archery""".split())
PLUGINS = {
    'Archery': ['FCArchery.esp'], 'ControlsBook': ['Filthy Casual Controls Book.esp'],
    'CityPlans': ['Filthy City Plans.esp'], 'FactionCompany': ['Filthy Casual Faction Company.esp'],
    'EyebotRecorder': ['RobCo Eyebot.esp'], 'Recipes': ['Filthy Saloon Supplies.esp'],
    'EasyPeasy': ['FCEasyPeasy.esp'], 'SaloonNine': ['FCSaloonNine.esp'],
    'Pool': ['Filthy Casual Pool.esp', 'Filthy Casual Pool Equipment.esp', 'Filthy Sunny Stakes.esp'],
}
EXTERNAL = {
    'GroundVehicles': {'UmDrivingVIIIb.esp'},
    'VertibirdFlight': {'Player Vertibird.esm', 'Vertibird Player Home - pilot inside.esp'},
    'Pool': {'Pool Table Minigame.esp'}, 'SaloonNine': {'Pool Table Minigame.esp'},
    'TroopCommand': {'EnclaveCommanderNV.esm'}, 'Settlements': {'Wasteland Forts.esm'},
}
CORE = 'nvse/plugins/seatedcontrols.dll'
INPUT = 'nvse/plugins/seatedcontrols/seatedinput.dll'
POOL_ACTIVATE = 'nvse/user_defined_functions/minigames/pool/activate.txt'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def masters(data):
    """Read the first Fallout NV record, skipping all gameplay contents."""
    require(data[:4] == b'TES4', 'No TES4 header')
    index = 24
    end = index + struct.unpack_from('<I', data, 4)[0]
    require(end <= len(data), 'Truncated TES4 header')
    result = set()
    while index < end:
        name, size = struct.unpack_from('<4sH', data, index)
        index += 6
        if name == b'MAST':
            result.add(data[index:index+size].rstrip(b'\0').decode('cp1252'))
        index += size
    require(index == end and 'FalloutNV.esm' in result, 'Malformed TES4 masters')
    return result - {'FalloutNV.esm'}


def exports(data):
    """Read named PE32 exports without loading any bundled code."""
    pe = struct.unpack_from('<I', data, 60)[0]
    require(data[:2] == b'MZ' and data[pe:pe+6] == b'PE\0\0L\x01', 'Expected an x86 DLL')
    n = struct.unpack_from('<H', data, pe + 6)[0]
    start = pe + 24 + struct.unpack_from('<H', data, pe + 20)[0]
    sections = [struct.unpack_from('<III', data, start + 40*i + 12) for i in range(n)]

    def offset(address):
        return next(raw + address - base for base, size, raw in sections if base <= address < base + size)

    table = offset(struct.unpack_from('<I', data, pe + 24 + 96)[0])
    count, names = struct.unpack_from('<I4xI', data, table + 24)
    indices = struct.unpack_from(f'<{count}I', data, offset(names))
    return {data[i:data.index(b'\0', i)] for i in map(offset, indices)}


def expected(selected):
    out = selected | {'Readme'}
    if 'MouthConsumption' in out:
        out.add('ConsumableWheel')
    if 'SaloonNine' in out:
        out.add('Pool')
    if out & {'CityPlans', 'FactionCompany'}:
        out.add('Settlements')
    if out & MENU:
        out.add('FilthyMenu')
    if out & VEHICLE:
        out.add('VehicleRuntime')
    if out & {'Settlements', 'TroopCommand'}:
        out.add('FieldControllerArt')
    if out & COMFORT:
        out.add('FieldRuntime')
    if selected - PASSIVE - COMFORT:
        out.update({'GameCore', 'GameInput'})
        if 'Archery' not in out:
            out.add('Standard')
    return out


def matches(test, flags, states):
    if test.tag == 'flagDependency':
        return flags.get(test.attrib['flag'], '') == test.attrib['value']
    if test.tag == 'fileDependency':
        return states.get(test.attrib['file'], 'Missing') == test.attrib['state']
    require(test.tag in ('visible', 'dependencies') and len(test), 'Unknown or empty condition')
    reducer = {'And': all, 'Or': any}[test.get('operator', 'And')]
    return reducer(matches(child, flags, states) for child in test)


# Base only. Never infer a new executable or test asset from the
# contents of a local import tree. The Tour and the reader are separate.
LIBRARIES = {
    *(folder + '/' + item for folder in ('Archery','Standard') for item in (CORE,INPUT)),
    *(''.join((folder,'/nvse/plugins/',name,'.dll')) for folder,name in (
        ('EasyPeasy','fceasypeasy'),('FieldControllerArt','filthycasualenclave'),
        ('FieldRuntime','filthyfieldcomfort'),('FilthyMenu','filthycasualnativesettings'),
        ('Settlements','filthycasualsettlements'),('Support','000_filthycasualssupport'),
        ('Pool','filthycasualpool'),('Pool','filthycasualpool/filthycasualpoolinput'),
        ('VehicleRuntime','filthycasualvehicles'),
        ('VehicleRuntime','filthycasualvehicles/filthycasualvehiclesinput')))
}
MEDIA = {'.kf','.dds','.txt','.nif','.png','.ini','.lip','.ogg','.mesh','.lcd','.json',
         '.dll','.wav','.esp','.xml','.md'}
EXTRAS = {'ControllerRemapping/Configure Controls.cmd','ControllerRemapping/tools/controls-editor.html',
          'Flashlight/LICENSE'}
EXCLUDED = ('fcqa','fc private','fcworlds','fcfallout','fcthewaste','fcthelonghaul','thewaste/','thelonghaul/',
            'deadringers','fcplayableraces','filthycasual/races','buttercup','ummotorcycle','jean plane',
            'filthycasualpool/tour','filthycasual/qa/','items/fc41.dds','robco-filthy-qa-terminal.md','roadsidesites.txt',
            'prizecues','roadsidebikes','tabletour','table tour','robcofilthyqa','robco filthy qa',
            '/saves/','/private-playtest/','/fixtures/','/captures/','/logs/','/tests/')


def verify_payload(names):
    libs=set()
    esp=set()
    for name in names:
        folded=name.casefold()
        require(name in EXTRAS or posixpath.splitext(folded)[-1] in MEDIA,'Unexpected file type '+name)
        require(not any(word in '/'+folded for word in EXCLUDED),'Separate or QA-only file '+name)
        if folded.endswith('.dll'):libs.add(name.split('/',1)[0]+'/'+name.split('/',1)[1].casefold())
        if folded.endswith('.esp'):esp.add(folded)
    allowed={f'{group}/{member}'.casefold() for group,lst in PLUGINS.items() for member in lst}
    require(esp==allowed,'Changed TES4 content '+str(esp^allowed))
    require(libs==LIBRARIES,'Changed DLL inventory '+str(libs^LIBRARIES))


def audit(z):
    members = defaultdict(dict)
    seen = set()
    for name in z.namelist():
        if name.endswith('/'):
            continue
        require('\\' not in name and ':' not in name and all(
            part and part not in ('.', '..') and part == part.rstrip('. ') for part in name.split('/')
        ), f'Unsafe path {name}')
        require(name.casefold() not in seen, f'Duplicate archive path {name}')
        seen.add(name.casefold())
        folder, rel = name.split('/', 1)
        members[folder][rel.casefold()] = name
    verify_payload(z.namelist())
    doc = ET.fromstring(z.read('fomod/ModuleConfig.xml'))
    require('1.3.1' in doc.findtext('moduleName', ''), 'Unexpected installer version')
    pages = list(doc.find('installSteps'))
    require(pages[0].find('visible') is None, 'Loadout page must be visible on opening')
    routes = pages[0].findall('optionalFileGroups/group')
    require(len(routes) == 1 and routes[0].get('type') == 'SelectExactlyOne', 'No exclusive loadout')
    options = routes[0].findall('plugins/plugin')
    require([o.findtext('conditionFlags/flag') for o in options] == ['quick', 'extended', 'custom']
            and [o.find('typeDescriptor/type').get('name') for o in options] ==
            ['Recommended', 'Optional', 'Optional'], 'Quick start must be the only default')
    require(all(o.find('conditionFlags/flag').get('name') == 'Route' for o in options), 'Bad route flag')
    require(len(pages) == 8 and all(g.get('type') == 'SelectAny' for p in pages[1:]
            for g in p.findall('optionalFileGroups/group')), 'Unexpected custom pages or radio groups')
    choices = [(p, o, o.find('conditionFlags/flag')) for p in pages[1:]
               for o in p.findall('optionalFileGroups/group/plugins/plugin')]
    require(all(len(o.findall('conditionFlags/flag')) == int(p is not pages[-1]) for p, o, _ in choices)
            and all(len(o.findall('conditionFlags/flag')) == 1 for o in options), 'Unexpected second flag')
    keys = [f.get('name') for _, _, f in choices if f is not None]
    require(len(keys) == len(set(keys)) and set(keys) == MODULES | {'Roadmap'}, 'Missing or repeated options')
    require(not doc.findall('.//plugin/files') and not doc.findall('.//file'), 'Unchecked per-option copies')
    images = [doc.find('moduleImage')] + doc.findall('.//plugin/image')
    require(len(images) == len(choices) + 4 == len({i.attrib['path'] for i in images}), 'Missing option art')
    for image in images:
        path = image.attrib['path']
        art=z.read(path)
        require(art.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack_from('>II',art,16)==(1149,600),
                f'Invalid preview or aspect ratio {path}')

    needs = {key: set(EXTERNAL.get(key, ())) for key in MODULES}
    advertised = {(key, name.casefold()) for key, values in PLUGINS.items() for name in values}
    present = {(key, name) for key, paths in members.items() for name in paths if name.endswith(('.esp', '.esm'))}
    require(advertised == present, f'Unexpected plugin inventory {advertised ^ present}')
    for key, plugins in PLUGINS.items():
        for plugin in plugins:
            needs[key].update(masters(z.read(members[key][plugin.casefold()])))
    for key in MODULES - PASSIVE - {'SaloonNine'}:
        require(f'nvse/plugins/filthyfield/{key.lower()}.ini' in members[key], f'Missing marker for {key}')
    for key, paths in {
        'FilthyMenu': ['nvse/plugins/filthycasualnativesettings.dll'] +
            ['menus/prefabs/robcoeyebot/' + n + '.xml' for n in ('filthy_tab', 'full_filthy', 'wrist')],
        'GroundVehicles': ['nvse/user_defined_functions/filthycasual/vehicles/' + n + '.txt'
                           for n in ('startenginedrive', 'startengineidle', 'stopengine')],
        'VertibirdFlight': ['nvse/user_defined_functions/filthycasual/vehicles/flightseatlocks.txt'],
        'ControllerRemapping': ['configure controls.cmd', 'tools/controls-editor.html'],
        'Support': ['nvse/plugins/000_filthycasualssupport.dll'],
        'GameInput': ['nvse/plugins/seatedcontrols/seatedinput.json'],
        'FieldRuntime': ['nvse/plugins/filthyfield/fieldcomfort.json'],
        'VehicleRuntime': ['nvse/plugins/filthycasualvehicles/filthycasualvehiclesinput.json'],
        'Pool': ['nvse/plugins/filthycasualpool/filthycasualpoolinput.json'],
    }.items():
        for path in paths:
            require(path in members[key], f'{key} missing {path}')
    for folder, contents in members.items():
        for path, member in contents.items():
            if path.endswith('.json'):
                manifest = json.loads(z.read(member))
                layer = manifest.get('api_layer') if isinstance(manifest, dict) else None
                if layer:
                    target = posixpath.normpath(posixpath.join(
                        posixpath.dirname(path), layer['library_path'].replace('\\', '/').casefold()))
                    require((target == INPUT if folder == 'GameInput' else target in contents), f'Broken {member}')
            if path.endswith('.dll'):
                data = z.read(member)
                names = exports(data)
                if path.count('/') == 2:
                    require({b'NVSEPlugin_Query', b'NVSEPlugin_Load'} <= names, f'No xNVSE entry {member}')
                if path.count('/') == 3 or folder == 'FieldRuntime':
                    require(b'xrNegotiateLoaderApiLayerInterface' in names, f'No XR entry {member}')
                if path in (CORE, INPUT):
                    bow = folder == 'Archery'
                    require((b'SC_ArcheryPose\0' in data) == bow, f'Mixed archery build {member}')
                    if path == CORE:
                        require((b'SC_ArcheryPose' in names) == bow and b'1.3.1' in data, f'Wrong core {member}')

    base = doc.findall('requiredInstallFiles/folder')
    rules = [(p.find('dependencies'), list(p.find('files'))) for p in
             doc.findall('conditionalFileInstalls/patterns/pattern')]
    declared = [f.attrib['source'] for f in doc.iter('folder')]
    require(len(set(declared)) == len(declared), 'Duplicate folder rule')
    require(set(declared) == set(members) - {'fomod'}, 'Orphan payload or missing folder')
    checked = set()

    def run(route, requested, states, preview=False):
        flags = {'Route': route}
        if route != 'custom':  # Leave every hidden flag set as if Back retained all prior ticks.
            flags.update(dict.fromkeys(MODULES | {'Roadmap'}, 'yes'))
        visible = {pages[0]}
        eligible = {k for k in MODULES if all(states.get(m) == 'Active' for m in needs[k])}
        for page, option, flag in choices:
            if not matches(page.find('visible'), flags, states):
                continue
            visible.add(page)
            kind = option.find('typeDescriptor/type')
            if kind is None:
                branch = option.find('typeDescriptor/dependencyType')
                kind = next((p.find('type') for p in branch.findall('patterns/pattern')
                             if matches(p.find('dependencies'), flags, states)), branch.find('defaultType'))
            key = flag.get('name') if flag is not None else None
            want = 'Optional' if key in eligible or key == 'Roadmap' else 'NotUsable'
            require(kind.get('name') == want, f'Wrong usability for {key} with {states}')
            if want == 'Optional' and (key in requested or (key == 'Roadmap' and preview)):
                flags[key] = flag.text
        require(len(visible) == (7 + int(preview) if route == 'custom' else 1), f'Page leak on {route}')
        jobs = base + [f for test, files in rules if matches(test, flags, states) for f in files]
        sources = [job.attrib['source'] for job in jobs]
        selected = {'quick': QUICK, 'extended': EXPANDED, 'custom': requested}[route] & eligible
        want = expected(selected)
        require(len(sources) == len(set(sources)) and set(sources) == want,
                f'{route} {sorted(requested)} wrong folders {set(sources) ^ want} with {states}')
        token = frozenset(sources)
        if token in checked:
            return
        checked.add(token)
        disk = {}
        for job in jobs:
            source = job.attrib['source']
            require(job.tag == 'folder' and not job.get('destination') and members[source], f'Bad copy {source}')
            conflicts = disk.keys() & members[source].keys()
            require(not conflicts, f'Overwrites in {source}: {conflicts}')
            disk.update(members[source])
        if 'GameCore' in want:
            owner = 'Archery' if 'Archery' in want else 'Standard'
            for path in (CORE, INPUT):
                require(disk[path].startswith(owner + '/'), f'Wrong owner of {path}')
        require((POOL_ACTIVATE in disk) == ('Pool' in want), 'Missing or leaked table activation')

    all_on = dict.fromkeys(set().union(*needs.values()), 'Active')
    count = 0
    for size in range(4):
        for subset in itertools.combinations(sorted(MODULES), size):
            run('custom', set(subset), all_on)
            count += 1
    profiles = [all_on, {}, dict.fromkeys(all_on, 'Inactive')]
    for name in sorted(all_on):
        profiles.append({k: v for k, v in all_on.items() if k != name})
        profiles.append({**all_on, name: 'Inactive'})
    for states in profiles:
        for route in ('quick', 'extended', 'custom'):
            run(route, MODULES, states, preview=True)
            count += 1
    print(f'PASS {count} offline scenarios, {len(checked)} distinct copies, '
          f'{len(all_on)} master toggles, {len(images)} images. No MO2 or runtime check.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?', default=DEFAULT)
    archive = parser.parse_args().archive
    with archive.open('rb') as source:
        print(archive.name, hashlib.file_digest(source, 'sha256').hexdigest())
    with ZipFile(archive) as package:
        audit(package)
