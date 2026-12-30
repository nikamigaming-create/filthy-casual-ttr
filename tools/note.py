"""A handwritten wasteland note of what is being tested. Everything on it is drawn here: no game art.

  python -B tools/note.py        -> outputs/Filthy-Casuals-Note.png
"""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/Filthy-Casuals-Note.png'
W,H=1600,2000
R=random.Random(77)
N=np.random.default_rng(77)
F='C:/Windows/Fonts/'
PEN=F+'Inkfree.ttf'
BRUSH=F+'segoeprb.ttf'


def noise(w,h,cell,octaves=1):
    out=np.zeros((h,w),np.float32)
    amp=1
    total=0
    for _ in range(octaves):
        small=N.random((max(2,int(h/cell)+2),max(2,int(w/cell)+2))).astype(np.float32)
        out+=amp*np.asarray(Image.fromarray(small).resize((w,h),Image.BICUBIC))
        total+=amp
        amp*=.5
        cell=max(1.5,cell/2)
    return out/total


def warp(a,dx,dy):
    h,w=a.shape[:2]
    y,x=np.mgrid[0:h,0:w].astype(np.float32)
    x=np.clip(x+dx,0,w-1.01)
    y=np.clip(y+dy,0,h-1.01)
    i,j=y.astype(int),x.astype(int)
    u,v=y-i,x-j
    return a[i,j]*(1-u)*(1-v)+a[i+1,j]*u*(1-v)+a[i,j+1]*(1-u)*v+a[i+1,j+1]*u*v


class Ink:
    def __init__(self):
        self.m=Image.new('L',(W,H),0)
        self.d=ImageDraw.Draw(self.m)

    def write(self,x,y,text,size,font=PEN,slope=0.,bold=1):
        """One letter at a time: nobody writes the same letter twice, or on a ruler."""
        start=x
        drift=R.random()*6
        for ch in text:
            s=size*R.uniform(.95,1.06)
            f=ImageFont.truetype(font,int(s))
            adv=f.getlength(ch)
            if ch!=' ':
                box=int(s*2.2)
                g=Image.new('L',(box,box),0)
                ImageDraw.Draw(g).text((box*.3,box*.25),ch,font=f,fill=255,stroke_width=bold)
                g=g.rotate(R.gauss(0,2.3)-math.degrees(math.atan(slope)),Image.BICUBIC,center=(box*.3+adv/2,box*.6))
                yy=y+(x-start)*slope+math.sin((x-start)/95+drift)*size*.045+R.gauss(0,size*.016)
                at=(int(x-box*.3),int(yy-box*.25))
                old=self.m.crop((*at,at[0]+box,at[1]+box))
                self.m.paste(Image.fromarray(np.maximum(np.asarray(old),np.asarray(g))),at)
            x+=adv*R.uniform(.94,1.03)
        return x

    def line(self,pts,width=5,wob=2.5):
        """A pen line: slightly off, a little thicker in the middle."""
        P=[]
        for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
            n=max(2,int(math.hypot(x1-x0,y1-y0)/7))
            P+=[(x0+(x1-x0)*k/n,y0+(y1-y0)*k/n) for k in range(n)]
        P.append(pts[-1])
        a,b=R.random()*6,R.random()*6
        P=[(x+math.sin(i*.19+a)*wob+R.gauss(0,.35),y+math.sin(i*.23+b)*wob+R.gauss(0,.35)) for i,(x,y) in enumerate(P)]
        for i,(p,q) in enumerate(zip(P,P[1:])):
            w=width*(.75+.4*math.sin(math.pi*i/len(P)))
            self.d.line([p,q],fill=255,width=max(2,round(w)))
            self.d.ellipse([q[0]-w/2,q[1]-w/2,q[0]+w/2,q[1]+w/2],fill=255)

    def loop(self,x,y,rx,ry,turns=1.08,width=5):
        a=R.uniform(-2.4,-1.9)
        n=60
        self.line([(x+rx*(1+.03*k/n)*math.cos(a+k/n*turns*2*math.pi),y+ry*math.sin(a+k/n*turns*2*math.pi)) for k in range(n+1)],width,.6)

    def box(self,x,y,s):
        self.line([(x,y+3),(x+s,y-2),(x+s+3,y+s),(x-2,y+s+2),(x+1,y-4)],5,1.2)

    def done(self,press=.36,grain=.42):
        a=np.asarray(self.m,np.float32)/255
        a=warp(a,(noise(W,H,38)-.5)*6,(noise(W,H,42)-.5)*6)
        return np.clip(a*(1-press*np.clip(noise(W,H,26,3)*1.7-.35,0,1))*(1-grain*(noise(W,H,2.2)>.70)),0,1)


# ---- the page ----


LEFT,TOP,RIGHT,BOTTOM=130,120,1470,1890
ink,marker,red=Ink(),Ink(),Ink()
ink.write(250,205,'TESTING',150,PEN,-.02,4)
ink.line([(255,392),(560,378),(905,384)],8)
ink.line([(300,410),(620,399),(868,402)],5)
ink.write(960,250,'VR stuff. TTWVR',56,slope=-.05)
ink.write(972,322,'do NOT lose this',58,slope=-.05)
ITEMS=[('Flashlight. hand or head','mind the cord'),
       ('Gun wheel. Stimpak wheel',None),
       ('Fingers that actually move',None),
       ('Drink it, keep the bottle',None),
       ('Bows + crossbows',None),
       ('Cars. hands on the wheel','brakes: ask me later'),
       ('Ride a Deathclaw','you first'),
       ('Be a mutant. or a ghoul. or a robot',None),
       ('Pool with Sunny','loser buys'),
       ('Easy Pete is a ROBOT','long story')]
y=462
notes=[]
for text,aside in ITEMS:
    ink.box(232,y+10,42)
    x=ink.write(312,y-4,text,66,slope=R.uniform(-.012,.006))
    if aside:
        notes.append((x,y,aside))
    y+=95
for x,yy,aside in notes:
    red.write(min(x+34,RIGHT-60-ImageFont.truetype(PEN,46).getlength(aside)),yy+16,aside,46,slope=-.05)
# Bow doodle beside its line, and an eight ball beside the pool line.
bx,by=930,462+95*4+36
ink.line([(bx+math.cos(t)*34,by+math.sin(t)*46) for t in np.linspace(-1.45,1.45,16)],5,.5)
ink.line([(bx+4,by-45),(bx-26,by),(bx+4,by+45)],3,.4)
ink.line([(bx-26,by),(bx+96,by-3)],4,.6)
ink.line([(bx+78,by-14),(bx+98,by-3),(bx+80,by+9)],4,.3)
# What is not ready yet: written down, then blacked out.
y+=22
ink.write(236,y,'NOT YET:',74,slope=-.015,bold=2)
ink.line([(240,y+92),(515,y+86)],5)


def black(x0,x1,yy,h=58):
    for k in range(5):
        o=(k-2)*h/5.4
        marker.line([(x0+R.uniform(-12,8),yy+o+R.uniform(-4,4)),((x0+x1)/2,yy+o+R.uniform(-3,3)),(x1+R.uniform(-8,14),yy+o+R.uniform(-5,5))],17,1.6)


x=ink.write(585,y+4,'2 go in.',62)
black(x+26,x+440,y+44)
x=ink.write(585,y+88,'the road to',62)
black(x+26,x+345,y+130)
red.write(252,y+112,"(don't ask)",50,slope=-.06)
yy=y+212
ink.write(250,yy,"if it breaks, that's the test.",60,slope=-.018)
ink.write(905,yy+72,'- the Filthy Casuals',62,slope=-.03)
ink.line([(925,yy+142),(1200,yy+128),(1425,yy+126)],4)
print('last line',yy+142,'page ends',BOTTOM)

# ---- paper ----
Y,X=np.mgrid[0:H,0:W].astype(np.float32)
edge=lambda s,c:(noise(W,H,c,4)-.5)*s
inside=np.minimum.reduce([X-LEFT+edge(26,60),RIGHT-X+edge(26,60),Y-TOP+edge(30,40),BOTTOM-Y+edge(64,46)])
alpha=np.clip(inside/1.6,0,1)
tone=np.array([214,193,146],np.float32)[None,None]*(.86+.22*noise(W,H,300,4))[...,None]
tone*=(1-.05*(noise(W,H,1.6)-.5)-.06*(noise(W,H,7,2)-.5))[...,None]
burn=np.clip(1-inside/150,0,1)**2.1*(.35+.75*noise(W,H,120,3))
tone=tone*(1-burn[...,None]*np.array([.42,.55,.72]))
for a,b,c in ((0,1,770),(0,1,1335),(1,0,806)):      # Folded in three, then in half.
    d=(X*a+Y*b)-c+(noise(W,H,160,2)-.5)*10
    f=.5+.5*noise(W,H,50,2)
    tone*=(1-.24*np.exp(-(d/2.6)**2)*f-.075*np.exp(-np.abs(d-9)/34)+.07*np.exp(-np.abs(d+9)/30))[...,None]
# Somebody's coffee.
rr=np.hypot(X-1235,Y-1010)+(noise(W,H,90,2)-.5)*12
ang=np.arctan2(Y-1010,X-1235)
ring=(np.exp(-((rr-176)/6)**2)*.55+np.exp(-((rr-168)/20)**2)*.18+(rr<170)*.05)*np.clip(.55+.7*np.sin(ang+.8)+.4*noise(W,H,70),.05,1)
tone=tone*(1-ring[...,None]*np.array([.38,.55,.75]))
stain=np.clip((noise(W,H,230,4)-.60)*5,0,1)*.22
tone=tone*(1-stain[...,None]*np.array([.35,.5,.7]))
for m,color,p in ((ink.done(),(38,34,44),.5),(red.done(),(140,34,24),.4),(marker.done(.10,.12),(17,16,18),.1)):
    m=(m*.93)[...,None]
    tone=tone*(1-m)+(tone*.10+np.array(color,np.float32)*.9)*m
# ---- the rusty table under it ----
table=np.array([46,42,37],np.float32)[None,None]*(.55+.9*noise(W,H,240,5))[...,None]
rust=np.clip((noise(W,H,170,5)-.5)*5,0,1)[...,None]
table=table*(1-rust)+np.array([88,49,25],np.float32)*(.45+.8*noise(W,H,12,3))[...,None]*rust
scr=Image.new('L',(W,H))
sd=ImageDraw.Draw(scr)
for _ in range(150):
    x,yq,t,l=R.uniform(0,W),R.uniform(0,H),R.gauss(.5,.5),R.uniform(30,300)
    sd.line([(x,yq),(x+l*math.cos(t),yq+l*math.sin(t))],fill=R.randint(20,90))
table+=np.asarray(scr,np.float32)[...,None]*.35
shade=np.asarray(Image.fromarray((alpha*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(20)),np.float32)/255
shade=np.roll(shade,(18,12),(0,1))
table*=(1-.78*shade)[...,None]
img=table*(1-alpha[...,None])+tone*alpha[...,None]
# ---- tape ----
for cx,cy,deg,l in ((330,128,-9,250),(1290,132,7,230)):
    t=math.radians(deg)
    u=(X-cx)*math.cos(t)+(Y-cy)*math.sin(t)
    v=-(X-cx)*math.sin(t)+(Y-cy)*math.cos(t)
    m=np.clip((l/2-np.abs(u)+3.5*np.sin(v*.9)+(noise(W,H,5)-.5)*8)/1.5,0,1)*np.clip((42-np.abs(v))/1.5,0,1)
    c=np.array([176,166,128],np.float32)*(.8+.25*noise(W,H,30,3)+.05*np.sin(v*.8))[...,None]
    img=img*(1-m[...,None]*.74)+c*m[...,None]*.74
img*=(1.07-.62*np.clip(np.hypot((X-W*.46)/W,(Y-H*.42)/H)-.22,0,1)**1.1)[...,None]
img+=N.normal(0,3.2,(H,W,1))
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(OUT,optimize=True)
print(OUT,OUT.stat().st_size//1024,'KB')
