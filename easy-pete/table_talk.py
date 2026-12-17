"""Original pool-only exchanges. No tutorial topics or changes to NPCs."""
from pathlib import Path
import struct, subprocess
import numpy as np

import dialogue as d
from voice import rate,lip

PLUGIN='FCSaloonNine.esp'
OUT=d.ROOT/'build/saloon/pool'
SUNNY=0x104E84
CHET=0x104C78
# Source master start, end, spoken text, then viseme centers in master seconds.
# 2 closes the lips, 6 rounds them, 5 opens the jaw, 11 stretches the smile.
SUN=[
 (.525,2.153,"Rack 'em, Pete. I'll break.",[(.66,5),(.84,1),(.99,2),(1.15,11),(1.32,4),(1.59,1),(1.693,2),(1.80,9),(1.92,5),(2.02,4)]),
 (3.17,4.561,'I call it a good start.',[(3.30,1),(3.48,6),(3.62,4),(3.73,1),(3.868,7),(4.08,4),(4.21,5),(4.35,9)]),
 (5.09,6.81,'How much of you is still Pete?',[(5.245,5),(5.36,2),(5.455,7),(5.59,3),(5.73,6),(5.856,1),(5.98,4),(6.225,1),(6.37,2),(6.48,11),(6.625,4)]),
 (7.55,9.26,'And sixty percent hot air!',[(7.724,5),(7.836,4),(7.935,1),(8.047,11),(8.155,2),(8.22,9),(8.38,1),(8.55,4),(8.72,5),(8.885,1),(9.04,9)]),
 (9.874,11.36,'You counting angles again?',[(10.0,6),(10.16,5),(10.32,4),(10.49,5),(10.64,1),(10.76,4),(10.895,1),(11.026,5),(11.145,4)]),
 (11.815,13.265,'So what happens if you win?',[(11.963,6),(12.119,1),(12.25,5),(12.35,2),(12.428,1),(12.515,4),(12.62,3),(12.742,6),(12.894,1),(13.096,4)]),
 (13.953,16.72,'With two caps? Good luck with that!',[(14.13,1),(14.251,4),(14.42,6),(14.706,5),(14.825,2),(14.98,4),(15.844,7),(15.977,4),(16.098,5),(16.228,1),(16.35,5),(16.524,4)]),
 (17.28,17.89,'Ha!',[(17.473,5),(17.585,5),(17.61,28),(17.61,29)]),
 (18.51,19.54,'Nice shot.',[(18.652,1),(18.782,5),(18.942,4),(19.053,6),(19.19,4)]),
 (19.774,20.816,'Good game, Pete.',[(19.935,7),(20.08,5),(20.23,2),(20.346,2),(20.48,11),(20.618,4)]),
 (21.169,21.985,"You're on.",[(21.33,6),(21.47,9),(21.585,5),(21.76,4)]),
]
SHOP=[
 (0,2.982,"I run a general store. I don't generally lose.",[(.069,1),(.16,9),(.231,7),(.345,4),(.51,1),(.652,4),(.797,6),(.918,9),(1.11,1),(1.277,6),(1.397,4),(1.585,1),(1.726,4),(1.878,11),(2.024,4),(2.235,6),(2.466,6),(2.676,4)]),
 (3.558,6.51,"Hey! You nick that felt, you're buying it.",[(3.83,5),(4.072,11),(4.303,6),(4.435,1),(4.608,4),(4.75,5),(4.887,3),(5.025,1),(5.22,4),(5.389,6),(5.586,2),(5.721,5),(5.917,1),(6.092,4)]),
 (6.715,8.09,"Well, look at that.",[(6.957,6),(7.078,1),(7.192,4),(7.337,7),(7.482,1),(7.59,4),(7.733,5),(7.886,4)]),
 (8.527,10.277,"Always happy to do business.",[(8.722,5),(8.857,11),(8.985,5),(9.066,2),(9.144,11),(9.298,6),(9.414,6),(9.532,2),(9.67,1),(9.824,1),(10.,4)]),
 (10.811,12.027,"That's gonna cost me.",[(10.982,5),(11.08,4),(11.235,7),(11.416,6),(11.59,4),(11.694,2),(11.806,11)]),
 (12.605,13.413,"Good game.",[(12.775,7),(12.927,4),(13.057,5),(13.194,2)]),
]
def topic_id(i):return 0x01000820+2*i
def actor(i):return SUNNY if i<len(SUN) else CHET
def name(i):return f'FCNineSunnySay{i:X}' if i<len(SUN) else f'FCNineChetsSay{i-len(SUN)}'
def path(i):
    folder='FemaleAdult01Default' if actor(i)==SUNNY else 'MaleAdult04'
    stem=f'vfreeformg_{name(i).lower()[:15]}_{topic_id(i)+1-0x01000000:08x}_1'
    return Path('sound/voice')/PLUGIN/folder/stem

def topics():
    body=b''
    for i,(_,_,line,_) in enumerate(SUN+SHOP):
        who=actor(i)
        key=topic_id(i)
        assert len(name(i))<=15
        body+=d.rec('DIAL',key,d.sub('EDID',name(i))+d.sub('QSTI',d.QUEST)+d.sub('FULL','Pool')+
                    d.sub('PNAM',struct.pack('<f',5))+d.sub('DATA',bytes(2)))
        info=d.sub('DATA',bytes(4))+d.sub('QSTI',d.QUEST)
        info+=d.sub('TRDT',struct.pack('<IIIB3xIB3x',5,50,0,1,0,1))
        info+=d.sub('NAM1',line)+d.sub('NAM2','')+d.sub('NAM3','')
        info+=d.sub('CTDA',struct.pack('<IfIIIII',0,1.,72,who,0,0,0))
        empty=d.sub('SCHR',struct.pack('<4IHH',0,0,0,0,0,1))
        info+=empty+d.sub('NEXT',b'')+empty+d.sub('ANAM',who)
        body+=d.group(d.u(key),7,d.rec('INFO',key+1,info))
    return d.group(b'DIAL',0,body)

def render(studio,lines,first,pitch):
    src=np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',
        str(d.ROOT/'outputs'/studio),'-ac','1','-ar',str(rate),'-f','f32le','-']),dtype='<f4')
    for i,(a,b,message,keys) in enumerate(lines,first):
        dest=OUT/path(i)
        dest.parent.mkdir(parents=True,exist_ok=True)
        j=np.arange(a*rate,b*rate,pitch)
        y=np.interp(j,np.arange(len(src)),src)
        y*=np.clip(np.minimum(j-j[0],j[-1]-j)/(.023*rate),0.,1.)
        y=np.tanh(y/(.008+np.percentile(abs(y),98))*.81)
        y*=min(.885,.127/np.sqrt(np.mean(y*y)))
        samples=np.r_[np.zeros(1200),y,np.zeros(6000)]
        cues=[(.05+(x-a)/pitch-.077,.05+(x-a)/pitch+.077,v,.97) for x,v in keys]
        dest.with_suffix('.lip').write_bytes(lip(samples,cues))
        subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(rate),'-ac','1','-i','pipe:0',
            '-c:a','libvorbis','-q:a','6',str(dest.with_suffix('.ogg'))],check=True,input=samples.astype('<f4').tobytes())
        print(i,round(len(samples)/rate,3),message)

if __name__=='__main__':
    render('Sunny-Studio.flac',SUN,0,.963)
    if SHOP:render('Chet-Studio.flac',SHOP,len(SUN),.987)
