"""Independent simulator spectator. Only moves the synchronized stereo eyes."""
import importlib.util, math, time
from pathlib import Path
import numpy as np

spec=importlib.util.spec_from_file_location('cue_geometry',Path(__file__).with_name('pool-equipment-pose.py'))
cue=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cue)

class Rail:
    def __init__(self,xr,state,session):
        self.xr=xr
        self.state=state
        self.pose=session/'guest-pose.csv'
        self.r,self.scale,self.offset,self.residual=cue.world_tracking_map(state('pool-equipment.json'))
        self.actions=[]
        self.last=-1
        self.people={}
        self.cut=None
        self.stage=0
        self.count=0
        self.end=False
        self.at=0
        self.pocket=-1
        self.ball=0
        self.called=None
        self.preStrike=False

    def shot(self,cam,target,ms=0,label='wide'):
        xyz=lambda p:np.array(p)@self.r*self.scale+self.offset
        eye=xyz(cam)
        x,y,z=xyz(target)-eye
        yaw=math.degrees(math.atan2(-x,-z))
        pitch=math.degrees(math.atan2(y,math.hypot(x,z)))
        self.xr('spectator '+('to' if ms else 'pose')+' {:.5f} {:.5f} {:.5f} {:.4f} {:.4f} 0'.format(*eye,yaw,pitch)+(f' {ms}' if ms else ''))
        self.actions.append([time.perf_counter(),label,list(cam),list(target),ms])

    def wide(self,n):
        # If the next contact is a called pot, show the actual path from
        # white to pocket. Do not predict or animate a pocketed ball.
        if self.called is not None:
            self.shot(*self.called,label='pocket '+str(self.pocket))
            return
        # Each position is a separate table-side spectator view.
        views=[(382,-170,3620),(311,-18,3624),(86,-282,3621),
               (355,-260,3614),(65,-96,3608)]
        self.shot(views[n%len(views)],(208,-168,3518),label='rack '+str(n))
    def line_of_play(self):
        self.called=None
        if self.pocket<0 or self.ball not in (2,6,8,9):return
        equipment=self.state('pool-equipment.json')
        roots={int(o['ref'])&0xffffff:np.array(o['world']) for o in equipment.get('items',[]) if o['valid']}
        if 0x920 not in roots or 0x920+self.ball not in roots:return
        pocket=np.array([151. if self.pocket<3 else 265.,-278.+112.*(self.pocket%3),3514.])
        points=np.array([roots[0x920],roots[0x920+self.ball],pocket])
        center=.5*(points.max(0)+points.min(0))
        span=max(83,np.linalg.norm(points-center,axis=1).max()*1.29)
        # Tilt just off vertical. A position directly over the cue hides
        # the ball behind the moving stick on some southern approaches.
        direction=1 if self.pocket>=3 else -1
        camera=center+np.array([direction*span*.47,span*.1,span])
        if np.isfinite(camera).all() and 3509<center[2]<3519:
            self.called=(camera,center)
    def participants(self):
        if not self.pose.is_file():return
        with self.pose.open('rb') as f:
            f.seek(max(f.seek(0,2)-1200,0))
            for row in f.read().splitlines()[-8:]:
                a=row.split(b',')
                if len(a) in (10,16) and a[3]==b'1':
                    p=int(a[2])
                    data=np.array([float(v) for v in a[4:]])
                    if data[2]>3400:self.people[p]=data
    def speaker(self,p,key):
        if p not in self.people:return
        self.cut=None
        pose=self.people[p]
        feet=pose[:3]
        robot=p==0 and len(pose)>6 and np.linalg.norm(pose[6:9]-pose[3:6])>9
        # Use the actual animated visor, not the rotation of the travel target.
        # The actor can turn his head to follow another guest.
        if robot:
            target=pose[6:9].copy()
            to=target[:2]-pose[3:5]
            target[2]-=12 if key==1 else 6
            d=53 if key==1 else 39 if key in (0,3,8) else 46
        else:
            target=pose[3:6].copy()
            if target[2]<3550:target=feet+np.array([0.,0.,100.])
            target[2]-=4
            to=pose[9:11] if len(pose)>6 else target[:2]-feet[:2]
            d=41 if key in (9,10,12,13,16) else 50
        if np.linalg.norm(to)<.45:to=np.array([208.,-168.])-feet[:2]
        to=to/max(1.e-8,np.linalg.norm(to))
        offset=np.array([to[1],-to[0]])
        def angle(k):
            return target[:2]+d*(math.cos(k)*to+math.sin(k)*offset)
        def loss(k):
            x,y=pos=angle(k)
            clip=max(0,58-x,x-433,-419-y,y-40)
            obstruction=0
            for i,q in self.people.items():
                if i==p:continue
                v=q[3:5]-target[:2]
                t=np.clip(np.dot(v,pos-target[:2])/d**2,0,1)
                obstruction=max(obstruction,26-np.linalg.norm(v-(pos-target[:2])*t))
            return abs(k-(.15 if key%2 else -.19))+.5*obstruction+2*clip
        k=min([-.19,.15,-.44,.44,-.72,.72,-1.15,1.15],key=loss)
        loc=angle(k)
        self.shot((*loc,target[2]+4),target,label='reply '+str(key))
    def player(self,p,n):
        if p not in self.people:return
        shoot=self.people[p][:2]
        ball=np.array(self.state('pool-state.json').get('ball',[208,-168,3514]))[:2]
        mid=shoot*.54+ball*.46
        diff=ball-shoot
        delta=diff/max(np.linalg.norm(diff),1.)
        v=np.array([delta[1],-delta[0]])
        candidates=[mid+delta*21+sign*v*max(82,np.linalg.norm(diff)*.72) for sign in [1,-1]]
        def score(c):
            x,y=c
            return min(x-48,426-x,y+411,23-y,*(np.linalg.norm(c-a[:2])-58 for i,a in self.people.items() if i!=p))
        loc=max(candidates,key=score)
        loc=np.clip(loc,[51,-413],[420,14])
        self.shot((*loc,3560),(*mid,3534),label='stroke '+str(n))
    def live(self,now,new):
        self.participants()
        if not self.stage:
            self.shot((293,-355,3551),(220,-554,3547),label='entrance')
            self.stage=1
        if self.stage==1 and now>5.1:
            self.shot((125,-118,3566),(307,-286,3533),label='approach')
            self.stage=2
        if self.stage==2 and now>10.4:
            self.shot((102,-242,3570),(325,-156,3537),label='players')
            self.stage=3
        if self.cut is not None and now>self.cut:
            self.wide(self.count)
            self.cut=None
        for e in new:
            kind,p,n=e[1],int(e[2]),int(e[5])
            if kind=='line':self.speaker(p,int(float(e[3])))
            if kind=='plan':
                self.count=n
                self.pocket=int(float(e[3]))
                self.ball=p
                self.called=None
                self.cut=None
                walks=[((103,-170,3588),(307,-167,3537)),((100,-300,3599),(277,-122,3534)),
                       ((232,2,3596),(225,-203,3527)),((116,-80,3604),(298,-224,3523))]
                self.shot(*walks[n%len(walks)],label='walk '+str(n))
            if kind=='stance':
                self.count=n
                self.player(p,n)
                self.line_of_play()
                self.preStrike=self.called is not None or n in (2,5,10,12,14)
                if self.preStrike:self.cut=now+3.92
            if kind=='hit' and self.cut is None and not self.preStrike:
                self.cut=now+.13
            if kind=='finish':
                self.end=True
                if not any(v[1]=='line' for v in new):
                    self.shot((115,-289,3587),(314,-135,3537),label='win')
    def scout(self,now):
        master=(208,-168,3523)
        angles=[
          ((402,-157,3596),master),
          ((330,-345,3562),master),
          ((72,-68,3567),master),
          ((225,-18,3586),(209,-172,3513)),
          ((374,-216,3638),(206,-169,3513)),
          ((123,-290,3558),master),
          ((365,-32,3562),master)]
        index=int(now/3.2)%len(angles)
        if index!=self.last:
            self.shot(*angles[index],label='angle'+str(index))
            self.last=index
