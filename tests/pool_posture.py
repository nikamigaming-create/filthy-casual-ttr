"""Timed changes in stance for the private table player.

Keep a relaxed hand to either side of the torso on a turn. Repositioning the
fixture's feet between shots is still explicitly separate from this motion.
"""
import math
import time


def delta(a,b):
    return (b-a+180)%360-180


def glance_ms(yaw,pitch):
    """Pace the combined yaw and pitch of an eased pocket sight line.

    The simulator's neck reaches the target at 84% of command duration
    and turns fastest halfway through the movement. Reserve time for
    both axes, especially when a rendered frame stalls during a turn.
    """
    if not all(math.isfinite(v) and abs(v)<=90 for v in (yaw,pitch)):
        raise ValueError('Unexpected pocket glance')
    return max(780,math.ceil(math.hypot(yaw,pitch)*1000/19.5))


def duration(head,target,floor=650):
    x,y,z,yaw,pitch,roll=target
    a,b,c=head['ypr']
    seconds=max(abs(delta(a,yaw))/45,abs(delta(b,pitch))/23,abs(delta(c,roll))/23,
                math.dist(head['pos'],[x,y,z])/.38)
    return max(floor,math.ceil(seconds*1000))


def transition(head,target,floor=650,rest=False):
    """Sample the shortest horizontal arc. Avoid passing either hand through
    the player during a long turn. XR interpolates each segment as a pose."""
    first=[*head['pos'],*head['ypr']]
    total=duration(head,target,floor)
    if total>8200 or not all(map(math.isfinite,first+list(target))):
        raise ValueError('Tracking is unsuitable for a turn')
    count=max(1,math.ceil(abs(delta(first[3],target[3]))/74))
    ms=math.ceil(total/count)
    for j in range(1,count+1):
        t=j/count
        pose=[a+(b-a if i<3 else delta(a,b))*t for i,(a,b) in enumerate(zip(first,target))]
        x,y,z,yaw,_,_=pose
        a=math.radians(yaw)
        s,c=math.sin(a),math.cos(a)
        def hand(side):
            if rest:
                w,h,d=side*.22,-.37,-.24
                angles=(yaw,30,0)
            else:
                w,h,d=(.28,-.32,-.13) if side>0 else (-.23,-.36,-.255)
                angles=(yaw+8*side,16 if side<0 else 4,side*6)
            return (x+w*c+d*s,y+h,z+d*c-w*s,*angles)
        yield ms,tuple(pose),hand(-1),hand(1)


def approach(q,at,yaw,pitch,minimum=650,rest=False):
    for ms,eyes,left,right in transition(q.state()['head'],(*at,yaw,pitch,0),minimum,rest):
        def move(which,pose):
            return which+' '+' '.join(f'{n:.5f}'for n in pose)+' '+str(ms)
        q.xr(move('head to',eyes),move('hand l to grip',left),move('hand r to grip',right))
        time.sleep(ms*.001+.09)


def rest_for_draw(q):
    q.xr('input clear')
    approach(q,(0,1.14,0),0,0,1050,True)
