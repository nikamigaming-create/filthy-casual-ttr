"""Where the newest TTWVR crash happened: the address, the registers, and the likely callers.

  python -B tools/crash.py            the newest dump
  python -B tools/crash.py 3          the three newest, one line each, then the newest in full

  python -B tools/crash.py 4 --frames  walk chained x86 frame pointers where available

Only reads. The default scan includes stale stack values. The frame walk stops at
an unmapped return, an unaligned link or a broken chain. Neither proves causality.
"""
import struct, sys, time
from pathlib import Path

DUMPS=Path.home()/'OneDrive/Documents/My Games/FalloutNV'


def read(path):
    b=path.read_bytes()
    n,at=struct.unpack_from('<II',b,8)
    s={}
    for i in range(n):
        k,size,rva=struct.unpack_from('<III',b,at+12*i)
        s[k]=(rva,size)
    mods=[]
    r=s[4][0]
    for i in range(struct.unpack_from('<I',b,r)[0]):
        base,size,_,_,name=struct.unpack_from('<QIIII',b,r+4+108*i)
        k=struct.unpack_from('<I',b,name)[0]
        mods.append((base,size,b[name+4:name+4+k].decode('utf-16le').split('\\')[-1]))
    r=s[6][0]
    tid=struct.unpack_from('<I',b,r)[0]
    code,_,_,addr,np=struct.unpack_from('<IIQQI',b,r+8)
    info=struct.unpack_from('<15Q',b,r+40)
    csize,crva=struct.unpack_from('<II',b,r+160)
    regs=dict(zip(('edi','esi','ebx','edx','ecx','eax','ebp','eip','cs','flags','esp'),struct.unpack_from('<11I',b,crva+0x9c)))
    mem=[]
    if 5 in s:
        r=s[5][0]
        for i in range(struct.unpack_from('<I',b,r)[0]):
            start,size,rva=struct.unpack_from('<QII',b,r+4+16*i)
            mem.append((start,size,rva))
    if 3 in s:
        r=s[3][0]
        for i in range(struct.unpack_from('<I',b,r)[0]):
            start,size,rva=struct.unpack_from('<QII',b,r+4+48*i+24)
            mem.append((start,size,rva))
    return b,mods,mem,code,addr,info[:np],regs


def where(mods,a):
    for base,size,name in mods:
        if base<=a<base+size:
            return '%s+%X'%(name,a-base) if name.lower()!='falloutnv.exe' else 'FalloutNV %08X'%a


def frames(b,mods,mem,regs,limit=40):
    # Walk only addresses captured with the dump. A missing frame pointer
    # (including compiler frame omission) ends the walk, with no guessed links.
    stack=regs['esp']
    frame=regs['ebp']
    for _ in range(limit):
        if frame%4 or not stack<=frame<stack+1024*1024:break
        offset=next((pos+frame-start for start,size,pos in mem
                     if start<=frame and frame+8<=start+size),None)
        if offset is None or offset+8>len(b):break
        previous,address=struct.unpack_from('<II',b,offset)
        caller=where(mods,address)
        if not caller:break
        yield frame-stack,caller
        if previous<frame+8:break
        frame=previous


def main():
    n=int((sys.argv[1:] or ['1'])[0])
    found=sorted(DUMPS.glob('TTWVR-crash-*.dmp'),key=lambda p:p.stat().st_mtime)[-n:]
    if not found:raise SystemExit('No TTWVR crash dumps available')
    for p in found:
        b,mods,mem,code,addr,info,regs=read(p)
        print(time.strftime('%d %H:%M:%S',time.localtime(p.stat().st_mtime)),p.name,'%08X at %s'%(code,where(mods,addr) or '%08X'%addr),['%X'%i for i in info])
        if '--frames' in sys.argv:
            for offset,caller in frames(b,mods,mem,regs):print('  fp+%04X'%offset,caller)
    if '--frames' in sys.argv:return
    print(' '.join('%s=%08X'%i for i in regs.items()))
    esp=regs['esp']
    shown=0
    for start,size,rva in mem:
        if start<=esp<start+size:
            for a in range(esp,min(start+size,esp+0x3000),4):
                v=struct.unpack_from('<I',b,rva+a-start)[0]
                w=where(mods,v)
                if w and shown<int((sys.argv[2:] or ['60'])[0]):
                    print('  +%04X %s'%(a-esp,w))
                    shown+=1
            break


if __name__=='__main__':
    main()
