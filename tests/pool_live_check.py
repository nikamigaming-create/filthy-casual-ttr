'''Validate the outputs of pool_probe.py against the exact ZIP that ran.
Both ten-shot runs must come from the same process. No game is launched here.
'''
from pathlib import Path
from zipfile import ZipFile
import json
import math
import sys
import hashlib

ROOT=Path(__file__).resolve().parents[1]
HOST='08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'
GAME='518c87f58a6c4d9826e9ef8fbb7f4213882fa70822675610d45aea2464502a57'
DT=1/120
def require(ok,message):
    if not ok:raise ValueError(message)

def digest(data):return hashlib.sha256(data).hexdigest()

def compare(reader,goal,scale,events):
    if reader['inputs']!=goal['inputs'] or reader['tableScale']!=scale:
        raise ValueError('Benchmark inputs or world scale changed')
    rows=reader['runs']
    require(len(rows)==len(goal['runs'])==10,'Missing rows')
    for actual,ref in zip(rows,goal['runs']):
        label=ref['name']
        require(actual['name']==label and len(actual['final'])==len(ref['final']),label+' wrong order or ball count')
        require(actual['firstHit']==int('depart' in ref),label+' wrong first hit')
        require(actual['scored']==actual['firstGroup']==0 and actual['pockets']==[-1,-1],label+' incorrect pocket')
        require(bool('first' in actual)==bool(ref['events']),label+' wrong contact')
        require(('depart' in ref)==('depart' in actual),label+' missing direction')
        require(actual['railAfter']==int('depart' in ref and any('Segment' in e for _,e in ref['events'])),label+' rail flag')
        err=max(math.dist(final,aim) for final,aim in zip(actual['final'],ref['final']))
        delta=abs(actual['seconds']-ref['seconds'])
        first=abs(actual['first']-ref['events'][0][0]) if ref['events'] else 0.
        turn=abs(actual.get('depart',0)-ref.get('depart',0))
        require(err<=.05 and delta<=DT+.0001 and first<=DT+.0001 and turn<=.01,
                f'{label} end {err} units, stop {delta} s, first {first} s, direction {turn} deg')
        events.append(dict(table='saloon' if scale else 'nine-foot',shot=label,units=round(err,6),
                           stopMs=round(delta*1000,3),firstMs=round(first*1000,3),degrees=round(turn,5)))

def audit(archive,normal,world):
    a,b=[json.loads(Path(name).read_text()) for name in (normal,world)]
    receipt=a['session']
    require(receipt==b['session'] and receipt['pid']>0,'Session mismatch')
    require(receipt['host']=='1.3.1' and receipt['hostSha']==HOST and receipt['exe']==GAME,'Unexpected game or host')
    require(digest(Path(archive).read_bytes())==receipt['archive'],'Wrong archive')
    with ZipFile(archive) as z:
        require(digest(z.read('Pool/NVSE/Plugins/FilthyCasualPool.dll'))==receipt['modules']['filthycasualpool.dll'],'Wrong module')
        require(digest(z.read('Pool/NVSE/user_defined_functions/FilthyCasualPool/MatchPhysics.txt'))==a['script']==b['script'],'Wrong script')
    summary=[]
    for runs,scale,label in ((a,0.,'target'),(b,1.,'saloon')):
        goal=json.loads((ROOT/'tests/pool_physics'/(label+'.json')).read_text())
        compare(runs,goal,scale,summary)
    return dict(archive=receipt['archive'],host=receipt['host'],hostSha=HOST,gameSha=GAME,
                pool=receipt['modules']['filthycasualpool.dll'],script=a['script'],
                reference=goal['revision'],runs=summary)

if __name__=='__main__':
    if len(sys.argv) not in (4,5):raise SystemExit('Usage: pool_live_check.py ZIP NORMAL.json SALOON.json [result.json]')
    result=audit(*sys.argv[1:4])
    for what in ('nine-foot','saloon'):
        rows=[row for row in result['runs'] if row['table']==what]
        print(what,len(rows),'passed, worst errors', {name:max(r[name] for r in rows) for name in ('units','stopMs','firstMs','degrees')})
    if len(sys.argv)==5:Path(sys.argv[4]).write_text(json.dumps(result,indent=2)+'\n')
