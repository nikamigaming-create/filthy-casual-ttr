"""Gate coverage. Position at dispatch for each independent transition.

This exercises the native activator, menu, teleport, landing and ledger.
Mileage between dispatches is measured separately by waste_road.py.
"""
import math
import time
from waste_playtest import GATES,REGIONS
from waste_cases import activate

def world(q,area):
    if area==0:return '000DA726'
    if area==9:return '0607EA1F'
    return q.id(REGIONS[area-1].world)

def post(q,i,area=None):
    g=GATES[i]
    next_=GATES[g.link]
    angle=math.radians(g.angle)
    q.head(-5)
    q.move(g.base+2,-92*math.sin(angle),-92*math.cos(angle),15,None,2.15)
    q.until('player.GetParentWorldspace',world(q,g.area))
    q.until('GetGlobalValue FCWRegion',g.area)
    distance=q.get('player.GetDistance '+q.id(g.base+2))
    q.assert_(0<distance<175,('Dispatch',g,distance))
    # A tutorial and a perk alert may queue on the same first discovery.
    # Clear only pre-existing notices before activating the actual post.
    for n in range(3):
        if q.get('GetActiveMenuMode')!=1001 or q.global_('Map') or q.global_('Action'):break
        print('Acknowledging pre-dispatch alert',i,n,flush=True)
        q.snap(f'vanilla{i}-{n}')
        q.xr('btn a press 210')
        time.sleep(1.15)
    q.until('GetActiveMenuMode',0)
    if area is not None:q.assert_(area==g.area,(i,area))
    print('At',i,g.area,g.title,'to',next_.area,'via',g.link,'distance',distance,'loaded',q.get(g.key+'Walk.HasLoaded3D'),flush=True)
    q.assert_(activate(q,g.base+2)==1,'Scripted activation')
    if q.global_('Map')!=i+1:
        time.sleep(.65)
        print('Dispatch snapshot',q.call('Zone'),q.get('GetActiveMenuMode'),q.get('player.GetDistance '+g.key+'Walk'),
              [(key,q.global_(key)) for key in ('Active','Region','AtGate','Action','Track','Map','Passes','Lock')],flush=True)
        q.snap('problem')
    q.until('GetGlobalValue FCWMap',i+1)
    q.until('GetActiveMenuMode',1001)
    time.sleep(.48)
    q.xr('btn a press 180')
    time.sleep(1.4)
    if q.get('GetActiveMenuMode')==1001 and q.global_('Map')==i+1:
        print('One more menu at gate',i,flush=True)
        q.snap('confirm'+str(i))
        q.xr('btn a press 175')
        time.sleep(.9)
    q.until('player.GetParentWorldspace',world(q,next_.area),22)
    q.until('GetGlobalValue FCWLock',0)
    q.until('GetGlobalValue FCWRegion',next_.area)
    q.until('GetGlobalValue FCWActive',int(not next_.border))
    q.assert_(q.get('player.GetDistance '+q.id(next_.base+1))<175,'Exit shoulder')
    q.equal('player.GetDead',0)
    if g.border or next_.border:
        print('Border',i,'trip',q.global_('Trip'),'won',q.global_('Won'),'payout',q.global_('Payout'),
              'passes',q.global_('Passes'),'menu',q.get('GetActiveMenuMode'),flush=True)
    return next_.area

def span(q):
    # Keep the level-up screen from blocking the third crossing. Process
    # memory of the throwaway QA game only. Rewards still award full XP.
    q.go('SetGS iXPBase 30000')
    used=set()
    decks=[]
    caps=q.get('player.GetItemCount Caps001')
    for index,(origin,dest,side) in enumerate([(0,9,0),(9,0,1),(0,9,1),(9,0,0)]):
        step=1 if origin==0 else -1
        pos=origin
        postings=[side if not origin else 2+side]
        for area in range(origin+step,dest,step):postings.append(4*area+(2 if step>0 else 0)+side)
        q.go('set GameHour to '+('10.42' if index%2==0 else '22.16'))
        roll=[]
        for j,i in enumerate(postings):
            pos=post(q,i,pos)
            used.add(i)
            q.equal('GetGlobalValue FCWTrip',index+1)
            q.equal('GetGlobalValue FCWPasses',min(8,j+1))
            if pos!=dest:
                threat=q.global_(f'R{pos}Threat')
                count=q.global_(f'R{pos}Charge')
                q.assert_(threat in range(6) and count in range(2,6),(pos,threat,count))
                q.equal('GetGlobalValue FCWNight',index%2)
                from waste_atlas import verify
                layout=verify(q,REGIONS[pos-1])
                if decks:
                    last=decks[-1][pos-1][2]
                    q.assert_(layout%4!=last%4 and layout//4!=last//4,(pos,last,layout))
                roll.append([int(threat),int(count),layout])
                if index==0 and pos in (2,5,7,8):q.snap('post'+str(pos))
            else:
                q.equal('GetGlobalValue FCWWon',index+1)
                q.equal('GetGlobalValue FCWPayout',240)
                q.equal('player.GetItemCount Caps001',caps+240*(index+1))
                if index<2:q.snap('exit'+str(pos))
        print('Journey',index+1,'gates',postings,'threats and counts',roll,flush=True)
        decks.append(roll if step>0 else roll[::-1])
    q.assert_(used==set(range(36)),used)
    q.assert_(len({str(item) for item in decks})==4,decks)
    # A retreat pays nothing. Results and loot must not multiply on backtracks.
    post(q,0)
    post(q,6)
    post(q,9)
    post(q,5)
    q.equal('GetGlobalValue FCWPasses',2)
    q.equal('GetGlobalValue FCWWon',4)
    q.equal('player.GetItemCount Caps001',caps+960)
