"""Read only new Vault-Tec telemetry from our own verified QA children."""
import ctypes as c
import hashlib
from pathlib import Path
import re
import json
import os

header=Path(__file__).with_name("vault_trace_adapter.hpp").read_text()
fields={k:int(v,0) for k,v in re.findall(r"#define FC_TRACE_(\w+) (\w+)",header)}

class Trace:
    def __init__(self,client):
        self.client=client
        api=c.windll.psapi
        modules=(c.c_void_p*1024)()
        length=c.c_ulong()
        if not api.EnumProcessModulesEx(client.handle,modules,c.sizeof(modules),c.byref(length),1):
            raise RuntimeError('Missing QA modules')
        path=c.create_unicode_buffer(1024)
        self.loaded={}
        for addr in modules:
            if not addr:break
            if api.GetModuleFileNameExW(client.handle,c.c_void_p(addr),path,len(path)):
                mod=Path(path.value)
                if mod.name.lower().startswith('filthy') or mod.name.lower() in ('seatedcontrols.dll','seatedinput.dll','johnnyguitar.dll'):
                    self.loaded[mod.name.lower()]=hashlib.sha256(mod.read_bytes()).hexdigest()
        if self.loaded.get('johnnyguitar.dll')!='456b6ce716b6b18d3de13e20eca1692070f7decf35c39daa165f6499cc1113d3':
            raise RuntimeError('Expected original installed dependency')
        expected={'filthycasual'+n+'.dll' for n in ('enclave','nativesettings','pool','settlements','vehicles')}
        expected.update(('filthyfieldcomfort.dll','seatedcontrols.dll'))
        if expected-self.loaded.keys():raise RuntimeError(('Missing plugin',expected-self.loaded.keys()))
        if os.environ.get('FC_QA_PEER_HASHES'):
            for name,digest in json.loads(os.environ['FC_QA_PEER_HASHES']).items():
                if self.loaded.get(name)!=digest:raise RuntimeError('Headset build mismatch '+name)
        for addr in modules:
            if not addr:break
            if api.GetModuleFileNameExW(client.handle,c.c_void_p(addr),path,len(path)) and Path(path.value).name.lower()=='ttwvr.dll':
                self.base=addr
                break
        if not hasattr(self,'base') or hashlib.sha256(Path(path.value).read_bytes()).hexdigest().upper()!=header.split("SHA256 ")[1].split()[0]:
            raise RuntimeError("Unknown host")
        self.cursor=self.sequence()
    def read(self,rva,size):
        data=c.create_string_buffer(size)
        got=c.c_size_t()
        if not c.windll.kernel32.ReadProcessMemory(self.client.handle,c.c_void_p(self.base+rva),data,size,c.byref(got)) or got.value!=size:
            raise RuntimeError("Missing diagnostic data")
        return data.raw
    def sequence(self):
        return int.from_bytes(self.read(fields['SEQUENCE'],4),'little')
    def recent(self):
        end=self.sequence()
        n=fields['COUNT']
        size=fields['STRIDE']
        slots=self.read(fields['SLOTS'],size*n)
        result=[]
        for i in range(max(self.cursor,end-n),end):
            start=i%n*size
            line=slots[start+fields['TEXT']:start+size].split(b'\0')[0]
            if line.startswith((b'[mp]',b'[match]')):
                result.append(line.decode('ascii','replace'))
        self.cursor=end
        return result
