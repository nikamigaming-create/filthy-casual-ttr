'''Private local recipe. Build with owned masters, preserving each winning CELL's
lighting, ownership and music. Never copy an adjacent reference, AI or navmesh.
'''
import math
from collections import defaultdict
import struct
from pool_venues import plugin,fields,body,uid,txt
from . import clearance
from .catalog import MASTERS,BASE,KIT,ESP,HERE,check,rows

MAST=(*MASTERS.values(),BASE,KIT)
PREFIX=len(MAST)<<24
STAGING=0x920
BALLS=0x940
def u(n):return struct.pack('<I',n)
def z(s):return s.encode('cp1252')+b'\0'
def sub(tag,payload):return tag+struct.pack('<H',len(payload))+payload
def pack(fields):return b''.join(sub(k,v) for k,v in fields)
def rec(tag,i,data,flags=0):return struct.pack('<4sIIIIHH',tag,len(data),flags,i,0,15,0)+data
def group(label,kind,items):
    return struct.pack('<4sI4siHHHH',b'GRUP',24+len(items),u(label) if isinstance(label,int) else label,kind,0,0,0,0)+items

def owned_cue(master):
    for tag,key,flags,_,_,raw in plugin(master,(b'WEAP',)):
        if key!=('falloutnv.esm',0x4346):continue
        original=list(fields(body(*raw)))
        data=dict(original)
        check(tag==b'WEAP' and not flags and len(data)==len(original) and
              txt(data[b'FULL'])=='Pool Cue' and len(data[b'DATA'])==15 and len(data[b'DNAM'])==204,
              'Unrecognized melee template')
        return original
    raise ValueError('Missing owned cue record')

def weapon(person,source):
    stake=person.reward()
    stats=bytearray(dict(source)[b'DATA'])
    struct.pack_into('<H',stats,12,stake['damage'])
    changes={b'EDID':z(f'FCTourCue{person.number:03}'),b'FULL':z(stake['cue']),b'DATA':bytes(stats)}
    return rec(b'WEAP',PREFIX+stake['form'],pack((k,changes.get(k,v)) for k,v in source))

def owned_id(pair):
    name,local=pair
    return (tuple(n.lower() for n in MAST).index(name)<<24)+local

def owned_rooms(paths,rooms):
    names={r.cell:r for r in rooms.values() if r.enabled and r.origin!='Mojave'}
    expected={('fallout3.esm',t):r for r in names.values() if r.origin=='Repair' for t in r.tables}
    matched={}
    existing={}
    # LNAM is a lighting inheritance bitfield, not a link.
    links={b'LTMP',b'XCAS',b'XCMO',b'XCIM',b'XOWN',b'XEZN',b'XCWT'}
    plain={b'EDID',b'FULL',b'DATA',b'XCLL',b'LNAM',b'XCLW',b'XNAM'}
    for p in paths:
        if p.name.lower()==ESP.lower():continue
        for tag,key,flags,parents,form,raw in plugin(p,(b'CELL',b'WRLD')):
            if tag==b'CELL':
                data=list(fields(body(*raw)))
                name=txt(dict(data).get(b'EDID',b''))
                if name not in names:continue
                r=names[name]
                check(not flags&~0x80000 and dict(data)[b'DATA'][0]&1 and
                      all(k in plain or k in links and len(v)==4 for k,v in data),'Unsupported CELL '+name)
                def remap(k,v):
                    if k in links and uid(v):return u(owned_id(form(uid(v))))
                    return v
                fid=owned_id(key)
                check(r.stop not in matched or matched[r.stop][0]==fid,'Ambiguous cell '+name)
                matched[r.stop]=(fid,rec(b'CELL',fid,pack((k,remap(k,v)) for k,v in data)))
            elif tag==b'REFR' and key in expected:
                r=expected[key]
                data=list(fields(body(*raw)))
                check(flags==0 and [k for k,v in data]==[b'NAME',b'DATA'] and len(data[1][1])==24,
                      'Existing table changed '+r.title)
                base=owned_id(form(uid(data[0][1])))
                check(base in (0x2b413,0x2c5f8),'Unexpected table base')
                parent,=[owned_id(form(uid(v))) for i,v in parents if i==6]
                existing[owned_id(key)]=(parent,rec(b'REFR',owned_id(key),
                    sub(b'NAME',u(0x02000e0e if base==0x2b413 else 0x02000e0d))+sub(*data[1])))
    check(set(matched)=={r.stop for r in names.values()} and len(existing)==len(expected),'Missing CELL or table')
    return matched,existing

def table(r,site):
    x,y,elevation,yaw,size=map(float,[site[k] for k in ('x','y','z','yaw','scale')])
    check(all(math.isfinite(v) and abs(v)<100000 for v in (x,y,elevation,yaw)) and .75<=size<=1,r.title)
    data=sub(b'EDID',z(f'FCTourTable{r.number:02d}'))+sub(b'NAME',u(0x02000e0e))
    if size!=1:data+=sub(b'XSCL',struct.pack('<f',size))
    data+=sub(b'DATA',struct.pack('<6f',x,y,elevation,0,0,math.radians(yaw)))
    return rec(b'REFR',PREFIX+r.tables[0],data,0x400)

def footprint(r,site):
    x,y,elevation,yaw,size=map(float,[site[k] for k in ('x','y','z','yaw','scale')])
    # Occupy the apron and legs only. The existing felt and rails still own
    # the cue contact surface. All sites were measured from this floor.
    check(0x1000+r.number==r.tables[0] and 0<r.number<256,'Unrecognized new table')
    data=sub(b'NAME',u(PREFIX+clearance.SHAPE))
    if size!=1:data+=sub(b'XSCL',struct.pack('<f',size))
    data+=sub(b'DATA',struct.pack('<6f',x,y,elevation-5*size,0,0,math.radians(yaw)))
    return rec(b'REFR',PREFIX+clearance.START+r.number,data,0x400)

def build(paths,rooms,people):
    source=owned_cue(next(p for p in paths if p.name.lower()=='falloutnv.esm'))
    weapons=group(b'WEAP',0,b''.join(weapon(r,source) for r in people if r.number>1))
    obnd=sub(b'OBND',struct.pack('<6h',*[-i for i in clearance.HALF],*clearance.HALF))
    block=sub(b'EDID',z('FCTourFootprint'))+obnd+sub(b'MODL',z(clearance.MODEL))
    stat=group(b'STAT',0,rec(b'STAT',PREFIX+clearance.SHAPE,block,clearance.OBSTACLE))
    meta,existing=owned_rooms(paths,rooms)
    sites={p['stop']:p for p in rows('sites.psv')}
    blocks=defaultdict(lambda:defaultdict(list))
    # HEDR counts both GRUP and records, excluding TES4.
    count=len(people)+2  # The obstacle STAT and its group.
    def place(fid,cell,objects,kind,n):
        nonlocal count
        data=cell+group(fid,6,group(fid,kind,objects))
        blocks[fid%0x1000000%10][(fid%0x1000000//10)%10].append(data)
        count+=3+n
    for key,(fid,cell) in meta.items():
        r=rooms[key]
        if r.origin=='Repair':
            parts=[]
            for t in r.tables:
                parent,raw=existing[0x01000000+t]
                check(fid==parent,'Changed table room')
                parts.append(raw)
            place(fid,cell,b''.join(parts),9,len(parts))
        else:
            place(fid,cell,table(r,sites[key])+footprint(r,sites[key]),8,2)
    # These are our own travelling references to the installed equipment.
    # Never move the saloon's sixteen balls or take anything from inventories.
    ident=PREFIX+STAGING
    stock=rec(b'CELL',ident,sub(b'EDID',z('FCTourEquipmentRoom'))+sub(b'DATA',b'\1'))
    balls=b''
    for i in range(16):
        b=sub(b'EDID',z(f'FCTourBall{i:02d}'))+sub(b'NAME',u(0x03000810+i))+sub(b'XOWN',u(7))
        b+=sub(b'DATA',struct.pack('<6f',i*50,0,120,0,0,0))
        balls+=rec(b'REFR',PREFIX+BALLS+i,b,0xc00)
    place(ident,stock,balls,8,16)
    data=b''
    for k,subs in sorted(blocks.items()):
        data+=group(k,2,b''.join(group(j,3,b''.join(p)) for j,p in sorted(subs.items())))
        count+=1+len(subs)
    count+=1
    header=sub(b'HEDR',struct.pack('<fII',1.34,count,0x1200))+sub(b'CNAM',z('Filthy Casuals'))
    for name in MAST:header+=sub(b'MAST',z(name))+sub(b'DATA',bytes(8))
    return rec(b'TES4',0,header)+stat+weapons+group(b'CELL',0,data)
