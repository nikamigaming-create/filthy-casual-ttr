"""A short, full-frame right-eye movie from tests/archery_film.py.
The title panel is printed in the side padding. Nothing obscures either
the sight or the native UI. Rerender with python -B -m archery.reel.
"""
import sys,json,subprocess,math,os,argparse,wave,tempfile
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from .spec import WEAPONS
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work/archery'
SHOTS=WORK/'shots'
OUT=ROOT/'outputs'
W,H,FPS,EW=440,1104,24,1032
FONTS=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
INK=(12,26,27)
PAPER=(247,230,188)
GOLD=(255,182,64)
RUST=(246,113,71)
JADE=(97,220,188)
SOFT=(166,185,169)
FINE=(70,98,92)
TITLE='impact.ttf'
LABEL='bahnschrift.ttf'
CODE='consolab.ttf'

@dataclass(frozen=True)
class Strip:
    file:str
    start:float
    length:float
    key:str
    heading:tuple
    subhead:str
    verb:str
    hint:tuple
    icon:int
    color:tuple=GOLD
    @property
    def frames(self):return round(self.length*FPS)

def cuts():
    return [
        Strip('embedded',2,2.5,'GOODSPRINGS',('COYOTE','RUN'),'VR ARCHERY','THE MOJAVE',('Two bows.','Three crossbows.'),-1),
        Strip('bow',0,6.5,'01   /   RECURVE',('DRY','CREEK'),'51  /  BASE DAMAGE','DRAW',('Grip an arrow at your','hip. Bring it to the','string, pull and let go.'),0),
        Strip('switchback',0,8.5,'02   /   CROSSBOW',('SWITCHBACK',),'62  /  BASE DAMAGE','LATCH',('Pull the string back','until it clicks. Seat a','bolt. Squeeze to fire.'),1,JADE),
        Strip('shelf',0,5,'GENERAL STORE',('FIELD','ARROWS'),'GOODSPRINGS','TRADE',('Chet sells arrows','and bolts. This stack','cost 66 caps.'),-2),
        Strip('fire',0,6,'FIELD TEST   /   ARROW',('ASHFALL',),'DRY CREEK RECURVE','FIRE',('Burn damage keeps','ticking after the hit.'),0,RUST),
        Strip('emp',0,4,'FIELD TEST   /   BOLT',('BLUEWIRE',),'COPPERHEAD','EMP',('Less impact damage.','An extra jolt against','robots.'),4,(107,206,250)),
        Strip('finisher',.25,4,'03   /   HEAVY',('BISON',),'92  /  BASE DAMAGE','LAST HIT',('A field bolt finishes','the damaged robot.'),2,RUST),
        Strip('far',0,3.5,'03   /   HEAVY',('BISON',),'92  /  BASE DAMAGE','22 METERS',('Practice shafts are','free at the line. Hit','the center for 10.'),2,RUST),
        Strip('copperhead',2,3.5,'04   /   SPECIAL',('COPPERHEAD',),'69  /  BASE DAMAGE','SEAT',('Look for this one at','the Vendortron or','Michael Masters.'),4),
        Strip('runner',0,4,'04   /   SPECIAL',('COPPERHEAD',),'69  /  BASE DAMAGE','RUNNER',('Lead the moving','target. Time the shot','for the turn.'),4),
        Strip('tally',.25,3.5,'RANGE RECORD',('60 / 60',),'SIX SHOTS','THE PRIZE',('Hit all four lanes','and score at least','48 to win Nightjar.'),-1,JADE),
        Strip('night',0,6.5,'05   /   PRIZE',('NIGHTJAR',),'43  /  BASE DAMAGE','QUICK DRAW',('A shorter draw.','A faster arrow.'),3,(107,206,250)),
        Strip('hero',.25,2.5,'OPTIONAL MODULE',('VR','ARCHERY'),'COYOTE RUN','YOUR TURN',('Goodsprings, Nevada.','Six shots. Four lanes.'),-1),
    ]

@lru_cache(None)
def font(name,size):
    return ImageFont.truetype(str(FONTS/name),size)
def title(d,text,y,height,width,color,x=37,name=TITLE):
    size=height
    while d.textlength(text,font=font(name,size))>width:
        size-=1
    f=font(name,size)
    box=d.textbbox((0,0),text,font=f)
    d.text((x-box[0],y-box[1]),text,font=f,fill=color)
    return box[3]-box[1]

@lru_cache(None)
def paper():
    rng=np.random.default_rng(142)
    y,x=np.indices((H,W))
    base=np.zeros((H,W,3),dtype=float)+INK
    for freq,amp in ((1,2.6),(4,1.2),(65,2.3)):
        a=rng.normal(0,amp,(H//freq+1,W//freq+1))
        base+=np.asarray(Image.fromarray(a.astype(np.float32)).resize((W,H),Image.Resampling.BILINEAR))[...,None]
    base+=np.exp(-((x-132)**2+(y-365)**2)/70000)[...,None]*np.array((8,16,14))
    base[:,0:2]=INK
    base[:,2:6]=GOLD
    base[:,6:9]=INK
    base[:,9:10]=GOLD
    base[:,10:50]*=np.linspace(.77,1,40)[None,:,None]
    return Image.fromarray(np.clip(base,0,255).astype(np.uint8))

def diagram(i,col):
    S=3
    chart=Image.new('RGBA',(S*380,S*246))
    d=ImageDraw.Draw(chart)
    def pts(p):return [(int(x*S),int(y*S)) for x,y in p]
    def line(p,c=col,w=3):d.line(pts(p),fill=c,width=round(w*S),joint='curve')
    def poly(p,c=col):d.polygon(pts(p),fill=c)
    def circle(x,y,r,c=col,w=2):
        d.ellipse((round((x-r)*S),round((y-r)*S),round((x+r)*S),round((y+r)*S)),outline=c,width=round(S*w))
    for x in range(13,380,16):
        for y in range(11,245,16):
            d.ellipse((x*S,y*S,x*S+2,y*S+2),FINE)
    def arrow(a,b,y,c=col,scale=1):
        v=scale
        poly([(b,y),(b-28*v,y-8*v),(b-23*v,y),(b-28*v,y+8*v)],c)
        line([(a,y),(b-18*v,y)],PAPER,3*v)
        for sign in (-1,1):
            poly([(a+2*v,y),(a-7*v,y+sign*9*v),(a+31*v,y+sign*9*v),(a+46*v,y)],c)
        for x in (3,10,47):
            line([(a+x*v,y-4*v),(a+(x+6)*v,y+4*v)],INK if x<14 else c,2)
        line([(b-36*v,y+2*v),(b-36*v,y-2*v)],c,7)
    if i==-1:
        for r,c,w in [(106,PAPER,1),(101,PAPER,4),(85,FINE,9),(62,JADE,11),(44,PAPER,2),(35,RUST,12),(19,col,4),(9,GOLD,13)]:circle(190,122,r,c,w)
        for k in range(48):
            t=k*math.pi/24
            def p(r):return (190+r*math.cos(t),122+r*math.sin(t))
            line([p(108),p(118 if k%4==0 else 112)],PAPER,2 if k%4==0 else 1)
        for a,b in ((14,121),(259,365)):
            line([(a,122),(b,122)],PAPER,1)
        arrow(28,191,123,col,.96)
    elif i==-2:
        for j,c in enumerate([col,RUST,(107,206,250),JADE]):arrow(28 if j%2==0 else 83,353,52+48*j,c,1.08)
    elif i>=0:
        w=WEAPONS[i]
        shift=190
        reach=169/w.spine[-1][0]
        if not w.bolt:
            for sign in (-1,1):
                edge=[(shift+sign*reach*x,106-reach*y) for x,y in w.spine]
                line(edge,PAPER,10)
                line([(x,y+1) for x,y in edge],INK,5)
                line([(x,y-2) for x,y in edge],col,2.4)
                line([(190+sign*5,121),(190+sign*21,97),edge[0]],PAPER,14)
                for j in range(3):
                    a=190+sign*(19+j*6)
                    line([(a,93),(a+sign*4,105)],INK,2)
                line([edge[-1],(190,218)],col,2.2)
                circle(*edge[-1],7,col,3)
                circle(*edge[0],6,INK,2)
            line([(175,119),(206,119)],col,13)
            for x in range(174,206,5):line([(x,114),(x+5,124)],INK,2)
            line([(190,218),(190,40)],PAPER,3)
            poly([(190,15),(181,48),(190,43),(199,48)],col)
            for side in (-1,1):poly([(190,218),(190+side*8,226),(190+side*8,197),(190,179)],col)
        else:
            poly([(176,39),(204,39),(206,158),(215,225),(169,225),(176,120)],PAPER)
            poly([(180,91),(200,91),(200,144),(180,144)],INK)
            for sign in (-1,1):
                edge=[(190+reach*sign*x,64+(w.spine[0][1]-y)*reach) for x,y in w.spine]
                line(edge,PAPER,14)
                line(edge,INK,7)
                line(edge,col,3)
                line([edge[-1],(190,162)],col,2.6)
                circle(*edge[-1],8,col,3)
                line([(190+sign*13,220),(190+sign*7,157)],INK,6)
                for k in (4,9,14):
                    x=edge[-1][0]-sign*k
                    line([(x+sign*4,edge[-1][1]-10),(x-sign*5,edge[-1][1]+6)],col,2)
                for x,y in edge[1:-1]:circle(x,y,3,INK,2)
            line([(190,46),(190,185)],INK,7)
            line([(190,29),(190,161)],col,3)
            poly([(190,13),(183,39),(190,36),(197,39)],col)
            line([(163,58),(217,58)],PAPER,5)
            for y in (48,162,216):circle(190,y,6,col,3)
    return chart.resize((380,246),Image.Resampling.LANCZOS)

def panel(s):
    card=paper().copy()
    d=ImageDraw.Draw(card)
    x,r=37,W-29
    c=s.color
    for y in (115,718,965):d.line((x,y,r,y),FINE,width=2)
    for j in range(3):
        # angular fletches
        for side in (-1,1):
            z=x+24
            y=46+j*15
            d.polygon([(z,y+12),(z+side*24,y),(z+side*24,y+10),(z,y+22)],fill=GOLD)
    title(d,'FILTHY CASUALS',52,39,286,PAPER,103,TITLE)
    title(d,s.key,147,27,r-x,c,x,CODE)
    for j,t in enumerate(s.heading):
        size=104 if len(s.heading)>1 else 122
        height=title(d,t,204+j*90+(0 if len(s.heading)>1 else 33),size,r-x,PAPER)
    title(d,s.subhead,393,30,355,c,x,LABEL)
    d.line((x,448,r,448),FINE,width=1)
    overlay=diagram(s.icon,c)
    card.paste(overlay,(33,460),overlay)
    title(d,s.verb,753,57,r-x,c)
    for j,t in enumerate(s.hint):
        title(d,t,822+39*j,33,r-x,PAPER,x,LABEL)
    title(d,'TTR 1.3   /   XR SIMULATOR',998,24,r-x,SOFT,x,CODE)
    title(d,'GAMEPLAY   /   RIGHT EYE',1032,24,r-x,SOFT,x,CODE)
    return card

def audit(s):
    source=SHOTS/(s.file+'.mp4')
    meta=json.loads(source.with_suffix('.json').read_text())
    assert meta['source']=='private simulator final composited stereo' and meta['eye']=='right'
    assert (meta['width'],meta['height'],meta['fps'])==(EW,H,FPS)
    assert meta['ffmpegExit']==0 and not meta['audioErrors']
    assert 0<=s.start and s.start*FPS+s.frames<=meta['encodedFrames']==len(meta['frames'])
    assert meta['repeatedFrames']<.11*meta['encodedFrames']
    return source

def build():
    from .theme import mix
    story=cuts()
    shots=[audit(s) for s in story]
    total=sum(s.frames for s in story)
    assert total%FPS==0 and total<=FPS*80
    assert sum(p.stat().st_size for p in WORK.rglob('*') if p.is_file())<590_000_000
    OUT.mkdir(exist_ok=True)
    ff=['ffmpeg','-v','error','-nostdin','-y']
    movie=OUT/'Filthy-Casuals-Archery.mp4'
    with tempfile.TemporaryDirectory(dir=WORK,prefix='cut-') as tmp:
        tmp=Path(tmp)
        mix(SHOTS,story,tmp/'score.wav')
        rendered=[]
        for i,(s,source) in enumerate(zip(story,shots)):
            print(s.file,s.frames,flush=True)
            png=tmp/'side.png'
            panel(s).save(png)
            target=tmp/(str(i)+'.mp4')
            rendered.append("file '"+target.name+"'")
            # hstack retains the whole game frame unscaled. The printed
            # progress line is on the paper strip, never over the game.
            fx=(f'[1:v]format=yuv420p[plate];'
                f'color=c=0xffb640:s=376x4:r={FPS}:d={s.length+1}[bar];'
                f'color=c=0x394f4b:s=376x4:r={FPS}:d={s.length+1}[track];'
                f'[track][bar]overlay=x=-376+376*t/{s.length}:y=0:shortest=1[progress];'
                f'[plate][progress]overlay=x=36:y=1080:shortest=1[printed];'
                f'[0:v]setsar=1,setpts=PTS-STARTPTS[eye];'
                f'[eye][printed]hstack=inputs=2:shortest=1,format=yuv420p')
            if i==len(story)-1:fx+=f',fade=t=out:st={s.length-.56}:d=0.53'
            subprocess.run(ff+['-threads','3','-ss',str(s.start),'-i',str(source),
                '-loop','1','-framerate',str(FPS),'-i',str(png),
                '-filter_complex_threads','3','-filter_complex',fx,
                '-c:v','libx264','-threads','5','-pix_fmt','yuv420p','-crf','16','-preset','veryfast',
                '-r',str(FPS),'-frames:v',str(s.frames),'-an',str(target)],check=True)
        (tmp/'list.txt').write_text('\n'.join(rendered)+'\n',encoding='ascii')
        product=tmp/movie.name
        subprocess.run(ff+['-f','concat','-safe','1','-i',str(tmp/'list.txt'),'-i',str(tmp/'score.wav'),
            '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','240k','-ar','48000',
            '-metadata','title=Filthy Casuals | Coyote Run VR Archery',
            '-metadata','comment=TTWVR 1.3 | Final composed right eye | XR simulator input | Original score',
            '-movflags','+faststart',str(product)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(product)]))
        v,a=probe['streams']
        assert (v['width'],v['height'],v['codec_name'],v['pix_fmt'],int(v['nb_frames']))==(EW+W,H,'h264','yuv420p',total)
        assert a['codec_name']=='aac' and a['channels']==2
        assert all(abs(float(t['duration'])-total/FPS)<.05 for t in (v,a))
        subprocess.run(ff+['-xerror','-i',str(product),'-f','null','-'],check=True)
        product.replace(movie)
        print(movie,total,'frames',movie.stat().st_size,flush=True)

if __name__=='__main__':build()
