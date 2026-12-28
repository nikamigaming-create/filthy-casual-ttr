"""Cut the Filthy Casuals picture: takes, posters, wipes, plates, music, game sound.

  python -B tools/wasteland_reel.py draft   half size, skips takes not shot yet
  python -B tools/wasteland_reel.py final   full size, every take is required
  python -B tools/wasteland_reel.py list    what is still missing
  python -B tools/wasteland_reel.py sample  the three sample moments, half size
  python -B tools/wasteland_reel.py bonus   the hidden flashlight reel, full size

Takes are 4:3 open matte (tests/picture_scenes.py). `y` picks the 16:9 frame:
0 is the top of the picture, 1 the bottom. Lengths are in beats of the music.
"""
import os
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import wasteland_wipes as art

# FC_REEL_SHOTS reads a frozen copy while more takes are being filmed.
SHOTS=Path(os.environ.get('FC_REEL_SHOTS') or ROOT/'work/race-showcase/shots')
MUSIC=ROOT/'work/showcase-music/Blues-Jam-in-F.wav'
FPS,HZ,W,H=24,48000,1920,1080
BEAT=60/129.2
QUIET=subprocess.CREATE_NO_WINDOW


def card(main,sub='',top='',foot='',sky='dusk',beats=8,wipe='burst'):
    return dict(kind='card',art=(main,sub,top,foot,sky),beats=beats,wipe=wipe)


def take(name,beats,start=0,y=.5,wipe=None,plate=None,external=False,gain=0,lift=0):
    return dict(kind='take',name=name,beats=beats,start=start,y=y,wipe=wipe,plate=plate,external=external,gain=gain,lift=lift)


# plate = (name, line). Numbers are assigned in running order.
REEL=[
    card('FILTHY CASUALS','A WASTELAND PICTURE','A MOD BY astr0n1c','FOR TTWVR','dusk',6,None),
    # Cold open: the best second of everything.
    take('gun-draw',4,.6,.42,'burst',external=True),
    take('road-hunted',4,.6,.45,external=True),
    take('claw-low',4,.3,.4,external=True),
    take('robot-walk',4,.3,.45,external=True),
    take('vertibird-low',4,.3,.45,external=True),
    card('BE SOMEBODY','REEL ONE','','','teal',4,'vault'),
    take('fingers',6,.9,.6,'clock',('TEN GOOD FINGERS','Every one follows your hand')),
    take('draw-human',4,.3,.45,'slash',('PICK A BODY','Human. Ghoul. Super mutant. Robot.'),True),
    take('draw-ghoul',4,.3,.45,external=True),
    take('draw-mutant',4,.3,.45,external=True),
    take('draw-robot',4,.3,.45,external=True),
    take('mutant-small',4,.2,.45,'storm',external=True),
    take('mutant-big',5,.05,.45,'flash',('THE BULK','As big as the real thing'),True),
    take('brute-eye',5,.2,.5),
    take('brute-side',4,.2,.45,external=True),
    take('robot-eye',7,.2,.5,'flash',('BUILT TO FIGHT','Play the whole game as a robot')),
    take('robot-walk',4,.75,.45,external=True),
    take('patch-up',9,.8,.5,'slash',('RUNS ON BATTERIES','Press a fusion cell into your own arm')),
    card('GEAR UP','REEL TWO','','','rust',4,'chip'),
    take('wheels',8,.3,.5,'clock',('QUICK DRAW','Weapons and aid, two taps away')),
    take('gun-eye',8,.1,.5),
    take('gun-side',4,.1,.45,external=True),
    take('heavy-eye',6,.3,.5,'storm',('THROW THE MISSILE','No launcher needed')),
    take('heavy-wide',5,.3,.45,external=True),
    take('bow',9,3.2,.5,'slash',('DRAW IT YOURSELF','Bows you nock, draw and loose')),
    take('crossbow',8,1.2,.5),
    take('book-eye',6,.3,.55,'flash',('READ THE MANUAL','Every control, in a book you can hold')),
    take('lamp-eye',7,.3,.5,'tube',('WRIST LAMP','Light goes where your arm goes'),lift=0.15),
    take('lamp-crane',5,.35,.45,external=True,lift=0.15),
    card('BLOW OFF STEAM','REEL THREE','','','night',4,'chip'),
    take('sunny-break',9,1.4,.55,'chip',('RACK THEM UP','Pool against the people of Goodsprings')),
    take('pool-eye',3,.1,.55),
    take('pool-low',7,.4,.5,external=True,lift=0.3),
    take('cheers',8,1,.5,'slash',('BOTTOMS UP','Lift the bottle. Drink it.')),
    take('easy-pete',7,.3,.5,'tube',('EASY PETE','An old friend with new parts'),lift=0.45),
    card('SADDLE UP','REEL FOUR','','','dusk',4,'storm'),
    take('ride-bighorner',5,.3,.45,'storm',('IF IT WALKS, RIDE IT','Grab on with both hands'),True),
    take('ride-scorpion',5,.5,.45,external=True),
    take('ride-scorpion-eye',4,.6,.75),
    take('ride-nightstalker',3,.0,.45,external=True),
    take('pony-call',10,.4,.45,'tube',('GIDDYUP BUTTERCUP','She unfolds when you call')),
    take('pony-eye',5,.2,.5),
    take('pony-wide',5,.3,.45,external=True),
    take('fawkes-climb',6,.1,.5,'slash',('A FRIEND IN HIGH PLACES','Climb up on Fawkes')),
    take('fawkes-walk',4,.1,.45,external=True),
    take('bongo-eye',6,.35,.7,lift=0.2),
    take('claw-grab',6,.3,.45,'burst',('EVEN THIS ONE','Sneak up. Hold tight.')),
    take('claw-low',5,.3,.4,external=True),
    take('claw-eye',5,.4,.9),
    take('claw-wide',4,.05,.45,external=True),
    card('HIT THE ROAD','REEL FIVE','','','noon',4,'road'),
    take('road-eye',6,.4,1,'road',('HANDS ON THE WHEEL','A real rim, turned by hand')),
    take('road-hunted',6,.4,.45,external=True),
    take('road-wide',5,.2,.5,external=True),
    take('crew-eye',7,.5,.55,'slash',('BRING THE CREW','Sunny up front, Rex in the back')),
    take('crew-wide',4,.1,.5,external=True),
    card('BUILD IT UP','REEL SIX','','','rust',4,'chip'),
    take('fort-air',8,.3,.5,'burst',('YOUR OWN OUTPOST','Walls, towers and guards'),True),
    take('fort-gate',6,.4,.5),
    take('build-eye',10,.6,.5,'slash',('POINT AND BUILD','Aim it, turn it, set it down')),
    take('build-wide',5,.3,.5,external=True),
    take('troops-march',7,.4,.45,'storm',('CALL THE TROOPS','They follow your orders'),True),
    take('eyebot-eye',7,.5,.5,'tube',('SEND THE EYEBOT','Fly it from your wrist')),
    take('eyebot-wide',5,.3,.45,external=True),
    take('lift-off',6,5.4,.6,'clock',('FLY THE VERTIBIRD','Both hands on the controls')),
    take('vertibird-low',5,.3,.45,external=True),
    take('vertibird',7,.3,.45,external=True),
    take('waste-2-air',7,.3,.5,'storm',('THE LONG HAUL','New country to get lost in'),True,lift=0.12),
    take('waste-2-eye',5,.3,.5,lift=0.12),
    card('FILTHY CASUALS','STAY FILTHY','A MOD BY astr0n1c','CAPTURED IN THE VR SIMULATOR','night',12,'vault'),
]


# Three moments in the cutting style of the whole picture: one title, then
# only action. Most shots last one to three seconds and cut on the beat.
SAMPLE=[
    card('FILTHY CASUALS','A WASTELAND PICTURE','','','dusk',5,None),
    take('gun-draw',5,.5,.42,'burst',external=True),
    take('gun-eye',8,.1,.5),
    take('gun-side',4,.1,.45,external=True),
    take('claw-grab',6,.3,.45,'slash'),
    take('claw-low',5,.3,.4,external=True),
    take('claw-eye',5,.4,.9),
    take('claw-wide',4,.05,.45,external=True),
    take('road-eye',6,.4,1,'road'),
    take('road-hunted',6,.4,.45,external=True),
    take('road-wide',5,.2,.5,external=True),
    card('FILTHY CASUALS','STAY FILTHY','','CAPTURED IN THE VR SIMULATOR','night',7,'vault'),
]
# The hidden reel, after the picture.
BONUS=[
    card('ONE MORE THING','KEEP THE LIGHTS OFF','','','night',5,None),
    take('bonus-eye',9,.1,.5,'tube',('BRIGHT IDEA','Wear the lamp on your head')),
    take('bonus-cord',7,.05,.4,'slash',('PLENTY OF GIVE','The cord stretches with you'),True),
    take('bonus-wide',6,.05,.45,'flash',external=True),
    card('STAY FILTHY','GOODNIGHT','','CAPTURED IN THE VR SIMULATOR','night',7,'chip'),
]
if 'sample' in sys.argv:REEL=SAMPLE
if 'bonus' in sys.argv:REEL=BONUS


def missing():
    return [s['name'] for s in REEL if s['kind']=='take' and not (SHOTS/(s['name']+'.mp4')).exists()]


def timeline(final):
    gone=missing()
    if final and gone:raise SystemExit('Not shot yet: '+', '.join(gone))
    shots=[dict(s) for s in REEL if s['kind']=='card' or s['name'] not in gone]
    # Cut on the beat of the whole track, so rounding never drifts.
    at=0
    number=0
    for s in shots:
        s['first']=round(at*BEAT*FPS)
        at+=s['beats']
        s['last']=round(at*BEAT*FPS)
        if s.get('plate'):
            number+=1
            s['number']=number
    for s,n in zip(shots,[*shots[1:],None]):
        # A wipe spends its frames from the end of the outgoing shot.
        s['tail']=20 if n and n['wipe'] else 0
    return shots


def probe(path):
    out=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate:format=duration',
                        '-of','json',str(path)],capture_output=True,check=True,creationflags=QUIET).stdout
    d=json.loads(out)
    return d['streams'][0]['width'],d['streams'][0]['height'],float(d['format']['duration'])


class Take:
    def __init__(self,s,skip=0):
        path=SHOTS/(s['name']+'.mp4')
        w,h,seconds=probe(path)
        self.need=s['last']-s['first']+s['tail']
        if s['start']+self.need/FPS>seconds+.03:
            raise SystemExit(f"{s['name']} is {seconds:.2f} s, the cut needs {s['start']+self.need/FPS:.2f} s")
        tall=round(w*9/16/2)*2
        look=f'eq=contrast=1.04:gamma={1.14+s["lift"]:.2f}:saturation=1.12,colorbalance=rh=.025:bh=-.03:bs=.015,vignette=PI/8'
        self.p=subprocess.Popen(['ffmpeg','-v','error','-threads','4','-ss',str(s['start']+skip/FPS),'-i',str(path),'-an','-vf',
            f"fps={FPS},crop={w}:{tall}:0:{round((h-tall)*s['y'])},scale={W}:{H}:flags=lanczos,{look}",
            '-frames:v',str(self.need-skip),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE,creationflags=QUIET)
        self.s=s
        self.sign=art.plate(str(s['number']),*s['plate']) if s.get('plate') else None
        self.badge=art.badge() if s['external'] else None
        self.last=None

    def frame(self,i):
        raw=self.p.stdout.read(W*H*3)
        if len(raw)==W*H*3:self.last=np.frombuffer(raw,'u1').reshape(H,W,3).copy()
        elif self.last is None or i<self.need-3:raise SystemExit(self.s['name']+' ended early')
        out=self.last
        if self.badge is not None:out=art.overlay(out.copy(),self.badge,1)
        if self.sign is not None:
            on,off=12,min(self.need-14,96)
            k=min(1,max(0,(i-on)/9),1) if i<off else max(0,1-(i-off)/9)
            if k>0:out=art.overlay(out.copy(),self.sign,art.ease(k),round((1-art.ease(k))*60))
        return out

    def close(self):
        self.p.stdout.close()
        self.p.wait()


class Card:
    def __init__(self,s,skip=0):
        self.big=np.asarray(art.poster(*s['art']))
        self.need=s['last']-s['first']+s['tail']

    def frame(self,i):
        # A slow push, like a rostrum camera over a printed poster.
        import cv2
        z=1+.045*i/max(1,self.need)
        m=np.float32([[z,0,W/2*(1-z)],[0,z,H/2*(1-z)]])
        return cv2.warpAffine(self.big,m,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)

    def close(self):pass


def sound(shots,out):
    total=shots[-1]['last']/FPS
    n=round(total*HZ)
    def load(path,start,seconds):
        raw=subprocess.run(['ffmpeg','-v','error','-ss',str(start),'-t',str(seconds),'-i',str(path),'-vn','-ac','2','-ar',str(HZ),'-f','f32le','-'],
                           capture_output=True,creationflags=QUIET).stdout
        return np.frombuffer(raw,'f4').reshape(-1,2).copy()
    game=np.zeros((n,2),'f4')
    for s in shots:
        if s['kind']!='take':continue
        a=load(SHOTS/(s['name']+'.mp4'),s['start'],(s['last']-s['first']+s['tail'])/FPS)
        if not len(a):
            print('No game sound',s['name'])
            continue
        fade=min(round(.12*HZ),len(a)//3)
        curve=np.linspace(0,1,fade,dtype='f4')[:,None]
        a[:fade]*=curve
        a[-fade:]*=curve[::-1]
        i=round(s['first']/FPS*HZ)
        a=a[:n-i]
        game[i:i+len(a)]+=a*10**(s['gain']/20)
    music=load(MUSIC,0,total)
    if len(music)<n:music=np.pad(music,((0,n-len(music)),(0,0)))
    # Music steps back when the game gets loud.
    hop=HZ//50
    env=np.sqrt(np.add.reduceat((game**2).mean(1),np.arange(0,n,hop))/hop+1e-9)
    smooth=np.convolve(env,np.hanning(25)/np.hanning(25).sum(),'same')
    duck=np.interp(np.arange(n),np.arange(len(smooth))*hop,1-.5*np.clip(smooth/.12,0,1)).astype('f4')
    mix=music[:n]*.55*duck[:,None]+game*.95
    end=round(2.5*HZ)
    mix[-end:]*=np.linspace(1,0,end,dtype='f4')[:,None]
    out.write_bytes(mix.astype('<f4').tobytes())


def segment(shots,first,last,final,out):
    """Render shots[first:last]. The wipe into `first` needs the shot before it."""
    open_=lambda s,skip=0:(Card if s['kind']=='card' else Take)(s,skip)
    size=[] if final else ['-vf','scale=960:540']
    enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',*size,
        '-c:v','libx264','-threads','4','-preset','medium' if final else 'veryfast','-crf','17' if final else '24','-pix_fmt','yuv420p',
        '-video_track_timescale','24000',str(out)],stdin=subprocess.PIPE,creationflags=QUIET)
    previous=None
    try:
        if first and shots[first]['wipe']:
            s=shots[first-1]
            previous=(open_(s,s['last']-s['first']),s['last']-s['first'])
        for s in shots[first:last]:
            source=open_(s)
            for i in range(s['last']-s['first']):
                f=source.frame(i)
                if previous and i<20:
                    old,at=previous
                    f=art.WIPES[s['wipe']](old.frame(at+i),f,art.ease((i+1)/21))
                elif previous:
                    previous[0].close()
                    previous=None
                enc.stdin.write(np.ascontiguousarray(f).tobytes())
            if s['tail'] and s is not shots[last-1]:previous=(source,s['last']-s['first'])
            else:source.close()
        enc.stdin.close()
        if enc.wait():raise SystemExit('Encoding failed')
    finally:
        if enc.poll() is None:enc.kill()


def render(final,parts=4):
    from concurrent.futures import ProcessPoolExecutor
    shots=timeline(final)
    short=[f"{s['name']} is {have:.2f} s, the cut needs {want:.2f} s" for s in shots if s['kind']=='take'
           for have,want in [(probe(SHOTS/(s['name']+'.mp4'))[2],s['start']+(s['last']-s['first']+s['tail'])/FPS)] if want>have+.03]
    if short:raise SystemExit('\n'.join(short))
    total=shots[-1]['last']
    print('Reel',len(shots),'shots',round(total/FPS,1),'s','missing',missing(),flush=True)
    work=ROOT/'work/race-showcase'
    pcm=work/'reel.pcm'
    done=(ROOT/'outputs/Filthy-Casuals-One-More-Thing.mp4') if REEL is BONUS else (ROOT/'outputs/Filthy-Casuals-A-Wasteland-Picture.mp4') if final else work/('reel-sample.mp4' if REEL is SAMPLE else 'reel-draft.mp4')
    part=done.with_suffix('.part.mp4')
    marks=[0]
    for k in range(1,parts):
        want=total*k/parts
        marks.append(min(range(len(shots)),key=lambda n:abs(shots[n]['first']-want)))
    marks=sorted({*marks,len(shots)})
    files=[work/f'reel-part-{k}.mp4' for k in range(len(marks)-1)]
    listing=work/'reel-parts.txt'
    try:
        with ProcessPoolExecutor(parts) as pool:
            jobs=[pool.submit(segment,shots,a,b,final,f) for a,b,f in zip(marks,marks[1:],files)]
            sound(shots,pcm)
            for j in jobs:j.result()
        listing.write_text(''.join(f"file '{f.as_posix()}'\n" for f in files))
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(listing),'-f','f32le','-ar',str(HZ),'-ac','2','-i',str(pcm),
            '-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-15:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.8:level=0,aresample=48000','-ar',str(HZ),'-c:a','aac','-b:a','256k',
            '-movflags','+faststart',str(part)],check=True,creationflags=QUIET)
        frames=int(subprocess.run(['ffprobe','-v','error','-count_packets','-select_streams','v:0','-show_entries','stream=nb_read_packets',
            '-of','csv=p=0',str(part)],capture_output=True,text=True,check=True,creationflags=QUIET).stdout.strip().strip(','))
        if frames!=total:raise SystemExit(f'{frames} frames, expected {total}')
        part.replace(done)
        print('Wrote',done,round(done.stat().st_size/1e6,1),'MB',frames,'frames')
    finally:
        for f in (*files,listing,pcm,part):f.unlink(missing_ok=True)


if __name__=='__main__':
    verb=sys.argv[1] if len(sys.argv)>1 else 'list'
    if verb=='list':
        end=timeline(False)[-1]['last']/FPS
        print('Missing',missing(),'\nWhole film',round(sum(s['beats'] for s in REEL)*BEAT,1),'s, now',round(end,1),'s')
    elif verb in ('draft','final','sample','bonus'):render(verb in ('final','bonus'))
    else:raise SystemExit(__doc__)
