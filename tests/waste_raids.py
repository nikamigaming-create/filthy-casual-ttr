"""Isolated road consequences. Test the six outcomes separately from combat.

The checkpoint visits move the fixture to known references. The road loop
owns the roll, encounter, damage and delivery. No player saves are written.
"""
import time
from waste_playtest import REGIONS
from waste_cases import activate,aim
from waste_span import post
from waste_rooms import dismiss


def count(q,item):
    return int(q.get('player.GetItemCount '+item))


def stock(q,item,amount):
    change=amount-count(q,item)
    if change:
        op='AddItem' if change>0 else 'RemoveItem'
        q.go(f'player.{op} {item} {abs(change)} 1')
    q.until('player.GetItemCount '+item,amount)


def prepare(q,night):
    q.go('SetGS iXPBase 30000')
    q.go('set GameHour to '+('22.16' if night else '10.42'))
    q.assert_(post(q,0,0)==1,'Wrong road')
    q.until('GetGlobalValue FCWNight',int(night))
    q.equal('GetGlobalValue FCWHeat',0)
    q.equal('GetGlobalValue FCWPacked',0)
    q.equal('GetGlobalValue FCWWon',0)
    q.go('player.RestoreAV Health 500')
    print('Road entry',q.global_('R1Layout'),q.global_('R1Threat'),q.global_('R1Charge'),flush=True)


def outcomes(q):
    """Use a safe shoulder for controlled calls to the shipping damage script."""
    prepare(q,False)
    q.go('player.SetGhost 0')
    stock(q,'Caps001',120)
    stock(q,'RadX',1)
    baseline=q.get('player.GetAV Health')
    q.assert_(baseline>75,('Fixture health',baseline))
    for index,(kind,heavy,injury) in enumerate([
            (0,0,0),(1,0,15),(2,0,8),(2,0,14),(3,1,12),(4,1,22),(5,0,8),
            (0,1,33),(3,0,13),(5,1,17)]):
        if index==7:stock(q,'Caps001',0)
        if index==8:
            q.go('set GameHour to 23.15')
            q.until('GetGlobalValue FCWNight',1)
        q.go('player.RestoreAV Health 450')
        # The console reads the request before the queued restore runs.
        # Wait for the actual health value prior to the next injury.
        before=q.until('player.GetAV Health',baseline)
        rads=q.get('player.GetAV RadiationRads')
        cash=count(q,'Caps001')
        q.call('Hit',f'{kind} {heavy}')
        q.until('GetGlobalValue FCWHeat',index+1)
        hurt=before-q.get('player.GetAV Health')
        exposure=q.get('player.GetAV RadiationRads')-rads
        print('Road hit',index,kind,heavy,'health',before,before-hurt,'damage',hurt,'radiation',exposure,flush=True)
        q.assert_(abs(hurt-injury)<.25,(kind,hurt,injury))
        q.equal('player.GetItemCount Caps001',cash-40 if index==0 else cash)
        q.equal('player.GetItemCount RadX',int(index<2))
        q.assert_(abs(exposure-(48 if index==3 else 0))<.25,('Radiation',index,exposure))
    q.equal('player.GetDead',0)
    q.equal('GetGlobalValue FCWWon',0)


def fatal(q):
    """Can a grueling run actually end on the road? Start low, not dead."""
    prepare(q,True)
    q.go('player.SetGhost 0')
    hp=q.get('player.GetAV Health')
    q.assert_(hp>25,('Fixture health',hp))
    q.go(f'player.DamageAV Health {hp-12:g}')
    q.until('player.GetAV Health',12)
    q.equal('player.GetDead',0)
    q.equal('GetGlobalValue FCWPayout',0)
    print('Stranded on foot with 12 HP',flush=True)
    q.call('Hit','3 1')
    q.until('player.GetDead',1,3)
    q.equal('GetGlobalValue FCWWon',0)
    q.equal('GetGlobalValue FCWPayout',0)
    print('Fatal road damage, no payout',flush=True)


def salvage(q):
    """Exercise one-hit and one-cache limits on a real checkpoint loop."""
    prepare(q,False)
    r=REGIONS[0]
    # Keep roaming enemies from confounding the economy check.
    q.move(r.world+0x101,-115,0,19,90)
    q.until('GetGlobalValue FCWHeat',1)
    q.equal('GetGlobalValue FCWR1Toll',1)
    dismiss(q,'cargo')
    initial=count(q,'Caps001')
    q.assert_(aim(q,q.id(r.world+0x101),True,prepare=True),'North freight controller focus')
    q.snap('freight')
    q.xr('btn a press 180')
    q.until('GetGlobalValue FCWPacked',1)
    paid=q.global_('Payout')
    cash=count(q,'Caps001')
    q.assert_(paid>=36 and cash==initial+paid,('Freight',paid,cash,initial))
    for offset in (0x101,0x131):
        q.move(r.world+offset,0,-104,20,0)
        dismiss(q,'cargo')
        q.assert_(activate(q,r.world+offset)==8,('Repeat freight activation',offset))
        q.equal('GetGlobalValue FCWPacked',1)
        q.equal('GetGlobalValue FCWPayout',paid)
    q.until('GetGlobalValue FCWHeat',2)
    q.equal('GetGlobalValue FCWR1Toll',3)
    cash=count(q,'Caps001')
    q.assert_(post(q,4,1)==0,'Return to Mojave')
    q.equal('GetGlobalValue FCWActive',0)
    q.equal('GetGlobalValue FCWWon',0)
    q.equal('player.GetItemCount Caps001',cash)
    q.equal('GetGlobalValue FCWPayout',paid)
    print('Retreat',cash,'caps, kept',paid,'salvage, no fare',flush=True)
    q.assert_(post(q,1,0)==1,'Second departure')
    for key in ('Heat','Payout','Packed','R1Toll'):q.equal('GetGlobalValue FCW'+key,0)
    q.equal('GetGlobalValue FCWTrip',2)
    q.move(r.world+0x101,0,-105,19,0)
    dismiss(q,'new-cargo')
    q.assert_(activate(q,r.world+0x101)==8,'Fresh freight')
    q.until('GetGlobalValue FCWPacked',1)
    q.equal('GetGlobalValue FCWHeat',1)
    q.equal('GetGlobalValue FCWWon',0)


def lockers(q,regions):
    """Walk-up faces at two mirrored checkpoint types. No activation fallback."""
    prepare(q,False)
    misses=[]
    for n in regions:
        r=REGIONS[n-1]
        for ix,key in enumerate(('North','South')):
            marker=r.world+0x101+ix*0x30
            side=(-1)**(n+ix)
            q.move(marker,118*side,0,13,-90*side)
            q.until('GetGlobalValue FCWRegion',n)
            dismiss(q,f'locker{n}-{key}')
            q.until('GetActiveMenuMode',0)
            q.until('GetGlobalValue FCW'+f'R{n}Toll',1 if ix==0 else 3)
            focus=aim(q,q.id(marker),True,prepare=True)
            if not focus or n in (1,8):q.snap(f'locker{n}-{key}')
            if focus:
                q.xr('btn a press 170')
                time.sleep(.94)
                q.until(f'GetGlobalValue FCWR{n}FreightRun',q.global_('Trip'))
            else:misses.append((n,key))
            print('Controller freight',n,key,focus,q.global_('Packed'),flush=True)
        if not misses:q.equal('GetGlobalValue FCWPacked',regions.index(n)+1)
    q.assert_(not misses,('No controller reach',misses))


def attack(q):
    """Normal detection and health. No StartCombat, artificial damage or god mode."""
    prepare(q,True)
    q.assert_(q.global_('R1Charge')>=3,'Night wave')
    q.go('player.SetGhost 0')
    before=q.get('player.GetAV Health')
    q.move(REGIONS[0].world+0x100,0,0,5,None,.85)
    q.until('GetGlobalValue FCWHeat',1)
    alive=[]
    for i in range(5):
        actor=f'FCWR1NorthGun{i}'
        enabled=not q.get(actor+'.GetDisabled')
        q.assert_(enabled==(i<q.global_('R1Charge')),('Roster',actor,enabled))
        if enabled:alive.append(actor)
    q.assert_(any(q.get(a+'.HasLoaded3D') for a in alive),'No live ambushers')
    initial=q.get('player.GetAV Health')
    stop=time.monotonic()+25
    while not q.get('player.IsInCombat') and time.monotonic()<stop:
        if q.get('player.GetDead'):break
        time.sleep(.18)
    q.equal('player.IsInCombat',1)
    print('Night attack',len(alive),'armed actors','health before and at road',before,initial,flush=True)
    q.snap('incoming')
    while time.monotonic()<stop and q.get('player.GetAV Health')>=initial:time.sleep(.4)
    health=q.get('player.GetAV Health')
    print('Night attack damage after toll',initial-health,flush=True)
    q.assert_(health<initial,('No incoming damage',health,initial))
    q.equal('GetGlobalValue FCWHeat',1)
    q.equal('GetGlobalValue FCWWon',0)
