"""Replay the normalization shots against MatchPhysics inside the private game's script VM."""
import json
import math
from pathlib import Path
import sys
from picture_director import send,ROOT,SESSION
from pool_reference import SHOTS
from hashlib import sha256

def shot(name,x,y,speed,theta,tx,ty,limit=1400,scale=0.):
    vx,vy=speed*math.cos(math.radians(theta)),speed*math.sin(math.radians(theta))
    # Commas are necessary here. Otherwise xNVSE can parse a negative Vy
    # as subtraction from Vx and shift every following parameter.
    values=', '.join(f'({value:.8f})' for value in (x,y,vx,vy,tx or 0,ty or 0))
    expr=f'Call (CompileScript "FCQAPoolTrace.txt") {values}, {limit}, ({scale:.8f})'
    out=send(['expr',expr],timeout=44)
    if len(out)!=1 or not isinstance(out[0],str) or len(out[0].split('|'))!=16:
        raise RuntimeError((name,out))
    t,cx,cy,ox,oy,t0,v0,v1,vx,vy,hit,rail,pots,p0,p1,group=map(float,out[0].split('|'))
    if t<=0 or t>=limit:raise RuntimeError((name,'stalled',t))
    row=dict(name=name,seconds=round(t/120,5),final=[[cx,cy]]+([[ox,oy]] if tx is not None else []))
    row.update(firstHit=int(hit),railAfter=int(rail),scored=int(pots),pockets=[int(p0),int(p1)],firstGroup=int(group))
    if t0:
        row.update(first=round(t0/120,5),before=v0,after=v1)
        if tx is not None:
            row.update(target=round(math.hypot(vx,vy),4),depart=round(math.degrees(math.atan2(vy,vx)),4))
    return row

if __name__=='__main__':
    folder=ROOT/'work/package-qa'
    parent=folder/'mods/FC Private Playtest/NVSE/user_defined_functions'
    check=ROOT/'tests/fixtures/FCQAPoolTrace.txt'
    if not (folder/'live.json').is_file() or not (SESSION/'races-ready.json').is_file() or (parent/check.name).read_bytes()!=check.read_bytes():
        raise SystemExit('Expected the private installer test with the pool benchmark')
    if send(['expr','PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'])!=[0]:
        raise SystemExit('Wait for the real match to close')
    info=json.loads((folder/'live.json').read_text())
    source=parent/'FilthyCasualPool/MatchPhysics.txt'
    output=[]
    scale=1. if '--saloon' in sys.argv[2:] else 0.
    for setup in SHOTS:
        row=shot(*setup,scale=scale)
        print(row,flush=True)
        output.append(row)
    if send(['expr','PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'])!=[0]:
        raise SystemExit('Unexpected rack state')
    (ROOT/'work/release-audit'/sys.argv[1]).write_text(json.dumps(dict(session=info,tableScale=scale,script=sha256(source.read_bytes()).hexdigest(),inputs=SHOTS,runs=output),indent=1))
