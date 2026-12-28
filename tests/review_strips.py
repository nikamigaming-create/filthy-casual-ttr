"""Generate bounded, labeled filmstrips for visual inspection only."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import cv2
import numpy as np

from video_review import INVENTORY,read,vf,OUT

D=vf.RAW/'strip'
COLUMNS=5
W,H=300,161
MAX=48*1024**2


def samples(row):
    n=row['frames']
    items=[]
    for k in ('edges','flashes','trains','stable','returns'):
        choices=[(p,eye)for eye,values in row['eyes'].items()for p in values[k]]
        for p,eye in sorted(choices,reverse=True):
            i=p[1]
            if k=='trains'and p[0]<2.5 or k=='stable' and p[0]<1.8:continue
            if any(abs(i-q[1])<=5 for q in items):continue
            lag=min(p[2],4) if k in ('edges','flashes') else 1
            items.append((k,int(i),lag,eye))
            break
    for score,frame,k,*_ in row['peakChanges']:
        if any(abs(frame-x[1])<.7*row['fps'] for x in items):continue
        items.append(('motion',frame,k,'full'))
        break
    for t in (.25,.66,.88):
        i=int(n*t)
        if len(items)>=2:break
        if all(abs(q[1]-i)>.1*n for q in items):items.append(('sample',i,2,'full'))
    return items[:4]


def create(row,path):
    movie=OUT/row['file']
    assert row['sha256']==vf.digest(movie)
    plans=samples(row)
    n=row['frames']
    needed={idx for _,i,k,e in plans for idx in (max(0,i-k-1),max(0,i-k),i,min(n-1,i+k),min(n-1,i+k+1))}
    cap=cv2.VideoCapture(str(movie),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    nd={}
    try:
        slot=0
        for i in sorted(needed):
            if i>slot+48:
                if not cap.set(cv2.CAP_PROP_POS_FRAMES,i) or abs(cap.get(cv2.CAP_PROP_POS_FRAMES)-i)>.1:
                    raise ValueError('Seek failed')
                slot=i
            while slot<i:
                if not cap.grab():raise ValueError(('Missing frame',slot))
                slot+=1
            ok,v=cap.read()
            if not ok:raise ValueError(('Missing sample',i))
            slot+=1
            # Always sample the complete frame, including split comparisons.
            scale=min(W/v.shape[1],H/v.shape[0])
            tile=cv2.resize(v,(round(v.shape[1]*scale),round(v.shape[0]*scale)),interpolation=cv2.INTER_AREA)
            nd[i]=tile
    finally:cap.release()
    tw=max(r.shape[1]for r in nd.values())+2
    output=np.full(((H+22)*len(plans),tw*5,3),(19,23,23),np.uint8)
    for j,(mode,i,k,eye) in enumerate(plans):
        y=j*(H+22)
        caption=f'{movie.stem}    {mode}  {eye}     f {i}   {i/row["fps"]:.2f}s    +/- {k}'
        cv2.putText(output,caption,(3,y+15),cv2.FONT_HERSHEY_SIMPLEX,.43,(176,236,214),1,cv2.LINE_AA)
        for c,z in enumerate((max(0,i-k-1),max(0,i-k),i,min(n-1,i+k),min(n-1,i+k+1))):
            a=nd[z];h,w=a.shape[:2]
            dest=output[y+21:y+21+h,c*tw:c*tw+w]
            dest[:]=a
    ok,data=cv2.imencode('.jpg',output,[cv2.IMWRITE_JPEG_QUALITY,94])
    if not ok:raise ValueError('JPEG failed')
    if path.resolve()!=path or path.parent!=D:raise ValueError('Not a local preview')
    if sum(v.lstat().st_size for v in D.glob('*'))+data.nbytes>MAX:raise ValueError('Review cache full')
    path.write_bytes(data.tobytes())


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--all',action='store_true')
    cli.add_argument('--earlier',action='store_true')
    cli.add_argument('--only',default='')
    cli.add_argument('--offset',type=int,default=0)
    cli.add_argument('--limit',type=int,default=0)
    args=cli.parse_args()
    if sys.platform=='win32':
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    cv2.setNumThreads(1)
    D.mkdir(exist_ok=True)
    if D.resolve()!=D:raise ValueError('Bad contact sheet location')
    films=[r for r in read(INVENTORY)['videos'] if (r['active']!=args.earlier and
          r['state']=='Inspect' or args.all and r['active']!=args.earlier) and args.only.lower() in r['file'].lower()]
    films.sort(key=lambda r:(r['state']!='Inspect','/checks/' in r['file'],r['file']))
    if min(args.offset,args.limit)<0:cli.error('Offset and limit must be non-negative')
    films=films[args.offset:]
    if args.limit:films=films[:args.limit]
    total=0
    for r in films:
        key=D/(r['sha256']+'.jpg')
        if not key.exists():
            try:create(r,key)
            except Exception as e:
                print('Check',r['file'],str(e)[:150],flush=True)
                continue
        total+=1
        if total%10==0:print('Reviewed sample set ready',total,flush=True)
    print('Samples ready',total,'of',len(films))
    if total!=len(films):raise SystemExit(1)


if __name__=='__main__':main()
