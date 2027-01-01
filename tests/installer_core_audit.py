"""Verify the installed Core deliverable independently of the generator and catalog."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import posixpath
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from installer_independent import (QUICK, COMFORT, EXCLUDED, EXTRAS, MEDIA, LIBRARIES,
                                   exports, expected, matches, require)

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'outputs/Filthy Casuals TTWVR 1.3.1 - Core.zip'
RESULTS = ROOT / 'outputs/FC-Core-1.3.1'
EXPANDED = QUICK | {'MouthConsumption', 'ReloadMode', 'WeaponTutorial'}
OPTIONS = EXPANDED | COMFORT
NATIVE = {x for x in LIBRARIES if x.partition('/')[0] in {'Standard', 'FilthyMenu', 'FieldRuntime'}}
PIP = {'textures/pipboy3000/xbox/english/pipboyarm01.dds', 'textures/pipboy3000/xbox/pipboyarm01_n.dds',
       'textures/pipboy3000/pipboybtnglow01.dds'}
# The shard meshes reference these paths in Fallout - Textures and
# Fallout - Textures2. Never distribute copies of the game textures.
SHARD_TEXTURES = {
    'nukacola': ('junk/sodabottle01', 'junk/sodabottle01_n', 'junk/sodabottle01_m'),
    'sunset': ('junk/ssbottle_d', 'junk/ssbottle_n', 'junk/ssbottle_m'),
    'whiskey': ('liquorbottles/whiskeybottle01', 'liquorbottles/whiskeybottle01_n'),
    'scotch': ('liquorbottles/whiskeybottle02', 'liquorbottles/whiskeybottle01_n'),
}
SHARDS = {
    'meshes/filthycasual/glass/shards-' + bottle + '.nif':
    {'textures/clutter/' + path + '.dds' for path in paths} |
    {'textures/effects/shinybright_e.dds' if len(paths)==3 else 'textures/effects/shinydull_e.dds'}
    for bottle,paths in SHARD_TEXTURES.items()
}


def payload(z):
    members = defaultdict(dict)
    deps = defaultdict(set)
    libraries = set()
    for name in z.namelist():
        group, rel = name.split('/', 1)
        loc = rel.casefold()
        suffix = posixpath.splitext(loc)[1]
        require(group in expected(OPTIONS) | {'fomod'}, 'Unapproved root ' + name)
        require(loc and loc not in members[group] and not loc.startswith('/') and not set(loc) & set(':\\')
                and all(p not in ('', '.', '..') for p in loc.split('/')), 'Bad member ' + name)
        require(name in EXTRAS or suffix in (MEDIA - {'.esp','.ogg','.wav','.lip','.kf'}), 'File type ' + name)
        require(not any(stop in '/'+name.casefold() for stop in EXCLUDED), 'Local file ' + name)
        members[group][loc] = name
        blob = z.read(name)
        if suffix == '.dll':
            libraries.add(group + '/' + loc)
            syms = exports(blob)
            if loc.count('/') == 2:
                require({b'NVSEPlugin_Query', b'NVSEPlugin_Load'} <= syms, 'Missing NVSE exports ' + name)
            if loc.count('/') == 3 or group == 'FieldRuntime':
                require(b'xrNegotiateLoaderApiLayerInterface' in syms, 'Missing OpenXR entry point ' + name)
            if group == 'Standard':
                require(b'SC_ArcheryPose\0' not in blob, 'Wrong plugin variant')
        if suffix == '.json':
            obj = json.loads(blob)
            if isinstance(obj,dict) and 'api_layer' in obj:
                target = obj['api_layer']['library_path'].casefold().replace('\\','/')
                deps[group].add(posixpath.normpath(posixpath.join(posixpath.dirname(loc), target)))
        if suffix == '.nif':
            names = {s.decode().replace('\\','/').casefold() for s in
                     re.findall(rb'textures[\\/][a-zA-Z0-9_\\/. -]+\.dds', blob, re.I)}
            require(names, 'Missing texture references ' + name)
            if group=='Bottles' and loc in SHARDS:
                require(names==SHARDS[loc], 'Unexpected glass textures ' + name)
            else:
                deps[group].update(names - PIP)
    require(SHARDS.keys() <= members['Bottles'].keys(), 'Missing bottle mesh')
    retail=set().union(*SHARDS.values())
    require(all(retail.isdisjoint(files) for files in members.values()), 'Bundled game texture')
    require(libraries == NATIVE, 'Unexpected DLL set ' + str(libraries ^ NATIVE))
    require(set(members) == expected(OPTIONS) | {'fomod'}, 'Missing payload folder')
    for k in OPTIONS - {'Reference'}:
        require(f'nvse/plugins/filthyfield/{k.casefold()}.ini' in members[k], 'No switch for ' + k)
    for name in ('Readme/licenses/Filthy-Casuals-LICENSE.txt', 'GameInput/licenses/miniz-LICENSE.txt',
                 'ControllerRemapping/NVSE/Plugins/SeatedControls/Controls/LICENSE-MGS5VR.txt',
                 'ControllerRemapping/NVSE/Plugins/SeatedControls/Controls/LICENSE-webxr-controllers.md'):
        require(name in z.namelist() and len(z.read(name)) > 150, 'Missing notice ' + name)
    for group in expected(OPTIONS):
        for rel in members[group]:
            require(sum(rel in members[g] for g in expected(OPTIONS)) == 1, 'Conflicting file ' + rel)
    # A single checkbox is the smallest route that can need its dependencies.
    for item in sorted(OPTIONS):
        groups = expected({item})
        files = {rel for k in groups for rel in members[k]}
        for group in groups:
            require(deps[group] <= files, 'Broken references ' + item + ' ' + str(deps[group] - files))
    return members


def wizard(z, members):
    root = ET.fromstring(z.read('fomod/ModuleConfig.xml'))
    pages = root.findall('installSteps/installStep')
    require(len(pages)==4 and not root.findall('.//fileDependency')
            and not root.findall('.//file') and not root.findall('.//plugin/files'), 'Unexpected file rule')
    routes = pages[0].findall('optionalFileGroups/group/plugins/plugin')
    require([o.findtext('conditionFlags/flag') for o in routes] == ['quick','extended','custom']
            and [o.find('typeDescriptor/type').get('name') for o in routes] ==
            ['Recommended','Optional','Optional'], 'Wrong start screen')
    choices = []
    for page in pages[1:]:
        for route in ('quick','extended','custom'):
            require(matches(page.find('visible'),{'Route':route},{}) == (route == 'custom'), 'Visibility error')
        for opt in page.findall('optionalFileGroups/group/plugins/plugin'):
            k = opt.find('conditionFlags/flag')
            require(k.text == 'yes' and opt.find('typeDescriptor/type').get('name') == 'Optional', 'Checkbox')
            choices.append(k.attrib['name'])
    require(len(choices)==15 and set(choices)==OPTIONS, 'Wrong options')
    images = [root.find('moduleImage')] + root.findall('.//plugin/image')
    require(len(images) == len({a.attrib['path'] for a in images}) == 19, 'Art count')
    for img in images:
        require(z.read(img.attrib['path']).startswith(b'\x89PNG\r\n\x1a\n'), 'Missing preview')
    rules = [(p.find('dependencies'),p.findall('files/folder'))
             for p in root.findall('conditionalFileInstalls/patterns/pattern')]
    base = root.findall('requiredInstallFiles/folder')
    def select(route, requested):
        flags = {'Route':route, **dict.fromkeys(requested,'yes')}
        jobs = base + [f for test, files in rules if matches(test, flags, {}) for f in files]
        require(all(f.get('destination')=='' for f in jobs), 'Wrong install directory')
        folders = [f.get('source') for f in jobs]
        require(len(set(folders))==len(folders) and set(folders)==expected(
            {'quick':QUICK, 'extended':EXPANDED, 'custom':requested}[route]), 'Install mismatch '+str(requested))
        return tuple(sorted(folders))
    for route, count in [('quick',127),('extended',157)]:
        require(sum(len(members[k]) for k in select(route,set()))==count, 'Unexpected preset size')
    outcomes = {select('custom',{key for i,key in enumerate(choices) if mask & (1<<i)})
                for mask in range(1<<len(choices))}
    require(len(outcomes)==12352, 'Unexpected number of file sets')
    return len(outcomes)


def main():
    digest = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    require((RESULTS/'SHA256.txt').read_text().strip() == digest+'  '+ARCHIVE.name, 'Wrong checksum')
    with ZipFile(ARCHIVE) as z:
        inventory = payload(z)
        n = wizard(z,inventory)
    require(hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()==digest, 'Archive changed')
    print('Independent Core audit passed. 2 presets, 32768 custom selections,', n,
          'custom file sets, 4 x86 libraries and 19 images.', digest)


if __name__ == '__main__':
    main()
