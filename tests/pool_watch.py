"""Read-only sampler of the two public simulator diagnostic files.

States are sampled asynchronously. Retain the largest gaps and changes, never
infer real controller motion between samples or replace the native CSV clock.
"""
import json
import math
import threading
import time
from collections import deque


def snapshot(t,frame,weapon):
    def hand(h):
        return [int(h['valid']),int(h['gripValid']),*h['pos'],*h['ypr']]
    return dict(ms=t,frame=frame['frame'],uptimeMs=frame['uptimeMs'],cmd=frame['cmdSeq'],
                left=hand(frame['handL']),right=hand(frame['handR']),
                pose=weapon['poseState'],phase=weapon['stancePhase'],latched=weapon['bridgeLatched'],
                sequence=weapon['pairedSequence'],qpc=weapon['pairedQpc'],
                rear=weapon['rearSocket'],front=weapon['bridgeSocket'],
                wrists=weapon['finalWristRotations'])


def stats(rows):
    if not rows:return dict(samples=0)
    gaps=[]
    changes=[]
    dropped=0
    max_angle=0.
    frozen=0.
    last=rows[0]
    last_new=last
    for a,b in zip(rows,rows[1:]):
        dt=b['ms']-a['ms']
        shift=b['frame']-a['frame']
        if shift!=0:
            if b['ms']-last_new['ms']>100:gaps.append((b['ms']-last_new['ms'],'XR frame',last_new,b))
            last_new=b
        if dt>100:gaps.append((dt,'Observer',a,b))
        if a['phase']!=b['phase'] or a['pose']!=b['pose'] or a['latched']!=b['latched']:
            changes.append([b[k] for k in ('ms','frame','sequence','phase','pose','latched')])
        if a['sequence']!=b['sequence']:
            if last['phase'] and b['ms']-last['ms']>100:
                gaps.append((b['ms']-last['ms'],'Pair update',last,b))
            last=b
        if a['phase'] and not b['phase']:dropped+=1
        if a['phase']==b['phase'] and b['phase'] and dt<=100 and shift>0:
            for u,v in zip(a['wrists'],b['wrists']):
                dot=sum(x*y for x,y in zip(u,v))
                angle=math.degrees(math.acos(max(-1.,min(1.,(dot-1.)/2))))
                max_angle=max(max_angle,angle)
        frozen=max(frozen,b['ms']-last_new['ms'])
    worst=sorted(gaps,key=lambda x:-x[0])[:4]
    return dict(samples=len(rows),start=rows[0]['frame'],end=rows[-1]['frame'],
                elapsedMs=round(rows[-1]['ms']-rows[0]['ms'],2),
                phaseDrops=dropped,changes=changes[-20:],wristStepDeg=round(max_angle,2),
                maxStaleFrameMs=round(frozen,2),delays=len(gaps),
                worst=[dict(ms=round(dt,2),kind=k,before=a,after=b) for dt,k,a,b in worst])


class Watch:
    def __init__(self,root):
        self.root=root
        self.rows=deque(maxlen=7200)
        self.dropped=0
        self.errors=0
        self.stop=threading.Event()
        self.worker=threading.Thread(target=self.sample,daemon=True)
        self.worker.start()

    def sample(self):
        start=time.monotonic()
        frame=self.root/'state.json'
        weapon=self.root/'pool-weapon.json'
        while not self.stop.is_set():
            try:
                data=json.loads(frame.read_bytes())
                arm=json.loads(weapon.read_bytes())
                m=snapshot(round(1000*(time.monotonic()-start),2),data,arm)
                if len(self.rows)==self.rows.maxlen:self.dropped+=1
                self.rows.append(m)
            except (ValueError,TypeError,OSError,KeyError):
                self.errors+=1
            self.stop.wait(.025)

    def finish(self):
        self.stop.set()
        self.worker.join(timeout=2.)
        if self.worker.is_alive():return dict(samples=0,error='Observer did not stop')
        return dict(stats(list(self.rows)),skipped=self.errors,discarded=self.dropped)
