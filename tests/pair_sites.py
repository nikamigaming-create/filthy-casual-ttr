"""Shared table identities are sparse. Only use enabled Tour references."""
from functools import lru_cache
import math
import os
from pathlib import Path
import runpy
import time


@lru_cache(maxsize=1)
def sites():
    data=runpy.run_path(str(Path(__file__).resolve().parents[1]/'pool-vr/tour/catalog.py'))
    rooms,_=data['read']()
    result={}
    for r in rooms.values():
        if not r.enabled:continue
        for index,ref in enumerate(r.tables,1):
            number=(r.number-1)*32+index
            if index>=32 or number in result:raise ValueError('Duplicate or invalid table')
            result[number]=(r,ref)
    return result


def selected():
    number=int(os.environ.get('FC_QA_PAIR_SITE','1'))
    if number not in sites():raise ValueError('Unknown or disabled table')
    return number


def watch_table(client,match,log):
    """A standing rail spectator looks down the actual table vector in this room."""
    from native_truck import query_frame
    room,ref=sites()[match['linkSite']]
    obj=f'(GetFormFromMod "{room.source()}" "{ref:06X}")'
    def aim(yaw,pitch,ms):
        lines=[f'head to 0 1.33 0 {yaw:.2f} {pitch:.1f} 0 {ms}']
        c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
        for h,x in [('l',-.226),('r',.231)]:
            z=-.153
            lines.append(f'hand {h} to grip {x*c+z*s:.4f} .846 {z*c-x*s:.4f} {yaw:.2f} 27 0 {ms+45}')
        client.send('\n'.join(lines),'command.txt')
    aim(0,-12,1090)
    time.sleep(1.36)
    x,y,z,a,tx,ty,tz=query_frame(client,['player.GetPos '+v for v in 'XYZ']+
                          ['player.GetAngle Z']+[obj+'.GetPos '+v for v in 'XYZ'])[1]
    d=math.hypot(tx-x,ty-y)
    if not 35<d<650 or not math.isfinite(a):raise RuntimeError('Spectator is off the rail')
    yaw=(a-math.degrees(math.atan2(tx-x,ty-y))+180)%360-180
    pitch=max(-32,min(-9,math.degrees(math.atan2(tz+30-z-93,d))))
    aim(yaw,pitch,int(1050+abs(yaw)*11))
    log('spectator at rail',client.seat,[round(v,2) for v in (x,y,z,a,tx,ty,tz,d,yaw,pitch)])


def move_to_table(pair,observe):
    """Use native travel and selection only. Do not start or move a rack here."""
    from native_truck import query_frame
    number=selected()
    room,ref=sites()[number]
    if number==1:
        for client,(x,y,heading) in zip(pair,[(120,25,260),(128,85,348)],strict=True):
            client.send(f'player.MoveTo {ref:08X} {x} {y} -24\nplayer.SetAngle Z {heading}')
        return number
    obj=f'(GetFormFromMod "{room.source()}" "{ref:06X}")'
    for c in pair:c.send('player.SetWeaponOut 0\ncoc '+room.cell)
    time.sleep(11.5)
    targets=[]
    for c,side in zip(pair,(-1,1),strict=True):
        target,cell,here,angle,scale,site=query_frame(c,[obj,obj+'.GetParentCell','player.GetParentCell',
            obj+'.GetAngle Z',obj+'.GetScale',f'Call (CompileScript "FilthyCasualPool/TableId.txt") {obj}'])[1]
        if (not isinstance(target,str) or len(target)!=8 or target[:2].upper()=='FF' or int(target,16)&0xffffff!=ref or
                not int(str(cell),16) or cell!=here or site!=number or not .75<=scale<=1.001 or
                not math.isfinite(angle)):raise RuntimeError('Wrong shared venue')
        targets.append(target)
        # Stand on opposite long rails, clear of both short ends.
        x,y=(side*117*f(math.radians(angle)) for f in (math.sin,math.cos))
        c.send(f'player.MoveTo {target} {x:.2f} {y:.2f} -24\nplayer.SetAngle Z {(angle+(180 if side>0 else 0))%360:.2f}')
    if len(set(targets))!=1:raise RuntimeError('Different shared table references')
    time.sleep(1.8)
    for c in pair:
        c.send('player.AuxVarSetRef "*_FC_TourTable" '+obj)
        selected_ref,distance=query_frame(c,['PlayerRef.AuxVarGetRef "*_FC_TourTable"','player.GetDistance '+targets[0]])[1]
        if selected_ref!=targets[0] or not 0<distance<240:raise RuntimeError('Wrong table selection or rail')
    observe('shared venue',site=number,stop=room.stop,reference=targets[0],players=[c.pid for c in pair])
    return number
