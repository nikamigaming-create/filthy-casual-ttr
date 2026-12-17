"""Vertical, fast-start download. Keep captions and title treatment outside the eye."""
import json
import tempfile
import subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from dialogue import ROOT,OPTIONS
from movie import work,outputs,short,full,inspect,run

target='Bender-EZ-PZ-Mobile.mp4'
headline=ROOT/'assets/controls-book/fonts/Bangers-Regular.ttf'
body=Path('C:/Windows/Fonts/segoeuib.ttf')
S=2
cream='#fff2cc'
gold='#fec058'
ice='#8ee2d7'
ink='#091c22'
tomato='#dc6443'

def paper():
    # Author the sign and subtitle field as a single piece of printed stock.
    grid=np.random.default_rng(63)
    y,x=np.mgrid[0:1280*S,0:720*S]/S
    angle=np.arctan2(y-249,x-360)
    rays=(np.sin(angle*32)>0)*.13
    shade=1.-.26*((x-360)/360)**2+grid.normal(0,.052,x.shape)
    top=np.array((25,62,68))*(shade+rays)[:,:,None]
    base=np.array((15,35,41))*shade[:,:,None]
    a=np.where((y<370)[:,:,None],top,base)
    img=Image.fromarray(np.clip(a,0,255).astype('uint8'))
    d=ImageDraw.Draw(img)
    for line in (210,980):
        for off,width,color in ((0,12,ink),(0,7,gold),(-1,3,'#e57745')):
            d.line((0,(line+off)*S,720*S,(line+off)*S),fill=color,width=width*S)
    def star(x,y,s):
        d.polygon([((x+a*s)*S,(y+b*s)*S) for a,b in
                  [(0,-1.42),(.19,-.21),(1,0),(.19,.21),(0,1.42),(-.19,.21),(-1,0),(-.19,-.21)]],fill=gold)
    for x in (49,671):
        star(x,94,19)
        star(x+(-18 if x==49 else 18),59,6)
    for dx,dy,color,border in ((3,6,tomato,5),(0,0,cream,3)):
        text(d,'Fallout: New Vegas',360+dx,91+dy,84,headline,color,559,border)
    small(d,'OPENXR VR SIMULATOR',164,ice)
    return img

def text(d,line,x,y,size,font,fill,limit,stroke=0):
    while True:
        f=ImageFont.truetype(str(font),size*S)
        b=d.textbbox((0,0),line,font=f)
        if b[2]-b[0]<=limit*S:break
        size-=1
    d.text((x*S-(b[2]+b[0])*.5,y*S-(b[3]+b[1])*.5),line,fill=fill,font=f,
           stroke_width=stroke*S,stroke_fill=ink)

def small(d,label,y,color):
    f=ImageFont.truetype(str(body),21*S)
    width=sum(f.getlength(c)+4*S for c in label)-4*S
    x=360*S-width/2
    for x1,x2 in ((x-76*S,x-17*S),(x+width+17*S,x+width+76*S)):
        d.line((x1,S*y,x2,S*y),fill=color,width=2*S)
    for c in label:
        d.text((x,S*y),c,font=f,fill=color,anchor='lm')
        x+=f.getlength(c)+4*S

def caption(bg,by,lines,accent):
    card=bg.copy()
    d=ImageDraw.Draw(card)
    color=ice if by=='COURIER' else gold
    small(d,by,1035,color)
    for i,line in enumerate(lines):
        y=1136+(i-(len(lines)-1)*.5)*(64 if accent else 58)
        text(d,line,360,y,76 if accent else 46,headline if accent else body,
             cream,623,2 if accent else 0)
    return card.resize((720,1280),Image.Resampling.LANCZOS)

def captions(meta):
    a=meta['lines']
    back,forty,strip,chair=[a[key]['audioStart'] for key in ('back','forty','strip','chair')]
    talk=meta['cuesSeconds']['talk']
    # Seconds relative to the game. Keep the questions legible on muted playback.
    return [
        (-2.60,'GOODSPRINGS',['Prospector Saloon'],True),
        (talk-1.35,'GOODSPRINGS',['Talk to Easy Pete'],False),
        (talk+.43,'EASY PETE',['Howdy. What can Easy','Pete do for you?'],False),
        (back-1.96,'COURIER',['Pete? I thought','they scrapped you.'],False),
        (back+.025,'EASY PETE',[OPTIONS[0][2]],True),
        (forty-2.14,'COURIER',['How much of you is','still Easy Pete?'],False),
        (forty+.025,'EASY PETE',[OPTIONS[1][2]],True),
        (forty+2.105,'EASY PETE',['Clang!'],True),
        (forty+2.51,'EASY PETE',['Clang!  Clang!'],True),
        (strip-2.05,'COURIER',[OPTIONS[2][1]],False),
        (strip+.02,'EASY PETE',["I’ll build my own Strip!"],False),
        (strip+1.53,'EASY PETE',['With blackjack!'],True),
        (strip+3.065,'EASY PETE',['And hookers!'],True),
        (strip+4.1,'EASY PETE',['Ha ha ha!'],True),
        (chair-2.01,'COURIER',["You haven’t even","left that chair."],False),
        (chair+.025,'EASY PETE',[OPTIONS[3][2]],True)]

def mobile():
    report=outputs/'Easy-Peasy-Robot-QA.json'
    info=json.loads(report.read_text())
    count=info['videos'][short]['frames']
    cues=captions(info)
    frames=[round((t+info['titleSeconds'])*30) for t,*_ in cues]+[count]
    if frames[0]!=0 or min(np.diff(frames))<10:raise RuntimeError('Invalid caption duration')
    with tempfile.TemporaryDirectory(dir=work,prefix='mobile-') as temp:
        folder=Path(temp)
        bg=paper()
        manifest=['ffconcat version 1.0']
        for i,(_,by,words,accent) in enumerate(cues):
            path=folder/('card%02d.png'%i)
            caption(bg,by,words,accent).save(path)
            manifest.extend([f'file {path.name}','option framerate 30',f'duration {(frames[i+1]-frames[i])/30:.8f}'])
        manifest.extend([f'file {path.name}','option framerate 30'])
        seq=folder/'captions.ffconcat'
        seq.write_text('\n'.join(manifest)+'\n',encoding='ascii')
        staged=folder/target
        # No crop. Recompose from the original files, not a rescaled window capture.
        graph=('[0:v]fps=30,format=yuv420p[rails];'
               '[1:v]trim=end_frame=78,scale=720:720:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[intro];'
               f'[2:v]trim=end_frame={count-78},scale=720:770:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[eye];'
               '[rails][intro]overlay=0:234:eof_action=pass[card];'
               '[eye]settb=1/30,setpts=N+78[scene];'
               '[card][scene]overlay=0:210:eof_action=pass,format=yuv420p[v]')
        run('-safe',0,'-f','concat','-i',seq,'-i',work/'opener.mp4','-i',outputs/full,'-i',outputs/short,
            '-filter_complex',graph,'-map','[v]','-map','3:a:0','-t',f'{count/30:.7f}',
            '-af','apad=pad_dur=0.50,loudnorm=I=-16:LRA=10:TP=-1.5:linear=false,aresample=48000',
            '-c:v','libx264','-preset','medium','-crf','19','-maxrate','2100k','-bufsize','3500k',
            '-profile:v','high','-level:v','3.1','-g','60','-c:a','aac','-ac',2,'-b:a','144k',
            '-metadata','title=Bender as EZ-PZ Robot | Goodsprings','-movflags','+faststart',staged)
        result=inspect(staged,720,1280,count)
        # The decorative rails can mask a one-frame hole at the transition.
        def sample(path,filters):
            buf=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-xerror','-i',str(path),
                '-an','-vf',filters+',scale=48:48,format=gray','-f','rawvideo','pipe:1'],timeout=50)
            return np.frombuffer(buf,np.uint8).reshape((-1,48,48)).astype(np.float32)
        mobile=sample(staged,'crop=720:770:0:210')
        reference=sample(outputs/full,'trim=end_frame='+str(count-78))
        error=np.abs(mobile[78:]-reference).mean(axis=(1,2))
        if np.min(mobile.std(axis=(1,2)))<14 or error.max()>5:
            raise RuntimeError(('Mobile picture mismatch',int(np.argmax(error)),error.max()))
        result['maxMeanEyeDifference8bit']=round(float(error.max()),3)
        data=staged.read_bytes()
        if not 0<data.index(b'moov')<data.index(b'mdat') or len(data)>10_000_000:
            raise RuntimeError('Download not optimized')
        result.update(bytes=len(data),captionCues=len(cues),fastStart=True)
        print(result)
        staged.replace(outputs/target)
        info['videos'][target]=result
        report.write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':mobile()
