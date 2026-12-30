'''Native TTWVR multiplayer checks using only the active package in the private QA VFS.
No extra transport, direct world-state copies or 1.2 diagnostic offsets.
'''
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work/release-audit'
GAME=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas')
SESSION=ROOT/'work/private-playtest'
MOD=ROOT/'work/package-qa/mods/FC Private Playtest'
ISOLATED = ROOT/'work/package-qa/native/FalloutNV'
MODES=('probe','coop','pool','truck','horse','plane','crew','modules','motorcycle')
REVISION='08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'


def require(ok,reason):
    if not ok:raise RuntimeError(reason)


def verify_shared_rack(record):
    """Use the same two-client proof for dedicated and optional pool runs."""
    from installer_loadout import check_linked_game
    record["sharedRack"]=False
    check_linked_game(record["observations"],[client["pid"] for client in record["clients"]])
    record["sharedRack"]=True


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


@contextmanager
def images(mode):
    # Use the existing isolated two-seat fixture. Keep both originals intact.
    cfg=runpy.run_path(str(ROOT/'tests/run-pair.py'))
    original,second=cfg['original'],cfg['other']
    require(not second.exists() and original.resolve()==original and second.resolve()==second,'Existing seat image')
    require(sha(original)==cfg['stock'] and sha(GAME/'nvse_loader.exe')=='da4204a0e940693a553ce0636a0ac7eb91eb1db149289684676093e01cc9a5eb','Unknown client or loader')
    if mode=='probe':
        yield
        return
    data=cfg['second_image'](original.read_bytes())
    expected=hashlib.sha256(data).hexdigest()
    try:
        with second.open('xb') as dst:dst.write(data)
        require(sha(second)==expected,'Second QA image changed')
        os.environ['FC_QA_PAIR_IMAGE']=expected
        yield
    finally:
        if second.is_file() and second.resolve()==second and sha(second)==expected:
            second.unlink()
        require(sha(original)==cfg['stock'],'Game changed')


# No shared-log status, player or peer assertions. These come only from the
# requesting process. Accept a supplemental host event only on new, complete
# lines appended to the same native log after this particular command.
class HostReceipt:
    prefix="[mp] hosting 'FCOne' on UDP port 48600 (password set,"
    @staticmethod
    def marker(s):
        return bool(re.fullmatch(r"\[mp\] hosting 'FCOne' on UDP port 48600 \(password set, [1-9][0-9]* players max, [^()\r\n]+\)",s.strip()))
    def __init__(self,root):
        self.base={}
        for path in (root/'TTWVR.log',root/'TTWVR-prev.log'):
            try:
                with path.open('rb') as f:
                    st=os.fstat(f.fileno())
                    f.seek(max(0,st.st_size-128))
                    self.base[path]=(st.st_ino,st.st_size,f.read())
            except OSError:continue
    def recent(self):
        for path,(inode,pos,guard) in self.base.items():
            try:
                with path.open('rb') as f:
                    st=os.fstat(f.fileno())
                    if inode!=st.st_ino or not 0<st.st_size-pos<=4*1024*1024:continue
                    f.seek(pos-len(guard))
                    if f.read(len(guard))!=guard:continue
                    lines=f.read(st.st_size-pos).split(b'\n')[:-1]
                    if pos and not guard.endswith(b'\n'):lines=lines[1:]
                    for line in lines:
                        # Ignore indented hang reports, echoes and quoted text.
                        m=re.fullmatch(rb"(?:\[[0-9.: -]+\] (?:INFO  )?)?(\[mp\] hosting '.{1,192})\r?",line)
                        if m and self.marker(m[1].decode('ascii','replace')):return True
            except OSError:continue
        return False


def voice_off(line):
    return line.strip().lower() in ('[mp] voice: off','[mp] voice: your microphone muted',
                                       '[mp] voice: your microphone off (muted)','voice turned off') or (
        line.lower().startswith('[mp] voice:') and 'microphone muted' in line.lower())


def launch(native,mode):
    require((mode=='motorcycle')==bool(os.getenv('FC_BIKE_QA')),'Use the local vehicle overlay only for motorcycle testing')
    isolated=native is None
    if isolated:
        # installer_qa creates the copy inside its private session, after
        # validating the fixture. Do not pre-create it or stage personal saves.
        native=ISOLATED
        require(not native.exists(),'Stale native QA directory')
    require(mode in MODES and (isolated or native.is_dir()) and
            native.resolve()==native and native.name=='FalloutNV','Unknown profile')
    require(not SESSION.exists() and not (ROOT/'work/package-qa').exists(),'Another QA session owns the workspace')
    require(WORK.resolve()==WORK,'Unexpected report directory')
    WORK.mkdir(exist_ok=True)
    for exe in ('FalloutNV.exe','FalloutNV_FC2.exe','ModOrganizer.exe'):
        require(exe.lower() not in subprocess.check_output(['tasklist','/fi','imagename eq '+exe],text=True).lower(),'Busy '+exe)
    require(not (native/'NVVR-cmd.txt').exists() and not (native/'NVVR-cmd.fc-pair-pending').exists(),'Busy native mailbox')
    if mode not in ('probe','coop'):
        from package_pair_cases import supported
        require(mode in supported,'This paired test is not ready')
    if mode!='probe':
        require(os.getenv('FC_QA_ALLOW_HOST')=='1','Hosting may make the password-protected QA game discoverable')
    sys.path.insert(0,str(ROOT/'tools'))
    import ttr_release,terminal_installer
    from native_network import inspect_dll
    from zipfile import ZipFile
    require(ttr_release.REVISION=='1.3.1' and sha(ttr_release.DLL)==REVISION,'Unknown TTWVR host')
    with ZipFile(terminal_installer.OUT) as z:
        for name in z.namelist():
            if name.casefold().endswith('.dll'):inspect_dll(name,z.read(name))
    os.environ.update(FC_QA_PAIR_131=mode,FC_VAULT_MODE=mode,FC_VAULT_DIR=str(native),
        FC_QA_COMPACT='1',FC_QA_DISTINCT='1',FC_QA_ROUTE='all',FC_PAIR_FILM='0',FC_AUDIO_FLOAT='1')
    with images(mode):
        return subprocess.call([sys.executable,'-B','-u',str(ROOT/'tests/installer_qa.py'),'--isolated' if isolated else str(native)],cwd=ROOT)


def stage_robot(root):
    # Only a local two-seat run uses this separate x86 build. Neither the
    # normal installer, its single-seat checks nor the tour archive are patched.
    require(root==MOD and root.resolve()==MOD and os.getenv('FC_QA_PAIR_IMAGE')=='3217997145d4d9f57625fcb2005bd2540b6f1b045bae0ed9e1beb9c80aea40d7',
            'Unrecognized secondary game')
    qa=ROOT/'build/qa-pair/FCEasyPeasy.dll'
    release=root/'NVSE/Plugins/FCEasyPeasy.dll'
    require(qa.resolve()==qa and release.resolve()==release and qa.is_file() and release.is_file(),'Run build.cmd qa-pair')
    require(all(qa.stat().st_mtime_ns>=p.stat().st_mtime_ns for p in (
        ROOT/'easy-pete/plugin.cpp',ROOT/'easy-pete/adapter.hpp',ROOT/'tests/peer_robot_adapter.hpp')),
        'Stale QA robot')
    from native_network import inspect_dll
    require(b'FC_SIM_TEST_SEAT' in qa.read_bytes() and b'FC_SIM_TEST_SEAT' not in release.read_bytes(),'Mixed QA and retail builds')
    inspect_dll(qa.name,qa.read_bytes())
    release.write_bytes(qa.read_bytes())
    require(sha(qa)==sha(release),'Staging mismatch')

def verify(client):
    import ctypes as c
    from ctypes import wintypes as w
    from native_truck import expr
    import psutil
    require(client.handle and psutil.Process(client.pid).ppid()==client.loader.pid,'Wrong process')
    k=c.windll.kernel32
    api=c.windll.psapi
    paths=(w.HMODULE*1024)()
    buf=c.create_unicode_buffer(32768)
    size=w.DWORD()
    require(api.EnumProcessModulesEx(client.handle,paths,c.sizeof(paths),c.byref(size),3) and
            size.value<=c.sizeof(paths),'No live modules')
    expected={p.name.casefold():p for p in MOD.rglob('*.dll')}
    require('000_filthycasualssupport.dll' not in expected and
            'seatedcontrols.dll' in expected and 'filthycasualpool.dll' in expected,'Wrong dual-client selection')
    expected.update({'ttwvr.dll':Path('D:/TTWVR/Filthy Flashlight/mods/TTWVR 1.3.1/NVSE/Plugins/TTWVR.dll'),
                     'bvr_xrsim32.dll':ROOT/'xrsim/build/bvr_xrsim32.dll'})
    from terminal_installer import DLLS
    unselected=({Path(v).name.casefold() for v in DLLS.values()}|{'robcofilthyqa.dll'})-expected.keys()
    actual={}
    for address in paths[:size.value//c.sizeof(w.HMODULE)]:
        if not api.GetMappedFileNameW(client.handle,c.c_void_p(address),buf,len(buf)):continue
        name=Path(buf.value).name.casefold()
        require(name not in unselected,'Unexpected package module '+name)
        if name in expected:
            require(name not in actual,'Duplicate '+name)
            actual[name]=buf.value
    require(not expected.keys()-actual.keys(),'Unloaded modules '+str(sorted(expected.keys()-actual.keys())))
    hashes={}
    for name,path in expected.items():
        require(k.QueryDosDeviceW(path.drive,buf,len(buf)) and actual.get(name,'').lower()==(buf.value+str(path)[2:]).lower(),'Wrong module '+name+(' (unloaded)' if name not in actual else ' (unexpected location)'))
        hashes[name]=sha(path)
    require(hashes['ttwvr.dll']==REVISION,'Not the verified multiplayer version')
    indices={}
    for plugin in MOD.glob('*.esp'):
        require(expr(client,'IsModLoaded "'+plugin.name+'"')==1,'Missing '+plugin.name)
        indices[plugin.name]=int(expr(client,'GetModIndex "'+plugin.name+'"'))
    from installer_loadout import ORDER,correct_order
    from installer_qa import EXCLUDED
    for name in sorted((set(ORDER)|EXCLUDED)-{k.casefold() for k in indices}):
        require(expr(client,'IsModLoaded "'+name+'"')==0,'Unexpected package plugin '+name)
    require(correct_order(indices),'Inconsistent plugin indices')
    if os.getenv('FC_QA_PAIR_131')!='probe':
        require((client.dir/'pete-host.txt').read_text().split()==[str(client.pid),'1'],'Pete declined this build')
        require(hashes['fceasypeasy.dll']==sha(ROOT/'build/qa-pair/FCEasyPeasy.dll'),'Wrong private robot')
    return dict(modules=hashes,plugins=indices)


def disconnect(pair,command,status,pause=time.sleep):
    """Never let a failed or vanished guest suppress the host's stop."""
    states=['pending','pending']
    for _ in range(4):
        for i in (1,0):
            if states[i]!='pending':continue
            try:
                if not pair[i].alive():
                    states[i]='exited' if pair[i].handle else 'absent'
                    continue
                command(i,'leave' if i else 'stop')
            except (RuntimeError,ValueError,OSError,KeyError,TimeoutError):
                continue
        pause(1.1)
        for i in (0,1):
            if states[i]!='pending':continue
            try:
                if not pair[i].alive():
                    states[i]='exited' if pair[i].handle else 'absent'
                elif any('no session' in s and '0 remote player(s)' in s for s in status(i)):
                    states[i]='offline'
            except (RuntimeError,ValueError,OSError,KeyError,TimeoutError):
                continue
        if 'pending' not in states:break
    return states


def network(pair,session,log):
    root=Path(os.environ['FC_VAULT_DIR'])
    if os.getenv('FC_PACKAGE_ISOLATED_NATIVE')=='1':
        require(root==ISOLATED and root.resolve()==root and (root/'TTWVR.state').is_file(),
                'Use both private seats with the same private mailbox')
    mode=os.environ['FC_QA_PAIR_131']
    require(os.getenv('FC_QA_PACKAGE')=='1' and session==SESSION and mode in MODES,'Only the verified QA package')
    secret=secrets.token_hex(12)
    config=(MOD/'NVSE/Plugins/TTWVR/TTWVR.ini').read_bytes()
    require([v.strip().lower() for v in re.findall(rb'(?mi)^[ \t]*Voice[ \t]*=([^\r\n;#]+)',config)]==[b'off'],'No unambiguous Voice=Off setting')
    state=root/'TTWVR.state'
    original=state.read_bytes() if state.exists() else b''
    inbox=root/'NVVR-cmd.txt'
    temporary=root/'NVVR-cmd.fc-pair-pending'
    from vault_trace_131 import NativeStatus
    traces={}
    require(b'[multiplayer]' not in original.lower(),'Existing multiplayer settings must remain intact')
    record=dict(archive=os.environ['FC_QA_EXPECTED_ARCHIVE'],host=REVISION,mode=mode,omitted=['Support'],connected=False,disconnected=False,clients=[],observations=[])
    record.update(voiceDisabledInProfile=True,voiceRequests=[False,False],voiceAcknowledged=[False,False],hostRequested=False,
                  hostAcknowledged=False,passwordConfirmed=False,joinRequested=False)
    if os.getenv('FC_TOUR_QA'):record['tour']=os.environ['FC_TOUR_QA']
    if os.getenv('FC_BIKE_QA'):record['bikes']=os.environ['FC_BIKE_QA']
    if mode!='probe':record['qaOnly']={'secondImage':os.environ['FC_QA_PAIR_IMAGE'],'robot':sha(ROOT/'build/qa-pair/FCEasyPeasy.dll')}
    def setup(i):
        name=('FCOne','FCTwo')[i]
        state.write_bytes(original+(f'\r\n[Multiplayer]\r\n1=name={name}\r\n2=password={secret}\r\n3=address=127.0.0.1:48600\r\n').encode('ascii'))
        require(state.read_bytes().count(('2=password='+secret+'\r\n').encode('ascii'))==1,'Missing temporary QA credential')
        pair[i].start()
        check=verify(pair[i])
        traces[i]=NativeStatus(pair[i])
        record['clients'].append(dict(pid=pair[i].pid,**check))
        log('Verified game',i+1,pair[i].pid,len(check['modules']),'modules',len(check['plugins']),'plugins')
        if i:
            require(pair[0].pid!=pair[1].pid,'Same process')
            for k in ('modules','plugins'):require(record['clients'][0][k]==check[k],'Seat mismatch '+k)
    def read(path):
        try:return path.read_bytes()
        except OSError:return b''
    def command(i,line):
        other=pair[1-i]
        hold=other.alive()
        if hold:
            try:other.send('idle on 900','command.txt')
            except (RuntimeError,OSError):
                if other.alive():raise
                hold=False
        try:
            time.sleep(.14)
            traces[i].reset()
            receipt=HostReceipt(root) if line=='host this' else None
            payload=('mp '+line).encode('ascii')
            with temporary.open('xb') as out:out.write(payload)
            try:temporary.rename(inbox)
            finally:temporary.unlink(missing_ok=True)
            try:
                for _ in range(140):
                    if not inbox.exists():break
                    time.sleep(.04)
                else:raise RuntimeError('Command not consumed')
            finally:
                if read(inbox)==payload:inbox.unlink()
            # "host this" first asks the game for a return save. Its
            # acknowledgement can precede the server binding by several seconds.
            is_host=line=='host this'
            # The command echo only says "hosting on UDP". The server
            # worker writes a separate identity + password event. Do not
            # take the echo for a successful bind, or stop reading there.
            until=time.monotonic()+(14 if is_host else 1.35 if line=='voice off' else .72)
            messages=[]
            while time.monotonic()<until:
                time.sleep(.24)
                messages+=traces[i].recent()
                if is_host:
                    if any(s.startswith("[mp] hosting '") or 'could not host' in s.lower() for s in messages):break
                    if receipt.recent():break
                if line=='voice off' and any(voice_off(s) for s in messages):break
            output=[]
            if is_host:
                record['bindInFreshLog']=receipt.recent()
                record['bindInProcess']=any(HostReceipt.marker(s) for s in messages)
                record['bindConflict']=any('could not host' in s.lower() or 'no password' in s.lower()
                                           or (s.startswith("[mp] hosting '") and not HostReceipt.marker(s)) for s in messages)
                # Keep addresses, arbitrary save names and secrets out of logs.
                labels=('command','saving','save','loaded','error','host','router','voices','voice','server',
                        'session','loading','hosting','join','directory','name','no password','password set')
                for raw in messages:
                    event=[k for k in labels if k in raw.lower()]
                    log('Host event',','.join(event) or 'other')
                    if 'hosting' in event or 'password set' in event:
                        allow={'mp','host','hosting','command','set','no','port','password','on','udp','fcone','players','max','48600','max','closed','open','session'}
                        report=re.sub(r"[a-z0-9_]+",lambda m:m[0] if m[0] in allow else '*',raw.lower())
                        log('Host event shape',report[:148].encode('ascii','replace').decode())
            for raw in messages:
                if '[hang]' in raw or 'hang-log' in raw:continue
                s=raw.replace(secret,'***')
                output.append(s)
                if line=='voice off':
                    event=[k for k in ('command','voice','mute','off','on','disabled','error','session') if re.search(r'\b'+k+r'\b',s.lower())]
                    # Only fixed, allowlisted words and punctuation are safe
                    # to persist. No device names or arbitrary response text.
                    known={'mp','voice','microphone','muted','off','no','session','command','turned','status',
                           'now','is','on','set','to','has','been','disabled','player','remote','the','s','chat'}
                    if 'command' not in event and 'voice' in event:
                        pattern=re.sub(r"[A-Za-z0-9_]+",lambda m:m[0].lower() if m[0].lower() in known else '*',s)
                        log('Voice response',i+1,pattern[:96].encode('ascii','replace').decode())
                    log('Voice event',i+1,','.join(event) or 'other')
                if voice_off(s):
                    record['voiceAcknowledged'][i]=True
                # Do not log free-form lobby strings or addresses.
                for kind in ('remote player(s)','bones bound','microphone muted','could not host','wrong password','[mp] voice: off'):
                    if kind in s:log('Seat event',i+1,kind)
            log('Native',i+1,line.split()[0],len(output),'messages')
            return output
        finally:
            if hold and other.alive():
                try:other.send('idle off','command.txt')
                except (RuntimeError,OSError):
                    if other.alive():raise
                time.sleep(.25)
    def status(i):
        lines=command(i,'status')
        require(any("command 'status'" in s for s in lines),'No new native status on client '+str(i+1))
        return lines
    def sample(i,rejoining=False):
        for attempt in range(14):
            lines=status(i)
            for s in lines:
                p=re.search(r"player (\d+) '(FCOne|FCTwo|Courier)': info (\d+), (\d+) poses, body ([0-9A-F]{8}) \(state (\d+), (\d+) bones bound\), place ([0-9A-F]{8})",s)
                if not p:continue
                n,name,info,poses,actor,stage,bones,cell=p.groups()
                # TTWVR can allocate a new id on reconnect. The same two
                # named fixtures and exactly one remote body must be present.
                # Leave can restore the guest's local save and the default
                # display name. Check the individually verified test PIDs
                # and both new streams. Compare only built-in fixture names.
                if not rejoining:
                    record.setdefault('fixtureNames',{})[str(i)]=name
                initial=record.get('fixtureNames',{}).get(str(i))
                require(int(n)==2-i or (rejoining and not i and int(n)>2 and name==initial),'Unexpected peer')
                if int(poses)>0 and int(info)==1 and int(stage)==2 and int(bones)>0 and int(actor,16):
                    require(len([r for r in lines if re.search(r"player [0-9]+ '[^']*': info ",r)])==1,'Unexpected number of peers')
                    sample_data=dict(peer=int(n),poses=int(poses),body=actor,bones=int(bones),cell=cell)
                    if rejoining:observe('rejoin status',seat=i+1,stage=int(stage),info=int(info),**sample_data)
                    return sample_data
            time.sleep(1.25)
        raise RuntimeError('No bound remote player on seat '+str(i+1))
    def observe(label,**data):
        record['observations'].append(dict(label=label,**data))
        log('Pair',label,str(data)[:152])
    ready=False
    try:
        setup(0)
        before=status(0)
        require(any('no session' in s and '0 remote player(s)' in s for s in before),'Existing multiplayer game')
        if mode=='probe':
            record['voiceRequests'][0]=True
            command(0,'voice off')
            observe('native status confirmed')
            record['passed']=True
            return
        require(os.getenv('FC_QA_ALLOW_HOST')=='1','Missing host permission')
        # Each client opens the same two native log names and reads the
        # same identity file. Keep the host alone until it has confirmed
        # its password. Starting the peer first rotates the live host log.
        def silence(i):
            record["voiceRequests"][i]=True
            response=command(i,"voice off")
            if any(s.startswith(('[mp] voice: on','[mp] voice: listening')) for s in response):
                record['voiceStartupReported']=True
        silence(0)
        ready=True
        record['hostRequested']=True
        host=command(0,'host this')
        record['hostAcknowledged']=any("hosting " in s for s in host)
        if not record['bindInProcess']:
            record['hostKinds']={k:sum(k in s.lower() for s in host) for k in
                                 ('hosting','no password','password set','port','udp','fcone','fctwo','could not host','voice: on','muted')}
        record['bindReport']=record['bindInProcess'] or record['bindInFreshLog']
        record['passwordConfirmed']=record['hostAcknowledged'] and record['bindReport'] and not record['bindConflict']
        record['voiceStartupReported']=record.get('voiceStartupReported',False) or any(s.startswith(('[mp] voice: on','[mp] voice: listening')) for s in host)
        silence(0)
        require(record['passwordConfirmed'],'Password and port not confirmed')
        setup(1)
        require(any('no session' in s and '0 remote player(s)' in s for s in status(1)),'Second seat already connected')
        silence(1)
        record['joinRequested']=True
        command(1,'join 127.0.0.1:48600 '+secret)
        time.sleep(5)
        pair[1].send('sc_state',ack_timeout=45)
        silence(1)
        time.sleep(4)
        first=[sample(i) for i in (0,1)]
        require(first[0]['cell']==first[1]['cell'] and int(first[0]['cell'],16),'Different or unknown cells')
        record.update(connected=True,before=first)
        from package_pair_cases import run
        def finish_first_connection():
            last=[sample(i) for i in (0,1)]
            require(all(b['poses']>a['poses'] and b['body']==a['body'] for a,b in zip(first,last)),'Stale peer poses')
            record['after']=last

        def reconnect():
            record['reconnected']=False
            try:
                command(1,'leave')
                for _ in range(6):
                    time.sleep(.9)
                    if (any('no session' in s and '0 remote player(s)' in s for s in status(1)) and
                        any('0 remote player(s)' in s for s in status(0))):break
                else:raise RuntimeError('Both views did not confirm departure')
                command(1,'join 127.0.0.1:48600 '+secret)
                time.sleep(5)
                pair[1].send('sc_state',ack_timeout=45)
                silence(1)
                time.sleep(4)
                a=[sample(i,True) for i in (0,1)]
                time.sleep(2.1)
                b=[sample(i,True) for i in (0,1)]
                require(a[0]['cell']==a[1]['cell']==b[0]['cell']==b[1]['cell'] and int(a[0]['cell'],16) and
                        all(v['poses']>u['poses'] and v['peer']==u['peer'] and v['body']==u['body'] for u,v in zip(a,b)),
                        'No renewed pose stream')
                record['reconnected']=True
                observe('reconnected',start=[s['poses'] for s in a],end=[s['poses'] for s in b])
            except (RuntimeError,ValueError,KeyError,OSError) as err:
                observe('reconnect stopped',failure=type(err).__name__,line=err.__traceback__.tb_lineno)

        # Complete the first peer's pose proof before leaving. A rejoin
        # receives its own peer id, actor reference and two fresh samples.
        def return_for_break():
            finish_first_connection()
            record['returnTrial']=True
            reconnect()
            require(record['reconnected'],'No live guest after rejoin')

        if mode=='coop':
            for player,yaw in zip(pair,(30,-25)):
                player.send(f'head to 0 1.14 0 {yaw} -14 0 985','command.txt')
            time.sleep(2)
            # Grade live peer poses separately from each module. In particular
            # a failed shared rack cannot be recast as a passed module test.
            if os.getenv('FC_QA_PAIR_POOL')=='1':
                record['sharedRack']=False
                try:
                    run('pool',pair,session,observe,traces[0])
                    verify_shared_rack(record)
                except (RuntimeError,ValueError,KeyError,OSError) as err:
                    # Only the fixed test step is retained. No native text,
                    # account information, game messages or credentials.
                    observe('pool test stopped',failure=type(err).__name__,line=err.__traceback__.tb_lineno)
                    log('Pair pool failed',type(err).__name__)
        else:
            if mode=='pool':record['sharedRack']=False
            returning=mode=='pool' and os.getenv('FC_QA_PAIR_REMATCH')=='1' and os.getenv('FC_QA_RETURN_SHOT')=='1'
            run(mode,pair,session,observe,traces[0],return_for_break if returning else None)
            if mode=='pool':verify_shared_rack(record)
        if 'after' not in record:finish_first_connection()
        if mode=='coop' and os.getenv('FC_QA_PAIR_POOL')=='1':reconnect()
    finally:
        try:
            if ready:
                record['departure']=disconnect(pair,command,status)
                record['disconnected']=record['departure']==['offline','offline']
                require(record['disconnected'],'No disconnect confirmation from both clients')
        finally:
            if mode!='probe':record['passed']=bool(record.get('after') and record['disconnected'])
            (session/'network-result.json').write_text(json.dumps(record,indent=2))


if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Use package_pair.py --isolated <mode>')
    raise SystemExit(launch(None if sys.argv[1]=='--isolated' else Path(sys.argv[1]),sys.argv[2]))
