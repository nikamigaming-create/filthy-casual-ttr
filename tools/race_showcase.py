"""Edit composed 30 Hz right-eye takes. The illustrated margin never covers the eye."""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
import textwrap
import math
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from race_audio import ROOT, WORK, VOICE, LINES, save_audio
from wastes.crosscountry.score import Mix, axis, env, excite, HZ, TAU, level, tone

SHOTS = WORK / 'shots'
OUT = ROOT / 'outputs'
FPS = 30
W, H = 440, 1104
DARK, CREAM, GOLD, RED, GREEN = ('#122726','#fff0c6','#ffbe52','#ff8667','#a3ecc3')
SKY = '#9dddff'
CARDS = {
    'title': ('BECOME','ANYTHING','TALE OF TWO WASTELANDS','atom',GOLD,
              ('Fallout 3','Fallout New Vegas'),'IN VIRTUAL REALITY'),
    'birth': ('GENE','PROJECTOR','FALLOUT 3 START','bot',SKY,
              ('Choose a race','A to select'),'VAULT 101'),
    'tiny': ('AGE ONE','TINY BOT','PROTECTRON','bot',SKY,
             ('Reach for the bear','Look down'),'VAULT 101'),
    'party': ('AGE TEN','BIRTHDAY','PROTECTRON','cake',SKY,
              ('Child proportions','Vault 101 suit'),'VAULT 101'),
    'reflectron': ('DOC MITCHELL’S','REFLECTRON','NEW VEGAS START','atom',GOLD,
                   ('Right stick to move','A to select'),'GOODSPRINGS'),
    'fixed': ('FIXED','FEATURES','MUTANTS & ROBOTS','fist',GREEN,
              ('One face','No hairstyles'),'GOODSPRINGS'),
    'surgeon': ('LASER','GRAFTER','VAULT 101 ARRIVAL','rad',GOLD,
                ('Face edits only','Race locked'),'GOODSPRINGS'),
    'gear': ('PLAYER','RACE','FILTHY  /  GEAR','atom',GOLD,
             ('Adults on foot','Close the Pip-Boy'),'BOTH WASTELANDS'),
    'confirm': ('MAKE IT','YOURS','PLAYER RACE','atom',GOLD,
             ('Next to continue','Done, then Yes'),'BOTH WASTELANDS'),
    'end': ('WHO WILL','YOU BE?','FILTHY CASUALS','atom',GOLD,
            ('Fallout 3','Fallout New Vegas'),'TTWVR  1.3h2'),
    'ghoul': ('WASTELAND','GHOUL','GLOW GETTER','rad',GOLD,
              (('Endurance','+1'),('Perception','−1')),'SPRINGVALE'),
    'ghoul-fight': ('WASTELAND','GHOUL','GLOW GETTER','rad',GOLD,
              (('Endurance','+1'),('Perception','−1')),'SPRINGVALE'),
    'healing': ('WASTELAND','GHOUL','GLOW GETTER','rad',GREEN,(),'JACK RABBIT SPRINGS'),
    'mutant': ('SUPER','MUTANT','FEV MUSCLE','fist',GREEN,
              (('Strength','+2'),('Intelligence','−2')),'CAPITAL WASTELAND'),
    'bot': ('ROBCO','PROTECTRON','FACTORY ARMOR','bot',SKY,
            (('Damage threshold','+4'),('Charisma','−2')),'NOVAC'),
}


@dataclass(frozen=True)
class Cut:
    clip: str
    start: int
    frames: int
    card: str


@lru_cache(None)
def font(name,size):
    return ImageFont.truetype(str(Path('C:/Windows/Fonts')/name),size)


def label(d,x,y,t,size,color=CREAM,f='CabinCondensed-Bold.ttf',align='mm',width=374):
    while d.textlength(t,font=font(f,size))>width:size-=1
    d.text((x,y),t,fill=color,font=font(f,size),anchor=align)


def badge(d,kind,accent):
    x,y=220,302
    for n in range(40):
        a=n*math.tau/40
        def point(radius):
            return x+math.cos(a)*radius,y+math.sin(a)*radius
        d.line((point(120),point(155 if n%5==0 else 136)),accent,4 if n%5==0 else 2)
    for r,fill in [(113,accent),(108,DARK),(101,accent)]:
        d.ellipse((x-r,y-r,x+r,y+r),fill)
    if kind=='atom':
        for phi in (0,math.pi/3,2*math.pi/3):
            points=[(x+77*math.sin(a)*math.cos(phi)-30*math.cos(a)*math.sin(phi),
                     y+77*math.sin(a)*math.sin(phi)+30*math.cos(a)*math.cos(phi))
                    for a in np.linspace(0,math.tau,121)]
            d.line(points,DARK,6)
            p,q=points[26]
            d.ellipse((p-9,q-9,p+9,q+9),DARK)
        d.ellipse((x-13,y-13,x+13,y+13),DARK)
        return
    if kind=='cake':
        d.rounded_rectangle((152,289,288,344),9,DARK)
        d.line((152,323,288,323),accent,6)
        d.rectangle((146,351,294,359),DARK)
        for bx in (181,220,259):
            d.rectangle((bx-6,262,bx+6,285),DARK)
            d.polygon(((bx-5,255),(bx-7,245),(bx+2,230),(bx+8,246),(bx+4,255)),DARK)
        return
    if kind=='bot':
        d.pieslice((164,227,276,343),180,360,DARK)
        d.rounded_rectangle((153,280,287,344),8,DARK)
        d.rounded_rectangle((166,288,274,314),7,accent)
        d.rounded_rectangle((206,293,234,309),5,DARK)
        d.line((184,355,256,355),DARK,11)
        d.line((194,371,246,371),DARK,9)
        for bx in (154,275):
            d.rounded_rectangle((bx-11,289,bx+22,332),4,DARK)
        d.arc((176,239,264,324),202,260,accent,6)
        for xx in range(192,253,14):d.line((xx,325,xx,336),accent,5)
        return
    if kind=='fist':
        for i,yy in enumerate((257,236,240,253)):
            xx=156+i*34
            d.rounded_rectangle((xx,yy,xx+28,295),7,DARK)
        d.polygon([(156,302),(219,302),(219,324),(227,324),(227,302),
                   (286,302),(269,347),(185,347),(156,319)],DARK)
        d.polygon([(160,301),(198,301),(213,313),(184,323),(173,329)],DARK)
        d.rectangle((183,354,269,366),DARK)
        d.rectangle((194,372,259,380),DARK)
        return
    for a in (30,150,270):
        d.pieslice((x-82,y-82,x+82,y+82),a,a+60,DARK)
    for r,c in [(28,accent),(17,DARK)]:
        d.ellipse((x-r,y-r,x+r,y+r),c)


@lru_cache(None)
def panel(key,health=None):
    image=Image.new('RGB',(W,H),DARK)
    d=ImageDraw.Draw(image)
    top,title,perk,icon,accent,rows,place=CARDS[key]
    d.rectangle((0,0,6,H),accent)
    d.rectangle((7,0,W,106),accent)
    label(d,221,43,'FILTHY CASUALS',50,DARK,'ROCKEB.TTF')
    label(d,221,83,'P L A Y A B L E   R A C E S',23,DARK,'consolab.ttf')
    badge(d,icon,accent)
    label(d,222,508,top,68,CREAM,'impact.ttf')
    label(d,222,615,title,133,accent,'impact.ttf')
    label(d,222,728,perk,37,CREAM,'consolab.ttf')
    d.line((43,764,397,764),accent,3)
    if rows and isinstance(rows[0],str):
        for txt,yy in zip(rows,(825,906)):
            label(d,220,yy,txt,46,CREAM)
    elif rows:
        for yy,(title,points),c in zip((824,906),rows,(GREEN,RED)):
            label(d,49,yy,title,49,CREAM,align='lm',width=263)
            label(d,391,yy,points,52,c,'arialbd.ttf','rm')
    else:
        label(d,220,809,'HEALTH   /   HP',26,GREEN,'consolab.ttf')
        label(d,220,898,f'{health:.1f}',116,CREAM,'impact.ttf')
    label(d,220,990,place,29,accent,'consolab.ttf')
    d.line((42,1024,398,1024),accent,2)
    label(d,221,1062,'VR SIMULATOR   /   RIGHT EYE',23,CREAM,'consolab.ttf')
    arr=np.array(image,dtype='int16')
    rng=np.random.default_rng(668)
    arr+=rng.normal(0,4,(H,W,1)).astype('int16')
    arr[::4,7:]-=4
    return np.uint8(np.clip(arr,0,255)).tobytes()


def speak(m,at,part):
    with wave.open(str(VOICE/(part+'.wav')),'rb') as f:
        if f.getframerate()!=24000 or f.getnchannels()!=1:raise ValueError(part)
        mono=np.frombuffer(f.readframes(f.getnframes()),'<i2')/32768.
    speech=np.interp(np.arange(len(mono)*2)*.5,np.arange(len(mono)),mono)
    clear=level(excite(speech,78,11300),-16)
    band=level(excite(np.tanh(clear*5),300,3800),-16)
    voice=np.tanh((.87*clear+.13*band)*1.65)
    if part=='reply':
        t=axis(len(voice)/HZ)
        voice=excite(voice*(.68+.64*np.sin(TAU*t*49))+.15*np.roll(voice,859),230,4480)
    m.add(at,voice,-16.7,0,.085,m.voice)
    l,r=max(0,round((at-.18)*HZ)),min(len(m.bed),round((at+.25)*HZ)+len(voice))
    m.duck[l:r]=np.minimum(m.duck[l:r],1-.43*env(axis((r-l)/HZ),.18,.27))
    return len(voice)/HZ


def score(m,cuts):
    pos=0
    acts=[]
    for c in cuts:
        pos+=c.frames/FPS
        acts.append((pos,c.card))
    for i in range(math.ceil(m.dur/2)):
        k=(38,38,43,41,45,38,41,43,38,38,46,45)[i%12]
        at=2*i
        card=next(k for end,k in acts if end>at)
        if card in ('birth','tiny','party'):
            # A plucked bass and a little winding music box for the nursery.
            m.wire(at,k,1.52,-32,-.2,0,.83)
            t=axis(1.1)
            for j,p in enumerate((0,7,12,3) if i%2 else (12,7,3,7)):
                a=TAU*t*tone(k+24+p)
                chime=np.sin(a)+.14*np.sin(2.008*a)+.23*np.sin(4.1*a)*np.exp(-t*14.)
                m.add(at+j*.5,chime*np.exp(-t*5.2)*env(t,.003,.1),-37,j*.18-.3,.46)
            continue
        if card=='end':
            for j,p in enumerate((38,45,50)):
                m.wire(at+j*.047,p,2.01,-29,j*.3-.35,-.25)
            break
        m.hit(at,-28,53,.58)
        m.wire(at+.01,k,1.08,-25,-.28,-.59,1.72)
        m.wire(at+.76,k+7,.37,-30,.38,.2)
        m.wire(at+1,k+12,.76,-28,.27,-1.3)
        m.wire(at+1.75,k+10,.31,-33,-.52,.7)
        m.metal(at+.51,-42,.55,432)
        if card in ('mutant','ghoul-fight','bot'):
            for u in (.5,1.5):
                t=axis(.24)
                snare=m.noise(t,550,6500)*np.exp(-t*21)+.6*np.sin(TAU*187*t)*np.exp(-t*29)
                m.add(at+u,snare*env(t,.002,.051),-34,-.12,.24)
            m.hit(at+1.25,-34,63,.38)
    for i in range(0,math.ceil(m.dur),6):
        m.wind(i,6.35,-42)


def stamp(t):
    mm,ms=divmod(round(t*1000),60000)
    return f'00:{mm:02d}:{ms//1000:02d},{ms%1000:03d}'


def sound(cuts,script,base):
    dur=sum(c.frames for c in cuts)/FPS
    m=Mix(dur)
    captions=[]
    last=0
    for at,part in script:
        length=speak(m,at,part)
        if at+length>dur or last>at:raise ValueError(('Narration timing',part,at,last,dur))
        last=at+length
        words=('[Protectron] ' if part=='reply' else '')+LINES[part]
        lines=textwrap.wrap(words,41)
        # Split long cues at a natural sentence break when possible.
        chunks=[words]
        if len(lines)>2:
            breaks=[j+1 for j,c in enumerate(words) if c in '.?!,' and 14<j<len(words)-15]
            if not breaks:breaks=[j for j,c in enumerate(words) if c==' ']
            mid=min(breaks,key=lambda j:abs(j-len(words)/2))
            chunks=[words[:mid].strip(),words[mid:].strip()]
        start=at
        for index,phrase in enumerate(chunks):
            end=last if index else at+length*len(phrase)/len(words)
            captions.append(f'{len(captions)+1}\n{stamp(start)} --> {stamp(end)}\n'+textwrap.fill(phrase,41)+'\n')
            start=end
    base.with_suffix('.srt').write_text('\n'.join(captions),encoding='utf-8')
    score(m,cuts)
    pos=0
    for cut in cuts:
        if cut.card=='healing':
            t=axis(.028)
            for _ in range(38):
                m.add(m.rng.uniform(pos+.08,pos+cut.frames/FPS-.12),
                      m.noise(t,1110,7350)*np.exp(-t*224)*env(t,.0005,.01),
                      m.rng.uniform(-40,-31),m.rng.uniform(-.6,.6))
        if 'action' in cut.clip:
            meta=json.loads((SHOTS/(cut.clip+'.combat.json')).read_text())
            if meta['before']<=meta['after'] or not meta['combat']:raise ValueError(meta)
            raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(SHOTS/(cut.clip+'.mp4')),
               '-ss',str(cut.start/FPS),'-t',str(cut.frames/FPS),'-vn','-ac','2','-ar',str(HZ),'-f','f32le','-'])
            pair=np.frombuffer(raw,'<f4').reshape(-1,2)
            if len(pair)<cut.frames/FPS*HZ-960 or np.max(abs(pair))<.0002:raise ValueError('No game sound')
            gain=min(.64/np.max(abs(pair)),.07/(np.mean(pair**2)**.5))
            p=round(HZ*pos)
            target=m.bed[p:p+len(pair)]
            target+=pair[:len(target)]*gain*env(axis(len(target)/HZ),.015,.1)[:,None]
        pos+=cut.frames/FPS
    m.space()
    audio=m.voice+m.bed*m.duck[:,None]
    save_audio(base.with_suffix('.wav'),.96*np.tanh(audio*1.27)*env(axis(dur),.022,.38)[:,None],HZ)


def validate(cut):
    data=json.loads((SHOTS/(cut.clip+'.json')).read_text())
    frames=data['frames']
    if (data['eye']!='right' or data['transportVersion']!=2 or
        not data['source'].startswith('private simulator final compos') or
        (data['width'],data['height'],data['fps'],data['ffmpegExit'])!=(1032,1104,FPS,0) or
        data['encodedFrames']!=len(frames) or cut.start<0 or cut.frames<=0 or
        cut.start+cut.frames>len(frames) or any(f['projectionViews']!=2 or f['layers']<1 for f in frames)):
        raise ValueError(('Missing final eye',cut))


def render(cuts,script,name):
    for cut in cuts:validate(cut)
    base=WORK/name
    try:
        sound(cuts,script,base)
        encode(cuts,base)
    finally:
        for ext in ('.srt','.wav','.mp4'):
            base.with_suffix(ext).unlink(missing_ok=True)


def encode(cuts,base):
    samples=json.loads((SHOTS/'glow.health.json').read_text())['samples']
    target=base.with_suffix('.mp4')
    n=len(cuts)
    cmd=['ffmpeg','-nostdin','-v','error','-y']
    graph=''
    for i,c in enumerate(cuts):
        cmd+=['-threads','2','-i',str(SHOTS/(c.clip+'.mp4'))]
        graph+=f'[{i}:v]trim=start_frame={c.start}:end_frame={c.start+c.frames},setpts=PTS-STARTPTS,setsar=1[v{i}];'
    graph+=''.join(f'[v{i}]' for i in range(n))+f'concat=n={n}:v=1:a=0[eye];'
    graph+=f'[{n}:v]format=yuv420p[margin];[eye][margin]hstack=inputs=2:shortest=1[out]'
    cmd+=['-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0',
          '-i',str(base.with_suffix('.wav')),'-i',str(base.with_suffix('.srt')),
          '-filter_complex',graph,'-map','[out]','-map',f'{n+1}:a','-map',f'{n+2}:s',
          '-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','0',
          '-c:v','libx264','-preset','veryfast','-threads','6','-crf','16','-pix_fmt','yuv420p',
          '-c:a','aac','-b:a','224k','-movflags','+faststart','-metadata','title=Filthy Casuals | Playable Races',
          '-metadata','comment=Private TTWVR 1.3h2 simulator. Full composed right eye. Generated narration.',str(target)]
    try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
            for cut in cuts:
                for index in range(cut.start,cut.start+cut.frames):
                    value=None
                    if cut.card=='healing':
                        value=round(next((hp for ts,hp in reversed(samples) if ts<=index/FPS),samples[0][1]),1)
                    encoder.stdin.write(panel(cut.card,value))
            encoder.stdin.close()
            if encoder.wait():raise RuntimeError('Encoder failed')
        got=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                                     'stream=nb_frames','-of','csv=p=0',str(target)])
        if int(got)!=sum(c.frames for c in cuts):raise RuntimeError(('Length',got))
        target.replace(OUT/target.name)
        print(OUT/target.name)
    finally:
        base.with_suffix('.wav').unlink(missing_ok=True)
        target.unlink(missing_ok=True)


def preview():
    render([Cut('spring-ghoul',8,180,'ghoul'),Cut('glow',0,180,'healing')],
           [(.16,'anything'),(2.14,'special'),(6.22,'hp')],'FC-Glow-Getter-Preview')


def duo():
    render([Cut('big-guy',8,165,'mutant'),Cut('mutant-action',0,135,'mutant'),
            Cut('nova-claws',4,165,'bot'),Cut('bot-action',0,165,'bot')],
           [(.16,'muscle'),(10.14,'steel'),(17.48,'reply')],'FC-Mutant-and-Protectron')


if __name__=='__main__':
    if '--duo' in sys.argv:duo()
    else:preview()

