'''Live placement screening in the disposable MO2 profile. No persistent edits.'''
import json
import math
import re
import time
from collections import Counter

def run(q,mark,ready,location,scale='100'):
    ready(q)
    size=int(scale)/100
    if not .75<=size<=1:raise ValueError('Unrecognised scale')
    if q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):raise RuntimeError('Close the rack first')
    rows=json.loads((q.root/'work/release-audit/table-sites.json').read_text())
    edid,= [name for name in rows if name.lower()==location.lower()]
    info=rows[edid]
    master,num=info['cell']
    if master not in ('falloutnv.esm','fallout3.esm') or not re.fullmatch('[a-zA-Z0-9]+',edid):raise ValueError(edid)
    cell=q.expr(f'GetFormFromMod "{master}" "{num:06X}"')
    if not cell or cell=='00000000':raise RuntimeError('Missing cell')
    q.neutral()
    if q.expr('player.GetParentCell')!=cell:
        q.go('player.SetWeaponOut 0','coc '+edid)
        time.sleep(10)
        if q.expr('GetActiveMenuMode')==1009:
            q.go('CloseAllMenus')
        q.await_play()
        q.dismiss()
    def check():
        if q.expr('GetActiveMenuMode')==1009:
            q.go('CloseAllMenus')
            time.sleep(1.5)
        if q.expr('player.GetParentCell')!=cell or q.expr('GetActiveMenuMode'):
            raise RuntimeError(('Room or menu changed',edid,q.expr('player.GetParentCell')))
    check()
    mark(q,'site room',name=info['title'],cell=cell,room=edid,scale=size)
    for i,p in enumerate(info['options']):
        x,y,z=p['x'],p['y'],p['floor']
        c=math.cos(math.radians(p['yaw']))
        s=math.sin(math.radians(p['yaw']))
        def xyz(u,v,w):
            return x+c*u+s*v,y-s*u+c*v,z+w
        def ray(p1,p2):
            return 'GetP2PRayCastRange '+' '.join('%.3f'%n for n in (*xyz(*p1),*xyz(*p2)))+' 6'
        def down(u,v):
            return ray((u,v,112),(u,v,-48))
        def cast(queries):
            distinct=list(dict.fromkeys(queries))
            result=[]
            for first in range(0,len(distinct),16):
                result+=q.expr(tuple(distinct[first:first+16]))
            if len(result)!=len(distinct) or not all(isinstance(k,(int,float)) and math.isfinite(k) for k in result):
                raise RuntimeError('Invalid collision samples')
            found=dict(zip(distinct,result))
            return [found[k] for k in queries]
        def profile(points):
            return [round(v-48,2) for v in cast([down(u*size,v*size) for u,v in points])]
        key=[(0,0)]+[(a,b) for a in (-119,119) for b in (-61,61)]+[(a,b) for a in (-59,0,59) for b in (-61,61)]
        land=profile(key)
        z0=sorted(land)[len(land)//2]
        if abs(z0)>10 or max(abs(v-z0) for v in land)>3:
            mark(q,'site rejected',index=i,room=edid,reason='floor',samples=land)
            continue
        full=profile([(a,b) for a in (-122,-94,-63,-32,0,32,63,94,122) for b in (-64,-32,0,32,64)])
        bad=sum(abs(v-z0)>3 for v in full)
        if bad:
            mark(q,'site rejected',index=i,room=edid,reason='footprint',count=bad,samples=full)
            continue
        lines=[]
        for height in (15,46,69,100):
            for flip in (0,1):
                a,b=(125,66) if flip else (66,125)
                for count in range(-a,a+1,21):
                    def pos(dx):
                        return ((dx if flip else count)*size,(count if flip else dx)*size,height+z0)
                    lines.append(ray(pos(-b),pos(b)))
        touch=sum(v>1. for v in cast(lines))
        if touch:
            mark(q,'site rejected',index=i,room=edid,reason='cross',count=touch)
            continue
        probes=[]
        for axis,edge,along in ((1,66,(-90,-45,0,45,90)),(0,124,(-36,0,36))):
            for side in (-1,1):
                for value in along:
                    def at(d):
                        a=side*(edge*size+d)
                        b=value*size
                        return (b,a) if axis else (a,b)
                    probes.extend([down(*at(d)) for d in (36,76,132)])
                    probes.extend(ray((*at(8),height+z0),(*at(132),height+z0)) for height in (19,45,66,94))
        hits=cast(probes)
        lanes=[]
        for k in range(16):
            near,mid,far,*sweep=hits[7*k:7*k+7]
            depth=124-max(sweep)
            flat=[abs(v-48-z0)<7 for v in (near,mid,far)]
            lanes.append(dict(depth=round(depth,1),stand=flat[0] and depth>34,short=all(flat[:2]) and depth>74,long=all(flat) and depth>122))
        check()
        mark(q,'site clear',index=i,room=edid,point=[x,y,round(z+z0+30*size,2)],yaw=p['yaw'],
             scale=size,lanes=lanes,**{w:sum(t[w] for t in lanes) for w in ('stand','short','long')})
    check()
    q.neutral()
