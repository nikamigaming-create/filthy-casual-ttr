"""Check the captured process audio against the two-bladed in-game shaft speed."""
import subprocess as sp
from pathlib import Path
import numpy as np

def analyze(path,start=5.,power=.48):
    raw=sp.check_output(['ffmpeg','-v','error','-ss',str(start),'-i',path,'-t','2','-vn','-ar','12000','-ac','1','-f','f32le','-'])
    data=np.frombuffer(raw,'<f4')
    if data.size!=24000 or not np.isfinite(data).all():raise ValueError("Incomplete motor sample")
    hz=np.fft.rfftfreq(len(data),1/12000)
    spectrum=abs(np.fft.rfft(data*np.hanning(len(data))))**2
    rpm=850+1550*power
    shaft=rpm/60
    blade=shaft*2
    harmonics=np.zeros(len(hz),bool)
    for order in (1,2,3,4,6,8,13,17):
        harmonics|=abs(hz-order*shaft)<2
    measured=hz[1+np.argmax(spectrum[1:])]
    share=spectrum[harmonics].sum()/max(1e-10,spectrum.sum())
    print(path.name,'RPM',round(rpm),'blade Hz',round(blade,2),'peak Hz',measured,'harmonic power',round(share,3))
    return abs(measured-blade)<1 and share>.60

if __name__=='__main__':
    import sys
    if not all(analyze(Path(p)) for p in sys.argv[1:]):sys.exit(1)
