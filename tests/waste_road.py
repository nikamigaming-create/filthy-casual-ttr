"""The Long Haul. Steer through the surveyed paths using real XR controllers.

The simulator supplies grip targets and both pedals only. Telemetry is read
from the driven car. No click-to-travel, heading edits or movement commands.
"""
from __future__ import annotations
import math,time
from dataclasses import dataclass
import numpy as np
from waste_driver import Wheel,external,instrument
from wastes.crosscountry.atlas import Surface,REGIONS

def wrap(a):return (a+180)%360-180

@dataclass
class Lane:
    t:Surface
    mask:int
    branch:bool=False
    def __call__(self,y):
        which=int(y<0)+2*self.branch
        return self.t.route(y,self.branch,self.mask>>which&1)[0]
    def heading(self,y,d):
        return math.degrees(math.atan2(self(y+80*d)-self(y-80*d),160*d))

class Junctions(Lane):
    """Change highways via the signed paved cross streets at both ends.

    A T intersection has a transverse stretch at constant Y. Steering by
    forward Y alone cannot follow it. Aim ahead by distance along the
    centreline, including a turning radius the rental can actually make.
    """
    def __init__(self,t,mask):
        super().__init__(t,mask,True)
        self.turns=[]
        self.cap=17
        r=t.r
        self.fork=r.fork
        self.seen=set()
        radius=760
        a=np.linspace(0,math.pi/2,65)
        for sign in (1,-1):
            y=r.fork
            run=np.arange(y+6400,y+radius,-42)
            out=np.arange(y-radius-30,y-6050,-45)*sign
            approach=np.column_stack((np.zeros(len(run)),sign*run))
            first=np.column_stack((r.side*radius*(1-np.cos(a)),sign*(y+radius*(1-np.sin(a)))))
            across=np.arange(radius+48,abs(r.lane)-radius,47)*r.side
            middle=np.column_stack((across,np.full(len(across),sign*y)))
            second=np.column_stack((r.lane-r.side*radius*(1-np.sin(a)),sign*(y-radius*(1-np.cos(a)))))
            leave=np.array([(self(v),v) for v in out])
            path=np.vstack((approach,first,middle,second,leave))[::sign]
            d=np.r_[0,np.cumsum(np.hypot(*np.diff(path,axis=0).T))]
            self.turns.append((d,path[:,0],path[:,1]))

    def follow(self,x,y,speed):
        self.cap=17
        if abs(abs(y)-self.fork)>3380:
            if abs(y)>self.fork:
                return 0,y-max(720,speed*65),x,180
            return None
        d,px,py=self.turns[int(y<0)]
        ds=np.hypot(px-x,py-y)
        i=int(np.argmin(ds))
        v=d[i]
        if abs(x)>4200 and abs(x)<7000:self.seen.add(1 if y>0 else -1)
        self.cap=6
        def at(distance):
            return np.interp(distance,d,px),np.interp(distance,d,py)
        a,b=at(v-62)
        c,e=at(v+62)
        yaw=math.degrees(math.atan2(c-a,e-b))
        return *at(v+max(368,speed*50)),ds[i],yaw

def travel_lesson(q):
    """Acknowledge only the base game's discovery notice, using the controller."""
    path=q.session/'road-prompt.txt'
    if path.exists():raise RuntimeError('Occupied prompt output')
    try:
        expr=f'WriteStringToFile "{path.as_posix()}" 0 "%z" (GetUIString "MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_MessageText/string")'
        q.equal(expr,1)
        message=path.read_text(encoding='cp1252').strip()
    finally:path.unlink(missing_ok=True)
    print('Road pause',message[:215],flush=True)
    if not message.startswith('You have discovered several locations.') or 'fast travel' not in message:
        q.snap('unrecognized-message')
        raise RuntimeError(('Unexpected road message',message))
    q.snap('travel-lesson')
    q.xr('btn a press 179')
    q.until('GetActiveMenuMode',0)
    time.sleep(.75)

class Patrol:
    def __init__(self,wheel,lane,direction=-1):
        self.w=wheel
        self.lane=lane
        self.direction=direction
        self.samples=[]
        self.wheelbase=3.27
        self.last=0
        self.fresh=time.monotonic()
        self.paused=None
        self.noticed=False
    def check_pause(self,p):
        # Discovery can trigger the base game's fast-travel tutorial on
        # the first run. Never drive through a menu, or accept a choice
        # the test did not identify. There are no scripted dismissals.
        q=self.w.q
        q.xr('trigger r 0','trigger l 0')
        mode=q.get('GetActiveMenuMode')
        if not mode:
            if time.monotonic()-self.paused>3:
                raise RuntimeError(('Drive input unavailable',p))
            return
        if mode!=1001 or self.noticed:raise RuntimeError(('Unexpected road menu',mode,p))
        travel_lesson(q)
        self.noticed=True
        grip=self.w.report().get('grabbed')
        print('Road resume after tutorial',grip,self.w.road(),flush=True)
        if grip!=[1,1]:
            q.xr('grip l 0','grip r 0')
            time.sleep(.28)
            self.w.grip()
            print('Road resume required taking the wheel again',flush=True)
        self.fresh=time.monotonic()
        self.paused=None
    def target(self,x,y,speed):
        if isinstance(self.lane,Junctions):
            bend=self.lane.follow(x,y,speed)
            if bend is not None:return bend
        d=self.direction
        look=min(1570,max(720,speed*65))
        tail=y+d*look
        return self.lane(tail),tail,x-self.lane(y),self.lane.heading(y,d)
    def update(self,limit=17):
        p=self.w.road()
        if not p or p.get('tick')==self.last:
            if time.monotonic()-self.fresh>2.4:raise RuntimeError('Stale steering telemetry')
            time.sleep(.009)
            return None
        self.last=p['tick']
        self.fresh=time.monotonic()
        rim=self.w.report()
        gas=instrument(self.w.q,'arcade-drive')
        if not gas.get('active') or gas.get('car')!=int(self.w.car,16):raise RuntimeError(('Car change',gas))
        if not gas.get('live'):
            if self.paused is None:self.paused=time.monotonic()
            if time.monotonic()-self.paused>.35:self.check_pause(p)
            time.sleep(.025)
            return None
        self.paused=None
        if rim.get('grabbed')!=[1,1]:raise RuntimeError(('Lost grip',rim,p))
        speed=gas['speedMps']
        # Infer the rolling wheelbase from a measured non-zero turn.
        if abs(gas['yawRate'])>1.2 and gas.get('traction',0)>.95 and speed>4:
            wb=speed*math.tan(math.radians(30*rim['steer'])/(1+.035*speed))/math.radians(gas['yawRate'])
            if 1.8<wb<6:self.wheelbase=self.wheelbase*.79+wb*.21
        x,y,a=p['x'],p['y'],p['angle']
        want,tail,error,aim=self.target(x,y,speed)
        if abs(error)>920:raise RuntimeError(('Left approach',p,error))
        dx,dy=want-x,tail-y
        yaw=math.atan2(dx,dy)
        correction=math.sin(yaw-math.radians(a))
        curvature=2*correction/max(5,math.hypot(dx,dy)/69.99125)
        angle=math.degrees(math.atan(self.wheelbase*curvature))*3*(1+.035*max(0,speed))
        turn=max(-61,min(61,-angle))
        if abs(turn-self.w.hand)>.18 or self.w.hand!=0 and abs(turn)<.085:
            self.w.hands(turn if abs(turn)>.085 else 0,126)
        self.pos=p
        delta=wrap(a-aim)
        desired=min(getattr(self.lane,'cap',limit),max(6,limit-min(6,abs(turn)*.145)))
        pedal=.176+(desired-speed)*.068
        accel=max(0,min(.81,pedal))
        brake=max(0,min(.6,(speed-desired-1.6)*.13))
        if brake:accel=0
        self.w.q.xr(f'trigger r {accel:.3f}',f'trigger l {brake:.3f}')
        row=(p['tick'],x,y,a,error,delta,turn,speed,gas['traction'],gas['yawRate'],rim['steer'])
        if len(self.samples)%18==0:print('Rolling',*[round(z,2) for z in row[1:]],flush=True)
        self.samples.append(row)
        return p
    def go(self,goal,top=17,limit=90):
        stop=time.monotonic()+limit
        while time.monotonic()<stop:
            p=self.update(top)
            if p and (goal-p['y'])*self.direction<0:return
        raise RuntimeError(('Slow approach',goal,self.samples[-1:]))
    def report(self):
        if len(self.samples)<2:return
        points=np.array(self.samples)
        span=(points[-1,0]-points[0,0])/1000
        m=np.abs(points[:,4])
        print('Road samples',len(m),round(span,1),'s','distance',round(abs(points[-1,2]-points[0,2])),
              'lateral median/p95/max',np.round(np.percentile(m,[50,95,100]),2).tolist(),
              'speed',round(points[:,7].max(),2),'airborne',sum(points[:,8]==0),
              'turn',round(np.max(np.abs(points[:,6])),2),'wheelbase',round(self.wheelbase,2),flush=True)

def check(q,car):
    r=REGIONS[0]
    zone=Surface(r)
    mask=int(q.global_('R1Layout'))-1
    wheel=Wheel(q,car)
    q.xr('head pose -.012 1.14 .02 0 -16 0')
    wheel.grip()
    runner=Patrol(wheel,Lane(zone,mask))
    try:
        # Follow a full pair of bank-side bends from the dispatch to the
        # second straight. One alignment alone would not test switching.
        print('Testing road plan',mask,'weather',q.get('GetCurrentWeather'),flush=True)
        runner.go(39250,top=17,limit=81)
    finally:
        wheel.stop()
        runner.report()
    print('End',wheel.road(),wheel.report(),flush=True)
    q.assert_(wheel.report().get('grabbed')==[1,1],'Grips')
    q.assert_(max(abs(p[4]) for p in runner.samples)<227,'Off pavement')
    q.assert_(max(abs(p[1]) for p in runner.samples)>750,'Missed bend')
    q.assert_(max(abs(wrap(p[3]-180)) for p in runner.samples)>6,'Heading unchanged')
    q.snap('saddle')
    with external(q,'5.8 5.1 5 49 -25 0'):q.snap('switch')
    wheel.stop(True)
