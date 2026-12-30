"""Reconcile cue contact, referee, dialogue, and both final-eye recordings."""
import sys,json,csv,subprocess
import numpy as np
import table_talk
import saloon
import dialogue
from movie import pcm,locate,work

names=['Pete','Chet','Sunny']
def get(name):return json.loads((work/name).read_bytes())
def check_eye(eye):
    data=get(eye+'.json')
    frames=data['frames']
    assert data['source']=='private simulator final composited stereo' and data['transportVersion']==2
    assert data['eye']==eye and not data['ffmpegExit']
    assert all(f['projectionViews']==2 and f['layers'] and not f['readRetryExhausted'] for f in frames)
    assert len(frames)==data['encodedFrames']
    t=np.array([f['sourceQpc']/f['qpcFrequency'] for f in frames])
    assert np.min(np.diff(t))>=0
    st=t[0]
    stats=dict(eye=eye,frames=len(frames),fps=data['fps'],width=data['width'],height=data['height'],
        duration=round(len(frames)/data['fps'],4),repeated=data['repeatedFrames'],
        maxGapMs=round(float(np.max(np.diff(t)))*1000,1),
        clockErrorP95Ms=round(float(np.percentile(np.abs(t-st-np.arange(len(t))/data['fps']),95))*1000,1))
    return st,data['pid'],stats
def track(key):
    if key<9:return (saloon.BUILD/'robot'/dialogue.VOICE/dialogue.stem(key)).with_suffix('.ogg'),dialogue.MATCH[key][2]
    if key<26:return (table_talk.OUT/table_talk.path(key-9)).with_suffix('.ogg'),(table_talk.SUN+table_talk.SHOP)[key-9][2]
    return None,'Yup.'
def best_match(mono,stereo,ref,t):
    offsets=[locate(mono,ref,t)]
    for channel in stereo.T:
        offsets.append(locate(channel,ref,t))
    # Room filters can suppress high frequencies, especially for a source
    # facing away. Evaluate the identical low band of BOTH the reference and
    # the process recording too, and keep the strongest consistent peak.
    kernel=np.hanning(11)
    kernel/=np.sum(kernel)
    lo=max(0,int((t-.4)*8000))
    hi=lo+len(ref)+24000
    smooth=np.convolve(ref,kernel,mode='same')
    for channel in stereo.T:
        at,score=locate(np.convolve(channel[lo:hi],kernel,mode='same'),smooth,t-lo/8000)
        offsets.append((at+lo/8000,score))
    peak=max(offsets,key=lambda v:v[1])
    return peak[0],peak[1],offsets[0][1],sum(abs(k-peak[0])<.028 and v>.12 for k,v in offsets)
def report(mode='watch'):
    start,pid,right=check_eye('right')
    other,pid2,stereo=check_eye('stereo')
    assert pid==pid2 and abs(other-start)<.5
    receipt=get('check-saloon-'+mode+'.json')
    assert pid==receipt['pid']
    audio=pcm(work/'right.mp4')
    channels=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(work/'right.mp4'),'-vn','-ac','2','-ar','8000','-f','f32le','pipe:1']),'<f4').reshape(-1,2)
    events=[]
    stamps=np.zeros((0,11))
    source=work/'pete-speech.csv'
    if source.is_file():
        stamps=np.atleast_2d(np.genfromtxt(source,delimiter=','))
        stamps[:,0]=stamps[:,0]*1e-7-start
    for qpc,tag,person,value,age,count,turn in csv.reader((work/'guest-events.csv').open()):
        t=int(qpc)/1e7-start
        p=int(person)
        event=dict(t=round(t,4),tag=tag,person=p,value=float(value),shots=int(count),turn=int(turn))
        if tag=='line':
            file,message=track(int(value))
            event.update(actor=names[p],text=message,key=int(value))
            if file:
                ref=pcm(file)
                if len(audio)/8000>t+len(ref)/8000:
                    onset,score,original,consistent=best_match(audio,channels,ref,t)
                    event.update(mono=round(original,4),consistent=consistent)
                    event.update(audioTime=round(onset,4),duration=round(len(ref)/8000,4),correlation=round(score,4))
                    if not p and stamps.size:
                        window=stamps[(stamps[:,0]>=t)&(stamps[:,0]<t+len(ref)/8000+.31)]
                        if len(window):
                            event.update(peakJaw=round(float(window[:,3].max()),3),lipFrames=int((window[:,3]>.08).sum()),
                                laughFrames=int((window[:,7]>.16).sum()),tapFrames=int((window[:,9]>.45).sum()))
            print('%.2f'%t,names[p],message,event.get('correlation'),event.get('peakJaw',''))
        events.append(event)
    hits=[e for e in events if e['tag']=='hit']
    result=get('pool-result.json') if (work/'pool-result.json').exists() else {}
    finish=[e for e in events if e['tag']=='finish']
    print('Shots',len(hits),''.join('PCS'[e['person']] for e in hits),'result',result,'finish',finish)
    print(right,stereo)
    data=dict(start=start,offset=round(other-start,6),right=right,stereo=stereo,run=receipt,
              result=result,events=events)
    (work/'rack.json').write_text(json.dumps(data,indent=2))
    return data

def verify(data):
    events=data['events']
    hits=[e for e in events if e['tag']=='hit']
    lines=[e for e in events if e['tag']=='line']
    assert data['result']['finished']==1
    assert data['result']['shots']==len(hits) and {e['person'] for e in hits}=={0,2}
    assert [e['shots'] for e in hits]==list(range(len(hits)))
    assert all(4.42<e['value']<4.95 for e in hits)
    assert {0,1,2,3,4,5,9,10,11,12,13,14,15,16}.issubset({e['key'] for e in lines})
    assert all(e.get('correlation',0)>.20 and e.get('consistent',0)>=2 and .04<e['audioTime']-e['t']<.65
               and e.get('peakJaw',1)>.25 for e in lines)
    assert all(e['tapFrames'] for e in lines if e['key']==1)
    assert all(e['laughFrames'] for e in lines if e['key']==2)
    assert not any(e['tag'] in ('declined','cancel') for e in events)
    finish=next(e for e in events if e['tag']=='finish')
    assert finish['person']==2*data['result']['winner']
    return data
if __name__=='__main__':
    result=report(next((x[2:] for x in sys.argv if x in ['--pete','--chet','--sunny']),'watch'))
    if '--verify' in sys.argv:verify(result)
