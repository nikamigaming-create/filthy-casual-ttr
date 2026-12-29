"""Launch only on an unshown Windows desktop. No switching, focus calls or desktop input."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import os
import sys
import time
import subprocess
import shutil
import zipfile
import hashlib
import json
from contextlib import nullcontext

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import ttr_release as ttr_host
mo=Path('D:/TTWVR/Filthy Flashlight')
profile=mo/'profiles/FC Private Playtest'
mod=mo/'mods/FC Private Playtest'
donor=mo/'mods/FC Private TTW Guard'
session=root/'work/private-playtest'
game=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas')
qa=root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'
old=Path('D:/TTW/Retired VR data/Previous profiles and mods')
base=mo/'profiles/TTWVR 1.2 - Filthy Flashlight'
marker='.fc-private-fixture'
glass_esp='Filthy Casual Glass.esp'
def glass_payload():
    src=root/'build/glass-assets'
    names=['glass-flat_n.dds',*(f'glass-impact-v{i}.dds' for i in (1,2,3))]
    assets=[Path(glass_esp),*(Path('textures/FilthyCasual/Glass')/name for name in names)]
    return {rel:(src/rel).read_bytes() for rel in assets}

def stage_payload(mod,options):
    with zipfile.ZipFile(qa) as z:
        for entry in z.infolist():
            folder,rel=entry.filename.split('/',1)
            if folder in ('Readme','Reference','fomod','Support'):continue
            out=(mod/rel).resolve()
            if mod.resolve() not in out.parents:raise RuntimeError(out)
            if out.exists() and out.suffix.lower()=='.ini':continue
            out.parent.mkdir(exist_ok=True,parents=True)
            with z.open(entry) as src,out.open('wb') as dst:shutil.copyfileobj(src,dst)
    if '--loose-book' in options:
        import runpy
        author=runpy.run_path(str(root/'tools/book_discovery_esp.py'))
        book=mod/'Filthy Casual Controls Book.esp'
        source=book.read_bytes()
        if b'FCClosedControlsBook\0' not in source:
            book.write_bytes(author['with_closed_book'](source))
        if '--paper-test' in options:
            mesh=Path('meshes/FilthyCasual/controls-book.nif')
            if (mod/mesh).read_bytes()!=(root/'build/controls-book'/mesh).read_bytes():
                raise RuntimeError('Check open reader geometry before the lighting trial')
            shutil.copyfile(root/'build/reader-paper'/mesh,mod/mesh)
    if '--wheel-markers' in options:
        for rel in ('meshes/FilthyCasual/wheel-guide.nif','textures/FilthyCasual/wheel-guide.dds'):
            shutil.copyfile(root/'build/wheel-markers'/rel,mod/rel)
    if '--core-candidate' in options:
        baseDll=mod/'NVSE/Plugins'
        if ttr_host.VERSION=='1.3':
            shutil.copyfile(root/'build/settlement-vr/FilthyCasualSettlements.dll',baseDll/'FilthyCasualSettlements.dll')
        if '--qa-only' in options:
            shutil.copyfile(root/'build/enclave-vr/FilthyCasualEnclave.dll',baseDll/'FilthyCasualEnclave.dll')
        for name in ('SeatedControls.dll','FilthyFieldComfort.dll','SeatedInput.dll'):
            dest=baseDll/'SeatedControls'/name if name=='SeatedInput.dll' else baseDll/name
            if not dest.is_file():raise RuntimeError('Missing candidate slot '+str(dest))
            shutil.copyfile(root/'build'/name,dest)
    if '--wrist-candidate' in options:
        for rel in ('Filthy City Plans.esp','NVSE/user_defined_functions/FilthyCasual/City/Blueprints.txt'):
            if not (mod/'Filthy City Plans.esp').exists():
                raise RuntimeError('Candidate is missing the City Plans option')
            shutil.copyfile(root/'build/city-qa'/rel,mod/rel)
        shutil.copyfile(root/'build/eyebot/FilthyCasualNativeSettings.dll',mod/'NVSE/Plugins/FilthyCasualNativeSettings.dll')
        shutil.copyfile(root/'eyebot/general_settings.xml',mod/'menus/prefabs/RobCoEyebot/wrist.xml')
        rest=mod/'NVSE/user_defined_functions/FilthyCasual/Classic/Rest.txt'
        rest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(root/'eyebot/scripts/Classic/Rest.txt',rest)
    if '--pool-candidate' in options:
        script=(root/'pool-vr/SunnyTick.txt').read_text(encoding='utf8')
        (mod/'NVSE/user_defined_functions/FilthyCasualPool/SunnyTick.txt').write_text(script,encoding='ascii')
        shutil.copyfile(root/'build/pool-vr/FilthyCasualPool.dll',mod/'NVSE/Plugins/FilthyCasualPool.dll')
    if '--candidate' in options:
        shutil.copyfile(root/'build/vehicle-vr/FilthyCasualVehicles.dll',mod/'NVSE/Plugins/FilthyCasualVehicles.dll')
        shutil.copyfile(root/'build/vehicle-vr/FilthyCasualVehiclesInput.dll',
                        mod/'NVSE/Plugins/FilthyCasualVehicles/FilthyCasualVehiclesInput.dll')
        asset=Path('meshes/FilthyCasual/flight-controls.nif')
        shutil.copyfile(root/'build/flight-assets'/asset,mod/asset)
        if '--prop' in options:
            kit=asset.with_name('jean-kit.nif')
            shutil.copyfile(root/'build/flight-assets'/kit,mod/kit)

def prepare():
    for folder in (profile,mod,donor):
        if folder.exists() and not (folder/marker).is_file():raise RuntimeError(folder)
        folder.mkdir(exist_ok=True)
        (folder/marker).write_text('Private QA')
    fresh=not (profile/'modlist.txt').exists()
    for p in base.iterdir():
        if fresh and p.is_file() and p.suffix in ('.ini','.txt'):shutil.copyfile(p,profile/p.name)
    if 'LocalSaves=true' not in (profile/'settings.ini').read_text():raise RuntimeError('QA requires local saves')
    shutil.copytree(old/'mods/WF Addon - TTW',donor,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.prepack*'))
    saves=profile/'saves'
    saves.mkdir(exist_ok=True)
    for ext in ('.fos','.nvse'):
        f='FC_Ready_Pool'+ext
        if not (saves/f).exists():shutil.copyfile(old/'profiles/TTWVR - Addon QA/saves'/f,saves/f)
    stage_payload(mod,sys.argv)
    if not fresh:return
    ml=profile/'modlist.txt'
    lines=[('-'+l[1:] if l.startswith('+Filthy') else l) for l in ml.read_text(encoding='utf-8-sig').splitlines()]
    ml.write_text('\n'.join(['+'+mod.name,'+'+donor.name]+lines)+'\n',encoding='utf-8')
    for name in ('loadorder.txt','plugins.txt'):
        f=profile/name
        extras=['Pool Table Minigame.esp','Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp','Filthy Sunny Stakes.esp','WF Addon - TTW.esp','Filthy City Plans.esp','Filthy Casual Faction Company.esp']
        lines=[l for l in f.read_text(encoding='utf-8-sig').splitlines() if l.lstrip('*') not in extras]
        f.write_text('\n'.join(lines+extras)+'\n',encoding='utf-8')
    print('QA installed',flush=True)

class Startup(c.Structure):
    _fields_=[('cb',w.DWORD),('reserved',w.LPWSTR),('desktop',w.LPWSTR),('title',w.LPWSTR),
              ('params',w.DWORD*8),('show',w.WORD),('res',w.WORD),('reserved2',c.c_void_p),
              ('stdin',w.HANDLE),('stdout',w.HANDLE),('stderr',w.HANDLE)]
class Process(c.Structure):
    _fields_=[('process',w.HANDLE),('thread',w.HANDLE),('pid',w.DWORD),('tid',w.DWORD)]
def launch():
    ui=c.WinDLL('user32',use_last_error=True)
    k=c.WinDLL('kernel32',use_last_error=True)
    ui.CreateDesktopW.restype=w.HANDLE
    name='FC_Playtest_'+str(os.getpid())
    desk=ui.CreateDesktopW(name,None,None,0,0x01ff,None)
    if not desk:raise c.WinError(c.get_last_error())
    si=Startup()
    si.cb=c.sizeof(si)
    si.desktop=name
    si.params[7]=1
    pi=Process()
    sys.path.insert(0,str(root/'tests'))
    import usvfs_launch
    if usvfs_launch.job_forbids_breakaway() or ('--qa-only' in sys.argv and os.getenv('FC_QA_PRIVATE_VFS')=='1'):
        exe=sys.executable
        helper=str(root/'tests/usvfs_launch.py')
        line=c.create_unicode_buffer(f'"{exe}" -B -u "{helper}" "{mo}" "{game}" "{profile.name}" "{name}"')
        if not k.CreateProcessW(exe,line,None,None,False,0,None,str(mo),c.byref(si),c.byref(pi)):raise c.WinError(c.get_last_error())
        print('USVFS isolated desktop PID',pi.pid,flush=True)
    else:
        exe=str(mo/'ModOrganizer.exe')
        line=c.create_unicode_buffer(f'"{exe}" -p "{profile.name}" "Tale of Two Wastelands"')
        if not k.CreateProcessW(exe,line,None,None,False,0,None,str(mo),c.byref(si),c.byref(pi)):raise c.WinError(c.get_last_error())
        print('MO2 isolated desktop PID',pi.pid,flush=True)
    k.CloseHandle(w.HANDLE(pi.thread))
    pi.desk=desk
    return pi

# Only cases audited for local QA saves and the private command mailbox.
regression_saves={
    'SC_QA_fixture':('saloon-recipe','book-contacts','wheel-fingers','controls-runtime','center-cap','wheel-empty','sticky-food','caption-opt-in-runtime','native-consume','controls-book-pickup','eyebot-native-capture','workshop-qa','field-roundtrip'),
    'SC_QA_scope_autosave':('bottle-handoff','bottle-impact-runtime'),
    'FC_RC18_Clean_Goodsprings':('height-menu-runtime','comfort-response','field-movement','filthy-feature-gate-sweep','current-field-tabs','wheel-pages','settlement-company','flashlight-reach'),
    'FC_TTR_Cars_Goodsprings':('sprint-runtime',),
}

def run(cold=None):
    global tick,original
    dll=ttr_host.DLL
    if ttr_host.sha(dll)!=ttr_host.EXPECTED:raise RuntimeError('Unknown host')
    if ttr_host.VERSION=='1.3' and profile.name=='FC Private Playtest':
        if '--qa-only' not in sys.argv or os.getenv('FC_QA_PRIVATE_VFS')!='1':
            raise RuntimeError('Select the isolated VFS for 1.3 simulator runs')
    print('Host selected',ttr_host.VERSION,ttr_host.EXPECTED,flush=True)
    if hashlib.sha256((game/'FalloutNV.exe').read_bytes()).hexdigest().upper()!='518C87F58A6C4D9826E9EF8FBB7F4213882FA70822675610D45AEA2464502A57':raise RuntimeError('Unknown FalloutNV build')
    if '--qa-only' in sys.argv and os.environ.get('FC_QA_EXPECTED_ARCHIVE'):
        if hashlib.sha256(qa.read_bytes()).hexdigest()!=os.environ['FC_QA_EXPECTED_ARCHIVE']:
            raise RuntimeError('Candidate archive changed before staging')
    native=Path(sys.argv[1])
    private_native=os.getenv('FC_PACKAGE_ISOLATED_NATIVE')=='1'
    if private_native and (native.resolve()!=root/'work/package-qa/native/FalloutNV'
                           or os.getenv('FC_QA_PACKAGE')!='1' or os.getenv('FC_QA_PRIVATE_VFS')!='1'
                           or profile.resolve()!=root/'work/package-qa/profiles/FC Private Playtest'
                           or '--package-probe' not in sys.argv):
        raise RuntimeError('Expected the private package and its own native directory')
    inbox=native/'NVVR-cmd.txt'
    if inbox.exists():raise RuntimeError('Busy native console')
    for proc in ('FalloutNV.exe','ModOrganizer.exe'):
        if proc.lower() in subprocess.check_output(['tasklist','/fi','imagename eq '+proc],text=True).lower():raise RuntimeError('Already running '+proc)
    if session.exists():raise RuntimeError('Review and clear previous QA scratch first')
    jean_hidden=False
    mode=None
    if '--handling' in sys.argv:
        mode=(sys.argv+[''])[sys.argv.index('--handling')+1]
        if '--road-check' not in sys.argv or mode not in ('arcade','native'):raise ValueError('Expected --road-check --handling arcade or native')
    flight_flags={'--flight','--park-check','--crew'}
    if '--buckle' not in sys.argv:flight_flags.update(('--lever-check','--yaw-check'))
    if '--flight-sync' in sys.argv and not flight_flags<=set(sys.argv):
        raise ValueError('Use --flight-sync with the full lever, yaw, parking and crew checks')
    if '--road-check' in sys.argv and ('--drive' not in sys.argv or set(sys.argv)&{'--reload-seat','--outpost','--fleet','--short','--flight'}):
        raise ValueError('Run the road check as a standalone drive without saving')
    if '--passengers' in sys.argv and ('--drive' not in sys.argv or set(sys.argv)&{'--reload-seat','--outpost','--fleet','--short','--flight','--road-check'}):
        raise ValueError('Passenger probe requires a standalone Jeep drive without saving')
    if '--full-match' in sys.argv:raise ValueError('Retired automated rack. Use --shots --rack --match-film for a physical stroke.')
    if '--rack' in sys.argv and '--shots' not in sys.argv:raise ValueError('--rack requires --shots')
    transient=profile/'saves'
    if '--reload-seat' in sys.argv and list(transient.glob('FC_SeatProbe.*')):raise RuntimeError('Preserving existing seat probe')
    headset_smoke='--headset-smoke' in sys.argv
    smoke={}
    if '--host-start' in sys.argv:
        if '--qa-only' not in sys.argv or profile.name!='FC Private Playtest':
            raise RuntimeError('Host startup requires the private fixture')
        sys.argv.extend(('--menu-baseline','--menu-quit'))
    menu_baseline='--menu-baseline' in sys.argv
    if menu_baseline and not {'--menu-quit','--qa-only','--reduced','--raster'}<=set(sys.argv):
        raise ValueError('The comparison profile is for menu-only private QA')
    menu_omit={flag:name for flag,name in {
        '--menu-no-lod':'TTWVR LOD Medium','--menu-no-knvse':'kNVSE','--menu-no-jg':'JohnnyGuitar NVSE',
    }.items() if flag in sys.argv}
    if menu_omit and (not menu_baseline or profile.name!='FC Private Playtest'):
        raise ValueError('Dependency comparison is only for the isolated title screen')
    pete='--easy-pete' in sys.argv
    if pete:
        if (not {'--qa-only','--reduced','--sound'}<=set(sys.argv) or
                profile.name!='FC Private Playtest' or not all((d/marker).is_file() for d in (profile,mod)) or
                'LocalSaves=true' not in (profile/'settings.ini').read_text() or
                not all((profile/'saves'/('FC_Stocked.'+ext)).is_file() for ext in ('fos','nvse'))):
            raise ValueError('Use only the prepared private Easy Pete fixture')
        stocked_files=[profile/'saves'/('FC_Stocked.'+ext) for ext in ('fos','nvse')]
        stocked_digests=[hashlib.sha256(path.read_bytes()).digest() for path in stocked_files]
    elif headset_smoke:
        if profile.name!=candidate['name'] or not (profile/'.fc-headset-candidate').is_file():
            raise RuntimeError('Expected checked headset slot')
        stocked_files=[profile/'saves'/('FC_Stocked.'+ext) for ext in ('fos','nvse')]
        stocked_digests=[candidate['digest'](path) for path in stocked_files]
    elif '--package-probe' not in sys.argv:
        prepare()
    if '--qa-only' in sys.argv and os.environ.get('FC_QA_EXPECTED_DLLS'):
        if os.environ.get('FC_QA_EXPECTED_XRSIM'):
            rt=root/'xrsim/runtime.json'
            library=(rt.parent/json.loads(rt.read_text())['runtime']['library_path']).resolve()
            if (library!=(rt.parent/'build/bvr_xrsim32.dll').resolve() or
                hashlib.sha256(library.read_bytes()).hexdigest()!=os.environ['FC_QA_EXPECTED_XRSIM']):
                raise RuntimeError('Candidate simulator changed while staging')
        for name,expected in json.loads(os.environ['FC_QA_EXPECTED_DLLS']).items():
            folder=mod/'NVSE/Plugins'
            if name=='SeatedInput.dll':folder=folder/'SeatedControls'
            if name=='FilthyCasualVehiclesInput.dll':folder=folder/'FilthyCasualVehicles'
            if name=='FilthyCasualPoolInput.dll':folder=folder/'FilthyCasualPool'
            if Path(name).name!=name or hashlib.sha256((folder/name).read_bytes()).hexdigest()!=expected:
                raise RuntimeError('Candidate changed while staging '+name)
        if os.environ.get('FC_QA_EXPECTED_MENU'):
            menu_file=mod/'menus/prefabs/RobCoEyebot/wrist.xml'
            if hashlib.sha256(menu_file.read_bytes()).hexdigest()!=os.environ['FC_QA_EXPECTED_MENU']:
                raise RuntimeError('Candidate menu changed while staging')
        if os.environ.get('FC_QA_EXPECTED_SUNNY'):
            script=mod/'NVSE/user_defined_functions/FilthyCasualPool/SunnyTick.txt'
            if hashlib.sha256(script.read_text(encoding='ascii').encode('ascii')).hexdigest()!=os.environ['FC_QA_EXPECTED_SUNNY']:
                raise RuntimeError('Candidate pool script changed while staging')
        if os.environ.get('FC_QA_EXPECTED_PLANS'):
            for rel,expected in json.loads(os.environ['FC_QA_EXPECTED_PLANS']).items():
                if hashlib.sha256((mod/rel).read_bytes()).hexdigest()!=expected:
                    raise RuntimeError('Candidate blueprint catalog changed while staging '+rel)
        if os.environ.get('FC_QA_EXPECTED_PAPER'):
            paper=mod/'meshes/FilthyCasual/controls-book.nif'
            if hashlib.sha256(paper.read_bytes()).hexdigest()!=os.environ['FC_QA_EXPECTED_PAPER']:
                raise RuntimeError('Candidate book material changed while staging')
        for kind,rel in (('WHEEL','meshes/FilthyCasual/wheel-guide.nif'),
                         ('BRASS','textures/FilthyCasual/wheel-guide.dds')):
            expected=os.environ.get('FC_QA_EXPECTED_'+kind)
            if expected and hashlib.sha256((mod/rel).read_bytes()).hexdigest()!=expected:
                raise RuntimeError('Candidate wheel guide changed while staging '+rel)
    if '--city-check' in sys.argv:
        src=root/'build/city-qa'
        if '--build' not in sys.argv:raise ValueError('City checks require --build')
        browse_path=mod/'NVSE/user_defined_functions/FilthyCasual/Forts/BrowsePieces.txt'
        qa_lists[browse_path]=browse_path.read_bytes()
        shutil.copyfile(root/'native-scripts/FilthyCasual/Forts/BrowsePieces.txt',browse_path)
        field=mod/'NVSE/Plugins/FilthyCasualEnclave.dll'
        qa_lists[field]=field.read_bytes()
        shutil.copyfile(root/'build/enclave-vr'/field.name,field)
        for rel in ('Filthy City Plans.esp','NVSE/user_defined_functions/FilthyCasual/City/FreeCatalog.txt'):
            target=mod/rel
            qa_lists[target]=target.read_bytes()
            shutil.copyfile(src/rel,target)
    house_test='--house-check' in sys.argv
    if house_test and '--city-check' not in sys.argv:raise ValueError('House requires --city-check')
    if house_test or '--vault-check' in sys.argv or '--party-check' in sys.argv:
        folder=mod/'NVSE/user_defined_functions/FilthyCasual/Forts'
        for script in (('House.txt',) if house_test else ('Party.txt','Vault.txt') if '--vault-check' in sys.argv else ('Party.txt',)):
            dest=folder/script
            if dest.exists():raise RuntimeError(('Preserve local script',dest))
            qa_extra.append(dest)
            shutil.copyfile(root/'native-scripts/FilthyCasual/Forts'/script,dest)
        if '--party-check' in sys.argv:
            probe=folder/'PartyRangeQA.txt'
            if probe.exists():raise RuntimeError('Existing probe')
            qa_extra.append(probe)
            probe.write_text("""int i
ref target
ref actor
array_var members
begin function {i,target}
    let members := GetTeammates
    let actor := members[i]
    SetFunctionValue (actor.GetDistance target)
end
""")
        if house_test:
            pose_file=folder.parent.parent/'FCHousePose.txt'
            if pose_file.exists():raise RuntimeError('Occupied house probe')
            qa_extra.append(pose_file)
            pose_file.write_text("""int n
ref door
begin function {n}
 let door := player.AuxVarGetRef "_FCHomeDoor"
 if n == 0
  SetFunctionValue (door.GetPos X)
 elseif n == 1
  SetFunctionValue (door.GetPos Y)
 elseif n == 2
  SetFunctionValue (door.GetPos Z)
 elseif n == 3
  SetFunctionValue (door.GetAngle Z)
 elseif n == 4
  SetFunctionValue (door.IsLoadDoor)
 else
  SetFunctionValue (player.GetDistance door)
 endif
end
""")
        if house_test or '--vault-check' in sys.argv:
            vault=mod/('FC Private House.esp' if house_test else 'FC Private Vault.esp')
            if vault.exists():raise RuntimeError('Vault slot busy')
            qa_extra.append(vault)
            shutil.copyfile(root/'build/city-qa'/vault.name,vault)
            for name in ('plugins.txt','loadorder.txt'):
                file=profile/name
                qa_lists[file]=file.read_bytes()
                if vault.name in file.read_text(encoding='utf-8-sig'):raise RuntimeError('Vault already listed')
                with file.open('a',encoding='utf8') as out:out.write('\n'+vault.name+'\n')
    if '--score-run' in sys.argv:
        tick=mod/'NVSE/user_defined_functions/FilthyCasualPool/Tick.txt'
        original=tick.read_bytes()
        hook='    DispatchEvent "FC:PoolFrame" aLP'
        text=original.decode('ascii')
        assert text.count(hook)==1
        tick.write_text(text.replace(hook,hook+"""
    if eval (aLP["turn"]) == 0 && (aLP["moving"]) == 0 && (aLP["inhand"]) == 0 && (aLP["shotPending"]) == 0
        if eval (PlayerRef.AuxVarGetFlt "*_FCQASpeed") > 0
            let aLP["vrNX"] := PlayerRef.AuxVarGetFlt "*_FCQAX"
            let aLP["vrNY"] := PlayerRef.AuxVarGetFlt "*_FCQAY"
            let aLP["vrShot"] := PlayerRef.AuxVarGetFlt "*_FCQASpeed"
            PlayerRef.AuxVarSetFlt "*_FCQASpeed" 0
        endif
    endif
"""),encoding='ascii',newline='')
    counter=mod/'NVSE/user_defined_functions/FCQACountPiece.txt'
    aircraft=counter.with_name('FCVertibirdTest.txt')
    jean=counter.with_name('FCJeanFixture.txt')
    jean_test={'--flight','--prop'}<=set(sys.argv)
    if jean_test and jean.exists():raise RuntimeError(jean)
    if '--flight' in sys.argv:
        if aircraft.exists():raise RuntimeError(aircraft)
        shutil.copyfile(old/'mods/FC QA City construction/NVSE/user_defined_functions/FCVertibirdTest.txt',aircraft)
    if jean_test:shutil.copyfile(root/'tests/fixtures/FCJeanFixture.txt',jean)
    deploy=counter.with_name('FCQAOutpost.txt')
    if '--outpost' in sys.argv:
        if '--build' not in sys.argv or deploy.exists():raise RuntimeError('Outpost requires clean builder fixture')
        if any((profile/'saves').glob('FC_Watchpost.*')):raise RuntimeError('Preserving existing Watchpost')
        shutil.copyfile(root/'tests/fixtures/FCQAOutpost.txt',deploy)
    if '--build' in sys.argv:
        if counter.exists():raise RuntimeError(counter)
        shutil.copyfile(root/'tests/fixtures/FCQACountPiece.txt',counter)
    session.mkdir(parents=True,exist_ok=False)
    if '--driver-turn' in sys.argv:(session/'driver-motion.flag').touch()
    os.environ.pop('FC_PROFILE_DIR',None)
    if '--reload-open-book' in sys.argv:os.environ['FC_QA_READER_TRACE']='1'
    os.environ.update(XR_RUNTIME_JSON=str(root/'xrsim/runtime.json'),BVR_XRSIM_DIR=str(session),SEATED_TEST_DIR=str(session),SC_TEST_PRESENTATION='1',SC_TEST_ISOLATE_BODY='1',XR_API_LAYER_PATH='',XR_ENABLE_API_LAYERS='',PATH='C:/Program Files (x86)/Steam;'+os.environ['PATH'])
    if set(sys.argv)&{'--buttercup-mix','--buckle','--exchange','--races'}:os.environ['FC_AUDIO_FLOAT']='1'
    if any(opt in sys.argv for opt in ('--tour','--drive','--flight','--sound','--city-check','--vault-check')):os.environ['FC_XRSIM_DELIVERY']='2' if '--compact' in sys.argv else '1'
    if '--half-eye' in sys.argv:
        if not {'--qa-stereo','--qa-only','--private-cases'}<=set(sys.argv) or cases!=['bottle-handoff']:
            raise ValueError('Half-size eyes are for the isolated bottle comparison')
        os.environ['FC_XRSIM_DELIVERY']='1'
    if '--two-games' in sys.argv and '--compact' in sys.argv and '--qa-only' in sys.argv:
        # Two full 2064 x 2208 stereo pairs can exhaust the GPU while the
        # guest loads. The local network check measures game state only.
        os.environ['FC_XRSIM_DELIVERY']='2'
    if '--widescreen' in sys.argv:
        # Film takes only. The game renders this frame itself, so nothing is cropped.
        if '--qa-only' not in sys.argv or '--two-games' in sys.argv:raise ValueError('Widescreen is for private film takes')
        os.environ['FC_XRSIM_DELIVERY']='3'
    if os.getenv('FC_QA_FULL_RENDER')=='1':
        if not (os.getenv('FC_QA_FRAME_TEST') and os.getenv('FC_PACKAGE_ISOLATED_NATIVE')=='1'
                and '--package-probe' in sys.argv and '--qa-only' in sys.argv and
                not set(sys.argv)&{'--compact','--widescreen','--two-games','--half-eye'}):
            raise ValueError('Unexpected full-render configuration')
        # Only vary native rendering. The final display lens and output eye
        # resolution are unchanged for the paired comparison.
        os.environ.pop('FC_XRSIM_DELIVERY',None)
    eye_size={'1':(1032,1104),'2':(774,828),'3':(1920,1080)}.get(os.environ.get('FC_XRSIM_DELIVERY'),(2064,2208))
    print('Simulator recommended eye',*eye_size,flush=True)
    # The plugin accepts a test path only if it exists at startup.
    if headset_smoke:
        # Exercise the same explicit paths as the headset launcher. Restore
        # their contents on exit and keep the headset profile's saves intact.
        os.environ['FC_PROFILE_DIR']=str(profile)
        os.environ.pop('FC_TEST_CONFIG',None)
    else:
        if '--package-probe' in sys.argv:
            chosen=mod/'NVSE/Plugins/SeatedControls.ini'
            (session/'playtest.ini').write_bytes(chosen.read_bytes() if chosen.is_file() else b'')
        else:
            with zipfile.ZipFile(qa) as archive:
                (session/'playtest.ini').write_bytes(archive.read('Flashlight/NVSE/Plugins/SeatedControls.ini'))
        if '--enable-wheel-markers' in sys.argv or '--no-wheel-markers' in sys.argv:
            value=b'1' if '--enable-wheel-markers' in sys.argv else b'0'
            with (session/'playtest.ini').open('ab') as prefs:
                prefs.write(b'\r\n[Selector]\r\nWheelMarkers='+value+b'\r\n')
        os.environ['FC_TEST_CONFIG']=str(session/'playtest.ini')
        if '--qa-only' in sys.argv and not menu_baseline:
            local=session/'FilthyField'
            local.mkdir()
            for file in ('Height.ini','Grip.ini','Walking.ini'):
                setting=mod/'NVSE/Plugins/FilthyField'/file
                if setting.is_file() or '--package-probe' not in sys.argv:
                    shutil.copyfile(setting,local/file)
            os.environ['FC_PROFILE_DIR']=str(session)
    if '--crew' in sys.argv or '--passengers' in sys.argv:
        if not c.windll.kernel32.WritePrivateProfileStringW('Driving','BringCompanions','1',str(session/'playtest.ini')):
            raise RuntimeError('Private passenger option failed')
    if '--package-probe' in sys.argv and os.getenv('FC_QA_LIGHT_OFF')=='1':
        if not c.windll.kernel32.WritePrivateProfileStringW('WristLight','Enabled','0',str(session/'playtest.ini')):
            raise RuntimeError('Could not switch off the private lamp')
    if ('--match-film' in sys.argv or ('--saloon' in sys.argv and '--manual' in sys.argv)
        or ('--package-probe' in sys.argv and os.getenv('FC_QA_PHYSICAL')=='1')):
        (session/'playtest.ini.pool.ini').write_text('[Pool]\nEasyShot=0\nShotPlanner=1\n')
    elif '--package-probe' in sys.argv and os.getenv('FC_QA_EASY')=='1':
        (session/'playtest.ini.pool.ini').write_text('[Pool]\nEasyShot=1\nShotPlanner=1\n')
    if '--lamp-long' in sys.argv or '--lamp-max' in sys.argv:
        if not ('--qa-only' in sys.argv and '--private-cases' in sys.argv and cases==['flashlight-reach']):
            raise ValueError('Long range is a dedicated private lamp check')
        span='50.0' if '--lamp-max' in sys.argv else '30.0'
        if not c.windll.kernel32.WritePrivateProfileStringW('WristLight','RangeMetres',span,str(session/'playtest.ini')):
            raise RuntimeError('Could not select long lamp range')
    files=[mo/'ModOrganizer.ini',native/'RendererInfo.txt',native/'TTWVR.state',native/'TTWVR.log',native/'TTWVR-prev.log',game/'SeatedControls.log',game/'FilthyCasualPool.log']
    if private_native:files.remove(mo/'ModOrganizer.ini')
    if headset_smoke:
        files.extend(profile/rel for rel in (*candidate['local_settings'],'FilthyCasualPool.ini'))
    if mode:
        driving=mod/'NVSE/Plugins/FilthyCasualVehicles.ini'
        files.append(driving)
    peers='--two-games' in sys.argv
    package_pair=peers and '--package-probe' in sys.argv and os.getenv('FC_QA_PACKAGE')=='1'
    if package_pair and (os.getenv('FC_QA_PAIR_131')!=os.getenv('FC_VAULT_MODE') or
            not os.getenv('FC_QA_PAIR_131') or os.getenv('FC_QA_PRIVATE_VFS')!='1'):
        raise RuntimeError('Use the current private pair driver')
    support_check='--support-check' in sys.argv or ('--package-probe' in sys.argv and
                  (mod/'NVSE/Plugins/000_FilthyCasualsSupport.dll').is_file())
    support_log=game/'FilthyCasuals-Support.log'
    if support_check:
        if (peers and not package_pair) or not {'--private-cases','--package-probe'} & set(sys.argv):raise ValueError('Use --support-check with one private client')
        files.append(support_log)
    prefs=profile/'FalloutPrefs.ini'
    table_probe={}
    if '--package-probe' in sys.argv:
        import races_qa
    elif '--archery' in sys.argv:
        import archery_qa
        table_probe.update(archery_qa.stage(root,profile,mod,None if '--races' in sys.argv else cold))
        if '--races' in sys.argv:
            import races_qa
            races_qa.stage(root,profile,mod,table_probe)
    if '--the-long-haul' in sys.argv:
        import waste_playtest
        table_probe.update(waste_playtest.stage(root,profile,mod,table_probe))
    if '--combined-slot' in sys.argv:
        if not {'--archery','--races','--qa-only','--core-candidate','--pool-candidate',
                '--candidate','--wrist-candidate'}<=set(sys.argv) or peers or pete or cold and '--races-probe' in sys.argv:
            raise ValueError('Single private 1.3 combined candidate only')
        races_qa.combined(root,profile,mod,table_probe,'--the-long-haul' in sys.argv)
    if '--ringers' in sys.argv:
        import ringers_qa
        table_probe.update(ringers_qa.stage(root,profile,mod,table_probe))
    if '--guard-check' in sys.argv and '--sample-views' in sys.argv:
        probe=counter.with_name('FCQAGuard.txt')
        if probe.exists():raise RuntimeError('Occupied guard probe')
        table_probe[probe]=(root/'tests/fixtures/FCQAGuard.txt').read_bytes()
    if pete:
        import easy_pete
        os.environ.update(FC_AUDIO_FLOAT='1',FC_PETE_QA_DIR=str(session))
        table_probe.update(easy_pete.stage(root,profile,mod))
    if '--private-cases' in sys.argv and 'bottle-impact-runtime' in cases:
        table_probe.update({mod/rel:data for rel,data in glass_payload().items()})
        for name in ('plugins.txt','loadorder.txt'):
            path=profile/name
            if glass_esp in path.read_text(encoding='utf-8-sig'):raise RuntimeError('Glass already staged')
            table_probe[path]=path.read_bytes()+b'\r\n'+glass_esp.encode()+b'\r\n'
    if menu_baseline:
        # Compare the same private profile, host, runtime and render preset
        # with the development mod disabled. Never load or save a character.
        if not (profile/marker).is_file() or not (donor/marker).is_file():
            raise RuntimeError('Expected private simulator profile')
        excluded={p.name.casefold() for p in mod.iterdir() if p.suffix.lower() in ('.esp','.esm')}
        for item in menu_omit.values():
            excluded.update(p.name.casefold() for p in (mo/'mods'/item).iterdir() if p.suffix.lower() in ('.esp','.esm'))
        for filename in ('modlist.txt','plugins.txt','loadorder.txt'):
            target=profile/filename
            entries=target.read_text(encoding='utf-8-sig').splitlines()
            if filename=='modlist.txt':
                entries[entries.index('+'+mod.name)]='-'+mod.name
                for item in menu_omit.values():
                    entries[entries.index('+'+item)]='-'+item
            else:
                entries=[e for e in entries if e.lstrip('*').casefold() not in excluded]
            table_probe[target]=('\n'.join(entries)+'\n').encode()
    if (peers and os.environ.get('FC_VAULT_MODE')) or '--qa-only' in sys.argv:
        # Threaded audio hangs the stock audio manager at quit even offline.
        # Keep game sound enabled and restore the private INI after each run.
        audio_ini=profile/'FalloutCustom.ini'
        table_probe[audio_ini]=audio_ini.read_bytes().replace(b'bMultiThreadAudio=1',b'bMultiThreadAudio=0')
    if peers and not package_pair and os.environ.get('FC_VAULT_MODE')=='pool':
        import runpy
        stage=runpy.run_path(str(root/'pool-vr/pool_globals.py'))['stage']
        pool_fixture=stage(mod)
        table_probe.update(pool_fixture)
    if peers and not package_pair and os.environ.get('FC_VAULT_MODE') in ('crew','truck','horse','plane'):
        table_probe[counter]=(root/'tests/fixtures/FCQACountPiece.txt').read_bytes()
        table_probe[counter.with_name('FCQATruck.txt')]=(root/'tests/fixtures/FCQATruck.txt').read_bytes()
    scenario=os.environ.get('FC_VAULT_MODE') if peers else None
    if not package_pair and scenario in ('horse','plane'):
        if scenario=='horse':
            esp='Filthy Casual Buttercup.esp'
            source=root/'build/vehicle-vr/buttercup'
            rig=source/'Meshes/Creatures/FCButtercup'
            for file in rig.rglob('*'):
                if file.is_file():table_probe[mod/file.relative_to(source)]=file.read_bytes()
            table_probe[mod/rig.relative_to(source)/'Skeleton.nif']=(rig/'Skeleton.nif').read_bytes()
            table_probe[counter.with_name('FCButtercupCall.txt')]=(root/'vehicle-vr/FCButtercupCall.txt').read_bytes()
        else:
            esp='FC Jean Plane.esp'
            source=root/'build/flight-assets'
            kit=Path('meshes/FilthyCasual/jean-kit.nif')
            table_probe[mod/kit]=(source/kit).read_bytes()
            table_probe[aircraft]=(old/'mods/FC QA City construction/NVSE/user_defined_functions/FCVertibirdTest.txt').read_bytes()
            table_probe[jean]=(root/'tests/fixtures/FCJeanFixture.txt').read_bytes()
        table_probe[mod/esp]=(source/esp).read_bytes()
        for name in ('plugins.txt','loadorder.txt'):
            path=profile/name
            if esp in path.read_text(encoding='utf-8-sig'):raise RuntimeError('Already installed')
            table_probe[path]=path.read_bytes()+b'\r\n'+esp.encode()+b'\r\n'
    if '--widescreen' in sys.argv and '--flight' not in sys.argv and '--package-probe' not in sys.argv:
        # Film sessions reach the Vertibird without the whole flight test.
        if aircraft.exists():raise RuntimeError(aircraft)
        table_probe[aircraft]=(old/'mods/FC QA City construction/NVSE/user_defined_functions/FCVertibirdTest.txt').read_bytes()
    new_dirs={d for p in table_probe for d in p.parents if mod in d.parents and not d.exists()}
    def restore_dirs():
        for d in sorted(new_dirs,key=lambda d:-len(d.parts)):
            if d.is_dir() and not any(d.iterdir()):d.rmdir()
    files.extend(table_probe)
    if peers:files.append(prefs)
    if (peers and os.environ.get('FC_VAULT_MODE')) or '--qa-only' in sys.argv:
        slots=['autosave','FC_BareTry']
        if peers:
            slots.extend(('TTWVR_MP_FCOne__Courier','TTWVR_MatchReturn','TTWVR_Host_FCOne'))
        for stem in slots:
            for ext in ('.fos','.nvse','.fos.bak','.nvse.bak'):
                files.append(profile/'saves'/(stem+ext))
    saved={p:p.read_bytes() if p.exists() else None for p in files}
    # Keep recovery copies until cleanup succeeds, including launcher timeouts.
    for recoverable in (native/'TTWVR.state',mo/'ModOrganizer.ini',profile/'FalloutCustom.ini'):
        if saved.get(recoverable) is not None:
            (session/('restore-'+recoverable.name)).write_bytes(saved[recoverable])
    def state(file='state.json'):
        for _ in range(15):
            try:
                data=json.loads((session/file).read_bytes())
                if file!='pool-equipment.json' or len(data.get('items',[]))==24:return data
            except FileNotFoundError:return {}
            except (OSError,ValueError):pass
            time.sleep(.015)
        return {}
    def ttr(line):
        # Native inbox can be on a different volume.
        other=inbox.with_suffix('.fc-private')
        if other.exists() and other.read_bytes()==b'console qqq':other.unlink()
        with other.open('x') as f:f.write('console '+line)
        try:other.rename(inbox)
        finally:other.unlink(missing_ok=True)
        for _ in range(230):
            if not inbox.exists():return
            time.sleep(.1)
        if inbox.exists() and inbox.read_bytes()==('console '+line).encode():inbox.unlink()
        raise RuntimeError('Console timeout '+line)
    def xr(*lines):
        seq=state()['cmdSeq']+len(lines)
        # The simulator polls the last-write timestamp independently of
        # rendering. Publish complete batches, never a truncated live file.
        pending=session/'xr-batch.tmp'
        path=session/'command.txt'
        with pending.open('x') as output:output.write('\n'.join(lines)+'\n')
        try:
            for attempt in range(60):
                try:
                    pending.replace(path)
                    break
                except PermissionError:
                    if attempt==59:raise
                    time.sleep(.01)
        finally:
            pending.unlink(missing_ok=True)
        for _ in range(300):
            time.sleep(.01)
            ack=state()
            if ack.get('cmdSeq',0)>=seq:
                if ack.get('lastCmdError'):raise RuntimeError(ack)
                return
        raise RuntimeError(('XR timeout',seq,ack.get('cmdSeq'),ack.get('lastCmdError'),lines))
    render=(donor if menu_baseline else mod)/'NVSE/Plugins/TTWVR/TTWVR.ini'
    render_dirs=[d for d in render.parents if donor in d.parents and not d.exists()]
    reduced='--reduced' in sys.argv
    if reduced:
        render.parent.mkdir(parents=True,exist_ok=True)
        config=(dll.parent/'TTWVR/TTWVR.ini').read_bytes()
        if '--package-probe' in sys.argv and os.getenv('FC_QA_FLASHLIGHT')=='1' and os.getenv('FC_QA_FLASHLIGHT_RT')=='1':
            config=config.replace(b'Ray Tracing=Off',b'Ray Tracing=On')
            if b'Ray Tracing=On' not in config or '--raster' in sys.argv:
                raise RuntimeError('Expected ray tracing in private flashlight fixture')
        if '--archery' in sys.argv:
            config=config.replace(b'Resolution=150%',b'Resolution=100%')
        if '--no-dlss' in sys.argv:
            config=config.replace(b'Upscaler=DLSS',b'Upscaler=Off')+b'\r\n[DLSS]\r\nbEnabled=0\r\n'
        if '--hands-only' in sys.argv:
            config=config.replace(b'Full Body=On',b'Full Body=Off')
        if '--package-probe' in sys.argv and '--widescreen' not in sys.argv:
            config=config.replace(b'Frame Gen=On',b'Frame Gen=Off').replace(b'Fov Render=75%',b'Fov Render=100%')
            if '--compact' in sys.argv:
                config=config.replace(b'Resolution=100%',b'Resolution=75%')
        if package_pair or (os.getenv('FC_TOUR_QA') and os.getenv('FC_QA_MP_LOG')=='1'):
            config+=b'\r\n[General]\r\niLogLevel=3\r\n'
            if b'Voice=Off' not in config:raise RuntimeError('Verify disabled voice before running a pair')
        if '--widescreen' in sys.argv:
            # 1.3.1 always draws a 4:3 screen of 2944 x 2208 and always upscales.
            # Spend the graphics memory on real detail, never on invented frames.
            for was,now in ((b'Resolution=100%',b'Resolution='+os.environ.get('FC_FILM_SCALE','80').encode()+b'%'),
                            (b'Upscaler=Off',b'Upscaler=DLSS'),(b'bEnabled=0',b'bEnabled=1'),
                            (b'Upscaler Level=Performance',b'Upscaler Level=Quality'),(b'Fov Render=75%',b'Fov Render=100%'),(b'Frame Gen=On',b'Frame Gen=Off')):
                if config.count(was)!=1:raise RuntimeError(('Unexpected film setting',was))
                config=config.replace(was,now)
        with render.open('xb') as f:f.write(config.replace(b'Resolution=175%',b'Resolution=100%').replace(b'Ray Tracing=On',b'Ray Tracing=Off' if '--raster' in sys.argv else b'Ray Tracing=On'))
    try:
        if mode and not c.windll.kernel32.WritePrivateProfileStringW('Driving','ExperimentalArcadeHandling','1' if mode=='arcade' else '0',str(driving)):
            raise RuntimeError('Private handling option failed')
        for path,data in table_probe.items():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        if '--combined-slot' in sys.argv:
            races_qa.order_private_plugins(profile,mod,saved)
        if package_pair:
            # The private VFS helper runs the pair driver directly.
            import re
            if profile.resolve()!=root/'work/package-qa/profiles/FC Private Playtest':
                raise RuntimeError('No copied profile')
            prefs.write_bytes(re.sub(rb'(?im)^(bSaveOn\w+=)1\b',rb'\g<1>0',saved[prefs]))
            os.environ['FC_QA_PEERS']='2'
        elif peers:
            if not (profile/'saves/FC_Stocked.fos').is_file():raise RuntimeError('Requires existing private fixture')
            # One MO2 session owns both children. The helper runs inside its VFS.
            ini=mo/'ModOrganizer.ini'
            for original_file in files:
                if saved[original_file] is not None:(session/('restore-'+original_file.name)).write_bytes(saved[original_file])
            cfg=saved[ini]
            helper=root/'tests/qa-peers.py'
            if ' ' in str(helper):raise RuntimeError('Use a checkout without spaces for the helper')
            for key,previous,new in [('binary',(game/'nvse_loader.exe').as_posix(),Path(sys.executable).as_posix()),('arguments','',helper.as_posix())]:
                line=('1\\'+key+'=').encode()
                if cfg.splitlines().count(line+previous.encode())!=1:raise RuntimeError('Unexpected QA executable')
                cfg=b''.join(line+new.encode()+row[len(line)+len(previous):] if row.rstrip(b'\r\n')==line+previous.encode() else row for row in cfg.splitlines(True))
            import re
            prefs.write_bytes(re.sub(rb'(?im)^(bSaveOn\w+=)1\b',rb'\g<1>0',saved[prefs]))
            ini.write_bytes(cfg)
            os.environ['FC_QA_PEERS']='2'
        pi=launch()
    except BaseException:
        for p in (mo/'ModOrganizer.ini',prefs,*table_probe) if peers else table_probe:
            if private_native and p==mo/'ModOrganizer.ini':continue
            if saved[p] is None:p.unlink(missing_ok=True)
            else:p.write_bytes(saved[p])
        restore_dirs()
        if reduced:render.unlink(missing_ok=True)
        raise
    k=c.WinDLL('kernel32')
    handle=w.HANDLE(pi.process)
    live=False
    game_handle=None
    try:
        if peers:
            report=session/'peers.txt'
            prev=''
            for _ in range(1800 if package_pair else 750 if os.environ.get('FC_VAULT_MODE') else 540):
                if (session/'record-pair').exists() and not (session/'rolling').exists():
                    from pair_capture import record
                    try:record(root,session)
                    except Exception as e:
                        print('Capture error',repr(e),flush=True)
                        (session/'rolling').touch()
                        (session/'capture-error').touch()
                        (session/'recorded').touch()

                if report.exists():
                    data=report.read_text(errors='replace')
                    if data!=prev:print(data[len(prev):],end='',flush=True)
                    prev=data
                if k.WaitForSingleObject(handle,500)==0 or (session/'done').exists():break
            if report.exists():print(report.read_text(errors='replace')[len(prev):],flush=True)
            if package_pair:
                source=session/'network-result.json'
                if not (session/'done').exists() or not source.is_file():
                    raise RuntimeError('Pair ended without a diagnostic result')
                evidence=json.loads(source.read_text())
                if evidence.get('archive')!=os.environ['FC_QA_EXPECTED_ARCHIVE'] or evidence.get('mode')!=scenario:
                    raise RuntimeError('Wrong network result')
                # Keep the filmed take and the gameplay exercise independent.
                # A failed camera, scratch or rejoin attempt cannot displace
                # the other run's receipt. Both have a fixed current slot.
                kind=scenario
                if scenario=='coop' and os.getenv('FC_PAIR_EYES')=='1':kind='coop-film'
                if scenario=='pool' and os.getenv('FC_QA_PAIR_REMATCH')=='1':kind='pool-rematch'
                if scenario=='pool' and os.getenv('FC_QA_PAIR_SCRATCH')=='1':kind='pool-scratch'
                if scenario=='pool' and kind=='pool' and os.getenv('FC_QA_PAIR_SITE','1')!='1':
                    kind='pool-away'
                target=root/'work/release-audit'/('pair-'+kind+'.json')
                if target.resolve()!=target:raise RuntimeError('Unexpected receipt path')
                target.write_text(json.dumps(evidence,indent=2))
                if not evidence.get('passed'):raise RuntimeError('Network action failed')
                print('Gameplay result',scenario,'passed. Exit check', (session/'done').read_text(),flush=True)
                if (session/'done').read_text()!='pass':raise RuntimeError('Peer exit check failed')
                return
            # A measured gameplay exchange is reviewable even if a process
            # subsequently crashes on exit. Retain the real exit results.
            proof=session/'vault.json'
            if (session/'done').exists() and proof.exists() and not (session/'capture-error').exists():
                from verify_vault import check_gameplay
                data=json.loads(proof.read_text())
                check_gameplay(data)
                if os.environ.get('FC_QA_PEER_HASHES'):
                    from datetime import datetime,timezone
                    expected=json.loads(os.environ['FC_QA_PEER_HASHES'])
                    for loaded in data['plugins']:
                        if any(loaded.get(k)!=v for k,v in expected.items()):
                            raise RuntimeError('Mismatched headset plugins')
                    data['testedUtc']=datetime.now(timezone.utc).isoformat(timespec='seconds')
                    data['simulator']=os.environ['FC_QA_EXPECTED_XRSIM']
                    data['recommendedEyeSize']=list(eye_size)
                    data['candidate']=json.loads(os.environ['FC_QA_PEER_IDENTITY'])
                    if data['mode']=='pool':
                        if any(f.read_bytes()!=b for f,b in pool_fixture.items()):
                            raise RuntimeError('Two-client pool overlay changed during play')
                        data['poolOverlay']={f.relative_to(mod).as_posix():hashlib.sha256(b).hexdigest()
                                             for f,b in pool_fixture.items()}
                    out=root/'outputs'/('Candidate-Pair-'+data['mode']+'.json')
                    temp=out.with_suffix('.tmp')
                    temp.write_text(json.dumps(data,indent=2))
                    temp.replace(out)
                    print('Peer gameplay',data['mode'],data['pids'],'clean',data.get('cleanExits'),flush=True)
                if data['disconnected'] and 'cleanExits' in data and os.environ.get('FC_PAIR_FILM')=='1':
                    review=root/'outputs'/('Gameplay-'+data['mode'])
                    shutil.copyfile(session/'vault.mp4',review.with_suffix('.mp4'))
                    shutil.copyfile(proof,review.with_suffix('.json'))
            if not (session/'done').is_file() or (session/'done').read_text()!='pass':raise RuntimeError('Peer test failed')
            if (session/'capture-error').exists():raise RuntimeError('Capture error')
            if (session/'vault.json').exists() and not os.environ.get('FC_QA_PEER_HASHES'):
                target=root/'outputs'/('Vault-'+os.environ['FC_VAULT_MODE'])
                if os.environ.get('FC_PAIR_FILM')=='1':
                    (session/'vault.mp4').replace(target.with_suffix('.mp4'))
                (session/'vault.json').replace(target.with_suffix('.json'))
            return
        # Optional worlds add minutes to a cold load. Giving up early strands the staged profile.
        for _ in range(3650 if '--package-probe' in sys.argv else 900 if os.environ.get('FC_WASTE_WORLDS') else 300):
            if state().get('sessionRunning'):
                live=True
                break
            if k.WaitForSingleObject(handle,500)==0:break
        if not live:
            code=w.DWORD()
            k.GetExitCodeProcess(handle,c.byref(code))
            raise RuntimeError(f'No simulator session, MO2 code {code.value:X}')
        pid=state()['pid']
        k.OpenProcess.restype=w.HANDLE
        game_handle=w.HANDLE(k.OpenProcess(0x101001,False,pid))
        path=c.create_unicode_buffer(1024)
        size=w.DWORD(1024)
        if not k.QueryFullProcessImageNameW(game_handle,0,path,c.byref(size)) or Path(path.value)!=game/'FalloutNV.exe':
            game_handle=None
            raise RuntimeError('Unexpected session owner')
        print('XR running',pid,flush=True)
        xr('spectator off','capture off','capture layers off','input clear','head pose 0 1.15 0 0 -18 0','hand l grip pose -.22 .84 -.30 0 12 0','hand r grip pose .22 .84 -.30 0 -12 0')
        time.sleep(3)
        xr('btn a press 150')
        if '--menu-quit' in sys.argv:
            time.sleep(9)
            # tasklist /m omits WOW64 DLLs on this host. Query the already
            # validated game PID and report only its two relevant module names.
            modules=subprocess.check_output([shutil.which('pwsh') or 'powershell','-NoProfile','-NonInteractive','-Command',
                f"(Get-Process -Id {int(pid)}).Modules.ModuleName | Where-Object {{$_ -in 'TTWVR.dll','SeatedControls.dll','kNVSE.dll','LOD Fixes.dll','JohnnyGuitar.dll'}}"],
                text=True,creationflags=subprocess.CREATE_NO_WINDOW).lower().splitlines()
            if 'ttwvr.dll' not in modules or ('seatedcontrols.dll' in modules)==menu_baseline:
                raise RuntimeError('Unexpected menu module set')
            print('Menu module check',pid,'host only' if menu_baseline else 'candidate',flush=True)
            if menu_baseline:
                print('Menu dependencies',sorted(modules),flush=True)
                for flag,dll in [('--menu-no-lod','lod fixes.dll'),('--menu-no-knvse','knvse.dll'),
                                 ('--menu-no-jg','johnnyguitar.dll')]:
                    if (dll in modules)==(flag in menu_omit):raise RuntimeError(('Unexpected menu dependency',dll))
            return
        stocked=(profile/'saves/FC_Stocked.fos').exists()
        tour_only='--cold-tour' in sys.argv
        if tour_only and not (profile/'saves/FC_Watchpost.fos').exists():raise RuntimeError('Missing watchpost')
        direct='--saloon-recipe' in sys.argv or '--private-cases' in sys.argv and cases[0] in (
            'center-cap','field-roundtrip','bottle-handoff','bottle-impact-runtime','height-menu-runtime','flashlight-reach','field-movement')
        initial=(next(key for key,group in regression_saves.items() if cases[0] in group) if direct
                 else cold['name'] if cold and cold.get('reload') else 'FC_Watchpost' if tour_only
                 else 'FC_Stocked' if stocked else 'FC_Ready_Pool')
        if house_test:
            # Do not enqueue a second menu action in the frame that accepts
            # the initial prompt. Observe the native title menu first.
            time.sleep(3)
            marker_file=session/'house-title.txt'
            ttr(f'WriteStringToFile "{marker_file.as_posix()}" 0 "%g" (GetActiveMenuMode)')
            time.sleep(.7)
            print('House start menu',marker_file.read_text().strip() if marker_file.is_file() else 'unavailable',flush=True)
        if os.environ.get('FC_QA_STOCK_RELOADS'):
            # None of our plugins answer here, so the game itself says when it is back in play.
            mode=session/'stock-mode.txt'
            changes=os.environ.get('FC_QA_STOCK_PREPARE')
            if changes:
                # Start somewhere, change something, then reload that instead: 'coc Cell; command; command'.
                first,*rest=(line.strip() for line in changes.split(';'))
                ttr(first)
                time.sleep(20)
                for line in ('CloseAllMenus',*rest):
                    ttr(line)
                    time.sleep(1)
                initial='FC_BareTry'
                ttr('save '+initial)
                time.sleep(4)
                print('PREPARED',changes,(profile/'saves'/(initial+'.fos')).stat().st_size,flush=True)
            if os.environ.get('FC_QA_STOCK_EDGE'):
                import runpy
                runpy.run_path(str(root/'work/bench/edge.py'))['look'](ttr,xr,pid)
            for n in range(int(os.environ['FC_QA_STOCK_RELOADS'])):
                ttr('load '+os.environ.get('FC_QA_STOCK_SAVE',initial))
                time.sleep(11)
                mode.unlink(missing_ok=True)
                for _ in range(40):
                    if k.WaitForSingleObject(game_handle,0)==0:raise RuntimeError(f'Game exited on stock load {n+1}')
                    ttr(f'WriteStringToFile "{mode.as_posix()}" 0 "%g" (GetActiveMenuMode)')
                    time.sleep(.5)
                    if mode.is_file() and mode.read_text().strip()=='0':break
                else:raise RuntimeError('Timed out on a stock load')
                print('STOCK LOADED',n+1,flush=True)
            ttr('qqq')
            raise RuntimeError('Stock reloads finished')
        control_probe='--package-probe' in sys.argv and os.getenv('FC_QA_ROUTE')=='control'
        if control_probe:
            import installer_qa
            if installer_qa.CONTROL_START=='title':
                marker=session/'stock-title.txt'
                for _ in range(36):
                    if k.WaitForSingleObject(game_handle,0)==0:raise RuntimeError('Control closed before the title menu')
                    time.sleep(.65)
                    ttr(f'WriteStringToFile "{marker.as_posix()}" 0 "%g" (GetActiveMenuMode)')
                    time.sleep(.32)
                    if marker.is_file() and marker.read_text().strip()=='1013':break
                else:raise RuntimeError('The control never reached title')
                installer_qa.check_control(pid)
                print('CONTROL TITLE',pid,'1013',flush=True)
                return
            if installer_qa.CONTROL_START=='fresh':initial='FC_Fresh'
        ttr('load '+initial)
        if control_probe:
            import headset_candidate, installer_qa
            mode=session/'stock-mode.txt'
            time.sleep(11)
            for _ in range(60):
                if k.WaitForSingleObject(game_handle,0)==0:raise RuntimeError('Game exited on control load')
                ttr(f'WriteStringToFile "{mode.as_posix()}" 0 "%g" (GetActiveMenuMode)')
                time.sleep(.5)
                if mode.is_file() and mode.read_text().strip()=='0':break
            else:raise RuntimeError('Timed out loading the control game')
            mods=installer_qa.check_control(pid)
            print('CONTROL LOADED',initial,mods,flush=True)
            xr('head to 0 1.25 0 32 -14 0 1050')
            time.sleep(5)
            xr('head to 0 1.15 0 0 -18 0 1050')
            time.sleep(4)
            if '--pause-quit' in sys.argv:
                from pause_quit import check
                def query(text):
                    if text=='GetActiveMenuMode':
                        mode.unlink(missing_ok=True)
                        ttr(f'WriteStringToFile "{mode.as_posix()}" 0 "%g" (GetActiveMenuMode)')
                        time.sleep(.3)
                        return float(mode.read_text().strip()) if mode.is_file() else None
                    if not text.startswith('WriteStringToFile "'):raise RuntimeError(text)
                    ttr(text)
                    time.sleep(.25)
                    return 1
                check(session,ttr,query,lambda _:None,lambda ms:k.WaitForSingleObject(game_handle,ms)==0,'--return-first' in sys.argv)
            return
        def await_play():
            (session/'addon-state.json').unlink(missing_ok=True)
            time.sleep(11)
            for _ in range(385 if '--package-probe' in sys.argv else 42):
                if k.WaitForSingleObject(game_handle,0)==0:raise RuntimeError('Game exited on load')
                if not (session/'game-command.txt').exists():(session/'game-command.txt').write_text('sc_state')
                time.sleep(.65)
                if state('addon-state.json').get('menu')==0:return
            raise RuntimeError(f"Timed out loading gameplay, last state={str(state('addon-state.json'))[:320]}")
        await_play()
        print('core',str(state('addon-state.json'))[:330],flush=True)
        if state('addon-state.json').get('menu')!=0:raise RuntimeError('Save not in gameplay')
        ttr('CloseAllMenus')
        ttr('player.SetWeaponOut 0')
        if '--archery' not in sys.argv and not pete and not headset_smoke and not direct and not tour_only and not (cold and cold.get('reload')):
            ttr('player.MoveTo 00107D7B 135 0 -24')
            ttr('player.SetAngle Z 270')
        for ids,count in [] if stocked or direct else [('4346 434F E3778 4335 4333 E9C3B CD53A 7EA24 4326 421C 20423',1),('4241 8ED03 20772 6B53C 4240 E86F2',80),('15169 15167 15168 15165 15198 151A3 1519E 103B1E CB05C',6),('F',1500)]:
            for item in ids.split():ttr(f'player.AddItem {item.zfill(8)} {count} 1')
        time.sleep(2)
        if not stocked and not direct:
            ttr('save FC_Stocked')
            time.sleep(4)
        print('save files',[(p.name,p.stat().st_size) for p in (profile/'saves').glob('FC_Stocked.*')],flush=True)
        def core():
            inbox=session/'game-command.txt'
            path=session/'addon-state.json'
            if inbox.exists():raise RuntimeError('Pending game command while requesting state')
            before=path.stat().st_mtime_ns if path.exists() else None
            pending=session/'sc-state.pending'
            with pending.open('x') as f:f.write('sc_state')
            try:pending.rename(inbox)
            finally:pending.unlink(missing_ok=True)
            time.sleep(.35)
            end=time.monotonic()+5
            while time.monotonic()<end:
                if not inbox.exists() and path.exists() and path.stat().st_mtime_ns!=before:
                    data=state('addon-state.json')
                    if data.get('pid')==pid:return data
                time.sleep(.03)
            raise RuntimeError('Missing fresh add-on state from current game')
        def take(label):
            for attempt in range(3):
                try:
                    return take_once(label)
                except RuntimeError as exc:
                    if (attempt==2 or '--qa-only' not in sys.argv or
                            not label.startswith(('cockpit','races-')) or
                            not str(exc).startswith(('Incomplete stereo feed','Uneven stereo feed',
                                                     'Insufficient time in the composed-eye feed'))):raise
                    print(label,'rejected stereo take',str(exc),flush=True)
                    time.sleep(1)
        def take_once(label):
            # Stereo QA, 2 s per view. Keep only one compressed take at a time.
            xr('video on')
            clip=session/'eyes.mp4'
            try:
                subprocess.run([sys.executable,str(root/'tests/record-eyes.py'),'--eye','stereo','--fps','10','--pid',str(pid),'--out',str(clip),'--seconds','2'],check=True,timeout=25,stdout=subprocess.DEVNULL)
                if '--qa-only' in sys.argv:
                    import stereo_window
                    info=json.loads(clip.with_suffix('.json').read_text())
                    if (stereo_window.verify(info,pid,2)!=(20,0) or
                            stereo_window.review(clip)[0]!=20):
                        raise RuntimeError('Incomplete stereo feed for '+label)
                    print('Stereo view',label,'20 distinct pairs',flush=True)
                    if label=='flashlight-start':
                        stereo_window.check_display(clip)
                subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(clip),'-vf','fps=1,scale=1640:-2,tile=1x2','-frames:v','1',str(session/(label+'.jpg'))],check=True,timeout=15)
                if ('--archery' in sys.argv and label.startswith('archery-')) or os.environ.get('FC_REVIEW_SHEETS')=='1' and label in {
                        'parity-wrist','parity-reading','parity-full','parity-controller','cockpit','cockpit-jean','cockpit-grip',
                        'seat','front','home-interior','home-exterior','vault-floor','guards','mixed','rack6','rack10','rack1'}:
                    target=root/'work/eye-review'
                    target.mkdir(exist_ok=True)
                    shutil.copyfile(session/(label+'.jpg'),target/(label+'.jpg'))
            finally:
                xr('video off')
                clip.unlink(missing_ok=True)
        def face_target(x,y,pitch=-6):
            import math
            xr('input clear','head pose 0 1.14 0 0 -6 0')
            time.sleep(.55)
            angle=math.degrees(math.atan2(x-expr('player.GetPos X'),y-expr('player.GetPos Y')))
            yaw=(expr('player.GetAngle Z')-angle+180)%360-180
            xr(f'head to 0 1.14 0 {yaw} {pitch} 0 1200')
            time.sleep(1.5)
        import re
        def expr(expression):
            log=game/'SeatedControls.log'
            offset=log.stat().st_size
            many=isinstance(expression,tuple)
            queries=expression if many else (expression,)
            if many and ('--races' not in sys.argv or not 1<=len(queries)<=16 or
                         len(set(queries))!=len(queries) or
                         any((not q.startswith(('Get','player.Get','player.Is','player.HasPerk','ModelHasBlock')) and
                              not (os.getenv('FC_TOUR_QA') and re.fullmatch(
                                r'(?:\(GetFormFromMod "Fallout(?:3|NV)\.esm" "[0-9A-F]{6}"\)\.'
                                r'(?:GetParentCell|GetDead|GetDisabled|IsInCombat|GetCurrentAIPackage|GetCurrentStablePackage|'
                                r'GetSitting|GetDialogueTarget|GetIsGhost|GetSleeping|GetUnconscious|GetShouldAttack player|GetPos [XYZ])'
                                r'|PlayerRef\.AuxVarGetFlt "_FC_TourWon[0-9]{3}_[012]")',q)))
                             or '\n' in q or '\r' in q for q in queries)):
                raise ValueError('Expected distinct private read-only race queries')
            # The native reader consumes and deletes the inbox on sight.
            # Publish a complete command exactly once, even for PlaceAtMe.
            inbox=session/'game-command.txt'
            pending=session/'expr.pending'
            with pending.open('x') as f:f.write('\n'.join('expr '+q for q in queries))
            try:
                for attempt in range(100):
                    try:
                        pending.rename(inbox)
                        break
                    except FileExistsError:
                        if attempt==99:raise
                        time.sleep(.04)
            finally:
                pending.unlink(missing_ok=True)
            # A first-use recipe list can stall the game for considerably
            # longer than the ordinary inbox timeout. Let that one read
            # finish so the craft probe can report the stall, close the menu
            # and reject it on latency without overwriting a pending command.
            diagnostic=(expression=='GetActiveMenuMode' and '--the-long-haul' in sys.argv
                        and os.getenv('FC_WASTE_CASE','').startswith(('craft','stockcraft','baselinecraft')))
            # A cell load can defer inbox processing past the ordinary 8 s.
            # Wait for the single response and record the latency. Never
            # reissue a command while a world or its terrain is loading.
            transition='--the-long-haul' in sys.argv and expression in (
                'player.GetAngle Z','player.GetParentWorldspace','player.GetParentCell',
                'GetGlobalValue FCWLock','GetActiveMenuMode')
            read_start=time.monotonic()
            for _ in range(1125 if diagnostic else 500 if transition else 375):    # A busy computer can take half a minute over a new place.
                time.sleep(.08)
                with log.open('rb') as f:
                    f.seek(offset)
                    text=f.read().decode(errors='ignore')
                values=[]
                for query in queries:
                    r=re.search('TEST EXPR '+re.escape(query)+r' => ok=1 type=(\d+) number=([^ ]+) form=([0-9A-Fa-f]+)',text)
                    if not r:break
                    if r[1]=='3' and '--races' in sys.argv:
                        if '\n' not in text[r.end():]:break
                        values.append(text[r.end():].splitlines()[0].removeprefix(' text='))
                    else:values.append(r[3] if r[1]=='2' else float(r[2]))
                if len(values)==len(queries):
                    elapsed=time.monotonic()-read_start
                    if elapsed>3:print('Native read wait',expression,round(elapsed,2),flush=True)
                    return values if many else values[0]
            raise RuntimeError('No expression '+query)
        expr.batch=lambda *queries:expr(queries)
        if '--races' in sys.argv:
            rig=races_qa.check(root,session,pid,ttr,xr,state,expr,core,take,await_play,cold)
            if '--private-cases' not in sys.argv and '--pause-quit' not in sys.argv:return
        elif '--archery' in sys.argv:
            archery_qa.check(root,session,pid,ttr,xr,state,expr,core,take,await_play,cold)
            return
        if '--the-long-haul' in sys.argv and '--races' not in sys.argv:
            waste_playtest.check(root,session,pid,ttr,xr,state,expr,core,take,await_play,cold)
            if '--pause-quit' not in sys.argv:return
        if pete:
            easy_pete.run(root,session,pid,ttr,xr,state,expr,await_play)
            if '--pause-quit' not in sys.argv:return
        if '--save-restart' in sys.argv:
            import stocked_restart
            stocked_restart.check(cold,pid,xr,ttr,expr,core)
        if '--pause-quit' in sys.argv:
            if '--qa-only' not in sys.argv or peers:
                raise ValueError('Use --pause-quit with one private QA client')
            from pause_quit import check
            check(session,ttr,expr,take,lambda ms:k.WaitForSingleObject(game_handle,ms)==0,
                  '--return-first' in sys.argv)
            return
        if '--field-parity' in sys.argv:
            from field_parity import check
            check(xr,ttr,state,take,pid,core)
            return
        if headset_smoke:
            info=core()
            if info.get('pid')!=pid or not info.get('book',{}).get('form') or not info.get('featureMask'):
                raise RuntimeError('Missing headset candidate reader or feature state')
            smoke['pid']=pid
            smoke['manifest']=candidate['digest'](candidate['manifest'])
            smoke['modules']=candidate['loaded_modules'](pid)
            installed=json.loads(candidate['manifest'].read_text())
            content=[name for name in installed if name.lower().endswith('.esp')]
            for esp in content:
                if expr(f'IsModLoaded "{esp}"')!=1:raise RuntimeError('Inactive '+esp)
            smoke['plugins']=content
            smoke['mask']=info['featureMask']
            print('Combined profile loaded',pid,info['featureMask'],len(smoke['modules']),'modules',len(content),'ESPs',flush=True)
            from field_parity import enter_quick,raise_wrist,tap_pipboy
            # No menu dispatch or console toggle. Use the same gestures as
            # the first-session card in the actual stocked profile.
            for wrist in (False,True):
                xr('input clear','head pose 0 1.11 0 0 -10 0',
                   'hand l grip pose -.23 .75 -.27 0 24 -8','hand r grip pose .2 .78 -.3 0 18 9')
                time.sleep(.9)
                raise_wrist(xr)
                if not wrist:
                    tap_pipboy(xr)
                    if not core()['menu']:raise RuntimeError('Trigger tap did not open the full Pip-Boy')
                    xr('head to 0 1.11 0 0 -10 0 800','hand r to grip .22 .80 -.28 0 -50 0 720')
                    time.sleep(1.05)
                presses=enter_quick(xr,state,pid,wrist)
                if wrist:
                    xr('hand l to grip .16 1.045 -.36 -137.95 19.6 -167.1 1050',
                       'hand r to grip .32 .72 -.24 5 36 9 950','head to 0 1.11 0 6 -31 0 950')
                    time.sleep(1.35)
                page=state('wrist-settings-state.json')
                if (page.get('pid')!=pid or page.get('title')!='FILTHY / QUICK' or
                    'onArm' not in page or bool(page['onArm'])!=wrist or page.get('selected')!=0 or
                    len(page['labels'])!=9 or not all(row.strip() for row in page['labels'])):
                    raise RuntimeError(('Quick page failed',page))
                print('Headset slot Quick',wrist,presses,page['labels'],flush=True)
                take('headset-wrist' if wrist else 'headset-quick')
                if wrist:
                    if page['labels']!=smoke['quick']:raise RuntimeError('Wrist Quick rows differ')
                    smoke.update(wristGrips=presses,wristQuick=page['labels'],wristFrames=20)
                    xr('head to 0 1.11 0 0 -10 0 850','hand l to grip -.23 .75 -.27 0 24 -8 800')
                    time.sleep(1.3)
                else:
                    smoke.update(menuGrips=presses,quick=page['labels'],stereoFrames=20)
                    tap_pipboy(xr)
                if core()['menu']:raise RuntimeError(('Controller did not return to play',wrist))
            smoke['quickViaControllers']=True
            # Use the stocked profile's own inventory and launcher paths.
            # Open, page and cancel without taking an item or writing a save.
            xr('input clear','head pose 0 1.1 0 0 -9 0',
               'hand l grip pose -0.35 0.60 -0.10 0 0 0','hand r grip pose 0.35 0.60 -0.10 0 0 0')
            time.sleep(.55)
            for hand,key,hold,tap in ((0,'aid','r','l'),(1,'weapons','l','r')):
                for button,delay in [(hold+' on',.18),(tap+' on',.09),(tap+' off',.11),(tap+' on',.15)]:
                    xr('thumbrest '+button)
                    time.sleep(delay)
                xr('thumbrest l off','thumbrest r off')
                time.sleep(.45)
                selector=core()
                slots=[p['slot'] for p in selector['previews']]
                original=[p['form'] for p in selector['previews']]
                if (selector['openHand']!=hand or slots!=list(range(7)) or
                        selector['wheelPages']<2 or selector['wheelPage']!=0):
                    raise RuntimeError(('Missing stocked wheel',key,slots,selector['openHand']))
                take('headset-'+key)
                for button,expected in [('a',1),('x',0)]:
                    xr('btn '+button+' press 170')
                    time.sleep(.5)
                    current=core()
                    forms=[p['form'] for p in current['previews']]
                    if (current['openHand']!=hand or current['wheelPage']!=expected or
                            (forms==original)!=(expected==0) or len(forms)<2 or
                            [p['slot'] for p in current['previews']].count(6)!=1):
                        raise RuntimeError(('Headset paging failed',key,expected,forms))
                xr('btn b press 170')
                time.sleep(.5)
                end=core()
                if end['openHand']!=-1 or end['previews'] or end['menu']:
                    raise RuntimeError('Headset wheel did not dismiss: '+key)
                guide=[r for r in (game/'SeatedControls.log').read_text(errors='replace').splitlines() if 'WHEEL guide' in r]
                if guide:raise RuntimeError(('Unexpected headset wheel markers',guide[-3:]))
                smoke[key]=dict(slots=slots,pages=selector['wheelPages'],closed=True,stereoFrames=20,markers=False)
                print('Headset slot',key,smoke[key],flush=True)
            # Exercise the exit the player actually uses, after returning to play.
            from pause_quit import check
            check(session,ttr,expr,take,lambda ms:k.WaitForSingleObject(game_handle,ms)==0)
            smoke['quitViaPause']=True
            return
        if '--saloon-recipe' in sys.argv:
            def bench():
                path=session/'field-state.txt'
                path.unlink(missing_ok=True)
                (session/'field-probe').touch(exist_ok=False)
                for _ in range(80):
                    if path.exists():
                        data=list(map(float,path.read_text().split()))
                        print('Workbench',data,flush=True)
                        if len(data)!=7 or data[0]<0 or data[1]<0 or data[2]<=0:
                            raise RuntimeError('Invalid inventory or missing recipe')
                        return data
                    time.sleep(.1)
                raise RuntimeError('No workbench diagnostics')
            if initial!='SC_QA_fixture':raise RuntimeError('Missing direct workbench fixture')
            ttr('cow WastelandNV -16 -3')
            await_play()
            ttr('player.SetPosEx -64200 -11660 7320')
            ttr('player.SetAV Repair 80')
            ttr('player.AddItem 00022103 2 1')
            before=bench()
            if before[0]<2:raise RuntimeError('Missing empty bottles')
            print('Recipe entry',expr('GetActiveMenuMode'),state().get('frame'),flush=True)
            ttr('player.ShowRecipeMenu 0013B2C1')
            time.sleep(1)
            print('Recipe frame',state().get('frame'),flush=True)
            ttr('ClickMenuButton "TutorialMenu#3" 1')
            time.sleep(.3)
            for _ in range(15):
                selected=bench()
                if selected[4]==before[2]:break
                ttr('ClickMenuButton "RecipeMenu#2" 1')
            else:raise RuntimeError('Drinking glass recipe not found')
            ttr('ClickMenuButton "RecipeMenu#7" 1')
            time.sleep(.45)
            ttr('ClickMenuButton "QuantityMenu#4" 1')
            time.sleep(.5)
            made=bench()
            if made[:2]!=[before[0]-2,before[1]+1]:
                raise RuntimeError('Incorrect workbench transaction')
            return
        if '--private-cases' in sys.argv:
            failed=[]
            for case in cases:
                xr('input clear','head valid on','profile touch')
                print('Starting',case,flush=True)
                claims=session/'assertions.jsonl'
                claims.unlink(missing_ok=True)
                env=dict(os.environ,FC_PRIVATE_REGRESSION='1',FC_QA_PROFILE_SAVES=str(profile/'saves'),
                         FC_QA_CORE_CANDIDATE='1' if '--core-candidate' in sys.argv else '0',
                         FC_QA_READER_GRIP='1' if '--reader-grip' in sys.argv else '0',
                         FC_QA_GLASS_CYCLE='1' if '--glass-cycle' in sys.argv else '0',
                         FC_QA_GLASS_CROWDED='1' if '--glass-crowded' in sys.argv else '0',
                         FC_QA_READER_LIGHT='1' if '--reader-light' in sys.argv else '0',
                         FC_QA_STEREO='1' if '--qa-stereo' in sys.argv else '0',
                         FC_QA_BOTTLE_GRIP='1' if '--grip-review' in sys.argv else '0',
                         FC_QA_LAMP_WALL='1' if '--lamp-wall' in sys.argv else '0',
                         FC_QA_LAMP_ROCK='1' if '--lamp-rock' in sys.argv else '0',
                         FC_QA_LAMP_LIMIT=('30' if '--lamp-long' in sys.argv else '15') if '--lamp-bounds' in sys.argv else '',
                         FC_QA_BOOK_LOAD_OPEN='1' if '--reload-open-book' in sys.argv else '0',
                         FC_QA_INITIAL_SAVE=initial if case==cases[0] else '')
                window=nullcontext()
                if case=='field-movement':
                    if len(cases)!=1 or initial!='FC_RC18_Clean_Goodsprings':
                        raise ValueError('Run field movement on its own private save')
                    ttr('cow WastelandNV -14 -20')
                    await_play()
                if '--qa-stereo' in sys.argv:
                    import stereo_window
                    if len(cases)!=1 or case not in ('book-contacts','center-cap','wheel-pages','bottle-handoff'):
                        raise ValueError('Select just one reader, bottle or wheel check')
                    label='bottle-half-stereo' if '--half-eye' in sys.argv else case+'-stereo'
                    if '--grip-review' in sys.argv:
                        if case!='bottle-handoff':raise ValueError('Use grip review with the bottle check')
                        label='bottle-grip-stereo'
                    if '--wheel-daylight' in sys.argv:
                        if case!='wheel-pages' or initial!='FC_Stocked':
                            raise ValueError('Daylight wheels need the same stocked inventory as the saloon')
                        ttr('cow WastelandNV -14 -20')
                        await_play()
                        ttr('set GameHour to 12')
                        if expr('player.IsInInterior')!=0 or not 12<=expr('GameHour')<13:
                            raise RuntimeError('Daylight wheel test did not reach the exterior at noon')
                        label='wheel-daylight-stereo'
                    window=stereo_window.sample(session,xr,pid,label,105 if case=='bottle-handoff' else 32,10)
                result=None
                try:
                    with window:
                        result=subprocess.run([shutil.which('pwsh') or 'powershell','-NoProfile','-NonInteractive','-File',str(root/'tests'/(case+'.ps1'))],
                            env=env,capture_output=True,text=True,errors='replace',timeout=220,creationflags=subprocess.CREATE_NO_WINDOW)
                except subprocess.TimeoutExpired:
                    print('Case',case,'timeout',flush=True)
                    failed.append(case)
                    continue
                except RuntimeError:
                    # An aborted action also leaves a short stereo take. Keep
                    # the script's error visible alongside the capture error.
                    if result is not None:
                        print('Stereo case',case,'script exit',result.returncode,flush=True)
                        for line in result.stdout.splitlines():
                            if line.startswith(('Replacement pose:','Turned pose:','Bottle hold ')):print(line,flush=True)
                        print(result.stdout[-1600:],result.stderr[-1600:],flush=True)
                    raise
                checks=[json.loads(line) for line in claims.read_text(encoding='utf-8-sig').splitlines()] if claims.exists() else []
                count=sum(row['pass'] is True for row in checks)
                unavailable=[line for line in result.stdout.splitlines() if 'UNAVAILABLE' in line]
                if unavailable:print(unavailable)
                if case in ('book-contacts','controls-book-pickup','center-cap','bottle-handoff'):
                    for line in result.stdout.splitlines():
                        if line.startswith(('Book ','Table=','Transfer ','Pickup try=','Selecting ','Replacement pose:','Turned pose:','Drink notification:','Bottle hold ')):print(line,flush=True)
                    if case=='bottle-handoff' and '--core-candidate' in sys.argv:
                        moves=[line for line in (game/'SeatedControls.log').read_text(errors='replace').splitlines()
                               if 'EMPTY BOTTLE adjusted=' in line]
                        for line in moves:print(line,flush=True)
                        if result.returncode==0 and (len(moves)!=4 or any('adjusted=1 ' not in line for line in moves)):
                            raise RuntimeError('Expected exactly one native handoff correction per drink')
                if case in ('field-roundtrip','flashlight-reach','field-movement'):
                    for line in result.stdout.splitlines():
                        if line.startswith(('Timing ','Shadow ','left eye:','right eye:','Movement ')):print(line,flush=True)
                if case=='eyebot-native-capture':
                    for line in result.stdout.splitlines():
                        if line.startswith(('Captured ','Export {')):print(line,flush=True)
                if '--wheel-markers' in sys.argv and case in ('center-cap','wheel-pages') and len(cases)==1:
                    records=[s.split('] ',1)[-1] for s in (game/'SeatedControls.log').read_text(errors='replace').splitlines()
                             if 'WHEEL guide' in s]
                    masks=[int(r.split('mask=')[1].split()[0]) for r in records if 'mask=' in r]
                    print('Wheel guide masks',masks,flush=True)
                    if '--enable-wheel-markers' not in sys.argv:
                        if records:raise RuntimeError('Disabled wheel guide visible')
                    elif len(records)!=len(masks) or not ({127,64} if case=='center-cap' else {127,65}).issubset(masks):
                        raise RuntimeError('Missing full or partial wheel guide')
                if case=='bottle-impact-runtime':
                    for line in (game/'SeatedControls.log').read_text(errors='replace').splitlines():
                        if 'BOTTLE IMPACT ' in line:print('Glass impact',line.split('BOTTLE IMPACT ',1)[1],flush=True)
                        if 'BOTTLE DECAL ' in line:print('Glass impact',line.split('BOTTLE DECAL ',1)[1].split(' tx=')[0],flush=True)
                print('Case',case,'exit',result.returncode,'assertions',count,flush=True)
                if case=='book-contacts' and not result.returncode and '--reader-light' in sys.argv:
                    import reader_light
                    reader_light.report(session,'--paper-test' in sys.argv)
                print(result.stdout[-280:],result.stderr[-620:],flush=True)
                if result.returncode or not count or count!=len(checks) or unavailable:
                    addon=state('addon-state.json')
                    if case=='bottle-impact-runtime':
                        log=(game/'SeatedControls.log').read_text(errors='replace').splitlines()
                        samples=[line for line in log if 'BOTTLE SAMPLE' in line]
                        # The ordinary verdict only reports changes at contact.
                        # Include the actual trajectory either side of peak speed.
                        trajectories={}
                        for line in samples:
                            match=re.search(r'ref=(\w+).*?velocity=([-\d.]+) ([-\d.]+) ([-\d.]+)',line)
                            if match:
                                # Repeated drops can reuse a just-deleted form ID.
                                if 'dt=' in line and float(line.split('dt=',1)[1].split()[0])>1:
                                    trajectories[match[1]]=[]
                                trajectories.setdefault(match[1],[]).append((sum(float(v)**2 for v in match.groups()[1:]),line))
                        for ref,track in trajectories.items():
                            peak=max(range(len(track)),key=lambda i:track[i][0])
                            print('Peak sample',ref,peak,len(track),[s for _,s in track[max(0,peak-2):peak+6]])
                        print('Tracked',addon.get('trackedBottles'),'samples',len(samples),
                              'contacts',sum('contact=1' in line for line in samples))
                        print('Strongest changes',sorted(samples,key=lambda x:float(x.rsplit('delta=',1)[1]))[-3:])
                        print('Impact trace',[line for line in log if 'BOTTLE DECAL' in line or 'BOTTLE EFFECTS' in line][-3:])
                    print('Diagnostic',{k:addon.get(k) for k in ('menu','featureMask','mouthPoint','heldCenter','mouthArmed','mouthDistance','openHand','gestureGameplayAllowed','emptyPoseError','emptyRotationError')})
                    if case=='center-cap':
                        print('Selection log',[line for line in (game/'SeatedControls.log').read_text(errors='replace').splitlines() if any(term in line for term in ('TOUCH ','Hand','NATIVE AID','UI (muted)','STIM'))][-14:])
                    if case=='bottle-handoff':
                        print('Bottle handoff',{k:addon.get(k) for k in ('aidHand','aidGripLatch','nativeGrabHand','nativeGrabRef','nativeGrabBase','emptyBottleRef','bottleBreaks')})
                    if case in ('controls-book-pickup','center-cap','bottle-handoff'):
                        for file in [native/'TTWVR.log',game/'SeatedControls.log']:
                            if file.exists():
                                lines=file.read_text(errors='replace').splitlines()
                                print(file.name,[s[:240] for s in lines if any(k in s.lower() for k in ('grab','book ','clutter','release','pull '))][-16:])
                    failed.append(case)
            if failed:raise RuntimeError('Incomplete cases '+str(failed))
            if '--race-case' in sys.argv:
                rig.verify(int(sys.argv[sys.argv.index('--race-case')+1]))
                print('Body preserved after',cases[0],flush=True)
            return
        if cold and cold.get('reload'):
            import math
            def home_probe(action,slot=0):
                return expr(f'Call (CompileScript "FilthyCasual/Forts/House.txt") {action} {slot} 0')
            def door_distance():return expr('Call (CompileScript "FCHousePose.txt") 5')
            def fixtures():
                flags=[home_probe(5,i) for i in range(3)]
                print('Restored fixtures',flags,flush=True)
                if home_probe(0)!=2 or flags!=[0,0,0]:raise RuntimeError('Interior lost')
                if expr('player.GetItemCount SpareParts')!=cold['balance']:raise RuntimeError('Balance changed')
            if pid==cold['pid']:raise RuntimeError('Same process')
            fixtures()
            if '--sample-views' in sys.argv:take('home-interior')
            if expr('FCHomeExit.IsLoadDoor')!=1:raise RuntimeError('Unlinked inside')
            for cycle in range(3):
                ttr('FCHomeExit.Activate player')
                time.sleep(6)
                front=expr('player.AuxVarGetRef "_FCHomeDoor"')
                xyz=[expr('player.GetPos '+axis) for axis in 'XYZ']
                distance=door_distance()
                print('Cold return',cycle,front,xyz,distance,flush=True)
                if home_probe(0)!=1 or front!=cold['front'] or not 40<distance<185 or math.dist(xyz,cold['outside'])>20:
                    raise RuntimeError('Lost exterior link')
                if cycle==0 and '--sample-views' in sys.argv:
                    # The exit faces away from the building. Turn around
                    # before checking the exterior door in both eyes.
                    face_target(*(expr(f'Call (CompileScript "FCHousePose.txt") {i}') for i in (0,1)))
                    take('home-exterior')
                    xr('head pose 0 1.12 0 0 -10 0')
                ttr(front+'.Activate player')
                time.sleep(6)
                fixtures()
            print('Cold house PASS',cold['pid'],pid,flush=True)
            return
        pilot_faults=[]
        def film(label,seconds,motion,*,stereo_check=False,accept=None):
            # Opt-in, named campaign takes from the same isolated fixtures.
            # Never retain stereo diagnostics or incidental footage.
            selected=os.environ.get('FC_FILM_SHOTS','').split(',')
            reel=('--qa-only' in sys.argv and not peers and not stereo_check and
                  bool(re.fullmatch('FC-[A-Za-z0-9]+',label)) and label in selected)
            if reel:
                library=root/'work/waste-qa/shots'
                library.mkdir(parents=True,exist_ok=True)
                occupied=sum(f.stat().st_size for f in library.parent.rglob('*') if f.is_file())
                if seconds>32 or occupied+(seconds+6)*4_600_000>760_000_000:
                    raise RuntimeError('Inspect and retire other campaign takes first')
            if cold is not None or (not reel and '--qa-only' in sys.argv and
                    (('--ride-film' in sys.argv and label.startswith('FC-Ride')) or '--match-film' in sys.argv
                     or '--catalog' in sys.argv or ('--orders-only' in sys.argv and label=='FC-SteadyOrders'))):
                motion()
                return True
            eye='stereo' if stereo_check else 'right'
            sound='--sound' in sys.argv and not stereo_check
            if sound:label+='-Live'
            clip=session/(label+'.mp4')
            audio=None
            check_passenger=('--buttercup-party' in sys.argv and label.startswith('FC-RideTrail')) or ('--buckle' in sys.argv and label.startswith(('FC-Buckle','FC-JeanTakeoff')))
            if check_passenger:
                trace=session/'passenger-pose.csv'
                first=len(trace.read_bytes().splitlines()) if trace.exists() else 0
                driver_trace=session/'driver-contact.csv'
                driver_first=len(driver_trace.read_bytes().splitlines()) if driver_trace.exists() else 0
            variable=label.startswith('FC-MatchFull')
            stopFile=clip.with_suffix('.stop')
            # A rejected take may be retried with the same name. Do not let
            # the old ready signal start motion before the recorder is live.
            clip.with_suffix('.ready.json').unlink(missing_ok=True)
            if sound:
                audio=subprocess.Popen([str(root/'build/game-audio.exe'),str(pid),str(clip.with_suffix('.packets')),str(seconds+4),*([str(stopFile)] if variable else [])],stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
                if audio.stdout.readline().strip()!=b'ready':raise RuntimeError('Game audio activation failed')
            try:
                xr('video on')
                proc=subprocess.Popen([sys.executable,str(root/'tests/record-eyes.py'),*(['--encoder','h264_nvenc'] if seconds>56 or '--sync-test' in sys.argv else []),*(['--stop-file',str(stopFile)] if variable else []),'--eye',eye,'--fps','24' if reel or label.startswith(('FC-Wheel','FC-PracticeStroke','FC-Watchpost','FC-Match','FC-Ride','FC-Beam','FC-Automatic','FC-Book','FC-LightMenu','FC-Steady','FC-Buckle','FC-SeatAudit','FC-JeanTakeoff','FC-Whiskey','FC-Park','FC-Smash')) else '30','--pid',str(pid),'--out',str(clip),'--seconds',str(seconds)],creationflags=subprocess.CREATE_NO_WINDOW)
                try:
                    for _ in range(180):
                        if clip.with_suffix('.ready.json').exists():break
                        if proc.poll() is not None:raise RuntimeError('No final eye')
                        time.sleep(.05)
                    else:raise RuntimeError('Recorder timeout')
                    motion()
                finally:
                    if variable:stopFile.touch()
                    if proc.wait(timeout=seconds+15):raise RuntimeError('Failed capture')
                meta=state(label+'.json')
                if meta['eye']!=eye or any(f['projectionViews']!=2 for f in meta['frames']):raise RuntimeError('Incomplete source')
                print('Final eye',label,meta['encodedFrames'],'repeated',meta['repeatedFrames'])
                if audio:
                    xr('video off')
                    if audio.wait(timeout=6):raise RuntimeError('Audio error')
                    from game_sound import mux
                    mux(clip,meta)
                if '--qa-only' in sys.argv and label.startswith(('FC-JeanTakeoff','FC-BuckleAir','FC-Flyby','FC-DriverTurn','FC-CabinTurn')):
                    from pilot_motion import check as check_pilot
                    pilot_faults.extend(check_pilot(session,meta))
                    if label.startswith('FC-JeanTakeoff'):
                        from pilot_motion import inspect_jean
                        pilot_faults.extend(inspect_jean(session,clip,meta))
                    print('Seated motion faults',pilot_faults,flush=True)
                if meta['repeatedFrames']>.05*meta['encodedFrames']:
                    print('Rejected for uneven cadence',label)
                    return False
                if check_passenger:
                    from passenger_check import check
                    check(session,first)
                    from passenger_check import driver
                    vehicle=state('bighorner-state.json').get('ref') if '--buttercup-party' in sys.argv else state('companion-seating.json').get('vehicle')
                    driver(session,driver_first,vehicle,meta)
                if label.startswith(('FC-BuckleProp','FC-JeanTakeoff')):
                    from jean_sound import analyze
                    if not analyze(clip):raise RuntimeError('Engine tone mismatch')
                if accept and not accept():return False
                if reel:
                    if (meta['pid']!=pid or meta.get('transportVersion')!=2 or meta['eye']!='right' or
                            min(meta['width'],meta['height'])<774 or not meta['frames']):
                        raise RuntimeError('Missing current composed right eye')
                    dest=library/(label.lower()+'.mp4')
                    clip.replace(dest)
                    dest.with_suffix('.json').write_text(json.dumps(meta))
                elif '--qa-only' not in sys.argv:
                    target=root/('work' if stereo_check else 'outputs')/(label+'.mp4')
                    if '--exchange' in sys.argv and label.startswith('FC-SteadyRack') and sound:
                        target=target.with_name(target.name.replace('FC-SteadyRack','FC-CrewRack'))
                    # Windows readers can briefly hold the preceding take open.
                    for attempt in range(21):
                        try:
                            clip.replace(target)
                            break
                        except PermissionError:
                            if attempt==20:raise
                            time.sleep(.25)
                return True
            finally:
                if audio and audio.poll() is None:audio.kill();audio.wait()
                xr('video off')
                if '--qa-only' in sys.argv:
                    for suffix in ('.mp4','.json','.ready.json','.packets','.wav','.mux.mp4','.stop'):
                        clip.with_suffix(suffix).unlink(missing_ok=True)
        if '--throws' in sys.argv:
            ttr('cow WastelandNV -14 -20')
            time.sleep(7)
            ttr('CloseAllMenus')
            ttr('set GameHour to 16')
            ttr('player.SetWeaponOut 0')
            ttr('tdetect')
            ttr('tgm')
            xr('input clear','head pose 0 1.12 0 0 -10 0','hand l grip pose -.21 .73 -.23 -8 51 -7','hand r grip pose .21 .94 -.38 9 46 5')
            time.sleep(1)
            names=re.findall(r'FC_THROW\((\w+),',(root/'heavy_throws.def').read_text())
            log=game/'SeatedControls.log'
            def recent(offset):
                with log.open('rb') as f:
                    f.seek(offset)
                    return f.read().decode(errors='ignore')
            def options(mode,hard):
                offset=log.stat().st_size
                (session/'game-command.txt').write_text(f'sc_throw_options {mode} {hard}')
                for _ in range(32):
                    time.sleep(.08)
                    if f'HEAVY options mode={mode} hard={hard}' in recent(offset):return
                raise RuntimeError('Wrist setting change failed '+recent(offset)[-350:])
            def stage(index):
                xr('hand r grip pose .21 .96 -.38 9 46 5','grip r 1')
                (session/'game-command.txt').write_text('sc_test_throw '+str(index))
                time.sleep(.82)
            def pitch():
                time.sleep(.86)
                xr('hand r to grip .39 1.12 -.20 11 23 6 650','head to .012 1.13 .008 -2 -6 0 660')
                time.sleep(.69)
                xr(f'hand r to grip .28 {top} -.79 -4 -6 13 165','grip r squeeze 95','head to .006 1.14 -.02 3 -10 0 710')
                time.sleep(.21)
                xr('hand r to grip .25 .74 -.37 -9 52 0 720')
                time.sleep(.8)
                xr('head to 0 1.12 0 1 -8 0 930')
            selection=sys.argv[sys.argv.index('--throws')+1:][:1]
            subset=(['Prime']+names if selection==['all'] else
                    selection[0].split(',') if selection and not selection[0].startswith('--') else ['Mini'])
            options(1,1)
            options(2,0)
            options(0,0)
            if '--drop' in sys.argv:
                options(1,0)
                start=log.stat().st_size
                stage(0)
                def soft():
                    time.sleep(.95)
                    xr('grip r 0','head to .05 1.09 -.06 -12 -59 0 810')
                    time.sleep(1.55)
                if '--film-drop' in sys.argv:
                    if not film('FC-SteadyThrowDrop',4,soft):raise RuntimeError('Uneven drop')
                else:soft()
                sample=recent(start)
                if 'HEAVY held Mini count=1' not in sample or 'result=1' not in sample or 'HEAVY hit' in sample:
                    raise RuntimeError('Gentle drop failed '+sample[-300:])
                print('Gentle drop stayed inert',flush=True)
                if '--film-drop' in sys.argv:
                    ttr('player.SetPosEx -53000 -79080 5410')
                    time.sleep(2)
            clean='--clear-flash' in sys.argv
            failed=[]
            if clean:ttr('sisme 0')
            try:
                for step,name in enumerate(subset):
                    prime=name=='Prime'
                    index=0 if prime else names.index(name)
                    options(2 if prime else 1,int('--hard' in sys.argv))
                    top=1.47 if index<5 else (1.3,1.36,1.41)[index%3]
                    ttr('player.SetAngle Z '+str([112,76,126,64,90,104,135][step%7]))
                    if step%4==0:ttr('set GameHour to '+str(([18,8] if clean else [16,10,18,13,17,11])[(step//4)%(2 if clean else 6)]))
                    xr('head pose 0 1.12 0 0 -13 0','grip r 0')
                    time.sleep(.55)
                    for attempt in range(2):
                        offset=log.stat().st_size
                        stage(index)
                        title='FC-SteadyThrow'+('Clear' if clean else 'Hard' if '--hard' in sys.argv else '')+name
                        def accepted():
                            text=recent(offset)
                            hits=re.findall(r'HEAVY hit (\w+) fx=(\w+) ok=1',text)
                            wanted='08c815' if prime else re.findall(r'0x([0-9a-f]+)',[x for x in (root/'heavy_throws.def').read_text().splitlines() if x.startswith('FC_THROW(')][index])[1]
                            return (f'HEAVY held {names[index]} count=1' in text and len(hits)==1
                                    and hits[0][1].lower().endswith(wanted) and text.count('HEAVY hit ')==1
                                    and 'ref='+hits[0][0] in text and 'result=2' in text)
                        ok=film(title,8 if index<5 else 7,pitch,accept=accepted)
                        lines=[x for x in recent(offset).splitlines() if 'HEAVY ' in x]
                        print(name,ok,*lines[-(1 if ok else 5):],flush=True)
                        if ok:break
                        top=1.32
                    if not ok:failed.append(name)
            finally:
                if clean:ttr('sisme 1')
            if failed:raise RuntimeError('Unconfirmed throws '+','.join(failed))
            return
        if '--book-film' in sys.argv:
            ttr('cow WastelandNV -14 -20')
            time.sleep(7)
            ttr('CloseAllMenus')
            ttr('set GameHour to 17')
            xr('input clear','head pose 0 1.11 0 0 -21 0','hand l grip pose -.16 .68 -.33 78.74 13.11 -130.72','hand r grip pose .2 .74 -.36 0 30 0')
            info=core()['book']
            item=f"{info['form']:08X}"
            if not info['form']:raise RuntimeError('No book installed')
            if not expr('player.GetItemCount '+item):ttr('player.AddItem '+item+' 1 1')
            ttr('player.EquipItem '+item)
            ttr('player.SetWeaponOut 1')
            time.sleep(4)
            print('Book',core()['book'])
            if not core()['book']['active']:raise RuntimeError('No book')
            def leaf():
                xr('hand l to grip -.13 .84 -.41 78.74 13.11 -130.72 2450','head to .015 1.11 -.02 -3 -22 0 2400')
                time.sleep(3.6)
                xr('hand l to grip -.13 .84 -.41 78.74 13.11 -109.72 1300')
                time.sleep(1.55)
                for _ in range(3):
                    xr('trigger r .94')
                    time.sleep(.29)
                    xr('trigger r 0')
                    time.sleep(1.92)
                    print('Page',str(core()['book'])[:145])
            film('FC-Book',15,leaf)
            return
        if '--light-menu' in sys.argv:
            xr('input clear','head pose 0 1.16 0 0 -8 0','hand r grip pose .19 .76 -.26 4 25 6','hand l grip pose -.24 .73 -.23 4 25 6')
            time.sleep(.8)
            ttr('TogglePipBoy 1002')
            time.sleep(1)
            xr('trigger r .99')
            for _ in range(8):
                time.sleep(.35)
                xr('grip r 1')
                time.sleep(.2)
                xr('grip r 0')
                time.sleep(.55)
                page=state('wrist-settings-state.json')
                if page.get('title')=='FILTHY / QUICK':break
            xr('trigger r 0')
            if page.get('title')!='FILTHY / QUICK':raise RuntimeError(page.get('title'))
            def hit(button):
                ttr('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
                time.sleep(.85)
                view=state('wrist-settings-state.json')
                print('UI',button,view.get('title'),view.get('selected'),view.get('values',[])[:6])
                return view
            if '--light-menu' in sys.argv:
                def configure():
                    for button in (7151,7171,7172,7173,7174,7173,7173,7173,7174,7175,7118):
                        hit(button)
                        time.sleep(.89)
                film('FC-LightMenu',23,configure)
                ttr('CloseAllMenus')
                time.sleep(1.5)
                if '--distance' not in sys.argv:return
        if '--beam-film' in sys.argv:
            import math
            xr('input clear','head pose 0 1.16 0 0 -11 0','hand l grip pose -.24 1.04 -.36 10 13 -6','hand r grip pose .23 .72 -.29 0 22 0')
            ttr('TogglePipBoyLight 1')
            time.sleep(1.4)
            def step(row,count):
                marker=session/'light-step.json'
                marker.unlink(missing_ok=True)
                (session/'game-command.txt').write_text(f'sc_test_light {row} {count}')
                for _ in range(60):
                    time.sleep(.05)
                    result=state(marker.name)
                    if result.get('row')==row:return result['value']
                raise RuntimeError('LIGHT control did not respond')
            def demonstrate(name,sequence):
                marks=[]
                def run_steps():
                    start=time.monotonic()
                    for i,(row,count) in enumerate(sequence):
                        value=step(row,count)
                        stamp=round(time.monotonic()-start,3)
                        print('Light',name,stamp,row,value)
                        marks.append([stamp,row,value])
                        time.sleep(max(.1,start+(i+1)*3.35-time.monotonic()))
                if film('FC-Beam'+name,math.ceil(3.35*len(sequence))+1,run_steps):
                    (root/'outputs'/('FC-Beam'+name+'.json')).write_text(json.dumps(marks))
            if '--midnight' in sys.argv:
                ttr('tdetect')
                ttr('TogglePipBoyLight 0')
                ttr('cow WastelandNV -14 -20')
                time.sleep(7)
                ttr('set GameHour to 0')
                ttr('player.SetAngle Z 0')
                xr('head pose 0 1.16 0 0 -18 0','hand l grip pose -.19 1.05 -.4 0 -16 -7')
                time.sleep(4)
                def sweep():
                    time.sleep(1.3)
                    ttr('TogglePipBoyLight 1')
                    for yaw,pitch in ((-19,6),(16,-8),(-7,-25),(6,-39),(0,-13)):
                        xr(f'head to 0 1.15 0 {yaw*.55} -15 0 1900',f'hand l to grip -.21 1.07 -.42 {yaw} {pitch} -7 1650')
                        time.sleep(1.8)
                        print('Beam',core()['wristLight'].get('direction'))
                film('FC-BeamMidnight',14,sweep)
                xr('hand l to grip -.22 1.16 -.45 8 -30 -7 900','head to 0 1.16 0 0 -10 0 900')
                time.sleep(1.1)
                demonstrate('Dunes',[(2,-10),(2,25),(2,-15),(3,-2),(3,7),(3,-5)])
                xr('hand l to grip -.22 1.07 -.43 8 -13 -7 850')
                time.sleep(1)
                demonstrate('Neon',[(4,1),(4,1),(4,1),(4,1)])
                ttr('TogglePipBoyLight 0')
                ttr('set GameHour to 9')
                time.sleep(3)
                xr('head pose 0 1.15 0 0 -44 0','hand l grip pose -.23 .7 -.22 0 35 0')
                for heading in (270,90):
                    ttr(f'player.SetAngle Z {heading}')
                    time.sleep(1)
                    demonstrate('Shadow'+str(heading),[(7,-1),(7,1)])
                if '--herd' not in sys.argv and '--drive' not in sys.argv:return
            elif '--distance' in sys.argv:
                if '--light-menu' in sys.argv:
                    step(3,-1)
                    step(1,15)
                for aim_index,pitch in enumerate((-24,-40,-54)):
                    xr(f'hand l to grip -.22 1.13 -.42 0 {pitch} -8 600')
                    time.sleep(1)
                    print('Aim',pitch,core()['wristLight'].get('direction'))
                    demonstrate('Far'+str(aim_index),[(3,-2),(3,7),(3,-5)])
                ttr('TogglePipBoyLight 0')
                return
            if '--midnight' not in sys.argv:
                demonstrate('Color',[(4,0),(4,1),(4,1),(4,1),(4,1)])
                demonstrate('Shape',[(2,-10),(2,25),(1,-10),(1,27),(2,-15)])
                xr('hand l to grip -.24 1.06 -.37 8 0 -6 750','head to 0 1.16 0 0 -3 0 750')
                time.sleep(1)
                demonstrate('Reach',[(3,-2),(3,7),(3,-7),(3,2)])
                demonstrate('Mount',[(5,10),(6,4),(5,-10),(6,-4),(7,-1),(7,1)])
                ttr('TogglePipBoyLight 0')
                if '--auto-film' not in sys.argv and '--ride-film' not in sys.argv:return
        if '--steady' in sys.argv and '--herd' not in sys.argv:
            xr('input clear','head pose 0 1.16 0 0 -18 0','hand l grip pose -.19 .88 -.34 12 24 -20','hand r grip pose .19 .87 -.34 -12 24 20')
            time.sleep(1)
            def touch():
                time.sleep(1.1)
                for side in ('l','r'):
                    xr('touch '+side+' index on','touch '+side+' primary on')
                    time.sleep(1.15)
                    for value in (.2,.44,.65,.8,.95):
                        xr(f'grip {side} {value}')
                        time.sleep(.11)
                    time.sleep(1.1)
                    xr('grip '+side+' 0','touch '+side+' primary off','touch '+side+' index off')
                    time.sleep(1.35)
            film('FC-SteadyHands',12,touch)
        if '--auto-film' in sys.argv:
            # Use the game's existing QA item and wheel commands in the unsaved outdoor fixture.
            ttr('cow WastelandNV -14 -20')
            await_play()
            ttr('CloseAllMenus')
            ttr('set GameHour to 11')
            # Leave both hands clear while sc_pick is in flight. A real wheel
            # touch can otherwise equip another weapon before the command.
            xr('input clear','head pose 0 1.16 0 0 -13 0','hand l grip pose -.38 .52 -.06 0 5 -10','hand r grip pose .38 .52 -.06 -6 5 5')
            time.sleep(.5)
            for cmd in ('sc_weapons','sc_pick 0000434F'):
                mailbox=session/'game-command.txt'
                with mailbox.open('x') as out:out.write(cmd)
                for _ in range(80):
                    time.sleep(.1)
                    if not mailbox.exists():break
                else:raise RuntimeError('Weapon selection command was not acknowledged')
                if cmd=='sc_weapons' and core().get('openHand')!=1:
                    raise RuntimeError('Weapon wheel failed to open before automatic reload')
            # Equipping the form precedes drawing it. The native draw can
            # initialize the magazine after GetEquippedObject changes.
            for _ in range(20):
                current=core()
                equipped=expr('player.GetEquippedObject 5')
                drawn=expr('player.IsWeaponOut')
                if (equipped=='0000434F' and current.get('openHand')==-1 and drawn==1 and
                        current.get('gestureGameplayAllowed') and expr('player.GetCurrentAmmoRounds')>0):break
            else:raise RuntimeError(('Pistol not ready',equipped,drawn,current.get('openHand'),current.get('menu'),
                                     current.get('gestureGameplayAllowed'),expr('player.GetCurrentAmmoRounds')))
            if current['manualReload']:raise RuntimeError('Expected automatic reload mode')
            xr('hand l grip pose -.22 .67 -.2 0 35 -10','hand r grip pose .21 .85 -.34 -6 18 5')
            time.sleep(1)
            ttr('player.SetCurrentAmmoRounds 1')
            rounds=expr('player.GetCurrentAmmoRounds')
            if rounds!=1:raise RuntimeError(('One-round fixture failed',rounds,expr('player.IsWeaponOut'),
                                             expr('player.GetEquippedObject 5')))
            def automatic():
                xr('hand r to grip .17 .94 -.39 -6 12 4 1400')
                time.sleep(1.8)
                xr('trigger r pull 230')
                time.sleep(3)
                count=expr('player.GetCurrentAmmoRounds')
                print('Automatic before 1 after',count)
                if count!=12:raise RuntimeError('Native automatic refill failed')
                xr('hand r to grip .23 .92 -.32 -9 28 5 1440')
            if '--qa-stereo' in sys.argv:
                import stereo_window
                with stereo_window.sample(session,xr,pid,'automatic-stereo',12,6):
                    time.sleep(1)
                    automatic()
                    time.sleep(2)
            elif not film('FC-SteadyAuto' if '--steady' in sys.argv else 'FC-Automatic',8,automatic):
                raise RuntimeError('Automatic reload cadence')
            if '--ride-film' not in sys.argv:return
        if '--catalog' in sys.argv or '--lamp-film' in sys.argv:
            ttr('CloseAllMenus')
            ttr('player.SetWeaponOut 0')
            xr('input clear','head pose 0 1.16 0 0 -15 0','hand l grip pose -.18 1 -.34 8 24 -20','hand r grip pose .18 1 -.34 -8 24 20')
            time.sleep(1)
            def hands():
                for side in ('l','r'):
                    time.sleep(1)
                    xr('touch '+side+' index on','touch '+side+' primary on','grip '+side+' .35')
                    time.sleep(1)
                    xr('grip '+side+' .85')
                    time.sleep(1.25)
                    xr('touch '+side+' index off','touch '+side+' primary off','grip '+side+' 0')
                xr('hand l to grip -.13 1.04 -.37 7 8 40 1560','hand r to grip .13 1.04 -.37 -7 8 -40 1560')
                time.sleep(1.65)
                xr('grip l .92','grip r .92')
                time.sleep(1.25)
                xr('input clear')
            if '--catalog' in sys.argv:film('FC-Hands',11,hands)
            def beam():
                time.sleep(1.2)
                ttr('TogglePipBoyLight 1')
                for x,y,yaw,pitch in [(-.28,1.01,29,6),(-.15,.91,-18,21),(-.26,1.09,12,-4)]:
                    xr(f'hand l to grip {x} {y} -.36 {yaw} {pitch} -6 2450',f'head to 0 1.16 0 {yaw*.5} {-pitch*.7} 0 2550')
                    time.sleep(2.8)
                ttr('TogglePipBoyLight 0')
            if core()['featureMask']&(1<<14):film('FC-Light',12,beam)
        if '--catalog' in sys.argv:
            xr('input clear','head pose 0 1.16 0 0 -8 0','hand r grip pose .19 .76 -.26 4 25 6','hand l grip pose -.24 .73 -.23 4 25 6')
            time.sleep(.8)
            ttr('TogglePipBoy 1002')
            time.sleep(1)
            xr('trigger r .99')
            for _ in range(8):
                time.sleep(.35)
                xr('grip r 1')
                time.sleep(.2)
                xr('grip r 0')
                time.sleep(.55)
                page=state('wrist-settings-state.json')
                if page.get('title')=='FILTHY / QUICK':break
            xr('trigger r 0')
            if page.get('title')!='FILTHY / QUICK':raise RuntimeError(page.get('title'))
            def hit(button):
                ttr('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
                time.sleep(.85)
                view=state('wrist-settings-state.json')
                print('UI',button,view.get('title'),view.get('selected'),view.get('values',[])[:6])
                return view
            def modes():
                time.sleep(1.5)
                initial=state('wrist-settings-state.json')
                if initial['values'][0]=='MANUAL':
                    hit(7120)
                    if state('wrist-settings-state.json')['values'][0]!='AUTOMATIC':
                        raise RuntimeError('Could not establish automatic mode')
                for label,expect in [('Weapon tutorials',('MANUAL','ON')),('Weapon tutorials',('MANUAL','OFF')),('Weapon tutorials',('MANUAL','ON')),('Reload mode',('AUTOMATIC','OFF'))]:
                    page=state('wrist-settings-state.json')
                    first=7*(page['selected']//7) if page['title'].startswith('FILTHY / ') else max(0,min(page['selected']-3,page['count']-7))
                    if page['labels'].index(label)<first:
                        hit(7117)
                        first=0
                    view=hit(7120+page['labels'].index(label)-first)
                    for _ in range(10):
                        if (view['values'][0],view['values'][4])==expect:break
                        time.sleep(.1)
                        view=state('wrist-settings-state.json')
                    else:raise RuntimeError(('Reload pairing',view.get('values'),expect))
                    print('Reload pairing',label,expect,flush=True)
                    time.sleep(1.3)
            film('FC-ReloadModes',15,modes)
            for title,buttons in [('Comfort',[7151,7118,7152,7118]),('Gear',[7153,7118,7154,7155,7118]),('Quick',[7151,7150,7118])]:
                def browse():
                    for button in buttons:
                        page=hit(button)
                        print('Items',page.get('labels'))
                        time.sleep(2.38)
                film('FC-'+title,len(buttons)*4+1,browse)
            if '--submenus' in sys.argv:
                for title,buttons in [('Layouts',[7153,7120,7116,7154,7120]),('World',[7116,7155,7120,7116,7155,7122,7116,7155,7123])]:
                    film('FC-'+title,len(buttons)*4+1,browse)
            from field_parity import close_full
            close_full(xr,core,ttr)
            return
        if '--racks-film' in sys.argv:
            xr('head pose 0 1.15 0 6 -14 0','hand l grip pose -.23 .82 -.24 0 45 -19','hand r grip pose .22 .82 -.25 0 40 15')
            racks=[(7,'Trick'),(8,'Local')] if '--extra-modes' in sys.argv else [(1,'Eight'),(5,'Nine'),(9,'SixRed')]
            for key,kind in racks:
                expected=(key-1)%4+1
                (session/'pool-match-state.json').unlink(missing_ok=True)
                ttr(f'PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" {key}')
                for _ in range(18):
                    time.sleep(.45)
                    rack=state('pool-match-state.json')
                    if rack.get('rules')==(key-1)//4 and rack.get('mode')==expected:break
                print(kind,rack.get('rules'),rack.get('mode'),sum(b[4] for b in rack.get('balls',[])))
                if rack.get('rules')==(key-1)//4 and rack.get('mode')==expected:
                    def inspect():
                        xr('head to .047 1.15 -.073 -14 -23 1 3100')
                        time.sleep(3)
                        xr('head to .01 1.175 -.025 8 -16 0 3510')
                    if not film('FC-'+kind,7,inspect):raise RuntimeError('Rough rack opening')
                elif '--extra-modes' in sys.argv:raise RuntimeError('Rack did not open '+kind)
                xr('btn b press 240')
                time.sleep(1.7)
                xr('input clear')
        if '--vault-check' in sys.argv:
            def vault(action,slot=0,choice=0):
                value=expr(f'Call (CompileScript "FilthyCasual/Forts/Vault.txt") {action} {slot} {choice}')
                print('Vault',action,slot,choice,value)
                return value
            ttr('cow WastelandNV -14 -20')
            time.sleep(8)
            ttr('tdetect')
            ttr('player.SetWeaponOut 0')
            print('Vault plugin',expr('GetModIndex "FC Private Vault.esp"'))
            if '--paid' in sys.argv:
                ttr('set FCCityFreeBuilding to 0')
                ttr('player.AddItem SpareParts 73 1')
                balance=expr('player.GetItemCount SpareParts')
            else:ttr('set FCCityFreeBuilding to 1')
            ttr('player.SetAngle Z 0')
            if vault(0)!=0 or vault(1)!=1 or vault(0)!=1:raise RuntimeError('Hatch failed')
            origin=[expr('player.GetPos '+axis) for axis in 'XYZ']
            print('Native hatch',expr('player.AuxVarGetRef "_FCPrivateHatch"'),expr('FCVaultExit.IsLoadDoor'))
            ttr('set GameHour to 11')
            xr('head pose 0 1.12 0 0 -32 0')
            def enter():
                ref=expr('player.AuxVarGetRef "_FCPrivateHatch"')
                if not isinstance(ref,str) or expr('FCVaultExit.IsLoadDoor')!=1:raise RuntimeError('No linked door')
                ttr(ref+'.Activate player')
            if '--door-film' in sys.argv:
                film('FC-SteadyHatch',4,lambda:xr('head to 0 1.12 0 0 -45 0 2500'))
            enter()
            time.sleep(7)
            if vault(0)!=2:raise RuntimeError('Missing interior')
            print('Entry',expr('player.GetPos Z'))
            wrist_build='--wrist-build' in sys.argv
            if wrist_build and not {'--tour-check','--wrist-film'}<=set(sys.argv):raise ValueError('Missing wrist tour')
            for i in ((2,1) if wrist_build else (2,0,1)):
                if vault(5,i)!=0:raise RuntimeError('Expected empty bay')
                if vault(4,i,i+1)!=1 or vault(4,i,i+1)!=-4:raise RuntimeError('Bay failed')
                if vault(5,i)!=i+1:raise RuntimeError('Incorrect room on plan')
            if '--paid' in sys.argv and balance-expr('player.GetItemCount SpareParts')!=(61 if wrist_build else 73):raise RuntimeError('Incorrect vault charge')
            time.sleep(1)
            xr('head pose 0 1.12 0 0 -10 0')
            if '--door-film' in sys.argv:
                film('FC-SteadyVault',6,lambda:xr('head to 0 1.12 0 32 -9 0 3900'))
                xr('head pose 0 1.12 0 0 -10 0')
            if '--sample-views' in sys.argv:take('vault-floor')
            start=expr('player.GetPos Y')
            xr('stick l 0 .6')
            time.sleep(1.6)
            xr('stick l 0 0')
            end=expr('player.GetPos Y')
            print('Walk',start,end,expr('player.GetPos Z'))
            if abs(end-start)<60 or abs(expr('player.GetPos Z'))>100:raise RuntimeError('No floor traversal')
            ttr('player.SetPosEx 0 -158 12')
            time.sleep(1)
            ttr('FCVaultExit.Activate player')
            time.sleep(8)
            import math
            arrival=[expr('player.GetPos '+axis) for axis in 'XYZ']
            print('Door round trip',origin,arrival,math.dist(origin,arrival))
            if vault(0)!=1 or math.dist(origin,arrival)>80:raise RuntimeError('Did not return')
            if '--wrist-film' not in sys.argv:return
            if vault(2)!=1:raise RuntimeError('Reentry failed')
            time.sleep(7)
        if '--drive' in sys.argv or '--flight' in sys.argv or '--ride-film' in sys.argv or '--wrist-film' in sys.argv:
            xr('head pose 0 1.12 0 0 -9 0','hand l grip pose -.21 .73 -.23 -8 51 -7','hand r grip pose .21 .74 -.22 9 46 5')
            if '--strip' in sys.argv:ttr('cow WastelandNV -5 18')
            elif '--jean' in sys.argv:ttr('cow WastelandNV -13 -5')
            elif '--vault-check' not in sys.argv:ttr('cow WastelandNV -14 -20')
            time.sleep(7)
            ttr('player.SetWeaponOut 0')
            ttr('set GameHour to 10')
            if '--toast' in sys.argv:
                from buckle_film import drink
                ttr('tdetect')
                ttr('player.SetPosEx -51972 -19510 6218')
                ttr('set GameHour to 16.7')
                time.sleep(2)
                drink(film,xr,state,session,core,expr,ttr)
                return
            if '--strip' in sys.argv:
                ttr('set GameHour to 19.81')
                ttr('player.SetAngle Z 0')
            if '--drive' in sys.argv:
                if '--fleet' in sys.argv and '--short' not in sys.argv:
                    ttr('tdetect')
                    ttr('set GameHour to 16')
                    time.sleep(3)
                    def cast():
                        for toggle in (-1,1):
                            marker=session/'light-step.json'
                            marker.unlink(missing_ok=True)
                            (session/'game-command.txt').write_text(f'sc_test_light 7 {toggle}')
                            time.sleep(.5)
                            print('Head shadow',state(marker.name))
                            time.sleep(3)
                    for heading in (0,179):
                        xr(f'head pose 0 1.16 0 {heading} -43 0','hand l grip pose -.26 .68 -.23 0 40 -10','hand r grip pose .26 .68 -.23 0 40 10')
                        time.sleep(1.5)
                        film('FC-BeamSun'+str(heading),8,cast)
                    ttr('set GameHour to 11')
                if '--buckle' in sys.argv or ('--driver-turn' in sys.argv and
                        'FC-DriverTurn' in os.environ.get('FC_FILM_SHOTS','').split(',') and '--qa-only' in sys.argv):
                    ttr('player.AddItem 001264FE 1 1')
                    ttr('player.EquipItem 001264FE')
                    ttr('set GameHour to 10')
                fleet=[('Jeep','008966'),('Chase','00c8ac'),('Deathcar','007b0b')] if '--fleet' in sys.argv else [('Jeep','008966')]
                if '--short' in sys.argv:
                    ttr('tdetect')
                    fleet=[('Roadster','00e6bc'),('Chase','00c8ac')]
                if '--road-check' in sys.argv:
                    import math
                    ttr('tdetect')
                    catalog=(root/'vehicle-vr/fleet_catalog.hpp').read_text()
                    fleet=[(name,code) for code,name in re.findall(r'\{"([0-9A-F]{6})","([^"]+)"',catalog)]
                    if len(fleet)!=28:raise RuntimeError('Check fleet catalog')
                    if '--models' in sys.argv:
                        wanted=set(sys.argv[sys.argv.index('--models')+1].split(','))
                        fleet=[entry for entry in fleet if entry[0] in wanted]
                        if len(fleet)!=len(wanted):raise ValueError('Unknown model')
                    solo={'Roadster','Floor Buffer','Frontloader','Tractor','Street Cleaner','Fusion Flea','Rocket Cart'}
                    bikes={'Motorcycle','Classic Motorcycle','Chopper'}
                    roster='--roster-check' in sys.argv
                    if roster:
                        if '--crew' not in sys.argv or set(sys.argv)&{'--park-dog','--eyebot-crew','--buckle','--crew-film'}:
                            raise ValueError('Roster requires ordinary road checks with --crew')
                        from transport_roster import fixtures
                    actors=('SunnyRef','RexRef')
                    failures=[]
                for carname,model in fleet:
                    if '--road-check' in sys.argv:
                        print('Testing',carname)
                        scale=expr('player.GetScale')
                        xr('input clear')
                        ttr('player.SetPosEx -51970 -21300 6230' if '--jean' in sys.argv else 'player.SetPosEx -53775 -78192 5316')
                        ttr('player.SetAngle Z 0')
                        time.sleep(.8)
                        if '--portrait' in sys.argv:time.sleep(2)
                    if '--fleet' in sys.argv:
                        xr('input clear','head pose 0 1.13 0 0 -8 0')
                        ttr('player.SetAngle Z 0')
                    (session/'ground-radio.json').unlink(missing_ok=True)
                    jeep=expr(f'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "{model}") 1 220 0')
                    if not isinstance(jeep,str) or not int(jeep,16):raise RuntimeError(('No vehicle',carname))
                    print(carname,jeep)
                    time.sleep(1.5)
                    if '--jean' in sys.argv:ttr(jeep+'.SetAngle Z 0')
                    if '--road-check' in sys.argv:
                        expected=0 if '--crew' not in sys.argv or carname in solo else 1 if carname in bikes else 2
                        actors=('SunnyRef','RexRef')[:expected]
                        if '--brake-series' in sys.argv and '--park-dog' in sys.argv:raise ValueError('Separate waiting test')
                        ids=[0x104E85,0x10D8DF][:expected]
                        if roster and expected:
                            actors,ids=fixtures(carname,expected,expr,ttr,'--robot-roster' in sys.argv)
                            expected=len(ids)
                            pose=session/'passenger-pose.csv'
                            first=len(pose.read_bytes().splitlines()) if pose.exists() else 0
                        if '--eyebot-crew' in sys.argv:
                            bot=expr('player.PlaceAtMe 0010C769 1 140 0')
                            if not isinstance(bot,str) or not bot.startswith('FF'):raise RuntimeError('No ED-E fixture')
                            ttr('PlayerRef.AuxVarSetRef "*_FCQAED" '+bot)
                            actors+= (bot,)
                            ids.append(int(bot,16))
                            expected+=1
                        for index,actor in enumerate(actors[:expected]):
                            side=-1080 if '--late-crew' in sys.argv and index==0 else 310 if index else -310
                            ttr(f'{actor}.MoveTo {jeep} {side} {140 if index==2 else 0} 0')
                            ttr(actor+'.SetPlayerTeammate 1')
                            if actor=='RexRef' and '--qa-only' in sys.argv and '--park-dog' not in sys.argv:
                                from pilot_motion import hire_dog
                                hire_dog(ttr,expr,'--wait-order' in sys.argv)
                            elif '--follow-check' in sys.argv:ttr(actor+'.AddScriptPackage DefaultFollowPlayerClose')
                        wait_order='--wait-order' in sys.argv
                        if wait_order:
                            if '--qa-only' not in sys.argv or actors!=('SunnyRef','RexRef') or '--park-dog' in sys.argv:
                                raise RuntimeError('Use a two-seat private fixture for wait orders')
                            wait_start=[expr('RexRef.GetPos '+k) for k in 'XYZ']
                            expected=1
                        parked=expected==2 and '--park-dog' in sys.argv
                        if parked:
                            ttr('RexRef.AuxVarSetFlt "_FCAtFort" 1')
                            if expr('RexRef.AuxVarGetFlt "_FCAtFort"')!=1:raise RuntimeError('No waiting marker')
                            expected=1
                    if '--passengers' in sys.argv:
                        actors=('SunnyRef','RexRef')
                        for actor,offset in zip(actors,(90,-90)):
                            ttr(f'{actor}.MoveTo {jeep} {offset} 0 0')
                            ttr(actor+'.SetPlayerTeammate 1')
                            print(actor,expr(actor+'.GetPlayerTeammate'),expr(actor+'.GetDead'))
                        time.sleep(1)
                    if '--fleet' in sys.argv:
                        def approach():
                            xr('head to .09 1.15 -.04 -4 -5 0 2400')
                            time.sleep(2.5)
                        film('FC-SteadyLook'+carname,3,approach)
                    ttr(jeep+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000')
                    ttr(jeep+'.Activate player 1')
                    for _ in range(28):
                        time.sleep(.55)
                        if state('ground-radio.json'):break
                    radio=state('ground-radio.json')
                    print('Radio',radio)
                    if not radio:
                        if '--fleet' in sys.argv and state('vehicle-state.json').get('car')!=int(jeep,16):
                            print('Unconfirmed car',carname)
                            continue
                        raise RuntimeError('No mounted radio')
                    def seat():
                        time.sleep(.55)
                        print('Seat',state('seat.json'))
                    seat()
                    if '--road-check' in sys.argv:
                        def road():
                            frame=state('road-motion.json')
                            if frame.get('ref')!=int(jeep,16):raise RuntimeError(('Wrong vehicle',frame))
                            return frame
                        def travel(a,b):return math.hypot(a['x']-b['x'],a['y']-b['y'])
                        def speed(a,b):return travel(a,b)*1000/(b['tick']-a['tick'])/70
                        time.sleep(1.2)
                        driverScale=expr('player.GetScale')
                        print('Scale before and seated',scale,driverScale)
                        bars='--bars' in sys.argv and model in ('00ABE5','00B482','00D4D8')
                        if bars:
                            data=state('vehicle-state.json')
                            print('Bar targets',data['up'],data['right'])
                            poses=[]
                            for side,key in [('l','up'),('r','right')]:
                                x,y,z=data[key]
                                poses.append(f'hand {side} grip pose {x} {y-.2} {z} 0 0 0')
                            xr(*poses)
                            time.sleep(.7)
                            xr('grip l 1','grip r 1')
                            time.sleep(.7)
                            print('Grip',state('vehicle-state.json').get('grabbed'))
                        if '--review' in sys.argv:take('seated-'+model)
                        if '--driver-turn' in sys.argv:
                            import pilot_motion
                            if not pilot_motion.look_around(xr,state,film):failures.append('Rejected driver take')
                            if pilot_faults:failures.append(('Driver stability',list(pilot_faults)))
                        if '--buckle' in sys.argv:
                            from buckle_film import drive_party,park,drink
                            drive_party(film,xr,state,session,road,model,ids)
                            if '--seat-audit' in sys.argv:
                                from seat_fit import inspect
                                inspect(session/'seat-fit.csv',carname.lower(),int(jeep,16))
                            (session/'vehicle-perf.json').unlink(missing_ok=True)
                            park(film,xr,state,session)
                            if not state('vehicle-perf.json'):raise RuntimeError('No vehicle exit')
                            print('Parked positions',[expr('player.GetPos '+a) for a in 'XYZ'],expr('player.GetAngle Z'),flush=True)
                            if '--jean' in sys.argv:drink(film,xr,state,session,core,expr,ttr)
                            for actor in actors: ttr(actor+'.SetPlayerTeammate 0')
                            ttr(jeep+'.Disable')
                            continue
                        if '--crew-film' in sys.argv:
                            if '--portrait' in sys.argv:
                                import math
                                team=state('companion-seating.json').get('riders',[])
                                print('Positions',team)
                                if sorted(r['ref'] for r in team)!=ids:raise RuntimeError('Incomplete cast')
                                def frame_actor(ref,ms):
                                    x,y,z=next(r['face'] for r in team if r['ref']==ref)
                                    hx,hy,hz=(-.32,1.16,-.12) if not bars else (.32,1.19,-.19)
                                    if ref==0x10D8DF:hx,hy,hz=.07,1.36,-.43
                                    yaw=math.degrees(math.atan2(hx-x,hz-z))
                                    pitch=math.degrees(math.atan2(y-.2-hy-.12,math.hypot(x-hx,z-hz)))
                                    print('View',yaw,pitch)
                                    xr(f'head to {hx} {hy} {hz} {yaw} {pitch} 0 {ms}')
                            def look_back():
                                if '--portrait' in sys.argv:
                                    frame_actor(0x104E85,1850)
                                    time.sleep(4)
                                    if bars:print('Look back grips',state('vehicle-state.json').get('grabbed'))
                                    if not bars:frame_actor(0x10D8DF,1350)
                                    else:xr('trigger r .4')
                                    time.sleep(2.8)
                                    xr('head to 0 1.12 0 0 -23 0 2150','trigger r .55')
                                    time.sleep(2.4)
                                    if bars:
                                        xr('grip l 0','grip r 0')
                                        time.sleep(.45)
                                        xr('grip l 1','grip r 1')
                                    time.sleep(1.65)
                                    xr('trigger r 0','trigger l 1')
                                    time.sleep(1)
                                    xr('trigger l 0')
                                    return
                                xr('head to -.29 1.18 0 148 -13 0 1950')
                                time.sleep(3.65)
                                xr('head to -.25 1.17 0 103 -9 0 1350')
                                time.sleep(2.1)
                                xr('head to 0 1.12 0 0 -27 0 1800')
                                time.sleep(2.35)
                                xr('trigger r .55','stick l .29 0','head to 0 1.12 0 0 -13 0 1200')
                                time.sleep(3.35)
                                xr('trigger r 0','stick l 0 0','trigger l .8')
                                time.sleep(.55)
                                xr('trigger l 0')
                            if not film(('FC-SteadyTrip' if '--portrait' in sys.argv else 'FC-SteadyCrew')+model,13,look_back):print('Rejected cabin take',model)
                        if '--qa-stereo' in sys.argv:
                            import stereo_window
                            stereo_window.drive(session,xr,pid,road,speed,state,'--rim-window' in sys.argv)
                        start=road()
                        xr('trigger r .55','stick l .36 0')
                        time.sleep(1.5)
                        before=road()
                        time.sleep(.5)
                        moving=road()
                        distance=travel(start,moving)
                        seats=state('companion-seating.json')
                        xr('trigger r 0','stick l 0 0','trigger l 1')
                        time.sleep(.4)
                        braking=road()
                        time.sleep(.3)
                        stopped=road()
                        stop_ok=True
                        if '--brake-series' in sys.argv:
                            for attempt in range(3):
                                if attempt:
                                    xr('trigger l 0')
                                    time.sleep(.35)
                                    xr('trigger r .55')
                                    time.sleep(1.5)
                                    b1=road()
                                    time.sleep(.5)
                                    b2=road()
                                    xr('trigger r 0','trigger l 1')
                                    time.sleep(.7)
                                else:b1,b2=before,moving
                                time.sleep(1.25)
                                rest=road()
                                time.sleep(.65)
                                end=road()
                                same=sorted(r['ref'] for r in state('companion-seating.json').get('riders',[]))==ids
                                print('Held brake',carname,attempt,round(speed(b1,b2),3),round(speed(rest,end),3),same,flush=True)
                                stop_ok=stop_ok and same and speed(b1,b2)>1 and speed(rest,end)<.12
                        xr('trigger l 0')
                        pace=speed(before,moving)
                        yaw=(moving['angle']-start['angle']+180)%360-180
                        final=speed(braking,stopped)
                        ok=stop_ok and distance>40 and pace>1 and abs(yaw)>1 and final<pace and abs(driverScale-scale)<.001
                        if mode:
                            modes=[frame['arcade'] for frame in (start,before,moving,braking,stopped)]
                            print('Handling',mode,carname,modes)
                            ok=ok and all(flag==(mode=='arcade') for flag in modes)
                        riders=sorted(r['ref'] for r in seats.get('riders',[]))
                        crew=riders==sorted(ids[:expected])
                        if '--driver-check' in sys.argv:
                            import passenger_check
                            try:passenger_check.driver(session,0,int(jeep,16))
                            except (OSError,RuntimeError,ValueError) as err:
                                print('Driver failed',carname,err)
                                ok=False
                        if roster and expected:
                            import passenger_check
                            try:passenger_check.check(session,first,ids[0])
                            except (OSError,RuntimeError,ValueError) as err:
                                print('Pose failed',carname,err)
                                crew=False
                        print('Road',carname,ok,moving['arcade'],*[round(v,2) for v in (distance,pace,yaw,final)],'crew',crew,riders)
                        import numpy as np
                        vehicle_prefix=str(int(jeep,16))+','
                        with (session/'cabin.csv').open() as src:
                            rows=[line for line in src if line.startswith(vehicle_prefix) and line.endswith('\n')]
                        if rows:
                            frames=np.loadtxt(rows,delimiter=',',ndmin=2)
                            # Include the initial torso solve, even if the vehicle is stationary.
                            boarding=frames[frames[:,2]<=start['tick']]
                            def palm_errors(samples):
                                return [np.linalg.norm(samples[:,j:j+3]-samples[:,j+3:j+6],axis=1).max()/.6999125 for j in (8,22)]
                            if not len(boarding):
                                print('Missing boarding',carname)
                                ok=False
                            else:
                                reach=palm_errors(boarding)
                                print('Boarding',carname,len(boarding),np.round(reach,2).tolist())
                                if max(reach)>=4 or '--rim-window' in sys.argv:
                                    for hand,j in enumerate((8,22)):
                                        index=np.argmax(np.linalg.norm(boarding[:,j:j+3]-boarding[:,j+3:j+6],axis=1))
                                        peak=boarding[index]
                                        print('Peak reach',carname,hand,int(peak[2]-boarding[0,2]),'ms held',
                                              int(peak[j-1]),'target palm elbow shoulder',peak[j:j+12].round(2).tolist())
                                ok=ok and np.isfinite(boarding).all() and max(reach)<5 and np.all(boarding[:,[6,20]]==1)
                            frames=frames[(frames[:,2]>=start['tick'])&(frames[:,2]<=moving['tick'])]
                        if not rows or len(frames)<20:
                            print('Missing cabin samples')
                            ok=False
                        else:
                            # Fixed simulated controllers. Report the largest displacement
                            # from each joint's median in the moving cabin, in cm.
                            def drift(j):
                                pts=frames[:,j:j+3]
                                return np.linalg.norm(pts-np.median(pts,axis=0),axis=1).max()/0.6999125
                            peaks=[drift(i) for i in (8,11,14,17,22,25,28,31,34,38)]
                            gap=max(frames[:,42])/0.6999125
                            active=np.all(frames[:,[6,20]]==1)
                            print('Cabin',carname,len(frames),active,'rim',int(frames[-1,37]),'drift cm',np.round(peaks,2).tolist(),'rider cm',round(gap,2))
                            if max(peaks)>5:
                                print('Joint changes',[(int(i),np.round(frames[i,[13,16,19,27,30,33,36]],2).tolist()) for i in [0,*list(np.where(np.linalg.norm(np.diff(frames[:,17:20],axis=0),axis=1)>3)[0][:5]+1),-1]])
                            ok=ok and active and np.isfinite(frames).all() and max(palm_errors(frames))<5 and max(peaks)<5 and gap<5 and np.all(frames[:,41]==expected)
                            if bars:
                                held=np.all(frames[:,[7,21]]==1)
                                trace=session/'rim-contact.csv'
                                rows=[row for row in trace.read_text().splitlines(True) if row.endswith('\n')] if trace.exists() else []
                                contact=np.loadtxt(rows,delimiter=',',ndmin=2) if rows else np.empty((0,14))
                                contact=contact[(contact[:,0]>=start['tick'])&(contact[:,0]<=moving['tick'])]
                                error=max(contact[:,3],default=float('inf'))/.6999125
                                print('Peak palm to bar center cm',round(error,2))
                                held=held and set(contact[:,1])=={0,1} and error<5
                                xr('grip l 0','grip r 0')
                                time.sleep(.45)
                                released=state('vehicle-state.json').get('grabbed')==[0,0]
                                print('Handlebars held / released',held,released)
                                ok=ok and held and released
                        (session/'vehicle-perf.json').unlink(missing_ok=True)
                        xr('btn b press 350')
                        for _ in range(40):
                            time.sleep(.2)
                            if state('vehicle-perf.json'):break
                        else:raise RuntimeError(('Dismount timeout',carname))
                        time.sleep(1)
                        if expected:
                            if roster:
                                gaps=[expr(f'player.GetDistance (PlayerRef.AuxVarGetRef "*_FCQAPax{i}")') for i in range(expected)]
                            else:
                                gaps=[expr('player.GetDistance (PlayerRef.AuxVarGetRef "*_FCQAED")' if actor.startswith('FF') else actor+'.GetDistance player') for actor in actors[:expected]]
                            print('Dismount',gaps)
                            crew=crew and max(gaps)<500 and state('companion-seating.json').get('active')==False
                            for actor in actors[:expected]:
                                if '--follow-check' in sys.argv and (actor!='RexRef' or '--qa-only' not in sys.argv):
                                    ttr(actor+'.RemoveScriptPackage')
                                ttr(actor+'.SetPlayerTeammate 0')
                                if roster:ttr(actor+'.Disable')
                            if '--eyebot-crew' in sys.argv:ttr(bot+'.Disable')
                        if parked:
                            ttr('RexRef.SetPlayerTeammate 0')
                            ttr('RexRef.AuxVarErase "_FCAtFort"')
                        if wait_order:
                            wait_end=[expr('RexRef.GetPos '+k) for k in 'XYZ']
                            order=expr('RexRef.GetCurrentStablePackage')
                            drift=math.dist(wait_start,wait_end)
                            print('Crew wait order',order,'displacement',drift,'riders',riders,flush=True)
                            if order!='001176BA' or drift>90 or 0x10D8DF in riders:
                                raise RuntimeError(('Wait order ignored',order,drift,riders))
                            ttr('RexRef.SetPlayerTeammate 0')
                        print('Road result',carname,'handling and contacts',bool(ok),'crew and exit',bool(crew),flush=True)
                        if not ok or not crew:failures.append(carname)
                        ttr(jeep+'.Disable')
                        continue
                    if '--passengers' in sys.argv:
                        import math
                        def positions():
                            return [tuple(expr(ref+'.GetPos '+axis) for axis in 'XYZ') for ref in ('player',*actors)]
                        time.sleep(3)
                        seats=state('companion-seating.json')
                        start=positions()
                        print('Boarding',seats,start)
                        xr('trigger r .55')
                        time.sleep(4)
                        xr('trigger r 0','trigger l 1')
                        time.sleep(.8)
                        xr('trigger l 0')
                        time.sleep(1)
                        end=positions()
                        print('Travel',end,state('companion-seating.json'))
                        xr('btn b press 350')
                        time.sleep(5)
                        exited=state('companion-seating.json')
                        exit_positions=positions()
                        print('Exit',exited,exit_positions)
                        if any(math.dist(exit_positions[0],p)>500 for p in exit_positions[1:]):
                            raise RuntimeError('Passenger left behind after dismount')
                        if sorted(r['doggo'] for r in seats.get('riders',[]))!=[False,True]:
                            raise RuntimeError('Missing human or dog')
                        if math.dist(start[0],end[0])<300 or any(math.dist(end[0],p)>130 for p in end[1:]):
                            raise RuntimeError('Passenger travel failed')
                        if exited.get('active')!=False or exited.get('riders')!=[]:raise RuntimeError('Seats not cleared')
                        return
                    if '--seat-film' in sys.argv:
                        def adjust():
                            xr('head to .009 1.13 -.01 4 -12 0 1200')
                            time.sleep(1.2)
                            xr('btn x press 170')
                            time.sleep(1.4)
                            xr('stick l -.7 .6','head to -.01 1.13 0 -3 -7 0 2470')
                            time.sleep(.39)
                            xr('stick l 0 0')
                            time.sleep(.9)
                            xr('stick r 0 .68')
                            time.sleep(.66)
                            xr('stick r 0 0')
                            seat()
                            time.sleep(.73)
                            xr('btn a press 180')
                            seat()
                            xr('head to .003 1.13 -.016 0 -4 0 1640')
                        film('FC-Seat',9,adjust)
                        if state('seat.json').get('editing'):raise RuntimeError('Unfinished adjustment')
                        stored=state('seat.json')['cm']
                        (session/'game-command.txt').write_text('sc_test_vehicle_seat')
                        time.sleep(1)
                        seat()
                        if not state('seat.json').get('editing'):raise RuntimeError('FILTHY Quick seat row unavailable')
                        take('quick-seat')
                        xr('btn x press 180')
                        seat()
                        xr('btn b press 220')
                        seat()
                        if state('seat.json').get('cm')!=stored:raise RuntimeError('Quick seat cancel')
                        if '--continue-drive' not in sys.argv:return
                    if '--seat-film' not in sys.argv:xr('btn x press 200')
                    seat()
                    if '--review' in sys.argv and '--seat-film' not in sys.argv and '--physical' not in sys.argv:take('seat')
                    if state('seat.json').get('editing'):
                        for sign,limit in [] if '--seat-check' not in sys.argv else [('1',[5,7,12]),('-1',[-5,-4,-12])]:
                            xr(f'stick l {sign} {sign}',f'stick r 0 {sign}')
                            for _ in range(60):
                                if state('seat.json').get('cm')==limit:break
                                time.sleep(.1)
                            seat()
                            if state('seat.json').get('cm')!=limit:raise RuntimeError('Unexpected seat limits')
                            if state('vehicle-state.json').get('steer'):raise RuntimeError('Seat input reached steering')
                        xr('stick l 0 0','stick r 0 0','btn x press 180')
                        seat()
                        if state('seat.json').get('cm')!=[0,0,0]:raise RuntimeError('Reset failed')
                        xr('stick l 1 1','stick r 0 1')
                        time.sleep(.39)
                        xr('stick l 0 0','stick r 0 0')
                        seat()
                        xr('btn a press 190')
                        seat()
                    rim=state('vehicle-state.json')
                    print('Driver pose',state('mounted-pose.json'))
                    print('Rim',rim)
                    adjusted=state('seat.json')
                    if '--seat-check' in sys.argv:
                        if adjusted.get('editing') or not all(adjusted.get('cm',[])):raise RuntimeError('Seat not saved')
                        def hands_at(points):
                            for side,point in zip('lr',points):
                                if max(map(abs,point))>2:raise RuntimeError("Invalid tracking point")
                                xr(f'hand {side} to grip '+ ' '.join(map(str,point))+' 0 0 0 540')
                            time.sleep(.78)
                        hub,r,u=[rim[k] for k in ('center','right','up')]
                        if max(map(abs,hub))<2:
                            hands_at([[2*a-b for a,b in zip(hub,r)],r])
                            xr('grip l 1','grip r 1')
                            time.sleep(.66)
                            print('Grip both',state('vehicle-state.json'))
                            hands_at([[a+.91*(a-b)-.41*(d-a) for a,b,d in zip(hub,r,u)],
                                      [a+.91*(b-a)+.41*(d-a) for a,b,d in zip(hub,r,u)]])
                            turn=state('vehicle-state.json')
                            print('Turn',turn)
                            if turn.get('grabbed')!=[1,1] or abs(turn['steer'])<.05:raise RuntimeError('Two-hand steering')
                            xr('grip l 0')
                            time.sleep(.6)
                            print('Grip right',state('vehicle-state.json'))
                            if state('vehicle-state.json').get('grabbed')!=[0,1]:raise RuntimeError('Right-hand takeover')
                            xr('grip r 0')
                        else:raise RuntimeError('No physical wheel')
                        xr('trigger r .42','stick l .28 0')
                        time.sleep(2)
                        knee=state('vehicle-state.json')
                        print('Knee',knee)
                        if knee.get('knees',0)<.95 or knee['grabbed']!=[0,0] or knee['steer']<=0:raise RuntimeError('Knee handoff')
                        xr('trigger r 0','stick l 0 0','trigger l .8')
                        time.sleep(2)
                        xr('trigger l 0','btn b press 280')
                        time.sleep(5)
                        def board(ref):
                            (session/'seat.json').unlink(missing_ok=True)
                            ttr(ref+'.Activate player 1')
                            for _ in range(32):
                                time.sleep(.5)
                                current=state('seat.json')
                                if current.get('ref')==int(ref,16):
                                    print('Boarded',current)
                                    return current
                            raise RuntimeError('Failed boarding '+ref)
                        other=expr('player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "008966") 1 210 0')
                        time.sleep(1)
                        ttr(other+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000')
                        if board(other)['cm']!=[0,0,0]:raise RuntimeError('Seat leaked')
                        xr('btn x press 210')
                        time.sleep(.7)
                        xr('stick r 0 -1')
                        time.sleep(.7)
                        xr('stick r 0 0','btn b press 230')
                        seat()
                        if state('seat.json').get('cm')!=[0,0,0] or state('seat.json').get('editing'):raise RuntimeError('Cancel failed')
                        xr('btn b press 260')
                        time.sleep(5)
                        if '--reload-seat' in sys.argv:
                            ttr('save FC_SeatProbe')
                            time.sleep(5)
                            if not (transient/'FC_SeatProbe.nvse').exists():raise RuntimeError('Missing NVSE companion')
                            ttr('load FC_SeatProbe')
                            await_play()
                            time.sleep(2)
                            print('After load',str(core())[:150])
                        if board(jeep)['cm']!=adjusted['cm']:raise RuntimeError('Lost seat')
                        time.sleep(2)
                    time.sleep(2)
                    xr('hand l to grip -.156 .89 -.38 2 14 -37 750','hand r to grip .165 .865 -.355 -6 17 39 900')
                    time.sleep(1)
                    if '--review' in sys.argv and '--physical' not in sys.argv:
                        take('jeep')
                        xr('head to 0 1.12 0 0 -51 0 750')
                        time.sleep(1)
                        take('driver-legs')
                        xr('head to 0 1.12 0 0 -9 0 850')
                        time.sleep(1)
                    def tune():
                        xr('click r press 930','hand r to grip .178 .846 -.334 -6 19 37 1050','head to .015 1.132 -.018 6 -11 0 2200')
                        time.sleep(1.45)
                        first=state('ground-radio.json')
                        print('First',first)
                        time.sleep(2.3)
                        xr('click r press 180','hand r to grip .16 .872 -.35 -3 13 38 820','head to -.015 1.146 -.026 -7 -6 0 2900')
                        time.sleep(.75)
                        second=state('ground-radio.json')
                        print('Second',second)
                        time.sleep(2.7)
                        xr('click r press 180','hand r to grip .16 .872 -.35 -3 13 38 820','head to 0 1.13 0 2 -7 0 2450')
                        time.sleep(1)
                        third=state('ground-radio.json')
                        print('Third',third)
                        if not all(x.get('on') for x in (first,second,third)) or len({x.get('station') for x in (first,second,third)})!=3:raise RuntimeError('No station change')
                    if '--seat-check' not in sys.argv and '--engine-only' not in sys.argv:film('FC-Radio',11,tune)
                    for duration in (() if '--seat-check' in sys.argv or '--engine-only' in sys.argv else (950,) if '--sound' in sys.argv else (950,950)):
                        xr(f'click r press {duration}')
                        time.sleep(1.2+duration/1000)
                        print('Click',duration,state('ground-radio.json'))
                    def drive():
                        if '--physical' in sys.argv and (carname=='Jeep' or '--sync-test' in sys.argv):
                            data=state('vehicle-state.json')
                            hub,edge,top=[data[k] for k in ('center','right','up')]
                            def angle(sine,ms):
                                poses=[]
                                for side,sign in [('l',-1),('r',1)]:
                                    xyz=[a+sign*((1-sine*sine)**.5*(b-a)+sine*(d-a)) for a,b,d in zip(hub,edge,top)]
                                    xyz[1]-=.2
                                    poses.append(f'hand {side} to grip '+ ' '.join(map(str,xyz))+' 0 0 0 '+str(ms))
                                xr(*poses)
                            xr('head to 0 1.12 0 2 -22 0 1000')
                            angle(0,850)
                            time.sleep(1)
                            xr('grip l 1','grip r 1')
                            time.sleep(.48)
                            xr('trigger r 1' if '--fast' in sys.argv else 'trigger r .39','head to .005 1.135 -.02 4 -8 0 1900')
                            angle(.24,1280)
                            time.sleep(1.45)
                            turn=state('vehicle-state.json')
                            print('Physical turn',turn)
                            if '--split-rim' in sys.argv and (not turn.get('movingRim') or turn.get('grabbed')!=[1,1]):raise RuntimeError('Missing wheel skin or hand contact')
                            angle(-.14,1900)
                            time.sleep(2)
                            angle(0,900)
                            time.sleep(1)
                            xr('grip r 0','hand r to grip .243 .618 -.102 -18 34 13 1080')
                            time.sleep(.34)
                            xr('grip l 0','hand l to grip -.224 .641 -.128 14 31 -12 920','head to .008 1.115 -.007 2 -30 0 1240','stick l .21 0')
                            if '--fleet' in sys.argv or '--sync-test' in sys.argv:
                                readings=[]
                                for _ in range(15):
                                    time.sleep(.05)
                                    data=state('vehicle-state.json')
                                    readings.append((data.get('steer'),data.get('knees'),data.get('grabbed')))
                                print('Handoff',readings)
                                time.sleep(.6)
                            else:time.sleep(1.55)
                            motion=state('arcade-drive.json')
                            print('Hands-off yaw',motion.get('yawRate'),motion.get('speedMps'))
                            if '--sync-test' in sys.argv:
                                grip=state('vehicle-state.json')
                                if (grip.get('grabbed')!=[0,0] or grip.get('knees',0)<.98 or
                                    motion.get('speedMps',0)<1 or motion.get('yawRate',0)<=0):
                                    raise RuntimeError('Hands-off steering failed')
                            print('Knees',state('vehicle-state.json'))
                            if '--fast' in sys.argv:
                                import numpy as np
                                time.sleep(1.15)
                                free=np.loadtxt(session/'free-palms.csv',delimiter=',',ndmin=2)
                                for h in (0,1):
                                    stable=free[(free[:,0]>free[-1,0]-700)&(free[:,1]==h)]
                                    # Jeep cap is 14 m/s. Allow for rolling resistance between ticks.
                                    if len(stable)<6 or stable[:,2].min()<13.9:raise RuntimeError(('Insufficient fast travel',len(stable),stable[:,2]))
                                    wandering=np.linalg.norm(stable[:,3:6]-np.median(stable[:,3:6],axis=0),axis=1)/.6999125
                                    print('At speed',h,len(stable),stable[:,2].min(),'m/s, palm drift cm p95/max',np.percentile(wandering,[95,100]))
                                    for index in (9,12):
                                        points=stable[:,index:index+3]
                                        if not points.any():raise RuntimeError('Missing arm bone')
                                        diff=np.linalg.norm(points-np.median(points,axis=0),axis=1)/.6999125
                                        print(('Elbow' if index==9 else 'Shoulder'),h,'cm p95 and max',np.percentile(diff,[95,100]))
                                        if diff.max()>3:raise RuntimeError('Arm movement with fixed input')
                                    if wandering.max()>2:raise RuntimeError('Palm moved over 2 cm with fixed input')
                            if (session/'rim-contact.csv').exists():
                                import numpy as np
                                rows=np.loadtxt(session/'rim-contact.csv',delimiter=',',ndmin=2)
                                for h in (0,1):
                                    hand=rows[rows[:,1]==h]
                                    if len(hand):
                                        print('Palm',h,len(hand),'query count',hand[-1,4]-hand[0,4],'errors',np.percentile(hand[:,3],[5,50,95]),'median',np.median(hand[:,5:],axis=0))
                            xr('trigger r 0','stick l 0 0','trigger l .55','head to 0 1.12 0 0 -6 0 1350')
                            time.sleep(1.4)
                            xr('trigger l 0')
                            return
                        xr('trigger r .38','head to -.02 1.13 -.015 9 -6 0 2450')
                        time.sleep(2.6)
                        print('Rolling',state('vehicle-state.json'))
                        xr('trigger r .56','head to .02 1.12 -.025 -6 -4 0 2650')
                        time.sleep(2.8)
                        xr('trigger r 0','head to 0 1.125 0 1 -8 0 2600')
                        time.sleep(1.1)
                        xr('trigger l .50')
                        time.sleep(1.7)
                        xr('trigger l 0')
                    car=session/'ground-car.txt'
                    print('Car before',car.read_text() if car.exists() else '?')
                    if '--seat-check' not in sys.argv:film('FC-SteadyRim'+carname if '--split-rim' in sys.argv else 'FC-SteadyFast'+carname if '--fast' in sys.argv else 'FC-Steady'+carname if '--fleet' in sys.argv or '--sync-test' in sys.argv else 'FC-Jeep',13 if '--split-rim' in sys.argv else 11 if '--physical' in sys.argv else 10,drive)
                    print('Car after',car.read_text() if car.exists() else '?')
                    xr('btn b press 350')
                    time.sleep(5)
                    print('Perf',str(state('vehicle-perf.json'))[:325])
                    if '--fleet' in sys.argv:
                        ttr(jeep+'.Disable')
                        time.sleep(1)
                if '--road-check' in sys.argv:
                    records=[json.loads(line) for line in (session/'mounted-sync.jsonl').read_text().splitlines(True) if line.endswith('\n')]
                    from itertools import groupby
                    segments=[list(group) for _,group in groupby(records,key=lambda r:r['ref'])]
                    if len(segments)!=len(fleet):failures.append('missing vehicle trace')
                    for (name,_),segment in zip(fleet,segments):
                        lock=next((i for i,r in enumerate(segment) if r['ready']),len(segment))
                        locked=lock<len(segment) and all(r['ready'] and math.isfinite(r['gap']) and r['gap']<=4 for r in segment[lock:])
                        print('Pilot lock',name,len(segment)-lock,locked)
                        if not locked:
                            failures.append(name+' pilot lock')
                    if failures:raise RuntimeError(('Failed road checks',failures))
                    return
            if '--flight' in sys.argv:
                if '--fleet' in sys.argv:
                    xr('input clear','head pose 0 1.12 0 0 -9 0')
                    ttr('cow WastelandNV -14 -20')
                    time.sleep(6)
                if os.environ.get('FC_FILM_SHOTS') and '--qa-only' in sys.argv:
                    ttr('player.AddItem 001264FE 1 1')
                    ttr('player.EquipItem 001264FE 1 1')
                    ttr('set GameHour to 16.4')
                    time.sleep(1)
                flight_sync='--flight-sync' in sys.argv
                if flight_sync:
                    ttr('tdetect')
                    flight_crew={'SunnyRef':0x104E85,'RexRef':0x10D8DF}
                if '--prop' in sys.argv and '--jean' in sys.argv:
                    if '--strip' in sys.argv:raise ValueError('Separate routes')
                    # Only the loaded, installed Jean occurrence. No base-form edit.
                    ttr('player.SetPosEx -51972 -19322 6210')
                    time.sleep(2)
                    ttr('set GameHour to 17.6')
                    ttr('player.SetAngle Z 16')
                    jean_cmd='Call (CompileScript "FCJeanFixture.txt") '
                    swap=expr(jean_cmd+'1')
                    print('Jean static swap',swap,flush=True)
                    jean_hidden=swap==1
                    if not jean_hidden:raise RuntimeError('Jean static swap failed')
                for a in (2,0,1):
                    if '--jean' in sys.argv and '--prop' in sys.argv and a==0:ttr('PVHVertibirdREF.SetAngle Z 16')
                    if '--strip' in sys.argv and a==0:ttr('PVHVertibirdREF.SetAngle Z 0')
                    if flight_sync and a==0:
                        for actor,x in zip(flight_crew,(-120,120)):
                            ttr(f'{actor}.MoveTo PVHVertibirdREF {x} 0 0')
                            ttr(actor+'.SetPlayerTeammate 1')
                            if actor=='RexRef' and '--native-roster' in sys.argv:
                                if '--qa-only' not in sys.argv:raise ValueError('Disposable roster required')
                                from pilot_motion import hire_dog
                                hire_dog(ttr,expr)
                            else:ttr(actor+'.AddScriptPackage DefaultFollowPlayerClose')
                            print('Crew boarding',actor,'package',expr(actor+'.GetCurrentPackage'),
                                  'stable',expr(actor+'.GetCurrentStablePackage'),flush=True)
                    if a==1 and jean_test:
                        stage=3 if '--strip' in sys.argv and '--air-start' in sys.argv else 2
                        started=expr('Call (CompileScript "FCJeanFixture.txt") '+str(stage))
                        print('Jean board',started,flush=True)
                        if started!=2:raise RuntimeError('No Jean plane')
                    else:print('Aircraft',a,expr('Call (CompileScript "FCVertibirdTest.txt") '+str(a)))
                    time.sleep(2)
                if not jean_test:xr('btn a press 180')
                time.sleep(12)
                if flight_sync:
                    for actor in flight_crew:
                        distance=expr(actor+'.GetDistance player')
                        print('Crew distance to pilot',actor,distance,'package',expr(actor+'.GetCurrentPackage'),
                              'stable',expr(actor+'.GetCurrentStablePackage'),flush=True)
                        if not 10<distance<140:print('Outside cockpit',actor)
                if '--prop' in sys.argv and flight_sync:
                    ttr('SunnyRef.UnequipItem (SunnyRef.GetEquippedObject 5) 1 1')
                print('Pilot pose',state('mounted-pose.json'))
                print('Pilot seat',state('seat.json'))
                print('Piloting',expr('GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")'),'screen',state('flight-screen.json'))
                sockets=state('flight-control.json').get('sockets',[])
                if len(sockets)==2:
                    for side,(x,y,z) in zip('lr',sockets):
                        xr(f'hand {side} to grip {x} {y-.20} {z} 0 10 0 870')
                else:xr('hand l to grip -.17 .78 -.30 0 36 -21 850','hand r to grip .14 .80 -.31 -6 35 16 930')
                time.sleep(1)
                if '--review' in sys.argv:
                    xr('head to 0 1.12 0 0 -55 0 750')
                    time.sleep(.95)
                    take('pilot-legs')
                    xr('head to 0 1.12 0 0 -4 0 900')
                    time.sleep(1)
                take('cockpit-jean' if '--jean' in sys.argv else 'cockpit')
                if '--buckle' in sys.argv and '--flight-sync' in sys.argv:
                    from buckle_film import fly_party
                    def world_check(label):
                        if '--lod-check' not in sys.argv:return
                        xyz=[expr('player.GetPos '+axis) for axis in 'XYZ']
                        flight=state('flight-state.json')
                        print('Streaming',label,'Mojave',expr('player.GetInWorldspace WastelandNV'),
                              'Strip',expr('player.GetInWorldspace TheStripWorldNew'),
                              'player',xyz,'craft',[flight.get(k) for k in 'xyz'],
                              'landing',flight.get('landing'),flush=True)
                    world_check('before')
                    if 'FC-Flyby' in os.environ.get('FC_FILM_SHOTS','').split(',') and '--qa-only' in sys.argv:
                        from casual_flyby import fly_party
                    if '--qa-only' in sys.argv and (not jean_test or '--jean' in sys.argv):
                        from pilot_motion import parked
                        try:
                            fly_party(film,xr,state,session,sockets)
                            world_check('approach')
                        finally:
                            # Even rejected recordings must exercise the real
                            # landing, pilot exit and passenger regrouping.
                            parked(xr,expr,state,flight_crew,game/'FilthyCasualVehicles.log')
                            world_check('after landing')
                        if pilot_faults:raise RuntimeError(('Pilot stability',pilot_faults))
                        return
                    fly_party(film,xr,state,session,sockets)
                    world_check('approach')
                    xr('grip l 0','grip r 0')
                    time.sleep(.6)
                    xr('btn b press 350')
                    time.sleep(14)
                    world_check('after landing request')
                    if pilot_faults:raise RuntimeError(('Pilot stability',pilot_faults))
                    return
                if '--lever-check' in sys.argv:
                    if len(sockets)!=2:raise RuntimeError('No flight sockets')
                    xr('stick l 0 0','stick r 0 0','grip l 1','grip r 1')
                    k.GetTickCount64.restype=c.c_ulonglong
                    flight_marks=[]
                    pilot_distances=[]
                    def sample(label):
                        time.sleep(.85)
                        if flight_sync:
                            seated=state('companion-seating.json')
                            if label in ('Neutral','Released'):
                                pilot_distances.extend(expr(actor+'.GetDistance player') for actor in flight_crew)
                            ids=sorted(r['ref'] for r in seated.get('riders',[]))
                            flight_marks.append((label,k.GetTickCount64(),ids))
                        control=state('flight-control.json')
                        flight=state('flight-state.json')
                        print(label,control,flight)
                        if not flight.get('live') or not control.get('separateCollective'):
                            raise RuntimeError('Inactive cockpit')
                        return control,flight
                    neutral,_=sample('Neutral')
                    if neutral['gripped']!=[1,1]:raise RuntimeError('No dual grip')
                    if not state('flight-screen.json').get('projectResult'):raise RuntimeError('No cockpit display')
                    if '--sample-views' in sys.argv:take('cockpit-grip')
                    errors=[]
                    if '--cabin-turn' in sys.argv:
                        import pilot_motion
                        if not pilot_motion.look_around(xr,state,film,air=True):errors.append('Rejected cabin take')
                        errors.extend(pilot_faults)
                    for side,dx,dy,dz,key,sign in [
                        ('l',0,.08,0,'lift',1),('r',.07,0,0,'sx',1),('r',-.07,0,0,'sx',-1),
                        ('r',0,0,-.07,'sy',1),('r',0,0,.07,'sy',-1),('l',0,-.08,0,'lift',-1)]:
                        x,y,z=sockets['lr'.index(side)]
                        xr(f'hand {side} to grip {x+dx} {y-.20+dy} {z+dz} 0 10 0 350')
                        cdata,fdata=sample((key,sign))
                        if cdata['gripped']!=[1,1] or sign*fdata[key]<.22 or (key=='lift' and not fdata['buttons']&(32768 if sign>0 else 64)):
                            errors.append((key,sign))
                        xr(f'hand {side} to grip {x} {y-.20} {z} 0 10 0 350')
                        time.sleep(.65)
                    if flight_sync:release_tick=k.GetTickCount64()
                    xr('grip l 0','grip r 0')
                    released,final=sample('Released')
                    if released['gripped']!=[0,0] or any(final[k] for k in ('sx','sy','lift','buttons')):
                        errors.append('release')
                    if '--yaw-check' in sys.argv:
                        xr('stick l 0 .7')
                        time.sleep(2)
                        xr('stick l 0 0')
                        for sign in (1,-1):
                            before=expr('player.GetAngle Z')
                            xr(f'stick l {sign*.5} 0','stick r .25 .5')
                            _,turn=sample('Thumbsticks')
                            xr('stick l 0 0','stick r 0 0')
                            yaw=(expr('player.GetAngle Z')-before+180)%360-180
                            print('Measured yaw',yaw)
                            if sign*yaw<4 or turn['sx']<.2 or turn['sy']<.4:errors.append(('yaw',sign))
                        xr('btn b press 350')
                        time.sleep(15)
                        if expr('GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")')!=0:
                            errors.append('landing')
                        if '--park-check' in sys.argv:
                            def parked_aircraft():
                                return [expr('PVHVertibirdREF.GetPos '+axis) for axis in 'XYZ']
                            first=parked_aircraft()
                            time.sleep(4)
                            last=parked_aircraft()
                            import math
                            print('Aircraft parking',first,last,expr('PVHVertibirdREF.GetDisabled'),expr('PVHVertibirdREF.State'))
                            if math.dist(first,last)>5 or expr('PVHVertibirdREF.GetDisabled') or expr('PVHVertibirdREF.State')!=1:
                                errors.append('parking')
                    if flight_sync:
                        import numpy as np
                        print('Flight crew checkpoints',flight_marks,'pilot distances',pilot_distances)
                        # PlayerPos in the transport is (26,140,489). The raised
                        # rear deck at (0,-3) is Z=530.63 in vertibirdinterior.nif.
                        # Check both actor distances against their own sockets.
                        pilot=(26,140,489)
                        sockets_by_actor={'SunnyRef':(-36,118,464),'RexRef':(0,-3,531)}
                        expected=[np.linalg.norm(np.subtract(sockets_by_actor[actor],pilot)) for actor in flight_crew]*2
                        if len(pilot_distances)!=4 or not np.allclose(pilot_distances,expected,atol=1,rtol=0):
                            errors.append(('cabin distance',pilot_distances,expected))
                        if any(ids!=sorted(flight_crew.values()) for _,_,ids in flight_marks):errors.append('crew identities')
                        gaps=[expr(actor+'.GetDistance player') for actor in flight_crew]
                        spacing=expr('SunnyRef.GetDistance RexRef')
                        print('Flight exits',gaps,'passenger spacing',spacing)
                        print('Landing events',[line for line in (game/'FilthyCasualVehicles.log').read_text(errors='replace').splitlines()
                              if 'Aircraft exit' in line or 'Landing passenger' in line or 'Regrouping separated' in line][-8:])
                        if max(gaps)>=500 or min(gaps)<28 or spacing<40:
                            for actor in ['player','PVHVertibirdREF',*flight_crew]:
                                print('Flight exit pose',actor,[expr(actor+'.GetPos '+axis) for axis in 'XYZ'],
                                      'cell',expr(actor+'.GetParentCell'))
                        if max(gaps)>=500 or state('companion-seating.json').get('active')!=False:errors.append('crew exit')
                        if min(gaps)<28 or spacing<40:errors.append('crew overlap')
                        seq=[json.loads(line) for line in (session/'mounted-sync.jsonl').read_text().splitlines(True) if line.endswith('\n')]
                        seq=[r for r in seq if r['bird']]
                        lock=next(i for i,r in enumerate(seq) if r['ready'])
                        seq=seq[lock:]
                        peak=max(range(len(seq)),key=lambda i:seq[i]['gap'])
                        print('Peak context',seq[max(0,peak-2):peak+3])
                        if any(not r['ready'] for r in seq):errors.append('pilot lock reset')
                        with (session/'cabin.csv').open() as src:
                            frames=np.loadtxt([row for row in src if row.endswith('\n')],delimiter=',',ndmin=2)
                        frames=frames[(frames[:,0]==seq[0]['ref']) & (frames[:,2]>=flight_marks[0][1]) & (frames[:,2]<=seq[-1]['tick'])]
                        # Thumbstick yaw comes after releasing both controls. Gate the
                        # entire grip interval up to the actual XR release command.
                        held=frames[frames[:,2]<release_tick]
                        released_at=next(tick for label,tick,_ in flight_marks if label=='Released')
                        free=frames[frames[:,2]>=released_at]
                        print('Grip phases',len(held),'released',len(free),'held flags',np.unique(held[:,[7,21]],axis=0).tolist())
                        if len(free)<60 or not np.all(free[:,[7,21]]==0):errors.append('cockpit release')
                        reach=[np.linalg.norm(held[:,j:j+3]-held[:,j+3:j+6],axis=1).max()/.6999125 for j in (8,22)]
                        gap=frames[:,42].max()/.6999125
                        print('Cockpit frames',len(frames),'held',len(held),'palm error cm',reach,'rider cm',gap,'roster counts',np.unique(frames[:,41]))
                        if (len(held)<60 or len(frames)<120 or not np.isfinite(frames).all() or
                            not np.all(held[:,[6,7,20,21]]==1) or max(reach)>=5 or gap>=5 or
                            not np.all(frames[:,41]==len(flight_crew))):errors.append('cockpit attachment')
                    if errors:raise RuntimeError(('Control failures',errors))
                    return
                if '--seat-check' in sys.argv and '--drive' in sys.argv:
                    data=state('flight-control.json')
                    print('Flight handles',data)
                    if data.get('sockets'):
                        hands_at([[x,y-.20,z] for x,y,z in data['sockets']])
                        xr('grip l 1','grip r 1')
                        time.sleep(.8)
                        print('Flight grip',state('flight-control.json'))
                        xr('grip l 0','grip r 0')
                        xr('hand l to grip -.17 .78 -.30 0 36 -21 820','hand r to grip .14 .80 -.31 -6 35 16 860')
                        time.sleep(1)
                if not state('flight-screen.json'):raise RuntimeError('No cockpit projection telemetry')
                def fly():
                    xr('grip l 1','grip r 1')
                    time.sleep(.48)
                    print('Flight contact',state('flight-control.json'))
                    xr('stick l 0 .55','head to .013 1.14 -.012 -8 1 0 2560')
                    time.sleep(3)
                    xr('stick l 0 0','head to -.013 1.111 -.047 2 -25 0 2600')
                    time.sleep(3.25)
                    xr('head to .01 1.14 0 12 -4 0 3040')
                if '--candidate' in sys.argv:
                    xr('head to 0 1.17 -.11 0 -6 0 1400')
                    time.sleep(1.6)
                    def dashboard():
                        for move,duration in [
                            (('stick l 0 .68','head to 0 1.17 -.14 0 -3 0 2500'),3),
                            (('stick r 0 .72','stick l 0 .20','head to 0 1.16 -.19 18 -6 0 3000'),4),
                            (('stick l .36 .10','stick r .20 .66','head to 0 1.155 -.26 21 -5 0 2300'),3),
                            (('stick l 0 0','stick r 0 .45','head to 0 1.17 -.18 0 -6 0 3400'),4),
                            (('stick r 0 .36','stick l -.29 .08','head to -.04 1.14 -.22 22 -5 0 2750'),4),
                            (('stick r -.17 .48','stick l -.17 0','head to .012 1.19 -.082 -12 2 0 3350'),4),
                            (('stick r 0 .22','stick l 0 0','head to 0 1.13 -.08 5 -25 0 2400'),3),
                            (('stick r 0 0','head to 0 1.165 -.14 17 -5 0 2400'),3)]:
                            xr(*move)
                            time.sleep(duration)
                            print('Flight motion',state('flight-state.json'))
                    if state('flight-screen.json').get('projectResult')!=1:raise RuntimeError('Terminal projection failed')
                    if not film('FC-SteadyGlass',29,dashboard):print('Terminal take needs recapture')
                else:film('FC-Flight',11,fly)
                xr('grip l 0','grip r 0')
                print('Flight screen',state('flight-screen.json'))
                xr('btn b press 350')
                time.sleep(15)
                print('After landing',expr('GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")'))
            if '--ride-film' in sys.argv:
                import math
                ttr('CloseAllMenus')
                ttr('player.SetWeaponOut 0')
                side_view='--buttercup-trail' in sys.argv
                if side_view:
                    ttr('player.AddItem 001264FE 1 1')
                    ttr('player.EquipItem 001264FE')
                    ttr('set GameHour to 10')
                    ttr('player.SetPosEx -55446 -76054 5330')
                    time.sleep(2)
                    print('Start', [expr('player.GetPos '+a) for a in 'XYZ'])
                def ride_one(name,form):
                    xr('input clear','head pose 0 1.12 0 0 -15 0','hand l grip pose -.2 .84 -.32 0 30 -16','hand r grip pose .2 .84 -.32 0 30 16')
                    (session/'bighorner-state.json').unlink(missing_ok=True)
                    if name=='Buttercup':
                        result=subprocess.run([shutil.which('pwsh') or 'powershell','-NoProfile','-NonInteractive','-File',str(root/'tests/buttercup-call.ps1')],
                            env=dict(os.environ,FC_PRIVATE_REGRESSION='1',FC_QA_PROFILE_SAVES=str(profile/'saves')),capture_output=True,text=True,errors='replace',timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
                        print('Buttercup UI',result.returncode,result.stdout[-300:],result.stderr[-380:])
                        if result.returncode:raise RuntimeError('Buttercup menu failed')
                        animal=expr('player.AuxVarGetRef "_FCButtercup"')
                        if not isinstance(animal,str) or not int(animal,16):raise RuntimeError('Call did not create horse')
                        time.sleep(.7)
                        if expr('Call (CompileScript "FCButtercupCall.txt")')!=animal:raise RuntimeError('Duplicate Buttercup')
                        print('Call and recall',animal)
                    else:animal=expr(f'player.PlaceAtMe {form} 1 220 0')
                    spawned.append(animal)
                    time.sleep(1.3)
                    if not isinstance(animal,str) or not int(animal,16):raise RuntimeError('Spawn failed '+name)
                    if name=='Buttercup' and not side_view:
                        # A separate outside look using the same composed eye. The actor
                        # walks under native velocity while the player stands alongside.
                        ttr('set GameHour to 10')
                        ttr(animal+'.SetAngle Z 0')
                        ttr('player.MoveTo '+animal+' 225 88 0')
                        ttr('player.SetAngle Z 270')
                        time.sleep(1.8)
                        def horse_yaw():
                            r=state('bighorner-state.json')
                            x,y,z=r['back']
                            return math.degrees(math.atan2(-x,-z))
                        start_yaw=horse_yaw()
                        xr(f'head pose 0 1.17 0 {start_yaw} -3 0')
                        time.sleep(.7)
                        def verify_plant(label,reading,previous):
                            data=np.asarray(reading['feet'])
                            print(label,'contacts',data.tolist(),'trot',reading['trot'])
                            if (data.shape!=(4,4) or not np.isfinite(data).all()
                                    or min(data[:,0]-previous)<2 or min(data[:,1])<30
                                    or max(data[:,2])>.6999125):
                                raise RuntimeError('Insufficient contacts or hoof slip over 1 cm')
                            if label=='Turn and stop' and (reading['energy']>.01 or min(data[:,3])<1):
                                raise RuntimeError('Hooves have not settled at rest')
                            return data[:,0]
                        walk_contacts=None
                        def profile_view():
                            nonlocal walk_contacts
                            time.sleep(1)
                            seen=[]
                            (session/'buttercup-trot.txt').write_text(str(int(animal,16)))
                            started=time.monotonic()
                            while time.monotonic()-started<4.65:
                                time.sleep(.08)
                                sample=state('bighorner-state.json')
                                if 'hoof' in sample:seen.append((sample['animalPosition'][1],sample['hoof']))
                                turn=(horse_yaw()-start_yaw+180)%360-180
                                xr(f'head to 0 1.17 0 {start_yaw+turn} -3 0 140')
                            walk_contacts=verify_plant('Walk',sample,0)
                            print('Profile travel and linkage',len(seen),np.ptp(seen,axis=0) if seen else [])
                            if not seen or min(np.ptp(seen,axis=0))<6:raise RuntimeError('No visible walking cycle')
                            time.sleep(.75)
                        import numpy as np
                        if not film('FC-RideProfileButtercup',9,profile_view):raise RuntimeError('Rejected horse profile')
                        xr('head pose 0 1.12 0 0 -15 0')
                    ttr(animal+'.SetAngle Z 0')
                    ttr(animal+'.SetRestrained 1')
                    if name=='CompanionMutant':ttr(animal+'.SetPlayerTeammate 1')
                    rear_mount=name in ('Deathclaw','Behemoth','CompanionMutant')
                    ttr('player.MoveTo '+animal+(' 0 -89 0' if rear_mount else ' 85 0 0'))
                    ttr('player.SetAngle Z 0' if rear_mount else 'player.SetAngle Z 270')
                    time.sleep(1.8)
                    if name in ('Deathclaw','Behemoth') and not state('deathclaw-eligibility.json').get('eligible'):
                        rear=session/'deathclaw-approach.txt'
                        if rear.exists():
                            ref,x,y,z=rear.read_text().split()
                            if int(ref)==int(animal,16):
                                ttr(f'player.SetPosEx {x} {y} {z}')
                                time.sleep(.8)
                        print('Approach',state('deathclaw-eligibility.json'))
                    ride=state('bighorner-state.json')
                    print('Animal',str(ride)[:240])
                    if ride.get('ref')!=int(animal,16):raise RuntimeError('No matching candidate '+name)
                    if ride.get('back'):
                        x,y,z=ride['back']
                        yaw=math.degrees(math.atan2(-x,-z))
                        xr(f'head to 0 1.12 0 {yaw} -23 0 1050')
                        time.sleep(1.3)
                        if '--herd' in sys.argv and name!='Buttercup':
                            def see():
                                xr(f'head to 0 1.16 0 {yaw+10} -15 0 2400')
                                time.sleep(2.5)
                            film('FC-RideLook'+name,3,see)
                        def mount():
                            for attempt in range(3):
                                report=state('bighorner-state.json')
                                if report.get('active'):break
                                x,y,z=report['back']
                                distance=max(.01,math.hypot(x,z))
                                if attempt:
                                    xr('grip l 0','grip r 0')
                                    time.sleep(.25)
                                hands=core()['nativeGripTracking']
                                sim=state()
                                for index,side in enumerate('lr'):
                                    p=sim['hand'+side.upper()]['pos']
                                    offset=(.35,.24,.46)[attempt] if name in ('Nightstalker','Scorpion','Deathclaw','Behemoth','CompanionMutant') else .48
                                    aim=[x*(1-offset/distance)+(.09 if index else -.09),y+.12,z*(1-offset/distance)]
                                    q=[a+b-d for a,b,d in zip(p,aim,hands[index])]
                                    xr('hand '+side+' to grip '+' '.join(map(str,q))+f' {yaw} 35 0 1100')
                                time.sleep(1.3)
                                xr('grip l 1','grip r 1')
                                time.sleep(1.1)
                            print('Mounted',str(state('bighorner-state.json'))[:250])
                            mounted=state('bighorner-state.json')
                            if not mounted.get('active'):raise RuntimeError('Mount did not register')
                            dx,dy,dz=[f-b for f,b in zip(mounted['front'],mounted['back'])]
                            if name!='Bighorner' or math.hypot(dx,dz)<.08:dx,dz=0,-1
                            # Stage forward is -Z. Follow the neck after the seat frame changes.
                            forward=math.degrees(math.atan2(-dx,-dz))
                            print('Ride approach and seated yaw',yaw,forward)
                            xr(f'head to .01 1.13 -.02 {forward} -31 0 1280','hand l to grip -.18 .84 -.38 8 20 -8 1250','hand r to grip .18 .84 -.38 -8 20 8 1250')
                            time.sleep(2.3)
                            xr(f'head to 0 1.11 0 {forward} -19 0 1900')
                        if '--steady' in sys.argv or '--herd' in sys.argv:
                            if name=='Buttercup':
                                if state('bighorner-state.json').get('species')!='buttercup':raise RuntimeError('Missing Buttercup rig')
                                def approach_horse():
                                    xr(f'head to 0 1.17 0 {yaw} 0 0 1100')
                                    time.sleep(2)
                                    mount()
                                if side_view:mount()
                                elif not film('FC-RideBoardButtercup',8,approach_horse):raise RuntimeError('Rejected boarding capture')
                            else:mount()
                            if name=='Deathclaw':
                                # Calibrate once with both hands free, at the same rotation
                                # used during the hold. A synchronous console query per step
                                # otherwise adds 350 ms of latency to a 650 ms recovery.
                                xr('grip l 0','grip r 0','hand l to grip -.18 .84 -.38 0 22 0 300',
                                   'hand r to grip .18 .84 -.38 0 22 0 300')
                                time.sleep(.45)
                                grips=core()['nativeGripTracking']
                                sim=state()
                                controller_offsets=[[a-b for a,b in zip(sim['hand'+s]['pos'],grips[i])]
                                                    for i,s in enumerate('LR')]
                                print('Free grip offsets',controller_offsets,flush=True)
                            for hold in range(1550 if name=='Deathclaw' else 28):
                                time.sleep(.035 if name=='Deathclaw' else .4)
                                rider=state('bighorner-state.json')
                                if rider.get('controlled'):break
                                if not rider.get('active'):raise RuntimeError('Thrown before control')
                                if name=='Deathclaw':
                                    # Issue both hands in the same simulator frame. A serial
                                    # chase can miss the 650 ms re-grip window during bucking.
                                    moves=[]
                                    squeeze=[]
                                    for i,side in enumerate('lr'):
                                        # Once acquired the reported grip can be the solved hand.
                                        # Use the measured free controller offset at the fixed
                                        # orientation instead of integrating IK corrections.
                                        q=[a+b for a,b in zip(controller_offsets[i],rider['sockets'][i])]
                                        if not rider['held'][i]:
                                            moves.append('grip '+side+' 0')
                                            squeeze.append('grip '+side+' 1')
                                        moves.append('hand '+side+' to grip '+' '.join(map(str,q))+' 0 22 0 55')
                                    xr(*moves)
                                    if squeeze:
                                        time.sleep(.065)
                                        xr(*squeeze)
                                    if not hold%60:print('Holding',rider['seconds'],rider['held'],flush=True)
                            else:raise RuntimeError('No ride control')
                            xr('hand l to grip -.22 .65 -.23 0 38 -6 1100','hand r to grip .22 .65 -.23 0 38 6 1100','head to 0 1.12 0 0 -21 0 1200')
                            time.sleep(1.5)
                            xr('grip l 0','grip r 0')
                            time.sleep(.55)
                            if side_view:
                                from buttercup_trail import track
                                if '--buttercup-party' in sys.argv:
                                    second=expr(f'player.PlaceAtMe {form} 1 220 0')
                                    bot=expr('player.PlaceAtMe 00103DFD 1 340 0')
                                    for actor,x,y in [(second,-120,-162),('SunnyRef',-120,-162),('RexRef',86,110),(bot,-65,-335)]:
                                        ttr(f'{actor}.MoveTo {animal} {x} {y} 8')
                                        ttr(f'{actor}.SetAngle Z 0')
                                        ttr(f'{actor}.SetRestrained 1')
                                        ttr(f'{actor}.ToggleObjectCollision 0')
                                    ttr('SunnyRef.PlayGroup Idle 1')
                                    time.sleep(1)
                                    (session/'buttercup-party.txt').write_text(f'{int(second,16)} {int(bot,16)}')
                                    time.sleep(2)
                                track(film,xr,state,animal,session)
                                return
                            samples=[]
                            hoof=[]
                            def sample():
                                r=state('bighorner-state.json')
                                samples.append((r.get('controlled'),r.get('speed'),r.get('animalPosition'),r.get('input'),r.get('heading')))
                            def trail():
                                sample()
                                xr('stick l 0 .32' if name=='Nightstalker' else 'stick l 0 .48' if name=='Deathclaw' else 'stick l 0 .8','head to 0 1.12 -.01 4 -15 0 3200')
                                if name=='Buttercup':
                                    for _ in range(30):
                                        time.sleep(.12)
                                        h=state('bighorner-state.json')
                                        if 'hoof' in h:hoof.append(h['hoof'])
                                    verify_plant('Trail',h,walk_contacts)
                                    if h['trot']<.8:raise RuntimeError('Did not reach diagonal trot')
                                    print('Buttercup linkage',len(hoof),min(hoof,default=0),max(hoof,default=0))
                                    if len(hoof)<20 or max(hoof)-min(hoof)<6:raise RuntimeError('Hooves not animated')
                                else:time.sleep(3.6)
                                sample()
                                xr('stick r .84 0' if name=='Nightstalker' else 'stick r .54 0','head to .01 1.12 0 7 -13 0 2400')
                                time.sleep(2.2)
                                sample()
                                xr('stick r 0 0','head to 0 1.12 0 0 -22 0 3700')
                                time.sleep(4.2)
                                xr('stick l 0 0')
                                # Let deceleration finish even in the recording-free QA path.
                                time.sleep(1.65 if name=='Buttercup' else .85)
                                stopped=state('bighorner-state.json')
                                if name=='Buttercup':verify_plant('Turn and stop',stopped,walk_contacts)
                                print('Trail',str(stopped)[:250])
                            label='FC-Ride'+name if '--herd' in sys.argv else 'FC-SteadyRide'
                            if '--qa-only' in sys.argv or name=='Buttercup':
                                trace=session/'cabin.csv'
                                cursor=trace.stat().st_size
                            if '--qa-stereo' in sys.argv:
                                import stereo_window
                                with stereo_window.sample(session,xr,pid,'trail-'+name.lower(),26,10):
                                    trail()
                                good=True
                            else:
                                good=film(label,13,trail)
                            sample()
                            print('Ride controls',name,samples,flush=True)
                            if '--qa-only' in sys.argv or name=='Buttercup':
                                import numpy as np
                                with trace.open() as src:
                                    src.seek(cursor)
                                    rows=[line for line in src if line.startswith(str(int(animal,16))+',') and line.endswith('\n')]
                                if len(rows)<60:raise RuntimeError('Missing saddle samples')
                                frames=np.loadtxt(rows,delimiter=',',ndmin=2)[12:]
                                def drift(j):
                                    pts=frames[:,j:j+3]
                                    return np.linalg.norm(pts-np.median(pts,axis=0),axis=1).max()/0.6999125
                                peaks=[drift(i) for i in (8,11,22,25,34)]
                                active=np.all(frames[:,[6,20]]==1)
                                print('Saddle',name,len(frames),active,np.round(peaks,2).tolist())
                                path=frames[:,25:28]-frames[:,22:25]
                                print('Right palm offset',[(int(i),np.round(path[i],2).tolist()) for i in [0,*list(np.where(np.linalg.norm(np.diff(path,axis=0),axis=1)>2)[0][:8]+1),-1]])
                                reach=[np.linalg.norm(frames[:,j:j+3]-frames[:,j+3:j+6],axis=1).max()/.6999125 for j in (8,22)]
                                print('Saddle palm error cm',name,np.round(reach,2).tolist())
                                if not active or not np.isfinite(frames).all() or max(peaks)>=5 or max(reach)>=5:raise RuntimeError('Saddle or hands lost sync')
                                if name=='Deathclaw':
                                    with trace.open() as src:
                                        full=np.loadtxt([line for line in src if line.startswith(str(int(animal,16))+',') and line.endswith('\n')],delimiter=',',ndmin=2)
                                    held=full[(full[:,7]==1)&(full[:,21]==1)]
                                    if len(held)<60:raise RuntimeError('Missing two-hand challenge samples')
                                    misses=[np.linalg.norm(held[:,j:j+3]-held[:,j+3:j+6],axis=1)/.6999125 for j in (8,22)]
                                    print('Challenge grips',len(held),np.round(np.percentile(misses,[50,95,100],axis=1),2).tolist())
                                    for j,errors in zip((8,22),misses):
                                        idx=int(np.argmax(errors))
                                        target,palm,elbow,shoulder=held[idx,j:j+12].reshape(4,3)
                                        span=np.linalg.norm(elbow-shoulder)+np.linalg.norm(palm-elbow)
                                        print('Grip range',j,'target',np.percentile(held[:,j:j+3],[0,50,100],axis=0).round(1).tolist(),
                                              'shoulder',np.median(held[:,j+9:j+12],axis=0).round(1).tolist())
                                        print('Peak contact',j,'publication',int(held[idx,1]),
                                              'target/palm/elbow/shoulder',held[idx,j:j+12].round(2).tolist(),
                                              'reach deficit',round(np.linalg.norm(target-shoulder)-span,2),
                                              'above 5 cm',int((errors>=5).sum()),flush=True)
                                    if not np.isfinite(held).all() or np.max(misses)>=5:raise RuntimeError('Challenge palm detached')
                            if not good or not all(x[0] for x in samples) or samples[1][1]<2 or samples[-1][1]>.5 or math.dist(samples[0][2],samples[2][2])<10:
                                raise RuntimeError('Incomplete ride '+name)
                        else:film('FC-Ride',11,mount)
                herd={'Brahmin':'00167ef3','Pack':'00167ef4','Nightstalker':'0017283c','Scorpion':'00167ea6','Yao':'(GetFormFromMod "Fallout3.esm" "01CFA0")','Bighorner':'VCrFarmBigHorner','Deathclaw':'0001cf9a','Behemoth':'00097f30','CompanionMutant':'00167eef'}
                if '--buttercup' in sys.argv:herd={'Buttercup':'(GetFormFromMod "Filthy Casual Buttercup.esp" "000800")'}
                if '--herd' in sys.argv:
                    rejected=[]
                    if '--midnight' not in sys.argv:ttr('tdetect')
                    ttr('player.SetAngle Z 0')
                    home=[expr('player.GetPos '+axis) for axis in 'XYZ']
                    for name,form in herd.items():
                        if '--only' in sys.argv and name not in sys.argv:continue
                        if name in ('Deathclaw','Behemoth') and not expr('player.IsSneaking'):
                            xr('stick r 0 -1')
                            time.sleep(.24)
                            xr('stick r 0 0')
                            time.sleep(.65)
                        spawned=[]
                        try:ride_one(name,form)
                        except RuntimeError as err:
                            rejected.append(name)
                            print('Rejected',name,err,state('deathclaw-eligibility.json'),flush=True)
                        xr('grip l 0','grip r 0','stick l 0 0','stick r 0 0')
                        time.sleep(.5)
                        if name=='Buttercup' and not rejected:
                            def leave_horse():
                                xr('btn b press 650')
                                time.sleep(2)
                                if state('bighorner-state.json').get('active'):raise RuntimeError('Still mounted')
                                time.sleep(1)
                            if side_view:leave_horse()
                            elif not film('FC-RideExitButtercup',4,leave_horse):raise RuntimeError('Rejected exit capture')
                        for _ in range(2):
                            if not state('bighorner-state.json').get('active'):break
                            xr('btn b press 650')
                            time.sleep(1.7)
                        xr('input clear')
                        if state('bighorner-state.json').get('active'):
                            rejected.append(name)
                            print('Dismount failed',name,flush=True)
                            ttr('load FC_Stocked')
                            await_play()
                            ttr('CloseAllMenus')
                            ttr('cow WastelandNV -14 -20')
                            time.sleep(7)
                            ttr('player.SetWeaponOut 0')
                            ttr('set GameHour to 10')
                        elif spawned and isinstance(spawned[0],str) and spawned[0].upper().startswith('FF') and len(spawned[0])==8:
                            ttr(spawned[0]+'.Disable')
                        for axis,value in zip('XYZ',home):ttr(f'player.SetPos {axis} {value}')
                        ttr('player.SetAngle Z 0')
                        time.sleep(1)
                    ttr('tdetect')
                    if rejected and ('--qa-only' in sys.argv or '--buttercup' in sys.argv):raise RuntimeError(('Rejected mounts',rejected))
                else:ride_one('Bighorner',herd['Bighorner'])
            if '--wrist-film' in sys.argv:
                if '--qa-stereo' in sys.argv:
                    await_play()
                if '--workshop-preview' in sys.argv:
                    ttr('tdetect')
                    ttr('tgm')
                    ttr('set FCCityFreeBuilding to 1')
                    ttr('set FCCityPlansEnabled to 1')
                ttr('CloseAllMenus')
                ttr('player.SetWeaponOut 0')
                xr('input clear','head pose 0 1.11 0 0 -10 0','hand l grip pose -.23 .75 -.27 0 24 -8','hand r grip pose .2 .78 -.3 0 18 9')
                time.sleep(1)
                def wrist():
                    xr('head to 0 1.11 0 8 -29 0 1100','hand l to grip -.07 .97 -.45 -12 47 152 1150','hand r to grip -.045 .96 -.28 0 -15 0 1100')
                    time.sleep(1.5)
                    xr('trigger r .99')
                    time.sleep(.3)
                    for _ in range(7):
                        xr('grip r 1')
                        time.sleep(.19)
                        xr('grip r 0')
                        time.sleep(.48)
                        page=state('wrist-settings-state.json')
                        if page.get('onArm') and page.get('title')=='FILTHY / QUICK':break
                    xr('trigger r 0')
                    print('Wrist',str(page)[:260])
                    if not page.get('onArm') or page.get('pid')!=pid or page.get('title')!='FILTHY / QUICK':
                        trace=session/'filthy-focus.csv'
                        print('Wrist focus',trace.read_text().splitlines()[-12:] if trace.exists() else [],'menu',core().get('menu'))
                        raise RuntimeError('Wrist did not open on Quick')
                    time.sleep(1.35)
                    def device(button):
                        ttr('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
                        time.sleep(.92)
                    if '--tour-check' in sys.argv:
                        def menu(title=None,selected=None):
                            snap=state('wrist-settings-state.json')
                            if '--qa-stereo' in sys.argv and (snap.get('pid')!=pid or not snap.get('onArm')):
                                raise RuntimeError(('Lost active wrist page',snap.get('title')))
                            index=snap.get('selected',0)
                            label=snap.get('labels',[])[index]
                            print('Page',snap.get('title'),index,label,(session/'filthy-focus.csv').read_text().splitlines()[-1])
                            if title and title!=snap['title'] or selected and selected!=label:
                                trace=session/'filthy-input.csv'
                                print('Wrist button edges',trace.read_text().splitlines()[-8:] if trace.exists() else [],flush=True)
                                raise RuntimeError(('Expected wrist page',title,selected,snap))
                            return snap
                        def step(y):
                            xr(f'stick r 0 {y}')
                            time.sleep(.18)
                            xr('stick r 0 0')
                            time.sleep(.45)
                        def button(key):
                            xr(f'btn {key} down')
                            try:time.sleep(.2)
                            finally:xr(f'btn {key} up')
                            time.sleep(.55)
                        def tour():
                            xr('head to -.02 1.10 -.1 -7 -24 0 950')
                            # Approach from the side and keep the display clear.
                            for target in ['.13 .92 -.38','.09 .94 -.37','.05 .94 -.36','.02 .95 -.34']:
                                xr('hand r to grip '+target+' 0 20 4 650')
                                time.sleep(1.12)
                                if (session/'filthy-focus.csv').read_text().splitlines()[-1].split(',')[-2]=='1':
                                    print('Wrist active',target)
                                    break
                            else:
                                if '--qa-stereo' in sys.argv:raise RuntimeError('Wrist input did not activate')
                            device(7152)
                            menu('FILTHY / COMFORT')
                            device(7118)
                            if menu()['selected']!=7:raise RuntimeError('Scroll missed')
                            device(7117)
                            if menu()['selected']!=0:raise RuntimeError('Prev missed')
                            device(7155)
                            menu('FILTHY / WORLD')
                            device(7122)
                            menu('ROBCO SETTLEMENTS','Build and place')
                            if '--workshop-preview' in sys.argv:
                                if house_test:
                                    labels=menu()['labels']
                                    for _ in range(labels.index('Private bungalow')):step(-1)
                                    menu('ROBCO SETTLEMENTS','Private bungalow')
                                    button('a')
                                    menu('PRIVATE BUNGALOW','Connect front door')
                                    button('a')
                                    menu('PRIVATE BUNGALOW','Cancel')
                                    step(-1)
                                    menu('PRIVATE BUNGALOW','Connect front door')
                                    button('b')
                                    menu('PRIVATE BUNGALOW','Connect front door')
                                    button('b')
                                    menu('ROBCO SETTLEMENTS')
                                snap=menu()
                                for _ in range((snap['labels'].index('Browse pieces')-snap['selected'])%len(snap['labels'])):step(-1)
                                menu('ROBCO SETTLEMENTS','Browse pieces')
                                button('a')
                                menu()
                                step(-1)
                                button('a')
                                for _ in range(6):
                                    step(-1)
                                    step(-1)
                                    proof=menu()
                                    if proof.get('workshopModel'):break
                                    if not proof['labels'][2].startswith('Pieces '):
                                        print('Missing wrist image',proof)
                                        raise RuntimeError('No thumbnail')
                                    button('a')
                                first=proof.get('workshopModel')
                                if not first:raise RuntimeError('No catalog image')
                                step(-1)
                                second=menu().get('workshopModel')
                                if not second or second==first:raise RuntimeError('Stale model')
                                step(1)
                                if menu().get('workshopModel')!=first:raise RuntimeError('Model failed to return')
                                print('Models',first,second)
                                if '--near-wrist' in sys.argv:
                                    xr('head to .046 .994 -.243 31 -38 0 1050')
                                    time.sleep(1.3)
                                def inspect_models():
                                    samples=[]
                                    for _ in range(14):
                                        time.sleep(.47)
                                        shown=state('wrist-settings-state.json')
                                        if shown.get('workshopModel')!=first:raise RuntimeError('Preview switched or missing')
                                        samples.append(shown.get('rotationMs',0))
                                    print('Turntable',samples)
                                    if len(set(samples))!=len(samples):raise RuntimeError('Frozen model')
                                if not film('FC-SteadyTurntable',8,inspect_models):raise RuntimeError('Turntable cadence')
                                if '--stereo-preview' in sys.argv:
                                    if not film('FC-SteadySpinStereo',4,lambda:time.sleep(3),stereo_check=True):raise RuntimeError('Stereo cadence')
                                    shown=state('wrist-settings-state.json')
                                    if not shown.get('onArm') or shown.get('workshopModel')!=first:raise RuntimeError('Lost preview during stereo hold')
                                return
                            if '--vault-check' in sys.argv:
                                labels=menu()['labels']
                                if 'Companions' not in labels:raise RuntimeError('Party menu unavailable')
                                for _ in range(labels.index('Private vault')):step(-1)
                                menu('ROBCO SETTLEMENTS','Private vault')
                                button('a')
                                plan=menu('PRIVATE VAULT','Return outside')
                                print('Plan',plan['values'])
                                if wrist_build:
                                    if plan['values'][1]!='EMPTY':raise RuntimeError('Expected vacant left bay')
                                    for _ in range(plan['labels'].index('Build selected bay')):step(-1)
                                    menu('PRIVATE VAULT','Build selected bay')
                                    button('a')
                                    confirm=menu('PRIVATE VAULT','Cancel')
                                    print('Review',confirm['note'])
                                    if '--paid' in sys.argv and '12 scrap' not in confirm['note']:raise RuntimeError('Incorrect price')
                                    step(-1)
                                    button('a')
                                    plan=menu('PRIVATE VAULT','Return outside')
                                    if '--paid' in sys.argv and balance-expr('player.GetItemCount SpareParts')!=73:raise RuntimeError('Wrist charge')
                                if plan['values'][1:4]!=['WORKSHOP','STORAGE','CARD TABLE']:raise RuntimeError('Incorrect plan')
                                button('a')
                                menu('PRIVATE VAULT','Cancel')
                                step(-1)
                                button('a')
                                return
                            step(-1)
                            menu('ROBCO SETTLEMENTS','Settlers and jobs')
                            button('b')
                            menu('FILTHY / WORLD','Settlement builder')
                            device(7121)
                            step(-1)
                            button('a')
                            if not state('eyebot-arm-state.json').get('library'):raise RuntimeError('Library from standby failed')
                            button('b')
                            button('b')
                            menu('FILTHY / WORLD','Eyebot recorder')
                            xr('head to .05 1.12 -.02 5 -21 0 800','hand l to grip -.12 .96 -.43 -9 41 149 850')
                            time.sleep(1.1)
                        if '--workshop-preview' in sys.argv:
                            tour()
                            return
                        if '--vault-check' in sys.argv:
                            tour()
                            time.sleep(8)
                            if vault(0)!=1:raise RuntimeError('Wrist exit failed')
                            return
                        if '--qa-stereo' in sys.argv:
                            import stereo_window
                            with stereo_window.sample(session,xr,pid,'wrist-tour-stereo',35,12):
                                tour()
                        elif not film('FC-SteadyTourQA',23,tour,stereo_check=True):raise RuntimeError('Tour cadence')
                        if '--tour-short' in sys.argv:return
                        device(7121)
                        for cmd in (7102,7103,7105):device(cmd)
                        time.sleep(1.6)
                        device(7102)
                        device(7106)
                        for _ in range(180):
                            status=state('eyebot-export-status.json')
                            if status:break
                            time.sleep(.35)
                        print('Export',status)
                        if status.get('status')!=0:raise RuntimeError('No saved take')
                        device(7109)
                        if state('eyebot-arm-state.json').get('state')!=0:raise RuntimeError('Stow failed')
                        step(-1)
                        button('a')
                        time.sleep(1)
                        print('Stowed replay',state('clip-playback.json'))
                        if state('clip-playback.json').get('frame',0)<12:raise RuntimeError('Stowed playback failed')
                        return
                    device(7126)
                    device(7102)
                    xr('head to 0 1.11 0 4 -20 0 1350','hand r to grip .28 .76 -.22 0 -10 0 1000')
                    time.sleep(1.2)
                    xr('stick l 0 .50','trigger l .65')
                    time.sleep(1.4)
                    xr('stick l .45 .2','trigger l 0','stick r -.32 0')
                    time.sleep(1.6)
                    xr('stick l 0 0','stick r 0 0')
                    time.sleep(.7)
                    device(7103)
                    print('Camera',str(state('wrist-settings-state.json'))[:240])
                if '--tour-check' in sys.argv:
                    wrist()
                    return
                if '--media' not in sys.argv:film('FC-Wrist',19,wrist)
                else:
                    wrist()
                    def press(button):
                        ttr('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
                        time.sleep(.8)
                        print('Eyebot button',button,state('eyebot-arm-state.json'))
                    def photo():
                        xr('head to .01 1.09 -.04 -7 -23 0 950')
                        time.sleep(1.3)
                        press(7104)
                        time.sleep(1.4)
                        snap=state('eyebot-native-snapshot.json')
                        print('Photo',snap)
                        if not snap.get('savedProof') or not snap.get('displayed'):raise RuntimeError('Snapshot not displayed')
                    if not film('FC-SteadyPhoto',8,photo):raise RuntimeError('Uneven snapshot')
                    press(7105)
                    time.sleep(2.4)
                    press(7102)
                    press(7106)
                    for _ in range(180):
                        status=state('eyebot-export-status.json')
                        if status:break
                        time.sleep(.35)
                    print('Export',status)
                    if status.get('status')!=0 or status.get('frames',0)<24 or status.get('frames')!=status.get('restoredFrames'):raise RuntimeError('Missing MP4')
                    def browse_movie():
                        time.sleep(1)
                        press(7107)
                        time.sleep(2.5)
                        print('Playback',state('clip-playback.json'))
                        if state('clip-playback.json').get('frame',0)<12:raise RuntimeError('No decoded clip')
                    if not film('FC-SteadyReplay',7,browse_movie):raise RuntimeError('Uneven playback')
                    return
            if '--film' not in sys.argv and '--match-film' not in sys.argv:return
        if '--inventory-film' in sys.argv:
            xr('input clear','head pose 0 1.16 0 0 -11 0','hand l grip pose -.23 .81 -.28 2 20 -22','hand r grip pose .22 .82 -.29 -4 22 18')
            def inventory():
                for left,right in [('l','r'),('r','l')]:
                    xr('thumbrest '+left+' on')
                    time.sleep(.18)
                    for value in ('on','off','on'):
                        xr('thumbrest '+right+' '+value)
                        time.sleep(.085)
                    time.sleep(.45)
                    snap=core()
                    print('Inventory',left,snap.get('openHand'),len(snap.get('previews',[])))
                    if not snap.get('previews'):print('Missing wheel',left)
                    xr('head to .016 1.152 -.018 9 -13 0 1910')
                    time.sleep(1.94)
                    xr('btn a press 185','head to -.018 1.164 -.025 -8 -15 0 2630')
                    time.sleep(2.65)
                    xr('btn b press 180','thumbrest l off','thumbrest r off','head to 0 1.16 0 0 -11 0 940')
                    time.sleep(1.14)
            time.sleep(1)
            film('FC-Wheels',16,inventory)
            if '--film' not in sys.argv:return
        if '--film' in sys.argv:
            xr('head pose 0 1.18 0 17 -11 0','hand l grip pose -.27 .66 -.22 -8 57 -4','hand r grip pose .26 .68 -.24 10 48 7')
            ttr('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 6')
            for _ in range(160):
                rack=state('pool-match-state.json')
                if rack.get('actorStarted'):break
                time.sleep(.12)
            else:raise RuntimeError('No Sunny break')
            def observe():
                xr('head to .032 1.16 -.025 10 -13 -1 2500','hand r to grip .22 .74 -.29 5 49 2 2700')
                time.sleep(2.6)
                xr('head to .068 1.125 -.07 -9 -23 1 2860','hand l to grip -.23 .71 -.26 -13 49 -12 2300')
                time.sleep(3)
                xr('head to .043 1.14 -.06 -17 -19 0 1950')
                time.sleep(2)
                xr('head to .012 1.17 -.03 5 -14 -1 3250')
            film('FC-Sunny-Break',12,observe)
            print('Break result',str(state('pool-match-state.json'))[:200])
            if '--tour' not in sys.argv and '--build' not in sys.argv:return
        if '--tour' in sys.argv:
            if not (profile/'saves/FC_Watchpost.fos').exists():raise RuntimeError('Missing outpost')
            if not tour_only:
                time.sleep(3)
                ttr('load FC_Watchpost')
                await_play()
            def pos():
                return [expr('player.GetPos '+ax) for ax in 'XYZ']+[expr('player.GetAngle Z')]
            print('Loaded site',pos(),expr('aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"'))
            xr('head pose 0 1.16 0 0 -6 0')
            if '--review' in sys.argv:take('spawn')
            ttr('player.SetPosEx -53000 -79080 5410')
            time.sleep(1.5)
            ttr('player.SetAngle Z 359.95')
            time.sleep(.8)
            actual=pos()
            print('Gate position',actual)
            offset=(actual[3]+180)%360-180
            def look(yaw):return (yaw+offset+180)%360-180
            xr('input clear',f'head pose 0 1.16 0 {look(31)} 3 0','hand l grip pose -.24 .63 -.19 -8 55 -4','hand r grip pose .26 .68 -.24 10 48 7')
            time.sleep(1)
            if '--review' in sys.argv:take('front')
            def walk():
                # Keep angles relative to the native heading after save load.
                xr(f'head to .018 1.168 -.022 {look(-6)} -4 0 2800','stick l 0 .32')
                time.sleep(2.5)
                xr('stick l 0 .34',f'head to .037 1.146 -.036 {look(-24)} -6 0 1800')
                time.sleep(1.95)
                xr(f'head to -.018 1.162 -.012 {look(4)} -4 0 2300')
                time.sleep(2.4)
                xr('stick l 0 0',f'head to -.036 1.175 -.025 {look(26)} 1 0 2800')
                time.sleep(1.25)
                xr('stick l 0 0')
                time.sleep(1.85)
                xr(f'head to -.042 1.167 -.033 {look(54)} 5 0 2150')
                time.sleep(2.45)
                xr(f'head to 0 1.154 -.025 {look(-8)} -4 0 3600')
            film('FC-Watchpost',17,walk)
            print('Walk end',pos())
            if '--tabs-film' in sys.argv:
                xr('input clear','head to 0 1.16 0 0 -8 0 720','hand r to grip .19 .76 -.26 4 25 6 780','hand l to grip -.24 .73 -.23 4 25 6 780')
                time.sleep(1)
                ttr('TogglePipBoy 1002')
                time.sleep(1)
                xr('trigger r .99')
                time.sleep(.35)
                for _ in range(7):
                    xr('grip r 1')
                    time.sleep(.18)
                    xr('grip r 0')
                    time.sleep(.5)
                    page=state('wrist-settings-state.json')
                    if not page.get('onArm') and page.get('title')=='FILTHY / QUICK':break
                xr('trigger r 0')
                print('Full-size Pip-Boy',str(page)[:280])
                if page.get('title')=='FILTHY / QUICK':
                    def tabs():
                        for i in range(6):
                            ttr('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(7150+i)+')')
                            time.sleep(.6)
                            current=state('wrist-settings-state.json')
                            print('Tab',i,current.get('title'),current.get('labels'))
                            time.sleep(2.42)
                    film('FC-Settings',20,tabs)
                ttr('CloseAllMenus')
            for yaw in [] if '--review' not in sys.argv else (90,-90,180):
                xr(f'head to 0 1.15 0 {yaw} -9 0 650')
                time.sleep(.8)
                take('site'+str(yaw))
            return
        for left,right in [] if '--draw-first' in sys.argv or '--rack' in sys.argv or '--build' in sys.argv else [('l','r'),('r','l')]:
            xr('input clear','thumbrest '+left+' on')
            time.sleep(.18)
            for v in ('on','off','on'):
                xr('thumbrest '+right+' '+v)
                time.sleep(.095)
            time.sleep(.35)
            snapshot=core()
            print('Wheel',left,snapshot.get('openHand'),[f"{x['form']:08X}" for x in snapshot.get('previews',[])],flush=True)
            if snapshot.get('openHand') not in (0,1) or not snapshot.get('previews'):raise RuntimeError('Empty or closed wheel '+left)
            take('wheel'+left)
            xr('btn b press 180')
            time.sleep(.25)
            xr('input clear')
        if '--shots' in sys.argv or '--build' in sys.argv:
            import re
            if '--build' in sys.argv:
                import math
                def city(name,args=''):
                    return expr(f'Call (CompileScript "FilthyCasual/{name}.txt")'+args)
                ttr('cow WastelandNV -14 -20')
                time.sleep(6)
                ttr('CloseAllMenus')
                ttr('player.SetWeaponOut 0')
                ttr('set GameHour to 11')
                if expr('aaaSettlementMainLogic.SettlementStarted'):raise RuntimeError('Already founded')
                if city('City/FreeMode',' 0')==0:city('City/FreeMode',' 1')
                print('Free mode',city('City/FreeMode',' 0'),'catalog',city('Forts/OpenCatalog'))
                time.sleep(1.5)
                if '--field-run' in sys.argv:
                    xr('head pose 0 1.13 0 0 -19 0','hand l grip pose -.12 1.0 -.4 -8 50 -8','hand r grip pose .25 .89 -.34 -8 36 4')
                    time.sleep(2)
                    def read_field():return state('enclave-state.json')
                    def adjust():
                        initial=read_field()
                        print('Adjust start',str(initial)[:670])
                        time.sleep(.9)
                        xr('grip r 1')
                        time.sleep(.36)
                        xr('stick r .52 .57')
                        time.sleep(1.75)
                        xr('stick r 0 0')
                        time.sleep(.55)
                        held=read_field()
                        xr('grip r 0')
                        time.sleep(.6)
                        xr('hand r to grip .26 .81 -.28 4 52 0 850')
                        time.sleep(1.2)
                        parked=read_field()
                        for entry in (initial,held,parked):print('Grip',{k:entry.get(k) for k in ['held','distance','point','released','valid','stage']})
                        if not held.get('held') or parked.get('held') or abs(held['distance']-initial['distance'])<5 or math.dist(held['point'],parked['point'])>2:raise RuntimeError('Grip did not park')
                    if '--orders-only' not in sys.argv and not film('FC-SteadyAdjust',8,adjust):
                        raise RuntimeError('Uneven adjustment')
                    xr('input clear','btn b press 1700')
                    time.sleep(2.4)
                    xr('hand l to grip -.12 1.0 -.4 -8 50 -8 700','hand r to grip .22 .92 -.12 5 55 5 800','head to 0 1.1 0 0 -20 0 850')
                    ttr('set J3XVertibirdAIQuest.iActiveSquad to 1')
                    ttr('set J3XAlphaSquadGlobalCommand to 0')
                    xr('input clear','head to 0 1.11 0 0 -10 0 900','hand l to grip -.23 .75 -.27 0 24 -8 700','hand r to grip .2 .78 -.3 0 -15 0 800')
                    time.sleep(1.2)
                    xr('hand l to grip -.07 .97 -.45 -12 47 152 1150','hand r to grip -.045 .96 -.28 0 -15 0 1100')
                    time.sleep(1.5)
                    xr('trigger r .99')
                    time.sleep(.3)
                    def menu():return state('wrist-settings-state.json')
                    for _ in range(7):
                        xr('grip r 1')
                        time.sleep(.19)
                        xr('grip r 0')
                        time.sleep(.48)
                        if menu().get('onArm') and menu().get('title')=='FILTHY / QUICK':break
                    xr('trigger r 0','hand r to grip .25 .74 -.29 0 32 4 800','head to 0 1.1 -.03 -6 -21 0 850')
                    time.sleep(1.35)
                    def press(button):
                        ttr('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
                        time.sleep(1.05)
                        print('Field',button,menu().get('title'),menu().get('labels'))
                    def choose(prefix):
                        for _ in range(120):
                            rows=menu().get('labels',[])
                            ix=next((i for i,x in enumerate(rows) if prefix in x.lower()),-1)
                            if ix>=0:break
                            time.sleep(.05)
                        if not 0<=ix<=6:raise RuntimeError(('Missing order',prefix,rows))
                        press(7120+ix if ix<5 else 7145+ix-5)
                    def orders():
                        def enter_squad():
                            current=menu()
                            if 'Follow.' in current.get('labels',[]):return
                            if current.get('title')!='TROOP COMMAND':
                                press(7155)
                                choose('troop command')
                                if menu().get('title')=='ROBCO SETTLEMENTS':choose('troop command')
                                time.sleep(.75)
                            if expr('GetQuestRunning J3XRadioMenu')!=1:
                                choose('command radio')
                                time.sleep(1.3)
                            if expr('GetQuestRunning J3XRadioMenu')!=1:raise RuntimeError('Command radio inactive')
                            choose('squad commands')
                        for command,expected in (('wait.',1),('follow.',0)):
                            enter_squad()
                            choose(command)
                            for _ in range(12):
                                if expr('J3XAlphaSquadGlobalCommand')==expected:break
                                time.sleep(.2)
                            else:raise RuntimeError(('Alpha order not applied',command,menu().get('labels')))
                            time.sleep(1)
                            print('Alpha order',command,expected,menu().get('title'),menu().get('labels'),flush=True)
                    if not film('FC-SteadyOrders',17,orders):raise RuntimeError('Unusable field take')
                    return
                idx='aaaObjectPlaceingQuest.FormListIndex'
                page='aaaObjectPlaceingQuest.FormList'
                def selection():return (expr(page),expr(idx))
                initial=selection()
                for axis in ('1 0','-1 0','0 1','0 -1'):
                    xr('stick r '+axis)
                    time.sleep(.35)
                    xr('stick r 0 0')
                    time.sleep(.35)
                    if selection()!=initial:raise RuntimeError('Turning changed piece')
                def browse(key,category=False):
                    if category:
                        xr('trigger l 1')
                        time.sleep(.18)
                    xr('btn '+key+' press 170')
                    time.sleep(.32)
                    if category:xr('trigger l 0')
                    time.sleep(.45)
                    print('Browse',key,category,selection())
                print('Initial',initial)
                browse('y')
                if expr(idx)!=1:raise RuntimeError('Y did not advance')
                browse('x')
                if selection()!=initial:raise RuntimeError('X did not return')
                points=[]
                def place(name):
                    for yaw in ((-8,50,-65) if name=="Helipad" else (-8,50,-65,100,-105,145,0)):
                        for pitch in ((66,55,42,20) if house_test and name=='Bungalow' else (42,20,60,0)):
                            adjust='--city-check' in sys.argv and name!='Well'
                            if adjust:xr('grip r 1')
                            xr(f'hand r to grip .25 .89 -.34 {yaw} {pitch} 4 300')
                            if adjust:
                                time.sleep(.5)
                                xr('grip r 0')
                            time.sleep(.8)
                            s=state('enclave-state.json')
                            print(name,yaw,pitch,s.get('stage'),s.get('point'),s.get('valid'),s.get('held'),s.get('supportReason'))
                            if s.get('stage')!=2:raise RuntimeError('No preview')
                            if not s['valid'] or s['held'] or any(math.dist(p,s['point'])<100 for p in points):continue
                            xr('btn a press 180')
                            for _ in range(16):
                                time.sleep(.2)
                                if state('enclave-state.json').get('stage')==5:break
                            else:continue
                            time.sleep(.45)
                            xr('trigger r 1')
                            time.sleep(.2)
                            xr('trigger r 0')
                            for _ in range(20):
                                time.sleep(.2)
                                if state('enclave-state.json').get('stage') in (0,2):break
                            time.sleep(.7)
                            points.append(s['point'])
                            return
                    raise RuntimeError('No valid site '+name)
                if '--build-film' in sys.argv:
                    def build_first():
                        xr('head to .018 1.15 -.016 7 -12 0 2400')
                        browse('y')
                        browse('x')
                        xr('head to -.016 1.165 -.035 -6 -14 0 2500')
                        place('Well')
                    film('FC-Build',12,build_first)
                else:place('Well')
                for _ in range(10):
                    if expr('aaaSettlementMainLogic.SettlementStarted'):break
                    time.sleep(.6)
                else:raise RuntimeError('Founding failed')
                if expr('WaterWellRef.GetDisabled'):raise RuntimeError('No well')
                print('Founded',selection(),'slots',expr('aaaSettlementDaysCounter.guardcap'))
                if '--party-check' in sys.argv:
                    ttr('tdetect')
                    ttr('tgm')
                    ttr('player.SetPosEx -52400 -78850 5400')
                    time.sleep(2)
                    team=['SunnyRef','RexRef']
                    for actor in team:
                        ttr(actor+'.MoveTo player 100 0 0')
                        ttr(actor+'.SetPlayerTeammate 1')
                    for base in ('0010470A','00167ED5'):
                        ref=expr('player.PlaceAtMe '+base+' 1 140 0')
                        team.append(ref)
                        ttr(ref+'.SetPlayerTeammate 1')
                    if '--follow-check' in sys.argv:
                        for actor in team:ttr(actor+'.AddScriptPackage DefaultFollowPlayerClose')
                    time.sleep(2)
                    for action in (1,2):
                        count=city('Forts/Party',' '+str(action))
                        time.sleep(4)
                        target='aaaSettlementMapMarker' if action==1 else 'player'
                        distances=[city('Forts/PartyRangeQA',f' {i} {target}') for i in range(len(team))]
                        print('Party',action,count,distances)
                        if count!=4:raise RuntimeError('Incomplete party')
                        if city('Forts/Party',' '+str(action+2))!=4:raise RuntimeError('Party did not arrive')
                    if '--guard-check' not in sys.argv:return
                    ttr('player.SetPosEx -53775 -78192 5316')
                    time.sleep(1)
                print('Terrain',[[expr(f'GetTerrainHeight {x} {y}') for x in (-54200,-53500,-52800)] for y in (-79000,-78200,-77400)])
                for _ in range(4):
                    if not expr('MenuMode'):break
                    ttr('MenuTapKey 28')
                    time.sleep(.6)
                if expr('aaaObjectPlaceingQuest.Stage')==0:city('Forts/OpenCatalog')
                time.sleep(1)
                if '--city-check' in sys.argv:
                    import csv
                    with (root/'build/city-qa/catalog.csv').open(encoding='utf-8-sig') as data:
                        rows={r['Plan']:r for r in csv.DictReader(data) if r['Plan']}
                    print('Native palettes',expr('ListGetCount FCCityFreePalettes'),len(rows))
                    if expr('ListGetCount FCCityFreePalettes')!=16:raise RuntimeError('Wrong city plan build')
                    ttr('tdetect')
                    ttr('tgm')
                    builds=[]
                    for i,(name,piece) in enumerate([('Blackjack','1E7F38'),('Helipad','00F399' if '--raised-pad' in sys.argv else '1A70BC'),('Tent','350475'),('Bungalow','3D923B')]):
                        if house_test and name!='Bungalow':continue
                        palette='FCCityFree'+rows[piece]['Palette']
                        base='FCCityPiece'+piece
                        if expr('aaaObjectPlaceingQuest.Stage')==0:city('Forts/OpenCatalog')
                        ttr(f'player.SetPosEx {-53775+i*910} {-79050 if not i else -78192} 5400')
                        ttr('player.SetAngle Z 0')
                        time.sleep(1)
                        cat=int(expr('ListGetFormIndex FCCityFreePalettes '+palette))
                        index=int(expr('ListGetFormIndex '+palette+' '+base))
                        print(name,cat,index,rows[piece]['Item'])
                        if cat<0 or index+1!=int(rows[piece]['Item']) or not city('City/FreeCatalog',f' 4 {cat}') or not city('City/FreeCatalog',f' 3 {index}'):
                            raise RuntimeError('Missing piece '+base)
                        if not i:
                            xr('grip l 1')
                            time.sleep(.25)
                            browse('y')
                            if expr(idx)!=(index+25)%int(expr('ListGetCount '+palette)):raise RuntimeError('Page jump failed')
                            browse('x')
                            xr('grip l 0')
                            if expr(idx)!=index:raise RuntimeError('Page reversal failed')
                        if i:
                            xr('grip r 1')
                            time.sleep(.3)
                            xr('stick r 0 .86')
                            time.sleep(1.45)
                            xr('stick r 0 0','grip r 0')
                            time.sleep(.35)

                        time.sleep(1)
                        count='Call (CompileScript "FCQACountPiece.txt") '+base
                        before=expr(count)
                        try:
                            if house_test:
                                if not film('FC-SteadyBuilding',8,lambda:place(name)):raise RuntimeError('Build cadence')
                            else:place(name)
                        except RuntimeError as err:
                            print(err)
                            continue
                        delta=expr(count)-before
                        print('Built',name,delta)
                        if delta!=1:
                            print('Review state',str(state('enclave-state.json'))[:430])
                            xr('btn b press 1300')
                            time.sleep(2)
                            continue
                        xr('btn b press 1300')
                        time.sleep(2)
                        if expr(count)!=before+1:raise RuntimeError('Lost build after closing preview')
                        builds.append(name)
                        x,y,z=[expr(count+' '+str(axis)) for axis in (1,2,3)]
                        print('Placed at',name,x,y,z,'vs aim',points[-1])
                        if house_test:
                            def home(op,slot=0):
                                v=city('Forts/House',f' {op} {slot} 0')
                                print('House',op,slot,v,flush=True)
                                return v
                            if home(0)!=0 or home(7)!=1 or home(4)!=-1:raise RuntimeError('Unexpected existing house or outdoor purchase')
                            ttr('set FCCityFreeBuilding to 0')
                            ttr('player.AddItem SpareParts 53 1')
                            balance=expr('player.GetItemCount SpareParts')
                            print('Builder stage',expr('aaaObjectPlaceingQuest.Stage'))
                            if home(7)!=0 or home(1)!=1 or home(1)!=-1:raise RuntimeError('Door creation')
                            front=expr('player.AuxVarGetRef "_FCHomeDoor"')
                            def position():return [expr('player.GetPos '+a) for a in 'XYZ']
                            def look(angle,pitch=-6):
                                xr('input clear','head pose 0 1.14 0 0 -6 0','hand l grip pose -.25 .65 -.2 -5 45 0','hand r grip pose .25 .65 -.2 5 45 0')
                                time.sleep(.55)
                                yaw=(expr('player.GetAngle Z')-angle+180)%360-180
                                xr(f'head pose 0 1.14 0 {yaw} {pitch} 0')
                                time.sleep(.7)
                                return yaw
                            # Get the actual socket transform from the placed shell.
                            def pose(n):return expr('Call (CompileScript "FCHousePose.txt") '+str(n))
                            ax,ay,az,angle=[pose(n) for n in range(4)]
                            print('Socket',front,ax,ay,az,angle,pose(4))
                            if not 210<math.hypot(ax-x,ay-y)<270 or pose(4)!=1:raise RuntimeError('Misaligned doorway')
                            t=math.radians(angle)
                            ttr(f'player.SetPosEx {ax-730*math.cos(t)} {ay+730*math.sin(t)} {az+60}')
                            time.sleep(1)
                            look(angle+90)
                            def walk():
                                time.sleep(.55)
                                xr('stick l 0 .65')
                                try:
                                    for _ in range(50):
                                        distance=pose(5)
                                        if distance<162:break
                                        if distance<280:xr('stick l 0 .36')
                                        time.sleep(.05)
                                finally:xr('stick l 0 0')
                            if not film('FC-SteadyApproach',8,walk):raise RuntimeError('Approach cadence')
                            print('At door',position(),pose(5))
                            if pose(5)>180:raise RuntimeError('Door out of reach')
                            ttr(front+'.Activate player')
                            time.sleep(6)
                            if home(0)!=2:raise RuntimeError('Entry failed')
                            print('Entry',position())
                            yaw=look(90,-14)
                            def furnish():
                                time.sleep(1)
                                for slot in (2,0,1):
                                    if home(5,slot)!=1 or home(4,slot)!=1 or home(4,slot)!=-4:raise RuntimeError('Furniture')
                                    time.sleep(1.15)
                                xr(f'head to 0 1.14 0 {yaw-24} -8 0 1700')
                            if not film('FC-SteadyFurnish',9,furnish):raise RuntimeError('Furnish cadence')
                            if balance-expr('player.GetItemCount SpareParts')!=53:raise RuntimeError('Charge')
                            look(90)
                            xr('stick l 0 .45')
                            time.sleep(1.3)
                            xr('stick l 0 0')
                            print('Inside',position())
                            look(270)
                            def back():
                                time.sleep(.5)
                                xr('stick l 0 .46')
                                try:
                                    for _ in range(19):
                                        if expr('player.GetDistance FCHomeExit')<120:break
                                        time.sleep(.05)
                                finally:xr('stick l 0 0')
                            if not film('FC-SteadyExit',5,back):raise RuntimeError('Exit cadence')
                            if expr('player.GetDistance FCHomeExit')>180:raise RuntimeError('Exit out of reach')
                            ttr('FCHomeExit.Activate player')
                            time.sleep(6)
                            outside=position()
                            print('Outside',outside,pose(5))
                            if home(0)!=1 or not 40<pose(5)<185:raise RuntimeError('Wrong return')
                            look(angle+90)
                            def retreat():
                                xr('stick l 0 -.6')
                                time.sleep(2.45)
                                xr('stick l 0 0')
                            if not film('FC-SteadyReturned',4,retreat):raise RuntimeError('Return cadence')
                            walk()
                            if pose(5)>180:raise RuntimeError('Re-entry out of reach')
                            ttr(front+'.Activate player')
                            time.sleep(6)
                            if home(0)!=2 or any(home(5,n)!=0 for n in range(3)):raise RuntimeError('Lost furniture')
                            if cold is not None:
                                cold.update(pid=pid,front=front,outside=outside,balance=expr('player.GetItemCount SpareParts'))
                                ttr('save '+cold['name'])
                                time.sleep(5)
                                if not all(f.is_file() and f.stat().st_size for f in cold['files']):raise RuntimeError('Missing save pair')
                                cold['reload']=True
                                print('Saved furnished interior',pid,flush=True)
                                return
                            yaw=look(90,-12)
                            def tour():
                                xr('stick l 0 .45')
                                time.sleep(1.25)
                                xr('stick l 0 0',f'head to 0 1.14 0 {yaw+40} -16 0 1500')
                                time.sleep(2)
                                xr(f'head to 0 1.14 0 {yaw-40} -12 0 3000')
                                time.sleep(3.5)
                            if not film('FC-SteadyLivedIn',8,tour):raise RuntimeError('Tour cadence')
                            print('House round trip passed')
                            return
                        distance=240 if not i else 890
                        ttr(f'player.SetPosEx {x} {y-distance} {z+130}')
                        time.sleep(1)
                        ttr('player.SetAngle Z 359.95')
                        time.sleep(.7)
                        xr('input clear','head pose 0 1.14 0 0 -8 0','hand l grip pose -.25 .58 -.18 -5 45 0','hand r grip pose .25 .58 -.18 5 45 0')
                        time.sleep(.7)
                        yaw=(expr('player.GetAngle Z')+180)%360-180
                        print('Observer',yaw,[expr('player.GetPos '+axis) for axis in 'XYZ'])
                        pitch=-18 if not i else 2
                        xr(f'head pose 0 1.14 0 {yaw-14} {pitch} 0')
                        time.sleep(.7)
                        film('FC-Steady'+name,5,lambda:xr(f'head to 0 1.14 0 {yaw+14} {pitch} 0 4200'))
                    print('Verified builds',builds)
                    if len(builds)!=4:raise RuntimeError('Incomplete construction test')
                    return
                for category,piece in [] if '--outpost' in sys.argv else [('Boundaries','0F9CA2'),('Storage','139FC6')]:
                    palette='FCCityFree'+category
                    for _ in range(10):
                        if int(expr(page),16)&0xFFFFFF==0xA00+int(expr('ListGetFormIndex FCCityFreePalettes '+palette)):break
                        browse('y' if category=='Boundaries' else 'x',True)
                    else:raise RuntimeError('Missing category '+category)
                    base='FCCityPiece'+piece
                    index=int(expr('ListGetFormIndex '+palette+' '+base))
                    if index<0 or not city('City/FreeCatalog',f' 3 {index}'):raise RuntimeError('Missing piece '+base)
                    time.sleep(.8)
                    count='Call (CompileScript "FCQACountPiece.txt") '+base
                    before=expr(count)
                    place(base)
                    delta=expr(count)-before
                    print('Built',base,delta)
                    if delta!=1:raise RuntimeError('Incorrect placed count')
                if '--outpost' not in sys.argv:take('mixed')
                xr('btn b press 1300')
                time.sleep(2)
                if '--outpost' in sys.argv or '--guard-check' in sys.argv:
                    if '--party-check' not in sys.argv:ttr('tgm')
                    ttr('player.SetPosEx -53000 -78950 5380')
                    ttr('player.SetAngle Z 0')
                    time.sleep(2)
                ttr('set aaaSettlementSuppliesStorageLogic.foodcount to 30')
                ttr('set aaaSettlementDaysCounter.guardcap to 3')
                slot=int(expr('ListGetFormIndex FCCompanyDirectory KingsFaction'))
                if slot<0:raise RuntimeError('No faction')
                roster='aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"'
                for i in range(4):
                    if '--outpost' in sys.argv and i==2:
                        slot=int(expr('ListGetFormIndex FCCompanyDirectory NCRFactionNV'))
                    city('Forts/Company',f' 4 {slot} 0')
                    time.sleep(.6)
                    count=expr(roster)
                    food=expr('aaaSettlementSuppliesStorageLogic.foodcount')
                    print('Hired',count,'food',food,'founded',expr('aaaSettlementMainLogic.SettlementStarted'),'dead',expr('player.GetDead'))
                    if count!=min(i+1,3) or food!=max(20-10*i,0):
                        raise RuntimeError(('Incorrect guard roster or food',i,count,food))
                if expr(roster)!=3:raise RuntimeError(('Unstable posting fixture',points,expr(roster)))
                guards=[expr(f'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" {i}') for i in range(3)]
                if len(set(guards))!=3:raise RuntimeError('Repeated actor')
                if '--outpost' in sys.argv:
                    # QA scenery is authored in world coordinates. Test the player's
                    # actual review and placement path separately above.
                    layout=[]
                    # The south gate opens onto a clear north-south lane. Water
                    # and storage to the west, sleeping area to the north.
                    for x in range(-53900,-52099,300):
                        layout.append(('0F9CA2',x,-77150,90))
                        if x!=-53000:layout.append(('0F9CA2',x,-78650,270))
                    for y in range(-78500,-77299,300):
                        layout.extend([('0F9CA2',-54040,y,0),('0F9CA2',-51960,y,180)])
                    layout.extend([('3F1440',-53784,-77400,0),('3F1440',-52200,-78385,180),
                                   ('350475',-53242,-77426,0),('350475',-52488,-77426,0),
                                   ('139FC6',-53325,-77650,90),('139FC6',-52588,-77650,90),
                                   ('3460C9',-53125,-77705,90),('3460C9',-52410,-77676,90),
                                   ('174352',-53850,-77950,90),('1AF62E',-53850,-78065,0),
                                   ('1AF62E',-53786,-78065,4),('30B0C8',-53854,-77850,0),
                                   ('30B0C8',-53786,-77858,5),('139FC6',-53847,-78175,0)])
                    for code,x,y,angle in layout:
                        placed=expr(f'Call (CompileScript "FCQAOutpost.txt") FCCityPiece{code} ({x}) ({y}) {angle}')
                        if not isinstance(placed,str) or not int(placed,16):raise RuntimeError('Scenery failed '+code)
                    print('Outpost pieces',len(layout))
                    points=[(-53118,-78535,5312),(-52876,-78465,5312),(-53615,-77800,5312)]
                if len(points)!=3:raise RuntimeError(('Missing post targets',points))
                for i,(g,point) in enumerate(zip(guards,points)):
                    arg=f' (aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" {i})'
                    print('Before posting',g,city('Forts/GuardPost',arg+' 0 0 0 0'))

                    if city('Forts/GuardPost',arg+f' 1 ({point[0]}) ({point[1]}) ({point[2]})')!=1:raise RuntimeError('Post rejected')
                    nxt=city('Forts/GuardPost',arg+' 5 0 0 0')
                    print('Posted',g,'next',nxt)
                    if i<2 and nxt!=guards[i+1]:raise RuntimeError('No next guard')
                    if city('Forts/GuardPost',arg+' 0 0 0 0')!=2:raise RuntimeError('No post')
                if '--guard-check' in sys.argv:
                    time.sleep(8)
                    if expr(roster)!=3:raise RuntimeError('Roster lost after posting')
                    for i in range(3):
                        arg=f' (aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" {i})'
                        if city('Forts/GuardPost',arg+' 0 0 0 0')!=2:raise RuntimeError(('Post lost',i))
                    if '--sample-views' in sys.argv:
                        def guard_info(i,info):
                            return expr(f'Call (CompileScript "FCQAGuard.txt") (aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" {i}) {info}')
                        # Face a real posted actor. A retained order alone
                        # does not show where the actor actually ended up.
                        gaps=[guard_info(i,0) for i in range(3)]
                        if min(gaps)<0:raise RuntimeError(('Missing live guard or post',gaps))
                        print('Posted distances',gaps,flush=True)
                        index=gaps.index(min(gaps))
                        face_target(guard_info(index,1),guard_info(index,2))
                        take('guards')
                if '--outpost' in sys.argv:
                    ttr('set aaaSettlementDaysCounter.guardcap to 25')
                    ttr('set aaaSettlementSuppliesStorageLogic.foodcount to 90')
                    ttr('tgm')
                    for _ in range(5):
                        if not expr('MenuMode'):break
                        ttr('MenuTapKey 28')
                        time.sleep(.5)
                    print('Player',expr('player.GetPos X'),expr('player.GetPos Y'),expr('player.GetPos Z'),expr('player.GetDead'),expr('MenuMode'))
                    xr('head pose 0 1.18 0 0 -2 0')
                    time.sleep(3)
                    take('gate')
                    if expr('MenuMode') or expr('player.GetDead') or not expr('aaaSettlementMainLogic.SettlementStarted') or expr(roster)!=3:raise RuntimeError('Unsafe save')
                    ttr('save FC_Watchpost')
                    time.sleep(5)
                    for ext in ('.fos','.nvse'):
                        if not (profile/'saves'/('FC_Watchpost'+ext)).stat().st_size:raise RuntimeError('Missing save')
                return
            for name in ('00004346','0000434F','00015169','000151A3'):
                print('Stocked inventory',name,expr('player.GetItemCount '+name))
            prizes=[]
            for tier in range(3):
                item=expr(f'GetFormFromMod "Filthy Sunny Stakes.esp" "00080{tier}"')
                if not isinstance(item,str) or not int(item,16):raise RuntimeError('Missing prize')
                if '--score-run' not in sys.argv or tier==2:ttr('player.AddItem '+item+' 1 1')
                print('Prize',tier,item,expr('player.GetItemCount '+item))
                prizes.append(item)
                if tier==1:regular=item
            before_caps=expr('player.GetItemCount 0000000F')
            before_regular=expr('player.GetItemCount '+regular)
            def draw_prize():
                xr('input clear','hand l to grip -.22 .82 -.26 0 15 0 350','hand r to grip .22 .82 -.26 0 -15 0 350')
                time.sleep(.5)
                xr('thumbrest l on')
                time.sleep(.18)
                for v in ('on','off','on'):
                    xr('thumbrest r '+v)
                    time.sleep(.10)
                for _ in range(8):
                    s=core()
                    print('Browse',[(hex(x['form']),x['extent']) for x in s.get('previews',[])])
                    if any(x['form']==int(item,16) for x in s.get('previews',[])):break
                    xr('btn a press 160')
                    time.sleep(.35)
                else:raise RuntimeError('Missing cue on wheel')
                for distance in (.25,.25,.08,0,0):
                    if core()['openHand']<0:break
                    try:
                        point=json.loads(subprocess.check_output([sys.executable,str(root/'tests/pool-weapon-pose.py'),'wheel',str(distance),item]))['position']
                    except subprocess.CalledProcessError:
                        if core()['openHand']<0:break
                        raise
                    xr('hand r to grip '+' '.join(map(str,point))+' 0 45 0 400')
                    time.sleep(.48)
                    if core()['openHand']<0:break
                time.sleep(.95)
                xr('input clear')
                drawn=expr('player.GetEquippedObject 5')
                if item=='0000000F':
                    if core()['openHand']>=0 or expr('player.IsWeaponOut'):raise RuntimeError('Center cap failed to stow')
                    print('Center cap stowed cue')
                    return
                if drawn!=item or not expr('player.IsWeaponOut'):raise RuntimeError(('Cue draw failed',item,drawn))
                print('Draw',drawn)
            if '--cue-tiers' in sys.argv:
                xr('head pose 0 1.18 0 0 -14 0')
                for item,name in zip(prizes,('Rookie','Regular','Shark')):
                    if not film('FC-Wheel'+name,10,draw_prize):raise RuntimeError('Uneven wheel capture')
                    item='0000000F'
                    if name=='Shark':
                        if not film('FC-WheelClear',8,draw_prize):raise RuntimeError('Uneven cap capture')
                    else:draw_prize()
                return
            if '--draw-first' in sys.argv:draw_prize()
            if '--match-film' in sys.argv:
                xr('head pose 0 1.18 0 12 -12 0','hand l grip pose -.23 .71 -.26 -13 49 -12','hand r grip pose .26 .72 -.25 8 49 2')
                practice='--practice-stroke' in sys.argv
                ttr('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" '+('5' if practice else '6'))
                if '--score-run' in sys.argv:
                    # QA-only player simulator. No physical shot footage here.
                    exchanged='--trade-shots' in sys.argv
                    checkpoint=-1
                    previous=time.monotonic()
                    for _ in range(3600):
                        time.sleep(.25)
                        result=state('pool-result.json')
                        if result:
                            time.sleep(1.5)
                            diff=expr('player.GetItemCount '+regular)-before_regular
                            caps=expr('player.GetItemCount 0000000F')-before_caps
                            board=state('pool-chalkboard.json').get('scores')
                            print('Final rack',result,board,'Regular change',diff,'caps',caps)
                            if result['winner']!=0 or diff!=1 or caps!=150:raise RuntimeError('Player reward not proven')
                            if not board or sum(board)!=9:raise RuntimeError('Incorrect tally')
                            if exchanged and not all(board):raise RuntimeError('No shared scoring')
                            item=regular
                            if not film('FC-SplitScore' if exchanged else 'FC-StakesEarned',12,draw_prize):raise RuntimeError('Uneven draw')
                            return
                        rack=state('pool-match-state.json')
                        if time.monotonic()-previous>105:raise RuntimeError(('No progress',str(rack)[:235],state('pool-opponent.json')))
                        if not rack:continue
                        count=rack['shots']
                        if count!=checkpoint:
                            previous=time.monotonic()
                            print('Shot',count,'turn',rack['turn'],'lowest',rack['lowest'],'board',state('pool-chalkboard.json').get('scores'))
                            checkpoint=count
                        if rack['turn'] or rack['moving'] or rack['shotPending'] or rack['finished']:continue
                        if rack['inhand']:
                            xr('btn a press 180')
                            time.sleep(.55)
                            continue
                        if rack.get('equipmentPause'):continue
                        if rack.get('lowest')==0:continue
                        line=' '.join(f'{x} {y} {int(on)}' for x,y,_,_,on in rack['balls'][:10])
                        plan=subprocess.check_output([str(root/'build/pool-vr/player.exe')],input=line,text=True).split()
                        # Give Sunny another visit with a soft, straight contact.
                        if exchanged and count<12 and not state('pool-chalkboard.json').get('scores',[0,0])[1]:
                            import math
                            cue=rack['balls'][0]
                            obj=rack['balls'][rack['lowest']]
                            x,y=obj[0]-cue[0],obj[1]-cue[1]
                            norm=math.hypot(x,y)
                            plan=[x/norm,y/norm,385]
                        for key,value in zip(('X','Y','Speed'),plan):
                            ttr(f'PlayerRef.AuxVarSetFlt "*_FCQA{key}" {float(value):.9f}')
                        print('Player input',plan,state('pool-chalkboard.json').get('scores'))
                        time.sleep(1.5)
                    raise RuntimeError('Rack limit')
                for _ in range(540):
                    ready=state('pool-match-state.json')
                    if ready.get('actorStarted') or (practice and ready.get('mode')==1):break
                    time.sleep(.12)
                else:raise RuntimeError(('Missing opponent',state('pool-opponent.json')))
                import math
                def opening():
                    xr('head to .05 1.14 -.05 -9 -18 0 5600')
                    time.sleep(5.8)
                    xr('head to .015 1.17 -.025 3 -13 0 3200')
                rally='--exchange' in sys.argv and not practice
                marathon='--play-out' in sys.argv
                replay='--continue-rack-test' in sys.argv
                if not practice and not replay and not film('FC-SteadyTurnOpen' if marathon else 'FC-SteadyRackOpen' if rally else 'FC-SteadyOpen',9,opening):raise RuntimeError('Uneven opening')
                def play_visit(visit,attempt=0):
                    # A legal run of pots can consume more than 75 seconds.
                    # Bound idle time per shot as well as the whole visit.
                    last_shot=-1
                    for check in range(2400):
                        match=state('pool-match-state.json')
                        if match.get('shots',-1)>last_shot:
                            last_shot=match['shots']
                            last_progress=check
                        if check-(last_progress if last_shot>=0 else 0)>360:raise RuntimeError(('No shot progress',last_shot,state('pool-opponent.json')))
                        if match.get('inhand') and not match.get('turn') and not check%8:
                            print('Spot white',check,match.get('shots'))
                            xr('btn a press 180')
                        if state('pool-result.json'):return
                        if match and not any(match.get(k) for k in ('turn','moving','shotPending','inhand')):break
                        time.sleep(.25)
                    else:raise RuntimeError(('No playable turn',str(match)[:270]))
                    print('Turn',match['shots'],state('pool-chalkboard.json').get('scores'))
                    if '--cue-fixture' in sys.argv and not expr('player.IsWeaponOut'):
                        ttr('player.EquipItem '+item)
                        ttr('player.SetWeaponOut 1')
                        time.sleep(2)
                        if expr('player.GetEquippedObject 5')!=item:raise RuntimeError('Cue fixture unavailable')
                    elif not expr("player.IsWeaponOut"):draw_prize()
                    from pool_tracking import prepare_stroke, RetryAddress
                    try:stroke=prepare_stroke(match,state,core,xr,ttr,practice,marathon,rally,attempt)
                    except RetryAddress:return play_visit(visit,attempt+1)
                    label='FC-SteadyRackStroke' if rally else 'FC-PracticeStroke' if practice else 'FC-SteadyStroke'
                    if marathon and (visit>0 or replay):stroke()
                    elif not film('FC-SteadyTurnStroke' if marathon else label,12,stroke):raise RuntimeError('Uneven stroke')
                    xr('trigger l 0')
                    if state('pool-match-state.json').get('shots',0)<=match['shots']:raise RuntimeError('No strike')
                    if state('pool-planner.json').get('visible'):raise RuntimeError('Stale guide')
                    if rally:
                        # Keep the same rack. Put the cue down out of view before
                        # watching Sunny, without touching her position or score.
                        xr('hand r to grip .30 .56 -.20 0 54 12 700','hand l to grip -.23 .61 -.25 0 40 -12 700')
                        for _ in range(380):
                            frame=state('pool-match-state.json')
                            if frame and not any(frame.get(k) for k in ('turn','moving','shotPending')):return
                            if frame.get('turn') and frame.get('actorStarted'):break
                            if frame.get('finished') or state('pool-result.json'):return
                            time.sleep(.15)
                        else:raise RuntimeError(('Sunny did not start her reply',state('pool-opponent.json')))
                        def reply():
                            for _ in range(6):
                                target=state('pool-opponent.json')['look']
                                head=state()['head']['pos']
                                x,y,z=(a-b for a,b in zip(target,head))
                                turn=math.degrees(math.atan2(-x,-z))
                                tilt=math.degrees(math.atan2(y,math.hypot(x,z)))
                                # Stay at the actual address pose chosen by pool_tracking.
                                xr(f'head to {head[0]} {head[1]} {head[2]} {turn} {tilt-6} 0 1050')
                                time.sleep(1.28)
                        if marathon and (visit>0 or replay):reply()
                        elif not film('FC-SteadyTurnReply' if marathon else 'FC-SteadyRackReply',10,reply):raise RuntimeError('Uneven reply')
                        print('Reply',str(state('pool-match-state.json'))[:250])
                        if state('pool-match-state.json').get('shots',0)<match['shots']+2:raise RuntimeError('No reply registered')
                for visit in range(24 if marathon else 1):
                    play_visit(visit)
                    result=state('pool-result.json')
                    if result:
                        time.sleep(1)
                        print('Final',result,state('pool-chalkboard.json'))
                        if marathon and not result.get('finished'):raise RuntimeError('Rack aborted')
                        return
                if marathon:raise RuntimeError('No winner within visit limit')
                return
        for request in ((6,2) if '--shots' in sys.argv else (6,10,1,5,9,4,8,12,2)):
            rules=(request-1)//4
            mode=(request-1)%4+1
            ttr(f'PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" {request}')
            if '--draw-first' in sys.argv or ('--shots' in sys.argv and request==2):
                time.sleep(2.5)
                held=expr('player.GetEquippedObject 5')
                count=expr('player.GetItemCount '+item)
                print('Transition',held,count)
                if held!=item or count<1:raise RuntimeError('Lost selected cue during rack change')
            match={}
            for i in range(48 if mode==2 else 10):
                time.sleep(1)
                match=state('pool-match-state.json')
                if i==8 and not match and '--shots' in sys.argv:
                    for q in ('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"', 'MenuMode', 'player.IsInCombat','player.GetDead','SunnyRef.IsInCombat','SunnyRef.GetDead','player.GetEquippedObject 5','player.IsWeaponOut','SunnyRef.GetParentCell','player.GetParentCell'):
                        print('Diagnostic',q,expr(q),flush=True)
                    print((game/'FilthyCasualPool.log').read_text(errors='replace').splitlines()[-8:])
                    break
                if match.get('mode')!=mode or match.get('rules')!=rules:continue
                if i<6 and request in (6,10,1) and not (session/f'rack{request}.jpg').exists():
                    take(f'rack{request}')
                if mode!=2 or (match.get('shots',0)>0 and match.get('turn')==0 and not match.get('moving')):break
            print('Request',request,'actual', {key:match.get(key) for key in ('mode','rules','shots','turn','moving','finished','lowest')},'live balls',sum(b[4] for b in match.get('balls',[])),flush=True)
            if match.get('mode')!=mode or match.get('rules')!=rules:raise RuntimeError('Wrong rack')
            if mode==2 and (not match.get('shots') or match.get('turn')!=0 or match.get('moving')):raise RuntimeError('No Sunny handover')
            if mode!=2 and sum(b[4] for b in match['balls'])!=(16,10,13)[rules]:raise RuntimeError('Wrong rack size')
            if '--shots' in sys.argv:
                time.sleep(1)
                if not expr('player.IsWeaponOut'):
                    draw_prize()
                    time.sleep(.8)
                print('Weapon',str(state('pool-weapon.json'))[:300])
                # An unbraced trigger and A must never commit a shot.
                xr('trigger r .80')
                time.sleep(.8)
                if state('pool-planner.json').get('visible'):raise RuntimeError('Unbraced guide')
                xr('btn a press 180')
                time.sleep(.4)
                xr('trigger r 0')
                time.sleep(1)
                after=state('pool-match-state.json')
                if after.get('shots')!=match['shots'] or after.get('moving'):
                    raise RuntimeError('Remote shot')
            if request==2:break
            if not state('pool-result.json'):xr('btn b press 200')
            time.sleep(1.5)
            xr('input clear')
            (session/'pool-match-state.json').unlink(missing_ok=True)
            (session/'pool-result.json').unlink(missing_ok=True)
        items=state('pool-equipment.json').get('items',[])
        if not any(x['valid'] for x in items):raise RuntimeError('Missing equipment telemetry')
        low=[(x['ref'],x['world']) for x in items if x['valid'] and x['world'][2]<3495]
        print('Low equipment',low,flush=True)
        if low:raise RuntimeError('Equipment below table')
    finally:
        if '--qa-only' in sys.argv:
            print('Scenario completed',sys.exc_info()[0] is None,flush=True)
        for trace in ['mounted-sync','flight-rig']:
            f=session/(trace+'.jsonl')
            if f.exists():
                records=[]
                for line in f.read_text().splitlines():
                    try:records.append(json.loads(line))
                    except ValueError:pass
                if records:
                    print(trace,len(records),str(records[-1])[:360])
                    if trace=='mounted-sync':
                        for mode in (0,1):
                            seq=[r for r in records if r['bird']==mode]
                            if seq:
                                # Initial calibration is per vehicle, even within one game.
                                from itertools import groupby
                                segments=[list(group) for _,group in groupby(seq,key=lambda r:r.get('ref'))]
                                locked=[]
                                for group in segments:
                                    began=next((i for i,r in enumerate(group) if r['ready']),len(group))
                                    locked.extend(group[began:])
                                print('Motion',mode,'samples',len(seq),'vehicles',len(segments),'initializing',len(seq)-len(locked),'post-lock resets',sum(not r['ready'] for r in locked),'post-lock peak',max([r['gap'] for r in locked] or [0]))
        clean_exit=False
        if live and game_handle:
            if jean_hidden:
                try:print('Jean restore',expr(jean_cmd+'0'))
                except RuntimeError:print('Jean session ended before restore')
            if '--xr-stop' in sys.argv:
                try:xr('state stopping')
                except Exception as error:print('Session stop',error)
                k.WaitForSingleObject(game_handle,1500)
            if k.WaitForSingleObject(game_handle,0)!=0:
                try:ttr('qqq')
                except Exception:pass
            # Give the title time to release the renderer under GPU load.
            # Keep a timeout classified as a failure even for exit status 0.
            forced=k.WaitForSingleObject(game_handle,30000)!=0
            if forced:
                k.TerminateProcess(game_handle,0)
                k.WaitForSingleObject(game_handle,5000)
            exit_code=w.DWORD()
            clean_exit=bool(k.GetExitCodeProcess(game_handle,c.byref(exit_code))) and not forced and exit_code.value==0
            k.CloseHandle(game_handle)
            # A closed reporting pipe must not interrupt profile restoration.
            try:
                print(f'Game exit 0x{exit_code.value:08X} forced={forced} clean={clean_exit}',flush=True)
                if '--qa-only' in sys.argv and '--private-cases' in sys.argv and 'eyebot-native-capture' in cases:
                    print('Eyebot timing',state('eyebot-perf.json'),flush=True)
                if '--qa-only' in sys.argv and not menu_baseline and os.getenv('FC_QA_ROUTE')!='control' and (game/'SeatedControls.log').is_file():
                    for entry in (game/'SeatedControls.log').read_text(errors='replace').splitlines()[-30:]:
                        if 'Shadow cleanup message=' in entry:print(entry[entry.index('Shadow cleanup message='):],flush=True)
            except OSError:pass
        if reduced:render.unlink(missing_ok=True)
        for directory in render_dirs:
            if directory.is_dir() and not any(directory.iterdir()):directory.rmdir()
        launcher_timeout=k.WaitForSingleObject(handle,20000)!=0
        if launcher_timeout:
            # This handle came from our own CreateProcess on a private desktop.
            # Do not act on any other launcher or a client that may still be live.
            if peers or not live or not game_handle or any(
                    exe.lower() in subprocess.check_output(['tasklist','/fi','imagename eq '+exe],text=True).lower()
                    for exe in ('FalloutNV.exe','FalloutNV_FC2.exe')):
                raise RuntimeError('Isolated MO2 still active. Preserve recovery files.')
            if k.WaitForSingleObject(handle,0)!=0:
                if not k.TerminateProcess(handle,1) or k.WaitForSingleObject(handle,6000)!=0:
                    raise RuntimeError('Private launcher did not exit. Preserve recovery files.')
            try:print('Private launcher timed out after game exit',flush=True)
            except OSError:pass
        if inbox.exists() and inbox.read_bytes()==b'console qqq':inbox.unlink()
        support_data=b''
        if support_check:
            try:support_data=support_log.read_bytes()
            except OSError:pass
        for p,data in saved.items():
            if p.name=='FilthyCasualPool.log' and live and p.exists() and p.read_bytes()!=data:
                try:print([l for l in p.read_text(errors='replace').splitlines() if 'FAILED' in l or 'Initialize:' in l or 'Native cue contact' in l][:12])
                except OSError:pass
            if data is not None:p.write_bytes(data)
            else:p.unlink(missing_ok=True)
        restore_dirs()
        if support_check and live:
            required=[f'process={pid} | x86'.encode(),b'NVSE runtime=040020D0',b'Loaded module:',b'NVSE exit received']
            support_result=[marker in support_data for marker in required]
            try:print('Support process, runtime, modules, exit',support_result,len(support_data),flush=True)
            except OSError:pass
        if '--reload-seat' in sys.argv:
            for ext in ('fos','nvse'):(transient/('FC_SeatProbe.'+ext)).unlink(missing_ok=True)
        if '--flight' in sys.argv:aircraft.unlink(missing_ok=True)
        if jean_test:jean.unlink(missing_ok=True)
        if '--outpost' in sys.argv:deploy.unlink(missing_ok=True)
        if '--build' in sys.argv:counter.unlink(missing_ok=True)
        c.windll.user32.CloseDesktop(w.HANDLE(pi.desk))
        k.CloseHandle(handle)
        for p in session.iterdir():
            if p.is_dir():shutil.rmtree(p)
            elif p.suffix!='.jpg' or '--review' not in sys.argv:
                for attempt in range(40):  # A reader may still hold it for an instant.
                    try:
                        p.unlink()
                        break
                    except PermissionError:
                        if attempt==39:raise
                        time.sleep(.05)
        if not list(session.iterdir()):session.rmdir()
        if pete:
            if not all(path.is_file() and hashlib.sha256(path.read_bytes()).digest()==expected
                       for path,expected in zip(stocked_files,stocked_digests)):
                raise RuntimeError('Stocked save pair changed')
            if any((path.read_bytes() if path.exists() else None)!=saved[path] for path in table_probe):
                raise RuntimeError('Staged profile files not restored')
            print('Verified fixture and restored private selection',flush=True)
            if live and game_handle:
                easy_pete.receipt(root,pid,sys.exc_info()[0] is None,exit_code.value,forced,launcher_timeout)
        if headset_smoke:
            from datetime import datetime,timezone
            smoke['stockedUnchanged']=all(path.is_file() and candidate['digest'](path)==expected
                                          for path,expected in zip(stocked_files,stocked_digests))
            smoke.update(testedUtc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                         scenarioComplete=sys.exc_info()[0] is None and smoke['stockedUnchanged'],cleanExit=clean_exit,
                         launcherTimeout=launcher_timeout)
            if live and game_handle:
                smoke.update(exit=f'0x{exit_code.value:08X}',forced=forced)
            pending=root/'outputs'/('Headset-Smoke-1.3.tmp' if ttr_host.VERSION=='1.3' else 'Headset-Smoke.tmp')
            pending.write_text(json.dumps(smoke,indent=2))
            pending.replace(pending.with_suffix('.json'))
            if not smoke['stockedUnchanged']:
                raise RuntimeError('Check changed stocked save pair before continuing')
        if launcher_timeout:
            raise RuntimeError('Isolated MO2 timed out after the game exited. Private settings restored.')
        if support_check and live and not all(support_result):
            raise RuntimeError('Incomplete support capture')
        if '--qa-only' in sys.argv and not peers and not clean_exit and sys.exc_info()[0] is None:
            if cold is not None and cold.get('reload'):
                # A complete pair of save files is still worth verifying in
                # a fresh process. Fail the group after both process checks.
                cold.setdefault('failed_exits',[]).append(pid)
            else:
                raise RuntimeError('Gameplay completed without a clean exit')
if __name__=='__main__':
    staging_native=(os.getenv('FC_PACKAGE_ISOLATED_NATIVE')=='1' and '--package-probe' in sys.argv
                    and len(sys.argv)>1 and Path(sys.argv[1])==root/'work/package-qa/native/FalloutNV')
    if len(sys.argv)<2 or sys.argv[1].startswith('-') or not (staging_native or Path(sys.argv[1]).is_dir()):
        sys.exit('Usage: python tests/private-playtest.py "<Documents/My Games/FalloutNV>" --headset-smoke --qa-only [--review]')
    if '--headset-smoke' in sys.argv:
        if sys.argv[2:] not in (['--headset-smoke','--qa-only'],['--headset-smoke','--qa-only','--review']):
            raise ValueError('Use the headset smoke runner')
        import runpy
        sys.path.insert(0,str(root/'tools'))
        import fc_session
        candidate=runpy.run_path(str(root/'tools/headset_candidate.py'))
        with fc_session.simulator():
            candidate['preflight']()
            candidate['check']()
            profile,mod=candidate['profile'],candidate['mod']
            run()
    elif '--package-probe' in sys.argv:
        import fc_session, installer_qa
        with fc_session.simulator(), installer_qa.fixture(profile,mod) as package:
            profile,mod,qa=package
            run()
    elif '--archery' in sys.argv and '--private-cases' not in sys.argv:
        if not {'--qa-only','--core-candidate'}<=set(sys.argv) or '--two-games' in sys.argv or ttr_host.VERSION!='1.3':
            raise ValueError('Use single-player 1.3 private QA')
        import fc_session, archery_qa
        with fc_session.simulator():
            if '--races' in sys.argv and '--save-restart' in sys.argv:
                if '--pause-quit' not in sys.argv or '--races-probe' in sys.argv:
                    raise ValueError('Use private race restart with pause quit and no probe')
                import stocked_restart
                stocked_restart.run_twice(run,profile,marker,session)
            elif '--archery-starter' in sys.argv:archery_qa.launch(run,root,profile,mod,marker,session)
            else:run()
    elif '--the-long-haul' in sys.argv and '--private-cases' not in sys.argv:
        sys.path.insert(0,str(root/'tools'))
        import fc_session, waste_playtest
        with fc_session.simulator():
            waste_playtest.launch(run,root,profile,mod,marker,session)
    elif '--easy-pete' in sys.argv:
        sys.path.insert(0,str(root/'tools'))
        import fc_session
        with fc_session.simulator():run()
    elif '--save-restart' in sys.argv:
        if not {'--pause-quit','--qa-only','--core-candidate'}<=set(sys.argv) or '--two-games' in sys.argv:
            raise ValueError('Use the single-player private save test with pause quit')
        import stocked_restart
        stocked_restart.run_twice(run,profile,marker,session)
    elif '--private-cases' in sys.argv or '--saloon-recipe' in sys.argv:
        cases=['saloon-recipe'] if '--saloon-recipe' in sys.argv else sys.argv[sys.argv.index('--private-cases')+1].split(',')
        if set(sys.argv)&{'--race-case','--archery','--the-long-haul','--races'}:
            # These cases can use the initial save without reloading a human
            # over the selected appearance in the middle of the test.
            allowed={'center-cap','field-roundtrip','bottle-handoff','flashlight-reach','field-movement',
                     'wheel-pages','book-contacts'}
            if (len(cases)!=1 or cases[0] not in allowed or
                not {'--combined-slot','--races','--archery','--race-case','--qa-only'}<=set(sys.argv)
                or set(sys.argv)&{'--races-probe','--save-restart','--pause-quit','--two-games','--races-control'}):
                raise ValueError('Choose one compatible private case with a combined candidate')
        if 'saloon-recipe' in cases and '--saloon-recipe' not in sys.argv:raise ValueError('Use --saloon-recipe alone')
        if set(cases)-{case for group in regression_saves.values() for case in group}:raise ValueError('Unknown private case')
        if not (profile/marker).is_file() or session.exists():raise RuntimeError('Private QA profile unavailable')
        staged=[]
        try:
            if 'bottle-impact-runtime' in cases:
                target=mod/'NVSE/user_defined_functions/FCBottleImpact.txt'
                if not (mod/marker).is_file():raise RuntimeError('Unknown private mod')
                with target.open('xb') as out:
                    staged.append(target)
                    out.write((root/'tests/fixtures'/target.name).read_bytes())
            if '--support-check' in sys.argv:
                if not (mod/marker).is_file():raise RuntimeError('Unknown private mod')
                slot=mod/'NVSE/Plugins/000_FilthyCasualsSupport.dll'
                with zipfile.ZipFile(qa) as archive,slot.open('xb') as dst:
                    staged.append(slot)
                    dst.write(archive.read('Support/NVSE/Plugins/'+slot.name))
            for name,case in [('FC_QA_BookPlaced','controls-book-pickup'),('FC_CompanyGate','settlement-company')]:
                if case not in cases:continue
                for ext in ('.fos','.nvse'):
                    probe=profile/'saves'/(name+ext)
                    if probe.exists():raise RuntimeError('Preserving existing QA save '+str(probe))
                    staged.append(probe)
            for name,group in regression_saves.items():
                if not set(cases).intersection(group):continue
                for ext in ('.fos','.nvse'):
                    source=old/'profiles/FC Full Feature QA/saves'/(name+ext)
                    target=profile/'saves'/source.name
                    with source.open('rb') as src,target.open('xb') as dst:
                        staged.append(target)
                        shutil.copyfileobj(src,dst)
            if '--race-case' in sys.argv:
                import fc_session
                with fc_session.simulator():run()
            else:run()
        finally:
            for f in staged:f.unlink(missing_ok=True)
    elif '--prop' in sys.argv:
        esp='FC Jean Plane.esp'
        lod_override=None
        files={p:p.read_bytes() for p in (profile/'plugins.txt',profile/'loadorder.txt')}
        if not {'--candidate','--flight','--crew','--sound','--buckle'}<=set(sys.argv):raise ValueError('Use the private crew flight')
        if (not (mod/marker).is_file() or session.exists() or (mod/esp).exists()
                or any(esp.lower().encode() in data.lower() for data in files.values())):raise RuntimeError('Occupied Jean slot')
        try:
            if '--lod-refresh' in sys.argv:
                relative=Path('NVSE/Plugins/LOD Fixes.ini')
                original_lod=(mo/'mods/TTWVR LOD Medium'/relative).read_bytes()
                if original_lod.count(b'bAllowForceUpdates=0')!=1:raise RuntimeError('Unexpected LOD configuration')
                # Exclusive creation protects any existing personal settings.
                with (mod/relative).open('xb') as override:
                    lod_override=mod/relative
                    override.write(original_lod.replace(b'bAllowForceUpdates=0',b'bAllowForceUpdates=1'))
                print('Private LOD force update override enabled',flush=True)
            shutil.copyfile(root/'build/flight-assets'/esp,mod/esp)
            for p,data in files.items():p.write_bytes(data.rstrip()+b'\r\n'+esp.encode()+b'\r\n')
            run()
        finally:
            for p,data in files.items():p.write_bytes(data)
            (mod/esp).unlink(missing_ok=True)
            if lod_override:lod_override.unlink(missing_ok=True)
    elif '--buttercup' in sys.argv:
        if not {'--ride-film','--herd','--candidate'}<=set(sys.argv):raise ValueError('Use --ride-film --herd --candidate')
        esp='Filthy Casual Buttercup.esp'
        summon=mod/'NVSE/user_defined_functions/FCButtercupCall.txt'
        if summon.exists():raise RuntimeError('Occupied Buttercup script')
        target=mod/'Meshes/Creatures/FCButtercup'
        src=root/'build/vehicle-vr/buttercup'
        files={p:p.read_bytes() for p in (profile/'plugins.txt',profile/'loadorder.txt')}
        if (not (mod/marker).is_file() or session.exists() or target.exists() or (mod/esp).exists()
                or any(esp.lower().encode() in data.lower() for data in files.values())):raise RuntimeError('Occupied Buttercup slot')
        try:
            shutil.copytree(src/'Meshes/Creatures/FCButtercup',target)
            shutil.copyfile(src/esp,mod/esp)
            shutil.copyfile(root/'vehicle-vr'/summon.name,summon)
            for p,data in files.items():p.write_bytes(data.rstrip()+b'\r\n'+esp.encode()+b'\r\n')
            run()
        finally:
            for p,data in files.items():p.write_bytes(data)
            summon.unlink(missing_ok=True)
            (mod/esp).unlink(missing_ok=True)
            if target.exists():shutil.rmtree(target)
    elif '--bike-local' in sys.argv:
        target=mod/'Meshes/Creatures/UmMotorcycleA'
        if not (mod/marker).is_file() or session.exists() or target.exists():raise RuntimeError('Occupied motorcycle slot')
        try:
            shutil.copytree(root/'build/vehicle-vr/bike/Meshes/Creatures/UmMotorcycleA',target)
            run()
        finally:
            if target.exists():shutil.rmtree(target)
    elif set(sys.argv)&{'--vault-check','--party-check','--city-check'}:
        probe=None
        if '--house-restart' in sys.argv:
            import uuid
            if '--house-check' not in sys.argv or '--wrist-film' in sys.argv:raise ValueError('Use --house-check alone with --house-restart')
            name='FC_HomeQA_'+uuid.uuid4().hex[:12]
            files=[profile/'saves'/(name+ext) for ext in ('.fos','.nvse')]
            if any(f.exists() for f in files):raise RuntimeError('Occupied QA slot')
            probe=dict(name=name,files=files)
        try:
            for _ in range(2 if probe else 1):
                qa_lists={}
                qa_extra=[]
                try:run(probe)
                finally:
                    for file,data in qa_lists.items():file.write_bytes(data)
                    for file in qa_extra:file.unlink(missing_ok=True)
                if probe and not probe.get('reload'):raise RuntimeError('No furnished save')
            if probe and probe.get('failed_exits'):
                raise RuntimeError(('House gameplay completed without clean exit',probe['failed_exits']))
        finally:
            if probe:
                for f in files:f.unlink(missing_ok=True)
    elif '--score-run' in sys.argv:
        try:run()
        finally:
            if 'tick' in globals() and 'original' in globals():tick.write_bytes(original)
    elif '--split-rim' not in sys.argv:run()
    else:
        # Install private derived meshes only for this isolated session.
        if not (mod/marker).is_file() or session.exists():raise RuntimeError('QA profile not idle')
        target=mod/'meshes/Uhmatt/Creatures/UmJeep'
        if target.exists():raise RuntimeError('Preserving existing Jeep override')
        try:
            shutil.copytree(root/'build/vehicle-vr/jeep-local',target)
            run()
        finally:
            if target.exists():shutil.rmtree(target)
