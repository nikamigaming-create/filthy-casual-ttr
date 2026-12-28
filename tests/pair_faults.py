"""Link an exception to the correct isolated simulator process when possible.

Read only the exception, module name and process ID from the current fixture.
Do not retain the dump, raw paths, registers, stack or multiplayer text.
"""
from pathlib import Path
import re
import struct

ROOT=Path(__file__).resolve().parents[1]
ISOLATED=ROOT/'work/package-qa/native/FalloutNV'


def describe(b,pids):
    if len(b)<32 or b[:4]!=b'MDMP':return None
    u=lambda i:struct.unpack_from('<I',b,i)[0]
    count,table=u(8),u(12)
    if count>256 or table<32 or table+12*count>len(b):return None
    streams={}
    for j in range(count):
        kind,size,offset=struct.unpack_from('<III',b,table+12*j)
        if size and size+offset>len(b):return None
        if kind in (4,6,15):
            if kind in streams:return None
            streams[kind]=(offset,size)
    if set(streams)!={4,6,15}:return None
    r,sz=streams[15]
    if sz<12 or not 12<=u(r)<=sz or not u(r+4)&1:return None
    pid=u(r+8)
    if not pid or pid not in pids:return None
    r,sz=streams[6]
    if sz<32:return None
    code,flags,chain,addr=struct.unpack_from('<IIQQ',b,r+8)
    r,sz=streams[4]
    if sz<4 or u(r)>min(2048,(sz-4)//108):return None
    for i in range(u(r)):
        base,length,_,_,name=struct.unpack_from('<QIIII',b,r+4+108*i)
        if not base<=addr<base+length:continue
        if name+4>len(b):return None
        n=u(name)
        if n>4096 or name+4+n>len(b) or n%2:return None
        try:module=b[name+4:name+4+n].decode('utf-16le').replace('/','\\').split('\\')[-1]
        except UnicodeDecodeError:return None
        if not re.fullmatch(r'[\w() .+-]{1,112}\.(dll|exe)',module,re.I):return None
        return dict(pid=pid,code=f'0x{code:08X}',module=module,offset=f'0x{addr-base:X}')
    return None


def collect(exits):
    pids={e['pid'] for e in exits if e.get('pid') and not e.get('forced')}
    result=[]
    if not pids or ISOLATED.resolve()!=ISOLATED:return result
    for p in sorted(ISOLATED.glob('TTWVR-crash-*.dmp'))[:8]:
        try:
            if (p.resolve()!=p or not re.fullmatch(r'TTWVR-crash-[0-9]+\.dmp',p.name)
                or not 32<=p.stat().st_size<=4*1024**2):continue
            fault=describe(p.read_bytes(),pids)
            if fault:result.append(fault)
        except (OSError,struct.error,UnicodeError):continue
    return result
