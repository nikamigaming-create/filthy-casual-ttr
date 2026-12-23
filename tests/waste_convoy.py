"""Continuous tests. The driver can fail, break down, die or finish.

'checkpoint' and 'nightshift' use a separate mounted start for isolation.
'relay' and 'coast' begin on foot next to the Goodsprings hiring desk.
'bypass' leaves from Jean. No script call to travel, replenish or repair
the car is permitted here. Stick, grips and triggers own every mile.
"""
import math
import time
import json
from waste_cases import aim,hire,probe,show
from waste_driver import Wheel
from waste_playtest import WORK,REGIONS,GATES
from waste_road import Patrol,Lane,Surface,wrap,Junctions
from waste_rooms import neutral,where,dismiss

def walk_to(q,goal):
    for i in range(12):
        neutral(q)
        pos=where(q)
        dx,dy=goal[0]-pos[0],goal[1]-pos[1]
        d=math.hypot(dx,dy)
        if d<24:return
        angle=math.degrees(math.atan2(dx,dy))
        yaw=wrap(q.get('player.GetAngle Z')-angle)
        q.head(-10,yaw)
        time.sleep(.19)
        try:
            q.xr('stick l 0 .62')
            time.sleep(max(.04,min(1.17,(d-15)/311)))
        finally:q.xr('stick l 0 0')
        time.sleep(.27)
        print('Road approach',i,pos,'to',goal,'distance left',round(d,1),flush=True)
    q.snap('approach-blocked')
    raise AssertionError(('Approach blocked',pos,goal))

def embark(q,mode):
    gate=1 if mode in ('bypass','layover') else 0
    q.go('player.SetWeaponOut 0')
    q.go('player.SetGhost 0')
    q.go('set GameHour to 8.55')
    car=hire(q,gate,strict=True)
    show(q,car)
    cx,cy,cz=[probe(q,car,k) for k in (11,12,13)]
    a=math.radians(GATES[gate].angle)
    c,s=math.cos(a),math.sin(a)
    q.assert_(math.dist([cx,cy],where(q)[:2])<1120,'Parking space')
    cargo=probe(q,car,8)
    if mode=='loaded':
        # Known manifest at the hiring desk. No inventory commands once
        # this fixture has been loaded into the parked rental.
        probe(q,car,7)
        cargo+=7
        q.assert_(probe(q,car,8)==cargo,'Load seven stimpaks')
    board(q,car,cx,cy,c,s,cargo)
    wheel=Wheel(q,car)
    q.xr('head pose 0 1.14 0 0 -13 0')
    wheel.grip()
    try:
        q.xr('trigger r .55')
        for _ in range(80):
            time.sleep(.11)
            p=wheel.road()
            if p.get('y',0)>51000:break
    finally:wheel.stop(True)
    arrival(q,car,1,cargo)
    crossing(q,car,mode)

def board(q,car,cx,cy,c,s,cargo,side=1):
    for i,(u,v) in enumerate(((126,8),(99,36),(125,-32))):
        u*=side
        walk_to(q,[cx+c*u+s*v,cy-s*u+c*v])
        neutral(q)
        if not aim(q,car,True,prepare=True,align=True):
            q.snap('board-miss'+str(i))
            continue
        q.snap('board-car')
        q.xr('btn a press 180')
        time.sleep(.94)
        for j in range(16):
            menu=q.get('GetActiveMenuMode')
            state=probe(q,car)
            print('Road boarding',j,menu,state,flush=True)
            if state==3:break
            if menu:
                q.snap('board-dialog')
                raise AssertionError(('Unexpected boarding screen',menu))
            time.sleep(.5)
        if state==3:break
    show(q,car)
    q.assert_(probe(q,car)==3,'Motor pool boarding')
    q.assert_(probe(q,car,8)==cargo,'Cargo on boarding')

def arrival(q,car,zone,cargo):
    world=q.id(REGIONS[zone-1].world) if zone<=8 else '0607EA1F'
    q.until('player.GetParentWorldspace',world,21)
    q.until('GetGlobalValue FCWLock',0,14)
    q.until('GetGlobalValue FCWRegion',zone,12)
    q.equal('GetGlobalValue FCWPasses',min(zone,8))
    time.sleep(.68)
    dismiss(q,'coast'+str(zone))
    q.equal('GetActiveMenuMode',0)
    q.equal('player.GetDead',0)
    q.assert_(probe(q,car)==3,('Driver lost',zone))
    q.assert_(probe(q,car,4)==world,('Car in wrong world',zone))
    q.assert_(probe(q,car,5)<170,('Separated from driver',zone))
    q.assert_(probe(q,car,8)==cargo,('Trunk changed',zone))
    print('Road arrival',zone,where(q),world,'heading',probe(q,car,6),'wear',probe(q,car,9),
          'fuel',probe(q,car,3),'HP',q.get('player.GetAV Health'),'cargo',cargo,flush=True)

def condition(q,car,n,label):
    data=dict(hp=q.get('player.GetAV Health'),cash=q.get('player.GetItemCount Caps001'),
              metal=q.get('player.GetItemCount SpareParts'),fuel=probe(q,car,3),
              heat=q.global_('Heat'),charged=q.global_(f'R{n}Toll'),
              wear=q.global_('Wear'),threat=q.global_(f'R{n}Threat'),night=q.global_('Night'),
              recovery=q.global_('Recovery'),active=q.global_('Active'))
    print('Road condition',n,label,data,flush=True)
    return data

def inspect_toll(q,car,n,state,fee):
    result=condition(q,car,n,'south' if fee==2 else 'north')
    q.assert_(result['heat']==state['heat']+1 and result['charged']==state['charged']+fee,
              ('Unmarked checkpoint',state,result))
    q.assert_(result['fuel']<state['fuel'],('No fuel loss',state,result))
    q.assert_(result['wear']==probe(q,car,9) and
              (result['wear']>state['wear'] or state['metal']-result['metal']>=3),
              ('Wear did not persist',state,result))
    q.equal('player.GetDead',0)
    return result

def crossing(q,car,mode):
    roads=json.loads((WORK/'roads.json').read_text())['roads']
    short=mode in ('checkpoint','nightshift')
    bypass=mode in ('bypass','layover','junctions')
    last=1 if short or mode in ('relay','loaded','layover','junctions') else 8
    cargo=probe(q,car,8)
    for n in range(1,last+1):
        area=REGIONS[n-1]
        mask=int(q.global_(f'R{n}Layout'))-1
        q.assert_(0<=mask<16,('Route mask',n,mask))
        q.equal('GetGlobalValue FCWRecovery',0)
        q.equal('player.GetDead',0)
        surface=Surface(area)
        q.xr('head pose -.012 1.14 .02 0 -13 0')
        wheel=Wheel(q,car)
        wheel.grip()
        drive=Patrol(wheel,Junctions(surface,mask) if mode=='junctions' else Lane(surface,mask,bypass))
        checkpoints=roads[n-1]['approaches']
        before=condition(q,car,n,'entry')
        try:
            print('Road leg',mode,n,area.name,'mask',mask,'branch',bypass,'tolls',checkpoints,flush=True)
            if not bypass:
                for fee,at in enumerate(checkpoints,1):
                    drive.go(at-2550,top=17,limit=245)
                    before=inspect_toll(q,car,n,before,fee)
                    if short:break
            if mode=='layover' or mode=='bypass' and n in (2,4,6,8):
                stop=area.town_y+(914 if area.town_y>=0 else -914)
                drive.go(stop+2380,top=15,limit=325)
                drive.go(stop+305,top=7,limit=24)
                wheel.stop(True)
                service(q,area,car,cargo,stop)
                if mode=='layover':
                    q.assert_(max(abs(s[4]) for s in drive.samples)<270,'Off the service road')
                    q.equal('GetGlobalValue FCWHeat',before['heat'])
                    return
                wheel=Wheel(q,car)
                q.xr('head pose 0 1.14 0 0 -13 0')
                wheel.grip()
                drive.w=wheel
                drive.fresh=time.monotonic()
            if not short:
                drive.go(-area.mouths+1210,top=17,limit=540 if mode=='junctions' else 325)
                # The final straight leads into a new world. No stale
                # coordinate or grip should feed the next steering loop.
                q.xr('trigger l 0','trigger r .39')
                deadline=time.monotonic()+13
                while time.monotonic()<deadline:
                    p=wheel.road()
                    if p and p['y']>-area.mouths+11000:break
                    time.sleep(.04)
                else:raise RuntimeError(('Missed exit',n,p))
        except (AssertionError,RuntimeError) as exc:
            q.xr('trigger l 0','trigger r 0')
            print('Road interruption',n,str(exc),wheel.road(),flush=True)
            condition(q,car,n,'failure')
            q.snap('interrupted'+str(n))
            raise
        finally:
            wheel.stop(True)
            drive.report()
        q.assert_(max(abs(s[4]) for s in drive.samples)<270,('Off pavement',n))
        if short:
            q.snap('past-toll')
            q.equal('GetGlobalValue FCWRegion',1)
            q.equal('GetGlobalValue FCWPasses',1)
            q.equal('GetGlobalValue FCWWon',0)
            q.assert_(probe(q,car)==3,'Unseated at toll')
            q.assert_(probe(q,car,8)==cargo,'Lost cargo at toll')
            q.equal('GetGlobalValue FCWNight',int(mode=='nightshift'))
            return
        arrival(q,car,n+1,cargo)
        if mode=='junctions':
            q.assert_(drive.lane.seen=={-1,1},'Cross both streets')
            q.assert_(abs(where(q)[0])<410,'Rejoin the main highway')
        if mode=='loaded':
            after=condition(q,car,n,'border')
            for key in ('wear','cash','metal','heat','charged','recovery'):
                q.assert_(after[key]==before[key],('Border changed',key,before,after))
            q.assert_(probe(q,car,9)==before['wear'],'Wear reset at border')
            q.assert_(0<after['fuel']<before['fuel'],'Fuel reset at border')
            q.assert_(0<after['hp']<=before['hp'],'Health restored at border')
        if bypass:q.equal('GetGlobalValue FCWHeat',before['heat'])
        q.snap('crossing'+str(n+1))
    if last==8:
        q.equal('GetGlobalValue FCWActive',0)
        q.equal('GetGlobalValue FCWWon',1)
        q.equal('GetGlobalValue FCWLoan',0)
        q.assert_(q.global_('Payout')>=315,'Missing fare or deposit refund')

def lamps(q,car):
    """Check actual night/day attachment, including a second night and exit."""
    from waste_recovery import wait_car
    from waste_driver import external
    wheel=Wheel(q,car)
    cargo=probe(q,car,8)
    q.xr('head pose 0 1.14 0 0 -15 0')
    wheel.grip()
    try:
        for hour,night,title in ((None,1,'lamps'),(14.2,0,'noon'),(22.2,1,'relit')):
            if hour is not None:q.go('set GameHour to '+str(hour))
            q.until('GetGlobalValue FCWNight',night)
            q.until('GetGlobalValue FCWLamps',3*night)
            time.sleep(1.6)
            node=probe(q,car,14)
            children=[probe(q,car,i) for i in (15,16,17)]
            offsets=[probe(q,car,i) for i in (18,19,20)]
            print('Night',title,car,'scale',node,'children',children,'world y offsets',offsets,flush=True)
            q.assert_((node>0)==bool(night),(title,'lamp node',node))
            q.assert_(probe(q,car)==3 and probe(q,car,8)==cargo,'Remain aboard with cargo')
            q.equal('GetActiveMenuMode',0)
            q.assert_(wheel.report()['grabbed']==[1,1],'Hands remain on wheel')
            q.snap(title)
            if title=='lamps':
                # Same weather, fixed car, fixed camera. Only the light
                # rig is temporarily absent for this diagnostic pair.
                with external(q,'4.8 7.1 3.4 17 -27 0'):
                    q.snap('road-light')
                    try:
                        q.set('Track',0)
                        q.until('GetGlobalValue FCWLamps',0)
                        time.sleep(.65)
                        q.snap('road-dark')
                    finally:q.set('Track',1)
                    q.until('GetGlobalValue FCWLamps',3)
            q.assert_(children==[night]*3,('Point light count',children))
            q.assert_(probe(q,car,21)==night,('Roadster dash lighting',title))
            if night:
                q.assert_(all(-1140<v<-351 for v in offsets[:2]) and -2190<offsets[2]<-1055,
                          ('Headlights not on road ahead',offsets))
    finally:wheel.stop(True)
    q.xr('btn b press 240')
    wait_car(q,car,0)
    q.until('GetGlobalValue FCWLamps',0)
    time.sleep(.7)
    q.assert_(probe(q,car,14)<=0,'Lamps left attached after dismount')
    q.assert_([probe(q,car,i) for i in (15,16,17)]==[0,0,0],'Stray light or lamp node')
    q.assert_(probe(q,car,21)==0,'Stray Roadster dash light')
    q.assert_(probe(q,car,8)==cargo,'Trunk after dismount')
    q.equal('GetActiveMenuMode',0)
    q.equal('player.GetDead',0)

def service(q,area,car,cargo,stop):
    """Leave the actual parked vehicle and pay at the street counter."""
    from waste_recovery import wait_car
    from pete_scene import advance
    from waste_hike import sidewalk
    fuel=probe(q,car,3)
    caps=q.get('player.GetItemCount Caps001')
    add=min(1500,4500-fuel)
    price=1+int(add//50)
    q.assert_(0<add and caps>=price,'Refuel possible')
    q.equal('GetActiveMenuMode',0)
    q.xr('btn b press 244')
    wait_car(q,car,0)
    time.sleep(.94)
    q.until('GetActiveMenuMode',0)
    q.until('GetGlobalValue FCWLamps',0)
    x,y=[probe(q,car,i) for i in (11,12)]
    side=area.side
    counter=q.id(area.world+9)
    gap=q.get('player.GetDistance '+counter)
    print('Road parking',area.number,(x,y),where(q),gap,'fuel',fuel,'cash',caps,flush=True)
    q.assert_(gap<1500 and abs(y-stop)<790,'Parked near counter')
    q.head()
    q.snap('parked'+str(area.number))
    # If the driver steps out on the far side, walk around the boot.
    if (where(q)[0]-x)*side>0:
        sidewalk(q,(x+188*side,y+341),'boot')
        sidewalk(q,(x-196*side,y+341),'other-side')
    sidewalk(q,(area.lane-side*307,stop),'forecourt')
    sidewalk(q,(area.lane-side*556,stop),'till')
    q.assert_(aim(q,counter,True,align=True),'Garage button')
    q.until('GetActiveMenuMode',1001)
    q.equal('player.AuxVarGetRef "_FCWGarage"',q.id(area.world+11))
    advance(q.xr,1)
    q.snap('refuel'+str(area.number))
    q.xr('btn a press 176')
    q.until('GetActiveMenuMode',0)
    time.sleep(1.2)
    print('Road pit stop',area.number,'charge',caps-q.get('player.GetItemCount Caps001'),
          'expected',price,'fuel added',probe(q,car,3)-fuel,'expected',add,flush=True)
    q.equal('player.GetItemCount Caps001',caps-price)
    q.assert_(probe(q,car,3)==fuel+add,'Fuel quantity')
    q.assert_(probe(q,car,8)==cargo,'Unchanged cargo')
    q.equal('player.GetDead',0)
    q.head()
    sidewalk(q,(x-235*side,y),'driver-door')
    angle=math.radians(probe(q,car,6))
    board(q,car,x,y,math.cos(angle),math.sin(angle),cargo,side)
    q.equal('player.GetItemCount Caps001',caps-price)
    q.equal('GetGlobalValue FCWRecovery',0)
    q.assert_(fuel+add-36<=probe(q,car,3)<=fuel+add,'Fuel on reboarding')
