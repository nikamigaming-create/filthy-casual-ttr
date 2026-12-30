"""Print the saloon's match card above and below a complete compositor eye."""
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
from dialogue import ROOT
import numpy as np
import math
s=2
w,height=720,1280
eye_h=round(w*1104/1032/2)*2
y0=248
y1=y0+eye_h
oat='#ffefcb'
red='#f0764c'
gold='#ffcb5b'
mint='#86dfce'
ink='#0d2127'
sea='#286468'
blue='#5db9c0'
ash='#b7c7b8'
fonts=ROOT/'assets/controls-book/fonts'
@lru_cache(None)
def face(which,size):
    return ImageFont.truetype(str({
        'display':fonts/'Bangers-Regular.ttf',
        'note':fonts/'Kalam-Bold.ttf',
        'wide':'C:/Windows/Fonts/ROCKB.TTF',
        'score':'C:/Windows/Fonts/FRAMDCN.TTF',
        'body':'C:/Windows/Fonts/segoeuib.ttf',
        'mono':'C:/Windows/Fonts/courbd.ttf'}[which]),size*s)
def rect(a):return tuple(round(n*s) for n in a)
def text(draw,point,value,family,size,colour=oat,anchor='mm',width=0,stroke=ink):
    draw.text(rect(point),value,fill=colour,font=face(family,size),anchor=anchor,stroke_width=round(width*s),stroke_fill=stroke)
def center(draw,x,y,value,family,size,color,spacing=3):
    font=face(family,size)
    span=sum(font.getlength(c) for c in value)/s+(len(value)-1)*spacing
    left=x-span/2
    for c in value:
        text(draw,(left,y),c,family,size,color,'lm')
        left+=font.getlength(c)/s+spacing
def line(d,a,b,fill=gold,wt=1):d.line(rect([*a,*b]),fill,width=max(1,round(wt*s)))
def disk(d,x,y,r,col):d.ellipse(rect([x-r,y-r,x+r,y+r]),col)
def star(d,x,y,r,col):
    d.polygon([rect((x+math.sin(a*.6283)*r*(.44 if a%2 else 1),y-math.cos(a*.6283)*r*(.44 if a%2 else 1))) for a in range(10)],col)
def ball(d,x,y,r=24):
    disk(d,x+1,y+4,r+4,ink)
    disk(d,x,y,r+2,oat)
    disk(d,x,y,r,gold)
    for flip in (-1,1):
        a=225 if flip<0 else 45
        d.chord(rect((x-r,y-r,x+r,y+r)),a,a+90,fill='#fff6dc')
    disk(d,x,y,.485*r,oat)
    text(d,(x,y-.4),'9','wide',max(11,round(.77*r)),ink)
    disk(d,x-.49*r,y-.48*r,r*.1,'white')

@lru_cache(None)
def stock(top,opener=False,porch=False):
    h=y0 if top else height-y1
    random=np.random.default_rng(1959+int(top))
    y,x=np.mgrid[:h*s,:w*s]/s
    noise=random.normal(0,4.,x.shape)+np.sin(x*1.15)*.7+np.sin(y*.72)*.7
    glow=np.maximum(0,1-np.hypot((x-w/2)/(w*.7),(y-h/2)/h)**2)
    if top:
        ray=np.sin(32*np.arctan2(y-124,x-360))>0
        raw=np.stack([15+13*glow,42+41*glow,46+37*glow],axis=-1)+ray[:,:,None]*5
    else:
        raw=np.stack([13+6*glow,30+17*glow,36+15*glow],axis=-1)
    im=Image.fromarray(np.uint8(np.clip(raw+noise[:,:,None],0,255)))
    d=ImageDraw.Draw(im)
    if top:
        for y in (7,239):
            line(d,(0,y),(720,y),gold,3)
        for x in (39,681):
            star(d,x,41,9,gold)
        line(d,(59,41),(173,41),mint)
        line(d,(547,41),(661,41),mint)
        center(d,360,41,'PROSPECTOR SALOON','score',24,oat,4)
        if porch:
            text(d,(362,121),'EASY PEASY','display',96,ink,width=6)
            text(d,(360,114),'EASY PEASY','display',96,gold,width=3)
            for x in (109,611):star(d,x,131,13,red)
            line(d,(120,171),(600,171),sea,2)
            center(d,360,201,'A VISIT WITH PETE','score',24,mint,5)
            return im
        if opener:
            ball(d,115,133,51)
            text(d,(414,126),'NINE-BALL','display',95,ink,width=7)
            text(d,(412,119),'NINE-BALL','display',95,gold,width=3)
            center(d,414,195,'SPECTATOR MATCH','score',24,mint,5)
            return im
        text(d,(168,119),'EZ-PZ','display',97,ink,width=6)
        text(d,(166,112),'EZ-PZ','display',97,gold,width=3)
        text(d,(542,119),'SUNNY','display',96,ink,width=6)
        text(d,(540,112),'SUNNY','display',96,mint,width=3)
        disk(d,360,116,37,ink)
        disk(d,360,113,35,oat)
        disk(d,360,113,32,red)
        text(d,(357,113),'VS','display',40,ink)
        line(d,(100,170),(620,170),sea,2)
        ball(d,63,199,19)
        center(d,156,201,'NINE-BALL','score',22,oat,2)
        line(d,(249,187),(249,214),sea,2)
        line(d,(471,187),(471,214),sea,2)
    else:
        line(d,(0,6),(720,6),gold,3)
        line(d,(34,h-51),(686,h-51),sea,1)
        center(d,360,h-26,'GOODSPRINGS    /    FALLOUT NEW VEGAS','score',18,ash,3)
    return im

@lru_cache(None)
def porch_banner():
    return stock(True,False,True).resize((w,y0),Image.Resampling.LANCZOS).tobytes()

def title_padding(porch=False):
    half=(eye_h-w)//2
    top=stock(True,True,porch).resize((w,y0+half),Image.Resampling.LANCZOS).tobytes()
    lower=caption("ON THE PORCH","GOODSPRINGS",3) if porch else caption("HOUSE RULES","SINK THE NINE TO WIN",3)
    image=Image.frombytes('RGB',(w,height-y1),lower)
    return top,image.resize((w,height-y1+half),Image.Resampling.LANCZOS).tobytes()

@lru_cache(220)
def banner(num,actor):
    im=stock(True).copy()
    d=ImageDraw.Draw(im)
    center(d,360,201,f'SHOT  {num:02d}' if num else 'THE RACK','score',26,oat,3)
    color=gold if actor==0 else mint
    for x in (501,677):star(d,x,200,7,color)
    center(d,589,201,'EZ-PZ' if actor==0 else 'SUNNY','score',24,color,3)
    return im.resize((w,y0),Image.Resampling.LANCZOS).tobytes()

@lru_cache(200)
def caption(title,words,tone):
    im=stock(False).copy()
    d=ImageDraw.Draw(im)
    col=[gold,red,mint,oat][tone]
    if title:
        f=face('score',24)
        length=sum(f.getlength(c) for c in title)/s+3*(len(title)-1)
        center(d,360,49,title,'score',24,col,3)
        for x in (360-length/2-21,360+length/2+21):star(d,x,49,6,col)
    lines=words.split('|')
    for j,v in enumerate(lines):
        sz=43 if len(lines)<2 else 38
        family='body' if tone!=3 else 'display'
        if tone==3:sz=62
        while face(family,sz).getlength(v)>662*s and sz>27:sz-=1
        y=125+(j-(len(lines)-1)/2)*52
        text(d,(361,y+2),v,family,sz,ink)
        text(d,(360,y),v,family,sz,oat if tone!=3 else gold)
    return im.resize((w,height-y1),Image.Resampling.LANCZOS).tobytes()
