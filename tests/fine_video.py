"""Look for brief black strips and repeated narrow highlights at native frame rate.

Test unedited full level data and individual eye boundaries. A hit requires
inspection. An object crossing an edge or a blinking indicator can also trigger.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import sys

import cv2
import numpy as np

from video_flicker import digest, inspect, videos, RAW, OUT
from eye_edge_audit import peaks, views
from review_edges import viewport

VERSION=1
CACHE=RAW/'fine'
SIDES='TBLR'


def borders(img):
    # Test 3 consecutive rows/columns, without reducing depth. An antialiased
    # boundary can be too thin to register in a 3 percent-wide brightness bin.
    sides=(img[:3,::3],img[-3:,::3],img[::3,:3].T,img[::3,-3:].T)
    block=np.concatenate(sides,axis=1)
    dark=(block.max(0)<8)
    bright=block.min(0)>18
    a,b=sides[0].shape[1],sides[-1].shape[1]
    return ([dark[:2*a].reshape(2,a).mean(1),dark[2*a:].reshape(2,b).mean(1),
             bright[:2*a].reshape(2,a).mean(1),bright[2*a:].reshape(2,b).mean(1)])


def edge_events(rows,fps):
    data=np.asarray(rows).reshape((-1,8))
    found=[]
    for k in range(1,min(max(3,round(fps*.28)),(len(data)-1)//2)+1):
        a,b,c=data[:-2*k],data[k:-k],data[2*k:]
        score=np.minimum(b[:,:4]-np.maximum(a[:,:4],c[:,:4]),
                         np.minimum(a[:,4:],c[:,4:])-b[:,4:])
        for i,j in zip(*np.nonzero(score>=.18)):
            found.append((round(100*float(score[i,j]),1),int(i+k),k,SIDES[j]))
    return peaks(found,12),len(set(x[1] for x in found))


def strip_signal(a,b,c):
    near=cv2.compare(cv2.absdiff(a,c),16,cv2.CMP_LE)
    delta=cv2.max(cv2.subtract(b,cv2.max(a,c)),cv2.subtract(cv2.min(a,c),b))
    # Average along the line, not across it. One unrelated aliasing pixel
    # cannot dominate a run. Score in 8-bit average luminance units.
    mask=cv2.bitwise_and(cv2.min(delta,56),near)
    h=cv2.boxFilter(mask,-1,(15,2),borderType=cv2.BORDER_CONSTANT)
    v=cv2.boxFilter(mask,-1,(2,15),borderType=cv2.BORDER_CONSTANT)
    return cv2.max(h,v)


class Fine:
    def __init__(self,fps,width):
        self.small=deque(maxlen=3)
        self.fps=fps
        self.rows=[]
        self.size=(width,184)
        self.trail=deque()
        self.hist=np.zeros((184,width),np.uint16)
        self.span=max(6,round(fps*.75))
        self.alerts=[]

    def add(self,im):
        self.rows.append(borders(im))
        self.small.append(cv2.resize(im,self.size,interpolation=cv2.INTER_AREA))
        if len(self.small)<3:return
        row=strip_signal(*self.small)
        self.trail.append(row)
        self.hist+=row
        if len(self.trail)>self.span:self.hist-=self.trail.popleft()
        if len(self.trail)>=5:
            _,peak,_,(x,y)=cv2.minMaxLoc(self.hist)
            if peak>=30:
                self.alerts.append((int(peak),len(self.rows)-2-len(self.trail)//2,int(x),int(y)))

    def finish(self):
        edges,count=edge_events(self.rows,self.fps)
        return dict(edges=edges,edgeFrames=count,heat=peaks(self.alerts,8),
                    analysisSize=self.size,window=self.span)


def read_and_check(path):
    expected=digest(path)
    dst=CACHE/(expected+'.json')
    if dst.resolve()!=dst:raise ValueError('Invalid cache path')
    if dst.is_file():
        r=json.loads(dst.read_bytes())
        if r.get('version')==VERSION and r.get('sha256')==expected:return r
    meta,fps=inspect(path)
    w,h=meta['width'],meta['height']
    tracks={k:Fine(fps,320 if k=='image' and w/h>1.4 else 184) for k,*_ in views(w,h)}
    v=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    idx=0
    try:
        while True:
            ok,img=v.read()
            if not ok:break
            if img.shape[:2]!=(h,w):raise ValueError('Movie size changed')
            pix=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
            for key,t in tracks.items():t.add(viewport(pix,key))
            idx+=1
    finally:v.release()
    if idx<3 or idx!=int(meta.get('nb_frames',idx)) or expected!=digest(path):
        raise ValueError(('Incomplete movie',idx))
    result=dict(version=VERSION,sha256=expected,frames=idx,width=w,height=h,fps=round(fps,5),
                eyes={k:t.finish() for k,t in tracks.items()})
    tmp=dst.with_suffix('.tmp')
    if tmp.resolve()!=tmp:raise ValueError('Invalid work file')
    try:
        with tmp.open('x',encoding='utf8') as f:json.dump(result,f)
        tmp.replace(dst)
    finally:tmp.unlink(missing_ok=True)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--scratch',nargs='+',default=[])
    cli.add_argument('--only',default='')
    cli.add_argument('--current',action='store_true')
    args=cli.parse_args()
    if sys.platform=='win32':
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    cv2.setNumThreads(1)
    if CACHE.resolve()!=CACHE:raise ValueError('Cache must stay in the checkout')
    CACHE.mkdir(exist_ok=True)
    if args.scratch:
        if any(not x.replace('-','').isalnum() for x in args.scratch):raise ValueError('Local clips only')
        paths=[RAW/(n+'.mp4') for n in args.scratch]
    else:
        active=lambda p:p.relative_to(OUT).parts[0] in ('FC-QA-Terminal','FC-Core-1.3.1')
        paths=sorted([p for p in videos() if (not args.current or active(p)) and args.only.lower() in p.name.lower()],
                     key=lambda p:(not active(p),'checks' in p.parts,p))
    errors=0
    hits=0
    for i,p in enumerate(paths):
        try:
            data=read_and_check(p)
            worst=max([(0,0,0,0)]+[v for z in data['eyes'].values() for v in z['heat']],key=lambda x:x[0])
            lost=max([(0,0,0,'-')]+[v for z in data['eyes'].values() for v in z['edges']],key=lambda x:x[0])
            hits+=int(lost[0]>0)
            if args.only or args.scratch or i%20==0:
                print(i+1,p.name,'border',lost,'local',worst,flush=True)
        except Exception as e:
            errors+=1
            print('Failed',p.name,e,flush=True)
    print(len(paths)-errors,'of',len(paths),'edge triggers',hits,flush=True)
    if errors or not paths:raise SystemExit(1)


if __name__=='__main__':main()
