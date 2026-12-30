"""Visit the registry on an unmodified private save. No bypass for dangerous
ground, an unavailable prop or combat. Only the production offer counts.
Run --map once per bike build, then "field motorcycle survey <index>".
"""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'work/release-audit'
MAP=RAW/'roadside-lookup.json'
REG=ROOT/'build/vehicle-vr/roadside-local.json'
MOD=REG.with_suffix('')
SITES='NVSE/Plugins/FilthyField/RoadsideSites.txt'
GAS='(GetFormFromMod "UmDrivingVIIIb.esp" "000AE1")'


def need(ok,*msg):
    if not ok:raise RuntimeError(msg)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def read(f):
    need(f.resolve()==f and not f.is_symlink(),'Unsafe input',f.name)
    return json.loads(f.read_bytes())


def build_map():
    sys.path.insert(0,str(ROOT/'tools'))
    import roadside_bikes as rb
    from pool_venues import plugin,fields,body,uid,txt
    registration=read(REG)
    reg=MOD/SITES
    need(reg.resolve()==reg and sha(reg)==registration['files'][SITES],'Unverified local site list')
    addresses={}
    rows=[]
    for k,line in enumerate(reg.read_text().splitlines(),1):
        dc,id_,base,*at=line.split()
        master='fallout3.esm' if int(dc) else 'falloutnv.esm'
        key=(master,int(id_,16))
        need(key not in addresses,'Duplicate location')
        row=dict(index=k,ref=id_,master=master,base=base,xyz=list(map(float,at)))
        rows.append(row)
        addresses[key]=row
    worlds={}
    markers=collections.defaultdict(list)
    for src in (rb.MASTER,rb.DC):
        if not any(k[0]==src.name.lower() for k in addresses):continue
        for kind,key,flags,parents,form,raw in plugin(src,(b'WRLD',)):
            if kind==b'WRLD':
                d=dict(fields(body(*raw)))
                worlds[key]=txt(d.get(b'EDID',b''))
                continue
            if kind!=b'REFR' or flags & 0x20:continue
            payload=body(*raw)
            if key not in addresses and b'XMRK' not in payload:continue
            parent={i:form(uid(v)) for i,v in parents if i in (1,6)}
            world=parent.get(1)
            if world not in worlds:continue
            d=dict(fields(payload))
            if len(d.get(b'DATA',b''))<24:continue
            x,y,z,rx,ry,rz=struct.unpack_from('<6f',d[b'DATA'])
            if b'XMRK' in d and b'FULL' in d:
                label=txt(d[b'FULL']).strip()
                if label:markers[worlds[world]].append((x,y,label))
            if key not in addresses:continue
            row=addresses[key]
            need('world' not in row and math.dist((x,y,z),row['xyz'])<.02 and
                 uid(d[b'NAME'])==int(row['base'],16),'Different source prop',key)
            row.update(world=worlds[world],worldMaster=world[0],worldID=f'{world[1]:06X}',
                       angle=round(math.degrees(rz),3),cell=[math.floor(a/4096) for a in (x,y)])
    for row in rows:
        w=row['world']
        need(re.fullmatch(r'[a-zA-Z0-9_]+',w) and row['worldMaster'] in ('fallout3.esm','falloutnv.esm'),
             'Check world',row)
        x,y,z=row['xyz']
        places=sorted((math.hypot(x-a,y-b),name) for a,b,name in markers[w])
        if places:
            distance,name=places[0]
            row.update(nearest=name,distance=round(distance))
    need(MAP.resolve()==MAP and RAW.resolve()==RAW and len(rows)==len(addresses),'Map path or count')
    data={'bikes':sha(REG),'sites':rows}
    MAP.write_text(json.dumps(data,indent=2),encoding='utf8')
    print(len(rows),'parked bikes',dict(collections.Counter(r['world'] for r in rows)))
    return data


def inspect(q,mark,index,neutral,crouch):
    data=read(MAP)
    live=read(ROOT/'work/package-qa/live.json')
    need(sha(REG)==data['bikes']==live['bikes'] and 1<=index<=len(data['sites']),'Refresh the site map')
    row=data['sites'][index-1]
    w=row['world']
    gx,gy=row['cell']
    ref=row['ref']
    need(row['index']==index and re.fullmatch(r'[a-zA-Z0-9_]+',w) and
         all(type(z)==int and -128<z<128 for z in (gx,gy)) and
         re.fullmatch('[0-9A-F]{6}',ref) and re.fullmatch('[0-9A-F]{6}',row['worldID']) and
         all(row[k] in ('falloutnv.esm','fallout3.esm') for k in ('master','worldMaster')),
         'Unexpected site metadata')
    def frm(src,n):return f'(GetFormFromMod "{src}" "{n}")'
    source=frm('Fallout3.esm' if row['master']=='fallout3.esm' else 'FalloutNV.esm',ref)
    world=frm(row['worldMaster'],row['worldID'])
    def report(reason,**extra):
        mark(q,'parking survey',index=index,master=row['master'],local=ref,world=w,result=reason,**extra)
    def check_world():
        target=q.expr(world)
        current,dead,combat,seated,menu=q.expr(('player.GetParentWorldspace','player.GetDead',
                          'player.IsInCombat','player.GetSitting','GetActiveMenuMode'))
        if not target or target=='00000000' or target!=current:return 'different world'
        if dead or seated or menu:return 'busy'
        if combat:return 'combat'
    neutral(q)
    need(not q.expr('player.GetSitting') and not q.expr('player.GetDead'),'Start on foot')
    cans=q.expr('player.GetItemCount '+GAS)
    need(cans>0,'Supply the test can first')
    q.go('player.SetWeaponOut 0','set GameHour to 14.28',f'cow {w} {gx} {gy}')
    time.sleep(5.52)
    q.await_play()
    q.dismiss()
    problem=check_world()
    if problem:return report(problem)
    src=q.expr(source)
    if not src or src=='00000000':return report('unloaded')
    need(int(src,16)&0xffffff==int(ref,16),'Different reference')
    v=source+'.'
    x,y,z,disabled=q.expr(tuple(v+t for t in ('GetPos X','GetPos Y','GetPos Z','GetDisabled')))
    angle=q.expr(v+'GetAngle Z')
    base=q.expr(v+'GetBaseObject')
    if disabled or not base or int(base,16)&0xffffff!=int(row['base'],16):return report('different prop',base=base)
    if math.dist(row['xyz'],(x,y,z))>26:return report('moved prop')
    mark(q,'parked bike',index=index,source=src,position=[x,y,z],base=base,angle=angle)
    az=math.radians(angle-90)
    pts=[]
    for along,across in ((0,112),(0,-112),(32,121),(-35,-121),(50,-95),(-45,96)):
        px,py=x+math.cos(az)*across+math.sin(az)*along,y-math.sin(az)*across+math.cos(az)*along
        pts.append((px,py))
    floors=q.expr(tuple(f'GetP2PRayCastRange {px:.2f} {py:.2f} {z+90:.2f} {px:.2f} {py:.2f} {z-93:.2f} 6'
                        for px,py in pts))
    probes=[]
    for (px,py),h in zip(pts,floors):
        if not 60<h<133:continue
        face=math.degrees(math.atan2(x-px,y-py))%360
        q.go(f'player.SetPosEx {px:.2f} {py:.2f} {z-93+h+5:.2f}',f'player.SetAngle Z {face:.2f}')
        time.sleep(1.21)
        problem=check_world()
        if problem:return report(problem,tries=probes)
        here=q.expr(('player.GetPos X','player.GetPos Y','player.GetPos Z','player.GetAngle Z'))
        if math.dist(here[:3],(px,py,z-93+h))>28:continue
        yaw=(here[3]-face+180)%360-180
        if abs(yaw)>65:
            for _ in range(4):
                delta=(face-q.expr('player.GetAngle Z')+180)%360-180
                if abs(delta)<33:break
                try:q.pose('stick r '+('.85' if delta>0 else '-.85')+' 0',delay=min(1,max(.12,abs(delta)/102)))
                finally:q.pose('stick r 0 0',delay=.53)
            yaw=(q.expr('player.GetAngle Z')-face+180)%360-180
        if abs(yaw)>65:continue
        crouch(q,True)
        q.pose(f'head to 0 1.154 .023 {yaw:.1f} -21 -1 951',delay=1.28)
        old=q.state('roadside.json') or {}
        time.sleep(1.38)
        view=q.state('roadside.json') or {}
        aimed,stayed,combat,count=q.expr(('GetCrosshairRef','player.IsSneaking','player.IsInCombat','player.GetItemCount '+GAS))
        need(count==cans,'Can count changed during inspection')
        actual=view.get('clock',0)>old.get('clock',0) and view.get('ref')==int(src,16)
        sample=dict(position=here[:3],target=aimed,visible=actual,code=view.get('code') if actual else None,
                    reason=view.get('step') if actual else 'no reading')
        probes.append(sample)
        if combat or not stayed:return report('interrupted',tries=probes)
        if actual and view['step']=='offer' and view['code']==2 and view.get('focus')==index:
            return report('repair offered',ref=src,cans=count,ground=view['ground'],tries=probes)
        # Ground or envelope failures are independent of the side. Inspect
        # both flanks anyway to distinguish a static obstruction from a passerby.
        if len(probes)>=2 and all(p['reason']=='blocked' and p['code'] in (3,4,5,6,8,9,10)
                                   for p in probes[-2:]):break
    reason='no nearby footing' if not probes else 'blocked' if any(p['reason']=='blocked' for p in probes) else 'no offer'
    return report(reason,tries=probes)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--map',action='store_true',required=True)
    opts=parser.parse_args()
    if opts.map:build_map()
