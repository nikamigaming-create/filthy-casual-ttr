"""Run the PoolVR reference's real cue, tracking math and game, without an HMD.
Use the same source revision and environment as pool_reference.py. Only numeric
observations are produced. No graphics, audio, OpenVR initialization or input events.
"""
from pathlib import Path
from pool_reference import REV,SCALE
import json
import sys

def stroke(pace,side=0.,short=0.,hz=90):
    import numpy as np
    from poolvr.cue import PoolCue
    from poolvr.vr_input import calc_cue_transformation,calc_cue_contact_velocity
    from poolvr.physics import PoolPhysics
    from poolvr.table import PoolTable
    from poolvr.game import PoolGame
    cue=PoolCue()
    radius=12*SCALE
    table=PoolTable(L=1000*SCALE,W=500*SCALE,ball_radius=radius)
    pos=table.calc_racked_positions()
    pos[0]=[-.2,table.H+radius,-.62]
    physics=PoolPhysics(table=table,ball_radius=radius,balls_on_table=[0],ball_positions=pos)
    game=PoolGame(physics=physics,table=table,ball_radius=radius)
    game.reset(ball_positions=pos,balls_on_table=[0])
    game.ball_positions[:]=pos
    axis=np.array([np.sin(.17),0,np.cos(.17)])
    offset=np.cross(axis,[0.,1.,0.])*side
    fixed=pos[0]+offset-axis*.18
    bridge=np.eye(3,4)
    bridge[:,3]=fixed
    hand=np.eye(3,4)
    base=dict(pace=pace,hz=hz,side=side,short=short,masses=[cue.mass,physics.ball_mass])
    # Allow each frame to be processed before advancing the hand. A practice
    # stroke reverses shy of contact. The forward bridge remains stationary.
    step=pace/hz
    start=.105
    stop=radius+short if short else -.005
    for tick,distance in enumerate(np.arange(start,stop,-step)):
        hand[:,3]=pos[0]+offset-axis*(cue.length*.5+distance)
        calc_cue_transformation(hand,bridge,out=cue.world_matrix)
        for i,local in cue.aabb_check(game.ball_positions[:1],radius):
            p=cue.contact(local,radius)
            if p is None:continue
            v=calc_cue_contact_velocity(p,hand[:,3],bridge[:,3],axis*pace,np.zeros(3))
            time=game.t
            events=physics.strike_ball(time,i,game.ball_positions[i].copy(),p,v,cue.mass)
            game.step(.000001)
            launch=np.linalg.norm(game.ball_velocities[0])
            reg=game.ball_positions[0].copy()
            if not events or not time<events[-1].t<time+50:raise RuntimeError(('No stop',base))
            game.step(events[-1].t-game.t+.01)
            return dict(base,contact=True,tick=tick,tip=round(np.linalg.norm(v),5),
                        ball=round(launch,5),gain=round(launch/pace,5),
                        travel_m=round(np.linalg.norm(game.ball_positions[0]-reg),6),
                        seconds=round(events[-1].t-time,4))
        game.step(1/hz)
    return dict(base,contact=False)

def main():
    out=[]
    for pace in (.1,.25,.5,.75,1.,1.5,2.,2.5,3.,4.):
        row=stroke(pace)
        print(row,flush=True)
        if not row['contact'] or abs(row['tip']-pace)>.001:raise RuntimeError(row)
        out.append(row)
    for case in (dict(side=.045),dict(short=.006),dict(side=.006)):
        row=stroke(.5,**case)
        if row['contact']!=(case.get('side')==.006):raise RuntimeError(row)
        out.append(row)
    Path(sys.argv[1]).write_text(json.dumps(dict(revision=REV,cases=out),allow_nan=False,indent=2))
if __name__=='__main__':main()
