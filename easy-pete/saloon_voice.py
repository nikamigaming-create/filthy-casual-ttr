"""Mix the authored studio take into nine in-engine performances and LIP tracks."""
import hashlib,subprocess,wave
from pathlib import Path
import numpy as np
from dialogue import ROOT,VOICE,MATCH,build,stem
from voice import knock,lip,rate

studio=ROOT/'outputs/EZ-PZ-Studio.flac'
out=ROOT/'build/saloon/robot'
preview=ROOT/'outputs/EZ-PZ-Voice.m4a'
# Source time, delivery curve, then viseme peaks in the unprocessed studio take.
# IV = 1, AE = 5, Oh = 6, ee = 11. Forced bilabial closures on Pete and baby.
takes=[
(.026,1.56,[.90,.965,.877,.914,.852],
 [(.17,1),(.33,2),(.53,5),(.79,2),(.91,5),(1.055,2),(1.25,11)]),
(1.677,3.31,[.894,.915,.868,.958,.922,.835],
 [(1.81,1),(1.98,9),(2.12,6),(2.245,11),(2.32,2),(2.42,4),(2.52,8),(2.63,1),(2.82,2),(2.98,11),(3.12,4)]),
(3.54,9.17,[.895,.949,.853,.895,.883,.908,.929,.864,.87,.88,.795],
 [(3.73,1),(3.93,2),(4.024,1),(4.15,2),(4.29,5),(4.56,6),(4.79,8),(5.04,1),(5.16,2),
 (5.65,6),(5.78,2),(5.971,5),(6.14,4),(6.27,5),(6.365,4),(6.76,1),(7.02,6),(7.18,5),(7.4,4),(7.51,8),
 (7.925,1),(8.156,1),(8.389,1),(8.712,1)]),
(9.237,11.36,[.875,.939,.881,.85,.919,.85,.81],
 [(9.285,2),(9.414,5),(9.524,2),(9.677,1),(9.84,8),(10.095,5),(10.235,11),
 (10.301,2),(10.395,1),(10.54,6),(10.814,5),(10.96,1),(11.093,8)]),
(11.815,13.115,[.87,.889,.961,.87],
 [(12.035,6),(12.16,5),(12.325,1),(12.45,2),(12.705,5),(12.84,4)]),
(13.325,15.992,[.886,.91,.95,.889,.858],
 [(13.57,1),(13.735,2),(13.924,5),(14.04,8),(14.143,11),(14.78,1),(14.885,2),(15.046,5),(15.231,6),(15.424,1),(15.574,11)]),
(16.662,18.136,[.85,.952,.882,.833],
 [(16.922,5),(17.023,11),(17.103,1),(17.236,4),(17.464,6),(17.692,4)]),
(18.623,20.577,[.85,.953,.856,.865],
 [(18.95,5),(19.245,1),(19.46,2),(19.64,11),(19.828,2),(20.022,5),(20.229,8)]),
(20.81,22.079,[.929,.942,.975,.95],
 [(20.954,2),(21.028,1),(21.147,8),(21.284,6),(21.46,5),(21.634,4),(21.776,11)])]

def master():
    if hashlib.sha256(studio.read_bytes()).hexdigest()!='c06ab8a6e2490b47c5abb070b1b3663afcf8aa6ba692f666b9fcc57f4018e0ce':
        raise ValueError('Re-time cues for this source before mixing')
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(studio),
        '-f','f32le','-ar',str(rate),'-ac','1','-']),dtype='<f4').astype(float)

def colour(x):
    # Saturate the low mids more than the consonants. A short, asymmetric
    # band of reflections gives a hollow cabinet sound without an echo tail.
    x=x/(np.percentile(abs(x),97)+.0001)
    freq=np.fft.rfftfreq(len(x),1/rate)
    def eq(x,shape):
        return np.fft.irfft(np.fft.rfft(x)*np.interp(freq,*zip(*shape)),len(x))
    x=eq(x,[(0,0),(49,0),(88,.88),(148,1.26),(325,.85),(685,1.03),
            (998,1.47),(1245,.94),(1700,1.14),(3000,1.24),(5350,1.08),(9600,.4),(12000,0)])
    growl=eq(x,[(0,0),(80,1),(700,1),(1320,0)])
    plate=.63*x+.25*np.tanh(2.55*x)+.145*np.tanh(3.9*growl)
    t=np.arange(len(plate))/rate
    y=plate*(.92+.131*np.sin(2*np.pi*56*t)+.051*np.sin(2*np.pi*143*t))
    for lag,gain in [(.00463,.224),(.008417,-.086),(.00926,.136),(.01389,.061),(.0195,-.051)]:
        d=round(rate*lag)
        y[d:]+=plate[:-d]*gain
    y=eq(np.tanh(1.41*y),[(0,0),(75,.81),(168,1.02),(615,.849),(1190,1.1),(2050,1.15),
                         (3250,1.29),(5750,1),(8900,.64),(10800,0)])
    return y*.925/np.max(abs(y))

def render(data,i):
    start,end,pitch,peaks=takes[i]
    idx=np.arange(round(rate*start),round(rate*end))
    clock=np.cumsum(1/(rate*np.interp(idx,np.linspace(idx[0],idx[-1],len(pitch)),pitch)))
    t=np.arange(0,clock[-1],1/rate)
    raw=np.interp(t,clock,data[idx])
    raw*=np.clip(np.minimum(t,t[-1]-t)/.022,0,1)
    raw=colour(raw)
    shift=.07
    def at(source):return float(np.interp(source*rate,idx,clock))+shift
    cues=[]
    for j,(sec,pose) in enumerate(peaks):
        c=at(sec)
        wide=i==2 and sec>=7.8
        opening=.081 if wide else .059 if pose==2 else .078
        a=c-opening
        b=c+opening
        if j and not wide:a=max(a,(at(peaks[j-1][0])+c)/2)
        if j+1<len(peaks) and not wide:b=min(b,(at(peaks[j+1][0])+c)/2)
        cues.append((a,b,pose,1.))
        if wide:
            cues.extend([(a,b,28,.82),(a,b,29,.82)])
    mix=np.r_[np.zeros(round(rate*shift)),raw,np.zeros(round(rate*.29))]
    if i==1:
        if len(raw)/rate+shift>=2.10:raise ValueError('Pete line too long')
        mix=np.pad(mix,(0,round(3.22*rate)-len(mix)))
        for t,second in [(2.13,False),(2.533,True)]:
            d=round(t*rate)
            pulse=knock(second)[0]
            mix[d:d+len(pulse)]+=.96*pulse
    return mix,cues

def main():
    data=master()
    folder=out/VOICE
    folder.mkdir(parents=True,exist_ok=True)
    samples=[]
    for i in range(len(MATCH)):
        audio,cues=render(data,i)
        prefix=folder/stem(i)
        prefix.with_suffix('.lip').write_bytes(lip(audio,cues))
        level=min(.60,.125/max(np.sqrt(np.mean(audio**2)),.001))
        samples.extend([audio*level,np.zeros(1440)])
        subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(rate),'-ac','1','-i','pipe:0',
            '-c:a','libvorbis','-q:a','6',str(prefix.with_suffix('.ogg'))],check=True,input=(audio*level).astype('<f4').tobytes())
        print(stem(i),round(len(audio)/rate,3),'s',round(level,3))
    build(out,MATCH)
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(rate),'-ac','1','-i','pipe:0',
        '-af','volume=1.52','-c:a','aac','-b:a','132k','-movflags','+faststart',str(preview)],
        input=np.concatenate(samples).astype('<f4').tobytes(),check=True)

if __name__=='__main__':main()
