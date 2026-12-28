"""Cut the Dead Ringers film: bouts from the cage and from the ringside, the voice over them, and a beat made here.

    python -B tools/pit_cut.py

Takes come from work/race-showcase/shots/<take>.mp4 (tests/picture_scenes.py, pit eye | bout | ring | pop) and the voice from
work/voice/pit/<line>.wav. A missing one is named, never papered over.
"""
import json,subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import soundfile as sf
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SHOTS=ROOT/'work/race-showcase/shots'
VOICE=ROOT/'work/voice/pit'
WORK=ROOT/'work/pit-cut'
OUT=ROOT/'outputs/Dead-Ringers.mp4'
W,H,FPS,RATE=1920,1080,30,48000
BLUE,RED,GREEN,BONE=(34,112,240),(232,30,20),(70,255,60),(232,222,196)


@dataclass
class Shot:
    """``take`` from second ``start`` for ``length`` seconds. ``says``: (line, seconds into the shot)."""
    take:str
    length:float
    start:float=0.
    blue:str=''
    red:str=''
    note:str=''
    says:tuple=()


PILOT="THE PILOT'S OWN VIEW"
RINGSIDE='RINGSIDE CAMERA'
FILM=[
    Shot('black',3.9,says=(('open-0-211',.5),)),
    Shot('title',2.6),
    Shot('pit-eye',9.8,0,note=PILOT,says=(('open-1-212',.3),('cage-0-211',3.9))),
    Shot('pit-bout',10.2,1.0,'SUPER MUTANT','NIGHTKIN',PILOT,(('cage-1-211',.2),)),
    Shot('pit-ring-39-2',7.0,.6,'NIGHTSTALKER','BRAHMIN',RINGSIDE,(('fight-0-211',.4),)),
    Shot('pit-ring-2-3',7.0,.6,'BRAHMIN','RADSCORPION',RINGSIDE,(('brahmin-0-211',.4),)),
    Shot('pit-ring-16-17',5.8,.8,'YAO GUAI','EYEBOT',RINGSIDE,(('eyebot-0-211',.5),)),
    Shot('pit-ring-14-15',5.8,.8,'DOG','CAZADOR',RINGSIDE,(('cazador-0-211',.5),)),
    Shot('pit-ring-36-37',5.4,.8,'BEHEMOTH','LIBERTY PRIME',RINGSIDE,(('prime-0-211',.5),)),
    Shot('pit-ring-38-4',5.4,.8,'TUMBLEWEED','DEATHCLAW',RINGSIDE,(('tumble-0-211',.5),)),
    Shot('pit-pop-0-2',6.4,.2,'SUPER MUTANT','BRAHMIN',RINGSIDE,(('pop-0-211',.1),('pop-1-211',4.5))),
    Shot('pit-ring-24-20',1.8,3,'GIANT MANTIS','GIANT ANT',RINGSIDE,(('close-0-211',.2),)),
    Shot('pit-ring-7-13',1.8,3,'SECURITRON','SENTRY BOT',RINGSIDE),
    Shot('pit-ring-22-23',1.8,3,'COYOTE','ROBOBRAIN',RINGSIDE),
    Shot('pit-pop-5-1',1.6,3.1,'PROTECTRON','NIGHTKIN',RINGSIDE),
    Shot('pit-bout',4.6,14.8,'SUPER MUTANT','NIGHTKIN',PILOT),
    Shot('black',4.4,says=(('close-1-211',.6),)),
    Shot('card',3.2)]


def ff(*a):
    r=subprocess.run(['ffmpeg','-v','error','-y',*map(str,a)],capture_output=True,text=True)
    if r.returncode:raise RuntimeError(r.stderr[-1500:])


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/impact.ttf',size)


def sideways(text,colour,turn):
    """A name to stand in the black beside the picture."""
    size=118
    while font(size).getlength(text)>H-150:size-=4
    box=Image.new('RGBA',(H,240))
    ImageDraw.Draw(box).text((H/2,120),text,font=font(size),fill=colour,anchor='mm')
    return box.rotate(turn,expand=True)


def frame(shot):
    """What lies round the picture: the corners in their colours, and whose view it is."""
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    for text,colour,x,turn in ((shot.blue,BLUE,0,90),(shot.red,RED,W-240,270)):
        if text:
            im.alpha_composite(sideways(text,colour,turn),(x,0))
            edge=234 if not x else W-240
            d.rectangle((edge,0,edge+6,H),fill=colour)
    if shot.note:
        d.text((W/2,H-26),shot.note,font=font(26),fill=(*BONE,215),anchor='ms',stroke_width=2,stroke_fill=(0,0,0,215))
    path=WORK/f'frame-{shot.take}.png'
    im.save(path)
    return path


def card(name,lines):
    im=Image.new('RGB',(W,H),(6,6,6))
    d=ImageDraw.Draw(im)
    y=H/2-sum(s for _,s,_ in lines)*.62+lines[0][1]*.62
    for text,size,colour in lines:
        if text=='DEAD RINGERS':
            wide=font(size).getlength(text)
            x=(W-wide)/2
            for word,c in (('DEAD ',BLUE),('RINGERS',RED)):
                d.text((x,y),word,font=font(size),fill=c,anchor='lm')
                x+=font(size).getlength(word)
        else:d.text((W/2,y),text,font=font(size),fill=colour,anchor='mm')
        y+=size*1.24
    path=WORK/f'{name}.png'
    im.save(path)
    return path


def picture(n,shot):
    out=WORK/f'{n:02}.mp4'
    frames=round(shot.length*FPS)
    code=('-frames:v',frames,'-r',FPS,'-c:v','h264_nvenc','-preset','p5','-cq','17','-pix_fmt','yuv420p','-an')
    if shot.take in ('black','title','card'):
        still={'black':('-f','lavfi','-i',f'color=black:s={W}x{H}:r={FPS}'),
               'title':('-loop',1,'-framerate',FPS,'-i',WORK/'title.png'),
               'card':('-loop',1,'-framerate',FPS,'-i',WORK/'card.png')}[shot.take]
        ff(*still,'-vf','fade=t=in:d=0.05,format=yuv420p' if shot.take!='black' else 'format=yuv420p',*code,out)
    else:
        # The simulator's eye is 4:3. It is padded for a wide screen, never cropped or stretched.
        ff('-ss',shot.start,'-i',SHOTS/f'{shot.take}.mp4','-i',frame(shot),'-filter_complex',
           f'[0:v]fps={FPS},scale=1440:1080,pad={W}:{H}:240:0:black,setsar=1[p];[p][1:v]overlay,format=yuv420p[v]','-map','[v]',*code,out)
    return out


def read(path,start=0.,length=None):
    """Sound out of a film or a recording, as two channels."""
    cut=('-t',length) if length else ()
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(start),*map(str,cut),'-i',str(path),'-f','f32le','-ac','2','-ar',str(RATE),'-'],capture_output=True).stdout
    return np.frombuffer(raw,'<f4').reshape(-1,2).copy()


def beat(seconds,bpm=100):
    """Kick, clank, and a bass that has been left out in the rain. Nobody else's music."""
    n=int(seconds*RATE)
    out=np.zeros(n)
    rng=np.random.default_rng(4)
    step=60/bpm/4
    t=np.arange(int(.5*RATE))/RATE
    kick=np.sin(math_phase(48+130*np.exp(-t*34)))*np.exp(-t*8)
    noise=rng.normal(size=len(t))
    snare=(noise-np.roll(noise,1))*np.exp(-t*20)*.35+np.sin(2*np.pi*185*t)*np.exp(-t*24)*.6
    hat=(noise-2*np.roll(noise,1)+np.roll(noise,2))*np.exp(-t*85)*.10
    clank=sum(np.sin(2*np.pi*f*t)*np.exp(-t*d) for f,d in ((523,14),(811,17),(1347,22),(2210,30)))*.13
    notes=[0,None,0,0,None,0,3,None,0,None,0,0,None,-2,-4,-2]
    def put(sound,at,gain=1.):
        i=int(at*RATE)
        if i<n:out[i:i+len(sound)]+=sound[:n-i]*gain
    for k in range(int(seconds/step)+1):
        q=k%16
        bar=k//16
        at=k*step
        if q in (0,6,10):put(kick,at,.95)
        if q in (4,12):put(snare,at,.62)
        if q%2==0:put(hat,at,1. if q%4 else .6)
        if q==14 and bar%2 or q==7 and bar%4==3:put(clank,at)
        if notes[q] is not None:
            f=41.2*2**(notes[q]/12)
            u=t[:int(step*1.5*RATE)]
            saw=sum(np.sin(2*np.pi*f*h*u)/h for h in range(1,13))
            put(np.tanh(saw*2.6)*np.minimum(1,(u[-1]-u)*40)*np.minimum(1,u*400),at,.23)
    return np.tanh(out*.9)


def math_phase(freq):
    return 2*np.pi*np.cumsum(freq)/RATE


def soundtrack():
    total=sum(s.length for s in FILM)
    n=int(total*RATE)
    game=np.zeros((n,2))
    said=np.zeros(n)
    at=0.
    begins={}
    for k,s in enumerate(FILM):
        begins.setdefault(s.take,at)
        i=int(at*RATE)
        if s.take.startswith('pit'):
            a=read(SHOTS/f'{s.take}.mp4',s.start,s.length)[:n-i]
            edge=np.minimum(1,np.minimum(np.arange(len(a)),np.arange(len(a))[::-1])/(.03*RATE))[:,None]
            game[i:i+len(a)]+=a*edge
        for line,when in s.says:
            v=read(VOICE/f'{line}.wav')[:,0]
            v=v/np.sqrt(np.mean(v[np.abs(v)>.01]**2))*.13
            j=int((at+when)*RATE)
            said[j:j+len(v)]+=v[:n-j]
            if when+len(v)/RATE>s.length+.05 and k+1<len(FILM) and FILM[k+1].says:print(f'{line} runs {when+len(v)/RATE-s.length:.1f}s into the next shot')
        at+=s.length
    # The beat starts with the title, stops dead for the last line, and hits once more for the card.
    start=begins['title']
    last=total-FILM[-1].length-FILM[-2].length
    music=np.zeros(n)
    b=beat(last-start)
    music[int(start*RATE):int(start*RATE)+len(b)]=b
    end=beat(FILM[-1].length)
    i=int((total-FILM[-1].length)*RATE)
    music[i:i+len(end)]=end[:n-i]*np.linspace(1,0,len(end))[:n-i]
    # Everything makes room while somebody talks.
    win=int(.12*RATE)
    talk=np.convolve(np.abs(said),np.ones(win)/win,'same')
    room=1-.68*np.clip(talk/.03,0,1)
    room=np.convolve(room,np.ones(win)/win,'same')
    mix=game*(.75*room)[:,None]+(music*.21*room)[:,None]+said[:,None]*1.25
    path=WORK/'sound.wav'
    sf.write(path,np.clip(mix,-1,1),RATE,subtype='PCM_16')
    return path,total


def main():
    missing=[s.take for s in FILM if s.take.startswith('pit') and not (SHOTS/f'{s.take}.mp4').is_file()]
    missing+=[l for s in FILM for l,_ in s.says if not (VOICE/f'{l}.wav').is_file()]
    if missing:raise SystemExit('Not here yet: '+', '.join(missing))
    WORK.mkdir(exist_ok=True)
    card('title',[('DEAD RINGERS',300,BONE),('TWO RIGS ENTER. NOBODY LEAVES.',62,BONE)])
    card('card',[('DEAD RINGERS',220,BONE),('TTWVR  -  FILTHY CASUALS',58,BONE),('STILL IN THE WORKSHOP',44,GREEN)])
    with ThreadPoolExecutor(4) as pool:
        clips=list(pool.map(lambda x:picture(*x),enumerate(FILM)))
        sound,total=soundtrack()
    (WORK/'clips.txt').write_text(''.join(f"file '{c.name}'\n" for c in clips))
    ff('-f','concat','-i',WORK/'clips.txt','-i',sound,'-af','loudnorm=I=-15:TP=-1.5:LRA=11','-c:v','copy','-c:a','aac','-b:a','192k','-ar',RATE,'-movflags','+faststart','-t',f'{total:.3f}',OUT)
    at=0.
    for s in FILM:
        print(f'{int(at//60)}:{at%60:04.1f}  {s.take}')
        at+=s.length
    print(OUT,f'{total:.1f}s',OUT.stat().st_size>>20,'MB')


if __name__=='__main__':
    main()
