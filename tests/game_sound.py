"""Align isolated WASAPI game packets to final-eye publication timestamps."""
import json, struct, subprocess, wave
import numpy as np

def mux(clip,meta):
    raw=clip.with_suffix('.packets')
    first=meta['frames'][0]
    start=first['sourceQpc']/first['qpcFrequency']
    n=round(meta['encodedFrames']*48000/meta['fps'])
    samples=np.zeros((n,2),dtype='<i2')
    covered=np.zeros(n,bool)
    previous=None
    precise=False
    with raw.open('rb') as stream:
        while header:=stream.read(16):
            stamp,count,flags=struct.unpack('<QII',header)
            offset=round((stamp/1e7-start)*48000)
            if flags&0x80000000 and not precise:
                samples=samples.astype(np.float32)
                precise=True
            if flags&2:
                block=np.zeros((count,2),dtype='<i2')
            elif precise:block=np.frombuffer(stream.read(count*8),dtype='<f4').reshape(count,2)
            else:block=np.frombuffer(stream.read(count*4),dtype='<i2').reshape(count,2)
            if previous is not None and abs(previous-offset)<24:offset=previous
            previous=offset+count
            a,b=max(0,offset),min(n,offset+count)
            if b>a:
                samples[a:b]=block[a-offset:b-offset]
                covered[a:b]=True
    if precise:
        level=np.max(np.abs(samples))
        if not np.isfinite(level) or level<.0001:raise RuntimeError('No game signal')
        print('Captured game peak dBFS',round(20*np.log10(level),2))
        samples=np.rint(samples*(27000/level)).astype('<i2')
    peaks=np.max(np.abs(samples.astype(np.int32)),axis=1)
    ages=np.array([f['sourceQpc']/f['qpcFrequency']-start-f['frame']/meta['fps'] for f in meta['frames']])
    print(clip.stem,'sound coverage',round(covered.mean(),4),'peak',max(peaks),'RMS per second',np.sqrt(np.mean(samples[:(n//48000)*48000].astype(float).reshape(-1,96000)**2,axis=1)).astype(int).tolist(),'frame clock p95 ms',round(np.percentile(abs(ages),95)*1000))
    if covered.mean()<.97 or max(peaks)<35:raise RuntimeError('No complete game sound')
    wav=clip.with_suffix('.wav')
    with wave.open(str(wav),'wb') as w:
        w.setparams((2,2,48000,0,'NONE','NONE'));w.writeframes(samples.tobytes())
    result=clip.with_suffix('.mux.mp4')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(clip),'-i',str(wav),'-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(result)],check=True)
    result.replace(clip)
    raw.unlink();wav.unlink()
