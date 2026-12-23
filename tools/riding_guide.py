"""Typeset the printable riding guide. Run on Windows with reportlab and pymupdf."""
from pathlib import Path
from math import sin, cos, pi
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as metrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import pymupdf as pdf

root = Path(__file__).resolve().parents[1]
art = root / 'assets/riding-guide/courier.png'
out = root / 'outputs/FC-Riding-Guide.pdf'
out.parent.mkdir(exist_ok=True)
for name, file in dict(head='impact', slab='ROCKEB', bold='ROCKB', label='AGENCYB',
                       sans='arialbd', mono='consolab', body='arial').items():
    metrics.registerFont(TTFont(name, f'C:/Windows/Fonts/{file}.ttf'))

W,H = 1000,1510
ink, teal, red, paper, yellow, buff, sage = map(HexColor,
    ['#142F2C','#174D46','#B8331C','#FFEBBF','#FFBD46','#FFDB90','#89B5A0'])
c = Canvas(str(out), pagesize=(W*.612,H*.612), pageCompression=1, invariant=True)
c.setTitle('Saddle Up!  |  A Wasteland Riding Guide')
c.setAuthor('Filthy Casuals • TTWVR')
c.scale(.612,.612)

def rect(x,y,w,h,cl):
    c.setFillColor(cl)
    c.rect(x,H-y-h,w,h,stroke=0,fill=1)

def line(x,y,x2,y2,cl=ink,w=2):
    c.setStrokeColor(cl)
    c.setLineWidth(w)
    c.line(x,H-y,x2,H-y2)

def txt(x,y,text,face,size,color=ink,maxw=1000,align=0,track=0):
    w = metrics.stringWidth(text,face,size)+track*(len(text)-1)
    ratio = min(1,maxw/w)
    if ratio < .74:
        print('Tight copy',round(ratio,2),text)
    c.saveState()
    c.translate(x-align*ratio*w,H-y)
    c.scale(ratio,1)
    c.setFillColor(color)
    t=c.beginText(0,0)
    t.setFont(face,size)
    t.setCharSpace(track)
    t.textOut(text)
    c.drawText(t)
    c.restoreState()
    return w*ratio

def spark(x,y,r,col):
    path=c.beginPath()
    for i in range(8):
        rad=r*(.23 if i%2 else 1)
        (path.moveTo if i==0 else path.lineTo)(x+rad*cos(i*pi/4),H-y+rad*sin(i*pi/4))
    path.close()
    c.setFillColor(col)
    c.drawPath(path,fill=1,stroke=0)

def atom(x,y,s,col):
    c.saveState()
    c.translate(x,H-y)
    c.scale(s,s)
    c.setLineWidth(2)
    c.setFillColor(col)
    c.setStrokeColor(col)
    c.circle(0,0,3.5,fill=1,stroke=0)
    for _ in range(3):
        c.rotate(60)
        c.ellipse(-23,-8,23,8)
        c.circle(20,4,2.8,fill=1,stroke=0)
    c.restoreState()

def page(n):
    if n>1:
        c.scale(.612,.612)
    c.saveState()
    rect(0,0,W,H,ink)
    rect(13,13,W-26,H-26,paper)
    rect(18,18,W-36,H-36,ink)
    rect(21,21,W-42,H-42,paper)
    rect(21,21,958,56,ink)
    atom(62,48,.91,yellow)
    txt(101,58,'FILTHY CASUALS', 'label',28,paper,track=3)
    txt(951,56,f'TTWVR  1.3h4    /    FIELD GUIDE   {n:02}', 'mono',21,buff,align=1,track=1.2)

page(1)
aw,ah=ImageReader(str(art)).getSize()
bottom=77+958*ah/aw
c.drawImage(str(art),21,H-bottom,958,bottom-77)
c.saveState()
c.translate(49,H-218)
c.rotate(4.5)
c.translate(0,-H)
txt(4,33,'SADDLE','head',137,ink,480,track=1.6)
txt(0,27,'SADDLE','head',137,red,480,track=1.6)
txt(41,177,'UP!','head',157,ink,300,track=2)
txt(37,171,'UP!','head',157,red,300,track=2)
spark(307,98,22,teal)
spark(357,62,11,red)
c.restoreState()
txt(62,439,'A WASTELAND RIDING GUIDE','label',34,ink,368,track=1.9)

def banner(y,caption,background=teal):
    rect(21,y,958,69,background)
    for x in (59,941):
        spark(x,y+35,17,yellow)
    txt(500,y+49,caption,'label',40,paper,829,.5,1.4)


def finish():
    c.restoreState()
    c.showPage()


def header(number,title,kicker,deck,color,tag):
    page(number)
    # A small cover-price medallion and a two-colour offset headline.
    txt(47,128,kicker,'label',32,teal,698,track=2.5)
    line(48,143,751,143,teal,2)
    c.saveState()
    c.translate(46,H-255)
    c.rotate(2)
    c.translate(0,-H)
    txt(4,5,title,'head',102,ink,705,0,1.1)
    txt(0,0,title,'head',102,color,705,0,1.1)
    c.restoreState()
    cx,cy=878,171
    path=c.beginPath()
    for i in range(40):
        a=i*pi/20
        r=89 if i%2 else 74
        (path.lineTo if i else path.moveTo)(cx+cos(a)*r,H-cy+sin(a)*r)
    path.close()
    c.setFillColor(ink)
    c.drawPath(path,stroke=0,fill=1)
    c.setFillColor(yellow)
    c.circle(cx,H-cy,70,fill=1,stroke=0)
    c.saveState()
    c.translate(cx,H-cy)
    c.rotate(11)
    c.translate(0,-H)
    txt(0,-6,tag[0],'slab',28,ink,111,.5)
    txt(0,32,tag[1],'head',39,red,112,.5)
    c.restoreState()
    banner(277,deck,color if color!=red else ink)


def panel(sheet,cell,x,y,title,lines,tag='',short=False,color=teal):
    # Draw the four illustrations from each unmodified plate through
    # separate print apertures. Only the sheet divider sits in the gutter.
    w,h=452,299
    rect(x-4,y-4,w+8,h+8,ink)
    c.saveState()
    clip=c.beginPath()
    clip.rect(x,H-y-h,w,h)
    c.clipPath(clip,stroke=0,fill=0)
    iw,ih=465,310
    left=x-(iw-w)/2-(cell%2)*iw
    top=y-(ih-h)/2-(cell//2)*ih
    c.drawImage(str(art.with_name(sheet+'.png')),left,H-top-ih*2,iw*2,ih*2)
    c.restoreState()
    bar=48 if short else 57
    rect(x-4,y+h+2,w+8,bar,color)
    width=metrics.stringWidth(tag,'mono',24)+26 if tag else 0
    txt(x+11,y+h+bar-8,title,'head',37 if short else 41,paper,w-20-width,0,.6)
    if tag:
        rect(x+w-width+4,y+h+2,width,bar,yellow)
        txt(x+w-width/2+4,y+h+bar*.5+10,tag,'mono',24,ink,width-8,.5)
    for j,copy in enumerate(lines):
        txt(x+2,y+h+bar+31+j*(27 if short else 31),copy,'sans',22 if short else 24,ink,w-3)


def spreads(name,lines,short=False,color=teal):
    for i,(title,copy,tag) in enumerate(lines):
        panel(name,i,(42,506)[i%2],(566 if short else 370)+(418 if short else 465)*(i//2),
              title,copy,tag,short,color)


def foot(title,copy):
    rect(21,1310,958,179,ink)
    atom(93,1399,2.12,yellow)
    txt(175,1372,title,'label',47,yellow,766,0,1.3)
    for i,s in enumerate(copy):
        txt(177,1419+i*37,s,'sans',27,paper,764)


banner(bottom,'YOUR COMPANIONS STAY FRIENDLY')
spreads('pals',[
    ('FAWKES',('He fights while you steer. Holster up','and tap his head for a two-note solo.'),''),
    ('LILY BOWEN',('Grandma’s on your side. Recruit her','in Jacobstown, then grab her back.'),''),
    ('DOG / GOD',('Two voices, one ride. Climb aboard','while he’s with you in Dead Money.'),''),
    ('MARCUS',('He’ll need a mod that makes him','a teammate before you can ride.'),'MOD ONLY'),
],True)
rect(21,1401,958,88,ink)
txt(500,1439,'EMPTY HANDS   /   TOUCH THEIR BACK   /   SQUEEZE BOTH GRIPS','label',32,yellow,898,.5,1.1)
txt(500,1475,'Active teammates skip the bucking. Press B to hop off.','sans',25,paper,888,.5)
finish()
header(2,'HOLD ON TIGHT!','BAREBACK IN THE MOJAVE',
       'TOUCH THE BACK WITH EMPTY HANDS. SQUEEZE BOTH GRIPS.',red,('NO','SADDLE'))
spreads('herd',[
    ('BRAHMIN',('Two heads. One steering stick.','Pack and caravan Brahmin can','carry you, too.'),'1.5 s'),
    ('BIGHORNER',('Get both hands in the wool.','Five seconds on that back and','you get the reins.'),'5 s'),
    ('NIGHTSTALKER',('Look for the snake’s head and','the rattle. Settle in just behind','the shoulders.'),'5 s'),
    ('YAO GUAI',('Get both hands on the bear,','then hang on until the steering','kicks in.'),'6 s'),
])
foot('ONE HAND FOR THE BUCK',('Keep a grip on the body through each buck.','Squeezing thin air sends you flying.'))
finish()
header(3,'PICK YOUR RIDE','FROM STEEL HOOVES TO SICKLE CLAWS',
       'LEFT STICK TO MOVE   /   RIGHT STICK TO STEER   /   B TO HOP OFF',teal,('MIND','THE TAIL'))
spreads('apex',[
    ('GIANT RADSCORPION',('Go for the shell between those','pincers and the stinger. Hold on','for six seconds.'),'6 s'),
    ('GIDDYUP BUTTERCUP',('No bucking here. Give the left','stick a nudge to walk, more to','trot and full tilt to gallop.'),''),
    ('DEATHCLAW',('Sneak in from the rear. If it sees','you or starts fighting, you’ve','missed your chance.'),'60 s'),
    ('SUPER MUTANT BEHEMOTH',('Stay hidden. Reach up from','behind with both hands for','the biggest seat in the Capital.'),'60 s'),
],color=ink)
foot('THE LAST TWO BITE BACK',('Deathclaws and Behemoths turn hostile when you','get off. Pick your exit before you press B.'))
finish()
header(4,'ONE RIDE ONLY!','WILD SUPER MUTANTS   /   FIELD TRIAL',
       'A WILD MUTANT WILL TURN ON YOU WHEN YOU DISMOUNT.',red,('WILD','60 SEC'))
spreads('wild',[
    ('1   SNEAK IN',('Find a hostile wild Super Mutant','or Nightkin. Stay hidden behind','them, out of combat.'),''),
    ('2   HOLD ON',('Grip the back with empty hands.','Hang on through the bucks to','engage the FEV injector.'),''),
    ('3   PICK A HEADING',('You steer. Your mutant picks','targets and fires. You can draw','your own gun, too.'),''),
    ('4   HIT THE DIRT!',('Press B. The neck injector pops','free. The mutant survives, and','now you’re the target.'),''),
],color=red)
foot('NO INJECTOR FOR FRIENDS',('Your recruited companions stay on your side.','The wild ride ends the moment you get off.'))
finish()
header(5,'A POCKET PONY!','GIDDYUP BUTTERCUP   /   OWNER’S MANUAL',
       'FIND THE HEAD, BODY, LEGS AND DRIVE. BUILD HER ONCE.',teal,('FOUR','PARTS'))
spreads('pony',[
    ('1   CALL HER',('Stand outdoors. Open FILTHY,','then WORLD. Choose CALL on','the Giddyup Buttercup row.'),''),
    ('2   LOOK DOWN',('Close the Pip-Boy. There’s your','little yellow horse, right on the','ground in front of you.'),''),
    ('3   SADDLE UP',('Once she’s full size, touch her','sides and squeeze both grips.','Press B to dismount.'),''),
    ('4   PACK HER AWAY',('Activate Buttercup and choose','Collapse, or use COLLAPSE on','the same WORLD row.'),''),
])
foot('SAME PONY. NO EXTRA PARTS.',('She shrinks back to toy size and slips into your','pocket. Use CALL to bring her out again.'))
finish()
c.save()
with pdf.open(out) as doc:
    assert len(doc)==5
    doc[4].get_pixmap(matrix=pdf.Matrix(2,2)).save(out.with_name("FC-Buttercup-Guide.jpg"),jpg_quality=92)
    text='\n'.join(p.get_text() for p in doc)
    for name in ('FAWKES','LILY BOWEN','DOG / GOD','MARCUS','BRAHMIN','BIGHORNER',
                 'NIGHTSTALKER','YAO GUAI','GIANT RADSCORPION','GIDDYUP BUTTERCUP',
                 'DEATHCLAW','SUPER MUTANT BEHEMOTH','Nightkin','COLLAPSE'):
        assert name in text,name
    with pdf.open() as scroll:
        rect0=doc[0].rect
        scrollpage=scroll.new_page(width=rect0.width,height=rect0.height*len(doc))
        for i,page in enumerate(doc):
            rect=rect0+(0,i*rect0.height,0,i*rect0.height)
            scrollpage.show_pdf_page(rect,doc,i)
        scrollpage.get_pixmap(matrix=pdf.Matrix(1.5/.612,1.5/.612)).save(out.with_suffix('.png'))
        scrollpage.get_pixmap(matrix=pdf.Matrix(1.21/.612,1.21/.612)).save(out.with_suffix('.jpg'),jpg_quality=89)

