"""Dead Ringers: the pit, its two pilot rigs and the gates, made from nothing: python -m dead-ringers is not a name
Python can import, so run  python -B dead-ringers/arena.py

Writes FCDeadRingers.esp and its models to build/dead-ringers/Data. Uses the game's own textures by name and none of
its models. Units: 70 to a metre, the sand is z 0, the player's rig stands in the south and looks north.
"""
from dataclasses import replace
import math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from wastes.classic.nif import Mesh,Skin,static,check,P
from wastes.classic.desk import dds
from wastes.crosscountry import records as R
from wastes.crosscountry.records import sub,rec,ref,group,SELF
OUT=ROOT/'build/dead-ringers/Data';ESP='FCDeadRingers.esp';HOME='FCDeadRingers\\'
T='textures\\'
def skin(path,shine=.15,tint=None,**k):return Skin(T+path+'.dds',T+path+'_n.dds',shine=shine,**k)
SAND=skin('dungeons\\caves\\cavesandyfloor01',.05);PLATE=skin('architecture\\megaton\\metalscrappanels02',.3);RUST=skin('dungeons\\industrial\\metalpanelbase03',.25)
CORR=skin('dlcpitt\\clutter\\dlcpittcormetal01',.2);WALL=skin('dungeons\\vault\\vconcrete02',.1);PIPE=skin('architecture\\urban\\metal01',.5);GRATE=skin('dungeons\\enclave\\gratemesh01',.3,alpha=100);DARK=skin('dlc04\\architecture\\concretebunkerbase02',.05)
SIGN=Skin(T+HOME+'signs.dds',T+HOME+'signs_n.dds',shine=.1,glow=(.9,.9,.9))
def paint(name,shine=.35,glow=None):return Skin(T+HOME+name+'.dds',T+HOME+'paint_n.dds',shine=shine,**({'glow':glow} if glow else {}))
BLUE,RED,BONE,GORE=(paint(n) for n in ('blue','red','bone','gore'));BANDS={'blue':paint('blue',glow=(.03,.10,.26)),'red':paint('red',glow=(.26,.04,.02))}
FEV=Skin(T+HOME+'fev.dds',T+HOME+'paint_n.dds',shine=.6,glow=(.75,1.,.7));RUBBER=paint('rubber',.7);CORD=paint('cord',.9,(1.,1.,1.));LEATHER={'blue':paint('blue_glove',.6),'red':paint('red_glove',.6)};LACE=paint('lace',.1);TEAM={'blue':paint('suit_blue',.6),'red':paint('suit_red',.6)}
SIGN_RED=skin('dlcanch\\dungeons\\industrial\\artillerycorrugatedmeta101',.4)
APO,WALLTOP,RIGY,RIGZ=300.,170.,-215.,126.
class Kit:
    def __init__(self):self.parts={};self.v=[];self.t=[];self.n=0
    def face(self,s,pts,uv=None,solid=True,scale=1/128,both=False,shade=1.):
        """A flat polygon. Its front is where the points run round against the clock."""
        p=np.array(pts,float);n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n) or 1
        if uv is None:
            a=np.cross([0,0,1],n);a=np.array([1.,0,0]) if np.linalg.norm(a)<.2 else a/np.linalg.norm(a);b=np.cross(n,a);uv=np.c_[p@a,-(p@b)]*scale
        t=np.array([(0,i,i+1) for i in range(1,len(p)-1)]);rows=self.parts.setdefault(repr(s),(s,[]))[1];rows.append((p,np.repeat(n[None],len(p),0),np.array(uv,float),t,shade))
        if both:rows.append((p,np.repeat(-n[None],len(p),0),np.array(uv,float),t[:,::-1],shade))
        if solid:self.v.append(p);self.t.append(t+self.n);self.n+=len(p)
    def box(self,s,lo,hi,yaw=0,at=(0,0,0),**k):
        c,r=math.cos(math.radians(yaw)),math.sin(math.radians(yaw));q=lambda x,y,z:(at[0]+c*x-r*y,at[1]+r*x+c*y,at[2]+z);a,b,z=lo;d,e,h=hi
        for f in (((a,b,z),(d,b,z),(d,b,h),(a,b,h)),((d,e,z),(a,e,z),(a,e,h),(d,e,h)),((d,b,z),(d,e,z),(d,e,h),(d,b,h)),((a,e,z),(a,b,z),(a,b,h),(a,e,h)),((a,b,h),(d,b,h),(d,e,h),(a,e,h)),((a,e,z),(d,e,z),(d,b,z),(a,b,z))):self.face(s,[q(*x) for x in f],**k)
    def tube(self,s,path,r,n=8,solid=False,tip=1.,shade=1.):
        """A pipe through the given points."""
        path=[np.array(p,float) for p in path];rings=[]
        for i,p in enumerate(path):
            d=path[min(i+1,len(path)-1)]-path[max(i-1,0)];d/=np.linalg.norm(d);a=np.cross(d,[0,0,1.] if abs(d[2])<.9 else [0,1.,0]);a/=np.linalg.norm(a);b=np.cross(d,a);w=r*(1+(tip-1)*i/max(1,len(path)-1));rings.append([p+(a*math.cos(k*math.tau/n)+b*math.sin(k*math.tau/n))*w for k in range(n)])
        long=0
        for i in range(len(path)-1):
            step=float(np.linalg.norm(path[i+1]-path[i]))
            for k in range(n):
                j=(k+1)%n;u,v=k/n*.5,(k+1)/n*.5;self.face(s,[rings[i][k],rings[i][j],rings[i+1][j],rings[i+1][k]],[(u,long/128),(v,long/128),(v,(long+step)/128),(u,(long+step)/128)],solid=solid,shade=shade)
            long+=step
    def ball(self,s,at,radii,n=12,shade=1.):
        """A smooth lump, longer or flatter as the three radii say."""
        a=np.linspace(0,math.tau,n+1);b=np.linspace(-math.pi/2,math.pi/2,n//2+1);way=np.array([[(math.cos(u)*math.cos(v),math.sin(u)*math.cos(v),math.sin(v)) for u in a] for v in b]).reshape(-1,3)
        nn=way/np.array(radii,float);nn/=np.linalg.norm(nn,axis=1,keepdims=True);uv=np.array([[(i/n,j/(n//2)) for i in range(n+1)] for j in range(n//2+1)],float).reshape(-1,2);w=n+1
        t=np.array([q for j in range(n//2) for i in range(n) for q in ((j*w+i,j*w+i+1,(j+1)*w+i+1),(j*w+i,(j+1)*w+i+1,(j+1)*w+i))])
        self.parts.setdefault(repr(s),(s,[]))[1].append((way*np.array(radii,float)+np.array(at,float),nn,uv,t,shade))
    def meshes(self):
        meshes=[]
        for s,rows in self.parts.values():
            v,n,uv,t,c=[],[],[],[],[];at=0
            for p,nn,u,tt,sh in rows:v.append(p);n.append(nn);uv.append(u);t.append(tt+at);g=np.broadcast_to(np.asarray(sh,float),len(p));c.append(np.c_[g,g,g,np.ones(len(p))]);at+=len(p)
            meshes.append(Mesh(s,np.concatenate(v),np.concatenate(n),np.concatenate(uv),np.concatenate(c),np.concatenate(t)))
        return meshes
    def model(self,name,node=''):
        return save(name,node or name,self.meshes(),(np.concatenate(self.v),np.concatenate(self.t)) if self.v else None)
def save(name,node,meshes,solid=None):
    """``node``: what the running add-on knows the model by. Returns its corners."""
    raw=static(node,meshes,solid,5);assert check(raw)[0];allv=np.concatenate([m.v for m in meshes]);path=OUT/'meshes/FCDeadRingers'/(name+'.nif');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    print(f'{name}: {sum(len(m.t) for m in meshes)} triangles, {len(raw)>>10} KB');return np.floor(allv.min(0)).astype(int),np.ceil(allv.max(0)).astype(int)
def corner(k,r,z):a=math.radians(22.5+45*k);c=r/math.cos(math.radians(22.5));return (c*math.cos(a),c*math.sin(a),z)
def side(k):return math.radians(45*k)              # the middle of side k: 0 east, 2 north, 4 west, 6 south
def on(k,u,out,z):a=side(k);return (out*math.cos(a)-u*math.sin(a),out*math.sin(a)+u*math.cos(a),z)
HALF=APO*math.tan(math.radians(22.5));GATE,HIGH=62.,142.
# Sheet of lettering, 1024 square. Each word's place is kept for the plates that wear it.
PLACES={}
def signs():
    im=Image.new('RGB',(1024,1024),(14,12,11));d=ImageDraw.Draw(im);rng=np.random.default_rng(4);font=lambda n:ImageFont.truetype('C:/Windows/Fonts/impact.ttf',n)
    rows=[('title','DEAD RINGERS',(0,0,1024,230),205,(236,74,30)),('motto','TWO RIGS ENTER.  NOBODY LEAVES.',(0,230,1024,350),84,(240,196,96)),('mine','YOUR\nFIGHTER',(0,350,512,650),118,(96,170,255)),('theirs','THEIR\nFIGHTER',(512,350,1024,650),118,(250,86,60)),('start','SLAM YOUR FISTS TO FIGHT',(0,650,1024,760),84,(250,210,110)),('swap','PUNCH TO SWAP',(0,760,512,860),66,(232,222,196)),('gate','KEEP CLEAR',(512,760,1024,860),76,(240,170,40))]
    for key,word,box,size,colour in rows:
        d.multiline_text(((box[0]+box[2])/2,(box[1]+box[3])/2),word,font=font(size),fill=colour,anchor='mm',align='center',spacing=2);PLACES[key]=tuple(v/1024 for v in box)
    a=np.asarray(im).astype(float);wear=rng.random((256,256));wear=np.asarray(Image.fromarray((wear*255).astype('u1')).resize((1024,1024),Image.BICUBIC))/255.;a*=(.62+.38*np.clip(wear*2.2-.35,0,1))[...,None];folder=OUT/'textures/FCDeadRingers';folder.mkdir(parents=True,exist_ok=True)
    (folder/'signs.dds').write_bytes(dds(a));flat=np.zeros((1024,1024,4));flat[...]=(128,128,255,60);(folder/'signs_n.dds').write_bytes(dds(flat))
def paints():
    """Our own paint, worn through to rust, and what is inside a neck."""
    folder=OUT/'textures/FCDeadRingers';rng=np.random.default_rng(9)
    cloud=lambda n:np.asarray(Image.fromarray((rng.random((n,n))*255).astype('u1')).resize((512,512),Image.BICUBIC))/255.
    wear=cloud(10)*.45+cloud(40)*.35+cloud(170)*.2;fine=cloud(256);streak=np.asarray(Image.fromarray((rng.random((4,90))*255).astype('u1')).resize((512,512),Image.BICUBIC))/255.
    # Black cable with something green alive in its seam, which runs round the texture at v = 0.
    v=(np.arange(512)+.5)/512;seam=np.minimum(v,1-v)[:,None,None];glow=np.exp(-(seam/.055)**2);pulse=(.72+.28*np.sin(np.arange(512)/512*math.tau*2))[None,:,None]
    (folder/'cord.dds').write_bytes(dds(np.clip(np.array((17,18,18))*(.8+.4*fine[...,None])+np.array((70,255,50))*glow*pulse+np.array((190,190,150))*np.exp(-(seam/.018)**2)*pulse,0,255)))
    for name,colour,under,edge in (('blue',(38,104,214),(92,58,38),.60),('red',(206,40,26),(74,58,50),.60),('bone',(214,196,158),(120,34,24),.56),('gore',(128,18,14),(54,8,8),.5),('blue_glove',(34,112,240),(18,46,110),.72),('red_glove',(232,30,20),(104,14,12),.72),('suit_blue',(74,150,255),(70,66,64),.69),('suit_red',(240,26,14),(70,60,56),.69),('lace',(226,218,200),(150,128,100),.62),('rubber',(24,23,24),(52,48,44),.70),('fev',(70,255,60),(24,150,30),.58)):
        k=np.clip((wear-edge)*14,0,1)[...,None];a=np.array(colour)*(.74+.26*fine[...,None])*(.80+.20*streak[...,None])*(1-k)+np.array(under)*(.6+.5*fine[...,None])*k;(folder/(name+'.dds')).write_bytes(dds(np.clip(a,0,255)))
    flat=np.zeros((64,64,4));flat[...]=(128,128,255,90);(folder/'paint_n.dds').write_bytes(dds(flat))
def worn(kit):
    """Gear hung on a body is not lit by the room's lamps, so it brings its own light, from above, in its colours."""
    kit.v,kit.t=[],[];parts={}
    for s,rows in kit.parts.values():
        own=s if any(s.glow) else replace(s,glow=(.62,.62,.62));parts[repr(own)]=(own,[(p,n,uv,t,np.asarray(shade)*(.62+.38*n@np.array([.18,.30,.93]))) for p,n,uv,t,shade in rows])
    kit.parts=parts;return kit
def band(colour,r,long):
    """A strap for a sleeve. A bone runs along x, and the strap sits round it."""
    k=Kit();s=BANDS[colour];k.tube(s,[(-long/2,0,0),(-long/2,0,0.001),(long/2,0,0)][::2],r,14)
    for x in (-long/2,long/2):k.tube(s,[(x-.35,0,0),(x+.35,0,0)],r*1.07,14,shade=.6)
    k.v,k.t=[],[];return k
def spine():
    """What holds a head on, for the moment it is all that does. Along x from the neck."""
    k=Kit()
    for i in range(9):x=-7+i*2.5;k.tube(BONE,[(x-.8,0,0),(x,0,0),(x+.8,0,0)],1.55,8);k.box(BONE,(x-.5,-2.7,-.45),(x+.5,2.7,.45));k.box(BONE,(x-.4,-.4,-2.9),(x+.4,.4,0))
    for a in range(5):t=a*1.257;k.tube(GORE,[(-8,1.9*math.cos(t),1.9*math.sin(t)),(3,1.4*math.cos(t+.5),1.4*math.sin(t+.5)),(14,1.8*math.cos(t+1),1.8*math.sin(t+1))],.55,5)
    k.v,k.t=[],[];return k
def glove(colour,side):
    """A boxing glove. x is the way it is thrown."""
    k=Kit();s=LEATHER[colour];k.ball(s,(4.6,0,.3),(6.6,5.4,5.6),14);k.ball(s,(3.4,-4.6*side,1.2),(4.2,2.5,2.6),10);k.ball(s,(7.4,0,-.6),(4.4,5.,5.),12)
    k.tube(LACE,[(-6.5,0,0),(-3,0,0),(.5,0,0)],4.3,14);k.tube(s,[(-7.2,0,0),(-6.2,0,0)],4.7,14,shade=.8);k.tube(s,[(-2.6,0,0),(-1.8,0,0)],4.6,14,shade=.8)
    return worn(k)
def spring():
    """An arm for whoever has none: 40 long, from the shoulder along x. It is stretched to fit."""
    k=Kit();k.tube(PIPE,[(t*40/72,3*math.cos(t*.62),3*math.sin(t*.62)) for t in range(73)],.55,6,shade=1.1);k.tube(RUST,[(-2,0,0),(1.5,0,0)],3.8,10);return worn(k)
def pad(colour):
    """A shoulder plate in the fighter's colour. x points out along the shoulder, z up."""
    k=Kit();s=TEAM[colour];k.ball(s,(1.5,0,.6),(6.6,6.4,5.2),14);k.tube(LACE,[(5.6,0,-.4),(6.4,0,-.5)],4.6,14,shade=.9);k.tube(PIPE,[(-3.6,0,.8),(-2.8,0,.8)],5.2,14,shade=.7)
    for a in range(6):k.ball(PIPE,(2+3.4*math.cos(a*1.047),4.*math.sin(a*1.047),4.9-.5*abs(math.sin(a*1.047))),(.7,.7,.6),6)
    return worn(k)
def pack(colour):
    """Two tanks of FEV and the socket for the cord. x right, y the way the wearer looks, z up."""
    k=Kit()
    for x in (-1,1):
        k.tube(FEV,[(x*5,-4.5,-13),(x*5,-4.5,9)],3.9,12);k.ball(PIPE,(x*5,-4.5,9.6),(4.2,4.2,3.2),12);k.ball(PIPE,(x*5,-4.5,-13.4),(4.2,4.2,2.6),12)
        for z in (-8,-1,6):k.tube(RUST,[(x*5,-4.5,z-.7),(x*5,-4.5,z+.7)],4.25,12)
        k.tube(FEV,[(x*5,-4.5,12),(x*7,-3,17),(x*9,2,18),(x*8,7,13)],.95,7);k.tube(RUBBER,[(x*8,6,-11),(x*10,8,0),(x*8,4,12)],.9,5)
    k.box(TEAM[colour],(-10.5,-1.8,-14),(10.5,.8,13),solid=False);k.box(LACE,(-10.6,-1.9,-1.5),(10.6,.9,1.5),solid=False);k.tube(PIPE,[(0,-4.5,8),(0,-4.5,17)],2.3,10);k.tube(RUBBER,[(0,-4.5,14),(0,-4.5,18.5)],3.1,10);k.tube(FEV,[(0,-4.5,12.6),(0,-4.5,13.8)],2.8,10)
    return worn(k)
def coil(k,s,pitch,radius,wire,n=16,sides=8):
    """One turn of a coiled cable, along x from where it is pinned. The painted seam runs along the outside of the wire."""
    a=np.linspace(-.06,math.tau+.06,n+1);b=np.linspace(0,math.tau,sides+1);out=np.c_[np.zeros(n+1),np.cos(a),np.sin(a)];way=np.c_[np.full(n+1,pitch/math.tau),-radius*np.sin(a),radius*np.cos(a)];way/=np.linalg.norm(way,axis=1)[:,None];up=np.cross(way,out)
    nn=(out[:,None]*np.cos(b)[None,:,None]+up[:,None]*np.sin(b)[None,:,None]);v=np.c_[a*pitch/math.tau,out[:,1]*radius,out[:,2]*radius][:,None]+nn*wire;w=sides+1
    uv=np.stack(np.broadcast_arrays(a[:,None]/math.tau,b[None]/math.tau),-1);t=[q for i in range(n) for j in range(sides) for q in ((i*w+j,(i+1)*w+j+1,(i+1)*w+j),(i*w+j,i*w+j+1,(i+1)*w+j+1))]
    k.parts.setdefault(repr(s),(s,[]))[1].append((v.reshape(-1,3),nn.reshape(-1,3),uv.reshape(-1,2),np.array(t),1.))
def cord():
    """The turns of the coil, the plug at its end, and its sparks. cord.hpp lays them out between a cage and a fighter."""
    pieces=[]
    for _ in range(34):k=Kit();coil(k,CORD,9,4.6,1.4);pieces+=k.meshes()
    k=Kit();k.tube(CORD,[(-7,0,0),(0,0,0),(7,0,0)],3,12);k.tube(CORD,[(-10,0,0),(-7,0,0)],2.5,12);pieces+=k.meshes()
    rng=np.random.default_rng(3)
    for _ in range(6):
        k=Kit();z=rng.uniform(4,8.5,9)*np.array([1,-1]*4+[1]);k.tube(FEV,[(x,z[i]*.75,z[i]) for i,x in enumerate(np.linspace(-15,15,9))],.4,4)
        for i in (2,5):k.tube(FEV,[(-15+i*3.75,z[i]*.75,z[i]),(-12+i*3.75,z[i]*1.4,z[i]*1.8)],.3,4,tip=.3)
        pieces+=k.meshes()
    assert len(pieces)==41;return pieces
def cage(kit,coat):
    """Bars all round a pilot but for the way they look, and a roof for the cord to hang from."""
    X,BACK,FRONT,TOP=66,-50,46,172
    for x in (-X,X):
        for y in (BACK,FRONT):kit.box(coat,(x-3.5,y-3.5,0),(x+3.5,y+3.5,TOP),shade=.85,solid=False)
        for y in np.arange(BACK+13.7,FRONT-2,13.7):kit.tube(RUST,[(x,y,0),(x,y,TOP)],1.5,6,shade=.9)
        for z in (4,52,118,TOP-2):kit.box(RUST,(x-2,BACK,z-2),(x+2,FRONT,z+2),shade=.8,solid=False)
    for x in np.arange(-X+13.2,X-2,13.2):kit.tube(RUST,[(x,BACK,0),(x,BACK,TOP)],1.5,6,shade=.9)
    for z in (4,52,118,TOP-2):kit.box(RUST,(-X,BACK-2,z-2),(X,BACK+2,z+2),shade=.8,solid=False)
    for x in np.arange(-X,X+1,16.5):kit.tube(RUST,[(x,BACK,TOP),(x,FRONT,TOP)],1.7,6,shade=.7)
    for z in (4,34,TOP-1):kit.box(coat if z==TOP-1 else RUST,(-X,FRONT-2.5,z-2.5),(X,FRONT+2.5,z+2.5),shade=.85,solid=False)
    for x in np.arange(-X+13.2,X-2,13.2):kit.tube(RUST,[(x,FRONT,0),(x,FRONT,34)],1.5,6,shade=.9)
    kit.box(GRATE,(-X,BACK,-2),(X,FRONT,-.5),solid=False)
    # The transformer on the roof. plugin.cpp hangs the cord from its insulator, on the side where the pilot's own fighter stands.
    X=-50;kit.box(RUST,(X-16,0,TOP),(X+16,32,TOP+16),solid=False,shade=.9)
    for y in (6,26):
        kit.tube(FEV,[(X+22,y,TOP+2),(X+22,y,TOP+20)],5,12);kit.ball(PIPE,(X+22,y,TOP+21),(5.4,5.4,3),12);kit.tube(PIPE,[(X+22,y,TOP),(X+22,y,TOP+3)],5.6,12);kit.tube(RUBBER,[(X+22,y,TOP+22),(X+14,y,TOP+28),(X+6,16,TOP+17)],1.3,6)
    kit.tube(PIPE,[(X,16,TOP+4),(X,16,TOP-6)],4.2,12);kit.tube(LACE,[(X,16,TOP-3),(X,16,TOP-1)],6,12)
def plate(kit,key,middle,right,up,w):
    """Lettering on a flat board, facing right x up."""
    a,b,c,d=PLACES[key];h=w*(d-b)/(c-a);m,r,q=(np.array(x,float) for x in (middle,right,up));r/=np.linalg.norm(r);q/=np.linalg.norm(q)
    kit.face(SIGN,[m-r*w/2-q*h/2,m+r*w/2-q*h/2,m+r*w/2+q*h/2,m-r*w/2+q*h/2],[(a,d),(c,d),(c,b),(a,b)],solid=False)
def pit():
    k=Kit()
    k.face(SAND,[corner(i,APO+4,0) for i in range(-1,7)],scale=1/160)
    for s in range(8):
        gate=s in (0,4,1,3)                                    # four gates: east, west and the two behind the other rig
        south=s==6;w=55. if south else GATE;top=WALLTOP if south else HIGH
        a,b=HALF+1,w if gate or south else 0
        skins=PLATE if s%2 else RUST
        def wall(u,v,lo,hi):k.face(skins,[on(s,v,APO,lo),on(s,u,APO,lo),on(s,u,APO,hi),on(s,v,APO,hi)])
        if gate or south:
            wall(-a,-b,0,WALLTOP);wall(b,a,0,WALLTOP)
            if not south:wall(-b,b,top,WALLTOP)
            else:wall(-b,b,0,RIGZ)
            deep=210 if not south else 0
            if deep:                                           # a dark tunnel to wait in
                f=lambda u,o,z:on(s,u,APO+o,z)
                k.face(SAND,[f(-b,0,0),f(-b,deep,0),f(b,deep,0),f(b,0,0)][::1] if False else [f(b,0,0),f(-b,0,0),f(-b,deep,0),f(b,deep,0)],shade=.5)
                k.face(DARK,[f(-b,0,0),f(-b,deep,0),f(-b,deep,top),f(-b,0,top)][::-1],shade=.5);k.face(DARK,[f(b,0,0),f(b,deep,0),f(b,deep,top),f(b,0,top)],shade=.5)
                k.face(DARK,[f(-b,deep,0),f(b,deep,0),f(b,deep,top),f(-b,deep,top)][::-1],shade=.25);k.face(DARK,[f(-b,0,top),f(-b,deep,top),f(b,deep,top),f(b,0,top)][::-1],shade=.4)
        else:wall(-a,a,0,WALLTOP)
        for e in (-1,1):                                       # posts at every corner and beside every gate
            k.box(PIPE,(-7,-7,0),(7,7,WALLTOP+26),math.degrees(side(s)),on(s,e*(HALF-3),APO-3,0),solid=e<0,shade=.55)
            if gate:k.box(CORR,(-6,-9,0),(8,9,HIGH+14),math.degrees(side(s)),on(s,e*(GATE+8),APO-4,0),solid=False,shade=.7)
        if gate:
            k.box(CORR,(-7,-GATE-18,HIGH),(9,GATE+18,HIGH+20),math.degrees(side(s)),on(s,0,APO-5,0),solid=False,shade=.75)
            a_=side(s);plate(k,'gate',on(s,0,APO-13,HIGH+10),(-math.sin(a_)*-1,math.cos(a_)*-1,0),(0,0,1),84)
        if not south:
            k.box(PIPE,(-4,-HALF,WALLTOP),(10,HALF,WALLTOP+7),math.degrees(side(s)),on(s,0,APO,0),solid=False,shade=.6)
            for u in np.linspace(-HALF+14,HALF-14,9):k.tube(PIPE,[on(s,u,APO+3,WALLTOP+4),on(s,u,APO-20,WALLTOP+34)],2.6,5,tip=.08,shade=.7)
            for u in (-HALF+3,0,HALF-3):k.tube(PIPE,[on(s,u,APO+12,WALLTOP),on(s,u,APO+12,WALLTOP+190)],2.2,6,shade=.5)
            k.face(GRATE,[on(s,HALF,APO+12,WALLTOP+30),on(s,-HALF,APO+12,WALLTOP+30),on(s,-HALF,APO+12,WALLTOP+190),on(s,HALF,APO+12,WALLTOP+190)],scale=1/64,both=True,solid=False)
        # The stands: four steps up, all the way round but for the way in.
        for q in range(4):
            r0,r1,z0,z1=APO+(20 if q==0 else q*70),APO+(q+1)*70,WALLTOP+q*34,WALLTOP+q*34
            h0,h1=(math.tan(math.radians(22.5))*r for r in (r0,r1))
            cut=[(-h0,-h1,-58.,-58.),(58.,58.,h0,h1)] if south else [(-h0,-h1,h0,h1)]
            for u0,u1,v0,v1 in cut:
                k.face(DARK,[on(s,v0,r0,z0),on(s,u0,r0,z0),on(s,u1,r1,z1),on(s,v1,r1,z1)],shade=.8)
                k.face(RUST,[on(s,v1,r1,z1),on(s,u1,r1,z1),on(s,u1,r1,z1+34),on(s,v1,r1,z1+34)],shade=.7)
        r=APO+280;h=r*math.tan(math.radians(22.5));lo=WALLTOP+136
        for u,v in ([(-h,h)] if not south else [(-h,-58),(58,h)]):k.face(CORR,[on(s,v,r,lo),on(s,u,r,lo),on(s,u,r,520),on(s,v,r,520)],shade=.55)
        if south:k.face(CORR,[on(s,58,r,RIGZ+150),on(s,-58,r,RIGZ+150),on(s,-58,r,520),on(s,58,r,520)],shade=.55)
        k.face(CORR,[on(s,h,r,520),on(s,-h,r,520),(0,0,660)],shade=.4);k.tube(PIPE,[corner(s,r-4,300),corner(s,r-4,516),(0,0,652)],6,6,shade=.4)
    # The way in, between the stands, to the back of the rig.
    f=lambda u,o,z:on(6,u,o,z);far=APO+280
    k.face(PLATE,[f(55,-RIGY,RIGZ),f(-55,-RIGY,RIGZ),f(-55,far+90,RIGZ),f(55,far+90,RIGZ)],shade=.7)
    for u in (-58,58):
        w=[f(u,APO,0),f(u,far+90,0),f(u,far+90,RIGZ+300),f(u,APO,RIGZ+300)];k.face(WALL,w if u>0 else w[::-1],shade=.6)
    k.face(WALL,[f(58,far+90,RIGZ),f(-58,far+90,RIGZ),f(-58,far+90,RIGZ+150),f(58,far+90,RIGZ+150)],shade=.5);k.face(WALL,[f(-58,far,RIGZ+150),f(-58,far+90,RIGZ+150),f(58,far+90,RIGZ+150),f(58,far,RIGZ+150)],shade=.3)
    for y,way in ((RIGY,-1),(-RIGY,1)):                        # the two stands the rigs are bolted to
        k.box(BLUE if way<0 else RED,(-55,min(0,way*85)-20,0),(55,max(0,way*85)+20,RIGZ),0,(0,y,0),shade=.8)
        for x in (-50,50):k.tube(PIPE,[(x,y-way*16,RIGZ),(x,y-way*16,RIGZ+44),(x*.72,y-way*22,RIGZ+47)],2.4,6,shade=.7)
    # The board above the other rig, and a hoop of lamps over the sand.
    k.box(DARK,(-190,-8,372),(190,8,508),0,(0,APO+60,0),solid=False,shade=.4);plate(k,'title',(0,APO+51,452),(1,0,0),(0,0,1),350);plate(k,'motto',(0,APO+51,392),(1,0,0),(0,0,1),340)
    hoop=[(130*math.cos(a),130*math.sin(a),372) for a in np.linspace(0,math.tau,25)];k.tube(PIPE,hoop,5,6,shade=.4)
    for i in range(8):
        a=side(i);x,y=130*math.cos(a),130*math.sin(a);k.tube(RUST,[(x,y,374),(x,y,354)],7,8,tip=2.6,shade=.7);k.tube(PIPE,[(x,y,376),(x*.2,y*.2,640)],1.2,4,shade=.3)
    return k
def bars():
    k=Kit()
    for u in np.linspace(-54,54,10):k.tube(PIPE,[(0,u,-4),(0,u,HIGH+4)],3,6,shade=.6)
    for z in (18,70,122):k.box(RUST,(-3,-GATE,z),(3,GATE,z+8),shade=.8)
    k.face(PIPE,[(0,GATE,0),(0,-GATE,0),(0,-GATE,HIGH),(0,GATE,HIGH)],shade=0.,solid=True) if False else k.v.append(np.array([(x,y,z) for x in (-3.,3.) for y in (-GATE,GATE) for z in (0.,HIGH)]));k.t.append(np.array([(0,1,2),(1,3,2),(4,6,5),(5,6,7),(0,4,1),(1,4,5),(2,3,6),(3,7,6),(0,2,4),(2,6,4),(1,5,3),(3,5,7)])+k.n);k.n+=8;return k
def rig(coat):
    """What the armour is bolted into. Open to the front, low enough to see everything over."""
    k=Kit();cage(k,coat)
    k.tube(PIPE,[(34*math.cos(a),34*math.sin(a),2) for a in np.linspace(0,math.tau,17)],3,6,shade=.6);k.box(RUST,(-26,-30,0),(26,26,1.5),shade=.8,solid=False)
    for x in (-1,1):
        k.box(coat,(x*31-5,-44,0),(x*31+5,-32,138));k.tube(coat,[(x*31,-34,132),(x*31,-20,143),(x*27,0,146)],3.4,8,shade=.8)
        k.tube(coat,[(x*33,-34,96),(x*43,-14,84),(x*47,8,70),(x*48,24,58)],3.2,8);k.tube(PIPE,[(x*36,-34,62),(x*45,-10,56),(x*48,20,56)],2.2,6,shade=.6)
        k.tube(DARK,[(x*22,-38,128),(x*30,-52,96),(x*18,-54,52),(x*26,-42,8)],2.6,7,shade=.5)
    k.box(coat,(-36,-46,126),(36,-34,140),solid=False);k.box(RUST,(-20,-50,48),(20,-38,118),shade=.8,solid=False);k.tube(PIPE,[(-14,-52,56),(-14,-52,112)],6,10,shade=.9);k.tube(PIPE,[(14,-52,56),(14,-52,112)],6,10,shade=.9)
    k.tube(coat,[(-48,22,56),(-34,33,54),(0,37,54),(34,33,54),(48,22,56)],3,8);plate(k,'start',(0,37.5,60),(1,0,0),(0,.75,.66),62)
    # Two pads to punch, off to the sides so that they never hide the fight.
    for x,key in ((-1,'mine'),(1,'theirs')):
        k.tube(PIPE,[(x*48,22,56),(x*50,30,74)],2.4,6,shade=.7);m=np.array([x*50,31.,86.]);r=np.array([.86,x*-.50,0]);q=np.array([x*.18,.30,1.]);q/=np.linalg.norm(q);n=np.cross(r,q);c=[m+n*-3+r*u*15+q*v*11 for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))];k.face(RUST,c,solid=False,both=True);plate(k,key,m-n*2.4,r,q,27)
        plate(k,'swap',m-n*2.4-q*13.5,r,q,22)
    # Nothing of the frame itself stops anybody. A ring of plates holds the pilot in, and is only ever entered by the latch.
    k.v,k.t,k.n=[],[],0
    for i in range(8):
        a,b=(math.tau*(i+d)/8 for d in (0,1));w=[(27*math.cos(a),27*math.sin(a),0),(27*math.cos(b),27*math.sin(b),0),(27*math.cos(b),27*math.sin(b),110),(27*math.cos(a),27*math.sin(a),110)];k.v.append(np.array(w));k.t.append(np.array([(0,1,2),(0,2,3),(2,1,0),(3,2,0)])+k.n);k.n+=4
    return k
def latch():
    k=Kit();k.box(CORR,(-9,-3,58),(9,4,92),shade=.9);k.tube(PIPE,[(0,-3,66),(0,-12,70),(0,-16,86)],2.4,8,shade=1.);k.tube(SIGN_RED,[(0,-16.2,85),(0,-17,95)],3.6,8);k.box(PIPE,(-12,2,0),(-9,5,60),shade=.6);k.box(PIPE,(9,2,0),(12,5,60),shade=.6);return k
def cell_id():return SELF|0x800
def build():
    OUT.mkdir(parents=True,exist_ok=True);signs();paints();stat=b'';sizes={}
    for i,(name,make) in enumerate((('pit',pit),('gate',bars),('rig',lambda:rig(BLUE)))):
        lo,hi=make().model(name);stat+=rec('STAT' if name!='gate' else 'STAT',SELF|0x810+i,sub('EDID','FCDR'+name.title())+sub('OBND',P('<6h',*lo,*hi))+sub('MODL',HOME+name+'.nif'))
    lo,hi=rig(RED).model('rig_red');stat+=rec('STAT',SELF|0x814,sub('EDID','FCDRRigRed')+sub('OBND',P('<6h',*lo,*hi))+sub('MODL',HOME+'rig_red.nif'))
    # Strapped and fitted to people while the game runs, so they need no records.
    for c in BANDS:band(c,6.3,5.5).model('arm_'+c);band(c,4.7,5.).model('wrist_'+c)
    spine().model('spine','FCDR_Spine');[pack(c).model('pack_'+c,'FCDR_Pack') for c in LEATHER]
    for n,way in (('l',-1),('r',1)):
        spring().model('spring_'+n,'FCDR_Spring'+n.upper())
        for c in LEATHER:glove(c,way).model(f'glove_{c}_{n}','FCDR_Glove'+n.upper());pad(c).model(f'pad_{c}_{n}','FCDR_Pad'+n.upper())
    save('cord','FCDR_Cord',cord());stat+=rec('STAT',SELF|0x815,sub('EDID','FCDRCord')+sub('OBND',P('<6h',-150,-150,0,150,150,300))+sub('MODL',HOME+'cord.nif'))
    lo,hi=latch().model('latch');acti=rec('ACTI',SELF|0x813,sub('EDID','FCDRLatch')+sub('OBND',P('<6h',*lo,*hi))+sub('FULL','Pit Rig - Climb In')+sub('MODL',HOME+'latch.nif'))
    # A small spatter for a clean punch: the game's own spray, with no push, no harm and no sound.
    acti2=rec('EXPL',SELF|0x830,sub('EDID','FCDRSpatter')+sub('OBND',bytes(12))+sub('FULL','Spatter')+sub('MODL','Gore\\BloodSprayLimb01.nif')+sub('DATA',P('<3f3IfIIfffI',0,0,40,0,0,67,1,0x2ed47,0,0,0,0,1)))      # 67: leaves the screen alone, as the game's own limb bursts do
    # The rigs' suits, one blue and one red: the game's T-51b by name under paint of our own. Anybody may be bolted into
    # them. No training, no bonus, no weight.
    coats=b''.join(rec('TXST',SELF|0x835+i,sub('EDID','FCDRPaint'+c.title())+sub('OBND',bytes(12))+sub('TX00',HOME+f'suit_{c}.dds')+sub('TX01','armor\\t-51bpowerarmor\\T-51b PowerArmor_n.dds')+sub('DNAM',bytes(2))) for i,c in enumerate(TEAM));suit=b''
    parts=(('UpperBody','PipboyOff','PipboyOff','PipboyOn','PipboyOff',None,None,'PipboyOn','Arms02'),('Helmet',None,'Neckpiece'))     # as they come in the game's two models
    coat=lambda k,team:(lambda rows:P('<I',len(rows))+b''.join(P('<I',len(n))+n.encode()+P('<2I',SELF|0x835+team,i) for i,n in rows))([(i,n) for i,n in enumerate(parts[k]) if n])
    for i,row in next(iter(R.sources())).named(b'ARMO'):
        if i not in (0xa6f77,0xa6f78):continue
        k=i-0xa6f77
        for team,colour in enumerate(TEAM):
            out=b''
            for tag,v in row:
                if tag in (b'EITM',b'SCRI'):continue
                if tag==b'EDID':v=('FCDRRig'+('Suit','Helmet')[k]+colour.title()).encode()+b'\0'
                if tag==b'FULL':v=(colour.title()+(' Pit Rig',' Pit Rig Helmet')[k]).encode()+b'\0'
                if tag==b'BMDT':v=v[:4]+bytes([v[4]&~0x20])+v[5:]
                if tag==b'DATA':v=P('<iif',0,1000,0)
                out+=sub(tag.decode(),v)
                if tag==b'MODT':out+=sub('MODS',coat(k,team))
            suit+=rec('ARMO',SELF|0x831+k+2*team,out)
    assert suit.count(b'ARMO')==4
    lamp=lambda i,name,r,g,b,far,fade:rec('LIGH',i,sub('EDID',name)+sub('OBND',bytes(12))+sub('DATA',P('<iI4BIffIf',-1,far,r,g,b,0,0,1.,90.,0,0.))+sub('FNAM',P('<f',fade)))
    lights=lamp(SELF|0x820,'FCDRHot',255,214,160,620,.62)+lamp(SELF|0x821,'FCDRRed',255,64,30,260,.9)+lamp(SELF|0x822,'FCDRPadBlue',80,140,255,90,.3)+lamp(SELF|0x824,'FCDRPadRed',255,64,30,90,.3)+lamp(SELF|0x825,'FCDRPilot',235,215,185,150,2.4)+lamp(SELF|0x826,'FCDRCornerBlue',70,130,255,210,.9)+lamp(SELF|0x827,'FCDRCornerRed',255,60,34,210,.9)+lamp(SELF|0x823,'FCDRDim',150,120,96,520,.7)
    S=SELF|0x840;fixed=ref(S,SELF|0x810,(0,0,0),name='FCDRPit1',persist=True);n=S+1;spots=iter(range(SELF|0x900,SELF|0x906))
    def add(base,xyz,yaw=0,name=''):
        nonlocal fixed,n;fixed+=ref(n,base,xyz,yaw,name=name,persist=True);n+=1
    for s,name in ((0,'East'),(1,'NorthEast'),(3,'NorthWest'),(4,'West')):x,y,z=on(s,0,APO+3,0);add(SELF|0x811,(x,y,z),-45*s,'FCDRGate'+name)
    add(SELF|0x812,(0,RIGY,RIGZ),0,'FCDRRigSouth');add(SELF|0x814,(0,-RIGY,RIGZ),180,'FCDRRigNorth')
    for name,xyz,yaw in (('Pilot',(0,RIGY,RIGZ+2),0),('Rival',(0,-RIGY,RIGZ+2),180),('Mine',(-29,-29,2),45),('Theirs',(29,29,2),225),('Entry',(0,-APO-300,RIGZ+4),0),('Middle',(0,0,60),0)):fixed+=ref(next(spots),0x34,xyz,yaw,name='FCDRSpot'+name,persist=True)     # plugin.cpp knows these numbers
    fixed+=ref(SELF|0x908,SELF|0x813,(0,RIGY-60,RIGZ),0,name='FCDRLatch1',persist=True)
    for i in range(2):fixed+=ref(SELF|0x909+i,SELF|0x815,(0,(-1,1)[i]*150,RIGZ+90),0,name='FCDRCord'+('Blue','Red')[i],persist=True)
    # Twelve places in the stands, nobody over the way in. plugin.cpp knows these numbers too.
    for i,(k,u,q) in enumerate(((2,-.10,0),(2,.12,1),(1,.05,0),(3,-.06,0),(0,.10,1),(4,-.09,1),(1,-.20,1),(3,.21,1),(2,.0,2),(5,.08,0),(7,-.08,0),(0,-.14,0))):
        a=side(k)+u;r=(APO+q*70+44)/math.cos(u);fixed+=ref(SELF|0x910+i,0x34,(r*math.cos(a),r*math.sin(a),WALLTOP+q*34+2),(270-math.degrees(a))%360,name=f'FCDRSeat{i:02}',persist=True)
    add(SELF|0x837,(0,0,220))
    for a in (45,165,285):add(SELF|0x820,(120*math.cos(math.radians(a)),120*math.sin(math.radians(a)),330))
    for s in (0,1,3,4):add(SELF|0x821,on(s,0,APO+90,110))
    for x in (-46,46):add(SELF|0x822 if x<0 else SELF|0x824,(x,RIGY+10,RIGZ+112))
    add(SELF|0x826,(0,RIGY+75,RIGZ+40));add(SELF|0x827,(0,-RIGY-75,RIGZ+40))
    add(SELF|0x825,(0,RIGY-6,RIGZ+128))
    for s in (1,3,5,7):add(SELF|0x823,on(s,0,APO+150,400))
    add(SELF|0x823,(0,-APO-200,RIGZ+130))
    # The game's own steel mill picture settings (DLCPittSteelMillInterior): without any, the lamps burn out.
    # Warm dusk indoors, with a little dust in the air.
    ambient=P('<4B4B4Bff2iff',92,80,70,0,60,52,46,0,38,28,21,0,300.,3600.,0,0,1.,6000.)+P('<f',1.)
    cell=rec('CELL',cell_id(),sub('EDID','FCDRPitCell')+sub('FULL','Dead Ringers')+sub('DATA',b'\1')+sub('XCLL',ambient)+sub('XCIM',P('<I',0x092BCF)));low=cell_id()&0xffffff
    cells=group('CELL',0,group(low%10,2,group(low//10%10,3,cell+group(cell_id(),6,group(cell_id(),8,fixed)))))
    # The Thorn's crowd, out of the player's own game. Its record there is turned all the way down.
    crowd=rec('SOUN',SELF|0x837,sub('EDID','FCDRCrowd')+sub('OBND',bytes(12))+sub('FNAM','fx\\amb\\thethorn\\amb_thethorn_walla_lp.wav')+sub('RNAM',b'\0')+sub('SNDD',bytes.fromhex('0706000050000000')+P('<h',700)+bytes.fromhex('0000640032001400050000005000800000000000000000000000')))
    data=group('TXST',0,coats)+group('SOUN',0,crowd)+group('ACTI',0,acti)+group('ARMO',0,suit)+group('STAT',0,stat)+group('LIGH',0,lights)+cells+group('EXPL',0,acti2);(OUT/ESP).write_bytes(R.plugin(data,0xc00,description='Dead Ringers | Two rigs enter. Nobody leaves.'))
    print(ESP,(OUT/ESP).stat().st_size,'bytes,',n-S,'placed')
if __name__=='__main__':build()
