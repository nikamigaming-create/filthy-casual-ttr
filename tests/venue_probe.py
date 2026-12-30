'''Fixture setup only. Read native Havok rays. Never call a POI walkable from these samples.'''
import math
import time
import json
from pathlib import Path

def run(q,mark,ready,room):
    ready(q)
    if q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):raise RuntimeError('Close the rack first')
    rooms=dict(saloon='GSProspectorSaloonInterior',muddy='RCLowerDeck',gomorrah='Gomorrah01',
        tenpenny='Tenpenny01',tops='2ETopsPresidentialSuite',dukov='DukovsPlace01',lucky='Lucky38SuiteFloor22',
        kings='FreesideKingsHouse',statesman='StatesmanHotel03',market='RCHangar',jacobstown='JacobstownLodge',
        vault='2EOVault21',embassy='2ENCREmbassy01',nellis='NellisHangar2',camp='CampMCTermInt01')
    edid=rooms[room]
    report=json.loads((q.root/'work/release-audit/venues.json').read_text(encoding='utf8'))
    rows=[a for a in report['tables'] if a['room'][0]==edid and not (a['initialOff'] or a['conditional'])]
    if not rows or len({tuple(a['cell']) for a in rows})!=1:raise RuntimeError('No unique survey cell')
    source,idnum=rows[0]['cell']
    if source not in ('falloutnv.esm','fallout3.esm'):raise ValueError(source)
    cell=q.expr(f'GetFormFromMod "{source}" "{idnum:06X}"')
    if not cell or cell=='00000000':raise RuntimeError('Unknown local master')
    q.neutral()
    if q.expr('player.GetParentCell')!=cell:
        q.go('player.SetWeaponOut 0','coc '+edid)
        # A guard may intercept visitors at the casino door. Only accept
        # its first dialogue in this unsaved QA fixture.
        if room=='gomorrah':
            time.sleep(11)
            if q.expr('GetActiveMenuMode')==1009:
                q.pose('btn a press 300',delay=2.)
        q.await_play()
        q.dismiss()
    def check():
        if q.expr('player.GetParentCell')!=cell or q.expr('GetActiveMenuMode')!=0:
            raise RuntimeError(('Not in the intended room',cell,q.expr('player.GetParentCell')))
    check()
    mark(q,'survey room',room=room,cell=cell,name=rows[0]['room'][1],count=len(rows))
    for a in rows:
        if not -.01<a['rotation'][0]<.01 or not -.01<a['rotation'][1]<.01:continue
        check()
        x,y,z=a['pos']
        yaw=math.radians(a['rotation'][2])
        c,s=math.cos(yaw),math.sin(yaw)
        scale=a['scale']
        def xyz(u,v,w):
            return x+c*u+s*v,y-s*u+c*v,z+w
        def query(p,r):
            return 'GetP2PRayCastRange '+' '.join(f'{w:.3f}' for w in (*xyz(*p),*xyz(*r)))+' 6'
        def down(u,v):
            return query((u,v,58),(u,v,-88))
        def rays(queries):
            got=[]
            for j in range(0,len(queries),12):
                got+=q.expr(tuple(queries[j:j+12]))
            if len(got)!=len(queries) or not all(isinstance(w,(float,int)) and math.isfinite(w) for w in got):
                raise RuntimeError('Invalid native ray')
            return got
        # The native function reports remaining segment after the first hit. A miss has ~0 left.
        # Verify an actual raised surface and level floor before counting individual lanes.
        spots=[]
        for axis,edge,indices in ((1,66,(-90,-45,0,45,90)),(0,124,(-36,0,36))):
            for sign in [-1,1]:
                for i in indices:
                    def at(d):
                        w=sign*(edge*scale+d)
                        return (i*scale,w) if axis else (w,i*scale)
                    spots.append((axis,sign,i,at(8),at(48),at(132)))
        probes=[down(u*scale,v*scale) for u,v in [(0,0),(-52,-9),(52,9),(-87,8),(87,-8)]]
        for _,_,_,start,mid,far in spots:
            probes.extend((down(*mid),down(*far)))
            for h in (12,35,63):
                probes.append(query((*start,h*scale),(*far,h*scale)))
        values=rays(probes)
        top=[round(u-88,2) for u in values[:5]]
        samples=[]
        for j,(axis,sign,i,start,mid,far) in enumerate(spots):
            fl,back,*reach=values[5+j*5:10+j*5]
            floor=round(fl-88,2)
            base=round(back-88,2)
            depth=round(124-max(reach),2)
            ok=abs(floor+30*scale)<8 and abs(base-floor)<8 and depth>=123
            samples.append(dict(axis=axis,sign=sign,along=i,floor=floor,back=base,depth=depth,clear=ok))
        count=sum(r['clear'] for r in samples)
        present=sum(abs(u-24*scale)<5 for u in top)
        check()
        mark(q,'rail survey',table=f"{a['id'][1]:06X}",room=room,levelSpots=count,scale=scale,
             readings=samples,probes=top,tableHits=present)
    q.neutral()
