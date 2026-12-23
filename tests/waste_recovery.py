"""Stranding, field repair and paid recovery on the same hired car.

The fixture deliberately starts three one-hit-left challenges at 99 wear
in the private game. No damage or cargo outcome is written by the test.
"""
import time
from waste_cases import probe,aim,activate,show
from waste_rooms import dismiss
from waste_playtest import REGIONS

def wait_car(q,car,value):
    for n in range(38):
        if probe(q,car)==value:return
        time.sleep(.28)
    show(q,car)
    raise RuntimeError(('Driving state',probe(q,car),value))

def recover(q,car):
    r=REGIONS[0]
    q.head(-7)
    q.go('player.SetGhost 0')
    q.go('player.RestoreAV Health 300')
    q.go('player.AddItem Caps001 550 1')
    cargo=probe(q,car,8)
    def count(form):return int(q.get('player.GetItemCount '+form))
    def scrap(n):
        change=n-count('SpareParts')
        if change:
            q.go('player.'+('AddItem' if change>0 else 'RemoveItem')+' SpareParts %d 1'%abs(change))
        if change:
            time.sleep(.45)
            print('Scrap transaction',change,count('SpareParts'),'driving',probe(q,car),probe(q,car,10),
                  'condition',q.global_('Recovery'),probe(q,car,9),'menu',q.get('GetActiveMenuMode'),flush=True)
        q.until('player.GetItemCount SpareParts',n,2)
    def collision(n):
        q.equal('player.AuxVarGetRef "_FCWCar"',car)
        q.equal('player.AuxVarGetRef "_FCWWearOwner"',car)
        q.assert_(probe(q,car)==3,'Boarded')
        scrap(n)
        q.set('Wear',99)
        q.equal('GetGlobalValue FCWWear',99)
        before=(probe(q,car,3),q.get('player.GetAV Health'),q.global_('Heat'))
        q.call('Hit','3 0')
        q.until('GetGlobalValue FCWWear',74 if n else 100)
        time.sleep(1.85)
        after=(probe(q,car,3),q.get('player.GetAV Health'),q.global_('Heat'))
        print('Wire hit',n,before,after,q.global_('Wear'),probe(q,car,9),probe(q,car,0),flush=True)
        q.assert_(probe(q,car,9)==(74 if n else 100),'Damage on this vehicle')
        q.assert_(after[0]<=before[0]-95 and after[1]<before[1] and after[2]==before[2]+1,'Damage fuel health heat')
        q.equal('GetGlobalValue FCWRecovery',0 if n else 1)
        q.equal('player.GetItemCount SpareParts',0)
        wait_car(q,car,3 if n else 0)
        q.assert_(probe(q,car,8)==cargo,'Lost contents at breakdown')
        dismiss(q,'broken')
        q.snap('impact-'+str(int(after[2])))
    collision(3)
    collision(0)
    q.equal('player.AuxVarGetRef "_FCWLost"',car)
    # Approach and activate the same reference with three spare parts.
    scrap(3)
    q.go(f'player.MoveTo {car} 119 0 14')
    q.head(-4)
    time.sleep(1.6)
    probe(q,car,1)
    wait_car(q,car,3)
    q.until('GetGlobalValue FCWRecovery',0)
    q.equal('GetGlobalValue FCWWear',74)
    q.equal('player.GetItemCount SpareParts',0)
    q.assert_(probe(q,car,9)==74,'Repair attached to car')
    q.assert_(probe(q,car,8)==cargo,'Recover in place')
    print('Reboard repair',probe(q,car,9),probe(q,car,8),flush=True)
    collision(0)
    caps=count('Caps001')
    q.call('Service','3')
    q.equal('GetGlobalValue FCWRecovery',1)
    q.equal('player.GetItemCount Caps001',caps)
    q.go('player.SetGhost 1')
    q.move(r.world+9,101,0,11,270,4)
    dismiss(q,'before-garage')
    if not aim(q,q.id(r.world+9),True):activate(q,r.world+9)
    q.until('GetActiveMenuMode',1001)
    q.snap('garage')
    # Select the last entry or cancel to leave the actual menu open/close
    # check separate from the payment amounts and duplicate charge checks.
    q.xr('btn b press 189')
    time.sleep(.63)
    if q.get('GetActiveMenuMode')==1001:
        q.xr('btn a press 189')
        time.sleep(.77)
    q.until('GetActiveMenuMode',0)
    q.equal('GetGlobalValue FCWRecovery',1)
    q.equal('player.GetItemCount Caps001',caps)
    q.equal('player.AuxVarGetRef "_FCWGarage"',q.id(r.world+11))
    q.call('Service','3')
    q.until('GetGlobalValue FCWRecovery',0)
    q.equal('player.GetItemCount Caps001',caps-160)
    q.equal('GetGlobalValue FCWWear',15)
    time.sleep(2)
    show(q,car)
    q.assert_(probe(q,car,5)<1190 and probe(q,car,9)==15,'Car back at the garage')
    q.assert_(probe(q,car,8)==cargo,'Towed trunk')
    q.call('Service','3')
    q.equal('player.GetItemCount Caps001',caps-160)
    q.call('Service','0')
    q.equal('player.GetItemCount Caps001',caps-220)
    q.assert_(probe(q,car,9)==0,'Service repair')
    q.call('Service','0')
    q.equal('player.GetItemCount Caps001',caps-220)
    fuel=probe(q,car,3)
    cost=1+min(1500,4500-fuel)//50
    q.call('Service','1')
    q.equal('player.GetItemCount Caps001',caps-220-cost)
    q.assert_(probe(q,car,3)==min(4500,fuel+1500),'Amount purchased')
    before=count('Stimpak'),count('WaterPurified')
    q.call('Service','2')
    q.equal('player.GetItemCount Caps001',caps-258-cost)
    q.equal('player.GetItemCount Stimpak',before[0]+1)
    q.equal('player.GetItemCount WaterPurified',before[1]+1)
    q.assert_(probe(q,car,8)==cargo,'Unchanged cargo')
    q.move(r.world+11,-393,-215,5,60,1.35)
    q.snap('tow')
    print('Garage finished',q.global_('Wear'),probe(q,car,3),cost,probe(q,car,8),flush=True)
