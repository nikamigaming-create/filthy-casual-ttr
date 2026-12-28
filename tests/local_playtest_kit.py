"""Assemble the exact, single-player *local* QA stack on this PC.

Run after current_set.py. Inputs are fixed to already-built private artifacts,
never an installed user profile. No saves, personal settings, automation
commands or XR runtime are taken from the simulator. Do not upload the kit.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import current_set
from installer_independent import MODULES, expected, masters
from installer_loadout import ORDER, correct_order
from qa_terminal_report import ROOT, OUT, read, need, sha
sys.path.insert(0,str(ROOT/'tools'))
import roadside_bikes
from fc_catalog import MASTER_SET

KIT = OUT/'Filthy Casuals TTWVR 1.3.1 - LOCAL ONLY.zip'
RECEIPT = OUT/'Local-install.json'
LIVE = OUT/'Local-match.json'
STAGED = ROOT/'work/package-qa'
MATCHED = ROOT/'outputs/FC-1.3.1-Review/mo2-receipt.json'
REPLACE = {
    'Filthy Sunny Stakes.esp',
    'NVSE/Plugins/FilthyCasualPool.dll',
    'NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.dll',
    'NVSE/user_defined_functions/Minigames/Pool/Activate.txt',
    *('NVSE/user_defined_functions/FilthyCasualPool/'+s+'.txt' for s in
      ('Close','EquipmentReturn','Init','ReleaseSunny','Start','SunnyTick','SunnyTopic','TableId','Tick'))
}
PROBES = {'FCQAPoolTrace.txt','FCQAFlightSeat.txt','FCQACountPiece.txt','FCQANearPiece.txt'}


def digest(blob):
    return sha256(blob).hexdigest()


def inputs():
    roadside_bikes.verify_install()
    need(roadside_bikes.audit_bodies()==32, 'Wrong set of local bikes')
    bound = read(current_set.DEST)
    need(json.loads(json.dumps(current_set.build())) == bound, 'Different build or missing local files')
    archives = {k: ROOT/v['file'] for k,v in bound['packages'].items()}
    review = read(MATCHED)
    need(review['archive']==bound['packages']['archive']['sha256'] and
         review['tests']['all']['files']==940 and all(not review['tests']['all'][k]
              for k in ('missing','extra','changed')), 'Verify full Custom in MO2 first')
    approved = expected(MODULES)
    files = {}
    originals = {}
    for group in bound['privateStack']:
        overrides = {'archive':set(),'powered':REPLACE,'bikeRecipe':{roadside_bikes.DLL},'reader':set()}[group]
        package = archives[group]
        if group == 'bikeRecipe':
            local = package.with_suffix('')
            inventory = read(package)['files']
            layer = {n:(local/n).read_bytes() for n in inventory}
            need({n:digest(v) for n,v in layer.items()}==inventory,'Motorcycle import changed')
        else:
            with ZipFile(package) as z:
                if group=='archive':
                    layer={n.split('/',1)[1]:z.read(n) for n in z.namelist() if n.split('/',1)[0] in approved}
                    need(len(layer)==940, 'Wrong full Custom selection')
                else:
                    layer={n:z.read(n) for n in z.namelist()}
                    need(len(layer)==len(z.namelist()), 'Duplicate file')
        need(sha(package)==bound['packages'][group]['sha256'],'Input changed while packing')
        need(set(files).intersection(layer)==overrides,'Review overlay conflicts',group)
        for name,blob in layer.items():
            p=PurePosixPath(name)
            need(not p.is_absolute() and p.as_posix()==name and '..' not in p.parts and
                 not set(name).intersection(':\\') and name and not name.endswith('/') and
                 p.suffix.casefold() not in {'.exe','.pdb','.log','.fos','.nvse','.dmp','.bat','.bsa'} and
                 not p.name.casefold().startswith('fcqa') and
                 originals.get(name.casefold(),name)==name, 'Unexpected file',name)
            originals[name.casefold()]=name
            files[name]=blob
    need(len(files)==1189 and len(files)==len(originals),'Review component file count')
    plugins = {n.casefold():n for n in files if n.casefold().endswith('.esp')}
    need(set(plugins)==set(ORDER), 'Wrong plugin order or set')
    runtime = {PurePosixPath(n).name.casefold():digest(blob) for n,blob in files.items()
               if n.casefold().endswith('.dll')}
    need(len(runtime)==13 and runtime=={n:h for n,h in bound['simulatedModules'].items()
                        if n not in {'bvr_xrsim32.dll','ttwvr.dll'}},'Different native modules')
    needs = set(MASTER_SET) | {'FalloutNV.esm'}
    for n in plugins.values():
        needs.update(masters(files[n]))
    deps=sorted({n for n in needs if n.casefold() not in plugins},key=str.casefold)
    return files, dict(scope='Local personal VR playtest only. Do not distribute or commit.',
          loadout=sha(current_set.DEST), game=bound['game'], inputs=bound['packages'],
          order=[plugins[k] for k in ORDER], prerequisites=deps, native=runtime,
          members=len(files), roots=sorted({n.split('/')[0] for n in files if '/' in n}),
          manifest=digest(json.dumps({n:digest(v) for n,v in files.items()},sort_keys=True).encode()))


def pack(path,files):
    with ZipFile(path,'x') as z:
        for name,data in sorted(files.items()):
            minute=ORDER.index(name.casefold())*2 if name.casefold() in ORDER else 0
            info=ZipInfo(name, (2026,1,1,0,minute,0))
            info.create_system=0
            info.external_attr=32
            z.writestr(info,data,ZIP_DEFLATED,compresslevel=5)


def verify(path,files):
    with ZipFile(path) as z:
        need(z.namelist()==sorted(files),'Different local file list')
        for k,v in files.items():
            need(z.read(k)==v, 'Local archive mismatch',k)


def stage_private(mod, env):
    """Install directly from the flat ZIP before adding private test probes."""
    need(mod == STAGED/'mods/FC Private Playtest' and mod.resolve() == mod and mod.is_dir()
         and not any(mod.iterdir()) and env.get('FC_QA_PRIVATE_VFS') == '1'
         and env.get('FC_QA_ROUTE') == 'all' and env.get('FC_TOUR_POWERED') == '1'
         and not any(env.get(k) for k in ('FC_QA_PAIR_131', 'FC_QA_PLAYER', 'FC_QA_CHOICES')),
         'Use an empty private single-player test mod')
    contents, receipt = inputs()
    receipt.update(sha256=sha(KIT), length=KIT.stat().st_size)
    need(KIT.resolve() == KIT and receipt == read(RECEIPT) and
         env.get('FC_QA_LOCAL_KIT') == receipt['sha256'] and
         all(env.get(k) == receipt['inputs'][layer]['sha256'] for k, layer in [
             ('FC_QA_EXPECTED_ARCHIVE', 'archive'), ('FC_TOUR_QA', 'powered'),
             ('FC_QA_TERMINAL', 'reader'), ('FC_BIKE_QA', 'bikeRecipe')]),
         'Different private stack')
    need(sum(map(len, contents.values())) < 350 * 1024**2, 'Unexpected kit size')
    with ZipFile(KIT) as z:
        need(z.namelist() == sorted(contents), 'Unexpected archive entries')
        for name, expected in contents.items():
            target = mod/name
            need(target.resolve() == target and mod in target.parents and not target.exists(),
                 'Unsafe target', name)
            target.parent.mkdir(parents=True, exist_ok=True)
            data = z.read(name)
            need(data == expected, 'Wrong content', name)
            with target.open('xb') as f:
                f.write(data)
    return receipt['order'][-2:]


def compare_live(files,receipt,update=None):
    active = STAGED/'live.json'
    live = read(active)
    bound = read(current_set.DEST)
    expected=dict(bound['simulatedModules'])
    if update is not None:
        from guest_update import NAME, DLL, validate
        need(validate(receipt)==update and live.get('challenge')==update['sha256'] and
             digest(files[DLL])==update['after'] and expected[NAME]==update['before'],'Wrong challenge update')
        expected[NAME]=update['after']
    else:
        need('challenge' not in live,'Use guest_update.py for the patched loadout')
    need(all(live.get(k)==v for k,v in bound['game'].items()) and
         all(live.get(k)==bound['packages'][v]['sha256'] for k,v in
           [('archive','archive'),('reader','reader'),('tour','powered'),('bikes','bikeRecipe')])
         and live['modules']==expected and live['route']=='all' and not live['compact']
         and live.get('kit') == receipt['sha256']
         and correct_order(live['plugins']) and len(live['plugins'])==len(ORDER), 'Need full private game')
    state = ROOT/'work/private-playtest/state.json'
    from installer_take import read as read_frame
    first = read_frame(state)
    mod = STAGED/'mods/FC Private Playtest'
    need(mod.resolve()==mod and mod.is_dir(),'Use only the private mod')
    on_disk = {}
    for p in mod.rglob('*'):
        need(p.resolve()==p,'Link in staged game')
        if p.is_file():
            key=p.relative_to(mod).as_posix().casefold()
            need(key not in on_disk,'Duplicate staged file')
            on_disk[key]=p
    for p,v in files.items():
        disk=on_disk.pop(p.casefold(),None)
        need(disk and disk.read_bytes()==v,'Different staged bytes',p)
    for filename in PROBES:
        path=on_disk.pop(('NVSE/user_defined_functions/'+filename).casefold(),None)
        need(path and sha(path)==sha(ROOT/'tests/fixtures'/filename),'Different simulator probe',filename)
    # private-playtest.py creates one temporary render override for the
    # simulator. Verify the exact transformation and never copy it into the kit.
    import ttr_release
    ini = 'NVSE/Plugins/TTWVR/TTWVR.ini'
    override = on_disk.pop(ini.casefold(), None)
    config = (ttr_release.DLL.parent/'TTWVR/TTWVR.ini').read_bytes()
    config = config.replace(b'Resolution=150%', b'Resolution=100%').replace(b'Upscaler=DLSS', b'Upscaler=Off')
    config = config.replace(b'Frame Gen=On', b'Frame Gen=Off').replace(b'Fov Render=75%', b'Fov Render=100%')
    config += b'\r\n[DLSS]\r\nbEnabled=0\r\n'
    need(override and override.read_bytes()==config and live['frameSize']==[1032,1104]
         and ini not in files, 'Unexpected simulator settings')
    need(not on_disk,'Unexpected files in live mod',list(on_disk)[:4])
    last = read_frame(state)
    need(read(active)==live and first['pid']==live['pid']==last['pid'] and last['frame']>first['frame'],
         'Game stopped or changed during comparison')
    return dict(game=receipt['game'],archive=receipt['sha256'],files=len(files),
                native=receipt['native'],plugins=receipt['order'],pid=live['pid'],
                source='Local ZIP',frames=[first['frame'],last['frame']],omittedRenderOverride=ini,omittedTestFiles=sorted(PROBES))


def write(path,data):
    temp=path.with_suffix('.pending.json')
    need(temp.resolve()==temp and path.resolve()==path and not temp.exists(),'Busy output')
    try:
        temp.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--build',action='store_true')
    mode.add_argument('--live',action='store_true')
    args=cli.parse_args()
    files,receipt=inputs()
    temp=KIT.with_suffix('.pending')
    need(KIT.resolve()==KIT and temp.resolve()==temp and not temp.exists(),'Unexpected or busy output')
    if args.build:
        if KIT.exists():
            need(RECEIPT.exists() and read(RECEIPT)['sha256']==sha(KIT), 'Preserve unrecognized ZIP')
        try:
            pack(temp,files)
            verify(temp,files)
            receipt.update(sha256=sha(temp),length=temp.stat().st_size)
            temp.replace(KIT)
            write(RECEIPT,receipt)
        finally:
            temp.unlink(missing_ok=True)
    else:
        verify(KIT,files)
        receipt.update(sha256=sha(KIT),length=KIT.stat().st_size)
        need(receipt==read(RECEIPT),'Local receipt changed')
        if args.live:
            result=compare_live(files,receipt)
            write(LIVE,result)
            print('Matched in-game',result['pid'],result['frames'])
    print('Local kit',receipt['members'],'files',len(ORDER),'plugins',receipt['length'],'bytes',receipt['sha256'])


if __name__=='__main__':
    main()
