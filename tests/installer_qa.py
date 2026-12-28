"""Exercise the selected ZIP with the private simulator, with no build directory overlays."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import os
import shutil
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'work/package-qa'
NAME = 'FC Private Playtest'
MOD = WORK/'mods'/NAME
PROFILE = WORK/'profiles'/NAME
NATIVE = WORK/'native'/'FalloutNV'
FLAGS = '--qa-only --package-probe --archery --races --races-probe --sync-test --reduced --raster --sound --no-dlss'.split()
if os.getenv('FC_QA_PHYSICAL')==os.getenv('FC_QA_EASY')=='1':raise ValueError('Choose one shot mode')
if os.getenv('FC_QA_COMPACT')=='1':FLAGS.append('--compact')
if os.getenv('FC_QA_FLASHLIGHT')=='1' and os.getenv('FC_QA_FLASHLIGHT_RT')=='1':
    FLAGS.remove('--raster')
if os.getenv('FC_QA_FLASHLIGHT')=='1' and os.getenv('FC_QA_FLASHLIGHT_DISPLAY')=='1':
    for flag in ('--reduced','--raster','--no-dlss'):
        if flag in FLAGS:FLAGS.remove(flag)
if os.getenv('FC_QA_PAIR_131'):
    from package_pair import MODES
    if os.environ['FC_QA_PAIR_131'] not in MODES or os.getenv('FC_QA_ROUTE')!='all':
        raise ValueError('Unknown private package pair mode')
    FLAGS.append('--two-games')
if os.getenv('FC_QA_EXIT') in ('menu','title'):
    FLAGS.append('--pause-quit')
    if os.getenv('FC_QA_EXIT')=='title':FLAGS.append('--return-first')
EXCLUDED = {'fc private vault.esp','filthy casual buttercup.esp','fc jean plane.esp','filthy casual glass.esp',
            'fc private house.esp','fcplayableraces.esp'}

def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def native_copy():
    """Seed the package's private write target, never a personal save/profile."""
    from usvfs_launch import my_documents_falloutnv
    source = my_documents_falloutnv()
    require(not (source/'NVVR-cmd.txt').exists(), 'Busy native console')
    require(NATIVE.resolve()==NATIVE and not NATIVE.exists(), 'Native overlay occupied')
    NATIVE.mkdir(parents=True)
    for name in ('TTWVR.state','TTWVR-shaders-card.bin','TTWVR-shaders-used.bin',
                 'TTWVR-shaders.bin','TTWVR-lamps-000DA726.bin'):
        item = source/name
        if item.is_file():
            limit=32 if name=='TTWVR-shaders.bin' else 16
            require(item.resolve()==item and item.stat().st_size<=limit*1024**2, 'Review local cache')
            shutil.copyfile(item, NATIVE/name)
    for name in ('RendererInfo.txt','TTWVR.log','TTWVR-prev.log'):
        (NATIVE/name).touch(exist_ok=False)
    require((NATIVE/'TTWVR.state').is_file(), 'No calibration copy')
    print('Private native state and output directory',NATIVE,flush=True)

CONTROL_DEPS={'lod':('TTWVR LOD Medium','lod fixes.dll'),
              'knvse':('kNVSE','knvse.dll'),
              'jg':('JohnnyGuitar NVSE','johnnyguitar.dll'),
              'tweaks':('Stewie Tweaks','nvse_stewie_tweaks.dll'),
              'showoff':('ShowOff NVSE','showoffnvse.dll'),
              'uio':('UIO','ui_organizer.dll')}
BASE_TITLE=os.getenv('FC_QA_CONTROL_BASE')=='1'
CONTROL_START=os.getenv('FC_QA_CONTROL_START','stocked')
OMIT=set(filter(None,os.environ.get('FC_QA_CONTROL_OMIT','').split(',')))
require(CONTROL_START in ('stocked','fresh','title') and OMIT<=CONTROL_DEPS.keys(),'Unexpected control case')
if BASE_TITLE:
    require(CONTROL_START=='title' and OMIT==CONTROL_DEPS.keys(),
            'Base-game isolation only runs the empty title control with optional plugins omitted')
if OMIT or CONTROL_START!='stocked':
    require(os.getenv('FC_QA_ROUTE')=='control','Dependency controls are for the empty QA profile only')
if OMIT:
    require(CONTROL_START=='title','Only isolate dependencies at the title screen')


def base_title_profile():
    # Limit a second exit control to the base game, player-owned DLC, JIP
    # (title status read) and the verified host. Never load a save here.
    require(BASE_TITLE and PROFILE.resolve()==WORK/'profiles'/NAME and
            (PROFILE/'.fc-private-fixture').is_file(),'Unexpected title fixture')
    enabled={NAME,'TTWVR 1.2','JIP LN Settings','JIP LN NVSE'}
    config=PROFILE/'modlist.txt'
    lines=config.read_text(encoding='utf-8-sig').splitlines()
    require({r[1:] for r in lines if r.startswith('+')}>=enabled,'Missing base title dependencies')
    config.write_text(''.join(('-'+r[1:] if r.startswith('+') and r[1:] not in enabled else r)+chr(10)
                              for r in lines),encoding='utf-8')
    base={name.casefold()+'.esm' for name in ('FalloutNV','DeadMoney','HonestHearts','OldWorldBlues',
          'LonesomeRoad','GunRunnersArsenal','CaravanPack','ClassicPack','MercenaryPack','TribalPack')}
    for name in ('plugins.txt','loadorder.txt'):
        target=PROFILE/name
        active=[r for r in target.read_text(encoding='utf-8-sig').splitlines() if r.lstrip('*').casefold() in base]
        require(len(active)==len(base) and {r.lstrip('*').casefold() for r in active}==base,
                'Review base title list')
        target.write_text(chr(10).join(active)+chr(10),encoding='utf-8')
    print('BASE TITLE ONLY',sorted(enabled),sorted(base),flush=True)


def check_control(pid):
    import headset_candidate
    expected={dll:(headset_candidate.mo/'mods'/folder/'nvse/plugins'/dll).resolve() for k,(folder,dll)
              in CONTROL_DEPS.items() if k not in OMIT}
    modules=headset_candidate.loaded_modules(pid,package=MOD,control_mods=(expected,{CONTROL_DEPS[k][1] for k in OMIT}))
    require(set(modules)==({'ttwvr.dll','bvr_xrsim32.dll'} | set(expected)),'Unexpected control payload')
    print('CONTROL',CONTROL_START,'omitted',sorted(OMIT),'verified',modules,flush=True)
    return modules


def archive_for_test():
    if os.getenv('FC_QA_FLASHLIGHT')=='1':
        require(os.getenv('FC_QA_PLAYER')=='1' and os.getenv('FC_QA_CHOICES')=='Flashlight'
                and os.getenv('FC_QA_ROUTE')=='custom' and not any(os.getenv(k) for k in
                ('FC_QA_LOCAL_KIT','FC_QA_TERMINAL','FC_BIKE_QA','FC_TOUR_QA','FC_QA_PAIR_131')), 'Flashlight only')
        if os.getenv('FC_QA_FRAME_LAMP')=='1':
            from package_flashlight_131 import FRAME
            with ZipFile(FRAME) as zipfile:
                require([p for p in zipfile.namelist() if p.lower().endswith('.dll')]==['NVSE/Plugins/SeatedControls.dll']
                        and zipfile.read('NVSE/Plugins/SeatedControls.dll')==(ROOT/'build/flashlight-frame/SeatedControls.dll').read_bytes(),
                        'Unexpected Frame lamp binary')
            return FRAME
        path=ROOT/'build/flashlight-download/Filthy-Flashlight-TTWVR-1.3.1.zip'
        require(hashlib.sha256(path.read_bytes()).hexdigest()=='d6b880320e7558e607862dcf84fbbd0e551e2054ee517bec2e3ed9b642c99a76','Wrong flashlight release')
        return path
    if os.getenv('FC_QA_PLAYER')=='1':
        from fc_player import OUT
        require(os.getenv('FC_QA_ROUTE') in ('quick','extended','custom') and not any(
            os.getenv(k) for k in ('FC_QA_TERMINAL','FC_BIKE_QA','FC_TOUR_QA','FC_QA_PAIR_131')),
            'Use the standalone player ZIP without overlays')
    else:
        from terminal_installer import OUT
    return OUT


def selection(z):
    if os.getenv('FC_QA_FLASHLIGHT')=='1':
        return {n.casefold():n for n in z.namelist()}
    from fc_fomod import CONFIG, ET, file_map, resolve_files, simulate
    from fc_catalog import MODS, choose, folders
    if os.getenv('FC_QA_PLAYER')=='1':from fc_player import choose
    route=os.getenv('FC_QA_ROUTE','all')
    checked=set()
    if route=='control':
        route='custom'
    elif route=='all':
        checked=set(MODS)
        if os.getenv('FC_QA_PAIR_131'):
            # Two processes in a single game folder. The opt-in diagnostic
            # writer is exclusive to that folder. Use the same normal Custom
            # gameplay selection on each seat, with its single log turned off.
            checked.remove('Support')
        route='custom'
    elif route=='custom':
        checked=set(os.environ['FC_QA_CHOICES'].split(','))
        require(checked<=MODS.keys(),'Unknown choice')
    doc=ET.fromstring(z.read(CONFIG))
    selected,pages,_=simulate(doc,route,checked)
    require(selected==folders(choose(route,checked)),'Incorrect package selection')
    print('Selection',route,len(pages),sorted(selected),flush=True)
    return resolve_files(file_map(z.namelist()),selected)

@contextmanager
def fixture(profile,mod):
    import installer, ttr_release, winreg, subprocess
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam\ActiveProcess') as key:
        client=winreg.QueryValueEx(key,'pid')[0]
    require(client>0 and 'steam.exe' in subprocess.check_output(['tasklist','/fi',f'PID eq {client}'],text=True).casefold(),
            'No registered Steam client. Refusing a launch that can bring up the stock game launcher.')
    require(sys.argv[2:]==FLAGS and ttr_release.REVISION=='1.3.1' and ttr_release.VERSION=='1.3','Unexpected package test flags')
    require(os.getenv('FC_QA_PRIVATE_VFS')=='1','Use the private VFS')
    require(all(p.name==NAME and (p/'.fc-private-fixture').is_file() for p in (profile,mod)), 'Use only the marked fixture')
    require(WORK.resolve()==WORK and not WORK.exists() and not (ROOT/'work/private-playtest').exists(),'Private package scratch is occupied')
    require(not any(os.getenv('FC_QA_'+k) for k in ('WITHOUT','ACTIVE','BOW','PEERS','STOCK_RELOADS')),'Unexpected QA override')
    ttr_release.verify_pe(ttr_release.DLL)
    slot=installer.slot
    archive=archive_for_test()
    expected=os.environ['FC_QA_EXPECTED_ARCHIVE']
    require(ttr_release.sha(archive)==expected,'Installer changed')
    src=slot.mo/'profiles/FC Core Plus 1.3'
    WORK.mkdir()
    try:
        MOD.mkdir(parents=True)
        PROFILE.mkdir(parents=True)
        (WORK/'overwrite').mkdir()
        for path in profile.iterdir():
            if path.is_file() and (path.suffix.lower() in ('.ini','.txt') or path.name=='.fc-private-fixture'):
                shutil.copyfile(path,PROFILE/path.name)
        require({'LocalSaves=true','LocalSettings=true'}<=set((PROFILE/'settings.ini').read_text().splitlines()),'Non-local QA settings')
        if os.getenv('FC_PACKAGE_ISOLATED_NATIVE')=='1':
            native_copy()
            # The helper also validates every save path again at launch.
            # Do not inherit a conflicting fallback from the donor's preferences.
            import re
            private_prefs=PROFILE/'FalloutPrefs.ini'
            prefs=private_prefs.read_bytes()
            prefs=re.sub(rb'(?im)^(slocalsavepath\s*=\s*)Saves(?=\\\s*$)',rb'\g<1>__MO_Saves',prefs)
            private_prefs.write_bytes(prefs)
        if os.getenv('FC_QA_SILENT')=='1':
            ini=PROFILE/'Fallout.ini'
            original=ini.read_bytes()
            require(original.count(b'bEnableAudio=1')==1,'Review isolated audio settings')
            ini.write_bytes(original.replace(b'bEnableAudio=1',b'bEnableAudio=0'))
        (PROFILE/'saves').mkdir()
        for name in ('FC_Ready_Pool','FC_Stocked','FC_NoMarker','FC_Fresh','FC_Settled','FC_Next'):
            for ext in ('.fos','.nvse'):
                path=profile/'saves'/(name+ext)
                shutil.copyfile(path,PROFILE/'saves'/path.name)
        with ZipFile(archive) as z:
            used=selection(z)
            require(len(used)>0 and sum(z.getinfo(n).file_size for n in used.values())<350*1024**2,'Check fixture size')
        if os.getenv('FC_QA_LOCAL_KIT'):
            from local_playtest_kit import stage_private
            tour_plugin,reader_plugin=stage_private(MOD,os.environ)
            print('Private combined ZIP',os.environ['FC_QA_LOCAL_KIT'],flush=True)
            if os.getenv('FC_QA_CHALLENGE'):
                from guest_update import stage as stage_update
                stage_update(MOD,os.environ)
        else:
            with ZipFile(archive) as z:
                for key,name in used.items():
                    rel=name if os.getenv('FC_QA_FLASHLIGHT')=='1' else name.split('/',1)[1]
                    path=MOD/rel
                    require(MOD in path.resolve().parents and ':' not in rel and key==rel.casefold(),'Unexpected archive path')
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with path.open('xb') as out:
                        out.write(z.read(name))
            if os.getenv('FC_QA_PAIR_131') and os.environ['FC_QA_PAIR_131']!='probe':
                from package_pair import stage_robot
                stage_robot(MOD)
            tour_plugin=None
            if os.getenv('FC_TOUR_QA'):
                from pool_tour import stage
                require(os.getenv('FC_QA_ROUTE')=='all','Tour QA requires the complete isolated package')
                tour_plugin=stage(MOD,archive)
                print('Private table tour',os.environ['FC_TOUR_QA'],flush=True)
            if os.getenv('FC_BIKE_QA'):
                import roadside_bikes
                require(os.getenv('FC_QA_ROUTE')=='all' and os.getenv('FC_QA_PAIR_131') in (None,'motorcycle'),'Local QA only')
                roadside_bikes.stage(MOD,archive)
                print('Private motorcycle overlay',os.environ['FC_BIKE_QA'],flush=True)
            reader_plugin=None
            if os.getenv('FC_QA_TERMINAL'):
                from qa_terminal import stage as stage_reader
                require(os.getenv('FC_QA_ROUTE') in ('all','custom'),'Choose a gameplay package for the QA reader')
                reader_plugin=stage_reader(MOD)
        if os.getenv('FC_QA_ROAD_MATERIAL'):
            from road_material import stage as stage_material
            stage_material(MOD,slot.mo)
        if reader_plugin:
            os.environ['FC_TERMINAL_TEST_HOME']=str(ROOT/'work/release-audit/terminal-current')
            print('Private QA reader',os.environ['FC_QA_TERMINAL'],flush=True)
        udfs=MOD/'NVSE/user_defined_functions'
        if (udfs/'FilthyCasualPool/MatchPhysics.txt').is_file():
            require(not (udfs/'FCQAPoolTrace.txt').exists(),'QA benchmark already in archive')
            shutil.copyfile(ROOT/'tests/fixtures/FCQAPoolTrace.txt',udfs/'FCQAPoolTrace.txt')
        if os.getenv('FC_QA_ROUTE')=='all':
            probes=['FCQAFlightSeat.txt','FCQACountPiece.txt','FCQANearPiece.txt']
            if os.getenv('FC_QA_PAIR_131') in ('truck','motorcycle'):
                probes.append('FCQATruck.txt')
            for file in probes:
                require(not (udfs/file).exists(),'QA fixture already in archive')
                shutil.copyfile(ROOT/'tests/fixtures'/file,udfs/file)
            # Optional pre-founded outpost. Never ask the player to load a
            # real save for placement testing or change the source fixture.
            pair=[profile/'saves'/('FC_Watchpost'+ext) for ext in ('.fos','.nvse')]
            if all(p.is_file() and p.resolve()==p for p in pair):
                for p in pair:shutil.copyfile(p,PROFILE/'saves'/p.name)
        if os.getenv('FC_QA_FLASHLIGHT')=='1' and os.getenv('FC_QA_FLASHLIGHT_DISPLAY')=='1':
            target=MOD/'NVSE/Plugins/TTWVR/TTWVR.ini'
            target.parent.mkdir(parents=True,exist_ok=True)
            config=(ttr_release.DLL.parent/'TTWVR/TTWVR.ini').read_bytes()
            if os.getenv('FC_QA_FLASHLIGHT_SCALE'):
                import re
                scale=int(os.environ['FC_QA_FLASHLIGHT_SCALE'])
                require(50<=scale<=250,'Unexpected VR resolution')
                config,count=re.subn(rb'(?m)^Resolution=\d+%',f'Resolution={scale}%'.encode(),config)
                require(count==1,'Expected one resolution setting')
                rt=b'On' if os.getenv('FC_QA_FLASHLIGHT_RT')=='1' else b'Off'
                config,count=re.subn(rb'(?m)^Ray Tracing=(On|Off)',b'Ray Tracing='+rt,config)
                require(count==1,'Expected one ray tracing setting')
                if os.getenv('FC_QA_FRAME_LAMP')=='1':
                    config=config.replace(b'Upscaler=DLSS',b'Upscaler=FSR').replace(b'Frame Gen=On',b'Frame Gen=Off')
            with target.open('xb') as copy:
                copy.write(config)
        plugins={p.name.casefold() for p in MOD.glob('*.esp')}
        slots={p.name.casefold() for p in (slot.mo/'mods'/slot.name).glob('*.esp')} | {'fcarchery.esp','fceasypeasy.esp','fcsaloonnine.esp'}
        from installer_loadout import ORDER
        overlays={'fc table tour.esp','robco filthy qa terminal.esp'}
        for name in ('plugins.txt','loadorder.txt'):
            rows=(src/name).read_text(encoding='utf-8-sig').splitlines()
            rows=[line for line in rows if line.lstrip('*').casefold() not in ((slots|EXCLUDED|set(ORDER))-plugins)|overlays]
            if tour_plugin:rows.append(tour_plugin)
            if reader_plugin:rows.append(reader_plugin)
            index=[line.lstrip('*').casefold() for line in rows]
            require(plugins<=set(index) and not set(index)&EXCLUDED, 'Unexpected package plugin list')
            (PROFILE/name).write_text('\n'.join(rows)+'\n',encoding='utf-8')
            for i,esp in enumerate(index):
                if esp in plugins:
                    stamp=1750000000+i*120
                    os.utime(MOD/esp,(stamp,stamp))
        control=os.getenv('FC_QA_ROUTE')=='control'
        require((MOD/'NVSE/Plugins/SeatedControls.dll').is_file()!=control,'Choose a gameplay preset with the core or the empty control')
        if control:require(not any(MOD.rglob('*.dll')) and not plugins,'Unexpected control payload')
        if OMIT:
            config=PROFILE/'modlist.txt'
            lines=config.read_text(encoding='utf-8-sig').splitlines()
            for key in sorted(OMIT):
                name=CONTROL_DEPS[key][0]
                require(lines.count('+'+name)==1,'Review dependency list '+name)
                extras={p.name.casefold() for p in (slot.mo/'mods'/name).iterdir()
                        if p.suffix.casefold() in ('.esp','.esm')}
                require(extras==({'ttwvr lod.esp'} if key=='lod' else set()),'Review title mod '+name)
                for file in ('plugins.txt','loadorder.txt'):
                    listing=PROFILE/file
                    entries=listing.read_text(encoding='utf-8-sig').splitlines()
                    listing.write_text(chr(10).join(e for e in entries if e.lstrip('*').casefold() not in extras)+chr(10),
                                       encoding='utf-8')
                lines[lines.index('+'+name)]='-'+name
            config.write_text(chr(10).join(lines)+chr(10),encoding='utf-8')
        if BASE_TITLE:base_title_profile()
        os.environ['FC_QA_PACKAGE']='1'
        print('Isolated installer',expected,'files',len(used),'plugins',len(plugins),flush=True)
        yield PROFILE,MOD,archive
    finally:
        os.environ.pop('FC_QA_PACKAGE',None)
        if WORK.resolve()!=ROOT/'work/package-qa':
            raise ValueError('Unexpected package cleanup path')
        shutil.rmtree(WORK)

def verify_live(pid,expr,core):
    import headset_candidate, ttr_release
    modules=headset_candidate.loaded_modules(pid,package=MOD)
    order={}
    for plugin in MOD.glob('*.esp'):
        require(expr(f'IsModLoaded "{plugin.name}"')==1,'Not active '+plugin.name)
        order[plugin.name]=int(expr(f'GetModIndex "{plugin.name}"'))
    with ZipFile(archive_for_test()) as archive:
        if os.getenv('FC_QA_PLAYER')=='1':
            active=selection(archive)
            expected={Path(key).name:hashlib.sha256(archive.read(name)).hexdigest()
                      for key,name in active.items() if key.endswith('.dll')}
            expected.update({'ttwvr.dll': ttr_release.sha(ttr_release.DLL),
                             'bvr_xrsim32.dll': ttr_release.sha(ROOT/'xrsim/build/bvr_xrsim32.dll')})
            require(modules==expected, 'Core game modules differ from installer selection')
        provided={p.split('/',1)[1].casefold() for p in archive.namelist() if p.lower().endswith('.esp')}
    from installer_loadout import ORDER,correct_order
    for name in sorted(EXCLUDED | ((provided|set(ORDER)) - {p.casefold() for p in order})):
        require(expr(f'IsModLoaded "{name}"')==0,'Unexpected private mod '+name)
    require(correct_order(order),'Unexpected plugin order in private QA profile')
    info=core()
    require(info.get('pid')==pid and info.get('menu')==0,'Not in game')
    receipt=dict(pid=pid,compact=os.getenv('FC_QA_COMPACT')=='1',audioDisabled=os.getenv('FC_QA_SILENT')=='1',
                 physical=os.getenv('FC_QA_EASY')!='1',shotConfig=('easy' if os.getenv('FC_QA_EASY')=='1' else
                 'physical' if os.getenv('FC_QA_PHYSICAL')=='1' else 'default'),
                 startLightOff=os.getenv('FC_QA_LIGHT_OFF')=='1',route=os.getenv('FC_QA_ROUTE','all'),choices=os.getenv('FC_QA_CHOICES',''),archive=os.environ['FC_QA_EXPECTED_ARCHIVE'],modules=modules,plugins=order,frameSize=[774,828] if '--compact' in FLAGS else [1032,1104],
                 host=ttr_release.REVISION,hostSha=ttr_release.sha(ttr_release.DLL),mask=info.get('featureMask'),exe=ttr_release.sha(headset_candidate.qa['game']/'FalloutNV.exe'))
    if os.getenv('FC_QA_PLAYER')=='1':receipt['edition']='Core'
    if os.getenv('FC_QA_FLASHLIGHT')=='1':receipt['edition']='Flashlight'
    if os.getenv('FC_QA_LOCAL_KIT'):receipt['kit']=os.environ['FC_QA_LOCAL_KIT']
    if os.getenv('FC_QA_FRAME_TEST'):
        from xr_candidate import REFERENCE
        stamp=json.loads((ROOT/'xrsim/build/frame-test.json').read_bytes())
        require(stamp['reference']==REFERENCE and stamp['candidate']!=REFERENCE and
                stamp['candidate']==modules['bvr_xrsim32.dll']==os.environ['FC_QA_FRAME_TEST'],
                'Wrong frame-test runtime')
        receipt['frameTest']=stamp['candidate']
        receipt['verticalRenderMarginDeg']=int(os.environ.get('FC_XRSIM_RENDER_MARGIN','0'))
        receipt['recommendedEye']=[2064,2208] if os.getenv('FC_QA_FULL_RENDER')=='1' else receipt['frameSize']
        if os.getenv('FC_QA_ROAD_MATERIAL'):
            from road_material import receipt as material_receipt
            receipt['roadMaterial']=material_receipt(MOD)
    if os.getenv('FC_QA_CHALLENGE'):
        from guest_update import NAME,INFO,read
        stamp=read(INFO)
        require(receipt.get('kit')==stamp['base'] and modules[NAME]==stamp['after'] and
                os.environ['FC_QA_CHALLENGE']==stamp['sha256'],'Wrong guest version loaded')
        receipt['challenge']=stamp['sha256']
    if os.getenv('FC_TOUR_QA'):receipt['tour']=os.environ['FC_TOUR_QA']
    if os.getenv('FC_BIKE_QA'):receipt['bikes']=os.environ['FC_BIKE_QA']
    if os.getenv('FC_QA_TERMINAL'):receipt['reader']=os.environ['FC_QA_TERMINAL']
    (WORK/'live.json').write_text(json.dumps(receipt,indent=2))
    print('In game',pid,sorted(modules),order,'mask',info.get('featureMask'),flush=True)


if __name__=='__main__':
    import subprocess
    sys.path.insert(0,str(ROOT/'tools'))
    import installer
    if len(sys.argv)!=2:
        raise SystemExit('Use --isolated for the local simulator')
    isolated = sys.argv[1]=='--isolated'
    native=NATIVE if isolated else Path(sys.argv[1])
    if not isolated and not native.is_dir():
        raise SystemExit('Use --isolated or supply the native FalloutNV Documents folder')
    env=dict(os.environ,FC_QA_EXPECTED_ARCHIVE=hashlib.sha256(archive_for_test().read_bytes()).hexdigest(),
             FC_QA_PRIVATE_VFS='1',FC_ARCHERY_KIT='0',FC_WASTE_CASE='smoke')
    if 'FC_QA_ROAD_MATERIAL' in env:
        require(isolated and env.get('FC_QA_FRAME_TEST') and env['FC_QA_ROAD_MATERIAL'] in ('console','cabin'),
                'Roadster materials are private frame probes only')
    if 'FC_QA_FULL_RENDER' in env:
        require(isolated and env.get('FC_QA_FRAME_TEST') and env['FC_QA_FULL_RENDER']=='1'
                and '--compact' not in FLAGS and '--two-games' not in FLAGS,
                'Full-resolution trial requires a single private frame probe')
    if 'FC_XRSIM_RENDER_MARGIN' in env:
        require(isolated and env.get('FC_QA_FRAME_TEST') and env['FC_XRSIM_RENDER_MARGIN'] in ('0','3','5'),
                'Extra render area is limited to an isolated runtime test')
    env['FC_PACKAGE_ISOLATED_NATIVE']='1' if isolated else '0'
    # The shipping robot writes its bounded pose sample only when this process
    # has a private receiver. Keep the shipped DLL and existing load order intact.
    if env.get("FC_QA_TERMINAL") and not env.get("FC_QA_PAIR_131"):
        env["FC_PETE_QA_DIR"]=str(ROOT/"work/private-playtest")
    (ROOT/'work/worlds/closed').unlink(missing_ok=True)
    raise SystemExit(subprocess.run([sys.executable,'-B','-u',str(ROOT/'tests/private-playtest.py'),str(native),*FLAGS],
                                    cwd=ROOT,env=env).returncode)
