"""Dust on the Dial. Original instrumental for the private right-eye cut."""
from pathlib import Path
import numpy as np
import wave
R=44100
beat=.56
mix=np.zeros((int(56*R),2),np.float32)
rng=np.random.default_rng(73)
def play(at,duration,sound,note,gain,pan=0):
    start=int(R*max(0,at*beat))
    t=np.arange(min(len(mix)-start,int(duration*beat*R)))/R
    if not len(t):return
    f=440*2**((note-69)/12)
    s=np.sin
    p=2*np.pi*f
    noise=rng.standard_normal(len(t))
    if sound=='brush':
        v=np.diff(noise,prepend=0)*.24*np.exp(-t*24)+noise*.36*np.exp(-t*35)+s(1190*t)*np.exp(-t*42)*.45
    elif sound=='tap':
        v=np.diff(noise,prepend=0)*.17*np.exp(-t*66)
    elif sound=='kick':
        v=s(293*t+6*(1-np.exp(-60*t)))*np.exp(-12*t)
    elif sound=='bass':
        ph=p*(t+.00065*(1-np.exp(-40*t)))
        v=(s(ph)+.38*s(2*ph)+.17*s(3*ph)*np.exp(-6*t))*np.exp(-3.8*t)
    else:
        lead=sound=='lead'
        ph=p*(t-.0011*(1-np.exp(-48*t))+(.00011 if lead else .000035)*s(31*t)*np.minimum(t*3,1))
        v=sum(a*s(ph*k*(1+k*k*.000033)+.1*k)*np.exp(-(1.7+k*.78)*t) for k,a in enumerate([0,.85,.46,.18,.095,.13,.045,.02]) if k)
        v+=.09*noise*np.exp(-230*t)
        if lead:v*=1+.16*s(27*t)
    v*=gain*np.minimum(1,t*350)*np.minimum(1,(t[-1]-t)*60)
    mix[start:start+len(t)]+=v[:,None]*np.sqrt([1-pan,1+pan])
chords={'a':(33,52,57,60,64),'f':(29,53,57,60,65),'g':(31,50,55,59,62),'e':(28,52,56,59,64),'c':(36,52,55,60,64),'d':(38,53,57,62,65)}
tune=[
 [76,0,72,69,0,0,67,69],[72,0,0,0,69,0,65,0],[67,0,71,74,0,0,72,71],[68,0,0,0,64,0,0,0],
 [69,0,0,72,76,0,0,0],[79,0,76,0,72,0,0,0],[77,0,0,76,74,0,72,0],[71,0,0,0,68,0,71,0]]
for bar,key in enumerate('afgeacdeafgeacde'+'fcgdafea'+'a'):
    at=bar*4
    root,*ch=chords[key]
    last=bar==24
    for i in ([0] if last else [0,2]):
        play(at+i,2,'bass',root+(7 if i else 0),.29)
        if bar>=2:play(at+i,.75,'kick',0,.21)
    if last:
        for j,n in enumerate(ch+[69]):play(at+.055*j,3.7,'lead',n,.16,.12)
        break
    for j,idx in enumerate([0,2,1,3,0,1,3,2]):
        t=at+j*.5+(j%2)*.055+rng.uniform(0,.017)
        play(t,1.1,'guitar',ch[idx],.088 if j%2 else .125,-.43)
        if 1<bar<23:play(t,.3,'tap',0,.10 if j%2 else .15,.4)
    if bar>1:
        for i in [1,3]:play(at+i+.018,.7,'brush',0,.16,-.15)
    if bar>=8:
        for i in [1,3]:
            for j,n in enumerate(ch):play(at+i+.013*j,.38,'guitar',n,.05,.55)
    melody=tune[bar%8] if bar<16 else [[77,0,76,72,69,0,0,0],[67,0,64,0,60,0,0,0],[62,0,67,0,71,0,74,0],[77,0,0,0,74,0,72,0],[76,0,72,69,0,0,67,69],[72,0,0,0,69,0,65,0],[64,0,68,0,71,0,68,0],[69,0,0,0,0,0,0,0]][bar-16]
    for j,n in enumerate(melody):
        if n:play(at+j*.5+.04*(j%2),1.87,'lead',n-(12 if 4<=bar<8 else 0),.226,.23)
for delay,g in [(.067,.093),(.123,.062),(.42,.155),(.84,.06)]:
    k=int(delay*R)
    mix[k:]+=g*mix[:-k,::-1].copy()
mix[-R:]*=np.linspace(1,0,R)[:,None]
mix=np.tanh(1.35*mix)
with wave.open(str(Path(__file__).resolve().parents[1]/'outputs/FC-Dust-on-the-Dial.wav'),'wb') as w:
    w.setparams((2,2,R,0,'NONE','NONE'))
    w.writeframes((mix*29000).astype('<i2').tobytes())
