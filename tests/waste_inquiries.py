"""Native street conversations, actual trades and note-driven follow-ups.

The short checks stage journal entries to exercise permutations in isolation.
The live branch takes the notes off real containers, and uses the same
controller-only dialog and house paths that a player uses.
"""
import json
import math
import time
from waste_playtest import WORK,REGIONS
from waste_rooms import dismiss,where,face,neutral
from waste_cases import aim
from waste_side import ordered,visit
from wastes.crosscountry.witnesses import WITNESSES,TRADERS
from wastes.crosscountry.waysides import key
from pete_scene import advance

def locate(q,r,person,tag):
    actor=person['id']
    x,y,z,yaw=person['point']
    u=math.sin(math.radians(yaw))
    v=math.cos(math.radians(yaw))
    q.head()
    q.move(actor,98*u,98*v,9,None,3.3)
    q.until('player.GetParentWorldspace',q.id(r.world),16)
    dismiss(q,tag)
    q.until('GetGlobalValue FCWRegion',r.number)
    name=r.key+person['role']
    q.equal(name+'.HasLoaded3D',1)
    q.equal(name+'.GetDead',0)
    actual=[q.get(name+'.GetPos '+k) for k in 'XYZ']
    distance=math.dist((x,y,z),actual)
    print('Street actor',tag,actual,'offset',round(distance,1),'player',where(q),
          'package',q.get(name+'.GetCurrentAIPackage'),flush=True)
    q.assert_(distance<144 and abs(actual[2]-z)<55,(tag,'walked off',actual,person))
    return q.id(actor)

def open_talk(q,r,p,tag,photo=False):
    target=locate(q,r,p,tag)
    neutral(q)
    q.assert_(aim(q,target,True),('No focus',tag,target))
    q.until('GetActiveMenuMode',1009)
    q.equal('GetMenuTargetRef 1009',target)
    q.head(-4,q.aim_yaw)
    if photo:q.snap(tag+'-hi')
    time.sleep(5)
    q.equal('GetActiveMenuMode',1009)
    if photo:
        side=q.core().get('dialogueSideDegrees',0)
        q.head(-11,q.aim_yaw+(36 if side<0 else -32))
        time.sleep(.44)
        q.snap(tag+'-choices')
    return target

def leave(q,tag):
    for _ in range(3):
        if not q.get('GetActiveMenuMode'):break
        q.xr('btn b press 170')
        time.sleep(.93)
    q.until('GetActiveMenuMode',0,3)
    q.head()
    q.equal('player.GetDead',0)
    print('Street exit',tag,flush=True)

def trade(q,r,p):
    label=f'market{r.number}'
    vendor=r.key+'Vendor'
    stock=vendor+'.GetItemCount '
    target=open_talk(q,r,p,label,True)
    q.assert_(q.get(stock+'Caps001')>=150,'Merchant float')
    q.assert_(q.get(stock+'SpareParts')>=2,'Merchant parts')
    q.xr('btn a press 172')
    time.sleep(4)
    mode=q.get('GetActiveMenuMode')
    print('Street barter',label,mode,target,flush=True)
    q.snap(label+'-trade')
    q.assert_(mode not in (0,1009),('Store failed to open',label,mode))
    leave(q,label)

def choose(q,r,p,step,paid=False,photo=False):
    label=f'question{r.number}-{step}'
    state='GetGlobalValue '+r.key+'CaseState'
    open_talk(q,r,p,label,photo)
    if step==2 and not paid:advance(q.xr,1)
    q.xr('btn a press 172')
    time.sleep(1.2)
    q.head(-4,q.aim_yaw)
    if photo:q.snap(label+'-line')
    observed=q.get(state)
    print('Street reply',label,paid,observed,flush=True)
    q.assert_(observed in ((1,2,3) if step==1 else (4,6) if paid else (5,7)),
              ('Wrong outcome',label,paid,observed))
    time.sleep(12 if step==1 else 10)
    leave(q,label)

def report(q,r,street,mode):
    n=r.number
    k=r.key+'Case'
    w=WITNESSES[n-1]
    actor=street['people'][1]
    paid=mode in ('sell','deal')
    live=mode in ('sell','trace')
    first,second=w.clues
    print('Inquiry',n,w.title,mode,'clues',w.clues,flush=True)
    def wait(s,v):q.until('GetGlobalValue '+k+s,v)
    def note(i):
        q.go('player.AddNote '+key(r,i)+'Note')
        time.sleep(.36)
        q.equal('player.GetHasNote '+key(r,i)+'Note',1)
    def answer(state):
        q.set(f'R{n}CaseState',state)
        time.sleep(.6)
    if live:choose(q,r,actor,1,photo=True)
    else:
        locate(q,r,actor,'short'+str(n))
        if n%2==0:note(first)
        answer(1)
    if live or n%2:
        wait('Stage',10)
        q.equal('GetStage '+k+'Job',10)
        for i in (10,11):q.equal('GetObjectiveDisplayed '+k+'Job '+str(i),1)
    if live:
        for ix in ordered(r):
            visit(q,r,street['shops'][ix],False,walk=True)
            q.equal('player.GetHasNote '+key(r,ix)+'Note',1)
            if paid and ix in w.clues:break
    else:
        if n%2:note(first)
        wait('State',2)
        q.equal('GetObjectiveCompleted '+k+'Job 10',1)
        q.equal('GetObjectiveCompleted '+k+'Job 11',0)
        if not paid:note(second)
    wait('State',2 if paid else 3)
    wait('Stage',20)
    q.equal('GetStage '+k+'Job',20)
    q.equal('GetObjectiveDisplayed '+k+'Job 20',1)
    if not paid:
        for i in (10,11):q.equal('GetObjectiveCompleted '+k+'Job '+str(i),1)
    item,count=(0xf,36+4*n) if paid else w.gift
    def before():
        return [q.get(f'player.GetItemCount {item:08X}'),q.global_('Rep'),q.global_('Payout')]
    cash,rep,pay=before()
    if live:choose(q,r,actor,2,paid,True)
    else:answer(6 if paid else 7)
    wait('State',4 if paid else 5)
    wait('Stage',100)
    q.equal('GetStage '+k+'Job',100)
    q.equal('GetQuestCompleted '+k+'Job',1)
    expected=[cash+count,rep+(-1 if paid else 1),pay+(count if paid else 0)]
    q.assert_(before()==expected,('Reward',n,before(),expected))
    q.call('Evidence'+str(n))
    q.call('Evidence'+str(n))
    q.assert_(before()==expected,('Duplicate reward',n,before(),expected))
    print('Inquiry result',n,w.title,'paid' if paid else 'both',expected,flush=True)

def run(q,case):
    mode=case.rstrip('12345678')
    streets=json.loads((WORK/'roads.json').read_text())['roads']
    q.go('tdetect')
    q.go('SetGS iXPBase 30000')
    q.call('Begin','0 1')
    failures=q.script_check()
    q.assert_(not failures,failures)
    for n in map(int,case[len(mode):] or '12345678'):
        r=REGIONS[n-1]
        street=streets[n-1]
        q.go('set GameHour to '+('13.4' if n%2 else '21.1'))
        if mode=='market':trade(q,r,street['people'][0])
        else:report(q,r,street,mode)
