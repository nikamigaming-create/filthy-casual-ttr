'''Build an optional, local MO2 overlay for a specific 1.3.1 Terminal installer.
Run with python -B tools/pool_tour.py, after pool-vr/build.cmd. No deployment.
The ESP is built from installed masters. Never post generated data to source control.
'''
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pool-vr'))
from tour import catalog,assets,scripts,clearance
from pool_venues import inputs,fields,body,txt,uid
from tour.catalog import check
from wastes.plugin_records import records

OUT=ROOT/'build/table-tour'
PATCH=OUT/'FC Table Tour - QA.zip'
DLL='NVSE/Plugins/FilthyCasualPool.dll'
INPUT='NVSE/Plugins/FilthyCasualPool/FilthyCasualPoolInput.dll'
MO2=Path('D:/TTWVR/Filthy Flashlight')
GAME=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data')
BASE=ROOT/'outputs/Filthy Casuals TTWVR 1.3.1 - Terminal.zip'
EVIDENCE=ROOT/'work/release-audit'
VR='08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'

def sha(b):return hashlib.sha256(b).hexdigest()
def payload(z):
    selected={}
    for n in z.namelist():
        if '/' not in n:continue
        _,name=n.split('/',1)
        if name in (catalog.KIT,catalog.STAKES,'Filthy Casual Pool.esp',DLL,scripts.ACTIVATE,'FCSaloonNine.esp') or name.startswith(scripts.UDF):
            check(name not in selected,'Duplicate installer entry '+name)
            selected[name]=z.read(n)
    for k in (DLL,scripts.ACTIVATE,catalog.STAKES,catalog.KIT,'FCSaloonNine.esp'):
        check(k in selected,'Missing dependency '+k)
    return selected

def verify_esp(data,stakes,rooms,people,template):
    weapons={}
    refs={}
    obstacles=[]
    count=0
    for raw,source in ((data,catalog.ESP),(stakes,catalog.STAKES)):
        masters=[]
        for tag,fid,flag,start,size,groups in records(raw,tops=(b'CELL',b'WEAP',b'STAT')):
            if tag==b'TES4':
                masters=[txt(v) for k,v in fields(body(raw,flag,start,size)) if k==b'MAST']
                if source==catalog.ESP:check(tuple(masters)==assets.MAST,'Unexpected masters')
                continue
            owner=(masters+[source])[fid>>24]
            key=owner,fid&0xffffff
            d=dict(fields(body(raw,flag,start,size)))
            if tag==b'STAT':
                check(key==(catalog.ESP,clearance.SHAPE) and txt(d[b'MODL'])==clearance.MODEL
                      and flag==clearance.OBSTACLE,'Unexpected cutter')
                obstacles.append(key)
            if tag==b'WEAP':
                check(owner==source and key not in weapons,'Overridden or duplicate weapon')
                weapons[key]=d
            if tag==b'REFR':
                check(key not in refs,'Duplicate reference')
                refs[key]=(flag,d)
    for r in people:
        for p in r.prizes:
            key=p['plugin'],p['form']
            d=weapons.pop(key)
            check(txt(d[b'FULL'])==p['cue'] and struct.unpack_from('<H',d[b'DATA'],12)[0]==p['damage'],
                  'Wrong prize for '+r.name)
            for tag,v in template:
                if tag in (b'FULL',b'EDID'):continue
                if tag==b'DATA':check(d[tag][:12]+d[tag][14:]==v[:12]+v[14:],r.name)
                else:check(d[tag]==v,('Handling or melee model changed',r.name,tag))
            count+=1
    check(not weapons,'Unlisted prizes')
    for i in range(16):
        flag,item=refs.pop((catalog.ESP,assets.BALLS+i))
        check(flag==0xc00 and uid(item[b'NAME'])==0x03000810+i and uid(item[b'XOWN'])==7,'Unsafe equipment')
    for room in rooms.values():
        if room.enabled and room.origin!='Mojave':
            for ref in room.tables:
                flag,table=refs.pop((room.source(),ref))
                check(uid(table[b'NAME']) in (0x02000e0d,0x02000e0e) and
                      flag==(0 if room.origin=='Repair' else 0x400),'Unexpected table override')
                if room.origin=='New':
                    flag,under=refs.pop((catalog.ESP,clearance.START+room.number))
                    position=struct.unpack('<6f',table[b'DATA'])
                    second=struct.unpack('<6f',under[b'DATA'])
                    scale=struct.unpack('<f',table.get(b'XSCL',struct.pack('<f',1)))[0]
                    check(flag==0x400 and uid(under[b'NAME'])==assets.PREFIX+clearance.SHAPE and
                          table.get(b'XSCL')==under.get(b'XSCL') and position[:2]==second[:2] and position[3:]==second[3:] and
                          abs(position[2]-second[2]-5*scale)<.005,'Misplaced obstacle')
    check(len(obstacles)==1 and not refs,'Unexpected references')
    return dict(weapons=count,equipment=16,stops=sum(r.enabled for r in rooms.values()),
                tables=sum(len(r.tables) for r in rooms.values() if r.enabled),
                candidates=len(people),listed=sum(rooms[a.stop].enabled for a in people))

def review(files,base,rooms,people,template):
    check(set(files)=={catalog.ESP,DLL,clearance.FILE}|set(scripts.generate(rooms,people,base)),'Unrecognized overlay')
    summary=verify_esp(files[catalog.ESP],base[catalog.STAKES],rooms,people,template)
    actual=files[DLL]
    check(actual[:2]==b'MZ' and actual[uid(actual[60:])+4:uid(actual[60:])+6]==b'L\x01' and
          b'Tour settlement gen=' in actual,'Build and test the 32-bit tour plugin first')
    check(files[clearance.FILE]==clearance.model(),'Obstacle asset')
    summary['obstacles']=sum(r.enabled and r.origin=='New' for r in rooms.values())
    summary['scripts']=len(files)-3
    return summary

def audit_schedules(paths,actors,people):
    # Validate every explicitly selected routine against the winning master
    # and that actor's PKID list. Refuse a replaced package or a reused ID.
    from pool_venues import plugin
    codes={3:3,5:13,6:14,8:16,12:36,13:37,14:35}
    lookup={tuple(a['ref']):tuple(a['base']) for a in actors}
    owners={lookup[(a.owner.lower(),a.reference)]:a.number for a in people}
    check(len(owners)==len(people),'Repeated base')
    known=list(catalog.rows('availability.psv'))
    ids={(r['owner'],int(r['package'],16)) for r in known}
    active={}
    plans={}
    for path in paths:
        for k,key,flags,group,form,raw in plugin(path,(b'NPC_',b'PACK')):
            if k==b'NPC_' and key in owners:
                active[owners[key]]=set() if flags&32 else {
                    form(uid(v)) for t,v in fields(body(*raw)) if t==b'PKID'}
            if k==b'PACK' and key in ids:
                if flags&32:
                    plans.pop(key,None)
                    continue
                d=dict(fields(body(*raw)))
                plans[key]=txt(d[b'EDID']),d[b'PKDT'][4]
    seen=set()
    for row in known:
        actor=int(row['number'])
        code=int(row['record'])
        key=row['owner'],int(row['package'],16)
        check(code in codes and int(row['action'])==codes[code] and plans.get(key)==(row['routine'],code)
              and key in active[actor] and (actor,key) not in seen,('Unknown activity',actor,key))
        seen.add((actor,key))
    check({n for n,key in seen}==set(range(4,len(people)+1)),'Incomplete local schedules')
    return len(known)

def build():
    rooms,people=catalog.read()
    check(OUT.resolve()==OUT and PATCH.resolve()==PATCH,'Unexpected destination')
    check(sha((MO2/'mods/TTWVR 1.3.1/NVSE/Plugins/TTWVR.dll').read_bytes())==VR,'Unknown host')
    paths=list(inputs(MO2,'FC Core Plus 1.3',GAME))
    check(all(x in [p.name.lower() for p in paths] for x in (catalog.BASE.lower(),catalog.KIT.lower())),'Missing pool mods')
    from pool_people import scan
    actors=scan()['actors']
    catalog.audit_records(people,actors)
    schedules=audit_schedules(paths,actors,people)
    with ZipFile(BASE) as z:base=payload(z)
    files=scripts.generate(rooms,people,base)
    files[catalog.ESP]=assets.build(paths,rooms,people)
    files[clearance.FILE]=clearance.model()
    dll=ROOT/'build/pool-vr/FilthyCasualPool.dll'
    for p in (ROOT/'pool-vr').rglob('*'):
        if p.suffix.lower() in ('.hpp','.inl','.cpp','.h','.cmd') and p.stat().st_mtime_ns>dll.stat().st_mtime_ns:
            raise RuntimeError('Run pool-vr/build.cmd for '+p.name)
    files[DLL]=dll.read_bytes()
    summary=review(files,base,rooms,people,assets.owned_cue(paths[0]))
    OUT.mkdir(exist_ok=True)
    candidate=PATCH.with_suffix('.tmp')
    check(candidate.resolve()==candidate and not candidate.exists(),'Existing staging file')
    try:
        with ZipFile(candidate,'x') as z:
            for name,data in sorted(files.items()):
                member=ZipInfo(name,date_time=(2026,1,1,0,0,0))
                member.compress_type=ZIP_DEFLATED
                z.writestr(member,data)
        with ZipFile(candidate) as z:
            check(z.testzip() is None and {name:z.read(name) for name in z.namelist()}==files,'Zip did not round trip')
        candidate.replace(PATCH)
    finally:
        candidate.unlink(missing_ok=True)
    receipt=dict(summary,schedules=schedules,archive=sha(PATCH.read_bytes()),base=sha(BASE.read_bytes()),host=VR,
                 files={k:sha(v) for k,v in files.items()},
                 locations=[r.stop for r in rooms.values() if r.enabled])
    record=PATCH.with_suffix('.json')
    check(record.resolve()==record,'Unexpected manifest')
    record.write_text(json.dumps(receipt,indent=2))
    print(summary,'sha256',receipt['archive'])

def stage(root,base):
    desired=os.environ.get('FC_TOUR_QA')
    powered=os.getenv('FC_TOUR_POWERED')=='1'
    selected=OUT/'FC Table Tour - Powered QA.zip' if powered else PATCH
    check(selected.resolve()==selected,'Wrong Tour directory')
    receipt=json.loads(selected.with_suffix('.json').read_text())
    extra=set()
    if powered:
        from tour import cues
        entries=cues.workshop(*catalog.read())
        extra={catalog.STAKES,INPUT,'textures/FilthyCasual/PrizeCues/foundry.dds',
               'textures/FilthyCasual/PrizeCues/foundry_n.dds'}
        extra.update('meshes/'+c.model.replace('\\','/') for c in entries)
        check(receipt['parent']==sha(PATCH.read_bytes()) and extra.issubset(receipt['files']),
              'Incomplete or stale custom cue package')
    check(desired and desired==receipt['archive']==sha(selected.read_bytes()) and receipt['host']==VR and
          sha(base.read_bytes())==receipt['base'],'Stale overlay')
    check(root==ROOT/'work/package-qa/mods/FC Private Playtest' and root.resolve()==root,'Use only the staged game')
    with ZipFile(base) as z:
        original=payload(z)
        if powered:original[INPUT]=z.read('Pool/'+INPUT)
    check(all((root/k).read_bytes()==b for k,b in original.items()),'Pool or Saloon Nine file mismatch')
    with ZipFile(selected) as z:
        check(sorted(z.namelist())==sorted(receipt['files']),'Archive entries')
        for n in z.namelist():
            p=root/n
            check(p.resolve()==p and p.is_relative_to(root) and ':' not in n and
                  (n in extra or n in (catalog.ESP,DLL,scripts.ACTIVATE,clearance.FILE) or n.startswith(scripts.UDF) and n.endswith('.txt')),
                  'Unsafe tour payload')
            check(not p.exists() or n in original,'Unrecognized file conflict')
            data=z.read(n)
            check(sha(data)==receipt['files'][n],'Checksum for '+n)
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
            check(sha(p.read_bytes())==receipt['files'][n],'Staging error')
    return catalog.ESP

if __name__=='__main__':
    build()
