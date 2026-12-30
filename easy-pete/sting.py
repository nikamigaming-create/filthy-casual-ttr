"""Original two-bar sound logo. A plucked slide, a glint at the wink and a boot heel."""
from pathlib import Path
import wave
import numpy as np

rate=48000
n=78*rate//30
pi=np.pi

def score():
    rng=np.random.default_rng(501)
    out=np.zeros((n,2))
    def put(offset,voice,gain,pan=0):
        j=round(offset*rate)
        sample=voice[:n-j]*gain
        out[j:j+len(sample)]+=sample[:,None]*np.array([1-pan,1+pan])
    def string(start,note,amp,fall,pan,slide=0,bright=.9):
        t=np.arange(round(1.6*rate))/rate
        f=440*2**((note-69)/12)
        # Short fret slide with a slight attack bend and damped wound overtones.
        freq=f*2**((slide*np.exp(-t*35)+.08*np.exp(-t*21)+.026*np.sin(t*29))/12)
        p=np.cumsum(freq)*2*pi/rate
        sig=np.zeros_like(t)
        pos=rng.uniform(.21,.29)
        for k in range(1,15):
            horn=bright*np.sin(pi*k*pos)/k**.96
            sig+=horn*np.sin(p*k*(1+.000028*k*k)+.023*k)*np.exp(-t*(fall+.55*k))
        sig+=.122*np.exp(-t*167)*rng.normal(0,1,len(t))
        sig*=1-np.exp(-780*t)
        put(start,sig,amp,pan)
    def heel(start,gain):
        t=np.arange(14400)/rate
        sig=np.sin(2*pi*(62*t-1.75*np.exp(-32*t)))*np.exp(-19*t)
        sig+=.23*rng.normal(0,1,len(t))*np.exp(-115*t)
        put(start,sig,gain,-.08)
    for a,g in ((0,.45),(.51,.31),(1.52,.43),(1.835,.49)):
        heel(a,g)
    for start,notes,level in ((.015,(38,45,50,54,57),.33),(.49,(33,45,49,55,57),.23),
                             (1.52,(33,40,49,52),.21),(1.835,(38,45,50,54,59,62),.33)):
        for j,note in enumerate(notes):
            string(start+.013*j,note,level,5.12 if start<1.7 else 3.4,-.22+j*.052)
    for start,note,fall,amp,dip in ((.107,57,7,.56,-3.2),(.28,62,7,.57,0),(.5,66,6,.63,.84),
                       (.708,69,5,.56,-1.9),(1.276,71,8,.37,-2.1),(1.397,69,7,.34,0),
                       (1.515,66,6,.54,.61),(1.676,64,8,.44,.21),(1.864,62,3.4,.58,1.8)):
        string(start,note,amp,fall,.12,dip,1.09)
    t=np.arange(round(.67*rate))/rate
    for i,(hz,amp) in enumerate(((1450,.29),(2280,.14),(3627,.064),(5251,.045))):
        bell=np.sin(2*pi*hz*t)*np.exp(-t*(6+i*4))*np.minimum(1,t/.0012)
        put(1.027,bell,amp,.27)
    for offset,hz in ((.784,529),(1.755,461)):
        click=(.17*rng.normal(0,1,len(t))+.19*np.sin(2*pi*hz*t))*np.exp(-109*t)
        put(offset,click,.82,.31)
    dry=out.copy()
    for t,g in ((.065,.133),(.112,.081),(.141,.062),(.21,.033)):
        k=round(rate*t)
        out[k:]+=dry[:-k,::-1]*g
    out=np.tanh(out*1.08)
    out*=np.clip((n-np.arange(n))[:,None]/(rate*.146),0,1)
    return out*.51/np.max(abs(out))

def create(path):
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,rate,0,'NONE','NONE'))
        w.writeframes(np.rint(score()*32767).astype('<i2').tobytes())

if __name__=='__main__':
    create(Path(__file__).resolve().parents[1]/'work/easy-pete/sting.wav')
