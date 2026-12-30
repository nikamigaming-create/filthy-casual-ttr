"""Follow room paths through the real locomotion controls.

Replan from the resulting player coordinates after every stick pulse. The
navigation mesh is a guide, never a substitute for moving past an obstacle.
"""
from __future__ import annotations
import heapq
import math
import time
from wastes.crosscountry.places import STEP,walkable
from waste_rooms import neutral,where

def line(plan,a,b,pad=24):
    for i in range(1,max(2,math.ceil(math.dist(a,b)/6))+1):
        t=i/max(2,math.ceil(math.dist(a,b)/6))
        x=a[0]*(1-t)+b[0]*t
        y=a[1]*(1-t)+b[1]*t
        if not any(l<=x<=r and lo<=y<=hi for l,r,lo,hi in plan.area):return False
        if any(l-pad<x<r+pad and lo-pad<y<hi+pad for _,(l,r,lo,hi) in plan.solids):return False
    return True

def path(p,here,target,tiles=None):
    if line(p,here,target):return [target]
    if tiles is None:tiles=walkable(p)
    h=STEP//2
    mesh={(x+h,y+h) for x,y in tiles}
    def closest(point):
        return min(mesh,key=lambda a:(math.dist(a,point),a))
    start,end=closest(here),closest(target)
    queue=[(0,start)]
    trace={start:None}
    cost={start:0}
    while queue:
        _,a=heapq.heappop(queue)
        if a==end:break
        for dx,dy in ((STEP,0),(-STEP,0),(0,STEP),(0,-STEP)):
            b=(a[0]+dx,a[1]+dy)
            if b not in mesh:continue
            c=cost[a]+STEP+(0 if line(p,a,b,44) else 8)
            if c<cost.get(b,float('inf')):
                cost[b]=c
                heapq.heappush(queue,(c+math.dist(b,end),b))
                trace[b]=a
    result=[target]
    v=end
    while v is not None:
        if v!=target:result.append(v)
        v=trace[v]
    for pad in (31,23,16):
        for j,v in enumerate(result):
            if math.dist(here,v)>21 and line(p,here,v,pad):return result[j::-1]
    return [result[max(0,len(result)-2)]]

def sidewalk(q,target,label,tolerance=22):
    """Cross one clear exterior segment with the stick, measuring every step."""
    start=where(q)
    pos=start
    stuck=0
    for i in range(16):
        dx,dy=target[0]-pos[0],target[1]-pos[1]
        d=math.hypot(dx,dy)
        if d<tolerance:
            print('Shop path',label,'from',start,'to',pos,'goal',target,'pulses',i,flush=True)
            q.equal('player.GetDead',0)
            q.equal('player.IsInInterior',0)
            return pos
        if i==15 or stuck>=3:break
        neutral(q)
        yaw=math.degrees(math.atan2(dx,dy))
        diff=(q.get('player.GetAngle Z')-yaw+180)%360-180
        q.head(-8,round(diff,2))
        time.sleep(.17)
        # Approach slowly inside one step of the end, particularly for
        # gaps in the porch rail just wider than a player's collision.
        slow=d<68
        hold=max(.043,min(1.83,(d-(5 if slow else 12))/(158 if slow else 316)))
        try:
            q.xr('stick l 0 .39' if slow else 'stick l 0 .62')
            time.sleep(hold)
        finally:q.xr('stick l 0 0')
        time.sleep(.26)
        here=where(q)
        print('Sidewalk',label,i,pos,'to',here,'distance left',round(math.dist(here[:2],target),2),flush=True)
        stuck=stuck+1 if math.dist(pos[:2],here[:2])<5 else 0
        pos=here
        if abs(pos[2]-start[2])>87:break
        mode=q.get('GetActiveMenuMode')
        if mode:
            # A menu can open on the very step that reaches the waypoint.
            # Let transient HUD changes settle. Never accept an unknown choice.
            time.sleep(.58)
            current=q.get('GetActiveMenuMode')
            print('Road pause walking',label,mode,'now',current,'at',pos,flush=True)
            if current==1001:
                from waste_road import travel_lesson
                travel_lesson(q)
            elif current:
                q.snap(label+'-menu')
                raise AssertionError(('Unexpected walking menu',label,current,pos))
            pos=where(q)
    neutral(q)
    q.snap(label+'-stuck')
    raise AssertionError(('Blocked street',label,start,pos,target))

def stride(q,p,target,label):
    tiles=walkable(p)
    neutral(q)
    origin=q.get('player.GetAngle Z')
    pos=where(q)
    start=pos[:2]
    length=0
    speed=300
    blocked=0
    for j in range(26):
        here=pos[:2]
        if math.dist(here,target)<=23:
            print('Shop path',label,'from',start,'to',here,'goal',target,
                  'length',round(length),'pulses',j,flush=True)
            q.equal('player.GetParentCell',q.id(p.i))
            q.equal('player.GetDead',0)
            return
        waypoint=path(p,here,target,tiles)[0]
        dist=math.dist(here,waypoint)
        yaw=math.degrees(math.atan2(waypoint[0]-pos[0],waypoint[1]-pos[1]))
        delta=(origin-yaw+180)%360-180
        q.head(-9,round(delta,2))
        time.sleep(.14)
        duration=min(1.32,max(.046,(dist-12)/speed))
        try:
            q.xr('stick l 0 .62')
            time.sleep(duration)
        finally:q.xr('stick l 0 0')
        time.sleep(.22)
        pos=where(q)
        moved=math.dist(pos[:2],here)
        length+=moved
        print('Stride',label,j,here,'towards',waypoint,round(yaw,1),'pulse',round(duration,2),
              'result',pos,'travel',round(moved,1),flush=True)
        if abs(pos[2])>74 or q.get('GetActiveMenuMode'):break
        blocked=blocked+1 if moved<5 else 0
        if blocked>=3:break
        if duration>.3 and moved>55:
            speed=max(215,min(417,.4*speed+.6*(moved-12)/duration))
    neutral(q)
    q.snap(label+'-blocked')
    raise AssertionError(('Cannot walk',label,start,pos,target))
