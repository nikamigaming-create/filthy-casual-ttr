"""Estimate the native rounded-tip crossing from the final two measured poses.

The timing probe independently rebuilds the 45 ms speed measurement at the
rounded native entrance or at a supplied PoolVR crossing. It never extrapolates
past tracked samples. The two tip models can intersect at different times.
"""
import math
from pool_controller_replay import scales,need


def axial(rows,lead):
    """Projected grip speed in m/s. Hold the final axis fixed between clocks."""
    end=rows[-1]
    hz=int(end['hz'])
    axis=[float(end['axis'+k]) for k in 'XYZ']
    length=math.hypot(*axis)
    need(hz>0 and abs(length-1)<.001 and math.isfinite(lead) and lead>=0,'Invalid speed window')
    times=[(int(end['qpc'])-int(v['qpc']))*1000/hz for v in rows]
    need(all(a>b for a,b in zip(times,times[1:])),'Unordered grip history')
    if times[0]<lead+45:return None
    def distance(row):
        return sum(a*float(row['drive'+k]) for k,a in zip('XYZ',axis))/length
    def sample(t):
        i=next(i for i in range(1,len(rows)) if times[i]<=t)
        u=(times[i-1]-t)/(times[i-1]-times[i])
        return distance(rows[i-1])*(1-u)+distance(rows[i])*u
    for i,(a,b) in enumerate(zip(times,times[1:])):
        if b<lead+45 and a>lead:
            if a-b>100.01 or any(int(s['latched'])!=1 or int(s['phase'])!=int(end['phase'])
                                  for s in rows[i:i+2]):return None
    speed=(sample(lead)-sample(lead+45))/.045
    need(math.isfinite(speed),'Nonfinite projected speed')
    return speed


def entry(rows):
    """Solve the swept capsule's first entrance, using the game's final ball centre."""
    earlier,last=rows[-2:]
    table,cue=scales(last)
    def centre(row):
        return [(float(row['tip'+k])-.51*scales(row)[1]*float(row['axis'+k])-float(last['ball'+k]))/70
                for k in 'XYZ']
    start=centre(earlier)
    step=[y-x for x,y in zip(start,centre(last))]
    need(all(math.isfinite(x) for x in start+step),'Nonfinite tip position')
    radius=12*table/315+.51*cue/70
    a=sum(x*x for x in step)
    b=sum(x*y for x,y in zip(start,step))
    c=sum(x*x for x in start)-radius**2
    d=b*b-a*c
    if a==0 or c<0 or b>=0 or d<0:return None
    u=c/(-b+math.sqrt(d))
    if not 0<=u<=1:return None
    need(abs(math.hypot(*(x+u*y for x,y in zip(start,step)))-radius)<1e-7,'Native crossing off surface')
    return (1-u)*(int(last['qpc'])-int(earlier['qpc']))*1000/int(last['hz'])


def summary(rows):
    lead=entry(rows)
    speed=None if lead is None else axial(rows,lead)
    return dict(leadMs=None if lead is None else round(lead,6),handMps=None if speed is None else round(speed,7))
