"""Headless PoolVR benchmark. Run with jzitelli/poolvr.py at af1b7415daadc21a227372f3ca403244a3ab4e74 on PYTHONPATH.
No game assets, OpenVR device, sound, network or clocks. Same ball speed at t=0 for all engines.
"""
from pathlib import Path
import math
import json

# Coordinates in table units. Both tables are 1000 x 500 with a 12-unit ball radius.
# +x is down the long rail. Values below are initial cue-ball speed, not controller speed.
SHOTS=[
    ('soft',200,175,100,0,None,None),
    ('medium',200,175,200,0,None,None),
    ('firm',200,175,300,0,None,None),
    ('straight',200,175,430,0,420,175),
    ('cut15',200,175,430,0,420,175+24*math.sin(math.radians(15))),
    ('cut30',200,175,430,0,420,187),
    ('cut45',200,175,430,0,420,175+24/math.sqrt(2)),
    ('short rail',810,175,450,0,None,None),
    ('long rail',300,150,360,-90,None,None),
    ('bank',300,150,430,-45,None,None),
]
REV='af1b7415daadc21a227372f3ca403244a3ab4e74'
SCALE=2.54/1000

def poolvr(shot):
    import numpy as np
    from poolvr.game import PoolGame
    from poolvr.physics.events import BallCollisionEvent,SegmentCollisionEvent,BallPocketedEvent
    from poolvr.physics import PoolPhysics
    from poolvr.table import PoolTable
    name,x,y,speed,angle,tx,ty=shot
    radius=12*SCALE
    table=PoolTable(L=1000*SCALE,W=500*SCALE,ball_radius=radius)
    index=[0] if tx is None else [0,1]
    def xyz(a,b):return np.array([(b-250)*SCALE,table.H+radius,(a-500)*SCALE])
    def xy(v):return [round(v[2]/SCALE+500,3),round(v[0]/SCALE+250,3)]
    pos=table.calc_racked_positions()
    pos[0]=xyz(x,y)
    if tx is not None:pos[1]=xyz(tx,ty)
    engine=PoolPhysics(table=table,ball_radius=radius,balls_on_table=index,ball_positions=pos)
    game=PoolGame(physics=engine,table=table,ball_radius=radius)
    game.reset(ball_positions=pos,balls_on_table=index)
    game.ball_positions[:]=pos
    direction=np.array([math.sin(math.radians(angle)),0,math.cos(math.radians(angle))])
    # PoolVR's centre strike maps a cue impulse to the initial speed of a sliding ball.
    mass=.54
    v=direction*(speed*SCALE)*(1+engine.ball_mass/mass)/2
    events=engine.strike_ball(0.,0,pos[0].copy(),pos[0]-radius*direction,v,mass)
    v0=engine.eval_velocities(1e-7,balls=[0])[0]
    if abs(np.linalg.norm(v0)/SCALE-speed)>.01:raise RuntimeError(('Input calibration',name,v0))
    important=[e for e in events if isinstance(e,(BallCollisionEvent,SegmentCollisionEvent,BallPocketedEvent))]
    end=events[-1].t
    if not 0<end<45:raise RuntimeError(('Not at rest',name,end))
    path=[]
    for t in np.arange(0,end,.05):
        path.append([round(t,4),*[xy(p) for p in engine.eval_positions(t,balls=index)]])
    game.step(end+.001)
    final=[xy(game.ball_positions[i]) for i in index]
    path.append([round(end,4),*final])
    row=dict(name=name,seconds=round(end,4),final=final,
             events=[(round(e.t,5),type(e).__name__) for e in important],path=path)
    if important:
        t=important[0].t
        before=engine.eval_velocities(t-1e-6,balls=index).copy()/SCALE
        after=engine.eval_velocities(t+1e-6,balls=index).copy()/SCALE
        row['before']=[round(np.linalg.norm(u),3) for u in before]
        row['after']=[round(np.linalg.norm(u),3) for u in after]
        if tx is not None and row['after'][1]>.1:
            u=after[1]
            row['depart']=round(math.degrees(math.atan2(u[0],u[2])),3)
    return row

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--saloon',action='store_true',help='Use TTWVR table at unit world scale')
    args=parser.parse_args()
    if args.saloon:SCALE=1/(4.5*70)
    output=[]
    for shot in SHOTS:
        row=poolvr(shot)
        print({k:v for k,v in row.items() if k!='path'},flush=True)
        output.append(row)
    args.output.write_text(json.dumps(dict(revision=REV,metresPerUnit=SCALE,inputs=SHOTS,runs=output),allow_nan=False))
