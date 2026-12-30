"""Coyote Run theme. Render an original low baritone guitar, hand drum and
brush track with a short spring echo. The game track stays in stereo.
"""
import subprocess,wave
from functools import lru_cache
import numpy as np
R=48000

def score(seconds):
    rng=np.random.default_rng(1713)
    tune=np.zeros((round(seconds*R),2),dtype='f')
    def note(t,y,g=.8,pan=0):
        a=round(t*R)
        b=min(a+len(y),len(tune))
        if b<=a:return
        tune[a:b,0]+=y[:b-a]*g*np.sqrt(.5-pan*.49)
        tune[a:b,1]+=y[:b-a]*g*np.sqrt(.5+pan*.49)
    @lru_cache(None)
    def drum(hz,lo=.22):
        t=np.arange(round(R*1.17))/R
        u=np.minimum(1,1180*t)
        skin=sum(np.sin((hz*j*t+hz*.62*j*.031*(1-np.exp(-t/.031)))*2*np.pi)*a*np.exp(-t/d)
                 for j,a,d in [(1,.9,lo),(1.59,.28,.1),(2.17,.27,.06),(4.5,.15,.024)])
        tap=rng.normal(0,.42,t.size)*np.exp(-t/.016)
        return np.tanh((tap+skin)*1.33)*u
    @lru_cache(None)
    def guitar(key,damp):
        freq=440*2**((key-69)/12)
        t=np.arange(round(R*min(4.5,5*damp)))/R
        # Imperfect strings, a very slight pitch drop as tension settles.
        out=np.zeros_like(t)
        for k in range(1, min(17,round(9200/freq))):
            ph=.14*np.sin(.512*k)
            w=(freq*np.pi*2)*k*(1+(.000086*k**1.7))
            vib=.0043*np.sin(25*t)*np.minimum(t,1)
            string=w*(t+.00087*(1-np.exp(-t/.017)))+k*vib+ph
            out+=.77*(np.sin(1.1*k)+np.sin(.54*k))/k**.86*np.sin(string)*np.exp(-t*(1+.53*k)/damp)
        out+=np.exp(-t/.014)*rng.normal(0,.142,len(t))
        out=np.tanh(out)*np.minimum(t*625,1)
        return out+.13*np.roll(out,528)+.085*np.roll(out,1872)
    def pick(t,key,damp=.88,g=.18,pan=-.38):
        note(t,guitar(key,damp),g,pan)
        note(t+.369,guitar(key,damp),g*.31,-pan*.92)
        note(t+.724,guitar(key,damp),g*.105,pan)
    def brush(t,g,pan,broad=False):
        u=np.arange(round(.53*R))/R
        w=rng.standard_normal(len(u))
        if broad:w=np.convolve(w,np.ones(6)/2.4,'same')
        else:w-=np.roll(w,5)
        note(t,w*np.exp(-u/(.063 if broad else .026))*np.minimum(1,u*1600),g,pan)
    def rumble(t):
        v=np.arange(round(R*2.4))/R
        y=np.sin(2*np.pi*(41*v+.52*np.exp(-v/.187)))*np.exp(-v/.66)*np.minimum(1,v*65)
        note(t,y,.32)
    # 120 bpm. Thin the arrangement under the field reports and the latch.
    total=int(seconds/2)
    for bar in range(total):
        t=2*bar
        if bar==total-1:
            note(t,drum(61),.36)
            rumble(t)
            pick(t,38,1.07,.31)
            pick(t+.04,45,1.03,.16,.42)
            pick(t+.094,62,1.53,.23)
            continue
        root=(38,38,36,33,38,41,43,33)[bar%8]
        loud=.55 if bar in (0,1,9,10,11,19) else (.87 if bar<12 else 1.06)
        if bar%4==0:rumble(t)
        note(t,drum(57),.36*loud)
        note(t+.756,drum(87),.165*loud,-.22)
        if bar%2==1 or bar>=12:
            note(t+1.49,drum(70),.27*loud,.21)
            pick(t+1.51,root+7,.29,.12*loud,.29)
        pick(t,root,.92,.205*loud,-.12)
        pick(t+.503,root+12,.26,.094*loud,.36)
        if bar not in (0,1,9,19):
            note(t+1,drum(165,.098),.14*loud,.28)
            brush(t+1,.092*loud,.22,True)
            brush(t+1.021,.057*loud,-.43,True)
            for j in range(8):
                if j%2==0 and bar<13:continue
                brush(t+.25*j+rng.uniform(.002,.011),(.018 if j%2==0 else .031)*loud,-.52)
    motif=[(0,50,.94),(.26,53,.76),(.75,57,1.3),(1.75,53,.73),(2,50,.94),(3.25,48,.5),(3.5,50,.86)]
    for t in (0,6,14,24,32,40):
        for dt,k,damp in motif:
            if t+dt>=seconds-2:break
            if t==14 and dt<1.5:continue
            pick(t+dt,k+(12 if t==32 else 0),damp,.142 if t in (0,32) else .1,.42)
    return tune

def mix(shots,cuts,dest):
    total=sum(s.length for s in cuts)
    music=score(total)
    game=np.zeros_like(music)
    t=0
    for s in cuts:
        out=subprocess.run(['ffmpeg','-loglevel','error','-ss',str(s.start),'-i',str(shots/(s.file+'.mp4')),
            '-t',str(s.length),'-vn','-ar',str(R),'-ac','2','-f','f32le','-'],capture_output=True)
        n=round(R*t)
        if out.stdout:
            data=np.frombuffer(out.stdout,dtype='<f4').reshape(-1,2)[:round(R*s.length)]
            peak=np.max(np.abs(data))
            if peak>.00001:
                fade=np.minimum(1,np.arange(len(data)) / 1500)
                game[n:n+len(data)]=data*(fade*fade[::-1])[:,None]*(.69/peak)
                print(s.file,'game track',round(20*np.log10(peak),1),'dBFS')
        elif s.file not in ('shelf','tally','embedded','range','hero','counter','sign'):
            raise ValueError((s.file,'Missing audio',out.stderr))
        t+=s.length
    y=(music+game*1.19)
    t=np.arange(len(y))/R
    y=(.87*np.tanh(y*1.16)*np.maximum(0,np.minimum(1,(total-t)/1.15))[:,None])
    with wave.open(str(dest),'wb') as wav:
        wav.setparams((2,2,R,0,'NONE','NONE'))
        wav.writeframes((y*32767).astype('<i2').tobytes())
