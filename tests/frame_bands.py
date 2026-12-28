"""Locate brief strips of darkness inside a composition or at its edges.
Inspect each native row and column, including within a letterbox or a
graphic, over a longer interval than the immediate-neighbor eye tests.
Keep one-pixel gaps. A bright edge may alternate even if all wider strips stay put.
Output is a queue for review. A natural wipe or cut may also trigger.
"""
import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import subprocess
import sys
os.environ.setdefault('OPENCV_LOG_LEVEL','ERROR')
import cv2
import numpy as np
from video_flicker import OUT,RAW,digest,videos
from eye_edge_audit import peaks,views
from review_edges import viewport

VERSION=2
CACHE=RAW/'bands'
MAX_ROWS=5200000


def read_plane(path):
    metadata=subprocess.check_output(['ffprobe','-v','error','-of','json','-select_streams','v:0',
        '-show_entries','stream=width,height,nb_frames,pix_fmt,color_range,avg_frame_rate',str(path)])
    info=json.loads(metadata)['streams'][0]
    w,h=info['width'],info['height']
    native=info['pix_fmt'] in {'yuv420p','yuv422p','yuv444p','yuvj420p','yuvj422p','yuvj444p'}
    full=info.get('color_range')=='pc' or info['pix_fmt'].startswith('yuvj')
    options=[cv2.CAP_PROP_N_THREADS,2]
    if native:options.extend([cv2.CAP_PROP_CONVERT_RGB,0])
    cap=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,options)
    def iterate():
        try:
            while True:
                ok,data=cap.read()
                if not ok:break
                if not native:data=cv2.cvtColor(data,cv2.COLOR_BGR2GRAY)
                if data.shape!=(h,w) or data.dtype!=np.uint8:raise ValueError('Unexpected luma plane')
                yield data
        finally:cap.release()
    return info,iterate(),0 if full or not native else 16


def ratios(im,black):
    # Preserve all row coordinates and sample along the row. Do the same
    # independently with columns. Avoid averaging across thin gaps.
    result=[]
    for axis,size in ((0,(88,im.shape[0])),(1,(im.shape[1],88))):
        a=cv2.resize(im,size,interpolation=cv2.INTER_NEAREST)
        dark=cv2.compare(a,black+6,cv2.CMP_LE)
        light=cv2.compare(a,black+15,cv2.CMP_GT)
        result.append(np.stack([cv2.reduce(q,1-axis,cv2.REDUCE_AVG,dtype=cv2.CV_8U).ravel()
                               for q in (dark,light)]))
    return np.concatenate(result,axis=1)


def transitions(ratios,fps,h,offset=0):
    # A strip has to become black, displacing picture, and recover in both
    # directions within one second. Reject pre-existing borders and seams.
    L=max(4,round(fps*.92))
    kernel=np.ones((L+1,1),np.uint8)
    dark,light=(np.ascontiguousarray(ratios[:,i]) for i in range(2))
    def bounds(src,fn,mix):
        lo,hi=(fn(src,kernel,anchor=(0,a),borderType=cv2.BORDER_REPLICATE)for a in (L,0))
        return mix(lo,hi)
    lost=cv2.subtract(dark,bounds(dark,cv2.erode,cv2.max))
    bright=cv2.subtract(bounds(light,cv2.dilate,cv2.min),light)
    score=cv2.min(lost,bright)
    # Prefer the center of a wide event. Also test each individual strip
    # for a wide enough change along its length. A 1-2 pixel black gap
    # against a bright sky can extend down most of a framed picture.
    out=[]
    for kind,side in (('row',score[:,:h]),('column',score[:,h:])):
        candidates=cv2.erode(side,np.ones((1,3),np.uint8),borderType=cv2.BORDER_CONSTANT,borderValue=0)
        rate=candidates.max(1)
        single=side.max(1)
        for idx in np.flatnonzero((rate>=84)|(single>=86)):
            if rate[idx]>=84 and int(rate[idx])>=int(single[idx])*.90:
                x=int(candidates[idx].argmax())
                value=int(rate[idx])
            else:
                x=int(side[idx].argmax())
                value=int(single[idx])
            if int(dark[idx,x+(h if kind=='column' else 0)])<108:continue
            out.append((round(value*100/255,1),offset+int(idx),kind,x))
    return out


def analyse(path):
    sha=digest(path)
    dst=CACHE/(sha+'.json')
    if dst.resolve()!=dst or CACHE.resolve()!=CACHE:raise ValueError('Unsafe diagnostic path')
    if dst.is_file():
        cached=json.loads(dst.read_bytes())
        if cached.get('version')==VERSION and cached.get('sha256')==sha:return cached
    info,frames,level=read_plane(path)
    fps=float(Fraction(info['avg_frame_rate']))
    w,h=info['width'],info['height']
    if not (0<fps<=120 and max(w,h)<8192):raise ValueError('Check film dimensions')
    eyes={k:[] for k,*_ in views(w,h)}
    pool={k:[] for k in eyes}
    start=n=0
    def flush(last=False):
        nonlocal start
        guard=round(fps)+2
        for k,z in pool.items():
            if not z:continue
            rows=np.stack(z)
            width=1104 if k=='panel' else h
            events=transitions(rows,fps,width,start)
            eyes[k].extend(row for row in events if (last or row[1]<n-guard) and (not start or row[1]>=start+guard))
            if not last:pool[k]=z[-guard*2:]
        start=n-guard*2
    block=max(256,min(1500,MAX_ROWS//((w+h)*len(eyes))))
    for img in frames:
        for k in pool:pool[k].append(ratios(viewport(img,k),level))
        n+=1
        if n-start>=block:flush()
    flush(True)
    if n<3 or n!=int(info.get('nb_frames',n)) or digest(path)!=sha:raise ValueError('Partial or changed file')
    result=dict(version=VERSION,sha256=sha,width=w,height=h,frames=n,fps=round(fps,5),
                eyes={k:dict(triggers=len({x[1]for x in v}),peaks=peaks(v,12))for k,v in eyes.items()})
    dst.parent.mkdir(exist_ok=True)
    tmp=dst.with_suffix('.tmp')
    if tmp.resolve()!=tmp or tmp.exists():raise ValueError('Band scan in progress')
    try:
        with tmp.open('x') as f:json.dump(result,f)
        tmp.replace(dst)
    finally:tmp.unlink(missing_ok=True)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--only',default='')
    cli.add_argument('--current',action='store_true')
    args=cli.parse_args()
    cv2.setNumThreads(1)
    if sys.platform=='win32':
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    def active(p):return p.relative_to(OUT).parts[0] in ('FC-Core-1.3.1','FC-QA-Terminal')
    paths=sorted((p for p in videos() if (not args.current or active(p)) and args.only.lower() in p.name.lower()),
                 key=lambda p:(not active(p),'checks' in p.parts,p))
    errors=hits=0
    for i,p in enumerate(paths):
        try:
            d=analyse(p)
            worst=max([(0,0,'-',0)]+[tuple(v) for z in d['eyes'].values()for v in z['peaks']])
            hits+=int(worst[0]>0)
            if i%25==0 or args.only:print(i+1,p.name,'band',worst,flush=True)
        except Exception as e:
            print('Failed',p.name,str(e)[:130],flush=True)
            errors+=1
    print(len(paths)-errors,'of',len(paths),'triggers',hits)
    if errors or not paths:raise SystemExit(1)


if __name__=='__main__':main()
