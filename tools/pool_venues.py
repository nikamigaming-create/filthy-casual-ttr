'''Read-only survey of actual pool placements from an installed MO2 profile.'''
from pathlib import Path
import argparse, json, math, mmap, re, struct, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from wastes.plugin_records import records, fields, body

def txt(v):
    return v.rstrip(b'\0').decode('cp1252', errors='replace')

def inputs(mo2, profile, data):
    folder = mo2/'profiles'/profile
    def lines(file):
        return [s.strip() for s in (folder/file).read_text(encoding='utf-8-sig').splitlines()
                if s.strip() and not s.strip().startswith('#')]
    roots = [mo2/'overwrite']+[mo2/'mods'/s[1:] for s in lines('modlist.txt') if s.startswith('+')]+[data]
    for name in lines('plugins.txt'):
        match=next((r/name for r in roots if (r/name).is_file()),None)
        if match is None:
            raise FileNotFoundError(name)
        yield match

def uid(v):
    return struct.unpack_from('<I',v)[0]

def plugin(src, tops):
    with src.open('rb') as fh, mmap.mmap(fh.fileno(),0,access=mmap.ACCESS_READ) as mm:
        items=records(mm,tops=tops)
        header=next(items)
        if header[0]!=b'TES4':
            raise ValueError(src.name)
        masters=[txt(v).lower() for k,v in fields(body(mm,*header[2:5])) if k==b'MAST']+[src.name.lower()]
        def form(fid):
            if fid>>24 >= len(masters):
                print(src.name,hex(fid),len(masters),file=sys.stderr)
                return ('invalid',fid)
            return masters[fid>>24], fid&0xffffff
        for tag,fid,flags,start,size,groups in items:
            yield tag,form(fid),flags,groups,form,(mm,flags,start,size)

def survey(paths):
    bases, cells, worlds, tables = {}, {}, {}, {}
    for src in paths:
        for tag,key,flags,parents,form,raw in plugin(src,(b'STAT',b'ACTI',b'MSTT',b'FURN',b'CONT')):
            bases.pop(key,None)
            if flags&32:
                continue
            d=dict(fields(body(*raw)))
            name=' '.join(txt(d.get(k,b'')) for k in (b'EDID',b'FULL',b'MODL'))
            if re.search(r'pool[\s_-]*table|billiard[\s_-]*table|table[\s_-]*pool',name,re.I) or key in [('pool table minigame.esp',0xe0d),('pool table minigame.esp',0xe0e)]:
                bases[key]=name.strip()
    for src in paths:
        for tag,key,flags,parents,form,raw in plugin(src,(b'CELL',b'WRLD')):
            if tag==b'REFR':
                tables.pop(key,None)
                if flags&32:
                    continue
                d={}
                for k,v in fields(body(*raw)):
                    if k==b'NAME' and form(uid(v)) not in bases:
                        break
                    d[k]=v
                else:
                    if b'NAME' not in d:
                        continue
                    base=form(uid(d[b'NAME']))
                    parent={i:form(uid(v)) for i,v in parents if i in (1,6)}
                    point=struct.unpack_from('<6f',d[b'DATA']) if b'DATA' in d else ()
                    tables[key]=dict(id=key,plugin=src.name,base=base,cell=parent.get(6),world=parent.get(1),
                        initialOff=bool(flags&0x800),conditional=b'XESP' in d,
                        scale=round(struct.unpack_from('<f',d.get(b'XSCL',struct.pack('<f',1)))[0],4),
                        pos=[round(x,2) for x in point[:3]],rotation=[round(math.degrees(x),2) for x in point[3:]])
            elif tag in (b'CELL',b'WRLD'):
                db = cells if tag==b'CELL' else worlds
                if flags&32:
                    db.pop(key,None)
                    continue
                d=dict(fields(body(*raw)))
                db[key]=[txt(d.get(k,b'')) for k in (b'EDID',b'FULL')]
    def row(t):
        return dict(t,asset=bases[t['base']],room=cells.get(t['cell'],['','']),area=worlds.get(t['world'],['','']))
    return dict(plugins=[s.name for s in paths],assets=list(bases.items()),tables=list(map(row,tables.values())),
        venues=[(k,v) for k,v in cells.items() if re.search(r'(bar$|bar0\d$|saloon|moriarty|atomicwrangler|megaton|muddy rudder|muddyRudder|the tops|gomorrah|tavern|UltraLuxe)'," ".join(v),re.I)])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mo2',type=Path,default=Path(r'D:\TTWVR\Filthy Flashlight'))
    parser.add_argument('--profile',default='FC Core Plus 1.3')
    parser.add_argument('--data',type=Path,default=Path(r'D:\SteamLibrary\steamapps\common\Fallout New Vegas\Data'))
    args=parser.parse_args()
    print(json.dumps(survey(list(inputs(args.mo2,args.profile,args.data))),ensure_ascii=True))

if __name__=='__main__':
    main()
