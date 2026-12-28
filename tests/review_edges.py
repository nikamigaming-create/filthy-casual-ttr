"""Confirm edge alerts against native-resolution decoded pixels, without
altering a recording. Detect a dark strip extending inward from an image edge
that was visibly brighter just before and after the event.
"""
import cv2,json,sys
import numpy as np
from video_review import vf,OUT,INVENTORY,read

CACHE=vf.RAW/'border-confirm'


def viewport(image,which):
    h,w=image.shape[:2]
    if which=='left':return image[:,:w//2]
    if which=='right':return image[:,w//2:]
    if which=='panel':return image[24:1128,508:1540]
    return image


def edge_block(img,side):
    return {'T':img[:98],'B':img[::-1][:98],'L':img.T[:98],'R':img.T[::-1][:98]}[side]


def measure(stack,side):
    a,b,c=[edge_block(v,side) for v in stack]
    lost=(b<7)&(a>21)&(c>21)
    # A physical gap has to touch the edge. Permit a few antialias pixels.
    span=np.cumprod(b<8,axis=0,dtype=np.uint8)
    depths=(span*lost).sum(axis=0)
    return dict(medianDepth=round(float(np.median(depths)),1),
                depth90=round(float(np.percentile(depths,90)),1),
                widthPct=round(float(np.mean(depths>=5)*100),1),
                depth98=round(float(np.percentile(depths,98)),1))


def check(row):
    p=OUT/row['file']
    if row['sha256']!=vf.digest(p):raise ValueError('Changed film')
    events=[]
    for eye,log in row['eyes'].items():
        for score,i,k,side,_ in sorted(log['edges'],reverse=True)[:5]:
            events.append((i,k,eye,side))
    if not events:return []
    ids=sorted(set(x for i,k,_,_ in events for x in (i-k,i,i+k)))
    data={}
    v=cv2.VideoCapture(str(p),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    try:
        pos=0
        for frame in ids:
            if frame>pos+46:
                assert v.set(cv2.CAP_PROP_POS_FRAMES,frame)
                pos=frame
            while pos<frame:
                assert v.grab()
                pos+=1
            ok,a=v.read()
            assert ok and abs(v.get(cv2.CAP_PROP_POS_FRAMES)-1-frame)<.05
            gray=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)
            for i,k,eye,side in events:
                if frame in (i-k,i,i+k):data[frame,eye,side]=edge_block(viewport(gray,eye),side).copy()
            pos+=1
    finally:v.release()
    results=[]
    for i,k,eye,side in events:
        values=measure([data[x,eye,side] for x in (i-k,i,i+k)],'T')
        results.append(dict(frame=i,delay=k,eye=eye,edge=side,**values))
    return results


def main():
    if sys.platform=='win32':
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    cv2.setNumThreads(1)
    CACHE.mkdir(exist_ok=True)
    if CACHE.resolve()!=CACHE:raise ValueError('Not a local cache')
    rows=read(INVENTORY)['videos']
    total=0
    for r in sorted(rows,key=lambda x:not x['active']):
        if 'dark edge' not in r['flags']:continue
        dest=CACHE/(r['sha256']+'.json')
        if not dest.is_file():
            events=check(r)
            if dest.resolve()!=dest:raise ValueError('Bad output path')
            dest.write_text(json.dumps(events),encoding='utf8')
        total+=1
        if total%10==0:print(total,r['file'],flush=True)
    print(total,'with edge signals')

if __name__=='__main__':main()
