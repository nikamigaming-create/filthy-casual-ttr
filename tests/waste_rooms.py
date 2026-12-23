"""Local portal acceptance through the actual installed door pairs.

Staging places the player outside each doorway. Controller activations and
scripted diagnostics are tracked separately, including the return to town.
"""
import json
import math
import time
from waste_playtest import WORK,REGIONS
from waste_cases import activate,aim
from wastes.crosscountry.interiors import ROOMS,base

def neutral(q):
    q.head(-5)
    time.sleep(.28)
def where(q):
    return [round(q.get('player.GetPos '+k),2) for k in 'XYZ']
def face(q,yaw,pitch=-8):
    neutral(q)
    diff=(q.get('player.GetAngle Z')-yaw+180)%360-180
    q.head(pitch,round(diff,2))
    time.sleep(.35)
def dismiss(q,n):
    if q.get('GetActiveMenuMode')==1001:
        q.snap(f'popup-{n}')
        q.xr('btn a press 175')
        q.until('GetActiveMenuMode',0)
def use(q,i,to):
    ref=q.id(i)
    name=f'FCWR{(i>>16)&255}'+('Entrance' if i%16==1 else 'Exit')
    print('Portal',name,ref,'loaded',q.get(name+'.HasLoaded3D'),
          'disabled',q.get(name+'.GetDisabled'),'master',q.get(name+'.GetBaseObject'),flush=True)
    neutral(q)
    controlled=aim(q,ref,True)
    if not controlled:
        print('Direct activation for diagnosis',ref,flush=True)
        activate(q,i)
    q.until('player.GetParentCell' if to&0xffff==0x9000 else 'player.GetParentWorldspace',q.id(to),16)
    time.sleep(1.55)
    q.until('GetActiveMenuMode',0,9)
    return controlled
def visit(q,r,info):
    i=base(r)
    n=r.number
    room=ROOMS[n-1]
    a,b,c,yaw=info['entrance']
    x,y,z,d=info['exit']
    q.head(-7)
    q.move(i+1,x-a,y-b,z-c,None,3.4)
    q.until('player.GetParentWorldspace',q.id(r.world),15)
    dismiss(q,n)
    face(q,math.degrees(math.atan2(a-x,b-y)),-30 if room.kind in ('hatch','house','church') else -4)
    print('Staged outside',n,room.name,where(q),'door',q.id(i+1),q.get('player.GetDistance '+q.id(i+1)),flush=True)
    q.snap(f'out-{n}')
    enter=use(q,i+1,i)
    face(q,0)
    pos=where(q)
    print('Arrival',n,pos,'controller',enter,flush=True)
    q.assert_(math.dist(pos,[0,38,0])<92,('Threshold',pos))
    q.equal('player.IsInInterior',1)
    q.equal(r.key+'Host.HasLoaded3D',1)
    q.equal(r.key+'Guest.GetDisabled',1)
    q.equal(r.key+'Host.GetDead',0)
    q.equal(r.key+'Signal.GetDisabled',1)
    for m in range(3):q.equal(f'{r.key}Machine{m}.HasLoaded3D',1)
    print('Inside zone',n,q.call('Zone'),q.global_('Region'),flush=True)
    q.equal(r.key+'Safe.GetItemCount '+r.key+'Letter',1)
    for obj,count in room.contents:q.equal(f'{r.key}Safe.GetItemCount {obj:08X}',count)
    q.snap(f'in-{n}')
    face(q,180,-3)
    q.snap(f'back-{n}')
    leave=use(q,i+2,r.world)
    pos=where(q)
    print('Street',n,pos,'exit controller',leave,'target',x,y,z,flush=True)
    q.assert_(math.dist(pos,[x,y,z])<82,('Return point',pos,x,y,z))
    q.equal('player.IsInInterior',0)
    q.equal('player.GetDead',0)
    return enter,leave

def tour(q,ns):
    data=json.loads((WORK/'roads.json').read_text())['roads']
    complete={}
    q.call('Begin','0 1')
    q.equal('GetGlobalValue FCWActive',1)
    failures=q.script_check()
    q.assert_(not failures,failures)
    for n in ns:
        complete[n]=visit(q,REGIONS[n-1],data[n-1]['inside'])
        print('Interior controllers',complete,flush=True)
    q.assert_(all(all(result) for result in complete.values()),complete)

def inspect_court(q):
    from waste_driver import external
    from waste_span import post
    # Come into view from the approach first, then inspect the inside face
    # and return through the same native garage courtyard.
    r=REGIONS[1]
    door=base(r)+1
    q.move(r.world+8,0,3502,18,None,4)
    q.go('set GameHour to 13.25')
    q.go('fw FCWR2Sky')
    time.sleep(2.4)
    dismiss(q,'court')
    for label,dx,dy,theta,dip in [('long',-1610,2518,144,-7),
                                   ('street',-1680,32,90,-4),
                                   ('entry',-278,58,105,-8),
                                   ('threshold',-89,39,114,0)]:
        q.head()
        q.move(door,dx,dy,20,None,2.5)
        face(q,theta,dip)
        p=where(q)
        print('Courtyard',label,p,'heading',q.get('player.GetAngle Z'),flush=True)
        q.snap('court-'+label)
        if label=='street':
            neutral(q)
            turn=(q.get('player.GetAngle Z')-90+180)%360-180
            with external(q,f'0 23 0 {turn} -34 0'):
                q.snap('court-air')
    ok=use(q,door,base(r))
    back=use(q,door+1,r.world)
    q.assert_(ok and back,('Entrance and exit',ok,back))
    face(q,114,0)
    time.sleep(1)
    q.snap('court-return')
