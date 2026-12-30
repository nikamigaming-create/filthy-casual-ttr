"""Second pass on every local clip. Detect brief black edges, exposure
reversals and concentrated alternating patterns. Keep stereo eyes separate.

These are review triggers. A cut, hand, lamp, muzzle flash or intentional
fade may trip them. Always look at the source before drawing conclusions.
"""
import argparse
from collections import deque
import json
import subprocess
import sys

import cv2
import numpy as np

import video_flicker as vf

ROOT=vf.ROOT
CACHE=vf.RAW/'eye-screen'
SCHEMA=1


def views(width,height):
    if (width,height)==(2048,1152):
        # Native 1032 x 1104 viewport embedded at 508,24 in the QA layout.
        # Discard just the mixed border pixel in the downsampled analysis.
        return [('panel',slice(4,156),slice(64,192)),('image',slice(None),slice(None))]
    if abs(width/height-2064/1104)<.014 or abs(width/height-1920/1040)<.012:
        return [('left',slice(None),slice(0,vf.W//2)),('right',slice(None),slice(vf.W//2,vf.W))]
    return [('image',slice(None),slice(None))]


def edge_statistics(group):
    a=np.asarray(group)
    frames,h,w=a.shape
    height=max(3,round(h*.032))
    width=max(3,round(w*.032))
    # A dark background alone is not a black flash. Require both a newly
    # black strip and a previously lit strip. Check each side independently.
    strips=(a[:,:height],a[:,-height:],a[:,:,:width],a[:,:,-width:])
    black=np.column_stack([(v<7).mean(axis=(1,2)) for v in strips])
    lit=np.column_stack([(v>28).mean(axis=(1,2)) for v in strips])
    return np.column_stack((black,lit,a.mean(axis=(1,2)),(a<7).mean(axis=(1,2))))


def reversals(a,b,c):
    # A-B-A reversal in a stable neighborhood. Exclude moving texture that
    # fails to return, and compare with motion around the reversing pixels.
    same=cv2.compare(cv2.absdiff(a,c),11,cv2.CMP_LE)
    d=cv2.max(cv2.subtract(b,cv2.max(a,c)),cv2.subtract(cv2.min(a,c),b))
    hit=cv2.bitwise_and(same,cv2.compare(d,19,cv2.CMP_GE))
    # Cover a fixed fraction of the current eye even for a wide delivery.
    small=cv2.resize(hit,(32,24),interpolation=cv2.INTER_AREA)
    return small,cv2.countNonZero(hit)/hit.size,cv2.countNonZero(same)/hit.size


def peaks(vals,limit=10):
    groups=[]
    for v in sorted(vals,reverse=True):
        if not any(abs(v[1]-other[1])<=4 for other in groups):groups.append(v)
        if len(groups)==limit:break
    return sorted(groups,key=lambda row:row[1])


def changes(stats,fps):
    n=len(stats)
    horizon=min(max(2,round(.17*fps)),(n-1)//2)
    edges=[]
    flashes=[]
    for k in range(1,horizon+1):
        a,b,c=stats[:-2*k],stats[k:-k],stats[2*k:]
        black=b[:,:4]-np.maximum(a[:,:4],c[:,:4])
        was_lit=np.minimum(a[:,4:8],c[:,4:8])-b[:,4:8]
        border=np.minimum(black,was_lit)
        for i,j in zip(*np.nonzero(border>=.22)):
            edges.append((round(float(border[i,j]),3),int(i+k),k,'TBLR'[j],round(float(b[i,9]),3)))
        step=b[:,8]-.5*(a[:,8]+c[:,8])
        pulse=np.abs(step)-.5*np.abs(a[:,8]-c[:,8])
        for i in np.flatnonzero(pulse>=8):
            flashes.append((round(float(pulse[i]),2),int(i+k),k,'light' if step[i]>0 else 'dark'))
    return dict(edges=peaks(edges,30),flashes=peaks(flashes,30),
                borderFrames=len({r[1] for r in edges}),pulseFrames=len({r[1] for r in flashes}))


class Screen:
    def __init__(self,rate):
        self.fps=rate
        self.imgs=deque(maxlen=3)
        self.sample=[]
        self.metrics=[]
        self.spatial=[]
        self.group=[]
        self.flicker=[]
        self.n=0
        self.motion=[]
        self.cadence=[]
        self.hot=[]
        self.k=max(5,round(rate*.66))

    def add(self,v):
        self.n+=1
        self.imgs.append(v)
        self.sample.append(v)
        if len(self.sample)==48:self.flush()
        if self.n<2:return
        a,b=self.imgs[-2],v
        self.motion.append(cv2.mean(cv2.absdiff(a,b))[0])
        if self.n<3:return
        patch,pct,still=reversals(*self.imgs)
        self.flicker.append(patch)
        if pct>=.006 or still>.94 and pct>.001:
            mx=cv2.boxFilter(patch,-1,(3,3),borderType=cv2.BORDER_CONSTANT)
            _,value,_,pos=cv2.minMaxLoc(mx)
            if pct>=.012 or value>=38:
                self.spatial.append((round(pct*100,3),self.n-2,round(still,3),round(value/2.55,1),*pos))

    def flush(self):
        if self.sample:
            self.metrics.append(edge_statistics(self.sample))
            self.sample=[]

    def result(self):
        self.flush()
        info=changes(np.concatenate(self.metrics),self.fps)
        # In ~2/3 second, count reversals in the same spatial patch. A
        # moving edge should not visit one patch this frequently.
        count=np.asarray(self.flicker,dtype=np.float32)
        if len(count)>=self.k:
            sums=np.cumsum(np.pad(count,((1,0),(0,0),(0,0))),axis=0)
            local=(sums[self.k:]-sums[:-self.k])/255
            section=local.reshape(len(local),-1)
            for i in np.flatnonzero(section.max(axis=1)>=1.0):
                y,x=np.unravel_index(section[i].argmax(),local.shape[1:])
                self.hot.append((round(float(local[i,y,x]),3),int(i+1+self.k//2),int(x),int(y)))
        info['trains']=peaks(self.hot)
        info['returns']=peaks(self.spatial)
        info['stable']=peaks([v for v in self.spatial if v[2]>.88])
        info['change']=peaks([(round(float(x),2),i+1) for i,x in enumerate(self.motion) if x>16])
        return info


def scan(path,fp):
    source,rate=vf.inspect(path)
    w,h=source['width'],source['height']
    blocks=views(w,h)
    tracks={key:Screen(rate) for key,*_ in blocks}
    n=0
    for frame in vf.frames(path):
        for key,y,x in blocks:tracks[key].add(frame[y,x])
        n+=1
    if n<3 or int(source.get('nb_frames',n))!=n:raise ValueError(('Frame mismatch',n,source))
    if vf.digest(path)!=fp:raise ValueError('Video changed during screening')
    return dict(version=SCHEMA,sha256=fp,width=w,height=h,frames=n,fps=round(rate,5),
                eyes={k:v.result() for k,v in tracks.items()})


def compatible(row):
    expected={key for key,*_ in views(row["width"],row["height"])}
    return row['version']==SCHEMA and set(row['eyes'])==expected


def process(path):
    fp=vf.digest(path)
    out=CACHE/(fp+'.json')
    if out.exists():
        row=json.loads(out.read_bytes())
        if compatible(row) and row['sha256']==fp:return row
    row=scan(path,fp)
    temp=out.with_suffix('.pending')
    if temp.resolve()!=temp or out.resolve()!=out:raise ValueError('Nonlocal scratch path')
    try:
        temp.write_text(json.dumps(row,indent=1),encoding='utf-8')
        temp.replace(out)
    finally:temp.unlink(missing_ok=True)
    return row


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--only',default='')
    args=parser.parse_args()
    cv2.setNumThreads(1)
    if sys.platform=='win32':
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    CACHE.mkdir(exist_ok=True)
    if CACHE.resolve()!=CACHE:raise ValueError('Nonlocal cache')
    paths=[p for p in vf.videos() if args.only.lower() in p.as_posix().lower()]
    paths.sort(key=lambda p: (0 if p.stem.startswith(('Roadster-','Prospector-','Store-Credit','Road-Test','Wheels')) else 1,vf.priority(p)))
    print('Screening',len(paths),'movies',flush=True)
    errors=[]
    n=0
    for i,p in enumerate(paths,1):
        try:
            row=process(p)
            if i<=8 or i%20==0:
                print(i,p.name,row['frames'],[(key,v['borderFrames'],v['pulseFrames'],max(v['trains'],default=[0])[0]) for key,v in row['eyes'].items()],flush=True)
            n+=row['frames']
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,cv2.error) as exc:
            errors.append(p.name)
            print('REVIEW',p.name,str(exc)[:140],flush=True)
    print('Screened',len(paths)-len(errors),'of',len(paths),'including',n,'frames')
    if errors:sys.exit(1)


if __name__=='__main__':
    main()
