"""Original opening titles and optical mattes. The 1032 × 1104 eye is always intact."""
from functools import lru_cache
import math
import numpy as np
from PIL import Image, ImageDraw
from race_showcase import badge, font

PW, H, EYE = 312,1104,1032
W=EYE+2*PW
BLACK='#100f10'
PARCH='#f6e8c5'
DIM='#b1aa91'
GOLD='#ffbe63'
PALE='#ffe0a6'
RUST='#f47d50'
BRASS='#bd8950'
COPPER='#846346'
BLUE='#a2dff4'
GREEN='#bfe981'
CHAR={
    'bot':('TIN','PROTECTRON','bot',BLUE,'Factory Armor',('+4 DT','−2 CHA')),
    'mutant':('BRICK','SUPER MUTANT','fist',GREEN,'FEV Muscle',('+2 STR','−2 INT')),
    'ghoul':('ASH','WASTELAND GHOUL','rad',GOLD,'Glow Getter',('+1 END','−1 PER')),
    'radio':('SIX','COURIER','atom',GOLD,'One chip',('Deliver to','Lucky 38')),
    'player':('YOU','PLAYABLE RACES','atom',GOLD,'TTWVR 1.3h2',('Fallout 3','New Vegas')),
}
SLAB='ROCKEB.TTF'
SANS='CabinCondensed-Bold.ttf'
MONO='consolab.ttf'
SCRIPT='SCRIPTBL.TTF'
COND='impact.ttf'


def put(d,xy,t,sz,fill=PARCH,face=SANS,width=None,anchor='mm',stroke=0):
    if not t:return
    if width is not None:
        while sz>9 and d.textlength(t,font(face,sz))>width:sz-=1
    d.text(xy,t,font=font(face,sz),fill=fill,anchor=anchor,stroke_width=stroke,stroke_fill=fill)


def tracked(d,x,y,t,sz,space,col=PARCH,face=MONO):
    f=font(face,sz)
    dx=[d.textlength(ch,font=f) for ch in t]
    x-=(sum(dx)+space*(len(t)-1))/2
    for width,ch in zip(dx,t):
        d.text((round(x+width/2),y),ch,font=f,fill=col,anchor='mm')
        x+=width+space


def distress(im,strength,seed):
    rng=np.random.default_rng(seed)
    a=np.asarray(im).astype('float32')
    gr=rng.normal(0,strength,(*a.shape[:2],1)).astype('float32')
    a+=gr
    a[::3]*=.955
    scratches=rng.uniform(size=a.shape[:2])
    a[scratches<.007]*=.54
    a[scratches>.998]+=33
    return Image.fromarray(np.uint8(np.clip(a,0,255)))


@lru_cache(6)
def icon(mark,color):
    im=Image.new('RGBA',(440,500))
    badge(ImageDraw.Draw(im),mark,color)
    im=im.crop((60,142,380,462))
    return im.resize((211,211),Image.Resampling.LANCZOS)


def diamond(d,x,y,r,c):
    d.polygon(((x-r,y),(x,y-r),(x+r,y),(x,y+r)),c)


def bars(d,x,y,n,active,c=GOLD):
    for j in range(n):
        k=x+32*(j-(n-1)/2)
        col=c if j+1==active else '#604936'
        if n==6 and j+1==active:diamond(d,k,y,10,c)
        else:d.ellipse((k-4,y-4,k+4,y+4),col)


def matte(role,place,kind,title,foot='',fate=0,stats=False,age=None,hp=None):
    name,race,glyph,accent,perk,bonuses=CHAR[role]
    im=Image.new('RGB',(W,H),BLACK)
    d=ImageDraw.Draw(im)
    # Slightly warm photochemical falloff around the inner keylines.
    for i in range(PW):
        t=(i/PW)**2.7
        c=tuple(round(v+dv*t) for v,dv in zip((12,13,14),(24,14,6)))
        d.line((i,0,i,H),c)
        d.line((W-i-1,0,W-i-1,H),c)
    L,R=PW//2,W-PW//2
    for x in (L,R):
        for y in (118,H-118):
            d.line((x-114,y,x-14,y),COPPER,2)
            d.line((x+14,y,x+114,y),COPPER,2)
            diamond(d,x,y,6,accent)
    for x in (PW-6,W-PW+5):
        d.line((x,0,x,H),COPPER,2)
        for y in range(19,H,32):d.line((x-1,y,x+1,y+4),BRASS,2)
    tracked(d,L,68,'COURIER',25,8,PALE)
    tracked(d,R,68,'VAULT 101' if age is not None else ('YOUR TURN' if role=='player' else 'DISPATCH'),23,6,PALE)
    im.paste(icon(glyph,accent),(L-105,294),icon(glyph,accent))
    put(d,(L,592),name,103,accent,SLAB,246)
    put(d,(L,677),race,37,PARCH,SANS,259)
    if stats:
        d.line((66,744,246,744),COPPER,2)
        put(d,(L,795),perk,39,accent,SANS,253)
        put(d,(L,854),bonuses[0],40,PARCH,MONO,246)
        put(d,(L,907),bonuses[1],40,'#ff9975',MONO,246)
    elif role!='player':
        bars(d,L,772,3,{'bot':1,'mutant':2,'ghoul':3}.get(role,0),accent)
    if age is not None:
        tracked(d,R,350,'AGE' if age else 'DAY',31,8,DIM)
        put(d,(R,491),str(age or 1).zfill(2),213,accent,COND,233)
    elif fate:
        tracked(d,R,332,'FATE',29,7,DIM)
        put(d,(R,464),str(fate).zfill(2),193,accent,COND,224)
        bars(d,R,594,6,fate,accent)
    else:
        put(d,(R,422),kind.upper(),42,accent,SLAB,241)
    if fate or age is not None:put(d,(R,679),kind.upper(),30,accent,MONO,258)
    lines=title.split('|')
    yy=772 if fate or age is not None else 569
    for j,s in enumerate(lines):
        put(d,(R,yy+66*(j-(len(lines)-1)*.5)),s,57,PARCH,SANS,259)
    if hp is not None:
        put(d,(R,904),f'{hp:.1f} HP',45,GREEN,MONO,242)
    elif foot:
        put(d,(R,917 if fate or age is not None else 764),foot,31,accent,MONO,258)
    put(d,(L,H-66),'VR SIM  /  RIGHT EYE',22,DIM,MONO,248)
    put(d,(R,H-66),place.upper(),27,PARCH,MONO,251)
    # No tint, overlays, vignettes, zooms or edge masks on the game image.
    for n,x in enumerate((0,W-PW)):
        im.paste(distress(im.crop((x,0,x+PW,H)),2.4,417+n),(x,0))
    return im


def skyline(d,base,seed,color,height):
    r=np.random.default_rng(seed)
    pts=[(0,H),(0,base)]
    for x in range(0,W+28,19):
        hot=.6+.4*math.sin(seed+x/157)
        h=abs(math.sin(x/204+seed)+.5*math.cos(x/66+seed/2))
        pts.append((x,base-int(height*(.27+h*.45)*hot+r.random()*19)))
    d.polygon(pts+[(W,H)],color)


def poles(d):
    for j,(x,y,w) in enumerate(((98,532,200),(343,712,124),(492,806,72),(586,846,45),(649,866,28))):
        for xx in (x,W-x):
            slope=-1 if xx==x else 1
            d.line((xx,y,xx+slope*int(w*.18),H),BLACK,max(3,round(.092*w)))
            for yy in (y+w*.12,y+w*.3):
                d.line((xx-w*.5,yy,xx+w*.5,yy),BLACK,max(3,round(w*.054)))
                for s in (-.35,.35):
                    d.line((xx+w*s,yy-w*.046,xx+w*s,yy),BLACK,max(2,round(w*.043)))
        for s in (-.35,.35):
            if j:
                start=px+pw*s
                end=x+w*s
                pts=[(start+(end-start)*k,py+pw*.08+(y+w*.08-py-pw*.08)*k+pw*.86*k*(1-k)) for k in np.linspace(0,1,55)]
                d.line(pts,BLACK,3)
                d.line([(W-a,b) for a,b in pts],BLACK,3)
        px,py,pw=x,y,w


def chip(d,x,y,r):
    for a,c in ((1,BLACK),(.955,PALE),(.89,BLACK),(.716,PALE),(.69,BLACK),(.624,PALE)):
        d.ellipse((x-r*a,y-r*a,x+r*a,y+r*a),c)
    for j in range(12):
        u=j*math.pi/6
        d.polygon([(x+math.cos(u+t)*f*r,y+math.sin(u+t)*f*r)
                   for t,f in ((-.12,.74),(.12,.74),(.12,.90),(-.12,.90))],PALE)
    put(d,(x,y-r*.01),'6',round(r*1.36),BLACK,COND)


def title(key):
    im=Image.new('RGB',(W,H),'#1c1d1d')
    d=ImageDraw.Draw(im)
    x=W//2
    for y in range(H):
        p=(min(y,896)/896.)**2.05
        c=tuple(round(v*(1-p)+z*p) for v,z in zip((12,20,24),(209,91,43)))
        d.line((0,y,W,y),c)
    rng=np.random.default_rng(175)
    for _ in range(640):
        xx=int(rng.uniform(0,W))
        yy=int(rng.uniform(0,680))
        d.point((xx,yy),'#b29471')
    for n in range(52):
        y=780+n*3
        w=math.sqrt(max(0,147**2-(y-927)**2))
        d.line((x-w,y,x+w,y),GOLD,2)
    skyline(d,914,72,'#783c2d',97)
    skyline(d,995,75,'#432625',184)
    skyline(d,1034,4,BLACK,126)
    d.polygon(((x-10,913),(x+10,913),(W,1168),(0,1168)),BLACK)
    d.polygon(((x-2,934),(x+2,934),(x+5,977),(x-5,977)),BRASS)
    poles(d)
    chip(d,x,172,108)
    d.line((177,172,x-158,172),BRASS,3)
    d.line((x+158,172,W-177,172),BRASS,3)
    diamond(d,169,172,11,GOLD)
    diamond(d,W-169,172,11,GOLD)
    if key=='opening':
        tracked(d,x,341,'A FILTHY CASUALS PICTURE',32,9,PALE)
        put(d,(x+6,497),'THREE COURIERS',154,BLACK,SLAB,1422)
        put(d,(x,489),'THREE COURIERS',154,PARCH,SLAB,1422)
        tracked(d,x,665,'SIX FATES',106,28,GOLD,SLAB)
        detail='STAGED TTWVR STORY  /  SIMULATOR RIGHT EYE  /  BRIGHT FLASH AT 1:06'
    elif key=='west':
        tracked(d,x,359,'THE SAME DELIVERY',42,9,PALE)
        put(d,(x,506),'THE MOJAVE',172,PARCH,SLAB,1416)
        tracked(d,x,664,'THREE OTHER ENDINGS',42,10,GOLD)
        detail='FALLOUT  NEW  VEGAS'
    else:
        tracked(d,x,344,'TALE OF TWO WASTELANDS',37,10,PALE)
        put(d,(x,493),'PLAYABLE RACES',158,PARCH,SLAB,1416)
        tracked(d,x,667,'WHO WILL YOU BE?',52,11,GOLD)
        detail='FILTHY CASUALS   /   TTWVR 1.3h2   /   SYNTHETIC VOICES'
    tracked(d,x,1051,detail,24,4,PARCH)
    return distress(im,5,439)

