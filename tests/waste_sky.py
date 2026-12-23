"""Resolve occlusion of distant trees, terrain and native grass on alternate views."""
import time,math
from waste_playtest import REGIONS
from waste_driver import external
from waste_rooms import dismiss,face
from wastes.crosscountry.shopfront import BOARD

def check(q,ns,transit=False):
    q.call('Begin','0 1')
    for n in ns:
        r=REGIONS[n-1]
        q.head()
        q.go('set GameHour to '+str(10.1 if n==4 else 15.67))
        q.move(r.world+8,0,136,11,None,3.7)
        q.go('fw '+r.key+'Sky')
        time.sleep(2.2)
        dismiss(q,str(n)+'sky')
        q.until('GetGlobalValue FCWRegion',n)
        q.equal('player.GetParentWorldspace',q.id(r.world))
        def aim():
            return (q.get('player.GetAngle Z')+180)%360-180
        if transit and n in (1,2,3):continue
        bearing=-8 if n==4 else 37
        face(q,bearing,3)
        q.snap('sky-walk-'+str(n))
        q.head()
        time.sleep(.5)
        yaw=aim()-bearing
        a=math.radians(yaw)
        up,back=(28,32) if n==4 else (36,28)
        pose=f'{math.sin(a)*back:.4f} {up} {math.cos(a)*back:.4f} {yaw:.4f} {-math.degrees(math.atan2(up-2.8,back)):.3f} 0'
        with external(q,pose):
            q.snap('sky-air-'+str(n))
            # Console draw toggles are process-local. Restore each one.
            for command in ('tg','tll'):
                try:
                    q.go(command)
                    time.sleep(1.11)
                    q.snap('sky-'+command+'-'+str(n))
                finally:
                    q.go(command)
                    time.sleep(.81)
        q.snap('sky-back-'+str(n))

def signs(q,ns):
    q.call('Begin','0 1')
    for n in ns:
        r=REGIONS[n-1]
        u,v,cant,k=BOARD[n-1]
        yaw=math.copysign(90,u)*r.side
        q.go('set GameHour to '+str(10.15 if n in (1,2,6,8) else 15.45))
        q.head()
        q.move(r.world+8,242*r.side,v-595*(1 if r.town_y>=0 else -1)-151,9,None,3.6)
        q.until('player.GetParentWorldspace',q.id(r.world),14)
        dismiss(q,str(n)+'shop')
        q.go('fw '+r.key+'Sky')
        face(q,math.degrees(math.atan2(u*r.side,151)),-3)
        time.sleep(1.21)
        q.snap('shop-'+str(n))
        q.equal('player.GetDead',0)
        q.equal('GetGlobalValue FCWRegion',n)
