"""Disposable 1.3 fixture. Gameplay input is native console and XR runtime only."""
from pathlib import Path
import sys,os,time,json,re,hashlib
ESP='FCArchery.esp'
def stage(root,profile,mod,cold=None):
    if profile.name!='FC Private Playtest' or mod.name!=profile.name or '--qa-only' not in sys.argv:
        raise ValueError('Private archery QA only')
    for ext in ('fos','nvse'):
        if not (profile/'saves'/('FC_Stocked.'+ext)).is_file():raise RuntimeError('Missing stock fixture')
    folder=root/'build/archery/Data'
    files={mod/p.relative_to(folder):p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    if mod/ESP not in files:raise RuntimeError('Build archery content')
    for name in ('plugins.txt','loadorder.txt'):
        path=profile/name
        if ESP in path.read_text(encoding='utf-8-sig'):raise RuntimeError('Already staged')
        raw=path.read_bytes()
        if cold or '--archery-slot' in sys.argv:
            # Load the same optional ESPs and in the same order as the
            # headset slot. Only the disposable profile hosts the fixture.
            import headset_candidate as base
            raw=(base.profile/name).read_bytes()
            if ESP.encode() in raw:raise RuntimeError('Already in headset slot')
            listing=profile/'modlist.txt'
            label=b'+'+mod.name.encode()
            original=listing.read_bytes()
            if original.count(label)!=1 or base.name.encode() in original:raise RuntimeError('Unexpected QA priority')
            files[listing]=original.replace(label,label+b'\r\n+'+base.name.encode())
        files[path]=raw.rstrip()+b'\r\n'+ESP.encode()+b'\r\n'
    test=not cold['reload'] if cold else os.environ.get('FC_ARCHERY_KIT','1')=='1'
    mirror=os.environ.get('FC_ARCHERY_MIRROR','0')=='1'
    files[mod/'NVSE/Plugins/FilthyField/Archery.ini']=f'[Archery]\r\nTestKit={int(test)}\r\nLeftHanded={int(mirror)}\r\n'.encode()
    return files

def check(root,session,pid,ttr,xr,state,expr,core,take,await_play,cold=None,*,cases=()):
    doc=lambda:state('archery.json')
    def own(form):
        fid=expr(f'GetFormFromMod "{ESP}" "{int(form):06X}"')
        if not isinstance(fid,str) or int(fid,16)==0:raise RuntimeError(f'Missing {form:X}')
        return fid
    def equip(index):
        item=own(0x800+int(index))
        ttr('player.SetWeaponOut 0')
        time.sleep(.45)
        ttr('player.EquipItem '+item+' 0 1')
        time.sleep(.45)
        ttr('player.SetWeaponOut 1')
        time.sleep(1.48)
    def visit():
        xr('input clear','head pose 0 1.14 0 0 -4 0',
           'hand l grip pose -.19 .95 -.56 0 0 0','hand r grip pose .27 .84 -.26 0 0 0')
        ttr('player.MoveTo '+own(0x840))
        time.sleep(3.2)
        ttr('player.SetAngle Z 0')
        ttr('set gamehour to 15')
        time.sleep(1.8)
    def echo(*args):
        print(*args,flush=True)
    try:
        if cold:
            return starter(root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit,cold)
        visit()
        echo('range',doc())
        if not doc().get('live'):raise RuntimeError('Archery module not running')
        if doc().get('kit'):equip(0)
        echo('start',doc())
        if '--archery-probe' not in sys.argv:
            from archery_cases import run
            run(root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit,*cases)
            return
        # Interactive pose work. No console path to the archery state machine.
        action=session/'range-probe.json'
        ready=session/'range-ready.json'
        def send(data):
            tmp=ready.with_suffix('.pending')
            tmp.write_text(json.dumps(data))
            tmp.replace(ready)
        send({'step':0,'state':doc()})
        deadline=time.monotonic()+600
        while time.monotonic()<deadline:
            if not action.exists():
                time.sleep(.09)
                continue
            request=json.loads(action.read_text())
            action.unlink()
            ans=[]
            try:
                for cmd in request['cmds']:
                    kind,*args=cmd
                    if kind=='end':return
                    elif kind=='visit':visit()
                    elif kind=='equip':equip(*args)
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
                        take('archery-'+args[0])
                    elif kind=='read':ans.append(doc())
                    elif kind=='cases':
                        import runpy
                        runpy.run_path(str(root/'tests/archery_cases.py'))['run'](root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit,*args)
                    else:raise ValueError(cmd)
            except Exception as exc:
                ans.append(str(exc))
                echo('Rejected',repr(exc))
            time.sleep(.28)
            send({'step':request['step'],'results':ans,'state':doc()})
    finally:
        log=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/SeatedControls.log')
        if log.is_file():echo('\n'.join(line for line in log.read_text(errors='replace').splitlines() if 'archery' in line.lower())[-3700:])

def launch(run,root,profile,mod,marker,session):
    import headset_candidate as base
    if profile.name!='FC Private Playtest' or mod.name!=profile.name or session.exists():
        raise RuntimeError('Requires idle private QA profile')
    if not all((folder/marker).is_file() for folder in (mod,profile)) or 'LocalSaves=true' not in (profile/'settings.ini').read_text():
        raise RuntimeError('Requires marked profile with local saves')
    if '--archery-probe' in sys.argv or os.getenv('FC_ARCHERY_MIRROR','0')!='0':
        raise RuntimeError('Do not combine a starter with interactive probes or swapped hands')
    base.preflight()
    base.check()
    save=profile/'saves'
    name='FC_Archery'
    files=[save/(name+'.'+ext) for ext in ('fos','nvse')]
    if any(save.glob(name+'.*')):raise RuntimeError('Preserving existing private slot '+name)
    hashes={p:base.digest(p) for p in [profile/f for f in ('plugins.txt','loadorder.txt','modlist.txt')]+[
        save/('FC_Stocked.'+e) for e in ('fos','nvse')]}
    out=root/'work/archery/starter'
    out.mkdir(exist_ok=True,parents=True)
    cold=dict(name=name,reload=False,files=files)
    try:
        run(cold)
        if not cold['reload']:raise RuntimeError('No test pair')
        before=[base.digest(f) for f in files]
        run(cold)
        if not cold.get('confirmed') or [base.digest(f) for f in files]!=before:raise RuntimeError('Invalid cold reload')
        if any(base.digest(p)!=v for p,v in hashes.items()):raise RuntimeError('Unexpected selection or save change')
        for f in files:(out/f.name).write_bytes(f.read_bytes())
        result=dict(host=base.ttr_host.EXPECTED,pair=before,plugins=[
            base.digest(base.profile/file) for file in ('plugins.txt','loadorder.txt')],
            esp=base.digest(root/'build/archery/Data'/ESP),processes=[cold['pid'],cold['confirmed']],
            gameplay=True,uncleanExits=cold.get('failed_exits',[]))
        (out/'starter.json').write_text(json.dumps(result,indent=2))
        print('Archery cold pair verified',result,flush=True)
    finally:
        for f in files:f.unlink(missing_ok=True)
        if any(base.digest(p)!=v for p,v in hashes.items()):raise RuntimeError('Check QA profile or stocked pair')
    if cold.get('failed_exits'):raise RuntimeError('Gameplay passed, unclean exit after testing')

def starter(root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit,cold):
    from archery_cases import Session,check
    import headset_candidate as base
    game=Session(root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit)
    if not cold['reload']:
        visit()
        cold['pid']=pid
    else:
        check(pid!=cold['pid'],'Separate game process',pid)
    d=game.wait(lambda v:v['live'] and v['line'] and v['stocked']>=44 and v['panel'] and v['targets']==15,'Ready at Coyote Run',12)
    check(d['registered'] and bool(d['kit'])!=cold['reload'],'Field supported / kit setting',d['kit'])
    check(d['item']==-1 and d['round']==0 and d['best']==0,'Neutral start',d['player'])
    check(game.health()>0 and not game.value('GetDead'),'Healthy starter',game.health())
    for entry in base.extras+[ESP]:check(expr('IsModLoaded "'+entry+'"')==1,'Active plugin',entry)
    for key in range(5):check(game.count(0x800+key)==1,'One weapon',key)
    for key in range(8):check(game.count(0x810+key)==(24 if key<2 else 5),'Starter ammo',key)
    if not cold['reload']:
        ttr('save '+cold['name'])
        time.sleep(2.2)
        for _ in range(60):
            if all(p.is_file() and p.stat().st_size>40 for p in cold['files']):break
            time.sleep(.25)
        else:raise RuntimeError('Missing local co-save')
        cold['reload']=True
        print('Archery saved with no equipped bow, no shots, no score',flush=True)
        return
    take('archery-starter')
    game.boundary()
    game.hipCheck()
    game.lineControl()
    game.field()
    game.interruption()
    game.stock()
    cold['confirmed']=pid
