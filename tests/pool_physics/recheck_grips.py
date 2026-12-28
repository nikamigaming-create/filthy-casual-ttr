"""Replay stored rear-hand frames through the current x86 cue solver.

A change in the solver can be evaluated before a new game. This is never
evidence of play on the new build. Each case must produce exactly one hit.
"""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

import run

ROOT=run.ROOT
sys.path.insert(0,str(ROOT/'tests'))
from pool_controller_replay import WORK,need,scales
from pool_reference import REV


def sensor(frame):
    def point(k):return [float(frame[k+c]) for c in 'XYZ']
    scale,cue=scales(frame)
    axis=point('axis')
    tip=[(p-.51*cue*d)/70 for p,d in zip(point('tip'),axis)]
    radius=12.*scale/315.+.51*cue/70.
    return [float(frame['dt']),radius,*tip,*axis,*point('drive'),*[p/70 for p in point('ball')]]


def analyze(label):
    need(re.fullmatch('[a-z0-9-]{1,42}',label) and WORK.resolve()==WORK,'Invalid label')
    def get(suffix):
        p=WORK/f'{label}.{suffix}.json'
        need(p.resolve()==p,'Unexpected path')
        return p.read_bytes()
    raw,control,angles=(get(s) for s in ('strokes','replay','angles'))
    packet,replay,comp=map(json.loads,(raw,control,angles))
    digest=sha256(raw).hexdigest()
    need(comp['reference']==replay['reference']==REV and comp['source']==replay['source']==digest and
         comp['control']==sha256(control).hexdigest(),'Different recording')
    series=[]
    for item in packet['contacts']:
        frames=item['raw']
        need(all(0<float(s['dt'])<=.1 for s in frames),'Invalid game clock')
        series.append([len(frames)]+[v for s in frames for v in sensor(s)])
    cases=run.probe('tracked',series)
    need(bool(cases),'No strokes')
    old=[];updated=[];recorded=[]
    for i,((hits,velocity),sample,delayed,crossing) in enumerate(zip(
            cases,replay['samples'],comp['raw'],comp['retimed'],strict=True),1):
        need(hits==1 and velocity>0 and math.isfinite(velocity),f'Case {i} produced {hits} hits')
        need(crossing['contact'] and delayed['contact'],f'Case {i} has incomplete reference data')
        # Hold table, impact angle and offset fixed. The only variable
        # is the cue velocity reported by the compiled header.
        new=sample['gameBallMps']*velocity/sample['gameCueMps']
        old.append(100*(sample['gameBallMps']/crossing['ballMps']-1))
        updated.append(100*(new/crossing['ballMps']-1))
        recorded.append(100*(new/delayed['ballMps']-1))
        if abs(updated[-1])>5:
            print('Outlier',i,'m/s',velocity,'difference %',round(updated[-1],3))
    print('Recording',label,packet['session']['archive'][:12],'hits',len(cases))
    for title,values in [('previous vs first crossing',old),('probe vs first crossing',updated),
                         ('probe vs recorded intervals',recorded)]:
        print(title,'within 5%',sum(abs(x)<=5 for x in values),'of',len(values),
              'mean absolute %',round(sum(map(abs,values))/len(values),3),'max %',round(max(map(abs,values)),3))
    return max(map(abs,updated))<=5


def main():
    p=argparse.ArgumentParser()
    p.add_argument('label')
    label=p.parse_args().label
    need(run.SCRATCH.resolve()==run.SCRATCH,'Check scratch folder')
    run.SCRATCH.mkdir(exist_ok=True,parents=True)
    files=(run.EXE,run.EXE.with_suffix('.obj'))
    need(not any(f.exists() or f.is_symlink() for f in files),'A probe is already running')
    try:
        subprocess.run([str(run.HERE/'build.cmd')],cwd=run.SCRATCH,check=True,timeout=120,
                       env=dict(os.environ,POOL_AUDIT_HEADERS=str(ROOT/'pool-vr')))
        return int(not analyze(label))
    finally:
        for f in files:f.unlink(missing_ok=True)


if __name__=='__main__':raise SystemExit(main())
