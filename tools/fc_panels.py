"""Draw original phosphor display panels at build time. These PNGs are FOMOD UI only."""
import io
import math
import textwrap
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# The native Qt dialog provides a 383 x 200 logical-pixel preview.
W,H=1149,600
INK='#071911'
LIT='#acf9b2'
ACCENT='#65ea96'
DIM='#327d59'
LOW='#164732'
AMBER='#ffc66c'

@lru_cache(None)
def font(size,bold=True):
    return ImageFont.truetype('C:/Windows/Fonts/'+('consolab.ttf' if bold else 'CascadiaMono.ttf'),size)

def pictogram(d,key,cx,cy,scale,color=ACCENT):
    def p(x,y):return round(cx+scale*x),round(cy+scale*y)
    def line(*pts,w=3,c=color):
        d.line([p(x,y) for x,y in zip(pts[0::2],pts[1::2])],fill=c,width=round(w*scale),joint='curve')
    def ring(x,y,r,w=3,c=color,fill=None):
        d.ellipse([p(x-r,y-r),p(x+r,y+r)],outline=c,width=round(w*scale),fill=fill)
    def box(x,y,a,b,r=1,c=color,w=3,fill=None):
        d.rounded_rectangle([p(x,y),p(a,b)],radius=round(r*scale),outline=c,width=round(w*scale),fill=fill)
    def dot(x,y,r=3):ring(x,y,r,fill=color)
    def label(x,y,s,size):
        d.text(p(x,y),s,anchor='mm',fill=color,font=font(round(size*scale)))
    if key=='quick':
        box(-44,-22,44,22,11)
        line(-42,-10,-34,-10,-28,6,-10,6,-4,-2,4,-2,10,6,28,6,34,-10,42,-10)
        ring(-22,-6,5);ring(22,-6,5)
        line(-28,-22,-20,-30,20,-30,28,-22)
        line(-24,32,-12,32,-2,39,9,32,24,32)
    elif key=='stack':
        line(-42,-18,0,-36,42,-18,0,0,-42,-18)
        for shift in (0,17):line(-42,shift,0,18+shift,42,shift)
    elif key=='sliders':
        for y,x in ((-24,-12),(0,15),(24,-20)):
            line(-39,y,x-7,y);line(x+7,y,39,y);box(x-7,y-8,x+7,y+8,2,fill=INK)
    elif key=='lamp':
        box(-38,-9,-6,10,4);line(-6,-8,9,-21,13,-21,13,21,9,21,-6,8)
        for y in (-26,0,26):line(22,y*.45,41,y)
        line(-28,-8,-28,9,-20,9,-20,-8)
    elif key in ('wheel','reload'):
        ring(0,0,36)
        if key=='wheel':
            for a in range(0,360,45):
                x,y=math.cos(math.radians(a)),math.sin(math.radians(a))
                line(x*17,y*17,x*36,y*36,w=2)
            ring(0,0,17);dot(0,0,4)
        else:
            box(-8,-12,8,19,2);line(-8,-10,-6,-21,0,-29,6,-21,8,-10)
            line(21,-12,34,0,45,-14,w=5);line(-44,15,-34,0,-20,12,w=5)
    elif key=='aid':
        box(-39,-23,39,30,6);box(-14,-34,14,-23,2)
        line(0,-13,0,20,w=10);line(-16,3,17,3,w=10)
    elif key=='bottle':
        box(-9,-39,9,-33)
        line(-7,-33,-7,-16,-18,-3,-18,32,-13,38,13,38,18,32,18,-3,7,-16,7,-33)
        box(-18,4,18,25);line(-9,19,-1,10,0,17,9,10)
        line(26,-20,36,-30);line(27,-10,42,-10)
    elif key=='hand':
        line(-20,36,-21,25,-35,7,-36,-5,-30,-9,-15,5,-15,-28,-10,-34,-5,-30,-5,-5,-5,-36,0,-41,6,-36,6,-6,6,-29,11,-34,17,-29,17,-3,17,-21,23,-25,28,-21,28,8,21,26,21,36,-20,36)
        line(-19,25,21,25);line(-15,5,0,5,8,13)
    elif key=='holster':
        line(-33,-33,31,-33,36,-22,22,30,12,38,-15,38,-28,20,-33,-33)
        line(-30,-10,-6,2,10,1,32,-10);box(-7,-8,8,12,2,fill=INK);dot(0,2)
    elif key=='wrist':
        box(-18,-40,18,40,4);box(-39,-24,39,24,7,fill=INK);box(-29,-15,16,15,2)
        line(-22,-7,-16,0,-22,7);line(-12,6,4,6);dot(28,-9);ring(28,9,5,2)
    elif key=='pad':
        line(-21,-23,21,-23,32,-16,41,15,38,25,30,28,16,13,-16,13,-30,28,-38,25,-41,15,-32,-16,-21,-23)
        line(-25,-5,-9,-5,w=5);line(-17,-13,-17,3,w=5);dot(13,-2);dot(22,-10)
    elif key=='chat':
        line(-38,-28,38,-28,38,17,1,17,-19,32,-19,17,-38,17,-38,-28)
        for x in range(-17,18,17):dot(x,-5)
    elif key=='book':
        for s in (1,-1):
            line(0,-23,12*s,-30,39*s,-30,39*s,23,12*s,23,0,30,0,-23)
            for y in (-15,-4,7):line(10*s,y,30*s,y,w=2)
    elif key=='seat':
        line(-29,-30,-19,8,15,8,21,19,-27,19,-39,-26,-29,-30)
        line(-4,20,-4,35,-23,35,17,35)
        line(23,-36,23,1);line(11,-24,23,-36,35,-24)
    elif key=='tools':
        line(-38,29,6,-15,6,-28,14,-36,27,-36,16,-24,19,-17,27,-15,38,-27,38,-13,29,-5,16,-5,-28,38,-38,29)
        line(-32,-32,-17,-28,-3,-14,-11,-6,-25,-20,-32,-32)
        line(10,5,35,29,28,36,3,12)
    elif key in ('pool','nine'):
        ring(0,0,37,4);ring(0,0,22,2)
        label(1,0,'8' if key=='pool' else '9',42)
        for s in (-1,1):line(20*s,-13,34*s,-13);line(20*s,13,34*s,13)
    elif key=='robot':
        ring(0,-36,4);line(0,-32,0,-24)
        box(-32,-24,32,22,7);box(-25,-16,25,2,5)
        dot(-13,-6);dot(13,-6);line(-14,13,14,13,w=4)
        line(-14,23,-14,32,14,32,14,23);line(-39,-10,-39,9,w=5);line(39,-10,39,9,w=5)
    elif key=='bow':
        line(20,-39,4,-33,-10,-20,-15,0,-10,20,4,33,20,39,w=4)
        line(20,-39,33,0,20,39,w=2)
        line(-39,0,40,0);line(-26,-10,-39,0,-26,10)
    elif key=='car':
        box(-40,-8,40,20,6);line(-32,-8,-22,-26,22,-26,32,-8)
        for x in (-26,26):ring(x,6,6);box(x-7,21,x+7,29)
        line(-11,5,11,5);line(-11,12,11,12)
    elif key=='flight':
        line(-40,-31,40,-31);line(0,-31,0,-20);box(-24,-20,24,21,13)
        line(-22,1,22,1);line(0,-20,0,1);line(-12,20,-12,31,-32,31,32,31,12,31,12,20)
        for s in (-1,1):line(24*s,-6,36*s,-6,36*s,9,24*s,9)
    elif key=='hoof':
        line(-28,-31,-36,-15,-34,9,-24,27,0,38,24,27,34,9,36,-15,28,-31,12,-26,18,-9,13,12,0,20,-13,12,-18,-9,-12,-26,-28,-31)
        for x,y in ((-27,-6),(27,-6),(-23,11),(23,11),(0,29)):dot(x,y,2)
    elif key=='house':
        line(-41,-1,0,-34,41,-1);line(-30,-10,-30,31,-9,31,-9,5,9,5,9,31,30,31,30,-10)
    elif key=='map':
        line(-38,-24,-13,-33,13,-23,38,-33,38,24,12,33,-13,23,-38,33,-38,-24)
        line(-13,-33,-13,23);line(13,-23,13,33);ring(0,0,6)
    elif key=='shield':
        line(0,-38,34,-26,31,7,18,26,0,38,-18,26,-31,7,-34,-26,0,-38)
        line(-16,-2,-1,13,18,-11,w=5)
    elif key=='radio':
        box(-21,-13,21,37,5);line(-14,-13,-14,-36);box(-13,-5,13,7)
        for y in (16,23,30):line(-10,y,10,y,w=2)
        for i in range(2):line(1,-22,10+i*10,-33-i*4,24+i*10,-33-i*4,33+i*10,-22)
    elif key=='camera':
        ring(0,0,29);ring(0,0,17);ring(0,0,10,fill=color);line(-34,-3,-45,-18);line(34,-3,45,-18)
        for x in (-8,8):line(x,28,x,39)
    elif key=='pulse':
        line(-44,1,-26,1,-18,-12,-9,23,2,-33,13,34,23,-7,30,1,44,1,w=4)
    elif key=='lock':
        ring(0,-13,22,5);box(-30,-7,30,35,4,fill=INK);dot(0,8,5);line(0,9,0,23,w=5)
    else:raise ValueError(key)

def panel(item,page,index):
    img=Image.new('RGB',(W,H),INK)
    d=ImageDraw.Draw(img)
    hot=AMBER if item.icon in ('lock','pulse','chat') else LIT
    # Keep the title legible in the small native MO2 screenshot pane.
    d.rounded_rectangle((13,13,W-14,H-14),24,outline=DIM,width=3)
    d.rounded_rectangle((37,37,113,95),6,fill=ACCENT)
    d.text((74,66),'FC',anchor='mm',font=font(44),fill=INK)
    d.text((136,67),'FILTHY CASUALS',anchor='lm',font=font(43),fill=LIT)
    d.text((W-50,67),'TTWVR  1.3.1',anchor='rm',font=font(34),fill=ACCENT)
    d.line((40,116,W-41,116),fill=DIM,width=2)
    for x in range(W-341,W-46,24):
        for y in range(161,447,24):d.point((x,y),fill=ACCENT)
    for sx in (-1,1):
        for sy in (-1,1):
            x=W-196+sx*149;y=303+sy*142
            d.line((x-sx*27,y,x,y,x,y-sy*27),fill=DIM,width=4)
    pictogram(d,item.icon,W-196,303,2.6,hot)
    section=f'{index:02d}   /   {page.upper()}'
    size=30
    while size>20 and d.textlength(section,font=font(size))>735:size-=1
    d.text((46,167),section,anchor='lm',font=font(size),fill=ACCENT)
    title=item.title.replace(' [test]','').upper()
    for size in range(78,34,-2):
        words=textwrap.wrap(title,width=int(726/(size*.557)),break_long_words=False,break_on_hyphens=False)
        if len(words)<=3 and max(d.textlength(w,font=font(size)) for w in words)<=728 and size*len(words)<=226:break
    else:raise ValueError("Title too wide "+item.title)
    y=314-size*(len(words)-1)*.53
    for word in words:
        d.text((43,y),word,anchor='lm',fill=hot,font=font(size))
        y+=size*1.06
    d.line((40,486,W-41,486),fill=DIM,width=2)
    d.text((46,531),'> '+item.note,anchor='lm',font=font(32),fill=hot)
    for k in range(10):d.rectangle((W-199+k*16,517,W-189+k*16,545),fill=hot if k<6 else DIM)
    haze=img.filter(ImageFilter.GaussianBlur(7))
    from PIL import ImageChops
    img=ImageChops.add(img,ImageChops.subtract(haze,Image.new('RGB',img.size,INK)).point(lambda x:int(x*.27)))
    stripe=Image.new('L',img.size,255)
    sd=ImageDraw.Draw(stripe)
    for y in range(0,H,4):sd.line((0,y,W,y),fill=229)
    img=ImageChops.multiply(img,stripe.convert('RGB'))
    out=io.BytesIO()
    img.quantize(colors=64,dither=Image.Dither.NONE).save(out,'PNG',optimize=True)
    return out.getvalue()
