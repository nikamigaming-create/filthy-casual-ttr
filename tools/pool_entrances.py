'''Read-only entrance survey. Pair each interior load door with the approach side.'''
from collections import defaultdict
import json
from pathlib import Path
import math
import struct
from pool_venues import inputs,plugin,fields,body,uid,txt

def survey(paths):
    doors={}
    labels={}
    for src in paths:
        for tag,key,flags,parents,form,raw in plugin(src,(b'WRLD',b'CELL')):
            if tag in (b'WRLD',b'CELL'):
                data=dict(fields(body(*raw)))
                labels[key]=[txt(data.get(t,b'')) for t in (b'EDID',b'FULL')]
            if tag!=b'REFR':continue
            doors.pop(key,None)
            if flags&32:continue
            payload=body(*raw)
            if b'XTEL' not in payload:continue
            d=dict(fields(payload))
            if b'XTEL' not in d or len(d[b'XTEL'])<28 or b'DATA' not in d:continue
            parent={i:form(uid(v)) for i,v in parents if i in (1,6)}
            def pose(data,offset):
                v=struct.unpack_from('<6f',data,offset)
                return [round(f,3) for f in v[:3]]+[round(math.degrees(f),2) for f in v[3:]]
            doors[key]=dict(ref=key,world=parent.get(1),cell=parent.get(6),
                            pos=pose(d[b'DATA'],0),to=form(uid(d[b'XTEL'])),landing=pose(d[b'XTEL'],4),
                            disabled=bool(flags&0x800),conditional=b'XESP' in d)
    cells=defaultdict(list)
    for door in doors.values():
        other=doors.get(door['to'])
        if not other or other['to']!=door['ref'] or other['disabled'] or door['disabled']:continue
        origin=labels.get(door['world'] or door['cell'])
        target=labels.get(other['world'] or other['cell'])
        if not origin or not target or not origin[0] or origin==target:continue
        cells[origin[0]].append(dict(origin=origin,approach=target,inside=door['ref'],outside=other['ref'],
            door=other['pos'],arrival=door['landing'],exit=door['pos'],entry=other['landing'],
            exterior=bool(other['world']),conditional=door['conditional'] or other['conditional']))
    return cells

if __name__=='__main__':
    data=survey(list(inputs(Path('D:/TTWVR/Filthy Flashlight'),'FC Core Plus 1.3',
                             Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data'))))
    out=Path('work/release-audit/doors.json').absolute()
    if out.resolve()!=out:raise ValueError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data))
    print(len(data),'areas',sum(map(len,data.values())),'paired approaches')
