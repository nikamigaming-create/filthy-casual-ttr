"""Time the new robot responses and author FNV FaceGen speech tracks.

Use the installed Microsoft Mark voice via speak.ps1. No extracted game audio.
"""
from pathlib import Path
import re
import struct
import subprocess
import wave
import numpy as np
from dialogue import ROOT, BUILD, VOICE, stem, build

work=ROOT/'work/easy-pete'
rate=24000
# Microsoft SAPI mouth class -> Gamebryo speech target. Multiple simultaneous
# phone cues are blended. Bilabials shut the grille for the stop consonants.
targets=[None,6,1,11,6,10,5,12,11,1,11,8,0,13,10,4,3,14,7,4,9,2]

def source(name):
    with wave.open(str(work/(name+'.wav'))) as f:
        fs=f.getframerate()
        if fs!=22050 or f.getnchannels()!=1 or f.getsampwidth()!=2:
            raise ValueError('Expected the Mark desktop PCM rendering')
        data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')/32768
    cues=np.loadtxt(work/(name+'.vis'),delimiter=',')
    # The voice reports positions on its 16 kHz clock in 100 ns units.
    cues[:,0]*=16000/(fs*1e7)
    cues[:,1]/=1e7
    return data,fs,cues

def phrase(name,starts,ends,pitches,level=1.):
    src,fs,vis=source(name)
    indices=np.arange(round(starts*fs),round(ends*fs))
    # Continuous changes in pitch and rate. Remap every cue with the same clock.
    speed=np.interp(indices,np.linspace(indices[0],indices[-1],len(pitches)),pitches)
    dest_time=np.cumsum(1/(fs*speed))
    time=np.arange(0,dest_time[-1],1/rate)
    samples=np.interp(time,dest_time,src[indices])
    samples*=np.clip(np.minimum(time,time[-1]-time)/.012,0,1)
    samples*=level*.78/max(.01,np.max(abs(samples)))
    keys=[]
    for pos,span,key in vis:
        if not starts<=pos<ends or not key:continue
        a,b=np.interp([pos*fs,(pos+span)*fs],indices,dest_time)
        keys.append((a,b,targets[int(key)],1.))
    return samples,keys

def pause(length):
    return np.zeros(round(length*rate)),[]

def knock(second=False):
    # Short felt-damped hollow barrel impact with a slight change in pitch.
    rng=np.random.default_rng(41 if second else 40)
    t=np.arange(round(rate*.365))/rate
    sound=rng.normal(0,.177,len(t))*np.exp(-t/.004)
    for hz,amp,fall in ((163,.38,23),(269,.29,16),(401,.16,26),(736,.16,13),
                        (1131,.12,26),(1661,.082,36),(2691,.046,42),(4116,.037,61)):
        f=hz*(1.039 if second else 1)
        sound+=amp*np.sin(2*np.pi*(t*f+.03*np.exp(-t/.0028)))*np.exp(-fall*t)
    return sound*np.minimum(t*7000,1)*np.minimum((t[-1]-t)*100,1)*(.755 if second else .81),[]

def chuckle():
    out=[]
    # Let the laugh rise, accelerate, then trail off. Treat each breath as
    # a separate open jaw and smile, preserving the initial aspirated sound.
    for i,(start,end,pitch,level,gap) in enumerate((
            (.102,.355,1.29,.88,.014),(.581,.838,1.49,1.,.022),
            (1.046,1.31,1.27,.9,.012),(.581,.883,1.02,.75,.05),
            (1.046,1.34,.90,.47,.02))):
        clip,_=phrase('laugh',start,end,[pitch*.94,pitch*1.06,pitch*.90,pitch*.72],level)
        t=len(clip)/rate
        out.append((clip,[(.018,t*.6,1,1.),(.044,t*.81,5,.47),(.01,t*.84,28,.6),(.01,t*.84,29,.6)]))
        out.append(pause(gap))
    return out

def lines():
    yield [phrase('return',.018,.86,[1.08,1.15,1.03,.9]),pause(.07),
           phrase('return',1.18,1.67,[1.18,1.06,.81])]
    forty=phrase('forty',.018,1.765,[1.04,1.14,1.12,.97,.94,1.07,.88,.81])
    yield [forty,pause(2.13-.075-len(forty[0])/rate),knock(),pause(.038),knock(True),pause(.18)]
    yield [phrase('plan',.016,1.43,[.91,1.03,1.14,1.02,.98]),pause(.18),
           phrase('cards',.02,1.36,[.98,1.13,1.,.92,.9]),pause(.12),
           phrase('company',.02,.87,[1.1,1.18,1.01,.82]),pause(.14),*chuckle()]
    yield [phrase('metal',.02,1.8,[1.1,.96,.99,.87,1.07,1.04,.89,.81])]

def resonator(x):
    # A parallel metal resonator and a quiet ring modulator keep consonants clear.
    t=np.arange(len(x))/rate
    r=np.zeros_like(x)
    for delay,level in [(.0051,.23),(.0102,-.14),(.0153,.09),(.031,.11),(.043,-.06)]:
        d=round(rate*delay)
        r[d:]+=x[:-d]*level
    y=x*(.9+.2*np.cos(2*np.pi*58*t))+r
    y=np.tanh(1.95*y)
    f=np.fft.rfftfreq(len(y),1/rate)
    eq=np.interp(f,[0,67,136,370,1850,3700,6400,9000,12000],[0,.06,1.03,.8,1.35,1.5,.91,.12,0])
    y=np.fft.irfft(np.fft.rfft(y)*eq,len(y))
    return y*(.91/np.max(abs(y)))

def lip(samples,cues):
    # Calibrated from the actual native jaw and the matching WASAPI waveforms.
    # The system begins evaluating phonemes before audible speech, and a 30 Hz
    # source drifts by a half-second over the longer Strip reply on this host.
    hz,preroll=25.1,.205
    n=round((len(samples)/rate+preroll)*hz)+4
    time=np.arange(n)/hz-preroll
    keys=np.zeros((n,33),dtype='<f4')
    for start,end,index,weight in cues:
        distance=np.maximum(start+.028-time,time-end+.029)
        keys[:,index]=np.maximum(keys[:,index],weight*np.clip(1-distance/.066,0,1))
    # Reconcile viseme motion with the acoustic envelope, including pauses.
    energy=np.array([np.mean(abs(samples[max(0,i-440):i+440])) if 0<i<len(samples) else 0
                     for i in np.rint(time*rate).astype(int)])
    power=np.clip((energy-.004)/.105,0,1)
    keys[:,:16]*=np.clip(power[:,None]*1.8,0,1)
    # No jaw movement for non-vocal sounds at the end of the line.
    speech=time<max(b for _,b,_,_ in cues)+.075
    keys[:,0]=np.maximum(keys[:,0],power*.55*(1-keys[:,2])*speech)
    keys[:,:16]/=np.maximum(1,np.sum(keys[:,:16],axis=1)[:,None]/1.25)
    raw=struct.pack('<Ii',n,0)+keys.tobytes()
    encoded=re.sub(b'\0+',lambda m:struct.pack('<BH',0,len(m[0])),raw)
    return struct.pack('<III',1,len(raw)+16,1)+encoded

def main():
    folder=BUILD/VOICE
    folder.mkdir(parents=True,exist_ok=True)
    for i,sections in enumerate(lines()):
        waves=[]
        cues=[]
        at=0
        for samples,events in [pause(.075),*sections,pause(.31)]:
            waves.append(samples)
            cues.extend((a+at,b+at,t,v) for a,b,t,v in events)
            at+=len(samples)/rate
        voice=resonator(np.concatenate(waves))
        dest=folder/stem(i)
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','f32le','-ar',str(rate),'-ac','1',
            '-i','pipe:0','-c:a','libvorbis','-q:a','5',str(dest.with_suffix('.ogg'))],
            # Match the original prospector's level on the porch. Bake the
            # mix into the asset so ordinary players hear the same balance.
            input=(voice*.49).astype('<f4').tobytes(),check=True)
        dest.with_suffix('.lip').write_bytes(lip(voice,cues))
        print(stem(i),round(at,3),'seconds',len(cues),'cues')
    build()

if __name__=='__main__':
    main()
