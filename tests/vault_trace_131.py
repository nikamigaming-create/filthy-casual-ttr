"""Read only the current game's built-in multiplayer diagnostics.
The trace is not written to disk. Private session details stay in the game.
"""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import hashlib,json,os,re
import psutil

root=Path(__file__).resolve().parents[1]
header=Path(__file__).with_name('vault_trace_131_adapter.hpp').read_text()
fields={k:int(v,0) for k,v in re.findall(r'#define FC_TRACE_(\w+) (\w+)',header)}
target=Path('D:/TTWVR/Filthy Flashlight/mods/TTWVR 1.3.1/NVSE/Plugins/TTWVR.dll')
fingerprint=header.split("SHA256 ")[1].split()[0].lower()
requirement='08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'

def guard(ok):
    if not ok:raise RuntimeError('Only the known 1.3.1 private QA game can supply status')

class NativeStatus:
    def __init__(self,client):
        self.handle=client.handle
        proc=psutil.Process(client.pid)
        game=root/'work/package-qa'
        guard(game.is_dir() and game.resolve()==game and proc.name().lower() in ('falloutnv.exe','falloutnv_fc2.exe'))
        if os.getenv('FC_QA_PAIR_131') and os.getenv('FC_QA_PACKAGE')=='1':
            guard(client.loader and client.loader.pid==proc.ppid())
        else:
            live=json.loads((game/'live.json').read_text())
            guard(live['host']=='1.3.1' and live['pid']==client.pid==json.loads((root/'work/private-playtest/state.json').read_text())['pid'])
        k=c.windll.kernel32
        api=c.windll.psapi
        guard(k.GetProcessId(self.handle)==client.pid and target.resolve()==target and
              hashlib.sha256(target.read_bytes()).hexdigest()==fingerprint==requirement)
        mods=(w.HMODULE*1024)()
        nn=w.DWORD()
        buf=c.create_unicode_buffer(32768)
        guard(api.EnumProcessModulesEx(self.handle,mods,c.sizeof(mods),c.byref(nn),3) and nn.value<=c.sizeof(mods))
        guard(k.QueryDosDeviceW(target.drive,buf,len(buf)))
        expected=(buf.value+str(target)[2:]).casefold()
        found=[]
        for base in mods[:nn.value//c.sizeof(w.HMODULE)]:
            if api.GetMappedFileNameW(self.handle,c.c_void_p(base),buf,len(buf)) and buf.value.casefold()==expected:
                found.append(base)
        guard(len(found)==1)
        self.base=found[0]
        guard(fields['SLOTS']+fields['COUNT']*fields['STRIDE']==fields['SEQUENCE'])
        self.reset()

    def _bytes(self,rel,n):
        guard(fields['SLOTS']<=rel and rel+n<=fields['SEQUENCE']+4 and 0<n<=fields['COUNT']*fields['STRIDE'])
        data=c.create_string_buffer(n)
        got=c.c_size_t()
        guard(c.windll.kernel32.ReadProcessMemory(self.handle,c.c_void_p(self.base+rel),data,n,c.byref(got)) and got.value==n)
        return data.raw

    def sequence(self):
        return int.from_bytes(self._bytes(fields['SEQUENCE'],4),'little')

    def reset(self):
        self.cursor=self.sequence()

    def recent(self):
        end=self.sequence()
        count=fields['COUNT']
        size=fields['STRIDE']
        if self.cursor==end:return []
        guard(self.cursor<end<=self.cursor+count)
        slots=self._bytes(fields['SLOTS'],size*count)
        guard(self.sequence()-self.cursor<=count)
        out=[]
        for n in range(self.cursor,end):
            begin=n%count*size
            line=slots[begin+fields['TEXT']:begin+size].split(b'\0')[0]
            if line.startswith(b'[mp]'):out.append(line.decode('ascii','replace'))
        self.cursor=end
        return out
