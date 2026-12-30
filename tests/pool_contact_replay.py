"""Replay measured pitch and side offset in PoolVR, separate from the level centre-hit control.

Use the last 100 ms as sampled, in the same scale, without any extrapolation.
A second run checks a straight segment every 1/240 s at most. A third, separate
diagnostic bisects the first measured crossing. No spin or rebound comparison.
Repeat the bisected contact with the 45 ms rear-hand window ending at
that first crossing. This fourth run uses the same interpolated poses.
"""
import argparse
import json
import math
import re

import numpy as np
from pool_controller_replay import WORK,need,scales
from pool_reference import REV
from pool_contact_timing import axial,summary


def unit(v):
    d=np.linalg.norm(v)
    need(np.isfinite(d) and d>1e-7,'Unusable axis')
    return v/d


def play(rows,centred,dense=False,first=False,clock=None,retimed=False):
    from poolvr.cue import PoolCue
    from poolvr.physics import PoolPhysics
    from poolvr.physics.events import PhysicsEvent,CueStrikeEvent
    from poolvr.table import PoolTable
    from poolvr.game import PoolGame
    from poolvr.vr_input import calc_cue_transformation,calc_cue_contact_velocity,cue_offset
    need(not any(cue_offset),'Expected default cue centre')
    ticks=int(rows[-1]['hz'])
    t=np.array([(int(r['qpc'])-int(rows[-1]['qpc']))/ticks for r in rows])
    need(np.all(np.diff(t)>0) and t[0]<=-.045,'Short controller history')
    def read(k):
        return np.array([[float(r[k+c]) for c in 'XYZ'] for r in rows])
    axes=read('axis')
    vec=(read('tip')-read('ball'))/70
    direction=unit(axes[-1])
    fwd=unit(direction*[1.,1.,0.])
    side=np.cross(fwd,[0.,0.,1.])
    gamma=.17
    front=np.array([np.sin(gamma),0.,np.cos(gamma)])
    up=np.array([0.,1.,0.])
    matrix=np.array([side,[0.,0.,1.],fwd]).T @ np.array([np.cross(front,up),up,front])
    need(np.allclose(matrix@matrix.T,np.eye(3)) and np.linalg.det(matrix)>.99999,'Invalid table rotation')
    forward=(read('drive')@direction)
    rate=float((forward[-1]-np.interp(-.045,t,forward))/.045)
    need(rate>0 and abs(rate-centred['handMps'])<1e-5,'Different drive speed')
    table_scale,cue_scale=scales(rows[-1])
    scale=table_scale/315
    radius=12.*scale
    table=PoolTable(L=1000*scale,W=500*scale,ball_radius=radius)
    pos=table.calc_racked_positions()
    pos[0]=[-.2,table.H+radius,-.62]
    # In this revision the collision engine and event model have separate
    # ball-size settings. Keep their radius and solid-sphere inertia equal.
    engine=PoolPhysics(table=table,ball_radius=radius,balls_on_table=[0],ball_positions=pos)
    PhysicsEvent.ball_radius=engine.ball_radius
    PhysicsEvent.ball_I=engine.ball_I
    need(CueStrikeEvent.ball_radius==radius and abs(CueStrikeEvent.ball_I-.4*engine.ball_mass*radius**2)<1e-12,
         'Inconsistent strike geometry')
    game=PoolGame(physics=engine,table=table,ball_radius=radius)
    game.reset(ball_positions=pos,balls_on_table=[0])
    game.ball_positions[:]=pos
    cue=PoolCue(radius=.007*cue_scale)
    h=np.eye(3,4)
    l=np.eye(3,4)
    lateral=math.dist(vec[-1],direction*(vec[-1]@direction))
    row=dict(offsetMm=round(1000*lateral,3),slopeDeg=round(math.degrees(math.asin(float(direction[2]))),3),
             tableScale=table_scale,cueScale=cue_scale,cueRadiusMm=cue.radius*1000,
             fraction=round(lateral/radius,5),contact=False)
    # Keep actual end point, slope and axial depth, even on a miss.
    samples=t[max(0,int(np.searchsorted(t,-.1))-1):]
    if clock is not None:
        # Each grid has a fixed phase relative to the recorded endpoint.
        # Never append an extra unscheduled frame just to obtain a hit.
        need(not dense and not first,'Mixed diagnostics')
        hz,index,phases=clock
        need(hz>=1 and 0<=index<phases,'Invalid test clock')
        stop=float(-samples[0])*hz
        ticks=np.arange(math.floor(stop-index/phases)+1,dtype=float)+index/phases
        samples=-ticks[::-1]/hz
        need(len(samples)>1 and samples[0]>=t[0]-1e-12 and samples[-1]<=0,'Extrapolated clock')
    if dense:
        grid=[samples[0]]
        for a,b in zip(samples,samples[1:]):
            grid.extend(np.linspace(a,b,math.ceil(240*(b-a))+1)[1:])
        samples=grid
    def value(a,stamp):
        return np.array([np.interp(stamp,t,x) for x in a.T])@matrix
    def locate(stamp):
        aim=unit(value(axes,stamp))
        tip=pos[0]+value(vec,stamp)
        h[:,3]=tip-aim*cue.length*.5
        l[:,3]=tip-aim*.18
        calc_cue_transformation(h,l,out=cue.world_matrix)
        need(math.dist(tip,cue.position+cue.world_matrix[1,:3]*cue.length*.5)<1e-5,'Cue drift')
        for ball,local in cue.aabb_check(game.ball_positions[:1],radius):
            point=cue.contact(local,radius)
            if point is not None:return ball,point,aim,tip
        return None

    # The ball starts at rest. Probe only the segment up to a real hit.
    # Advance time once per segment and send exactly one strike to PoolVR.
    previous=samples[0]
    for i,stamp in enumerate(samples):
        hit=locate(stamp)
        if hit is None:
            if i:game.step(float(stamp-previous))
            previous=stamp
            continue
        if first:
            if not i:
                row['unbracketed']=True
                return row
            lo,hi=previous,stamp
            for _ in range(18):
                mid=(lo+hi)*.5
                if locate(mid) is None:lo=mid
                else:hi=mid
            need(locate(lo) is None,'Crossing moved')
            stamp=hi
            hit=locate(hi)
            need(hit is not None,'No contact inside bracket')
            row.update(bracketUs=round(float(hi-lo)*1e6,6))
        if i:game.step(float(stamp-previous))
        ball,point,aim,tip=hit
        delta=tip-pos[0]
        if retimed:
            need(first,'Retiming requires a measured first crossing')
            # Move only the end of the same 45 ms projection window.
            # Use the same measured axis as the native-endpoint control.
            measured=axial(rows,-1000*float(stamp))
            if measured is None or measured<=0:
                row.update(unavailable=True)
                return row
            rate=float((np.interp(stamp,t,forward)-np.interp(stamp-.045,t,forward))/.045)
            need(abs(rate-measured)<1e-6,'Wrong earlier grip window')
            row.update(handMps=round(rate,7))
        velocity=calc_cue_contact_velocity(point,h[:,3],l[:,3],aim*rate,np.zeros(3))
        engine.strike_ball(game.t,ball,game.ball_positions[ball].copy(),point,velocity,cue.mass)
        game.step(.000001)
        out=float(np.linalg.norm(game.ball_velocities[0]))
        need(out>0 and math.isfinite(out),'No launch')
        row.update(contact=True,ballMps=round(out,5),errorPct=round(100*(centred['gameBallMps']/out-1),4),
                   leadMs=round(-1000*float(stamp),5),
                    sampleOffsetMm=round(1000*math.dist(delta,aim*(delta@aim)),4),
                    sampleSlopeDeg=round(math.degrees(math.asin(float(aim[1]))),4),
                    depthMm=round(1000*float(delta@aim+radius),4))
        return row
    return row


def main(label):
    import hashlib
    need(re.fullmatch('[a-z0-9-]{1,42}',label) and WORK.resolve()==WORK,'Invalid label')
    raw=WORK/(label+'.strokes.json')
    replay=WORK/(label+'.replay.json')
    out=WORK/(label+'.angles.json')
    need(all(p.resolve()==p for p in [raw,replay,out]),'Linked file')
    packet=json.loads(raw.read_bytes())
    ctrl=json.loads(replay.read_bytes())
    need(ctrl['reference']==REV and ctrl['pid']==packet['session']['pid'] and
         ctrl['archive']==packet['session']['archive'],'Different input')
    data=dict(reference=REV,source=hashlib.sha256(raw.read_bytes()).hexdigest(),
              control=hashlib.sha256(replay.read_bytes()).hexdigest(),
               method='Recorded table and cue scales, actual tip path and a 45 ms rear-hand speed sample. '
                      'Offset and slope describe the native hit. Sample offset, slope and axial depth describe the PoolVR contact.')
    data['native']=[summary(item['raw']) for item in packet['contacts']]
    for key in ('raw','dense','first','retimed'):
        rows=data[key]=[play(item['raw'],s,dense=key!='raw',first=key in ('first','retimed'),retimed=key=='retimed')
                        for item,s in zip(packet['contacts'],ctrl['samples'],strict=True)]
        matched=[r for r in rows if r['contact']]
        print(key,len(matched),'of',len(rows),'measured contacts. Largest difference %',
              max((abs(r['errorPct']) for r in matched),default=None))
        print('Over 20 mm',[(i+1,x['offsetMm'],x.get('errorPct'))for i,x in enumerate(rows)if x['offsetMm']>20])
    # Sample the centre-most shot and each edge strike, regardless of verdict.
    # Keep the 45 ms hand velocity constant so only pose sampling changes.
    nphase=8
    picked={i for i,r in enumerate(data['raw']) if r['offsetMm']>r['cueRadiusMm']}
    if data['raw']:
        picked.add(min(range(len(data['raw'])),key=lambda i:data['raw'][i]['offsetMm']))
    scan=data['phases']=[]
    for i in sorted(picked):
        entry=dict(index=i,grids=[])
        scan.append(entry)
        for hz in (72,80,90,120,240,480,960):
            cases=[]
            for phase in range(nphase):
                probe=play(packet['contacts'][i]['raw'],ctrl['samples'][i],clock=(hz,phase,nphase))
                cases.append({k:probe[k] for k in ('contact','ballMps','errorPct','leadMs','depthMm') if k in probe})
            entry['grids'].append(dict(hz=hz,probes=cases))
    print('Additional phase scans',len(scan),'strokes across 7 rates with',nphase,'phases each')
    out.write_text(json.dumps(data,allow_nan=False,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('label')
    main(parser.parse_args().label)
