"""Cut the animated title to one continuous final right-eye take. Also keep both eyes."""
from pathlib import Path
import json
import shutil
import subprocess
import numpy as np

import installer
from dialogue import ROOT,VOICE,BUILD,stem
from sting import create

work=ROOT/'work/easy-pete'
outputs=ROOT/'outputs'
short='Bender-EZ-PZ-Robot.mp4'
full='Easy-Peasy-Robot-VR.mp4'
both='Easy-Peasy-Robot-Stereo.mp4'
names=(short,full,both)

def run(*args):
    subprocess.run(['ffmpeg','-v','error','-nostdin','-y',*map(str,args)],check=True,timeout=240)

def pcm(path):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),
        '-vn','-ac','1','-ar','8000','-f','f32le','pipe:1'],timeout=35),dtype='<f4')

def locate(track,original,start,rate=8000):
    # Match each *actual* process audio buffer to the newly authored Vorbis.
    # The peak of normalized cross-correlation is its audible offset.
    lo=max(0,round((start-.15)*rate))
    segment=track[lo:lo+len(original)+rate*2]
    n=1<<int(len(segment)+len(original)-1).bit_length()
    scores=np.fft.irfft(np.fft.rfft(segment,n)*np.fft.rfft(original[::-1],n),n)[len(original)-1:len(segment)]
    sq=np.r_[0,np.cumsum(segment.astype(np.float64)**2)]
    den=np.sqrt(np.maximum(.00001,sq[len(original):]-sq[:-len(original)])*(original@original))
    scores/=den
    idx=int(np.argmax(scores))
    return float(idx+lo)/rate,float(scores[idx])

def read(eye):
    m=json.loads((work/(eye+'.json')).read_bytes())
    if not (m['eye']==eye and m['source']=='private simulator final composited stereo' and
            m['transportVersion']==2 and not m['ffmpegExit'] and m['encodedFrames']==len(m['frames'])
            and all(f['projectionViews']==2 and not f['readRetryExhausted'] for f in m['frames'])):
        raise RuntimeError('Incomplete composited eye')
    if m['repeatedFrames']>.018*m['encodedFrames']:
        raise RuntimeError('Cadence did not hold')
    f=m['frames'][0]
    m['t0']=f['sourceQpc']/f['qpcFrequency']
    return m

def evidence(r,s,*,voice_build=BUILD,archive=installer.OUTPUT,
             laughs=(4.155,4.362,4.59,4.86,5.24)):
    if r['pid']!=s['pid'] or r['fps']!=30 or r['width']!=1032 or r['height']!=1104:
        raise RuntimeError('Need a matched, uncropped right eye and stereo capture')
    cues=json.loads((work/'cue.json').read_bytes())
    by_tag={v['tag']:v for v in cues}
    if (by_tag['partner']['form']!='00104C80' or by_tag['end']['sit']!=3 or
            by_tag['end']['mode']!=1009 or sum(1 for v in cues if v['tag']=='menu' and v['mode']==1009)!=4):
        raise RuntimeError('Need Easy Pete in his chair for the complete conversation')
    def stamp(key):return by_tag[key]['clock']-r['t0']
    def timing(meta):
        diff=np.array([f['sourceQpc']/f['qpcFrequency']-meta['t0']-f['frame']/meta['fps'] for f in meta['frames']])
        if np.max(abs(diff))>.17:raise RuntimeError('Unstable capture clock')
        return dict(width=meta['width'],height=meta['height'],fps=meta['fps'],frames=len(diff),
                    repeats=meta['repeatedFrames'],p95_clock_error_ms=round(float(np.percentile(abs(diff),95))*1000,2))
    rows=np.loadtxt(work/'pete-speech.csv',delimiter=',')
    times=rows[:,0]/r['frames'][0]['qpcFrequency']-r['t0']
    track=pcm(work/'right.mp4')
    info=dict(archive=installer.digest(archive),host='TTR 1.2 / FalloutNV.exe / local OpenXR simulator',
              capture=r['source'],pid=r['pid'],right=timing(r),stereo=timing(s),
              actor=by_tag['partner']['form'],seatedEnd=by_tag['end']['sit'],
              approachWorldUnits=round(float(np.linalg.norm(np.array(by_tag['approach']['player'])-
                                                            by_tag['stop']['player'])),2),
              panelDegrees=by_tag['panel']['degrees'],cuesSeconds={k:round(stamp(k),3)
                 for k in ('talk','back','forty','strip','chair','prospector','end')},lines={})
    for key in ('talk','prospector'):
        jaw=rows[(times>stamp(key)+.3)&(times<stamp(key)+3),3]
        if np.ptp(jaw)<.92:raise RuntimeError('No stock dialogue jaw movement for '+key)
        info['lines'][key]=dict(jawRange=round(float(np.ptp(jaw)),3))
    for i,key in enumerate(('back','forty','strip','chair')):
        source=pcm(voice_build/VOICE/(stem(i)+'.ogg'))
        origin,corr=locate(track,source,stamp(key))
        active=(rows[:,8]==i+1)&(times>stamp(key))&(times<origin+len(source)/8000+.24)
        if corr<.70 or active.sum()<10 or np.ptp(rows[active,3])<1.2:
            raise RuntimeError('Inconclusive dialogue or grille tracking for '+key)
        a=times[active]-origin
        jaw=rows[active,3]
        signal=np.where(abs(source)>.12)[0][0]/8000
        lag=a[jaw>.21][0]-signal
        entry=info['lines'][key]=dict(audioStart=round(origin,4),audioMatch=round(corr,4),
                                     jawRange=round(float(np.ptp(jaw)),3),onsetDifferenceMs=round(float(lag)*1000))
        if abs(lag)>.15:raise RuntimeError('Speech motion out of sync for '+key)
        if key=='forty':
            contacts=rows[active,9]
            delta=[]
            for thump in (2.130,2.533):
                subset=abs(a-thump)<.15
                if np.max(contacts[subset])<.9:raise RuntimeError('Missing tap')
                delta.append(round(float(a[subset][np.argmax(contacts[subset])]-thump)*1000))
            entry.update(contactErrorsMs=delta)
            if max(map(abs,delta))>85:raise RuntimeError('Hand too far from sound')
        if key=='strip':
            bursts=sum(np.max(jaw[abs(a-t)<.093])>1.5 for t in laughs)
            entry.update(laughVowels=int(bursts),shoulderPeak=round(float(np.max(rows[active,5])),2))
            if bursts!=len(laughs) or entry['shoulderPeak']<1.5:raise RuntimeError('Incomplete laugh')
    # End the short on the held expression, before the next topic list.
    return info,round((info['lines']['chair']['audioStart']+2.18)*30)

def inspect(name,w,h,n):
    probe=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_streams','-of','json',str(name)]))
    v,a=probe['streams']
    if (v['codec_name']!='h264' or (v['width'],v['height'])!=(w,h) or int(v['nb_frames'])!=n or
            a['codec_name']!='aac' or abs(float(a['duration'])-float(v['duration']))>.09):
        raise RuntimeError('Format or duration mismatch '+str(name))
    pixels=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(name),
        '-an','-vf','scale=96:48,format=gray','-f','rawvideo','pipe:1'],timeout=90),dtype=np.uint8).reshape((-1,48,96))
    for eye in np.split(pixels,2 if w>1500 else 1,axis=2):
        if len(pixels)!=n or np.min(eye.std(axis=(1,2)))<12:raise RuntimeError('Blank or missing frame')
    audio=pcm(name)
    if np.max(abs(audio))<.25:raise RuntimeError('Silent output')
    return dict(duration=round(float(v['duration']),3),resolution=[w,h],frames=n,sha256=installer.digest(name))

def main():
    r,s=read('right'),read('stereo')
    info,take=evidence(r,s)
    session=json.loads((work/'check-film.json').read_bytes())
    if not (session['mode']=='film' and session['pid']==r['pid'] and session['archive']==info['archive']
            and session['completed'] and session['savePairUnchanged'] and session['profileRestored']):
        raise RuntimeError('Capture needs its own completed gameplay and verified profile restore')
    info['filmSession']=session
    info['physicalHeadsetTested']=False
    print('Dialogue',info['lines'])
    create(work/'sting.wav')
    samples=round(s['encodedFrames']*48000/s['fps'])
    delay=round((r['t0']-s['t0'])*48000)
    if abs(delay)>4800:raise RuntimeError('Review feeds were not simultaneous')
    audio=(f'adelay={delay}S:all=1,' if delay>0 else f'atrim=start_sample={-delay},asetpts=PTS-STARTPTS,')
    audio+=f'apad=whole_len={samples},atrim=end_sample={samples}'
    staged=work/'delivery'
    staged.mkdir(exist_ok=True)
    try:
        shutil.copyfile(work/'right.mp4',staged/full)
        run('-i',work/'stereo.mp4','-i',work/'right.mp4','-map','0:v:0','-map','1:a:0','-c:v','copy',
            '-af',audio,'-c:a','aac','-b:a','224k','-movflags','+faststart',staged/both)
        graph=(f'[0:v]trim=end_frame=78,setsar=1,setpts=PTS-STARTPTS[opening];'
               '[1:a]atrim=end_sample=124800,asetpts=PTS-STARTPTS[a];'
               f'[2:v]trim=end_frame={take},pad=1104:1104:36:0:black,setsar=1,setpts=PTS-STARTPTS[play];'
               f'[2:a]atrim=end_sample={take*1600},asetpts=PTS-STARTPTS,afade=t=out:d=0.11:st={take/30-.11}[b];'
               '[opening][a][play][b]concat=n=2:v=1:a=1[video][audio]')
        run('-i',work/'opener.mp4','-i',work/'sting.wav','-i',work/'right.mp4','-filter_complex',graph,
            '-map','[video]','-map','[audio]','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p',
            '-c:a','aac','-b:a','224k','-movflags','+faststart',staged/short)
        info['videos']={short:inspect(staged/short,1104,1104,take+78),
                        full:inspect(staged/full,1032,1104,r['encodedFrames']),
                        both:inspect(staged/both,2064,1104,s['encodedFrames'])}
        info['titleSeconds']=2.6
        for name in names:(staged/name).replace(outputs/name)
        (outputs/'Easy-Peasy-Robot-QA.json').write_text(json.dumps(info,indent=2)+'\n')
        print(info['videos'])
    finally:
        for name in names:(staged/name).unlink(missing_ok=True)
        staged.rmdir()

if __name__=='__main__':main()
