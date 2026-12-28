"""Then against now: the original talk screen and the VR take of the same lines, cut together with wipes.

python -B tests/versus.py work/versus/versus.mp4 killian gizmo
Needs work/versus/old-<who>.mp4 (tests/old_heads.py) and the take act-<who> (the scene "perform"). Both hold the same recordings,
so where a line begins in the take is found by its sound. The voice runs on through every wipe.
"""
import json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
V=ROOT/'work/versus'
SHOTS=ROOT/'work/race-showcase/shots'
W,H,FPS,RATE=1920,1080,24,22050
AMBER=(255,176,66)


def sound(path):
    r=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vn','-ac','1','-ar',str(RATE),'-f','f32le','pipe:1'],capture_output=True,check=True)
    return np.frombuffer(r.stdout,'<f4').astype(float)


def find(whole,part):
    """Where in a take a recording is heard, and how surely."""
    part=part-part.mean()
    n=1<<int(np.ceil(np.log2(len(whole)+len(part))))
    c=np.fft.irfft(np.fft.rfft(whole,n)*np.conj(np.fft.rfft(part,n)),n)[:max(1,len(whole)-len(part)//2)]
    p=np.concatenate([[0],np.cumsum(whole**2)])
    e=np.sqrt(np.maximum(p[np.minimum(np.arange(len(c))+len(part),len(whole))]-p[np.arange(len(c))],1e-6)*np.sum(part**2))
    k=c/e
    i=int(np.argmax(k))
    return i/RATE,float(k[i])


class Film:
    """Frames of a clip on request, forwards."""

    def __init__(self,path,view,start=0.):
        self.w,self.h=W,H
        self.p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-ss',f'{max(0,start):.3f}','-i',str(path),'-an','-vf',view+f',fps={FPS}','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE)
        self.last=np.zeros((H,W,3),'u1')

    def next(self):
        b=self.p.stdout.read(W*H*3)
        if len(b)==W*H*3:
            self.last=np.frombuffer(b,'u1').reshape(H,W,3)
        return self.last

    def close(self):
        self.p.stdout.close()
        self.p.kill()
        self.p.wait()


OLD=f'scale={W*3//4}:{H}:flags=neighbor,pad={W}:{H}:(ow-iw)/2:0:black'
NEW=f'scale={W}:-1:flags=lanczos,crop={W}:{H}:0:(ih-{H})*.42'


def letters(size):
    return ImageFont.truetype('C:/Windows/Fonts/impact.ttf',size)


def tag(im,text,left,alpha=1.):
    f=letters(40)
    d=ImageDraw.Draw(im,'RGBA')
    w=d.textlength(text,font=f)
    x=48 if left else W-48-w
    d.rectangle((x-18,H-104,x+w+18,H-44),fill=(0,0,0,int(170*alpha)))
    d.text((x,H-101),text,font=f,fill=(*AMBER,int(255*alpha)))


def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)


def where(kind,t):
    """Which dots already show the next picture, and the glowing edge between the two."""
    y,x=np.mgrid[0:H,0:W].astype('f4')
    t=ease(t)
    if kind=='slant':
        v=(x+(H-y)*.45)/(W+H*.45)
    elif kind=='back':
        v=1-(x+y*.45)/(W+H*.45)
    elif kind=='vault':
        r=np.hypot(x-W/2,y-H/2)
        teeth=np.cos(np.arctan2(y-H/2,x-W/2)*12+t*5)*28
        v=(r+teeth)/(np.hypot(W,H)/2+30)
    # an old set rolling its picture
    else:
        v=y/H
    edge=t*1.04-.02
    return v<edge,np.clip(1-np.abs(v-edge)*(H if kind=='roll' else W)/9,0,1)


_plans={}


def wipe(a,b,kind,t):
    m,e=where(kind,t)
    out=np.where(m[...,None],b,a).astype('f4')
    return (out+(np.array(AMBER)*1.0-out)*e[...,None]).clip(0,255).astype('u1')


def side(a,b,x):
    """Both at once, the seam where ``x`` says: the middle of each picture, where the face is."""
    x=int(np.clip(x,0,W))
    s=W//4
    out=np.empty_like(a)
    out[:,:x]=np.roll(a,-s,1)[:,:x] if x<=W//2+2 else a[:,:x]
    out[:,x:]=np.roll(b,s,1)[:,x:]
    out[:,max(0,x-3):x+3]=AMBER
    return out


KINDS=('slant','vault','back','roll')


def scene(who,number,out,track):
    """One person: each line starts then, turns into now while they speak, and the last is shown side by side."""
    lines=json.loads((V/f'old-{who}.json').read_text(encoding='utf8'))
    take=SHOTS/f'act-{who}.mp4'
    old=sound(V/f'old-{who}.mp4')
    new=sound(take)
    log=[]
    for n,l in enumerate(lines):
        a=int(l['at']*RATE)
        part=old[a:a+int(min(l['seconds'],6)*RATE)]
        l['new'],l['sure']=find(new,part)
        log.append((l['message'],round(l['new'],2),round(l['sure'],2)))
    print(who,'line, place in the take, match:',log,flush=True)
    if min(l['sure'] for l in lines)<.35:
        raise SystemExit(f'The take of {who} does not hold these lines')
    for n,l in enumerate(lines):
        length=min(l['seconds'],13.)+.35
        frames=round(length*FPS)
        both=n==len(lines)-1
        A=Film(V/f'old-{who}.mp4',OLD,l['at'])
        B=Film(take,NEW,l['new'])
        cut=max(.4,min(length*.42,2.6))
        kind=KINDS[(n+number)%len(KINDS)]
        for f in range(frames):
            t=f/FPS
            a,b=A.next(),B.next()
            k=(t-cut)/.75
            if k<=0:
                im=a
                state=0
            elif k<1:
                im=wipe(a,b,kind,k)
                state=.5
            else:
                im=b
                state=1
            if both and t>length*.62:
                k=ease((t-length*.62)/.6)
                im=side(a,b,W-(W/2)*k) if k<1 else side(a,b,W//2)
                state=2
            p=Image.fromarray(im)
            who_=who.upper()
            if state==0:
                tag(p,'1997',True)
            elif state==1:
                tag(p,'T4WVR  /  VR RIGHT EYE',False)
            elif state==2:
                tag(p,'1997',True)
                tag(p,'T4WVR  /  VR RIGHT EYE',False)
            out.write(p.tobytes())
        A.close()
        B.close()
        a=int(l['at']*RATE)
        y=np.zeros(round(frames/FPS*RATE))
        q=old[a:a+len(y)][:int(l['seconds']*RATE)]
        y[:len(q)]=q[:len(y)]
        i=int(l['new']*RATE)
        room=new[i:i+len(y)]
        mix=np.clip((np.arange(len(y))/RATE-cut)/.6,0,1)
        z=y.copy()
        z[:len(room)]=y[:len(room)]*(1-mix[:len(room)])+room*mix[:len(room)]*min(2.5,np.sqrt(np.mean(q**2)+1e-9)/np.sqrt(np.mean(room**2)+1e-9))
        track.append(z)


def card(out,track,big,small,seconds,sting=True):
    f,g=letters(150),letters(46)
    for n in range(round(seconds*FPS)):
        t=n/FPS
        im=Image.new('RGB',(W,H),(9,11,9))
        d=ImageDraw.Draw(im)
        k=ease(t/.35)
        d.text((W/2,H/2-40),big,font=f,fill=tuple(int(c*k) for c in AMBER),anchor='mm')
        d.text((W/2,H/2+80),small,font=g,fill=tuple(int(c*ease((t-.3)/.4)) for c in (150,255,130)),anchor='mm')
        a=np.asarray(im).copy()
        a[::3]=(a[::3]*.72).astype('u1')
        out.write(a.tobytes())
    y=np.zeros(round(seconds*RATE))
    s=np.arange(len(y))/RATE
    y+=.22*np.sin(2*np.pi*55*s)*np.exp(-s*2.2)+.05*np.random.default_rng(1).normal(size=len(s))*np.exp(-s*14)
    track.append(y)


def main(path,*people):
    import wave
    path=Path(path)
    quiet=path.with_suffix('.wav')
    track=[]
    p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',str(path.with_suffix('.silent.mp4'))],stdin=subprocess.PIPE)
    try:
        card(p.stdin,track,'THEN  /  NOW','THE SAME LINES, THE SAME VOICES.  1997 SIDE REBUILT FROM THE ORIGINAL GAME FILES',2.4)
        for n,who in enumerate(people):
            card(p.stdin,track,who.upper(),'JUNKTOWN',1.)
            scene(who,n,p.stdin,track)
        p.stdin.close()
        assert p.wait()==0
        y=np.concatenate(track)
        with wave.open(str(quiet),'wb') as w:
            w.setparams((1,2,RATE,0,'NONE',''))
            w.writeframes((np.tanh(y*1.1)*32000).astype('<i2').tobytes())
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(path.with_suffix('.silent.mp4')),'-i',str(quiet),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',str(path)],check=True)
        print(path,round(len(y)/RATE,1),'s')
    finally:
        if p.poll() is None:
            p.kill()
        quiet.unlink(missing_ok=True)
        path.with_suffix('.silent.mp4').unlink(missing_ok=True)


if __name__=='__main__':
    main(*sys.argv[1:])
