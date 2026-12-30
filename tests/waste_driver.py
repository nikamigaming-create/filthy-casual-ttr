"""Drive the installed TTW car through its wheel and pedals.

Only controller poses and the two triggers can move the car here. The camera
can leave the driver's seat for separately identified spectator shots.
"""
from __future__ import annotations
import time,math
from contextlib import contextmanager

def instrument(q,name,seconds=.48):
    stop=time.monotonic()+seconds
    while True:
        d=q.state(name+'.json')
        if d or time.monotonic()>stop:return d or {}
        time.sleep(.007)

class Wheel:
    def __init__(self,q,car):
        self.q=q
        self.car=car
        d=self.report()
        print('Cockpit',car,d,flush=True)
        q.assert_(d.get('car')==int(car,16),'Cabin telemetry')
        self.hub,self.edge,self.top=[d[k] for k in ('center','right','up')]
        self.radius=math.dist(self.hub,self.edge)
        q.assert_(.08<self.radius<.51 and self.hub[1]>.4,('No moving rim',d))
        self.hand=0
    def report(self):return instrument(self.q,'vehicle-state',1)
    def road(self):return instrument(self.q,'road-motion',.15)
    def hands(self,turn,ms=350):
        a=math.radians(turn)
        poses=[]
        for side,sign in zip('lr',(-1,1)):
            p=[h+sign*(math.cos(a)*(e-h)+math.sin(a)*(u-h)) for h,e,u in zip(self.hub,self.edge,self.top)]
            p[1]-=.20
            poses.append(f'hand {side} to grip '+' '.join(f'{x:.5f}' for x in p)+f' 0 0 0 {ms}')
        self.q.xr(*poses)
        self.hand=turn
    def grip(self):
        self.hands(0,880)
        time.sleep(1.08)
        self.q.xr('grip l 1','grip r 1')
        time.sleep(.62)
        rim=self.report()
        print('Steering contact',rim,flush=True)
        self.q.assert_(rim.get('grabbed')==[1,1],'Two grips')
    def stop(self,release=False):
        # A fresh brake from rest starts reverse. Cleanup can call stop
        # after a deliberate stop, including between two filmed approaches.
        speed=instrument(self.q,'arcade-drive').get('speedMps')
        if speed is not None and abs(speed)<.04:
            self.q.xr('trigger l 0','trigger r 0')
            if release:self.q.xr('grip l 0','grip r 0')
            return
        if speed is not None and speed<0:self.q.xr('trigger l 0','trigger r 1')
        else:self.q.xr('trigger r 0','trigger l 1')
        time.sleep(1.32)
        self.q.xr('trigger l 0','trigger r 0')
        if release:self.q.xr('grip l 0','grip r 0')

@contextmanager
def external(q,pose):
    flag=q.session/'external-eye.flag'
    if flag.exists():raise RuntimeError('Camera already in use')
    try:
        q.xr('spectator pose '+pose)
        flag.touch()
        time.sleep(.76)
        yield
    finally:
        flag.unlink(missing_ok=True)
        q.xr('spectator off')
        time.sleep(.39)

def inspect(q,car):
    q.xr('head pose -.012 1.137 -.018 1 -25 0')
    time.sleep(.5)
    wheel=Wheel(q,car)
    wheel.grip()
    try:
        q.snap('rim')
        wheel.hands(18,1160)
        time.sleep(1.4)
        response=wheel.report()
        print('Turn +18',response,wheel.road(),flush=True)
        q.snap('turn')
        wheel.hands(-11,1420)
        time.sleep(1.65)
        print('Turn -11',wheel.report(),wheel.road(),flush=True)
        wheel.hands(0,690)
        q.xr('head to 0 1.14 -.02 0 -10 0 680')
        time.sleep(1)
        with external(q,'2.8 1.75 -3.6 142 -14 0'):
            q.snap('body')
            q.xr('spectator pose .92 1.57 -.85 121 -24 0')
            time.sleep(.68)
            q.snap('side')
            q.xr('spectator pose 6.4 7.8 13 25 -25 0')
            time.sleep(.62)
            q.snap('crest')
        if wheel.report().get('grabbed')==[1,1]:
            start=wheel.road()
            q.xr('trigger r .68')
            time.sleep(1.45)
            wheel.hands(6,620)
            time.sleep(.88)
            turn=wheel.road()
            print('Driving turn',turn,wheel.report(),flush=True)
            wheel.hands(-6,770)
            time.sleep(1.36)
            wheel.hands(0,470)
            time.sleep(.56)
            wheel.stop()
            end=wheel.road()
            print('Suspension',start,end,wheel.report(),flush=True)
            q.snap('junction')
            q.assert_(start['y']-end['y']>1600,'Moved on the road under throttle')
            q.assert_(abs(response['steer'])>.01,'Steering affects input')
        q.assert_(wheel.report().get('grabbed')==[1,1],'Held through camera and movement')
    finally:wheel.stop(True)
