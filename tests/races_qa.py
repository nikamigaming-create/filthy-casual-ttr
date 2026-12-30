"""Private TTW race QA. Test clicks on native tiles, never OS input.

Matrix for both stories, both sexes and each form:
* Check native button labels, hover, selection, back/next, portrait and confirm.
* Check race, actor values and radiation response before and after switching.
* Check toddler scale, birthday child, adult restoration, and stock human fallback.
* Review 2 s composed pairs for portrait/world, hand motion and Wrist-Boy when equipped.
* A missing row, stale frame, missing hand or wrong race fails the corresponding claim.
"""
import os
from pathlib import Path
import json
import re
import sys
import time

ESP = 'FCPlayableRaces.esp'
MENU = 'RaceSexMenu/NOGLOW_BRANCH/RSM_Background'

def stage(root,profile,mod,files):
    if profile.name!='FC Private Playtest' or not all((d/'.fc-private-fixture').exists() for d in (profile,mod)):
        raise RuntimeError('Private races fixture required')
    if '--races-control' in sys.argv:
        if '--races-probe' in sys.argv or '--save-restart' in sys.argv:
            raise ValueError('Run the stock control alone')
        return
    import runpy
    payload=runpy.run_path(str(root/'tools/race_payload.py'))['payload']
    files.update({mod/rel:data for rel,data in payload(root/'build/races').items()})
    if mod/ESP not in files:
        raise RuntimeError('Build races first')
    for name in ('plugins.txt','loadorder.txt'):
        path=profile/name
        if ESP.encode() in files[path]:
            raise RuntimeError('Already in private profile')
        files[path]=files[path].rstrip()+b'\r\n'+ESP.encode()+b'\r\n'

def combined(root,profile,mod,files,road):
    """Load the launcher's plugin order without using the headset profile's saves or INIs."""
    import play_everything as release
    control='--races-control' in sys.argv
    if profile.name!='FC Private Playtest' or profile.name!=mod.name or (mod/ESP in files)==control:
        raise ValueError('Expected a staged private race build')
    if control and (road or (mod/ESP).exists()):raise ValueError('Need a clean Core Plus control')
    if not all((d/'.fc-private-fixture').is_file() for d in (profile,mod)):
        raise ValueError('Unmarked QA profile')
    src=release.base.mo/'profiles'/release.profile_name(road)
    candidate=release.current_modlist((src/'modlist.txt').read_bytes(),road)
    release.check_profile(road,candidate)
    # Archery, Races and The Long Haul are already staged in our throwaway
    # provider. Include the other two providers below it. USVFS replaces
    # only the original host name on this marked private fixture.
    listing=profile/'modlist.txt'
    raw=listing.read_bytes()
    label=b'+'+mod.name.encode()
    extra=[release.EZPZ_MOD_NAME,release.base.name]
    if raw.count(label)!=1 or any(n.encode() in raw for n in extra):
        raise RuntimeError('Unexpected private mod list')
    files[listing]=raw.replace(label,label+b''.join(b'\r\n+'+n.encode() for n in extra))
    files[mod/release.PETE]=(root/'build/easy-pete'/release.PETE).read_bytes()
    if os.environ.get('FC_QA_INSTALLED')=='1':
        # The shake-out before a headset session: run what the headset will run, not today's working copies.
        # Whatever this fixture put above the headset slot goes back to the slot's own bytes.
        n=0
        for folder in (release.base.manifest.parent,release.ARCHERY_MOD,release.EZPZ_MOD,release.RACES_MOD):
            for path in folder.rglob('*'):
                if not path.is_file() or path.name.startswith('.fc-') or path.suffix.lower()=='.ini':continue
                rel=path.relative_to(folder)
                if (mod/rel).exists() or mod/rel in files:files[mod/rel]=path.read_bytes();n+=1
        bow=os.environ.get('FC_QA_BOW')      # One new core over an otherwise installed set, before it is allowed near the headset.
        if bow:files[mod/'NVSE/Plugins/SeatedControls.dll']=Path(bow).read_bytes()
        print('Installed headset files on top',n,'new core' if bow else '',flush=True)
    # To find which part causes a fault: an empty file in its place is a plugin the game cannot load.
    for name in filter(None,os.environ.get('FC_QA_WITHOUT','').split(',')):
        if not any((release.base.mo/'mods').glob(f'*/NVSE/Plugins/{name}.dll')):raise ValueError('No such plugin '+name)
        files[mod/'NVSE/Plugins'/(name+'.dll')]=b''
        print('Left out',name,flush=True)
    # The installed add-on once lost its robot model, and Pete stayed human without a word. Stage the built art.
    art=root/'build/easy-pete'
    for file in [f for kind in ('meshes','textures') for f in (art/kind).rglob('*') if f.is_file()]:
        files[mod/file.relative_to(art)]=file.read_bytes()
    for esp in ('FCEasyPeasy.esp','FCSaloonNine.esp'):
        if (mod/esp).exists():raise RuntimeError('Occupied QA plugin '+esp)
        files[mod/esp]=(release.EZPZ_MOD/esp).read_bytes()
    pool='FilthyCasualPoolInput.dll'
    files[mod/'NVSE/Plugins/FilthyCasualPool'/pool]=(root/'build/pool-vr'/pool).read_bytes()
    for name in ('plugins.txt','loadorder.txt'):
        data=(src/name).read_bytes()
        if control:
            lines=data.splitlines(keepends=True)
            without=b''.join(row for row in lines if row.strip()!=ESP.encode())
            if data==without or ESP.encode() in without:raise ValueError('Unexpected race load list')
            data=without
        if road:
            from waste_playtest import world_plugins
            for esp in world_plugins():
                if (mod/esp) not in files:raise RuntimeError('Optional world is not staged')
                data=data.rstrip()+b'\r\n'+esp.encode()+b'\r\n'
        if name=='plugins.txt' and os.environ.get('FC_QA_ACTIVE'):
            # Only the first so many plugin files. 18 is the game and Tale of Two Wastelands alone.
            rows=[row for row in data.splitlines() if row.strip() and not row.startswith(b'#')]
            data=b'\r\n'.join(rows[:int(os.environ['FC_QA_ACTIVE'])])+b'\r\n'
        files[profile/name]=data
    print('Combined candidate',src.name,'with private settings and fixture',flush=True)


def order_private_plugins(profile,mod,prior):
    """Direct USVFS skips MO2's timestamp sort. Date only disposable ESP copies."""
    import os
    if profile.name!='FC Private Playtest' or mod.name!=profile.name or not (mod/'.fc-private-fixture').is_file():
        raise ValueError('Private fixture only')
    extra=['FCArchery.esp','FCEasyPeasy.esp','FCSaloonNine.esp']
    if '--races-control' not in sys.argv:extra.append(ESP)
    if '--the-long-haul' in sys.argv:
        from waste_playtest import world_plugins
        extra=['FCTheLongHaul.esp',*extra,*world_plugins()]
    if '--ringers' in sys.argv:extra.append('FCDeadRingers.esp')
    order=(profile/'loadorder.txt').read_text(encoding='utf-8-sig').splitlines()
    if [item for item in order if item in extra]!=extra:raise ValueError('Unexpected candidate load order')
    for i,name in enumerate(extra):
        file=mod/name
        if prior[file] is not None or file.resolve().parent!=mod:raise ValueError('Non-disposable ESP')
        stamp=int(time.time())+60*(1+i)
        os.utime(file,(stamp,stamp))


def restart(scene,cold):
    # stocked_restart owns the disposable save name, byte-for-byte checks,
    # second process, cleanup and the separate exit status.
    options={'--mutant-kit-restart':5,'--glowing-restart':4,'--vault-restart':17,'--scout-restart':18}
    selected=[n for flag,n in options.items() if flag in sys.argv]
    if len(selected)>1:raise ValueError('Only one disposable race per cold restart')
    race=selected[0] if selected else 3
    kit=race in (5,17,18)
    from race_scenes import LOOKS
    style=LOOKS[race-1][0]
    def inspect_kit(equipped):
        scene.check('player.AuxVarGetFlt "_FCMutantKit"',1)
        for i in (0,3,6):
            part=f'(GetFormFromMod "{ESP}" "000A0{i}")'
            scene.check(f'player.GetItemCount {part}',1)
            scene.check(f'player.GetEquipped {part}',int(equipped))
        scene.check('player.GetAV DamageThreshold',7 if equipped else 0)
        if equipped:scene.fitted(race,'Light')
    if not cold.get('reload'):
        scene.go('player.ModAV RadiationRads 12')
        scene.change(race,False,True)
        if kit:
            scene.gear(race)
            scene.kit()
            scene.gear_close()
            scene.go('player.EquipItem FCMutantLight','player.EquipItem FCMutantWrap',
                     'player.EquipItem FCMutantBoots')
            time.sleep(1)
            inspect_kit(True)
        scene.check('player.GetEquipped PipBoyGlove',0)
        scene.check('player.GetAV RadiationRads',12)
        cold['race_stats']=scene.stats()
        cold['appearance']=[scene.expr('player.'+field) for field in ('GetRace','GetEyes','GetHair')]
        print('Race restart source',cold['race_stats'],cold['appearance'],flush=True)
        return
    scene.verify(race)
    scene.check('player.GetIsSex Female',1)
    scene.check('player.GetEquipped PipBoyGlove',0)
    scene.check('player.GetAV RadiationRads',12)
    current=[scene.expr('player.'+field) for field in ('GetRace','GetEyes','GetHair')]
    if current!=cold['appearance'] or scene.stats()!=cold['race_stats']:
        raise RuntimeError(('Changed after cold load',current,scene.stats()))
    if kit:
        inspect_kit(True)
        scene.gear(race,False)
        scene.kit(claimed=True)
        scene.gear_close(False)
        inspect_kit(True)
        scene.go('player.UnequipItem FCMutantLight 0 1')
        time.sleep(1.)
        scene.fitted(race,'Body')
        scene.check('player.GetAV DamageThreshold',2)
        scene.go('player.EquipItem FCMutantLight 0 1')
        time.sleep(1.)
        inspect_kit(True)
        print('Cold',style,'kit, fitted body, all slots, DT and duplicate prevention passed',flush=True)
    scene.view('restart')
    scene.neutral()
    scene.go('player.DamageAV Health 20')
    time.sleep(.45)
    before=scene.expr('player.GetAV Health')
    scene.go('player.ModAV RadiationRads 20')
    time.sleep(.6)
    scene.check('player.GetAV RadiationRads',12)
    gain=scene.expr('player.GetAV Health')-before
    if abs(gain-(10 if race==4 else 0))>.04:raise RuntimeError(('Cold radiation healing',gain))
    scene.change(0,False,False)
    if kit:inspect_kit(False)
    scene.check('player.GetEquipped PipBoyGlove',1)
    scene.check('player.GetAV RadiationRads',12)
    scene.check('player.GetAV Charisma',5)
    scene.check('player.GetAV DamageThreshold',0)
    print('Cold restart race, body, dose and stock restoration passed',flush=True)


def check(root,session,pid,ttr,xr,state,expr,core,take,await_play,cold=None):
    if '--races-control' in sys.argv:
        if expr(f'IsModLoaded "{ESP}"') or expr('player.GetRace')!='00000019':
            raise RuntimeError('Expected stock actor without playable races')
        print('Stock control. No playable race ESP or UI staged.',flush=True)
        if '--reload-control' in sys.argv:
            if session.resolve()!=root.resolve()/'work/private-playtest':
                raise RuntimeError('Reload only in the private simulator')
            import race_scenes
            scene=race_scenes.Scene(root,session,pid,ttr,xr,state,expr,core,take,await_play)
            if '--combined-slot' in sys.argv:
                for esp in ('FCArchery.esp','FCEasyPeasy.esp','FCSaloonNine.esp'):
                    scene.check(f'IsModLoaded "{esp}"',1)
            for turn in range(6):
                scene.dismiss()
                scene.neutral()
                scene.go('load FC_Stocked')
                await_play()
                scene.go('CloseAllMenus','player.SetWeaponOut 0')
                time.sleep(1.5)
                scene.check('player.GetRace','00000019')
                scene.check(f'IsModLoaded "{ESP}"',0)
                print('Passed stock reload',turn+1,flush=True)
        return
    if '--package-probe' in sys.argv:
        import installer_qa
        installer_qa.verify_live(pid,expr,core)
        if os.getenv('FC_QA_FLASHLIGHT')=='1' and os.getenv('FC_QA_FLASHLIGHT_DISPLAY')=='1':
            from installer_qa import NATIVE, MOD
            settings=(MOD/'NVSE/Plugins/TTWVR/TTWVR.ini').read_text()
            print('Display settings', [s for s in settings.splitlines() if s.startswith(
                ('Resolution=', 'Ray Tracing=', 'Frame Gen=', 'Upscaler='))],flush=True)
            ttr('TogglePipBoyLight 1')
            try:
                time.sleep(2)
                lamp=core()['wristLight']
                if not lamp['nativeOn'] or not lamp['lampBound'] or lamp['projectedFailures']:
                    raise RuntimeError(('Lamp startup',lamp))
                print('Display probe', [s for s in (NATIVE/'TTWVR.log').read_text(errors='replace').splitlines()
                    if '[eyeres]' in s or '[rt] Ray Tracing' in s][-6:],flush=True)
                xr('head to 0 1.15 0 23 -12 0 3000')
                take('flashlight-start')
            finally:
                ttr('TogglePipBoyLight 0')
            return
    elif expr(f'IsModLoaded "{ESP}"')!=1:
        raise RuntimeError('Missing races ESP')
    xr('input clear','head pose 0 1.14 0 0 0 0',
       'hand l grip pose -.20 .80 -.36 0 38 0','hand r grip pose .20 .80 -.36 0 38 0')
    import race_scenes
    scene=race_scenes.Scene(root,session,pid,ttr,xr,state,expr,core,take,await_play)
    if '--combined-slot' in sys.argv:scene.release('slots')
    if '--race-case' in sys.argv:
        look=int(sys.argv[sys.argv.index('--race-case')+1])
        if not 0<look<len(race_scenes.NAMES) or '--private-cases' not in sys.argv:
            raise ValueError('Select an existing custom look for one private feature test')
        scene.dismiss()
        scene.change(look)
        return scene
    if '--races-probe' not in sys.argv:
        if cold is not None:
            if '--pocket-restart' in sys.argv:return scene.fawkes('buttercup','restart',cold)
            if '--ride-restart' in sys.argv:return scene.fawkes('mutant','restart',cold)
            return restart(scene,cold)
        if '--race-suite' in sys.argv:
            suite=sys.argv[sys.argv.index('--race-suite')+1]
            looks=[]
            if '--race-looks' in sys.argv:
                looks=[int(x) for x in sys.argv[sys.argv.index('--race-looks')+1].split(',')]
            return scene.release(suite,*looks)
        return scene.matrix()
    action=session/'races-probe.json'
    ready=session/'races-ready.json'
    def send(step,ans):
        tmp=ready.with_suffix('.pending')
        tmp.write_text(json.dumps({'step':step,'results':ans}))
        # A simultaneous Windows reader may briefly deny FILE_SHARE_DELETE.
        for attempt in range(60):
            try:
                tmp.replace(ready)
                break
            except PermissionError:
                if attempt==59:raise
                time.sleep(.016)
    closing=root/'work/worlds/closed'     # picture_director.py leaves this when the session has to end.
    def until_closed(act):
        """A scene runs in this process. Unless it stops, nobody can quit the game and put the files back."""
        def checked(*args):
            if closing.exists():raise RuntimeError('The session is closing')
            return act(*args)
        return checked
    send(0,[])
    deadline=time.monotonic()+900
    while time.monotonic()<deadline:
        if not action.exists():
            time.sleep(.08)
            continue
        # An atomic rename can be visible before Windows releases its last
        # handle. Read and remove once before executing any command.
        for attempt in range(80):
            try:
                request=json.loads(action.read_text())
                action.unlink()
                break
            except PermissionError:
                if attempt==79:raise
                time.sleep(.025)
        deadline=time.monotonic()+900
        ans=[]
        try:
            for cmd in request['cmds']:
                kind,*args=cmd
                if kind=='end':
                    send(request['step'],ans)
                    return
                elif kind=='case':
                    import runpy
                    runpy.run_path(str(root/'tests/race_scenes.py'))['run'](
                        root,session,pid,until_closed(ttr),until_closed(xr),state,until_closed(expr),core,take,await_play,*args)
                elif kind=='xr':xr(*args)
                elif kind=='expr':ans.extend(expr(e) for e in args)
                elif kind=='core':ans.append(core())
                elif kind=='console':
                    for line in args:
                        if re.search(r'(?i)\b(save|load|quit|qqq|delete|saveini)\b',line):raise ValueError(line)
                        ttr(line)
                elif kind=='wait':time.sleep(min(6,max(0,args[0])))
                elif kind=='take':
                    if not re.fullmatch('[a-z0-9-]+',args[0]):raise ValueError(args)
                    take('races-'+args[0])
                else:raise ValueError(cmd)
        except Exception as exc:
            ans.append(str(exc))
            print('Rejected',repr(exc),flush=True)
        send(request['step'],ans)
    raise RuntimeError('Race probe expired')

