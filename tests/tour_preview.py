"""Compose a silent local preview from reviewed, full-size final right eyes only.
Use after tour_cut and tour_gallery. The side panels never cover the game.
"""
import json,subprocess,math
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from tour_gallery import image_index
from tour_cut import TAKES,OUT,safe,require,probe,sha

W,H,F=1600,900,20
X,Y=413,36
fonts=Path('C:/Windows/Fonts')
chalk='#faeed0';warm='#ffbc52';mint='#7fe2c6';rust='#ee684c';dim='#9dbaac';black='#081b1c'
@lru_cache(None)
def font(key,sz):
    return ImageFont.truetype(str(fonts/({'sign':'AGENCYB.TTF','pen':'BRUSHSCI.TTF','text':'FRADMCN.TTF',
        'big':'impact.ttf','number':'ROCKEB.TTF'}[key])),sz)

def letter(d,x,y,s,sz,key='text',col=chalk,w=327):
    while sz>9 and d.textlength(s,font=font(key,sz))>w:sz-=1
    f=font(key,sz)
    box=d.textbbox((0,0),s,font=f)
    d.text((x-(box[0]+box[2])/2,y-(box[1]+box[3])/2),s,font=f,fill=col)

def star(d,x,y,r,col):
    d.polygon([(x+math.cos(i*math.pi/4)*r*(1 if not i%2 else .22),
                y+math.sin(i*math.pi/4)*r*(1 if not i%2 else .22)) for i in range(8)],fill=col)

def backing():
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    k=np.exp(-((np.minimum(xx,W-xx)-204)/230)**2-((yy-425)/420)**2)
    grain=np.random.default_rng(9).normal(0,2.4,(H,W))+.9*(yy%3)
    img=Image.fromarray(np.clip(np.stack([base+glow*k+grain for base,glow in ((5,9),(16,34),(19,32))],2),0,255).astype('uint8'))
    d=ImageDraw.Draw(img)
    for cx in (207,1393):
        for y in (60,840):
            for j in (-1,1):
                d.line((cx-150,y+3*j,cx-26,y+3*j),fill='#8e6940',width=1)
                d.line((cx+26,y+3*j,cx+150,y+3*j),fill='#8e6940',width=1)
            star(d,cx,y,14,warm)
        for y in range(114,806,19):
            for dx in [-179,179]:
                d.ellipse((cx+dx-1,y-1,cx+dx+1,y+1),fill='#426054')
    for gap,c in [(12,'#745438'),(8,warm),(5,black),(1,'#807452')]:
        d.rectangle((X-gap,Y-gap,X+774+gap-1,Y+828+gap-1),outline=c,width=2)
    x=207
    letter(d,x,132,'FILTHY   CASUALS',32,'sign',warm)
    letter(d,x,210,'Saloon',81,'pen')
    x0,y0,r=207,349,100
    for j,c in [(8,'#693d24'),(5,warm),(2,black),(0,chalk)]:
        d.ellipse((x0-r-j,y0-r-j,x0+r+j,y0+r+j),fill=c)
    d.chord((x0-r,y0-r,x0+r,y0+r),start=210,end=330,fill=warm)
    d.chord((x0-r,y0-r,x0+r,y0+r),start=30,end=150,fill=warm)
    letter(d,x0,y0,'9',105,'number',black)
    star(d,86,325,19,mint);star(d,322,387,23,warm)
    letter(d,x,543,'TABLE',109,'big')
    letter(d,x,646,'TOUR',109,'big',mint)
    letter(d,x,745,'TTWVR   /   1.3.1',31,'sign',warm)
    letter(d,x,785,'PLAYTEST   PREVIEW',20,'text',dim)
    return img

def board(img,region,name,place,item,cost):
    im=img.copy();d=ImageDraw.Draw(im);x=1393
    letter(d,x,130,region,31,'sign',warm)
    letter(d,x,199,place,32,'text',mint)
    d.line((1246,260,1540,260),fill='#4d786a',width=2)
    a=name.split('|')
    for i,s in enumerate(a):
        letter(d,x,397+(i-(len(a)-1)/2)*94,s.upper(),90,'big',chalk,316)
    d.line((1246,534,1540,534),fill='#4d786a',width=2)
    letter(d,x,599,item,34,'text',mint,314)
    letter(d,x,662,cost,57,'sign',warm)
    letter(d,x,758,'XR SIMULATOR   /   RIGHT EYE',21,'text',dim)
    letter(d,x,790,'SEPARATE  TAKES',18,'text',dim)
    return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR)

def timeline(media):
    data=json.loads((OUT/'tour.json').read_text(encoding='utf8'))
    players={p['number']:p for v in data['roster'] for p in v['players']}
    dc='CAPITAL   WASTELAND';nv='MOJAVE'
    def stop(k,a,d,where,name,title,thing,tag):
        return (k,a,d,(where,name,title,thing,tag))
    def rival(n):
        p=players[n];q=p['prizes'][0]
        m=p['shot'];s=m['file'][:-4];first=max(0,round(m['strike']*F)-56)
        return stop(s,first,min(m['frames']-first,87),dc,p['name'].replace(' ','|'),"Moriarty’s Saloon" if n<26 else 'The Ninth Circle',q['cue'],'+ '+str(q['caps'])+' CAPS')
    yield stop('meg-door-0',9,79,dc,'Megaton','01    /    THE SALOON','Moriarty’s Saloon','COME ON IN')
    yield stop('meg-23-menu',32,82,dc,'Pick a|rival','Moriarty’s Saloon','Gob  /  Under the Bar Cue','+ 50 CAPS')
    if 'meg-23' in media:yield rival(23)
    if 'meg-23-cue0' in media:yield stop('meg-23-cue0',2,76,dc,'Under the|Bar Cue','Moriarty’s Saloon','Gob’s prize  /  equip test','16 BASE DAMAGE')
    yield rival(25)
    yield stop('nine-door-0',9,64,dc,'Museum|of History','02    /    THE MALL','Through the front doors','D.C.')
    yield stop('nine-door-1',25,40,dc,'Underworld','Museum of History','Past the mammoth','HEAD INSIDE')
    yield stop('nine-door-2',17,46,dc,'The Ninth|Circle','Underworld','Two regulars','350 CAPS EACH')
    yield rival(26)
    yield rival(27)
    yield stop('wrangler-door-0',26,49,nv,'Atomic|Wrangler','03    /    FREESIDE','Across the wasteland','NEXT STOP')
    yield stop('king-door-0',22,56,nv,'The|Kings','Freeside','School of Impersonation','THREE RIVALS')
    yield stop('gs-door-0',10,89,nv,'Goodsprings','04    /    THE PROSPECTOR','Pick your first table','RACK ’EM UP')

def make():
    media=image_index();cuts=list(timeline(media))
    total=sum(x[2] for x in cuts)
    cover=backing()
    target=safe(OUT/'Table-Tour.mp4')
    meta=safe(target.with_suffix('.json'))
    if target.exists():require(meta.is_file() and sha(target)==json.loads(meta.read_bytes())['sha'],'Unmanaged movie')
    temp=safe(OUT/'Table-Tour.render.mp4')
    require(not temp.exists(),'Render in progress')
    out=[];t=0
    args=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-video_size',f'{W}x{H}',
          '-framerate',str(F),'-i','pipe:0','-an','-c:v','libx264','-threads','4','-crf','15',
          '-pix_fmt','yuv420p','-preset','veryfast','-movflags','+faststart','-metadata',
          'title=Filthy Casuals | Table Tour | Simulator preview',temp]
    try:
        with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
            try:
                for k,a,n,panel in cuts:
                    m=media[k]
                    require(a+n<=m['frames'] and m['fps']==F and m['width']==774 and m['height']==828,'Incompatible source '+k)
                    out.append(dict(clip=k,frame=t,first=a,frames=n,sourceSha=m['sha'],panel=panel))
                    still=board(cover,*panel)
                    src=cv2.VideoCapture(str(TAKES/m['file']))
                    try:
                        for _ in range(a):require(src.grab(),'Short source')
                        for frame in range(n):
                            ok,eye=src.read();require(ok,'Lost frame')
                            canvas=still.copy()
                            canvas[Y:Y+828,X:X+774]=eye
                            for xx in (207,1393):
                                for i in range(13):
                                    color=(120,215,255) if (i+t//4)%4==0 else (35,86,120)
                                    cv2.circle(canvas,(xx-120+20*i,97),3,color,-1,cv2.LINE_AA)
                            cv2.line(canvas,(X,885),(X+int(773*(1+t)/total),885),(198,226,127),3)
                            proc.stdin.write(memoryview(canvas))
                            t+=1
                    finally:src.release()
            finally:proc.stdin.close()
            require(proc.wait()==0,'Encoder failed')
        v,=probe(temp)
        require(int(v['nb_frames'])==t==total and v['width']==W and v['height']==H and v['codec_name']=='h264','Video failed')
        temp.replace(target)
        meta.write_text(json.dumps(dict(sha=sha(target),fps=F,duration=t/F,eye='final composed right',audio=False,
            title='Table Tour / Preview',takes=out),indent=2),encoding='utf8')
        print(target,t/F,'seconds',len(cuts),'cuts')
    finally:temp.unlink(missing_ok=True)

if __name__=='__main__':make()
