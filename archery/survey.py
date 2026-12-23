"""Local design tool. Inspect grade and nearby objects before placing a range."""
from wastes.crosscountry.records import *
import json

CACHE=ROOT/'work/archery/site.json'

def survey():
    files=list(sources())
    cells={}
    rows={}
    grid={}
    names={}
    for src in files:
        if NV not in src.maps and 0 not in src.maps:continue
        types=tuple(t.encode() for t in 'STAT MSTT ACTI DOOR FURN FLOR CONT CREA NPC_ TREE'.split())
        for tag,i,fl,path,m,p,n in src.scan(types+(b'WRLD',)):
            if tag in types:
                f=dict(fields(body(m,fl,p,n)))
                names[i]=(text(f.get(b'EDID',b'')),U('<6h',f[b'OBND']) if len(f.get(b'OBND',b''))==12 else None)
                continue
            if len(path)<2 or path[1][0]!=1 or src.form(path[1][1])!=NV:continue
            if tag==b'CELL':
                d=dict(fields(body(m,fl,p,n)))
                if b'XCLC' in d:
                    cells[i]=U('<ii',d[b'XCLC'][:8])
            if tag in (b'REFR',b'ACHR',b'ACRE',b'LAND'):
                tile=cells.get(src.form(path[-1][1]))
                if tile and not (-20<=tile[0]<=-15 and -3<=tile[1]<=2):continue
                if tag!=b'LAND':
                    if fl&0x820:
                        rows.pop(i,None)
                        continue
                    d=dict(fields(body(m,fl,p,n)))
                    if b'DATA' not in d or b'NAME' not in d:continue
                    x,y,z,rx,ry,rz=U('<6f',d[b'DATA'])
                    if not (-81200<x<-63000 and -9300<y<10400):continue
                    rows[i]=(src.form(d[b'NAME']),round(x),round(y),round(z),round(math.degrees(rz)),U('<f',d.get(b'XSCL',P('<f',1)))[0])
                elif tile:
                    d=dict(fields(body(m,fl,p,n)))
                    if b'VHGT' not in d:continue
                    raw=d[b'VHGT']
                    yprev=U('<f',raw[:4])[0]
                    for r in range(33):
                        h=yprev
                        for c,delta in enumerate(U('<33b',raw[4+r*33:37+r*33])):
                            h+=delta
                            if not c:yprev=h
                            grid[tile[0]*32+c,tile[1]*32+r]=round(h*8)
    result=[[i,names.get(obj,('',))[0],*pose] for i,(obj,*pose) in rows.items()]
    data=dict(objects=result,terrain=[(*k,v) for k,v in grid.items()])
    CACHE.parent.mkdir(exist_ok=True,parents=True)
    CACHE.write_text(json.dumps(data,separators=(',',':')))
    return data

if __name__=='__main__':
    data=survey()
    print(len(data['objects']),'objects',len(data['terrain']),'height samples')
    print([p for p in data['objects'] if 'saloon' in p[1].lower()][:8])
