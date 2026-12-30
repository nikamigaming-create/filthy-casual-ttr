"""Stage or validate the separate, versioned local headset slot."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
qa = runpy.run_path(str(root/'tests/private-playtest.py'))
import ttr_release as ttr_host
mo = qa['mo']
name = 'FC Headset Test'+ttr_host.SUFFIX
profile = mo/'profiles'/name
mod = mo/'mods'/name
marker = '.fc-headset-candidate'
runtime = Path('C:/Program Files/Virtual Desktop Streamer/OpenXR/virtualdesktop-openxr-32.json')
host = ttr_host.DLL
extras = ['FC Private House.esp', 'FC Private Vault.esp', 'Filthy Casual Buttercup.esp', 'FC Jean Plane.esp', qa['glass_esp']]
plugins = mod/'NVSE/Plugins'
manifest = mod/marker
guide_files = {'meshes/FilthyCasual/wheel-guide.nif','textures/FilthyCasual/wheel-guide.dds'}
blueprints = 'NVSE/user_defined_functions/FilthyCasual/City/Blueprints.txt'
local_settings = ('SeatedControls.ini','SeatedControls.ini.features.ini',
                  'FilthyField/Height.ini','FilthyField/Grip.ini','FilthyField/Walking.ini')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def preflight():
    require(digest(host)==ttr_host.EXPECTED,'Unknown TTWVR build for '+name)
    require(digest(qa['game']/'FalloutNV.exe')=='518c87f58a6c4d9826e9ef8fbb7f4213882fa70822675610d45aea2464502a57','Unknown FalloutNV build')
    require((mo/'ModOrganizer.exe').is_file(), 'Missing Mod Organizer')
    rt = json.loads(runtime.read_text(encoding='utf-8-sig'))
    require((runtime.parent/rt['runtime']['library_path']).is_file(), 'Missing Virtual Desktop OpenXR runtime')


def idle():
    require(not qa['session'].exists(), 'Simulator session is occupied')
    for exe in ('ModOrganizer.exe','FalloutNV.exe','FalloutNV_FC2.exe'):
        processes=subprocess.check_output(['tasklist','/fi','imagename eq '+exe],text=True)
        require(exe.lower() not in processes.lower(), 'Close '+exe+' first')


def stage(refresh=False):
    source=qa['profile']
    require((source/qa['marker']).is_file(), 'Unmarked source profile')
    require((qa['donor']/qa['marker']).is_file(), 'Missing local dependency')
    if refresh:
        check()
    else:
        require(not profile.exists() and not mod.exists(), 'Preserving existing headset slot. Use --check.')
    require(digest(qa['qa'])=='9460b4b177b56a887d87aec32429598a76310a454f9c2217f4e84c04042043ec','Review new archive before staging')
    # Build both directories privately on the same volume before publishing.
    with TemporaryDirectory(dir=mo,prefix='fc-stage-') as scratch:
        payload=Path(scratch)/'mod'
        settings=Path(scratch)/'profile'
        populate(source,payload,settings)
        if refresh:
            update_binaries(payload)
            return
        payload.rename(mod)
        try:
            settings.rename(profile)
        except BaseException:
            mod.rename(payload)
            raise


def update_binaries(payload):
    """Replace verified files and install the two optional wheel assets together."""
    before=json.loads(manifest.read_text())
    after=json.loads((payload/marker).read_text())
    added=after.keys()-before.keys()
    require(before.keys()<=after.keys() and (added-{blueprints} in (set(),guide_files)),
            'Changes to the installed file list need a separate review')
    for rel in added:
        path=mod/rel
        require(not os.path.lexists(path) and mod.resolve() in path.resolve().parents,
                'Preserving existing local file '+rel)
    allow={
        'Filthy City Plans.esp',blueprints,
        'NVSE/Plugins/SeatedControls.dll',
        'NVSE/Plugins/SeatedControls/SeatedInput.dll',
        'NVSE/Plugins/FilthyFieldComfort.dll',
        'NVSE/Plugins/FilthyCasualNativeSettings.dll',
        'NVSE/Plugins/FilthyCasualPool.dll',
        'NVSE/Plugins/FilthyCasualVehicles.dll',
        'NVSE/Plugins/FilthyCasualVehicles/FilthyCasualVehiclesInput.dll',
        'NVSE/Plugins/FilthyCasualEnclave.dll',
        'NVSE/Plugins/FilthyCasualSettlements.dll',
        'NVSE/Plugins/RobCoEyebot.dll',
        'NVSE/user_defined_functions/FilthyCasualPool/SunnyTick.txt',
        'NVSE/user_defined_functions/FCButtercupCall.txt',
        'meshes/Creatures/FCButtercup/Skeleton.nif',
        'Filthy Casual Buttercup.esp',
        'Filthy Casual Pool.esp',
        'Filthy Casual Pool Equipment.esp',
        'menus/prefabs/RobCoEyebot/wrist.xml',
        'meshes/FilthyCasual/controls-book.nif',
    }
    allow.update(guide_files)
    changed=[rel for rel in after if before.get(rel)!=after[rel]]
    require(set(changed)<=allow,'Unexpected candidate changes '+str(set(changed)-allow))
    if not changed:
        print('Managed binaries and UI are current.')
        return
    # No settings or save files enter the replacement list. Keep rollback
    # data in memory only until validation of this small update completes.
    backup={rel:(mod/rel).read_bytes() if rel not in added else None for rel in changed+[marker]}
    written=[]
    try:
        for rel in backup:
            if rel in added:
                require(digest(payload/rel)==after[rel],'Changed staged file '+rel)
                # Windows rename refuses any concurrent destination. The
                # payload is on the same volume as the private mod slot.
                require(os.name=='nt','Refresh needs Windows rename semantics')
                (payload/rel).rename(mod/rel)
                written.append(rel)
                continue
            require((mod/rel).read_bytes()==backup[rel],'Concurrent edit '+rel)
            if rel!=marker:
                require(hashlib.sha256(backup[rel]).hexdigest()==before[rel],'Changed local file '+rel)
                require(digest(payload/rel)==after[rel],'Changed staged file '+rel)
            (payload/rel).replace(mod/rel)
            written.append(rel)
        check()
    except BaseException:
        for rel in reversed(written):
            if rel in added:
                if (mod/rel).is_file() and digest(mod/rel)==after[rel]:
                    (mod/rel).rename(payload/rel)
            else:
                (mod/rel).write_bytes(backup[rel])
        raise
    print('Updated',', '.join(changed))


def populate(source,mod,profile):
    plugins=mod/'NVSE/Plugins'
    mod.mkdir()
    qa['stage_payload'](mod, ['--loose-book','--paper-test','--wheel-markers','--core-candidate','--wrist-candidate',
                              '--pool-candidate','--candidate','--prop'])
    build=root/'build'
    for rel in ('Filthy City Plans.esp','NVSE/user_defined_functions/FilthyCasual/City/FreeCatalog.txt', *extras[:2]):
        shutil.copyfile(build/'city-qa'/rel,mod/rel)
    for script in ('BrowsePieces.txt','House.txt','Party.txt','Vault.txt'):
        rel=Path('FilthyCasual/Forts')/script
        shutil.copyfile(root/'native-scripts'/rel,mod/'NVSE/user_defined_functions'/rel)
    shutil.copyfile(build/'enclave-vr/FilthyCasualEnclave.dll',plugins/'FilthyCasualEnclave.dll')
    shutil.copytree(build/'vehicle-vr/buttercup',mod,dirs_exist_ok=True)
    shutil.copyfile(root/'vehicle-vr/FCButtercupCall.txt',mod/'NVSE/user_defined_functions/FCButtercupCall.txt')
    bike=Path('Meshes/Creatures/UmMotorcycleA')
    shutil.copytree(build/'vehicle-vr/bike'/bike,mod/bike)
    shutil.copyfile(build/'flight-assets'/extras[3],mod/extras[3])
    for rel,data in qa['glass_payload']().items():
        (mod/rel).parent.mkdir(parents=True,exist_ok=True)
        (mod/rel).write_bytes(data)
    # Start with the simulator's performance preset. Do not edit the shared mod.
    graphics=(host.parent/'TTWVR/TTWVR.ini').read_bytes()
    preset=((b'Resolution=175%',b'Resolution=100%'),(b'Ray Tracing=On',b'Ray Tracing=Off'))
    if ttr_host.VERSION=='1.3':
        preset=((b'Resolution=150%',b'Resolution=100%'),(b'Ray Tracing=Off',b'Ray Tracing=Off'))
        require(b'Fov Render=75%' in graphics and b'Frame Gen=On' in graphics,'Check 1.3 host preset')
    for key,value in preset:
        require(graphics.count(key)==1,'Review changed base graphics preset')
        graphics=graphics.replace(key,value)
    (plugins/'TTWVR').mkdir(exist_ok=True)
    with (plugins/'TTWVR/TTWVR.ini').open('xb') as out:
        out.write(graphics)
    profile.mkdir()
    for path in source.iterdir():
        if path.is_file() and path.suffix.lower() in ('.txt','.ini'):
            shutil.copyfile(path,profile/path.name)
    for rel in local_settings:
        (profile/rel).parent.mkdir(exist_ok=True)
        shutil.copyfile(plugins/rel,profile/rel)
    (profile/'FilthyCasualPool.ini').write_text('[Pool]\n',encoding='ascii')
    # Keep audio on, with the same private single-threaded playback used
    # for QA. Do not edit the source profile or the system audio device.
    audio=profile/'FalloutCustom.ini'
    audio.write_bytes(audio.read_bytes().replace(b'bMultiThreadAudio=1',b'bMultiThreadAudio=0'))
    listing=profile/'modlist.txt'
    lines=listing.read_text(encoding='utf-8-sig').splitlines()
    lines[lines.index('+'+source.name)]='+'+name
    require([l for l in lines if l.startswith('+TTWVR 1.')] == ['+TTWVR 1.2'],'Review fixture host selection')
    lines[lines.index('+TTWVR 1.2')]='+'+ttr_host.HOST
    listing.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    for file in ('plugins.txt','loadorder.txt'):
        require(not set(extras).intersection(line.lstrip('*') for line in
                (profile/file).read_text(encoding='utf-8-sig').splitlines()),'Source profile still has a test overlay')
        with (profile/file).open('a',encoding='utf-8') as out:
            out.write('\n'+'\n'.join(extras)+'\n')
    (profile/'saves').mkdir()
    for ext in ('fos','nvse'):
        save=Path('saves')/('FC_Stocked.'+ext)
        shutil.copyfile(source/save,profile/save)
    (profile/marker).write_text(name)
    files={p.relative_to(mod).as_posix():digest(p) for p in mod.rglob('*')
           if p.is_file() and p.suffix.lower() not in ('.ini','.log')}
    (mod/marker).write_text(json.dumps(files,indent=2))


def check():
    require((profile/marker).read_text()==name,'Unmarked headset slot')
    settings=(profile/'settings.ini').read_text().splitlines()
    require('LocalSaves=true' in settings and 'LocalSettings=true' in settings,'Local saves and settings required')
    active=[line[1:] for line in (profile/'modlist.txt').read_text(encoding='utf-8-sig').splitlines() if line.startswith('+')]
    require(active and active[0]==name and qa['profile'].name not in active,'Unexpected MO2 priority')
    require(qa['donor'].name in active,'Missing local dependency')
    providers=[entry for entry in active if (mo/'mods'/entry/ttr_host.PLUGIN).is_file()]
    require(providers==[ttr_host.HOST],'Unexpected host providers '+str(providers))
    for entry in active:
        require((mo/'mods'/entry).is_dir(),'Missing dependency '+entry)
    for file in ('plugins.txt','loadorder.txt'):
        entries=[s.lstrip('*') for s in (profile/file).read_text(encoding='utf-8-sig').splitlines()]
        for esp in extras+['Filthy Casual Controls Book.esp']:
            require(entries.count(esp)==1,'Check plugin list for '+esp)
    for ext in ('fos','nvse'):
        require((profile/'saves'/('FC_Stocked.'+ext)).stat().st_size>0, 'Missing stocked save pair')
    for path in (plugins/'TTWVR/TTWVR.ini',profile/'FilthyCasualPool.ini',*(profile/rel for rel in local_settings)):
        require(path.is_file() and path.stat().st_size>0,'Missing private settings '+path.name)
    for choice in ('FilthyMenu','ControlsBook','HolsterLayer','ControllerRemapping','WeaponWheel',
                   'ConsumableWheel','GroundVehicles','Walking','Grip','Height','MouthConsumption',
                   'Bottles','FingerGestures','WorldPanels','ReloadMode','WeaponTutorial','Flashlight',
                   'VertibirdFlight','CreatureRiding','Settlements','CityPlans','FactionCompany','TroopCommand',
                   'EyebotRecorder','Pool'):
        require((plugins/'FilthyField'/(choice+'.ini')).is_file(),'Missing feature '+choice)
    files=json.loads(manifest.read_text())
    require({'NVSE/Plugins/SeatedControls.dll','Filthy Casual Controls Book.esp',*extras}.issubset(files),'Incomplete manifest')
    for rel,expected in files.items():
        path=(mod/rel).resolve()
        require(mod.resolve() in path.parents and digest(path)==expected,'Changed candidate file '+rel)
    require(b'FCClosedControlsBook\0' in (mod/'Filthy Casual Controls Book.esp').read_bytes(),'Reader pairing missing')
    print(f'Validated {len(files)} files, {len(active)} active mods, local saves and headset runtime.')


def loaded_modules(pid, *, package=None, control_mods=None):
    # MO2 can report the virtual Data folder to ordinary module queries.
    # Read the OS paths backing only this known simulator process.
    import ctypes as c
    from ctypes import wintypes as w
    if package is None:
        expected={Path(rel).name.casefold():(mod/rel).resolve() for rel in json.loads(manifest.read_text())
                  if rel.lower().endswith('.dll')}
        require(len(expected)==10,'Check headset plugin set')
    else:
        expected={p.name.casefold():p.resolve() for p in package.rglob('*.dll')}
        require('seatedcontrols.dll' in expected or (not expected and os.getenv('FC_QA_ROUTE')=='control'),'Missing package core')
    expected.update({'ttwvr.dll':host.resolve(),'bvr_xrsim32.dll':(root/'xrsim/build/bvr_xrsim32.dll').resolve()})
    forbidden=set()
    if package is not None:
        from terminal_installer import DLLS
        known={Path(v).name.casefold() for v in DLLS.values()}|{'robcofilthyqa.dll'}
        forbidden=known-expected.keys()
        if control_mods is not None:
            require(os.getenv('FC_QA_ROUTE')=='control' and os.getenv('FC_QA_PACKAGE')=='1',
                    'Only verify optional dependencies in an isolated control')
            present,absent=control_mods
            expected.update(present)
            forbidden.update(absent)
    kernel=c.WinDLL('kernel32',use_last_error=True)
    api=c.WinDLL('psapi',use_last_error=True)
    kernel.OpenProcess.restype=w.HANDLE
    handle=w.HANDLE(kernel.OpenProcess(0x0410,False,pid))
    if not handle:raise c.WinError(c.get_last_error())
    try:
        buffer=c.create_unicode_buffer(32768)
        size=w.DWORD(len(buffer))
        require(kernel.QueryFullProcessImageNameW(handle,0,buffer,c.byref(size)) and
                Path(buffer.value)==qa['game']/'FalloutNV.exe','Check simulator process')
        modules=(w.HMODULE*1024)()
        require(api.EnumProcessModulesEx(handle,modules,c.sizeof(modules),c.byref(size),3)
                and size.value<=c.sizeof(modules),'Cannot enumerate simulator modules')
        loaded={}
        for addr in modules[:size.value//c.sizeof(w.HMODULE)]:
            if not api.GetMappedFileNameW(handle,c.c_void_p(addr),buffer,len(buffer)):continue
            name=Path(buffer.value).name.casefold()
            require(name not in forbidden, 'Deselected DLL loaded '+name)
            if name in expected:
                require(name not in loaded,'Duplicate '+name)
                loaded[name]=buffer.value
        for name,path in expected.items():
            require(kernel.QueryDosDeviceW(path.drive,buffer,len(buffer)),'No device for '+path.drive)
            actual=loaded.get(name,'')
            require(actual.casefold()==(buffer.value+str(path)[2:]).casefold(),
                    'Unexpected module '+name+' at '+actual)
    finally:
        kernel.CloseHandle(handle)
    return {name:digest(path) for name,path in expected.items()}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    actions=cli.add_mutually_exclusive_group(required=True)
    for option in ('stage','refresh','check','play'):
        actions.add_argument('--'+option,action='store_true')
    args=cli.parse_args()
    preflight()
    if args.check:
        check()
        return 0
    import fc_session
    with fc_session.headset() if args.play else fc_session.simulator():
        return launch_or_stage(args)


def launch_or_stage(args):
    idle()
    if args.stage or args.refresh:
        stage(args.refresh)
    check()
    if args.play:
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(
            ('SC_TEST_','FC_QA_','FC_TEST_','FC_XRSIM_','BVR_XRSIM_','XR_','SEATED_TEST_'))}
        env.update(XR_RUNTIME_JSON=str(runtime),SteamPath='C:/Program Files (x86)/Steam',
                   FC_PROFILE_DIR=str(profile))
        env['PATH']=env['SteamPath']+';'+env['PATH']
        print('Use Load > FC_Stocked in '+name+'. Save in a fresh slot.',flush=True)
        return subprocess.call([str(mo/'ModOrganizer.exe'),'-p',name,'Tale of Two Wastelands'],cwd=mo,env=env)


if __name__=='__main__':
    sys.exit(main())
