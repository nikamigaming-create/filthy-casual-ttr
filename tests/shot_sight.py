"""Check what a player can see down the cue. All coordinates are tracked metres."""
import math
import numpy as np

from pool_person import CannotReach,heading,level


def eye_distances(eye,ypr,ipd_mm,cue):
    """Distance from each simulated eye to the measured shaft segment."""
    yaw,pitch,roll=np.radians(ypr)
    if not .045<=ipd_mm/1000<=.085:raise ValueError('Unexpected simulator IPD')
    # Match the runtime controller convention Y * X * -Z.
    cr,sr=np.cos(roll),np.sin(roll)
    cp,sp=np.cos(pitch),np.sin(pitch)
    cy,sy=np.cos(yaw),np.sin(yaw)
    axis=np.array([cy*cr-sy*sp*sr,-cp*sr,-sy*cr-cy*sp*sr])
    def distance(sign):
        offset=np.asarray(eye)+sign*axis*ipd_mm/2000-cue.rear
        along=np.clip(offset@cue.axis,0,cue.length)
        return round(1000*float(np.linalg.norm(offset-cue.axis*along)),1)
    return dict(leftMm=distance(-1),rightMm=distance(1),ipdMm=ipd_mm)


def sight(eye,cue,white,yaw,pitch):
    """Do not let a line that hits the white qualify when it crosses the face."""
    axis=cue.axis
    hr=level(axis)
    forward=float((cue.tip-eye)@hr)
    height=float(eye[1]-cue.tip[1]+forward*axis[1]/(axis@hr))
    delta=white-eye
    bearing=heading(delta)
    vertical=math.degrees(math.atan2(delta[1],math.hypot(delta[0],delta[2])))
    angle=(bearing-yaw+180)%360-180
    distance=math.hypot(delta[0],delta[2])
    values=dict(aboveLine=height,aboveBall=float(-delta[1]),ballDistance=distance,
                yawError=float(angle),pitchError=float(vertical-pitch),slope=float(axis[1]))
    good=(all(math.isfinite(v) for v in values.values()) and .15<=height<=.55 and
          .19<=-delta[1]<=.50 and .60<=distance<=1.18 and abs(angle)<=29 and
          abs(vertical-pitch)<=22 and -.245<=axis[1]<=.15)
    return bool(good),{k:round(x,4) for k,x in values.items()}


def adjust(at,lift,hands,cue,white,yaw,pitch):
    """Keep both palms planted. Look from a reachable point just above the shaft."""
    eye=at+lift
    _,m=sight(eye,cue,white,yaw,pitch)
    if not all(math.isfinite(v) for v in m.values()):return
    if abs(m['yawError'])>44 or abs(m['pitchError'])>35:return
    best=None
    for lean in (0.,.035,.07,.105,.14):
        for up in (0.,.03,.06,.085,.105,.125,.14,.155):
            delta=lean*level(white-eye)+np.array([0.,up,0.])
            if math.hypot(lean,up)>.189:continue
            reach=max(math.dist(h,at+delta) for h in hands)
            if not reach<=.80:continue
            _,test=sight(eye+delta,cue,white,yaw,pitch)
            turn=yaw+max(-13.,min(test['yawError'],13.))
            tilt=max(-35.,min(-8.,pitch+max(-12.,min(12.,test['pitchError']-4))))
            ok,f=sight(eye+delta,cue,white,turn,tilt)
            if not ok:continue
            cost=abs(f['aboveLine']-.205)+.09*up+.12*lean+.3*max(0.,reach-.71)
            if not best or cost<best[0]:best=(cost,at+delta,turn,tilt)
    if best:return best[1:]


def frame(player,seat,log):
    # The current bridge pins the cue line. Make a small, slow correction to
    # the head only when necessary, then reread the live cue and both hands.
    for attempt in range(2):
        runtime=player.q.state()
        head=runtime['head']
        at=np.asarray(head['pos'],dtype=float)
        eye=at+player.lift()
        yaw,pitch=head['ypr'][:2]
        cue=player.cue()
        white=player.white()[1]
        valid,m=sight(eye,cue,white,yaw,pitch)
        clearance=eye_distances(eye,head['ypr'],runtime['ipdMm'],cue)
        m.update(clearance)
        valid=valid and min(clearance['leftMm'],clearance['rightMm'])>=120
        log('sight check',seat,m,valid)
        if valid:return cue
        if attempt:break
        hands=[player.hand(h)[0] for h in ('l','r')]
        pose=adjust(at,eye-at,hands,cue,white,yaw,pitch)
        if pose is None:break
        player.look(*pose,1100)
        player.wait_until_still()
    raise CannotReach('The eyes cannot see along this line')
