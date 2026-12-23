"""Private MO2 VFS child. Only native command mailboxes and the simulator drive play."""
import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import traceback
import psutil
import runpy

root=Path(__file__).resolve().parents[1]
session=root/'work/private-playtest'
game=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas')
k=c.WinDLL('kernel32')
k.OpenProcess.restype=w.HANDLE
ui=c.WinDLL('user32',use_last_error=True)
ui.CreateDesktopW.restype=w.HANDLE
layout=runpy.run_path(str(root/'tests/private-playtest.py'))

def await_value(fn,seconds,reason,interval=.1):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        result=fn()
        if result:return result
        time.sleep(interval)
    raise RuntimeError(reason)

class Client:
    quit_requested=False
    handle=None
    desk=None
    loader=None
    def __init__(self,seat):
        self.dir=session/str(seat)
        self.dir.mkdir()
        self.seat=seat
        self.image=game/('FalloutNV_FC2.exe' if seat==2 and os.environ.get('FC_QA_DISTINCT')=='1' else 'FalloutNV.exe')
    def read(self,file):
        if self.handle and k.WaitForSingleObject(self.handle,0)==0:
            raise RuntimeError(f'Client {self.seat} exited')
        try:return json.loads((self.dir/file).read_bytes())
        except (ValueError,OSError):return {}
    def send(self,text,file='game-command.txt',*,ack_timeout=10,ack_interval=.1):
        dst=self.dir/file
        tmp=dst.with_suffix('.tmp')
        if file=='command.txt':
            seq=await_value(lambda:self.read('state.json'),2,'missing XR state')['cmdSeq']+len(text.splitlines())
            tmp.write_text(text+'\n')
            tmp.replace(dst)
            await_value(lambda:self.read('state.json').get('cmdSeq',-1)>=seq,6,'XR timeout')
            if self.read('state.json').get('lastCmdError'):raise RuntimeError('XR command rejected')
            return
        await_value(lambda:not dst.exists(),6,'busy '+file)
        tmp.write_text(text+'\n')
        tmp.rename(dst)
        await_value(lambda:not dst.exists(),ack_timeout,'no acknowledgement '+file,ack_interval)
    def startup_report(self):
        # Read only windows belonging to our own child on its private desktop.
        # No focus changes, input, or dialog dismissal.
        candidates = set()
        for p in psutil.process_iter(['name','ppid','create_time']):
            if (p.info['ppid']==self.loader.pid and p.info['name']==self.image.name
                    and p.info['create_time']>=self.started-.1 and Path(p.exe())==self.image):
                candidates.add(p.pid)
                log('startup',self.seat,p.pid,p.status(),p.num_threads(),'threads')
        candidates.add(self.loader.pid)
        callback = c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        @callback
        def report(hwnd,_):
            pid=w.DWORD()
            ui.GetWindowThreadProcessId(w.HWND(hwnd),c.byref(pid))
            if pid.value in candidates:
                title=c.create_unicode_buffer(256)
                kind=c.create_unicode_buffer(64)
                ui.GetClassNameW(w.HWND(hwnd),kind,len(kind))
                ui.GetWindowTextW(w.HWND(hwnd),title,len(title))
                if kind.value=='#32770':
                    log('startup window',self.seat,pid.value,kind.value,title.value)
                    # A standard message box uses a static label for its
                    # error. Bound the read even if the game is unresponsive.
                    ui.FindWindowExW.restype=w.HWND
                    child=None
                    for _ in range(8):
                        child=ui.FindWindowExW(w.HWND(hwnd),w.HWND(child),'Static',None)
                        if not child:break
                        message=c.create_unicode_buffer(512)
                        size=c.c_size_t()
                        if ui.SendMessageTimeoutW(w.HWND(child),0x000D,len(message),message,2,250,c.byref(size)) and size.value:
                            log('startup error',self.seat,message.value)
            return True
        ui.EnumDesktopWindows(self.desk,report,0)
        log('session files',self.seat,sorted(p.name for p in self.dir.iterdir())[:24])
    def start(self):
        cfg=self.dir/'playtest.ini'
        shutil.copyfile(session/'playtest.ini',cfg)
        if self.seat==1 and os.environ.get('FC_VAULT_MODE')=='crew':
            if not c.windll.kernel32.WritePrivateProfileStringW('Driving','BringCompanions','1',str(cfg)):
                raise RuntimeError('Cannot enable companion boarding on host')
        env=dict(os.environ,SEATED_TEST_DIR=str(self.dir),BVR_XRSIM_DIR=str(self.dir),
                 FC_TEST_CONFIG=str(cfg),FC_QA_SEAT='V')
        if os.environ.get('FC_VAULT_MODE'):
            Path(str(cfg)+'.pool.ini').write_text('[Pool]\nEasyShot=0\nShotPlanner=1\n')
        # Keep each game on its own unshown desktop and its own XR runtime.
        si=layout['Startup']()
        si.cb=c.sizeof(si)
        si.desktop='FC_Peer_'+str(os.getpid())+'_'+str(self.seat)
        self.desk=w.HANDLE(ui.CreateDesktopW(si.desktop,None,None,0,0x01ff,None))
        if not self.desk:raise c.WinError(c.get_last_error())
        process=layout['Process']()
        exe=str(game/'nvse_loader.exe')
        command=[exe]
        if self.image.name!='FalloutNV.exe':
            command.extend(['-altexe',str(self.image)])
        envblock=c.create_unicode_buffer('\0'.join(f'{key}={val}' for key,val in sorted(env.items(),key=lambda kv:kv[0].upper()))+'\0\0')
        self.started=time.time()
        if not k.CreateProcessW(exe,c.create_unicode_buffer(subprocess.list2cmdline(command)),None,None,False,0x400,envblock,str(game),c.byref(si),c.byref(process)):
            raise c.WinError()
        k.CloseHandle(w.HANDLE(process.thread))
        self.loader=process
        log('loader',process.pid,'seat',self.seat)
        try:
            await_value(lambda:self.read('state.json').get('sessionRunning'),65,'no XR session')
        except RuntimeError:
            self.startup_report()
            raise
        self.pid=self.read('state.json')['pid']
        handle=w.HANDLE(k.OpenProcess(0x101411 if os.environ.get('FC_VAULT_MODE') else 0x101001,False,self.pid))
        path=c.create_unicode_buffer(1024)
        size=w.DWORD(1024)
        if not k.QueryFullProcessImageNameW(handle,0,path,c.byref(size)) or Path(path.value)!=self.image or psutil.Process(self.pid).ppid()!=process.pid:
            raise RuntimeError('Unexpected game owner')
        self.handle=handle
        log('XR',self.pid,path.value)
        self.send('spectator off\ncapture off\ncapture layers off\ninput clear\nhead pose 0 1.15 0 0 -18 0','command.txt')
        time.sleep(3)
        self.send('btn a press 150','command.txt')
        flag=self.dir/'load-stocked.flag'
        flag.touch()
        await_value(lambda:not flag.exists(),16,'menu did not load fixture')
        time.sleep(10)
        def ready():
            self.send('sc_state')
            time.sleep(.4)
            state=self.read('addon-state.json')
            return state.get('pid')==self.pid and state.get('menu')==0
        await_value(ready,24,'no gameplay')
        log('in game',self.pid)
        self.send('CloseAllMenus')
    def rack(self):
        return self.read('pool-match-state.json')
    def request_quit(self):
        if not self.handle or k.WaitForSingleObject(self.handle,0)!=0x102:return
        self.send('qqq')
        self.quit_requested=True
    def close(self):
        try:self.shutdown()
        finally:
            if self.loader:k.CloseHandle(w.HANDLE(self.loader.process))
            if self.desk:ui.CloseDesktop(self.desk)
    def shutdown(self):
        if self.loader and not self.handle:
            # A startup error can leave a dialog before the XR runtime exists.
            for p in psutil.process_iter(['name','ppid','create_time']):
                if p.info['ppid']==self.loader.pid and p.info['name']==self.image.name and p.info['create_time']>=self.started-.1 and Path(p.exe())==self.image:
                    log('closing failed startup',p.pid)
                    p.terminate()
                    p.wait(6)
        if not self.handle:return
        forced=False
        if k.WaitForSingleObject(self.handle,0)!=0:
            if not self.quit_requested:
                try:self.request_quit()
                except Exception:pass
            if k.WaitForSingleObject(self.handle,8000)!=0:
                self.startup_report()
            if k.WaitForSingleObject(self.handle,8000)!=0:
                forced=True
                k.TerminateProcess(self.handle,0)
                k.WaitForSingleObject(self.handle,4000)
        status=w.DWORD()
        ok=k.GetExitCodeProcess(self.handle,c.byref(status))
        k.CloseHandle(self.handle)
        log('exit',self.pid,status.value,'forced',forced)
        if forced or not ok or status.value:raise RuntimeError('Unclean game exit')

def play(pair):
    from vault_pair import run
    return run(pair,session,log)

if __name__=='__main__':
    if os.environ.get('FC_QA_PEERS')!='2' or Path(os.environ['BVR_XRSIM_DIR'])!=session or Path(os.environ['XR_RUNTIME_JSON'])!=root/'xrsim/runtime.json':
        raise RuntimeError('private-playtest only')
    with (session/'peers.txt').open('x') as out:
        import faulthandler
        faulthandler.enable(out)
        def log(*args):print(*args,file=out,flush=True)
        pair=[Client(1),Client(2)]
        result='failed'
        try:
            play(pair)
            result='pass'
        except Exception:
            log(traceback.format_exc())
        finally:
            gameplay=result=='pass'
            clean=[]
            # Drain both final-eye feeds, then ask both games to exit before
            # waiting on either one. Keep both desktops until both requests.
            for client in pair:
                if client.handle and k.WaitForSingleObject(client.handle,0)==0x102:
                    try:client.send('video off','command.txt')
                    except Exception:log(traceback.format_exc())
            for client in pair:
                try:client.request_quit()
                except Exception:log(traceback.format_exc())
            for client in pair:
                try:
                    client.close()
                    if client.handle:clean.append(client.pid)
                except Exception:
                    result='failed'
                    log(traceback.format_exc())
            report=session/'vault.json'
            if gameplay and os.environ['FC_VAULT_MODE']!='probe':
                from verify_vault import check,check_gameplay
                data=json.loads(report.read_text())
                data['cleanExits']=clean
                check_gameplay(data)
                if result=='pass':check(data)
                report.write_text(json.dumps(data,indent=2))
            (session/'done').write_text(result)
