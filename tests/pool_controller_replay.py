'''Compare centre-hit transfer to the live hands, without an HMD.

In a private game run collect. Run replay in the pinned PoolVR environment
described in pool_reference.py. Only accepted physical contacts are inputs.
The compared quantity is axial transfer, not angular spin, missed approaches,
subjective haptics or whole-game parity. Raw traces stay in bounded scratch.
'''
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work/release-audit'


def need(ok,why):
    if not ok:raise RuntimeError(why)


def scales(hit):
    """The legacy scale column held the cue size. Old trials assumed a unit cue."""
    if 'tableScale' in hit or 'cueScale' in hit:
        need('tableScale' in hit and 'cueScale' in hit,'Incomplete scale pair')
        table,cue=float(hit['tableScale']),float(hit['cueScale'])
    else:
        table,cue=float(hit['scale']),1.
    need(all(math.isfinite(x) and x>0 for x in (table,cue)),'Invalid physical scale')
    return table,cue


def missed_crossing(a,b):
    """Two logged advances straddle the centre plane. Never count a shot from this."""
    if a['armed']!='1' or b['armed']!='0' or a['phase']!=b['phase']:return None
    if any(float(v['speed'])!=0 or v['latched']!='1' for v in (a,b)):return None
    hz=int(b['hz'])
    if hz<1 or hz!=int(a['hz']):return None
    begin,end=int(a['qpc']),int(b['qpc'])
    dt=float(b['dt'])
    gap=(end-begin)/hz
    # The cursor skips the first fresh sample after a reset. The interval of
    # the subsequent advance is recorded separately from the full logging gap.
    if not (0<dt<=.1 and .1<gap-dt<.9):return None
    def distance(r):
        return 1000/70*sum((float(r['ball'+key])-float(r['tip'+key]))*float(r['axis'+key]) for key in 'XYZ')
    p,q=distance(a),distance(b)
    if not 0<p<350 or not -350<q<0:return None
    if max(abs(float(a['ball'+k])-float(b['ball'+k])) for k in 'XYZ')>.01:return None
    if sum(float(a['axis'+k])*float(b['axis'+k]) for k in 'XYZ')<.998:return None
    return dict(start=begin,end=end,logGapMs=round(gap*1000,3),nextStepMs=round(dt*1000,3),
                beforeMm=round(p,2),afterMm=round(q,2))


def gap_at_stroke(episode,windows):
    obs=[e for e in episode if e['label']=='cue observation']
    if len(obs)!=1:return None
    stamps=[v[key]['qpc'] for v in obs[0].get('worst',[]) for key in ('before','after') if v[key]['qpc']>0]
    if not stamps:return None
    bracketed=[w for w in windows if min(stamps)<=w['start']<w['end']<=max(stamps)]
    return bracketed[0] if len(bracketed)==1 else None


def collect(folder):
    import collections
    session=ROOT/'work/private-playtest'
    game=ROOT/'work/package-qa'
    need(session.resolve()==session and game.resolve()==game,'Use the isolated QA game')
    proof=json.loads((game/'live.json').read_text())
    state=json.loads((session/'state.json').read_text())
    need(proof['pid']==state['pid'] and proof['host']=='1.3.1' and proof['physical'] and
         state['runtime']=='bvr-xrsim','Expected an active physical-mode simulator session')
    archive=ROOT/'outputs/Filthy Casuals TTWVR 1.3.1 - Terminal.zip'
    need(hashlib.sha256(archive.read_bytes()).hexdigest()==proof['archive'],'Package changed')
    entries=collections.deque(maxlen=21)
    contacts=[]
    windows=[]
    with (session/'pool-contact.csv').open() as f:
        for n,r in enumerate(csv.DictReader(f)):
            need(n<60000,'Start another game to bound the trace')
            if entries:
                gap=missed_crossing(entries[-1],r)
                if gap:windows.append(gap)
            entries.append(r)
            if float(r['speed'])>0:contacts.append(dict(index=n,raw=list(entries)))
    log=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/FilthyCasualPool.log')
    hits=[s.strip() for s in log.read_text(errors='replace').splitlines() if 'Native held cue stroke speed=' in s]
    need(len(contacts)==len(hits),'Contact count does not agree with the running game')
    raw=dict(schema=2,session=proof,contacts=contacts,report=hits,gapWindows=windows)
    folder.write_text(json.dumps(raw,allow_nan=False))
    print('Collected',len(contacts),'physical contacts',proof['archive'])


def trial(rows,report,*,substeps=False):
    import numpy as np
    from poolvr.cue import PoolCue
    from poolvr.vr_input import calc_cue_transformation,calc_cue_contact_velocity
    from poolvr.physics import PoolPhysics
    from poolvr.table import PoolTable
    from poolvr.game import PoolGame
    def data(key):
        return np.array([[float(r[key+c]) for c in 'XYZ'] for r in rows])
    tick=int(rows[-1]['hz'])
    times=np.array([(int(r['qpc'])-int(rows[-1]['qpc']))/tick for r in rows])
    scale,cue_scale=scales(rows[-1])
    need(scale>0 and tick>0 and times[0]<=-.045 and all(np.diff(times)>0),'Short or unordered samples')
    axial=data('axis')[-1]
    axial/=np.linalg.norm(axial)
    # Grip positions and clock ticks are the inputs. Do not use our reported
    # speed to drive PoolVR. A 45 ms secant measures forward velocity through
    # the impact sample, independently of the native per-frame speed filter.
    rear=data('drive')
    forward=rear@axial
    recent=np.interp(-.045,times,forward)
    rate=float((forward[-1]-recent)/.045)
    need(rate>0,'No forward motion')
    # Also check the two-hand orientation in unmodified 3D coordinates.
    # The solved bridge may move against the felt while the line is locked.
    h=np.eye(3,4)
    l=np.eye(3,4)
    h[:,3]=rear[-1]
    l[:,3]=data('solvedBridge')[-1]/70
    actual=calc_cue_transformation(h,l)[1,:3]
    degrees=math.degrees(math.acos(float(np.clip(actual@axial,-1,1))))
    # Normalize both games to a centre strike on a level, single-ball table.
    # Preserve saloon scale and the full sampled axial movement up to impact.
    unit=scale/315
    radius=12*unit
    table=PoolTable(L=1000*unit,W=500*unit,ball_radius=radius)
    pos=table.calc_racked_positions()
    pos[0]=[-.2,table.H+radius,-.62]
    physics=PoolPhysics(table=table,ball_radius=radius,balls_on_table=[0],ball_positions=pos)
    game=PoolGame(physics=physics,table=table,ball_radius=radius)
    game.reset(ball_positions=pos,balls_on_table=[0])
    game.ball_positions[:]=pos
    cue=PoolCue(radius=.007*cue_scale)
    heading=np.array([np.sin(.17),0.,np.cos(.17)])
    l[:,3]=pos[0]-heading*.18
    initial=float((data('ball')[-1]-data('tip')[-1])@axial)/70
    distances=initial+(forward[-1]-forward)
    need(max(distances)>radius,'No approach')
    measurement=re.search(r'speed=([\d.]+) m/s ref=\w+ ball=([\d.]+) scale=([\d.]+) mode=(free|locked)(?: transfer=([\d.]+))?',report)
    need(measurement is not None,'Expected a physical stroke')
    speed,launch,sc,mode,factor=measurement.groups()
    # The normalized control removes the observed obliquity correction only.
    # A capped ball cannot be inverted. Real angles always use gameBallMps.
    transfer=float(factor or 1.)
    need(0<transfer<=1.000001 and 0<float(launch)<1600,'Invalid or capped launch')
    need(abs(float(sc)-scale)<.001 and abs(float(rows[-1]['speed'])-float(speed))<.001,'Mismatched contact log')
    event=dict(handMps=round(rate,5),gameCueMps=float(rows[-1]['speed']),gameBallMps=round(float(launch)*unit,5),
               tableScale=scale,cueScale=cue_scale,cueRadiusMm=cue.radius*1000,
               transfer=transfer,centreBallMps=round(float(launch)*unit/transfer,5),
               axisDifferenceDeg=round(degrees,4),mode=mode,referenceContact=False)
    # Use only measurements from this uninterrupted delivery. No extra hand
    # travel is invented when the game's rounded tip reaches contact earlier.
    first=int(np.searchsorted(times,-.10))
    times=times[max(0,first-1):]
    distances=distances[max(0,first-1):]
    event.update(lastStepMs=round(1000*float(times[-1]-times[-2]),4),
                 startGapMm=round(1000*float(distances[-2]),4),endGapMm=round(1000*initial,4),
                 ballRadiusMm=round(1000*radius,4))
    if substeps:
        # A separate temporal-resolution check. Use the same straight line
        # between samples as a segment sweep, checking contact at <= 1/240 s.
        # Keep every measured timestamp. Never extrapolate beyond the strike.
        ticks=[times[0]]
        for a,b in zip(times,times[1:]):
            pieces=math.ceil(240*(b-a))
            need(1<=pieces<=120,'Controller sample gap too large')
            ticks.extend(np.linspace(a,b,pieces+1)[1:])
        distances=np.interp(ticks,times,distances)
        times=np.asarray(ticks)
    for i in range(len(times)):
        if i:game.step(float(times[i]-times[i-1]))
        h[:,3]=pos[0]-heading*(cue.length*.5+float(distances[i]))
        calc_cue_transformation(h,l,out=cue.world_matrix)
        for ball,local in cue.aabb_check(game.ball_positions[:1],radius):
            point=cue.contact(local,radius)
            if point is None:continue
            v=calc_cue_contact_velocity(point,h[:,3],l[:,3],heading*rate,np.zeros(3))
            physics.strike_ball(game.t,ball,game.ball_positions[ball].copy(),point,v,cue.mass)
            game.step(.000001)
            out=float(np.linalg.norm(game.ball_velocities[0]))
            need(out>0 and math.isfinite(out),'Reference launch failed')
            event.update(referenceContact=True,referenceBallMps=round(out,5),
                         errorPct=round(100*(event['centreBallMps']/out-1),4),
                         frameLeadMs=round(-1000*times[i],2))
            return event
    return event


def replay(path,target):
    from pool_reference import REV
    packet=json.loads(path.read_text())
    need(len(packet['contacts'])==len(packet['report']),'Bad count')
    samples=[trial(s['raw'],r) for s,r in zip(packet['contacts'],packet['report'])]
    matched=[s for s in samples if s['referenceContact']]
    worst=max((abs(s['errorPct']) for s in matched),default=None)
    angles=max((s['axisDifferenceDeg'] for s in samples),default=None)
    import hashlib
    metrics=dict(source=hashlib.sha256(path.read_bytes()).hexdigest(),schema=packet.get("schema",1),
                 archive=packet['session']['archive'],pid=packet['session']['pid'],reference=REV,
                 total=len(samples),matched=len(matched),worstPct=worst,maxAxisDifferenceDeg=angles,samples=samples)
    refined=[trial(s['raw'],r,substeps=True) for s,r in zip(packet['contacts'],packet['report'])]
    dense_hits=[s for s in refined if s['referenceContact']]
    metrics['substeps']=dict(method='Piecewise linear grip motion, at most 1/240 s per interval',
                              matched=len(dense_hits),total=len(refined),samples=refined,
                              worstPct=max((abs(s['errorPct']) for s in dense_hits),default=None))
    target.write_text(json.dumps(metrics,allow_nan=False,indent=2)+'\n')
    print('Interpolated diagnostic',len(dense_hits),'of',len(refined),'maximum error %',metrics['substeps']['worstPct'])
    print('Measured strokes',len(samples),'reference contacts',len(matched),'max transfer error %',worst,'max hand angle difference',angles)
    # Keep incomplete comparisons so the geometry pass can run too.
    # pool_comparison applies both gates before accepting a run.
    if (not samples or len(matched)!=len(samples) or worst>5 or len(dense_hits)!=len(samples)
            or metrics['substeps']['worstPct']>5):
        print("HOLD. Inspect misses and outliers before sign-off.")


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('method',choices=['collect','replay'])
    p.add_argument('label')
    a=p.parse_args()
    need(re.fullmatch(r'[a-z0-9-]{1,48}',a.label) and WORK.resolve()==WORK,'Invalid output')
    raw=WORK/(a.label+'.strokes.json')
    compact=WORK/(a.label+'.replay.json')
    need(raw.resolve()==raw and compact.resolve()==compact,'Invalid output file')
    if a.method=='collect':collect(raw)
    else:replay(raw,compact)
