"""Fallout-flavoured optical wipes and title art for the widescreen showcase.

Everything here is drawn from scratch. No game textures, logos or mascots.
A wipe is a scalar field: the incoming shot shows where field < progress, and
a printed band rides along the edge.
"""
from functools import lru_cache
import math
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H=1920,1080
INK=(16,15,17)
CREAM=(246,232,197)
GOLD=(255,190,99)
RUST=(214,92,46)
TEAL=(43,92,92)
MINT=(128,255,158)
SAND=(205,160,104)
FONTS='C:/Windows/Fonts/'
SLAB,COND,MONO,SCRIPT='ROCKEB.TTF','impact.ttf','consolab.ttf','SCRIPTBL.TTF'

@lru_cache(None)
def font(name,size):return ImageFont.truetype(FONTS+name,size)

@lru_cache(1)
def grid():
    y,x=np.mgrid[0:H,0:W].astype('f4')
    return x,y

def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

@lru_cache(1)
def dust():
    """Tileable rolling dust used by the storm wipe."""
    r=np.random.default_rng(2077)
    total=np.zeros((H,W),'f4')
    for cells,gain in ((5,1.),(11,.55),(27,.3),(70,.16)):
        n=r.random((cells,cells*2)).astype('f4')
        # Interpolate across the join so a rolled copy has no seam.
        total+=gain*cv.resize(np.hstack((n,n,n)),(W*3,H),interpolation=cv.INTER_CUBIC)[:,W:2*W]
    lo,hi=total.min(),total.max()
    return (total-lo)/(hi-lo)

def gear_mask(cx,cy,r,turn,teeth=12):
    """Vault door silhouette: a toothed wheel."""
    x,y=grid()
    dx,dy=x-cx,y-cy
    d=np.hypot(dx,dy)
    a=np.arctan2(dy,dx)-turn
    tooth=np.clip(3.2*np.cos(a*teeth),-1,1)
    return d-r*(1+.055*tooth)

def band(out,field,edges):
    """Paint printed stripes, listed from the leading edge backwards."""
    for lo,hi,colour in edges:
        m=(field>=lo)&(field<hi)
        out[m]=colour
    return out

def mix(a,b,alpha):
    k=alpha[...,None]
    return (a*(1-k)+b*k).astype('u1')

def stripes(a,b,field):
    """field<0 is the new shot. Stripes sit just ahead of the edge, in pixels."""
    out=np.where((field<0)[...,None],b,a)
    return band(out,field,((0,16,CREAM),(16,52,RUST),(52,64,INK),(64,100,GOLD),(100,108,INK)))

def vault(a,b,t):
    """The door rolls through. Its rim carries the new scene behind it."""
    x,y=grid()
    p=ease(t)
    r=620
    cx=-r*1.2+p*(W+2.4*r)
    spin=(cx/r)
    g=gear_mask(cx,H/2,r,spin)
    out=np.where((x<cx)[...,None],b,a)
    disc=g<0
    d=np.hypot(x-cx,y-H/2)
    ang=np.arctan2(y-H/2,x-cx)-spin
    metal=70+22*np.cos(ang*2+.6)+10*dust()
    plate=np.stack((metal*1.03,metal*1.0,metal*.9),-1)
    out=np.where(disc[...,None],plate,out)
    lit=(np.abs(d-r*.86)<7)|(np.abs(d-r*.56)<9)|(np.abs(d-r*.2)<8)
    out[disc&lit]=(34,34,32)
    yellow=(np.abs(d-r*.71)<r*.055)
    hazard=(np.sin(ang*24)>0)
    out[disc&yellow&hazard]=(222,172,52)
    out[disc&yellow&~hazard]=(26,25,24)
    for k in range(8):
        u=spin+k*math.tau/8
        out[np.hypot(x-cx-math.cos(u)*r*.38,y-H/2-math.sin(u)*r*.38)<r*.045]=(27,27,26)
    out[(g>=0)&(g<10)]=INK
    return out.astype('u1')

def burst(a,b,t):
    """Atomic sunburst: rays race ahead of an opening circle."""
    x,y=grid()
    d=np.hypot(x-W/2,y-H/2)
    an=np.arctan2(y-H/2,x-W/2)
    reach=ease(t)*1290
    point=np.abs(((an*18/math.tau+t*.4)%1)-.5)*2
    ray=(point**2.2*250+(1-point)*-20)*math.sin(math.pi*min(1,t))
    return stripes(a,b,d-reach-ray)

def clock(a,b,t):
    x,y=grid()
    an=(np.arctan2(x-W/2,-(y-H/2))+math.tau)%math.tau
    d=np.maximum(60,np.hypot(x-W/2,y-H/2))
    f=(an-ease(t)*(math.tau+.2)+.1)*np.minimum(d,760)
    return stripes(a,b,f)

def slash(a,b,t):
    x,y=grid()
    f=x+.52*(y-H/2)-(-420+ease(t)*(W+840))
    return stripes(a,b,f)

def chip(a,b,t):
    """Casino iris: a spinning poker chip opens on the new scene."""
    x,y=grid()
    r=ease(t)*1290
    d=np.hypot(x-W/2,y-H/2)
    an=np.arctan2(y-H/2,x-W/2)+t*2.4
    out=np.where((d<r)[...,None],b,a)
    w=60+80*math.sin(math.pi*min(1,t))
    rim=(d>=r)&(d<r+w)
    if r>4:
        wedge=np.sin(an*10)>.1
        out[rim&wedge]=CREAM
        out[rim&~wedge]=(151,36,30)
        out[(np.abs(d-r)<5)|(np.abs(d-r-w)<5)]=INK
    return out

def storm(a,b,t):
    """A wall of sand crosses the frame and uncovers the next place."""
    x,_=grid()
    n=np.roll(dust(),int(-t*640),1)
    p=ease(t)
    front=x/W+.42*(n-.5)
    cover=np.clip((p*2.55-front-.02)*5,0,1)
    clear=np.clip((p*2.55-front-1.02)*4,0,1)
    tone=.62+.55*np.roll(dust(),int(-t*900),1)
    sand=np.clip(np.stack([c*tone for c in SAND],-1),0,255)
    return mix(mix(a,sand,cover),b,clear)

def tube(a,b,t):
    """The Pip-Boy tube collapses to a line, then the next channel opens."""
    out=np.zeros_like(a)
    src,k=(a,1-ease(t*2)) if t<.5 else (b,ease(t*2-1))
    h=max(6,int(H*k))
    y0=(H-h)//2
    pic=cv.resize(src,(W,h),interpolation=cv.INTER_AREA).astype('f4')
    grey=pic.mean(-1,keepdims=True)/255
    green=grey*np.array(MINT,'f4')*1.25
    amount=1-k
    pic=pic*(1-amount)+green*amount+70*amount
    pic[::3]*=1-.35*amount
    out[y0:y0+h]=np.clip(pic,0,255)
    glow=np.exp(-((grid()[1]-H/2)/18)**2)*amount*230
    return np.clip(out+glow[...,None]*np.array((.55,1,.65)),0,255).astype('u1')

def road(a,b,t):
    """Slats lock in from alternate sides, like highway lines at speed."""
    out=a.copy()
    n=9
    h=H//n
    for i in range(n):
        p=ease((t-.035*i)/.7)
        edge=int(p*(W+90))
        y=slice(i*h,(i+1)*h)
        if i%2:
            out[y,max(0,W-edge+90):]=b[y,max(0,W-edge+90):]
            if 0<p<1:out[y,max(0,W-edge):max(0,W-edge+90)]=GOLD if i%4==1 else CREAM
        else:
            out[y,:max(0,edge-90)]=b[y,:max(0,edge-90)]
            if 0<p<1:out[y,max(0,edge-90):edge]=RUST if i%4 else GOLD
    return out

def flash(a,b,t):
    """Overexposure and a dirty white frame. Capped well under full white."""
    k=1-abs(2*t-1)
    src=(a if t<.5 else b).astype('f4')
    return np.clip(src*(1-.72*k)+np.array((238,206,150),'f4')*.72*k,0,255).astype('u1')

WIPES=dict(vault=vault,burst=burst,clock=clock,slash=slash,chip=chip,storm=storm,tube=tube,road=road,flash=flash)

def centre(d,x,y,text,face,size,fill,space=0,shadow=None):
    f=font(face,size)
    dx=[d.textlength(c,font=f) for c in text]
    at=x-(sum(dx)+space*(len(text)-1))/2
    for c,w in zip(text,dx):
        if shadow:d.text((at+shadow,y+shadow),c,font=f,fill=INK,anchor='lm')
        d.text((at,y),c,font=f,fill=fill,anchor='lm')
        at+=w+space

def aged(im,seed,strength=5):
    r=np.random.default_rng(seed)
    a=np.asarray(im).astype('f4')
    a+=r.normal(0,strength,(H,W,1))
    s=r.random((H,W))
    a[s<.0016]*=.45
    a[s>.9990]+=60
    x,y=grid()
    v=1-.36*np.clip(np.hypot((x-W/2)/W,(y-H/2)/H)*1.45-.32,0,1)
    return np.clip(a*v[...,None],0,255).astype('u1')

def rays(d,cx,cy,c1,n=28,phase=0):
    for i in range(n):
        u=phase+i*math.tau/n
        d.polygon([(cx,cy)]+[(cx+2400*math.cos(u+k),cy+2400*math.sin(u+k)) for k in (0,math.pi/n)],c1)

def atom(d,x,y,r,c,w=6):
    for k in range(3):
        u=k*math.pi/3
        pts=[]
        for q in np.linspace(0,math.tau,90):
            px,py=r*math.cos(q),r*.36*math.sin(q)
            pts.append((x+px*math.cos(u)-py*math.sin(u),y+px*math.sin(u)+py*math.cos(u)))
        d.line(pts,c,w,joint='curve')
    d.ellipse((x-r*.15,y-r*.15,x+r*.15,y+r*.15),c)

def horizon(d,y,seed,colour,height):
    r=np.random.default_rng(seed)
    pts=[(0,H),(0,y)]
    for x in range(0,W+30,24):
        m=.55*math.sin(x/260+seed)+.45*math.sin(x/97+seed*2)
        pts.append((x,y-height*(.5+.5*m)-r.random()*13))
    d.polygon(pts+[(W,H)],colour)

def pylons(d,y):
    old=None
    for x,s in ((130,1.),(505,.72),(815,.5),(1060,.35),(1245,.25)):
        top=y-360*s
        d.line((x,y+30,x,top),INK,max(3,int(17*s)))
        for k in (.1,.24):
            d.line((x-92*s,top+360*s*k,x+92*s,top+360*s*k),INK,max(2,int(10*s)))
        if old:
            ox,ot,os=old
            for side in (-84,84):
                a0=(ox+side*os,ot+36*os)
                a1=(x+side*s,top+36*s)
                d.line([(a0[0]+(a1[0]-a0[0])*q,a0[1]+(a1[1]-a0[1])*q+150*os*q*(1-q)) for q in np.linspace(0,1,24)],INK,3)
        old=(x,top,s)

@lru_cache(None)
def poster(main,sub,top,foot,sky='dusk'):
    lo,hi={'dusk':((24,38,46),(222,104,50)),'teal':((14,35,38),(66,126,116)),'night':((10,14,28),(86,60,92)),
           'noon':((196,120,58),(250,206,132)),'rust':((52,20,16),(206,84,40))}[sky]
    im=Image.new('RGB',(W,H))
    d=ImageDraw.Draw(im)
    for y in range(H):
        p=min(1,y/880)**1.5
        d.line((0,y,W,y),tuple(int(a+(b-a)*p) for a,b in zip(lo,hi)))
    glow=Image.new('RGBA',(W,H))
    g=ImageDraw.Draw(glow)
    rays(g,W/2,860,(255,214,140,34))
    im.paste(glow,(0,0),glow)
    for i in range(150):
        yy=690+i*2
        q=170**2-(yy-860)**2
        if q>0 and i%4!=3:
            w=math.sqrt(q)
            d.line((W/2-w,yy,W/2+w,yy),GOLD,2)
    horizon(d,880,3,tuple(int(c*.52) for c in hi),110)
    horizon(d,945,8,tuple(int(c*.3) for c in hi),84)
    pylons(d,970)
    horizon(d,1000,5,INK,44)
    d.polygon(((W/2-9,968),(W/2+9,968),(W/2+330,H),(W/2-330,H)),(24,22,23))
    for a,b in ((974,982),(992,1006),(1022,1046),(1066,1080)):
        q0,q1=(a-968)/112,(b-968)/112
        d.polygon(((W/2-1-8*q0,a),(W/2+1+8*q0,a),(W/2+1+8*q1,b),(W/2-1-8*q1,b)),GOLD)
    light=sky=='noon'
    word=(58,24,16) if light else CREAM
    accent=(150,44,24) if light else GOLD
    d.rectangle((34,34,W-35,H-35),outline=accent,width=4)
    d.rectangle((48,48,W-49,H-49),outline=accent,width=1)
    atom(d,W/2,154,62,accent,5)
    d.line((250,154,W/2-100,154),accent,3)
    d.line((W/2+100,154,W-250,154),accent,3)
    if top:centre(d,W/2,268,top,MONO,34,word,11)
    lines=main.split('|')
    size=186 if len(lines)==1 else 150
    while max(font(SLAB,size).getlength(s) for s in lines)>1560:size-=4
    y0=432 if len(lines)==1 else 386
    for i,s in enumerate(lines):centre(d,W/2,y0+i*size*1.02,s,SLAB,size,word,2,None if light else 8)
    centre(d,W/2,y0+(len(lines)-1)*size*1.02+size*.92,sub,COND,60,accent,9,None if light else 4)
    if foot:
        half=font(MONO,24).getlength(foot)/2+2*len(foot)+30
        d.rounded_rectangle((W/2-half,988,W/2+half,1034),10,fill=INK,outline=accent,width=2)
        centre(d,W/2,1012,foot,MONO,24,CREAM,4)
    return aged(im,len(main)*31+len(sub))

def camera_view(d):
    s='CAMERA VIEW'
    tw=int(font(MONO,24).getlength(s))
    d.rounded_rectangle((W-tw-108,54,W-60,104),10,fill=(*INK,210),outline=(*GOLD,255),width=2)
    d.text((W-84-tw/2,79),s,font=font(MONO,24),fill=CREAM,anchor='mm')

def badge():
    """An independent camera is always labelled, sign or no sign."""
    im=Image.new('RGBA',(W,H))
    camera_view(ImageDraw.Draw(im))
    return np.asarray(im)

@lru_cache(None)
def plate(number,name,line,place='',external=False):
    """Lower-left caption, printed like a tin sign. RGBA over the footage."""
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    size=62
    while font(SLAB,size).getlength(name)>760:size-=2
    w=int(max(font(SLAB,size).getlength(name),font(MONO,25).getlength(line)))+176
    x,y=64,H-218
    d.rounded_rectangle((x+7,y+8,x+w+7,y+152),14,fill=(0,0,0,110))
    d.rounded_rectangle((x,y,x+w,y+144),14,fill=(*INK,232),outline=(*GOLD,255),width=4)
    d.rounded_rectangle((x+9,y+9,x+w-9,y+135),8,outline=(*RUST,255),width=2)
    d.ellipse((x+24,y+28,x+112,y+116),fill=(*GOLD,255))
    d.text((x+68,y+71),number,font=font(COND,46),fill=INK,anchor='mm')
    d.text((x+136,y+52),name,font=font(SLAB,size),fill=CREAM,anchor='lm')
    d.text((x+138,y+107),line,font=font(MONO,25),fill=GOLD,anchor='lm')
    if external:camera_view(d)
    return np.asarray(im)

def overlay(frame,art,alpha,shift=0):
    """Only touch the pixels the caption covers."""
    if alpha<=0:return frame
    ys,xs=np.nonzero(art[...,3].any(1))[0],np.nonzero(art[...,3].any(0))[0]
    y=slice(ys[0],ys[-1]+1)
    x0,x1=xs[0],xs[-1]+1
    part=art[y,x0:x1]
    k=part[...,3:].astype('f4')/255*alpha
    a=max(0,x0+shift)
    part,k=part[:,a-x0-shift:],k[:,a-x0-shift:]
    dst=frame[y,a:a+part.shape[1]]
    dst[:]=dst*(1-k)+part[...,:3]*k
    return frame
