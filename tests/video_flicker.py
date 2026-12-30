"""Read-only brightness and motion screening for every local video.

A flag asks for visual review. Brightness analysis cannot establish physical
headset comfort or diagnose a particular renderer. Keep all original frames.
"""
import argparse, hashlib, json, os, subprocess, sys
from collections import deque
from pathlib import Path
from fractions import Fraction
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'
RAW=ROOT/'work/release-audit'
CACHE=RAW/'flicker'
TYPES=('.mp4','.webm','.mov','.mkv','.avi','.m4v','.gif','.wmv')
SCHEMA=1
W,H=256,160


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def inspect(p):
    output=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-of','json',
        '-show_entries','stream=width,height,avg_frame_rate,nb_frames,duration',str(p)])
    v=json.loads(output)['streams'][0]
    return v,float(Fraction(v['avg_frame_rate']))


def frames(p):
    command=['ffmpeg','-v','error','-nostdin','-xerror','-threads','2','-i',str(p),
             '-an','-map','0:v:0','-filter_threads','1','-vf',f'scale={W}:{H}:flags=area,format=gray',
             '-fps_mode','passthrough','-f','rawvideo','pipe:1']
    with subprocess.Popen(command,stdout=subprocess.PIPE) as proc:
        try:
            while True:
                buf=proc.stdout.read(W*H)
                if not buf:break
                if len(buf)!=W*H:raise ValueError('Short frame')
                yield np.frombuffer(buf,dtype=np.uint8).reshape((H,W))
            if proc.wait():raise ValueError('Decode failed')
        finally:
            if proc.poll() is None:proc.terminate()


def measure(a,b,c):
    # A darker or lighter middle frame. Suppress changes that simply moved
    # in one direction. Require the background to return to its old value.
    up=cv2.subtract(b,cv2.max(a,c))
    dn=cv2.subtract(cv2.min(a,c),b)
    pulse=cv2.max(up,dn)
    same=cv2.compare(cv2.absdiff(a,c),17,cv2.CMP_LE)
    hit=cv2.bitwise_and(same,cv2.compare(pulse,24,cv2.CMP_GE))
    pct=cv2.countNonZero(hit)*100/hit.size
    # Use overlapping regions so moving edges or column boundaries do not
    # decide which part of either eye gets reviewed.
    small=cv2.resize(hit,(W//4,H//4),interpolation=cv2.INTER_AREA)
    near=cv2.boxFilter(small,-1,(5,5),borderType=cv2.BORDER_CONSTANT)
    _,value,_,(x,y)=cv2.minMaxLoc(near)
    local=value*100/255
    avg=abs(float(cv2.mean(b)[0])-.5*(cv2.mean(a)[0]+cv2.mean(c)[0]))
    return pct,local,avg,round((x+.5)*4/W,3),round((y+.5)*4/H,3)


def scan(p,fingerprint):
    info,fps=inspect(p)
    delays=sorted(set((1,max(1,round(fps*.077)),max(2,round(fps*.145)))))
    buf=deque(maxlen=2*max(delays)+1)
    w,h=info['width'],info['height']
    # Evaluate both halves of any wide image at full temporal cadence, even
    # when a label is missing or the two eyes have different illumination.
    wide=w/h>=1.55
    scores={}
    shifts=[]
    n=0
    for img in frames(p):
        buf.append(img)
        if n>0:
            a=cv2.resize(buf[-2],(16,10),interpolation=cv2.INTER_AREA)
            b=cv2.resize(buf[-1],(16,10),interpolation=cv2.INTER_AREA)
            delta=cv2.absdiff(a,b)
            shifts.append((int(delta.max()),n,round(cv2.mean(delta)[0],2)))
        for k in delays:
            if n<2*k:continue
            a,b,c=buf[-1-2*k],buf[-1-k],img
            pct,local,avg,x,y=measure(a,b,c)
            score=max(pct*(2 if wide else 1)/3,local/35,avg/15 if pct>1 else 0)
            index=n-k
            row=(round(score,4),index,k,round(pct,3),round(local,2),round(avg,2),x,y)
            if index not in scores or scores[index]<row:scores[index]=row
        n+=1
    if n<3 or ('nb_frames' in info and int(info['nb_frames'])!=n):raise ValueError(('Frame accounting',n,info))
    local=[]
    for row in sorted(scores.values(),reverse=True):
        if not any(abs(row[1]-v[1])<fps*.38 for v in local):local.append(row)
        if len(local)==10:break
    # Rank bursts of rapid reversals separately from single flashes.
    buckets={i:0. for i in range(n)}
    for i,row in scores.items():
        if row[3]>=.42 or row[4]>=19:buckets[i]=min(3.,row[0])
    t=np.array(list(buckets.values()))
    run=np.convolve(t,np.ones(min(round(fps),len(t))),mode='same')
    return dict(version=SCHEMA,sha256=fingerprint,width=w,height=h,frames=n,fps=round(fps,5),
                delays=delays,peaks=local,bursts=round(float(max(run)),3),center=int(np.argmax(run)),
                flagged=sum(r[0]>=1 for r in scores.values()),meanChange=max(shifts,key=lambda r:r[2]),
                largestStep=max(shifts))


def priority(p):
    return (0 if p.name.startswith('Roadster-') else 1 if 'FC-QA-Terminal' in p.parts or
            'FC-Core-1.3.1' in p.parts else 2 if 'vehicle-showcase' in p.parts or
            'FC-Pool-Tour' in p.parts else 3, p.name.lower())


def videos():
    return sorted([p for p in OUT.rglob('*') if p.suffix.lower() in TYPES and '.writing.' not in p.name
                   and p.is_file() and p.resolve()==p and p.stat().st_size>0],key=priority)

def process(path):
    fp=digest(path)
    dest=CACHE/(fp+'.json')
    if dest.exists():
        row=json.loads(dest.read_bytes())
        if row.get('version')==SCHEMA and row.get('sha256')==fp:return row
    row=scan(path,fp)
    if digest(path)!=fp:raise ValueError('Clip changed during scan')
    temp=dest.with_suffix('.pending')
    if dest.resolve()!=dest or temp.resolve()!=temp:raise ValueError('Not a regular scratch path')
    try:
        temp.write_text(json.dumps(row,indent=1),encoding='utf8')
        temp.replace(dest)
    finally:temp.unlink(missing_ok=True)
    return row


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--only',default='')
    args=cli.parse_args()
    cv2.setNumThreads(1)
    if sys.platform=='win32':
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    CACHE.mkdir(exist_ok=True)
    if CACHE.resolve()!=CACHE:raise ValueError('Nonlocal cache')
    paths=[p for p in videos() if args.only.lower() in p.as_posix().lower()]
    print('Scanning',len(paths),'videos',flush=True)
    failures=[]
    for i,p in enumerate(paths,1):
        try:row=process(p)
        except (ValueError,OSError,subprocess.SubprocessError,RuntimeError) as error:
            failures.append(p)
            print('REVIEW',p.name,str(error)[:120],flush=True)
            continue
        if i<=3 or i%20==0:
            print(i,p.name,row['frames'],row['flagged'],row['peaks'][0],flush=True)
    print('Screened',len(paths)-len(failures),'of',len(paths))
    if failures:sys.exit(1)


if __name__=='__main__':main()
