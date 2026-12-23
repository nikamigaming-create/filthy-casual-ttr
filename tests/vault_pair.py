"""Drive TTWVR's own multiplayer commands in the isolated two-game fixture."""
import json
import os
from pathlib import Path
import re
import time
import secrets

def run(pair,session,log):
    base=Path(os.environ['FC_VAULT_DIR'])
    inbox=base/'NVVR-cmd.txt'
    logs=[base/name for name in ('TTWVR.log','TTWVR-prev.log')]
    mode=os.environ['FC_VAULT_MODE']
    secret=secrets.token_hex(6)
    state=base/'TTWVR.state'
    saved=state.read_bytes() if state.exists() else b''
    if b'[multiplayer]' in saved.lower():raise RuntimeError('Preserving existing multiplayer preferences')
    def identity(name):
        section=f'\r\n[Multiplayer]\r\n1=name={name}\r\n2=password={secret}\r\n3=address=127.0.0.1:48600\r\n'
        state.write_bytes(saved+section.encode('ascii'))
    def read(path):
        try:return path.read_bytes()
        except FileNotFoundError:return b''
    from vault_trace import Trace
    traces={}
    def command(seat,cmd):
        # The two games share TTWVR's native command file. Hold only the
        # other simulator's frame clock while publishing a command.
        other=pair[1-seat]
        hold=bool(other.handle)
        tmp=base/'NVVR-cmd.fc-pair-pending'
        payload=('mp '+cmd).encode('ascii')
        if hold:other.send('idle on 900','command.txt')
        try:
            time.sleep(.085)
            traces[seat].recent()
            previous=[read(path) for path in logs]
            with tmp.open('xb') as f:f.write(payload)
            try:tmp.rename(inbox)
            finally:tmp.unlink(missing_ok=True)
            for _ in range(180):
                if not inbox.exists():break
                time.sleep(.04)
            else:
                if read(inbox)==payload:inbox.unlink()
                raise RuntimeError('native command timeout')
            time.sleep(2 if cmd.startswith('host ') else .15)
            messages=[m for m in traces[seat].recent()
                      if m.startswith(('[mp] ','[match] ')) and '[hang]' not in m.lower() and 'hang-log' not in m.lower()]
            if cmd!='status':
                for path,old in zip(logs,previous):
                    current=read(path)
                    for raw in current.splitlines():
                        if (b'[mp]' in raw or b'[match]' in raw) and raw not in old:
                            text=raw.decode('ascii','replace')
                            if '[hang]' not in text.lower() and 'hang-log' not in text.lower() and not text.startswith('  '):
                                messages.append(text)
            log('seat',seat+1,cmd.split()[0],'trace',len(messages))
            for msg in messages[-20:]:
                if any(s in msg for s in ('test mode:', 'microphone muted','remote player(s)','bones bound','multiplayer panel','[match] status','could not host','panel picture','panel buttons','password set','no password','wrong password')):
                    log(re.sub(r"command '[^']+'","command",msg.replace(secret,'***'))[:230])
            return messages
        finally:
            if hold:
                other.send('idle off','command.txt')
                time.sleep(.2)
    identity('FCOne')
    pair[0].start()
    traces[0]=Trace(pair[0])
    if not any("command 'status'" in x for x in command(0,'status')):
        raise RuntimeError('No native diagnostics')
    if mode=='probe':return
    outside=os.environ.get('FC_QA_START_OUTSIDE')=='1'
    def exterior(client):
        if mode in ('truck','crew','horse','plane'):
            log('Loading exterior',('before' if outside else 'after'),'connection',client.pid)
            client.send('tdetect\ntgm',ack_timeout=32)
            client.send('cow WastelandNV -13 -5' if mode=='plane' else 'cow WastelandNV -14 -20',ack_timeout=32)
    def confirm_exterior(client):
        from native_truck import expr
        for _ in range(30):
            if expr(client,'GetActiveMenuMode')==0 and expr(client,'player.IsInInterior')==0:return
            time.sleep(.25)
        raise RuntimeError(('Exterior not ready',client.seat))
    if outside:
        exterior(pair[0])
        time.sleep(10)
        confirm_exterior(pair[0])
    host={'coop':'host this','truck':'host this','crew':'host this','horse':'host this','plane':'host this','pool':'host this','tdm':'host this match','ffa':'host this ffa'}[mode]
    if mode in ('tdm','ffa'):command(0,'match bots off')
    messages=command(0,host)
    if not any("hosting 'FCOne' on UDP port 48600 (password set" in line for line in messages):
        command(0,'stop')
        raise RuntimeError('Host password or port not confirmed')
    match={}
    if mode in ('tdm','ffa'):
        time.sleep(6)
        messages+=traces[0].recent()
        messages+=read(logs[0]).decode('ascii','replace').splitlines()
        rows=[line[line.index('[match] hosting'):] for line in messages if '[match] hosting' in line]
        if not rows:log('mode details',[line[:135] for line in messages if '[match]' in line][-8:])
        log('match setup',rows)
        if not rows or '(bots off)' not in rows[-1].lower() or {'tdm':'team deathmatch','ffa':'free for all'}[mode] not in rows[-1].lower().replace('-',' '):
            command(0,'stop')
            raise RuntimeError('Unconfirmed match type')
        match['host']=rows[-1]
        command(0,'match bots off')
    command(0,'voice off')
    if match:
        # Both clients share one isolated MO2 profile. The game uses the
        # same fixed return slot on each client. Keep the host's own bytes
        # in memory until the guest has completed its native return.
        folder=Path('D:/TTWVR/Filthy Flashlight/profiles/FC Private Playtest/saves')
        slots=[folder/('TTWVR_MatchReturn'+ext) for ext in ('.fos','.nvse')]
        host_save={p:p.read_bytes() for p in slots}
        if not all(host_save.values()):raise RuntimeError('Incomplete host return save')
        log('Host return slot',list(map(len,host_save.values())))
    identity('FCTwo')
    pair[1].start()
    traces[1]=Trace(pair[1])
    if pair[0].pid==pair[1].pid:raise RuntimeError('duplicate client')
    if traces[0].loaded!=traces[1].loaded:raise RuntimeError('Plugin builds differ')
    log('Matched both game plugin sets',sorted(traces[0].loaded))
    if outside:
        exterior(pair[1])
        time.sleep(10)
        confirm_exterior(pair[1])
    command(1,'join 127.0.0.1:48600 '+secret)

    time.sleep(4)
    # Joining can load a save. Wait on the guest's own mailbox while both
    # games can advance. Sending another shared command too early holds
    # the host's frame clock while the guest is waiting on the host.
    pair[1].send('sc_state',ack_timeout=32)
    command(1,'voice off')
    time.sleep(6)
    def sample(i):
        for attempt in range(4):
            status=command(i,'status')
            idx=next((k for k in range(len(status)-1,-1,-1) if "command 'status'" in status[k]),None)
            if idx is not None:
                status=status[idx:]
                break
            time.sleep(.6)
        else:raise RuntimeError('Missing native status from seat '+str(i+1))
        players=[]
        for line in status:
            m=re.search(r"player (\d+) '(FCOne|FCTwo|Courier)': info (\d+), (\d+) poses, body ([0-9A-F]{8}) \(state (\d+), (\d+) bones bound\), place ([0-9A-F]{8})",line)
            if m:
                player,name,info,poses,actor,stateNo,bones,place=m.groups()
                players.append(dict(player=int(player),name=name,info=int(info),poses=int(poses),actor=actor,state=int(stateNo),bones=int(bones),place=place))
        if not players:raise RuntimeError('No peer yet')
        if len(players)!=1 or players[0]['player']!=2-i:
            log('seat',i+1,'unexpected players',players)
            raise RuntimeError('Unexpected peer')
        p=players[0]
        if p['state']!=2 or p['info']!=1 or not int(p['actor'],16) or p['bones']!=87 or not p['poses']:
            log('seat',i+1,'incomplete skeleton',p)
            raise RuntimeError('No remote skeleton')
        return p
    def ready(i):
        for retry in range(12):
            try:return sample(i)
            except RuntimeError as e:
                if retry==11 or str(e) not in ('No remote skeleton','No peer yet'):raise
                time.sleep(2)
    if mode in ('truck','crew','horse','plane'):
        # A joined client can report poses while its actor still has zero
        # bound bones. Wait for both bodies before moving either client.
        joined=[ready(i) for i in (0,1)]
        if joined[0]['place']!=joined[1]['place']:
            raise RuntimeError('Clients did not join the same location')
        log('Both bodies ready before positioning',[row['bones'] for row in joined])
        if not outside:
            for c in pair:exterior(c)
            time.sleep(12)
        for c in pair:confirm_exterior(c)
    else:
        for i in (0,1):command(i,'status')
    if mode=='pool':
        for client,(x,y,heading) in zip(pair,[(120,25,260),(128,85,348)]):
            client.send(f'player.MoveTo 00107D7B {x} {y} -24\nplayer.SetAngle Z {heading}')
        pair[1].send('head pose 0 1.45 0 27 -20 0','command.txt')
    elif mode=='plane':
        for c,x,y,az in zip(pair,(-51972,-51600),(-19322,-18400),(16,210)):
            c.send(f'player.SetPosEx {x} {y} 6210\nplayer.SetAngle Z {az}')
            c.send('input clear\nhead pose 0 1.12 0 0 -9 0','command.txt')
    elif mode in ('truck','crew','horse'):
        for c,x,y,az in zip(pair,(-53775,-53510),(-78192,-77680),(0,245)):
            c.send(f'player.SetPosEx {x} {y} 5316\nplayer.SetAngle Z {az}')
            c.send('input clear\nhead pose 0 1.45 0 0 -8 0','command.txt')
    elif mode=='coop':
        for i,client in enumerate(pair):
            client.send(f'player.MoveTo 00107D7B 140 {25 if not i else -92} -24')
        time.sleep(4)
        for i,client in enumerate(pair):
            sign=1 if i==0 else -1
            client.send(f'head pose 0 1.55 0 {sign*90} -6 0\nhand r grip pose {-sign*.26} 1 {-sign*.28} {sign*90} 42 0\nhand l grip pose {-sign*.26} 1 {sign*.28} {sign*90} 42 0','command.txt')
    else:
        command(0,'match bots off')
        command(0,'match start')
    time.sleep(14 if match else 5)
    if match:
        match['status']=[]
        for i in (0,1):
            lines=command(i,'match status')
            row=next((line for line in lines if '[match] status:' in line),None)
            if not row or ' 2 in it,' not in row:raise RuntimeError('Expected a two-player match')
            match['status'].append(row)
    before=[ready(i) for i in (0,1)]
    pool=truck=horse=plane=None
    if mode=='pool':
        from native_pool import play
        try:pool=play(pair,session,log,traces[0])
        finally:
            for seat,trace in traces.items():
                log('table globals',seat+1,[line for line in trace.recent()
                    if re.search(r'quests: global [0-9A-F]{2}00080[3-7] ',line)][-12:])
    elif mode=='plane':
        from native_plane import fly
        plane=fly(pair,session,log,capture)
    elif mode=='horse':
        from native_ride import ride
        horse=ride(pair,session,log,capture)
    elif mode in ('truck','crew'):
        from native_truck import drive
        truck=drive(pair,session,log,capture)
    elif os.environ.get('FC_PAIR_FILM')=='1':capture(pair,session)
    else:time.sleep(4)
    after=[sample(i) for i in (0,1)]
    for a,b in zip(before,after):
        if a['place']!=b['place'] or a['actor']!=b['actor'] or a['poses']>=b['poses']:raise RuntimeError('Stale remote pose')
    def wait_for_return(client):
        # A match restores a save asynchronously. Never quit during that load.
        time.sleep(8)
        for _ in range(12):
            client.send('sc_state')
            time.sleep(.45)
            state=client.read('addon-state.json')
            if state.get('pid')==client.pid and state.get('menu')==0:return
        raise RuntimeError('Match return did not resume gameplay')
    command(1,'leave')
    if match:
        wait_for_return(pair[1])
        if slots[0].read_bytes()==host_save[slots[0]]:
            raise RuntimeError('Guest did not write a distinct return save')
        for path,data in host_save.items():
            path.write_bytes(data)
            if path.read_bytes()!=data:raise RuntimeError('Host return slot restore failed')
        log('Guest returned, restored host return slot')
    command(0,'stop')
    if match:wait_for_return(pair[0])
    # Allow the game to finish disconnecting before either client exits.
    time.sleep(3)
    for i in (0,1):
        for attempt in range(4):
            lines=command(i,'status')
            if any('no session' in row and '0 remote player(s)' in row for row in lines):break
            if any('hosting -' in row or 'a guest -' in row for row in lines):
                command(i,'stop' if any('hosting -' in row for row in lines) else 'leave')
            time.sleep(.6)
        else:
            raise RuntimeError('No disconnect confirmation from seat '+str(i+1))
        pair[i].send('sc_state')
    from verify_vault import check_samples
    result=dict(mode=mode,pids=[c.pid for c in pair],before=before,after=after,pool=pool,match=match,truck=truck,horse=horse,plane=plane,startedOutside=outside,
                disconnected=True,plugins=[traces[i].loaded for i in (0,1)])
    check_samples(result)
    (session/'vault.json').write_text(json.dumps(result,indent=2))


def capture(pair,session,action=None):
    if os.environ.get('FC_PAIR_FILM')!='1':
        if action is not None:action()
        return
    def wait(name,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            if (session/'capture-error').exists():raise RuntimeError('Capture error')
            if (session/name).exists():return
            time.sleep(.1)
        raise RuntimeError('Missing '+name)
    for client in pair:client.send('video on','command.txt')
    req=session/'record-pair.tmp'
    req.write_text(json.dumps([client.pid for client in pair]))
    req.replace(session/'record-pair')
    wait('rolling',18)
    try:
        time.sleep(1)
        if action:action()
        for client in (() if action else pair):
            for x,y,roll in [(.31,1.67,-15),(.48,1.72,15),(.23,1.64,-20),(.42,1.65,14),(.28,1.00,0)]:
                sign=(1 if client.seat==1 else -1) if os.environ['FC_VAULT_MODE']=='coop' else 0
                forward=.39 if y>1.1 else .26
                px,pz=(-sign*forward,-sign*x) if sign else (x,-forward)
                client.send(f'hand r to grip {px} {y} {pz} {90*sign} {42 if y<1.1 else -32} {roll} 470','command.txt')
                time.sleep(.52)
            time.sleep(.6)
        time.sleep(1)
    finally:
        (session/'end-pair').touch()
    wait('recorded',32)
