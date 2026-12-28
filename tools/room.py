"""How much of the game's 4 GB is left. Only reads, so it is safe beside a headset session.

  python -B tools/room.py watch work/room.csv     every 2 s until the game closes
  python -B tools/room.py now                     one line, and what is using the space
  python -B tools/room.py card                    graphics memory in use, and by which programs

The game is a 32-bit program. When the largest free piece falls under 64 MB the
graphics layer cannot get its next buffer and the game goes down.
"""
import ctypes as c
from ctypes import wintypes as w
import collections, csv, os, subprocess, sys, time

K=c.WinDLL('kernel32',use_last_error=True)
P=c.WinDLL('psapi')


class Info(c.Structure):
    _fields_=[('base',c.c_uint64),('alloc',c.c_uint64),('aprot',w.DWORD),('part',w.DWORD),('size',c.c_uint64),('state',w.DWORD),('prot',w.DWORD),('type',w.DWORD),('pad',w.DWORD)]


K.OpenProcess.restype=w.HANDLE
K.VirtualQueryEx.argtypes=[w.HANDLE,c.c_void_p,c.POINTER(Info),c.c_size_t]
K.VirtualQueryEx.restype=c.c_size_t
P.GetMappedFileNameW.argtypes=[w.HANDLE,c.c_void_p,w.LPWSTR,w.DWORD]


def find():
    out=subprocess.run(['tasklist','/fo','csv','/nh','/fi','imagename eq FalloutNV.exe'],capture_output=True,text=True).stdout
    rows=[r for r in csv.reader(out.splitlines()) if len(r)>1 and r[0].lower()=='falloutnv.exe']
    return int(rows[0][1]) if rows else None


def look(h,detail=False):
    at=0
    m=Info()
    free=[]
    use=collections.Counter()
    blocks={}
    while at<0xFFFF0000 and K.VirtualQueryEx(h,at,c.byref(m),c.sizeof(m)):
        if m.state==0x10000:
            free.append(min(m.size,0xFFFF0000-at))
        else:
            kind={0x1000000:'image',0x40000:'mapped',0x20000:'private'}.get(m.type,'?')
            use[kind]+=m.size
            if m.state==0x2000:
                use['reserved']+=m.size
            if detail:
                b=blocks.setdefault(m.alloc,[kind,0,0])
                b[1]+=m.size
                b[2]+=m.size if m.state==0x1000 else 0
        at=m.base+m.size
    if not free:
        return None
    MB=1<<20
    row=dict(free=sum(free)//MB,largest=max(free)//MB,over64=sum(f//(64*MB) for f in free),**{k:use[k]//MB for k in ('private','mapped','image','reserved')})
    return (row,blocks) if detail else row


K.ReadProcessMemory.argtypes=[w.HANDLE,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)]


def peek(h,at,size,used):
    """What a big block holds: how full, how varied, and its first words."""
    n=c.c_size_t()
    b=c.create_string_buffer(64)
    out=[]
    for k in range(9):
        if K.ReadProcessMemory(h,at+size*k//9//4096*4096,b,64,c.byref(n)) and n.value:
            out.append(b.raw[:n.value])
    alive=sum(1 for x in out if any(x))
    first=out[0][:16].hex() if out else 'unreadable'
    return '%x %d/%d MB, %d of %d samples in use, %s'%(at,used>>20,size>>20,alive,len(out),first)


class Card:
    """Graphics memory in MB: what the whole card has in use, and the game's share on the card and spilled off it."""

    class Item(c.Structure):
        _fields_=[('name',w.LPWSTR),('status',w.DWORD),('pad',w.DWORD),('value',c.c_double)]

    def __init__(self):
        self.pdh=c.WinDLL('pdh')
        self.q=c.c_void_p()
        self.pdh.PdhOpenQueryW(None,0,c.byref(self.q))
        self.kinds={}
        for k,path in (('used','GPU Adapter Memory(*)\\Dedicated Usage'),('on','GPU Process Memory(*)\\Dedicated Usage'),('spilled','GPU Process Memory(*)\\Shared Usage')):
            n=c.c_void_p()
            if self.pdh.PdhAddEnglishCounterW(self.q,'\\'+path,None,c.byref(n))==0:
                self.kinds[k]=n

    def items(self,n):
        size,count=w.DWORD(0),w.DWORD(0)
        self.pdh.PdhGetFormattedCounterArrayW(n,0x200,c.byref(size),c.byref(count),None)
        if not size.value:
            return []
        b=c.create_string_buffer(size.value)
        if self.pdh.PdhGetFormattedCounterArrayW(n,0x200,c.byref(size),c.byref(count),b):
            return []
        return [(x.name.lower(),x.value/1048576) for x in c.cast(b,c.POINTER(self.Item))[:count.value]]

    def now(self,pid):
        self.pdh.PdhCollectQueryData(self.q)
        d={k:self.items(n) for k,n in self.kinds.items()}
        mine='pid_%d_'%pid
        return dict(card=round(max([v for _,v in d.get('used',[])] or [0])),game_card=round(sum(v for k,v in d.get('on',[]) if k.startswith(mine))),game_spilled=round(sum(v for k,v in d.get('spilled',[]) if k.startswith(mine))))

    def others(self,pid):
        """The biggest users besides the game, so a crowded card can be explained later."""
        self.pdh.PdhCollectQueryData(self.q)
        return sorted(((round(v),int(k.split('_')[1])) for k,v in self.items(self.kinds['on']) if v>250 and not k.startswith('pid_%d_'%pid)),reverse=True)


def table(h):
    found=look(h,True)
    if not found:
        return
    row,blocks=found
    yield str(row)
    sizes=collections.Counter()
    n=collections.Counter()
    for a,(kind,size,used) in blocks.items():
        key=kind+' %d MB'%(size>>20) if size>=8<<20 else kind+' small'
        if kind=='image' and size>=8<<20:
            s=c.create_unicode_buffer(400)
            P.GetMappedFileNameW(h,a,s,400)
            key='image '+os.path.basename(s.value)
        sizes[key]+=size
        n[key]+=1
    for a,(kind,size,used) in sorted(blocks.items()):
        if kind=='private' and 14<<20<=size<140<<20:
            yield '    '+peek(h,a,size,used)
    for k,v in sizes.most_common(28):
        yield '%6d MB  x%-5d %s'%(v>>20,n[k],k)


def main():
    verb,*args=sys.argv[1:] or ['now']
    pid=find()
    for _ in range(600 if verb=='watch' else 0):
        if pid:
            break
        time.sleep(1)
        pid=find()
    if verb=='card':
        k=Card()
        print(k.now(pid or 0)['card'],k.others(pid or 0))
        return
    if not pid:
        raise SystemExit('The game is not running')
    h=K.OpenProcess(0x410,False,pid)
    if not h:
        raise SystemExit('Cannot look at the game')
    if verb=='now':
        for line in table(h):
            print(line)
        return
    path=args[0]
    t0=time.time()
    low=None
    said=-30
    card=Card()
    with open(path,'w',newline='') as f:
        out=None
        while True:
            row=look(h)
            if not row:
                break
            row={'clock':time.strftime('%H:%M:%S'),'s':round(time.time()-t0),**row,**card.now(pid)}
            if out is None:
                out=csv.DictWriter(f,row)
                out.writeheader()
            out.writerow(row)
            f.flush()
            if row['s']>20 and (low is None or row['largest']<low['largest']):
                low=row
            if row['s']-said>=30:
                said=row['s']
                with open(os.path.splitext(path)[0]+'.txt','a') as g:
                    g.write('\n== '+row['clock']+' card '+str(row['card'])+' MB, others '+str(card.others(pid))+'\n'+'\n'.join(table(h))+'\n')
            code=w.DWORD()
            K.GetExitCodeProcess(h,c.byref(code))
            if code.value!=259:
                break
            time.sleep(2)
    print('Tightest',low)


if __name__=='__main__':
    main()
