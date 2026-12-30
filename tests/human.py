"""A person in the headset: head, both hands and fingers, performed as one flowing motion.

People do not slide from one spot to the next and stop. A reach is a smooth pulse, the next one starts before the last
has ended, the eyes get there first, the wrist turns on the way, and nothing is ever quite still. Movements here are
added up the same way: every reach contributes its own minimum-jerk change, so overlapping ones blend by themselves.

    p=Person(head=(0,1.14,0,0,-6,0),left=(-.2,.8,-.4,0,40,0),right=(.25,.81,-.34,0,40,0))
    p.look(.0,(…),.35).reach('r',.1,(…),.55,arc=(0,.03,0)).squeeze('r',.62,1)
    q.xr(p.write(path))

Metres and degrees in the headset's own frame: x right, y up, z back. Poses are x y z yaw pitch roll.
"""
import math
from collections import deque
from typing import NamedTuple
from pathlib import Path
import numpy as np
RATE=90
NECK=np.array((0,-.085,.095))      # From between the eyes to where the neck turns. Heads turn about this, never about the eyes.
SHOULDER=np.array((.17,-.24,.06))


def quat(yaw,pitch,roll):
    y,p,r=(math.radians(v)/2 for v in (yaw,pitch,roll))
    return mul(mul((0,math.sin(y),0,math.cos(y)),(math.sin(p),0,0,math.cos(p))),(0,0,-math.sin(r),math.cos(r)))


def mul(a,b):
    ax,ay,az,aw=a
    bx,by,bz,bw=b
    return (aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw,aw*bw-ax*bx-ay*by-az*bz)


def turn(q,v):
    """Turn q by a rotation vector in its own frame."""
    n=math.sqrt(sum(c*c for c in v))
    if n<1e-9:
        return q
    s=math.sin(n/2)/n
    return mul(q,(v[0]*s,v[1]*s,v[2]*s,math.cos(n/2)))


def between(a,b):
    """The rotation vector that takes a to b, the short way."""
    x,y,z,w=mul((-a[0],-a[1],-a[2],a[3]),b)
    if w<0:
        x,y,z,w=-x,-y,-z,-w
    n=math.sqrt(x*x+y*y+z*z)
    if n<1e-9:
        return (0.,0.,0.)
    k=2*math.atan2(n,w)/n
    return (x*k,y*k,z*k)


def pulse(u,lean=0.):
    """Minimum jerk, with a quicker start and a longer settling for aimed reaches."""
    u=min(1.,max(0.,u))
    u=u+lean*u*(1-u)*(1-u)
    return u*u*u*(10+u*(-15+6*u))


def wander(rng,seconds,low,high,slope,size):
    """Movement nobody planned: noise that never repeats, slow parts large and quick parts small, `size` metres RMS."""
    n=int(seconds*RATE)+2
    f=np.fft.rfftfreq(n,1/RATE)
    a=np.zeros(len(f))
    m=(f>=low)&(f<=high)
    a[m]=f[m]**-slope
    y=np.fft.irfft(a*np.exp(1j*rng.uniform(0,math.tau,len(f))),n)
    return y*size/max(1e-12,y.std())


def rotate(q,v):
    x,y,z,w=q
    u=np.array((x,y,z))
    v=np.asarray(v,float)
    return v+2*np.cross(u,np.cross(u,v)+w*v)


class Move(NamedTuple):
    """One reach. Where it adds to is whatever the body is already doing."""
    start:float
    take:float
    shift:np.ndarray
    turn:tuple                       # A rotation vector.
    arc:np.ndarray=np.zeros(3)       # How far it bows out halfway.
    lean:float=0.                    # Quick start, long settling.
    wrist:float=1.                   # The part of the time in which the wrist finishes.

    @property
    def end(self):
        return self.start+self.take

    def add_to(self,position,heading,t):
        u=pulse((t-self.start)/self.take,self.lean)
        w=pulse((t-self.start)/(self.take*self.wrist),self.lean)
        return position+self.shift*u+self.arc*4*u*(1-u),turn(heading,tuple(c*w for c in self.turn))


class Track:
    """Where a head or hand is as time runs forwards. A finished move is folded in once and never looked at again."""
    def __init__(self,start,moves):
        self.position,self.heading=start
        self.waiting=deque(sorted(moves,key=lambda move:move.start))
        self.under_way=[]

    def at(self,t):
        while self.waiting and self.waiting[0].start<=t:
            self.under_way.append(self.waiting.popleft())
        while self.under_way and self.under_way[0].end<=t:
            self.position,self.heading=self.under_way.pop(0).add_to(self.position,self.heading,t)
        position,heading=self.position,self.heading
        for move in self.under_way:
            position,heading=move.add_to(position,heading,t)
        return position,heading


class Person:
    def __init__(self,head,left,right,seed=1):
        self.start={k:(np.array(v[:3],float),quat(*v[3:])) for k,v in (('h',head),('l',left),('r',right))}
        self.last=dict(self.start)
        self.moves={k:[] for k in 'hlr'}
        self.levels={k:[(0.,0.)] for k in ('gl','gr','tl','tr')}
        self.touches=[]
        self.calm=[]
        self.seed=seed
        self.end=0.
        self.rng=np.random.default_rng(seed)
        self.noise=None

    # What a person does -----------------------------------------------------------------------------------------------
    def reach(self,who,at,to,take,arc=(0,0,0),lean=.35,wrist=.82):
        """Move to `to`, starting `at`. The wrist finishes turning a little before the hand arrives."""
        p0,q0=self.last[who]
        p1=np.array(to[:3],float)
        q1=quat(*to[3:]) if len(to)>3 else q0
        arc=np.array(arc,float)
        self.last[who]=(p1,q1)
        self.end=max(self.end,at+take)
        if who=='h':
            # The neck carries the eyes: move the neck, turn the head on it.
            neck_shift=(p1-rotate(q1,-NECK))-(p0-rotate(q0,-NECK))
            self.moves[who].append(Move(at,take,neck_shift,between(q0,q1),arc,lean,wrist))
            return self
        # Nobody lands a long reach first time. It falls a touch short and wide, then a small second movement brings it home.
        far=float(np.linalg.norm(p1-p0))
        miss=np.zeros(3)
        if far>.12 and take>.3:
            along=(p1-p0)/far
            side=self.rng.normal(0,1,3)
            side-=along*(side@along)
            miss=-along*far*abs(self.rng.normal(.035,.012))+side*far*.012
            self.moves[who].append(Move(at+take*.60,take*.40,-miss,(0.,0.,0.)))
            take*=.88
        self.moves[who].append(Move(at,take,p1-p0+miss,between(q0,q1),arc,lean,wrist))
        return self

    def look(self,at,to,take=.42):
        return self.reach('h',at,to,take,lean=.5,wrist=.9)

    def glance(self,at,angles,take=.42,lean=(0,0,0)):
        """Turn the head on the neck and let the eyes go where that takes them. `lean` moves the neck as well."""
        p,q=self.last['h']
        return self.look(at,(*(p-rotate(q,-NECK)+rotate(quat(*angles),-NECK)+np.array(lean,float)),*angles),take)

    def squeeze(self,hand,at,value,take=.11):
        return self._level('g'+hand,at,value,take)

    def pull(self,hand,at,value,take=.09):
        return self._level('t'+hand,at,value,take)

    def _level(self,key,at,value,take):
        self.levels[key].append((at,take,value))
        self.end=max(self.end,at+take)
        return self

    def touch(self,hand,at,until,*which):
        for w in which:
            self.touches.append((at,until,(4 if hand=='r' else 0)+('index','primary','secondary','stick').index(w)))
        return self

    def hold_breath(self,at,until):
        self.calm.append((at,until))
        return self

    # What the body does by itself -------------------------------------------------------------------------------------
    def steady(self,t):
        k=1.
        for a,b in self.calm:
            k=min(k,1-.8*pulse((t-a)/.35)*(1-pulse((t-b)/.4)))
        return k

    def live(self,tail):
        """Everything the body does unasked, drawn once for the whole performance."""
        T=self.end+tail+1
        w=lambda *a:wander(self.rng,T,*a)
        # Breaths differ in length and depth, and go out slower than they come in.
        rate=.235+w(.02,.12,.5,.02)
        turnover=math.tau*np.cumsum(rate)/RATE+self.rng.uniform(0,math.tau)
        breath=np.sin(turnover+.35*np.sin(turnover))*(1+w(.02,.15,.5,.16))
        sway=np.stack([w(.04,1.6,1.25,size) for size in (.0031,.0008,.0027)],1)
        nod=np.stack([w(.05,2.2,1.1,size) for size in (.0062,.0070,.0050)],1)
        self.noise=dict(breath=breath,sway=sway,turn=nod)
        for k in 'lr':
            self.noise[k]=np.stack([w(.08,3.5,1.1,.0011) for _ in range(3)],1)
            self.noise[k+'turn']=np.stack([w(.08,3.,1.05,.0085) for _ in range(3)],1)
            self.noise[k+'shake']=np.stack([w(7.5,12.,0.,.00016) for _ in range(3)],1)

    def tracks(self):
        """The planned movement of the neck and both hands, without anything the body adds by itself."""
        tracks={who:Track(self.start[who],self.moves[who]) for who in 'lr'}
        eyes,heading=self.start['h']
        tracks['h']=Track((eyes-rotate(heading,-NECK),heading),self.moves['h'])
        return tracks

    def pose(self,tracks,t):
        """Head, left and right hand at `t`, breathing, swaying and trembling."""
        i=min(int(round(t*RATE)),len(self.noise['breath'])-1)
        steady=self.steady(t)
        breath=self.noise['breath'][i]*steady
        chest=self.noise['sway'][i]*(.6+.4*steady)+np.array((0,.0030*breath,.0011*breath))
        return [self.head(tracks['h'].at(t),i,steady,chest)]+[self.hand(who,tracks[who].at(t),i,steady,chest) for who in 'lr']

    def head(self,planned,i,steady,chest):
        neck,heading=planned
        heading=turn(heading,tuple(self.noise['turn'][i]*(.55+.45*steady)))
        return neck+rotate(heading,-NECK)+chest,heading

    def hand(self,who,planned,i,steady,chest):
        """An arm held out shakes more than one hanging down, and the shake shows most at the fingertips."""
        position,heading=planned
        shoulder=self.start['h'][0]+SHOULDER*(-1 if who=='l' else 1,1,1)
        stretch=(np.linalg.norm(position-shoulder)-.25)/.45
        tired=.45+1.5*min(1.,max(0.,stretch))
        drift,shake=self.noise[who][i],self.noise[who+'shake'][i]*tired
        wrist=self.noise[who+'turn'][i]*(.45+.55*steady)+shake*6
        return position+chest*.85+drift*(.4+.6*steady)+shake*(.5+.5*steady),turn(heading,tuple(wrist))

    def level(self,key,t):
        v=0.
        for e in self.levels[key][1:]:
            v+=(e[2]-v)*pulse((t-e[0])/e[1])
        return min(1.,max(0.,v))

    # On paper ---------------------------------------------------------------------------------------------------------
    def samples(self,tail=0.):
        if self.noise is None or len(self.noise['breath'])<int((self.end+tail)*RATE)+2:
            self.live(tail)
        tracks=self.tracks()
        for n in range(int((self.end+tail)*RATE)+2):
            t=n/RATE
            bits=0
            for a,b,w in self.touches:
                if a<=t<b:
                    bits|=1<<w
            yield t,self.pose(tracks,t),[self.level(k,t) for k in ('gl','gr','tl','tr')],bits

    def write(self,path,tail=0.,facing=0.):
        """Save the performance and return the simulator command that plays it. `facing` turns the whole person on the spot."""
        path=Path(path)
        rows=[]
        y=math.radians(facing)
        spin=quat(facing,0,0)
        for t,poses,levels,bits in self.samples(tail):
            poses=[((p[0]*math.cos(y)+p[2]*math.sin(y),p[1],p[2]*math.cos(y)-p[0]*math.sin(y)),mul(spin,q)) for p,q in poses]
            rows.append(' '.join([f'{t*1000:.2f}',*(f'{v:.5f}' for p,q in poses for v in (*p,*q)),*(f'{v:.3f}' for v in levels),str(bits)]))
        path.write_text('\n'.join(rows)+'\n')
        return 'act '+path.resolve().as_posix()

    def repeats(self):
        """How well the idle sway a few seconds ago predicts it now. A loop scores 1, a person close to 0."""
        # Judged over three minutes. A short take has too few sways to say.
        x=np.diff(wander(np.random.default_rng(self.seed),180,.04,1.6,1.25,.0031))
        n=len(x)
        return max(abs(float(np.corrcoef(x[:-g],x[g:])[0,1])) for g in range(3*RATE,60*RATE,9))

    def check(self,tail=0.):
        """Is this something an arm can do? Fastest hand, sharpest start, and how often a busy hand stops dead."""
        P=np.array([[p for p,_ in row[1]] for row in self.samples(tail)])
        V=np.linalg.norm(np.diff(P,axis=0),axis=2)*RATE
        A=np.linalg.norm(np.diff(P,2,axis=0),axis=2)*RATE**2
        reach=np.linalg.norm(P[:,1:]-(P[:,:1]+[0,-.22,.04]),axis=2).max()
        still=float((V[:,1:].max(1)<.002).mean())
        report=dict(
            seconds=round(len(P)/RATE,1),
            hand_speed=round(float(V[:,1:].max()),2),
            head_speed=round(float(V[:,0].max()),2),
            hand_accel=round(float(np.percentile(A[:,1:],99.5)),1),
            reach=round(float(reach),2),
            frozen=round(still,3),
            repeats=round(self.repeats(),2))
        assert report['hand_speed']<4.5 and report['head_speed']<1.6 and reach<.86 and still<.02,report
        return report


# --- The archer --------------------------------------------------------------------------------------------------------
REST_L=(-.20,.78,-.42,14,28,-24)
REST_R=(.27,.70,-.24,6,36,8)


def archer(shots=3,seed=1,tail=1.6):
    """Take an arrow from the hip, nock it, push and pull while the bow comes up, anchor under the jaw, let the breath
    settle, open the fingers, let the hand fly back, keep looking, and only then go for another."""
    rng=np.random.default_rng(seed)
    j=lambda s:float(rng.normal(0,s))
    p=Person((0,1.14,0,2,-10,0),REST_L,REST_R,seed)
    t=.35
    marks=[]
    p.squeeze('l',.05,.62,.3)      # A loose grip on the bow, all the way through.
    for n in range(shots):
        # The eyes find the quiver and the hand follows them down.
        p.glance(t,(-27+j(3),-43+j(3),-6),.44,(.012,-.004,-.004))
        p.reach('l',t+.05,(-.13+j(.01),.83+j(.01),-.52,8,40,-20),.62)
        p.reach('r',t+.10,(.32,.54,-.05,0,43,0),.52,arc=(.035,.015,.03))
        p.squeeze('r',t+.10,.18,.2)
        grab=t+.68
        p.squeeze('r',grab,1,.10)
        # Up and across. The bow comes to meet it, and the look goes from the string to the target.
        lift=grab+.13
        p.reach('r',lift,(.10,.88,-.26,8,36,-6),.46,arc=(.05,.0,.02))
        p.reach('l',lift+.02,(-.015,.965,-.60,0,40,-4),.62,arc=(0,-.012,0))
        p.glance(lift+.05,(-6,-22,-3),.42,(-.006,.002,0))
        nock=lift+.40
        p.reach('r',nock,(-.025,1.03,-.29,0,40,0),.44,arc=(0,.012,0))
        p.look(nock+.18,(0,1.14,0,1,-7,1.5),.40)
        # Bow arm pushes while the string hand pulls, elbow high, and it slows down into the anchor.
        draw=nock+.50+abs(j(.05))
        p.reach('l',draw-.18,(.010,1.004,-.622,0,40,0),.70)
        p.reach('r',draw,(-.047,1.036,.030,0,40,0),.98+j(.06),arc=(.012,.012,0),lean=.55)
        p.reach('r',draw+.92,(-.050,1.033,.050,0,40,0),.42)
        p.look(draw+.25,(.006,1.136,-.004,.6,-5.6,3),.8)
        full=draw+1.22
        hold=.62+abs(j(.22))
        p.hold_breath(full-.1,full+hold+.25)
        # Fingers open. The hand flies back past the ear, the bow arm stays up, the eyes stay on the target.
        loose=full+hold
        p.squeeze('r',loose,0,.075)
        p.reach('r',loose+.035,(.055,1.045,.165,-10,36,12),.21,arc=(0,.01,0),lean=.8)
        p.reach('l',loose+.02,(.002,.992,-.634,1.5,37,-5),.17,lean=.9)
        marks.append(dict(grab=grab,nock=nock+.44,full=full,loose=loose))
        # Watch it land. Then everything comes down at its own pace.
        p.look(loose+.30,(.018,1.146,-.022,-1,-4,-1),.55)
        down=loose+.75+abs(j(.15))
        p.reach('l',down,(-.17+j(.015),.80+j(.015),-.47,12,31,-22),.88,arc=(-.02,0,0))
        p.reach('r',down+.10,(.24+j(.02),.76+j(.02),-.17,4,33,8),.80,arc=(.03,0,.02))
        t=down+.52+abs(j(.12))
    p.reach('l',t+.1,REST_L,.9)
    p.reach('r',t+.15,REST_R,.8)
    p.look(t+.1,(-.01,1.139,-.01,-4,-9,0),.7)
    return p,marks,tail


if __name__=='__main__':
    for s in (1,2,3):
        p,m,tail=archer(3,s)
        print(p.check(tail),[{k:round(v,2) for k,v in x.items()} for x in m][:1])
    for a in ((0,0,0),(30,40,-20),(-120,10,60)):
        q=quat(*a)
        w=quat(12,-70,33)
        r=turn(q,between(q,w))
        assert min(sum((x-y)**2 for x,y in zip(r,w)),sum((x+y)**2 for x,y in zip(r,w)))<1e-9
