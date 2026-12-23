"""Cut Three Couriers, Six Fates exclusively from verified right-eye captures.

python -B tools/race_audio.py
python -B tools/courier_film.py
"""
from dataclasses import dataclass
import argparse
import json
import math
from pathlib import Path
import subprocess
import textwrap
import wave

import numpy as np

from race_audio import WORK, VOICE, LINES, STORY, save_audio
from race_showcase import FPS, OUT, SHOTS, validate, stamp
from courier_titles import title, matte, W, H, PW, EYE
from wastes.crosscountry.score import Mix, axis, env, excite, HZ, TAU, level, tone

NAME='FC-Three-Couriers-Six-Fates'
HEROES=('bot','mutant','ghoul')


@dataclass
class Scene:
    clip: str
    start: int
    frames: int
    at: int
    host: str
    labels: dict
    sound: float | None = None

    @property
    def time(self):return self.at/FPS
    @property
    def duration(self):return self.frames/FPS


class Movie:
    def __init__(self):
        self.scenes=[]
        self.voices=[]
        self.frames=0
        self.marks={}

    def cut(self,clip,start,frames,role='',place='',kind='',heading='',*,sound=None,**kw):
        if not (frames>0 and start>=0):raise ValueError((clip,start,frames))
        s=Scene(clip,start,frames,self.frames,role,dict(place=place,kind=kind,title=heading,**kw),sound)
        if role:validate(s)
        self.scenes.append(s)
        self.frames+=frames
        return s.time

    def cue(self,where,line):
        self.voices.append((where,line))

    def mark(self,name):
        self.marks[name]=self.frames/FPS

    @property
    def duration(self):return self.frames/FPS


def childhood(m):
    m.mark('Opening')
    m.cue(m.cut('opening',0,115)+.22,'trailer')
    m.mark('Vault 101')
    def vault(hero,clip,age,start,frames,kind,heading,**kw):
        return m.cut(clip,start,frames,hero,'Fallout 3',kind,heading,age=age,**kw)
    # Each machine, hand and school uniform belongs to the named run.
    a=vault('player','vault-pick',0,31,27,'Newborn','Gene|Projector')
    vault('bot','vault-pick',0,58,114,'Newborn','Gene|Projector')
    m.cue(a+.03,'begin')
    m.cue(a+3.95,'tin')
    m.cue(vault('mutant','vault-mutant',0,97,46,'Newborn','Gene|Projector')+.29,'brick')
    m.cue(vault('ghoul','vault-ghoul',0,108,49,'Newborn','Gene|Projector')+.22,'ash')
    m.cue(vault('bot','toy-bot',1,8,50,'Baby steps','The|nursery')+.05,'teddy')
    vault('mutant','toy-mutant',1,45,39,'Baby steps','The|nursery')
    vault('ghoul','toy-ghoul',1,125,71,'Baby steps','The|nursery')
    m.cue(m.duration-1.95,'candles')
    for hero,voice,first,length in zip(HEROES,('tin-wish','brick-wish','ash-wish'),(3,110,7),(73,62,81)):
        m.cue(vault(hero,'birthday-'+hero,10,first,length,'Birthday','One|wish')+.15,voice)
    m.cue(vault('bot','exam-bot',16,0,56,'The exam','Future|Imperfect')+.1,'exam')
    vault('mutant','exam-mutant',16,50,60,'The exam','Future|Imperfect')
    vault('ghoul','exam-ghoul',16,46,68,'The exam','Future|Imperfect')
    m.cue(vault('bot','door-bot',19,2,93,'Escape','The|Vault door',sound=-23)+.02,'leave')
    vault('mutant','door-mutant',19,91,143,'Escape','The|Vault door',sound=-20)
    vault('ghoul','door-ghoul',19,482,144,'Escape','The|Vault door',sound=-21)
    vault('bot','sun-bot',19,0,50,'Freedom','Capital|Wasteland')
    vault('mutant','sun-mutant',19,49,50,'Freedom','Capital|Wasteland')
    vault('ghoul','sun-ghoul',19,99,75,'Freedom','Capital|Wasteland')
    m.cue(m.duration-5.32,'address')
    m.cue(m.duration-3.3,'order')


def capital(m):
    m.mark('Capital Wasteland')
    def fate(hero,clip,start,length,place,kind,text,**kw):
        return m.cut(clip,start,length,hero,place,kind,text,fate=HEROES.index(hero)+1,stats=True,**kw)
    a=fate('bot','atom-bot',0,208,'Megaton','The wire','Save|the town',sound=-25)
    m.cue(a+.06,'east')
    m.cue(a+2.04,'wire')
    m.cue(a+5.26,'wire2')
    m.mark('The view')
    a=fate('mutant','atom-mutant',12,156,'Megaton','The deal','Rig|the bomb',sound=-26)
    m.cue(a+.3,'pay')
    a=fate('mutant','tenpenny',0,147,'Tenpenny Tower','The deal','Room with|a view',sound=-23)
    m.cue(a+2.48,'view')
    # Keep the interval from the distant flash through the arriving shock wave.
    fate('mutant','tenpenny',226,232,'Tenpenny Tower','The deal','Room with|a view',sound=-15.5)
    fate('mutant','ashes',18,46,'Tenpenny Tower','The deal','Room with|a view',sound=-24)
    m.mark('The last call')
    fate('ghoul','spring-ghoul',40,100,'Springvale','Last call','No cover')
    fate('ghoul','ghoul-action',0,127,'Springvale','Last call','No cover',sound=-20)
    hit=json.loads((SHOTS/'fall.hit.json').read_text())
    if not (hit['dead'] and hit['samples'][0][1]>0>=hit['samples'][-1][1]
            and 3.95<hit['samples'][-1][0]<4.25):
        raise ValueError('Review the incoming hit before setting the cut')
    # Frame 122 is the external death camera. Let only the impact sound
    # carry into black. The last picture is still Ash's own point of view.
    a=fate('ghoul','fall',59,63,'Springvale','Last call','No cover',sound=-18)
    m.cue(a-.27,'last')
    m.cut('black',0,76)
    m.cue(m.duration-1.9,'miss')


def mojave(m):
    m.mark('The other road')
    m.cue(m.cut('west',0,113)+.21,'west')
    def fate(hero,clip,start,length,place,kind,text,**kw):
        return m.cut(clip,start,length,hero,place,kind,text,fate=HEROES.index(hero)+4,stats=True,**kw)
    a=fate('bot','nova-claws',6,107,'Novac','Westbound','Down the|highway')
    m.cue(a+.11,'address')
    m.cue(a+1.92,'order')
    fate('bot','bot-action',0,132,'Novac','Westbound','Crossfire',sound=-20)
    a=fate('bot','ambush2',38,109,'Goodsprings','Ambush','Lights out',sound=-23)
    m.cue(a+.24,'wake')
    m.cut('black',0,13)
    a=fate('bot','reboot',0,107,'Goodsprings','Repairs','Second|chance')
    m.cue(a+.33,'spark')
    m.mark('The Thorn')
    a=fate('mutant','thorn',3,129,'The Thorn','Fight night','In the pit',sound=-24)
    m.cue(a+.04,'arena')
    a=fate('mutant','ring',0,123,'The Thorn','Fight night','The|champion',sound=-20)
    m.cue(a+2.95,'champ')
    m.mark('Delivery')
    a=fate('ghoul','glow',0,180,'Jack Rabbit Springs','Irradiated','Rads heal')
    m.cue(a+.36,'rad')
    a=fate('ghoul','strip',0,141,'New Vegas','The Strip','One last|mile')
    m.cue(a+.38,'sky')
    fate('ghoul','penthouse',0,95,'Lucky 38','The chip','The|penthouse')
    fate('ghoul','delivery',0,187,'Lucky 38','The chip','Make the|delivery',sound=-18)
    receipt=json.loads((SHOTS/'delivery.chip.json').read_text())
    old,new=receipt['before'],receipt['after']
    if old[:3]!=[1,1,0] or new[:3]!=[0,2,1] or new[3]-old[3]!=1000:
        raise ValueError('Missing native chip handoff or payment')
    a=fate('ghoul','paid',0,99,'Lucky 38','The chip','Signed for',foot='+1,000 CAPS')
    m.cue(a+.52,'done')


def controls(m):
    m.mark('How to play')
    def play(clip,start,frames,place,kind,info,foot=''):
        return m.cut(clip,start,frames,'player',place,kind,info,foot=foot)
    m.cue(play('reflectron',24,296,'Goodsprings','Reflectron','Right stick|to move','A to select')+.26,'cc')
    m.cue(m.duration-3.49,'badges')
    m.cue(play('fixed',39,92,'Goodsprings','Fixed','Mutants|and robots','No hairstyles')+.15,'faces')
    play('surgeon',9,101,'Goodsprings','From 101','Laser|Grafter','Face edits only')
    a=play('gear',0,99,'Both games','Filthy','Right trigger|+ grip','Hold, then tap')
    # Only the side labels change. Do not drop a frame in this handoff.
    play('gear',99,184,'Both games','Filthy','Gear|Player race','Adult on foot')
    play('gear',283,113,'Both games','All three','Absorb|new rads')
    play('gear',396,76,'Both games','Perk','Factory|Armor','+4 DT   -2 CHA')
    play('gear',472,103,'Both games','Save','Next, Done|then Yes','A to confirm')
    play('gear',575,67,'Both games','Tin','“Charming”')
    m.cue(a+.08,'shortcut')
    m.cue(a+3.3,'switch')
    m.cue(a+9.6,'metal')
    m.cue(a+14.52,'confirm')
    m.cue(a+18.72,'retort')
    m.cue(m.cut('closing',0,111)+.39,'tag')


def plan(parts):
    m=Movie()
    for name,fn in (('vault',childhood),('east',capital),('west',mojave),('tips',controls)):
        if not parts or name in parts:fn(m)
    return m


def captions(at,until,key):
    person,words=STORY.get(key,('',LINES[key]))
    name={'ash':'Ash','brick':'Brick','dispatch':'Dispatch','bot':'Tin'}.get(person)
    if name:words='['+name+'] '+words
    chunks=[]
    while len(textwrap.wrap(words,41))>2:
        stops=[j+1 for j,c in enumerate(words) if c in '.?!,' and 16<j<min(74,len(words)-14)]
        if not stops:stops=[j for j,c in enumerate(words) if c==' ' and j<74]
        mid=min(stops,key=lambda j:abs(j-len(words)*.5))
        chunks.append(words[:mid].strip())
        words=words[mid:].strip()
    chunks.append(words)
    scale=(until-at)/sum(map(len,chunks))
    for words in chunks:
        end=at+len(words)*scale
        yield stamp(at)+' --> '+stamp(end)+'\n'+textwrap.fill(words,41)
        at=end


def dub(m,at,key):
    who=STORY.get(key,('host',))[0]
    with wave.open(str(VOICE/(key+'.wav')),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(24000,1,2):raise ValueError(key)
        mono=np.frombuffer(f.readframes(f.getnframes()),'<i2')/32768.
    # Character voices are original local synthetic takes. Separate the three
    # boys by timbre, leaving the narrator dry and centre.
    speed={'brick':.838,'ash':.96,'bot':1.023}.get(who,1.)
    speech=np.interp(np.arange(round(len(mono)*2/speed))*.5*speed,np.arange(len(mono)),mono)
    length=len(speech)/HZ
    t=axis(length)
    clear=level(excite(speech,76,10800),-16)
    band=level(excite(np.tanh(clear*5),295,4100),-16)
    x=.88*clear+.12*band
    if who=='bot':
        x=excite((.88*clear+.12*band)*(.8+.52*np.sin(TAU*t*49))+.14*np.roll(band,859),210,4710)
    if who=='brick':
        x=.86*np.tanh(clear*2.15)+.21*level(excite(clear,73,560),-11)+.12*np.roll(band,747)
    if who=='ash':
        grit=m.noise(t,580,2700)*np.abs(clear)
        x=.72*np.tanh(clear*2.7)+.23*band+.27*grit
    if who=='dispatch':
        x=excite(np.tanh(band*4.4)+.075*clear,340,3450)
        cl=axis(.086)
        for when,p in ((at-.068,846),(at+length-.019,671)):
            m.add(when,m.noise(cl,380,7150)*np.exp(-cl*28)*env(cl,.002,.04),-35,.12)
            m.add(when,np.sin(TAU*cl*p)*env(cl,.018,.032),-37,-.06)
    x=np.tanh(level(x,-13)*1.28)*env(t,.003,.034)
    m.add(at,x,-16.45,0,.13 if who!='dispatch' else .036,m.voice)
    i=max(0,round((at-.16)*HZ))
    j=min(len(m.duck),round((at+length+.25)*HZ))
    m.duck[i:j]=np.minimum(m.duck[i:j],1-.56*env(axis((j-i)/HZ),.16,.25))
    return length


def location_sound(m,s):
    path=SHOTS/(s.clip+'.mp4')
    meta=path.with_suffix('.combat.json')
    if meta.exists():
        d=json.loads(meta.read_text())
        if not d['combat'] or d['before']<=d['after']:raise RuntimeError(d)
    # Keep the native impact. Fade the second, interrupted shout before black.
    window=s.duration+{'fall':.37,'ambush2':-.4}.get(s.clip,0.)
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-ss',str(s.start/FPS),
        '-t',str(window),'-vn','-ac','2','-ar',str(HZ),'-f','f32le','-'])
    src=np.frombuffer(raw,'<f4').reshape(-1,2)
    amp=np.max(np.abs(src))
    if len(src)<window*HZ-1000 or amp<.0001:raise ValueError('No game sound in '+s.clip)
    gain=min(.84/amp,10.**(s.sound/20)/np.sqrt(np.mean(src**2)))
    pos=round(s.time*HZ)
    dest=m.bed[pos:pos+len(src)]
    dest+=src[:len(dest)]*gain*env(axis(len(dest)/HZ),.033,.095)[:,None]


def score(m,film):
    # Reprise a descending three-note motif in a music box, a detuned guitar
    # and a final sustained chord. Leave room for the actual airlock and blast.
    for i in range(0,math.ceil(m.dur),7):
        m.wind(i,7.36,-44)
    for s in film.scenes:
        t=s.time
        if s.clip in ('opening','closing','west'):
            m.hit(t,-24,49,1.5)
            m.metal(t+.04,-35,-.3,231)
            for j,k in enumerate((50,45,38)):
                m.wire(t+j*.56,k,1.65,-29,.32-j*.29,-1.8 if j==0 else .13,1.56)
            m.drone(t+.3,38,3.46,-35)
        if s.clip.startswith('vault-'):
            m.metal(t+.057,-38,.24,621)
        if s.clip.startswith('sun-'):
            m.surge(t-.26,1.07,-37,.31)
        if s.clip.startswith('atom-'):
            m.drone(t,38,4.7,-34)
        if s.clip=='ambush2':
            impact=json.loads((SHOTS/'ambush2.hit.json').read_text())
            if impact['samples'][-1][1]>=impact['before']:raise ValueError('Missing ambush')
            strike=t+impact['samples'][-1][0]-s.start/FPS
            m.hit(strike-.09,-20,52,.46)
            m.metal(strike-.06,-30,.06,309)
        if s.clip=='glow':
            u=axis(.024)
            for _ in range(38):
                m.add(t+m.rng.uniform(.08,s.duration-.12),m.noise(u,1110,7350)*np.exp(-u*205)*env(u,.0005,.008),
                      m.rng.uniform(-39,-32),m.rng.uniform(-.63,.63))
        if s.clip in ('strip','delivery'):
            for k in (50,57,65):
                m.drone(t,k,s.duration+.16,-39)
        if s.clip=='black':
            # A short loss of signal. The repeated radio voice breaks the silence.
            m.bed[round(t*HZ):round((t+s.duration)*HZ)]=0
    for i in range(math.ceil(m.dur/2)):
        at=2*i
        s=next(s for s in film.scenes if s.time+s.duration>at)
        k=(38,38,43,41,45,38,41,43,38,38,46,45)[i%12]
        if s.clip in ('black','opening','closing','west','ashes','tenpenny','fall','delivery'):continue
        if s.labels.get('age',100)<19:
            m.wire(at,k,1.54,-32,-.21,0,.86)
            u=axis(1.23)
            for j,p in enumerate((0,7,12,3) if i%2 else (12,7,3,7)):
                a=TAU*u*tone(k+24+p)
                chime=np.sin(a)+.14*np.sin(2.008*a)+.23*np.sin(4.1*a)*np.exp(-u*14.)
                m.add(at+j*.5,chime*np.exp(-u*5.2)*env(u,.003,.1),-36,j*.19-.3,.45)
            continue
        if s.clip.startswith('door-'):continue
        m.hit(at,-28,53,.58)
        m.wire(at+.015,k,1.10,-27,-.28,-.62,1.72)
        m.wire(at+.76,k+7,.39,-31,.38,.26)
        m.wire(at+1,k+12,.79,-29,.27,-1.31)
        m.wire(at+1.75,k+10,.32,-34,-.52,.74)
        if s.labels.get('fate',0) in (3,4,5):
            u=axis(.24)
            for offset in (.5,1.5):
                snare=m.noise(u,550,6500)*np.exp(-u*21)+.6*np.sin(TAU*187*u)*np.exp(-u*29)
                m.add(at+offset,snare*env(u,.002,.051),-34,-.12,.24)
            m.hit(at+1.25,-33,63,.38)


def native_captions(film):
    # Times relative to the selected take, so rehearsal excerpts stay in sync.
    for s in film.scenes:
        if s.clip=='door-mutant':
            yield s.time+.37,s.time+1.81,'[Guard] He’s opening the Vault door!'
            yield s.time+1.84,s.time+4.45,'Get the Overseer!\nWe need this door open now!'
        elif s.clip=='delivery':
            yield s.time+3.25,s.time+5.93,'[House] Such a small thing, isn’t it?'
        elif s.clip=='tenpenny' and s.start>0:
            yield s.time+4.46,s.time+6.48,'[The shock wave rattles the balcony]'
        elif s.clip=='fall':
            yield s.time+1.69,s.time+2.57,'[Deathclaw strikes]'


def soundtrack(film,base):
    m=Mix(film.duration)
    subs=[]
    prev=0
    for at,key in sorted(film.voices):
        until=at+dub(m,at,key)
        if prev>at+.005 or until>m.dur:raise ValueError(('Voice overlap',prev,at,key,until))
        prev=until
        subs.extend(captions(at,until,key))
    for at,until,words in native_captions(film):
        subs.append(stamp(at)+' --> '+stamp(until)+'\n'+words)
    ordered=sorted(subs)
    for left,right in zip(ordered,ordered[1:]):
        if left.splitlines()[0].split(' --> ')[1]>right[:12]:
            raise ValueError(('Overlapping captions',left,right))
    base.with_suffix('.srt').write_text('\n'.join(f'{i}\n{text}\n' for i,text in enumerate(ordered,1)),encoding='utf-8')
    score(m,film)
    for s in film.scenes:
        if s.sound is not None:location_sound(m,s)
    m.space()
    # Use fixed windows for the output limiter to bound working memory.
    with wave.open(str(base.with_suffix('.wav')),'wb') as out:
        out.setparams((2,2,HZ,0,'NONE','not compressed'))
        for l in range(0,len(m.bed),HZ):
            r=min(len(m.bed),l+HZ)
            x=.972*np.tanh(1.24*(m.voice[l:r]+m.bed[l:r]*m.duck[l:r,None]))
            fade=np.minimum(1,np.minimum(np.arange(l,r)/(.026*HZ),(len(m.bed)-np.arange(l,r))/(.42*HZ)))
            out.writeframes(np.int16(x*fade[:,None]*32767).tobytes())


def planes(data,w,h):
    size=w*h
    return [data[:size].reshape(h,w),data[size:size*5//4].reshape(h//2,w//2),
            data[size*5//4:].reshape(h//2,w//2)]


def convert(im):
    yuv=subprocess.check_output(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','rgb24',
            '-video_size',f'{W}x{H}','-i','pipe:0','-frames:v','1','-pix_fmt','yuv420p','-f','rawvideo','-'],
            input=im.tobytes())
    return np.frombuffer(yuv,dtype='uint8').copy()


def margin(s,hp=None):
    return convert(matte(s.host,**s.labels,hp=hp))


def card(s,out):
    black=np.full(W*H*3//2,128,'u1')
    black[:W*H]=16
    if s.clip=='black':
        for _ in range(s.frames):out.write(black)
        return
    yuv=convert(title(s.clip))
    for j in range(s.frames):
        mix=min(1,(j+1)/7,(s.frames-j)/(16 if s.clip=='closing' else 6))
        if mix>=1:out.write(yuv)
        else:out.write(np.uint8(mix*yuv+(1-mix)*black))


def picture(s,out):
    # Decode one clip at a time. Only copy the three native YUV planes into
    # the centre. Every source pixel survives at its recorded position.
    if not s.host:return card(s,out)
    healing=s.clip=='glow'
    if healing:
        proof=json.loads((SHOTS/'glow.health.json').read_text())
        samples=proof['samples']
        if samples[0][1]>=samples[-1][1] or abs(proof['before']-proof['after'])>.015:
            raise ValueError('No healing during exposure')
    canvas=None
    targets=[]
    health=None
    raw=np.empty(EYE*H*3//2,'u1')
    eye=planes(raw,EYE,H)
    cmd=['ffmpeg','-nostdin','-v','error','-threads','3','-i',str(SHOTS/(s.clip+'.mp4')),
         '-an','-vf',f'trim=start_frame={s.start}:end_frame={s.start+s.frames},setpts=PTS-STARTPTS',
         '-fps_mode','passthrough','-pix_fmt','yuv420p','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        try:
            for j in range(s.start,s.start+s.frames):
                hp=None if not healing else round(next((v for ts,v in reversed(samples) if ts<=j/FPS),samples[0][1]),1)
                if canvas is None or hp!=health:
                    health=hp
                    canvas=margin(s,hp)
                    targets=[pl[:,pad:-pad] for pl,pad in zip(planes(canvas,W,H),(PW,PW//2,PW//2))]
                if p.stdout.readinto(raw)!=len(raw):raise ValueError(('Short right eye',s.clip,j))
                for src,dst in zip(eye,targets):dst[:]=src
                out.write(canvas)
            if p.stdout.read(1) or p.wait():raise RuntimeError('Unexpected duration or decode error '+s.clip)
        finally:
            if p.poll() is None:p.kill()


def chapters(film,base):
    target=base.with_suffix('.ffmeta')
    titles=list(film.marks.items())+[('',film.duration)]
    parts=[';FFMETADATA1','title=Three Couriers | Six Fates','artist=Filthy Casuals',
           'comment=Staged TTWVR 1.3h2 gameplay with synthetic voices. Private simulator, complete composed right eye.']
    for (name,a),(_,b) in zip(titles,titles[1:]):
        parts.extend(['[CHAPTER]','TIMEBASE=1/1000',f'START={round(a*1000)}',f'END={round(b*1000)}','title='+name])
    target.write_text('\n'.join(parts)+'\n',encoding='utf-8')
    return target


def encode(film,base,proof):
    target=base.with_suffix('.mp4')
    cmd=['ffmpeg','-nostdin','-y','-v','error',
         '-f','rawvideo','-pixel_format','yuv420p','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0',
         '-i',str(base.with_suffix('.wav')),'-i',str(base.with_suffix('.srt')),'-i',str(chapters(film,base)),
         '-map','0:v','-map','1:a','-map','2:s','-map_metadata','3','-map_chapters','3',
         '-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','0',
         '-c:v','libx264','-preset','veryfast','-crf','17','-threads','6','-pix_fmt','yuv420p',
         '-c:a','aac','-b:a','224k','-movflags','+faststart',str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        try:
            for s in film.scenes:
                print(f'{s.time:7.2f}',s.clip,flush=True)
                picture(s,p.stdin)
            p.stdin.close()
            if p.wait():raise RuntimeError('Movie encoding failed')
        finally:
            if p.poll() is None:p.kill()
    details=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',str(target)]))
    video,audio,cc=details['streams'][:3]
    if (int(video['nb_frames'])!=film.frames or (video['width'],video['height'])!=(W,H) or
        not video['r_frame_rate']=='30/1' or abs(float(audio['duration'])-film.duration)>.04 or
        cc['codec_name']!='mov_text' or len(details['chapters'])!=len(film.marks)):
        raise RuntimeError('Film did not pass stream and chapter checks')
    if not proof:
        target.replace(OUT/target.name)
        target=OUT/target.name
    print('Verified',target,film.frames,'frames',round(film.duration,2),'s',flush=True)


def render(parts=(),mix_only=False):
    film=plan(parts)
    base=WORK/('rehearsal' if parts or mix_only else NAME)
    print('Sections',film.marks,'Length',round(film.duration,2),flush=True)
    ok=False
    try:
        soundtrack(film,base)
        if not mix_only:encode(film,base,bool(parts))
        ok=True
    finally:
        for ext in ('.ffmeta','.wav','.srt','.mp4'):
            if ok and ((mix_only and ext=='.wav') or (parts and not mix_only and ext=='.mp4')):continue
            base.with_suffix(ext).unlink(missing_ok=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--review',action='append',choices=('vault','east','west','tips'))
    p.add_argument('--mix-only',action='store_true')
    opts=p.parse_args()
    render(opts.review,opts.mix_only)

