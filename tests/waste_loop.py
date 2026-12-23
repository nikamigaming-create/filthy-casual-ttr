"""Freeway acceptance from both directions. Private fixture only.

Use the normal landing script to set up each independent approach. Never move
the driver, adjust the car or edit a heading between wheel grip and braking.
"""
from __future__ import annotations
import math,time
import numpy as np
from waste_road import Wheel,Patrol,Lane,Surface,REGIONS
from waste_driver import external
from waste_film import shot,pan,look
from waste_cases import probe,show
from wastes.crosscountry.flyovers import beltway

class Loop(Patrol):
    """Station a 2-D road in the travel direction, including a 90 degree turn."""
    def __init__(self,wheel,rev):
        super().__init__(wheel,None)
        p=np.array(beltway(REGIONS[-1]),dtype=float)
        if rev:p=p[::-1]
        step=np.diff(p,axis=0)
        norm=step/np.linalg.norm(step,axis=1)[:,None]
        tang=np.vstack((norm[0],(norm[:-1]+norm[1:])/2,norm[-1]))
        p+=np.stack((tang[:,1],-tang[:,0]),axis=-1)*326
        if not rev:
            # Blend in from the lay-by. Leave the sign on the near shoulder.
            p=np.vstack(([-5820,0],[-5820,-5480],[-5864,-6320],[-6144,-7830],
                         [-6425,-9510],p[1:]))
        self.route=p
        self.step=np.diff(p,axis=0)
        self.length=np.linalg.norm(self.step,axis=1)
        self.direction2=self.step/self.length[:,None]
        self.station=np.r_[0,np.cumsum(self.length)]
        self.at=0
        self.positions=[]
    def target(self,x,y,speed):
        q=(x,y)-self.route[:-1]
        proj=np.clip(np.sum(q*self.direction2,axis=1),0,self.length)
        e=q-self.direction2*proj[:,None]
        n=np.argmin(np.sum(e*e,axis=1))
        self.at=self.station[n]+proj[n]
        self.positions.append(self.at)
        look=min(1150,max(594,speed*63))
        dst=[np.interp(self.at+look,self.station,col) for col in self.route.T]
        dx,dy=self.direction2[n]
        err=e[n,0]*dy-e[n,1]*dx
        return (*dst,err,math.degrees(math.atan2(dx,dy)))
    def report(self):
        super().report()
        if self.positions:
            print('Beltway length',round(self.positions[-1]-self.positions[0]),'units',
                  'max reversal',round(min(np.diff(self.positions)),1) if len(self.positions)>1 else 0,flush=True)

def staging(q,car,area,tag,turn=None):
    name=f'FCWR{area}'+tag
    q.head(-8)
    if turn is not None:q.go(name+'.SetAngle Z '+str(turn))
    print('Positioning at',name,q.get(name+'.GetAngle Z'),flush=True)
    try:
        move=q.call('Move',f'0 {area} {name} (player.AuxVarGetRef "_FCWLoan")')
        print('Stage',name,move,flush=True)
        q.until('player.GetParentWorldspace',q.id(REGIONS[area-1].world),14)
        q.until('GetGlobalValue FCWLock',0,13)
        q.equal('GetGlobalValue FCWRegion',area)
        time.sleep(1.7)
    finally:
        if turn is not None:q.go(name+'.SetAngle Z 0')
    q.go('set GameHour to 16.21')
    q.go(f'fw FCWR{area}Sky')
    time.sleep(1.4)
    show(q,car)
    q.assert_(probe(q,car)==3 and probe(q,car,5)<170,'Stay seated at fixture')
    q.assert_(probe(q,car,4)==q.id(REGIONS[area-1].world),'Valid fixture')
    q.assert_(probe(q,car,8)>=7,'Inventory kept')
    from waste_rooms import dismiss
    dismiss(q,tag.lower())
    q.until('GetActiveMenuMode',0,7)
    time.sleep(.5)
    look(q,2,-13)
    return Wheel(q,car)

def low(q,car,rev):
    key='return' if rev else 'lower'
    wheel=staging(q,car,8,'BeltEast' if rev else 'BeltWest')
    loop=Loop(wheel,rev)
    print('Low road',key,loop.station[-1],flush=True)
    wheel.grip()
    desired=loop.station[-1]-(5400 if rev else 2490)
    crossing=[]
    def roll():
        start=time.monotonic()
        cue=0
        while time.monotonic()-start<64:
            p=loop.update(12.9 if not rev else 12.2)
            if not p:continue
            if len(loop.samples)==24 and max(v[7] for v in loop.samples)<.15:
                raise AssertionError(('No forward propulsion',wheel.road(),wheel.report()))
            if abs(p['x'])<369 and not crossing:
                crossing.append(q.get('player.GetPos Z'))
                print('Lower crossing',p,crossing,flush=True)
            s=time.monotonic()-start
            if not rev and cue==0 and p['y']<-9050:
                pan(q,-16,-6,1440,.052,1.18,-.036,-2)
                cue=1
            if not rev and cue==1 and p['y']<-15550:
                pan(q,3,-5,1320,-.023,1.155,.024)
                cue=2
            if not rev and cue==2 and p['x']>-2150:
                pan(q,1,6,830,.015,1.152,-.092,.44)
                cue=3
            if not rev and cue==3 and p['x']>-261:
                pan(q,-9,-9,1480,.046,1.133,.017,-1.4)
                cue=4
            if not rev and cue==4 and p['x']>2620:
                pan(q,4,-4,1580,-.02,1.174,-.017,.47)
                cue=5
            if rev and cue==0:
                q.xr('spectator to 3 2.7 6.3 22 -13 -1 5990')
                cue=1
            if rev and cue==1 and p['x']<3060:
                q.xr('spectator to -2.6 1.35 3.05 -28 -6 1 4270')
                cue=2
            if rev and cue==2 and p['x']<-3360:
                q.xr('spectator to -6 12 15 -23 -31 0 6800')
                cue=3
            if loop.at>=desired:break
        wheel.stop()
    try:
        if rev:
            with external(q,'6.6 6.7 10 26 -20 0'):
                shot(q,'fc-belt-'+key,31,roll,sound=True)
        else:
            shot(q,'fc-belt-'+key,32,roll,sound=True)
        q.snap('belt-'+key)
        q.assert_(crossing and 100<crossing[0]<570,('Car must be below bridge',crossing))
        q.assert_(loop.at>=desired,('Incomplete low road',loop.at,desired))
        q.assert_(max(abs(p[4]) for p in loop.samples)<240,'Left lower carriageway')
        q.assert_(sum(p[8]<=0 for p in loop.samples)<len(loop.samples)*.1,'Traction')
        q.assert_(wheel.report()['grabbed']==[1,1],'Both hands still on wheel')
        q.assert_(probe(q,car,8)>=7,'Inventory')
    finally:
        wheel.stop(True)
        loop.report()

def upper(q,car,area):
    tag='cut' if area==1 else 'span'
    r=REGIONS[area-1]
    wheel=staging(q,car,area,'North',180)
    mask=int(q.global_(f'R{area}Layout'))-1
    patrol=Patrol(wheel,Lane(Surface(r),mask))
    wheel.grip()
    crossing=[]
    def top(goal,seconds):
        stop=time.monotonic()+seconds
        while time.monotonic()<stop:
            p=patrol.update(16)
            if p and area==8 and abs(p['y']-r.bridge)<386 and not crossing:
                crossing.append(q.get('player.GetPos Z'))
                print('Upper crossing',p,crossing,flush=True)
            if p and p['y']<goal:break
    try:
        def approach():
            pan(q,2,-2,1620,.024,1.16,.056)
            top(31300,19)
            pan(q,-18,4,1650,.056,1.11,-.11,-2)
            top(29250,5)
            pan(q,-2,-15,1450,0,1.17,.006)
            top(24100,10)
            wheel.stop()
        shot(q,'fc-arch-'+tag,16,approach,sound=True)
        q.assert_(wheel.road()['y']<27700,'Passed under ruin')
        q.snap('arch-'+tag)
        if area==8:
            patrol.go(-6280,16,77)
            wheel.stop()
            with external(q,'4.3 3.2 7.9 25 -14 -1'):
                def high():
                    q.xr('spectator to 11.5 10.3 13.3 36 -23 -2 7500')
                    top(-12400,16)
                    q.xr('spectator to 18.6 24 7.4 64 -44 -1 6350')
                    top(-18700,17)
                    q.xr('spectator to 5.4 5.1 13.8 20 -13 0 5480')
                    top(-23900,14)
                    wheel.stop()
                shot(q,'fc-high',24,high,sound=True)
            q.assert_(crossing and crossing[0]>1000,('Driver on upper deck',crossing))
            q.snap('high')
        q.assert_(wheel.report()['grabbed']==[1,1],'Grip on upper deck')
        q.assert_(max(abs(p[4]) for p in patrol.samples)<228,'Upper road')
    finally:
        wheel.stop(True)
        patrol.report()

def prove(q,car,case):
    if case in ('loop','belt'):low(q,car,False)
    if case in ('loop','east','split'):low(q,car,True)
    if case in ('loop','viaduct','split'):upper(q,car,8)
    if case=='flyover':upper(q,car,1)
