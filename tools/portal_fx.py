"""Editorial compositing for the Blender book portal and end badge."""
import cv2 as cv
import json,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
base=Path(__file__).resolve().parents[1]
work=base/'work/portal'
coords=json.loads((work/'camera.json').read_text())
H,W=1080,1920
def ease(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
def stamp(f,txt,x,y,sz):
    im=Image.fromarray(f[:,:,::-1])
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/ROCKB.TTF',sz)
    draw.text((x+3,y+4),txt,anchor='mm',font=font,fill='#132421')
    draw.text((x,y),txt,anchor='mm',font=font,fill='#ffe29b')
    return np.asarray(im)[:,:,::-1].copy()
def badge(j):
    g=cv.imread(str(work/f'logo{min(j,89):03}.png'),cv.IMREAD_UNCHANGED)
    return g
def logo(f,j,scale=1,cx=960,cy=520):
    g=badge(j)
    w=int(1480*scale);h=round(w*9/16)
    g=cv.resize(g,(w,h),interpolation=cv.INTER_AREA)
    bg=f[cy-h//2:cy-h//2+h,cx-w//2:cx-w//2+w]
    a=g[:,:,3:4].astype('float32')/255
    bg[:]=g[:,:,:3]*a+bg*(1-a)
    return f
bezel=cv.imread(str(work/'receiver.png'))
def particles(f,i):
    # Windblown sand in the foreground. Embers above the gutter accelerate toward the lens.
    rng=np.random.default_rng(249)
    layer=np.zeros_like(f)
    for k in range(270):
        x,y,z,phase=rng.random(4)
        x=(x*2110+i*(1.25+z*2.4))%2110-90
        y=y*1170-70-i*.36+np.sin(i*.07+phase*31)*13
        cv.circle(layer,(round(x),round(y)),max(1,int(3*z*z)),(28,85,146),-1,cv.LINE_AA)
    if i>71:
        pts=np.array(coords[str(i)])
        center=pts.mean(axis=0)
        for k in range(340):
            a,age,r=rng.random(3)
            age=(age+(i-72)/45)%1
            theta=6.28*a+age*2.45
            p=center+np.array([np.sin(theta),np.cos(theta)])*(90+500*r+age**3*660)*ease((i-71)/18)
            cv.line(layer,tuple(p.astype(int)),tuple((p+np.array([np.cos(theta),-np.sin(theta)])*age*13).astype(int)),(140,255,156),1+int(age*2),cv.LINE_AA)
    f=cv.addWeighted(f,1,cv.GaussianBlur(layer,(7,7),1.6),.75,0)
    return cv.addWeighted(f,1,layer,.38,0)
def credits():
    back=cv.convertScaleAbs(cv.GaussianBlur(bezel,(31,31),7),alpha=.54)
    back[:,510:1410]=cv.convertScaleAbs(back[:,510:1410],alpha=.55)
    return stamp(back,'A MOD BY   astr0n1c',960,944,56)
