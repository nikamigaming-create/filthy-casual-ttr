"""Run the shipped checkbox on the isolated MO2 fixture with native input only."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'easy-pete'))
import installer

def stage(root, profile, mod):
    from pete_archive import packaged
    use_package='--pete-packaged' in sys.argv
    if '--saloon' in sys.argv:
        if use_package:raise ValueError('Standalone Easy Peasy and Saloon Nine use separate archives')
        import saloon_match
        return saloon_match.stage(root,profile,mod)
    modes={'--pete-film','--pete-reload','--pete-stock'} & set(sys.argv)
    if len(modes)!=1:
        raise ValueError('Choose exactly one film, stock, or reload check')
    enabled='--pete-stock' not in modes
    if any((mod/file).exists() for file in installer.FILES):
        raise RuntimeError('Existing Easy Pete slot')
    with (packaged(installer) if use_package else ZipFile(installer.OUTPUT)) as archive:
        selected=installer.selection(archive,enabled)
        if enabled and not use_package and selected!=installer.assets():
            raise ValueError('Repackage the current robot before testing')
        files={mod/key:value for key,value in selected.items()}
        for name in ('GameCore/'+installer.CORE,
                     'GameInput/NVSE/Plugins/SeatedControls/SeatedInput.dll',
                     'FieldRuntime/NVSE/Plugins/FilthyFieldComfort.dll',
                     'WorldPanels/NVSE/Plugins/FilthyField/WorldPanels.ini'):
            files[mod/name.split('/',1)[1]]=archive.read(name)
        if not use_package and files[mod/installer.CORE]!=(root/'build/easy-pete-core/SeatedControls.dll').read_bytes():
            raise ValueError('Repackage the matching core')
    for filename in ('plugins.txt','loadorder.txt'):
        path=profile/filename
        data=path.read_bytes()
        esp=installer.PLUGIN.encode()
        if esp.lower() in data.lower():
            raise ValueError('Preserving existing plugin setting')
        if enabled:
            files[path]=data.rstrip()+b'\r\n'+esp+b'\r\n'
    print('Private checkbox',enabled,installer.digest(installer.OUTPUT),flush=True)
    return files

def receipt(root,pid,complete,exit_code,forced,timeout):
    """One small result per isolated run. Only call after both restoration checks."""
    from datetime import datetime,timezone
    if '--saloon' in sys.argv:
        import saloon_match
        mode=saloon_match.label()
        archive=saloon_match.archive()
    else:
        mode=next(k[7:] for k in ('--pete-film','--pete-reload','--pete-stock') if k in sys.argv)
        archive=installer.digest(installer.OUTPUT)
    result=dict(mode=mode,archive=archive,pid=pid,
                reloadAfterGoodbye='--pete-return' in sys.argv,menuExit='--pause-quit' in sys.argv,
                utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                completed=complete,savePairUnchanged=True,profileRestored=True,
                cleanExit=not forced and exit_code==0,exitCode=f'0x{exit_code:08X}',
                forced=forced,launcherTimeout=timeout)
    dest=root/'work/easy-pete'
    dest.mkdir(exist_ok=True,parents=True)
    (dest/f'check-{mode}.json').write_text(json.dumps(result,indent=2)+'\n')

def still(root,session,pid,xr,out):
    xr('video on')
    try:
        clip=session/'survey.mp4'
        subprocess.run([sys.executable,'-B',str(root/'tests/record-eyes.py'),'--pid',str(pid),
                        '--out',str(clip),'--eye','stereo','--fps','10','--seconds','1'],
                       check=True,timeout=24,stdout=subprocess.DEVNULL)
        meta=json.loads(clip.with_suffix('.json').read_bytes())
        if (meta['pid']!=pid or meta['transportVersion']!=2 or meta['eye']!='stereo' or
                not meta['frames'] or any(f['projectionViews']!=2 for f in meta['frames'])):
            raise RuntimeError('Incomplete VR feed')
        subprocess.run(['ffmpeg','-loglevel','error','-y','-ss','0.5','-i',str(clip),
                        '-frames:v','1','-q:v','2',str(out)],check=True,timeout=10)
    finally:
        xr('video off')

def run(root,session,pid,ttr,xr,state,expr,await_play):
    out=root/'work/easy-pete'
    out.mkdir(parents=True,exist_ok=True)
    if '--saloon' in sys.argv and '--porch' not in sys.argv:
        import saloon_match
        return saloon_match.run(root,session,pid,ttr,xr,state,expr,await_play)
    stock='--pete-stock' in sys.argv
    film='--pete-film' in sys.argv or ('--saloon' in sys.argv and '--porch' in sys.argv)
    host=session/'pete-host.txt'
    index=expr('GetModIndex "FCEasyPeasy.esp"')
    print('Pete index',index,'plugin',host.read_text() if host.exists() else 'absent',flush=True)
    if stock:
        if index not in (255,-1) or host.exists():raise RuntimeError('Stock expected')
    elif not 0<index<255 or host.read_text().split()!=[str(pid),'1']:
        raise RuntimeError('Wrong host, plugin or actor module')
    try:
        if film:
            from pete_scene import scene
            scene(root,session,pid,ttr,xr,state,expr)
        def porch():
            ttr('set GameHour to 9.28')
            ttr('player.MoveTo 0010634A 83 -3 0')
            time.sleep(4)
            xr('head pose 0 1.13 0 -178 -16 0','hand r grip pose -.23 .62 .17 -177 -22 0',
               'hand l grip pose .22 .61 .2 -177 -24 0')
            ttr('EasyPeteRef.EvaluatePackage')
            for _ in range(30):
                if expr('EasyPeteRef.GetSitting')==3:break
                time.sleep(.55)
            else:raise RuntimeError('No seated Pete')
            if expr('EasyPeteRef.GetCurrentPackage')!='0010655E':raise RuntimeError('Wrong chair')
            time.sleep(.8)
        if not film:porch()
        if not stock and not film:
            before=(session/'pete-speech.csv').stat().st_size
            xr('head pose 0 1.13 0 0 0 0')
            time.sleep(.3)
            ttr('load FC_Stocked')
            await_play()
            ttr('CloseAllMenus')
            ttr('player.SetWeaponOut 0')
            porch()
            if (session/'pete-speech.csv').stat().st_size<=before:
                raise RuntimeError('Actor did not resume')
            print('Bound before and after reload', (session/'pete-bind.txt').read_text(),flush=True)
        if not film:talk(root,session,pid,xr,state,expr,out,stock)
    finally:
        if film:
            for name in ('pete-speech.csv','pete-bind.txt','pete-nodes.txt'):
                if (session/name).is_file():shutil.copyfile(session/name,out/name)
    mode=expr('GetActiveMenuMode')
    if mode==1009:
        from pete_scene import advance
        advance(xr,6 if film else 3 if stock else 4)
        xr('btn a press 150')
        time.sleep(2)
        for _ in range(30):
            mode=expr('GetActiveMenuMode')
            if mode!=1009:break
            time.sleep(.35)
        print('After Goodbye',mode,flush=True)
    if mode!=0:
        still(root,session,pid,xr,out/'leave.jpg')
        raise RuntimeError(('Still in menu after Goodbye',mode))
    xr('head pose 0 1.13 0 0 0 0')
    time.sleep(1)
    if '--pete-return' in sys.argv:
        print('Reload after dialogue',flush=True)
        ttr('load FC_Stocked')
        await_play()
        print('Post-dialogue reload reached gameplay',flush=True)
    else:
        ttr('player.MoveTo 00107D7B 135 0 -24')
        time.sleep(3.5)
        print('Returned from porch',expr('GetActiveMenuMode'),flush=True)

def talk(root,session,pid,xr,state,expr,out,stock):
    print('View at porch',expr('player.GetAngle Z'),flush=True)
    for yaw,pitch in [(-178,-21),(-175,-26),(-181,-17),(1,-21),(-178,-10),(-178,-32)]:
        xr(f'head pose 0 1.13 0 {yaw} {pitch} 0')
        time.sleep(.28)
        if expr('GetCrosshairRef')=='00104C80':break
    else:
        still(root,session,pid,xr,out/'target-check.jpg')
        raise RuntimeError('No target at porch')
    xr('btn a press 148')
    time.sleep(1)
    if expr('GetMenuTargetRef 1009')!='00104C80':raise RuntimeError('Wrong dialogue target')
    time.sleep(2.45)
    from pete_scene import read_panel
    turn,_=read_panel(session,pid,state)
    xr(f'head to 0 1.13 0 {yaw+(38 if turn<0 else -29)} -14 0 640')
    time.sleep(.8)
    still(root,session,pid,xr,out/('stock.jpg' if stock else 'reloaded.jpg'))
