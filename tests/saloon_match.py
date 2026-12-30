"""Use only the isolated profile, native requests and final-eye feeds."""
import json,sys,time,shutil
from pathlib import Path
from zipfile import ZipFile
import saloon
import installer
from pete_capture import record
from easy_pete import still

ROOT=saloon.ROOT
out=ROOT/'work/easy-pete'
poolLog=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/FilthyCasualPool.log')

def label():
    return 'saloon-'+next((s[2:] for s in ('--chet','--pete','--sunny','--porch','--menu') if s in sys.argv),'watch')

def archive():
    return installer.digest(saloon.OUTPUT)

def stage(root,profile,mod):
    enabled='--human' not in sys.argv
    saloon.check(saloon.OUTPUT)
    with ZipFile(saloon.OUTPUT) as z:
        files={mod/k:v for k,v in saloon.selection(z,enabled).items()}
    for plugin in (saloon.ESP,installer.PLUGIN):
        if (mod/plugin).exists():raise ValueError('Preserving already installed '+plugin)
    for filename in ('plugins.txt','loadorder.txt'):
        p=profile/filename
        raw=p.read_bytes()
        if any(esp.encode().lower() in raw.lower() for esp in (saloon.ESP,installer.PLUGIN)):
            raise RuntimeError('Existing saloon plugin setting')
        for name in ('Filthy Casual Pool.esp','Pool Table Minigame.esp','Filthy Casual Pool Equipment.esp'):
            if filename=='plugins.txt' and name.encode().lower() not in raw.lower():raise RuntimeError('Need '+name)
        files[p]=raw.rstrip()+b'\r\n'+saloon.ESP.encode()+b'\r\n'+((installer.PLUGIN.encode()+b'\r\n') if enabled else b'')
    print('Saloon Nine',label(),enabled,archive(),flush=True)
    return files

def logtail():
    if poolLog.is_file():
        return [s for s in poolLog.read_text(errors='replace').splitlines()
                if any(k in s for k in ('Saloon','Pose:','approach rejected','Own','Unsupported','Rack request','Native cue contact','FAILED','Requested','Stroke geometry','missed'))]
    return []

def events(session):
    p=session/'guest-events.csv'
    if not p.is_file():return []
    return [row.split(',') for row in p.read_text().splitlines() if row.count(',')==6]

def run(root,session,pid,ttr,xr,state,expr,await_play):
    case=label()[7:]
    request={'watch':15,'chet':14,'pete':13,'sunny':6}.get(case,15)
    people=('SunnyRef','EasyPeteRef','GSChetRef')
    choices=dict(opponent=case,withRobot='--human' not in sys.argv,controls='manual' if '--manual' in sys.argv else 'easy',
                 visit='--play' in sys.argv,lookAway='--away' in sys.argv,viaTable='--table' in sys.argv)
    def actors():
        return [(x,expr(x+'.GetParentCell'),expr(x+'.GetCurrentAIPackage'),expr(x+'.GetCurrentStablePackage'),expr(x+'.GetSitting')) for x in people]
    try:
        for plugin in (saloon.ESP,installer.PLUGIN):
            idx=expr('GetModIndex "'+plugin+'"')
            if (0<idx<255) != (plugin==saloon.ESP or '--human' not in sys.argv):raise RuntimeError((plugin,idx))
        print('Seats ready',expr('player.AuxVarGetFlt "*_FC_SaloonSeats"'),logtail()[-4:],flush=True)
        if expr('player.AuxVarGetFlt "*_FC_SaloonSeats"')!=1:raise RuntimeError('Missing seats')
        ttr('set GameHour to 10.25')
        ttr('player.MoveTo 00107D7B 187 0 -24')
        ttr('player.SetAngle Z 270')
        time.sleep(4.1)
        xr('head pose 0 1.52 0 0 -21 0','hand l grip pose -.23 .53 -.13 0 -36 0','hand r grip pose .23 .54 -.13 0 -36 0')
        print('Saloon',expr('player.GetParentCell'),[expr('player.GetPos '+axis) for axis in 'XYZ'],actors(),flush=True)
        if expr('player.GetParentCell')!='00106185':raise RuntimeError('Not in the saloon')
        if '--floor' in sys.argv:
            for x,y in ((103.9,-239),(123,-239),(121,-204),(107,-285),(94,-292),(341,-55),(220,-333),(210,-168)):
                floor=expr(f'GetP2PRayCastRange {x} {y} 3526 {x} {y} 3436 6')
                print('Support',x,y,round(3436+floor,2),flush=True)
        if '--table' in sys.argv or case=='menu':
            xr('head pose 0 1.21 0 -13 -9 0')
            ttr('Call ({ref rTableTest} => rTableTest.Activate player) (StringToRef "00107D7B")')
            time.sleep(1.4)
            print('Table menu',expr('MenuMode'),flush=True)
            still(root,session,pid,xr,out/'table-menu.jpg')
            if not expr('MenuMode'):raise RuntimeError('Table activation did not open the menu')
            if case=='menu':
                ttr('CloseAllMenus')
                return
            from pete_scene import advance
            advance(xr,{'pete':4,'chet':5,'watch':6,'sunny':3}[case])
            still(root,session,pid,xr,out/'table-pick.jpg')
            xr('btn a press 170')
            time.sleep(.4)
        elif '--callback' in sys.argv:
            choice={'pete':4,'chet':5,'watch':6,'sunny':3}[case]
            ttr(f'Call (CompileScript "FilthyCasualPool/GuestMenu.txt") {choice}')
        else:ttr(f'PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" {request}')
        for _ in range(30):
            if events(session) or state('pool-match-state.json').get('mode'):break
            time.sleep(.2)
        else:raise RuntimeError(('No match',logtail()[-10:]))
        print('Start',events(session),flush=True)
        if '--rail' in sys.argv or '--feature' in sys.argv:
            from saloon_camera import Rail
            camera=Rail(xr,state,session)
            camera.scout(0)
        else:camera=None
        def follow():
            began=time.perf_counter()
            sent=0
            status=-1
            delivered=0
            lastSpot=0
            lastFrame=None
            while time.perf_counter()-began<limit-6:
                ev=events(session)
                if camera:
                    if '--director' in sys.argv:camera.live(time.perf_counter()-began,ev[sent:])
                    else:camera.scout(time.perf_counter()-began)
                if sent<len(ev):
                    print('Live',[(r[1],r[2],r[3],r[4]) for r in ev[sent:]],flush=True)
                    sent=len(ev)
                now=int(time.perf_counter()-began)
                if now//7>status:
                    status=now//7
                    m=state('pool-match-state.json')
                    o=state('pool-opponent.json')
                    choices[now]=dict(match=m,actor=o)
                    if case=='sunny' and now>10 and m.get('frames')==lastFrame:
                        if not expr('player.AuxVarGetFlt "*_FC_PoolActive"'):
                            choices['prematureCancel']=True
                            break
                    lastFrame=m.get('frames')
                    print('Table',now,[(k,m.get(k)) for k in ('shots','turn','lowest','moving','equipmentPause')],
                          [o.get(k) for k in ('actor','target','started','aimTime','wait')],flush=True)
                if '--diag' in sys.argv and 3<=now<6 and not choices.get('guests'):
                    choices['guests']=actors()
                    print('Invitation status',choices['guests'],flush=True)
                if '--diag' in sys.argv and now>=15 and not any(e[1]=='arrived' for e in ev):break
                if ev and ev[-1][1]=='cancel':choices['prematureCancel']=True
                if state('pool-result.json') or (ev and ev[-1][1] in ('cancel','finish')):break
                if '--play' in sys.argv:
                    active=state('pool-match-state.json')
                    if delivered and active.get('shots',0)>delivered:
                        choices['opponentReply']=active['shots']
                        break
                    if active and not any(active.get(k) for k in ('equipmentPause','turn','moving','shotPending','finished')):
                        if delivered:
                            choices['playerRetained']=True
                            break
                        if active.get('inhand'):
                            if now>lastSpot+1:
                                xr('btn a press 180')
                                lastSpot=now
                        elif now>2 and time.perf_counter()-began<limit-60:
                            from saloon_player import visit
                            delivered=visit(session,active,state,xr,ttr)
                            choices['playerContact']=delivered
                time.sleep(.19)
            time.sleep(3.5 if state('pool-result.json') else .8)
            return events(session)
        limit=420 if '--feature' in sys.argv else 190 if '--play' in sys.argv else 60
        # The courier's first-person rig has no head. Hide only the local
        # avatar's third-person root from this independent camera. Restore
        # the exact prior cull bit before returning to the player's eyes.
        original=None
        try:
            if camera and case=='watch':
                query='player.GetNifBlockFlag "" 0 1'
                original=expr(query)
                if original not in (0,1):raise RuntimeError(('No player cull state',original))
                if not original:ttr('player.SetNifBlockFlag "" 0 1 1')
                choices['spectatorCull']=expr(query)
                if choices['spectatorCull']!=1:raise RuntimeError('Spectator still sees avatar body')
            record(root,session,pid,xr,follow,limit)
        finally:
            try:
                if original==0:
                    ttr('player.SetNifBlockFlag "" 0 0 1')
                    choices['restoredBody']=expr(query)==original
                    if not choices['restoredBody']:raise RuntimeError('Player cull bit not restored')
            finally:
                if camera:
                    xr('spectator off')
                    choices['camera']=camera.actions
        if '--board' in sys.argv:
            from saloon_camera import Rail
            board=Rail(xr,state,session)
            try:
                board.shot((98,-169,3558),(22,-169,3551),label='chalk')
                time.sleep(.45)
                still(root,session,pid,xr,out/'names.jpg')
            finally:xr('spectator off')
        print('Final',state('pool-result.json'),actors(),flush=True)
        if expr('player.AuxVarGetFlt "*_FC_PoolActive"')==1:
            xr('btn b press 185')
            time.sleep(1.2)
        active=expr('player.AuxVarGetFlt "*_FC_PoolActive"')
        choices['released']=actors()
        print('Released',active,choices['released'],flush=True)
        if active or any(r[3][-6:] in ('000800','000801','000802') for r in choices['released'] if isinstance(r[3],str)):
            raise RuntimeError('Match still owns an actor after leaving')
        if choices.get('prematureCancel'):raise RuntimeError('Match ended before manual release')
        if '--play' in sys.argv and (not choices.get('playerContact') or not (
            choices.get('opponentReply') or choices.get('playerRetained') or state('pool-result.json'))):
            raise RuntimeError('Unverified player turn or missing response')
        if case!='sunny' and not any(row[1]=='hit' for row in events(session)):raise RuntimeError('Missing native guest contact')
        if case=='sunny' and not state('pool-match-state.json').get('shots'):raise RuntimeError('No Sunny rack')
        if '--feature' in sys.argv:
            result=state('pool-result.json')
            strikes=[row for row in events(session) if row[1]=='hit']
            if not result.get('finished') or result.get('shots')!=len(strikes) or {r[2] for r in strikes}!={'0','2'}:
                raise RuntimeError('No complete Pete vs Sunny result')
    finally:
        out.mkdir(exist_ok=True,parents=True)
        for name in ('guest-events.csv','guest-pose.csv','pete-speech.csv','pool-result.json','pete-bind.txt','pool-match-state.json','pool-opponent.json','pool-tracking.json','pool-equipment.json','pool-contact.csv','pool-chalkboard.json'):
            if (session/name).is_file():shutil.copyfile(session/name,out/name)
            else:(out/name).unlink(missing_ok=True)
        (out/'survey-log.txt').write_text('\n'.join(logtail()[-240:]))
        (out/'survey.json').write_text(json.dumps(choices))
        print('Pool',logtail()[-4:],flush=True)
