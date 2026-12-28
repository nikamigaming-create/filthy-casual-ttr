"""Optional replacement for the private Table Tour overlay.

Start from the locally rebuilt, verified Tour, preserving the player save's
form owners and IDs. Add a first-person static per weapon in that same file.
Never override the house cue. Never stage into an installed game or mod.
"""
from dataclasses import asdict
import json
import struct
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import pool_tour as base
from pool_tour import ROOT,OUT,VR,BASE,sha,check,DLL,fields,uid,txt
from tour import catalog,assets,cues
from tour.assets import u,sub,z,rec,group,pack
from wastes.plugin_records import records

TARGET=OUT/'FC Table Tour - Powered QA.zip'
PUBLIC=ROOT/'outputs/FC-Pool-Tour'
PREFIX='meshes/FilthyCasual/PrizeCues/'
TEXTURES=('textures/FilthyCasual/PrizeCues/foundry.dds','textures/FilthyCasual/PrizeCues/foundry_n.dds')
FILES={catalog.ESP:assets.PREFIX,catalog.STAKES:1<<24}
# The attachment origin is the grip. The extended world envelope runs from
# 13.66 behind the palm to 89.17 ahead, including the suspended pad.
BOUNDS=struct.pack('<6h',-3,-14,-3,3,90,3)


def program(data,source,rows):
    """Replace exactly one WEAP per reward and add a matching first-person model."""
    prefix=FILES[source]
    pool={c.form:c for c in rows if c.plugin==source}
    check(len(pool)==(3 if source==catalog.STAKES else 83),source)
    statics={}
    seen=set()
    first=24+uid(data[4:8])
    check(data[:4]==b'TES4' and first<len(data),source)
    blocks=[]
    while first<len(data):
        check(data[first:first+4]==b'GRUP' and uid(data[first+12:first+16])==0,source)
        stop=first+uid(data[first+4:first+8])
        check(first+24<=stop<=len(data),source)
        block=data[first:stop]
        name=block[8:12]
        if name==b'WEAP':
            items=[]
            offset=24
            while offset<len(block):
                tag,n,flags,form=struct.unpack_from('<4s3I',block,offset)
                idx=form&0xffffff
                check(tag==b'WEAP' and idx in pool and not flags and form==prefix+idx and idx not in seen,'Expected owned prize')
                seen.add(idx)
                old=list(fields(block[offset+24:offset+24+n]))
                m=dict(old)
                c=pool[idx]
                check(txt(m[b'FULL'])==c.name and len(m[b'CRDT'])==16 and len(m[b'DATA'])==15 and
                      struct.unpack_from('<H',m[b'DATA'],12)[0]==c.base and uid(m[b'WNAM'])==0x280b5,c.name)
                stat=prefix+c.stat
                updates={b'MODL':z(c.model),b'WNAM':u(stat),b'OBND':BOUNDS,
                         b'DATA':m[b'DATA'][:12]+struct.pack('<H',c.damage)+m[b'DATA'][14:],
                         b'CRDT':struct.pack('<H',c.critical)+m[b'CRDT'][2:]}
                # Never carry the source model's obsolete texture hashes.
                items.append(rec(b'WEAP',form,pack((k,updates.get(k,v)) for k,v in old if k!=b'MODT')))
                statics[stat]=rec(b'STAT',stat,sub(b'EDID',z('FCFirstPrize'+c.number))+
                                  sub(b'OBND',updates[b'OBND'])+sub(b'MODL',updates[b'MODL']))
                offset+=24+n
            check(offset==len(block),'Truncated weapon group')
            block=group(name,0,b''.join(items))
        blocks.append((name,block))
        first=stop
    check(seen==set(pool) and len(statics)==len(pool),'Inventory hole')
    new=b''.join(statics[k] for k in sorted(statics))
    positions=[i for i,(k,_) in enumerate(blocks) if k==b'STAT']
    check(len(positions)<=1,'Multiple STAT groups')
    if positions:
        i=positions[0]
        blocks[i]=(b'STAT',group(b'STAT',0,blocks[i][1][24:]+new))
    else:
        blocks.insert(0,(b'STAT',group(b'STAT',0,new)))
    header=bytearray(data[:24+uid(data[4:8])])
    check(header[24:30]==b'HEDR\x0c\x00' and uid(header[38:42])<=0x1300,'Unexpected header')
    struct.pack_into('<II',header,34,uid(header[34:38])+len(pool)+int(not positions),0x1400)
    result=bytes(header)+b''.join(b for _,b in blocks)
    audit(source,data,result,pool)
    return result


def audit(source,old,new,pool):
    prefix=FILES[source]
    def unpack(raw):
        data={}
        for typ,form,flag,start,size,_ in records(raw,tops=(b'WEAP',b'STAT',b'CELL',b'GLOB')):
            k=(typ,form)
            check(k not in data,'Duplicate record')
            data[k]=flag,raw[start:start+size]
        return data
    original=unpack(old)
    fresh=unpack(new)
    check(len(original)+len(pool)==len(fresh),'Changed unrelated records')
    for key,(flag,blob) in original.items():
        tag,form=key
        f,b=fresh.pop(key)
        check(f==flag,'Changed flags')
        if tag==b'TES4':
            check(b[:10]+b[18:]==blob[:10]+blob[18:],'Changed master list')
        elif tag!=b'WEAP':check(b==blob,('Unrelated data changed',key))
        else:
            c=pool[form&0xffffff]
            m=dict(fields(b))
            prev=dict(fields(blob))
            check(set(m)==set(prev)-{b'MODT'} and txt(m[b'MODL'])==c.model and m[b'OBND']==BOUNDS,'Unapproved field')
            for k in m:
                if k not in (b'OBND',b'MODL',b'WNAM',b'DATA',b'CRDT'):check(m[k]==prev[k],k)
            check(m[b'DATA'][:12]+m[b'DATA'][14:]==prev[b'DATA'][:12]+prev[b'DATA'][14:] and
                  struct.unpack_from('<H',m[b'DATA'],12)[0]==c.damage and m[b'CRDT'][2:]==prev[b'CRDT'][2:] and
                  struct.unpack_from('<H',m[b'CRDT'])[0]==c.critical,c.name)
            check(uid(m[b'WNAM'])==prefix+c.stat,'First person link')
    for c in pool.values():
        flag,b=fresh.pop((b'STAT',prefix+c.stat))
        check(not flag and txt(dict(fields(b))[b'MODL'])==c.model and
              dict(fields(b))[b'OBND']==BOUNDS,'Unexpected first person static')
    check(not fresh,'Extra records')


def src_hash():
    return sha(b''.join((ROOT/'pool-vr/tour'/n).read_bytes() for n in (
        'prize_mesh.py','cues.py','catalog.py','opponents.psv','rooms.psv')))


def models(items):
    # Reuse only the same validated serials from a complete previous local
    # build. A DLL iteration must not generate 86 identical meshes again.
    if TARGET.exists() and TARGET.with_suffix('.json').exists():
        receipt=json.loads(TARGET.with_suffix('.json').read_text())
        if receipt.get('art')==src_hash() and sha(TARGET.read_bytes())==receipt['archive']:
            with ZipFile(TARGET) as z:
                blob={f:z.read(f) for f in [*TEXTURES,*['meshes/'+c.model.replace('\\','/') for c in items]]}
            if all(sha(s)==receipt['files'][path] for path,s in blob.items()):
                return blob,receipt['triangles']
    from tour import prize_mesh
    files=prize_mesh.sheets(items)
    triangles={}
    for c in items:
        name,data,count=prize_mesh.build_one(c)
        check(name not in files,'Duplicate mesh')
        triangles[c.number]=count
        files[name]=data
        if c.serial%10==0:print('Built and parsed',c.serial,'of',len(items),flush=True)
    return files,triangles


def build():
    check(sha((base.MO2/'mods/TTWVR 1.3.1/NVSE/Plugins/TTWVR.dll').read_bytes())==VR,'Unknown TTWVR')
    check(OUT.resolve()==OUT and TARGET.resolve()==TARGET,'Not the local build slot')
    stock=json.loads(base.PATCH.with_suffix('.json').read_text())
    check(sha(base.PATCH.read_bytes())==stock['archive'] and stock['host']==VR and
          sha(BASE.read_bytes())==stock['base'],'Rebuild Table Tour')
    with ZipFile(base.PATCH) as z:
        files={k:z.read(k) for k in z.namelist()}
    check({k:sha(b) for k,b in files.items()}==stock['files'],'Stale Tour')
    with ZipFile(BASE) as z:files[catalog.STAKES]=base.payload(z)[catalog.STAKES]
    items=cues.workshop(*catalog.read())
    for name in FILES:files[name]=program(files[name],name,items)
    dll=ROOT/'build/pool-vr/FilthyCasualPool.dll'
    for p in (ROOT/'pool-vr').rglob('*'):
        if p.suffix.lower() in ('.hpp','.inl','.cpp','.h','.cmd') and p.stat().st_mtime_ns>dll.stat().st_mtime_ns:
            raise RuntimeError('Build pool-vr/build.cmd first for '+p.name)
    raw=dll.read_bytes()
    check(raw[:2]==b'MZ' and raw[uid(raw[60:])+4:uid(raw[60:])+6]==b'L\x01' and
          all(t in raw for t in (b'FC_PrizeLive',b'FC_Slide%d',b'FC_Lock',b'_FC_CueGuard',b'Tour settlement gen=')),'Unknown cue runtime')
    files[DLL]=raw
    layer=(dll.parent/'FilthyCasualPoolInput.dll')
    check(layer.stat().st_mtime_ns>=(ROOT/'pool-vr/input_layer.cpp').stat().st_mtime_ns,'Rebuild the pool input layer')
    buf=layer.read_bytes()
    check(buf[:2]==b'MZ' and buf[uid(buf[60:])+4:uid(buf[60:])+6]==b'L\x01' and b'FC_PoolInput' in buf,'Layer mismatch')
    files[base.INPUT]=buf
    mesh,triangles=models(items)
    check(len(mesh)==len(items)+2 and len(set(sha(b)for b in mesh.values()))==len(mesh),'Duplicate assets')
    files.update(mesh)
    check(sum(map(len,files.values()))<64*1024**2,'Over budget')
    candidate=TARGET.with_suffix('.writing')
    check(candidate.resolve()==candidate and not candidate.exists(),'Blocked staging file')
    try:
        with ZipFile(candidate,'x') as z:
            for name,data in sorted(files.items()):
                member=ZipInfo(name,(2026,1,1,0,0,0))
                member.compress_type=ZIP_DEFLATED
                z.writestr(member,data)
        with ZipFile(candidate) as z:
            check(z.testzip() is None and {k:z.read(k) for k in z.namelist()}==files,'Zip mismatch')
        candidate.replace(TARGET)
    finally:
        candidate.unlink(missing_ok=True)
    manifest=dict(stock,parent=stock['archive'],archive=sha(TARGET.read_bytes()),art=src_hash(),
        files={k:sha(v) for k,v in files.items()},triangles=triangles,
        prizes=[dict(asdict(c),damage=c.damage,critical=c.critical,model=c.model) for c in items])
    check(TARGET.with_suffix('.json').resolve()==TARGET.with_suffix('.json'),'Unsafe manifest')
    TARGET.with_suffix('.json').write_text(json.dumps(manifest,indent=2))
    print('Verified',len(items),'cues and',len(files),'files',manifest['archive'],flush=True)


def verify_candidate():
    """Verify the exact QA archive without recompiling or modifying the base."""
    receipt=json.loads(TARGET.with_suffix('.json').read_bytes())
    parent=json.loads(base.PATCH.with_suffix('.json').read_bytes())
    check(TARGET.resolve()==TARGET and sha(TARGET.read_bytes())==receipt['archive'] and
          parent['archive']==receipt['parent']==sha(base.PATCH.read_bytes()) and
          parent['base']==receipt['base']==sha(BASE.read_bytes()) and
          receipt['host']==parent['host']==VR==sha((base.MO2/'mods/TTWVR 1.3.1/NVSE/Plugins/TTWVR.dll').read_bytes()),
          'Stale powered build')
    items=cues.workshop(*catalog.read())
    check(len(items)==86 and sum(bool(c.enabled) for c in items)==83 and receipt['art']==src_hash() and
          receipt['prizes']==[dict(asdict(c),damage=c.damage,critical=c.critical,model=c.model) for c in items],
          'Changed prize catalog')
    with ZipFile(TARGET) as q:
        check(q.testzip() is None,'Bad zip checksum')
        paths=q.namelist()
        check(len(paths)==len(set(k.casefold() for k in paths)) and
              all(k and ':' not in k and '\\' not in k and not set(k.split('/'))&{'','.','..'} for k in paths)
              and sum(i.file_size for i in q.infolist())<64*1024**2,'Unexpected members')
        files={k:q.read(k) for k in paths}
    mesh={*TEXTURES,*['meshes/'+c.model.replace('\\','/') for c in items]}
    check(len(mesh)==88 and len({sha(files[k])for k in mesh})==len(mesh) and
          set(files)==set(parent['files'])|mesh|{catalog.STAKES,base.INPUT,DLL} and
          {k:sha(v) for k,v in files.items()}==receipt['files'],'Wrong file set')
    with ZipFile(base.PATCH) as z:
        old={k:z.read(k) for k in z.namelist()}
    check({k:sha(v)for k,v in old.items()}==parent['files'],'Changed parent files')
    with ZipFile(BASE) as z:old[catalog.STAKES]=base.payload(z)[catalog.STAKES]
    for k,data in old.items():
        if k in FILES:audit(k,data,files[k],{c.form:c for c in items if c.plugin==k})
        elif k not in (DLL,base.INPUT):check(data==files[k],'Unexpected change '+k)
    for k in (DLL,base.INPUT):
        check(files[k]==(ROOT/'build/pool-vr'/k.rsplit('/',1)[-1]).read_bytes(),'Rebuilt binary '+k)
    return receipt


def publish():
    # Only the standalone QA slot. Never copy local third-party vehicle assets.
    receipt=verify_candidate()
    check(PUBLIC.resolve()==PUBLIC and PUBLIC.is_dir(),'QA output folder')
    for f in (TARGET,TARGET.with_suffix('.json')):
        dest=PUBLIC/f.name
        tmp=dest.with_suffix(dest.suffix+'.staging')
        check(dest.resolve()==dest and tmp.resolve()==tmp and not tmp.exists(),'Unexpected output '+str(dest))
        try:
            with tmp.open('xb')as out:out.write(f.read_bytes())
            check(tmp.read_bytes()==f.read_bytes(),'Short write')
            tmp.replace(dest)
        finally:tmp.unlink(missing_ok=True)
    check(sha((PUBLIC/TARGET.name).read_bytes())==receipt['archive'],'Output hash mismatch')
    print('Local powered playtest',receipt['archive'])


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    operation=parser.add_mutually_exclusive_group()
    operation.add_argument('--publish',action='store_true')
    operation.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    if args.publish:publish()
    elif args.verify:print(verify_candidate()['archive'])
    else:build()
