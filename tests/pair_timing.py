"""Measure the onset of visible white-ball motion in both final eyes.

The reviewer picks the center of the white highlight at the start of each
chapter of Shared-table.mp4. Supply four integers per --point, shooter x, y
then observer x, y. Re-run without points to recheck a published measurement.
This measures the recorded views, including rendering and presentation delay.
It does not measure packet round-trip time.
"""
import argparse
import itertools
import json
import cv2
import numpy as np

from qa_terminal_report import OUT, RAW, read, need, sha
from installer_loadout import paired_result, check_linked_game
from pair_inventory import verify as verify_inventory

VIDEO=OUT/'Shared-table.mp4'
REPORT=OUT/'Shared-timing.json'
SOURCE=RAW/'pair-coop-film.json'
TESTS=list(itertools.product((1,2,3),(-1,0,1),(-1,0,1),(12,22,35,50)))


def onset(windows):
    need(len(windows)>12,'Not enough visible frames')
    patches=np.asarray(windows,dtype=np.int16)
    loss=np.abs(patches-patches[0])
    hits=[]
    for radius,dx,dy,level in TESTS:
        x,y=4+dx,4+dy
        trace=loss[:,y-radius:y+radius+1,x-radius:x+radius+1].mean(axis=(1,2))
        changes=np.flatnonzero(trace>level)
        need(len(changes)>0,'No visible change')
        k=int(changes[0])
        need(k>=4 and k+9<=len(trace) and min(trace[k:k+9])>level,'Ambiguous white-ball departure')
        hits.append(k)
    need(len(set(hits))==1,'Review the initial highlight coordinates or camera movement')
    nominal=loss[:,2:7,2:7].mean(axis=(1,2))
    return dict(offset=k,priorMax=round(float(nominal[:k].max()),3),
                sustainedMin=round(float(nominal[k:k+9].min()),3))


def measure(points):
    film=read(VIDEO.with_suffix('.json'))
    data=read(SOURCE)
    need(film['sha256']==sha(VIDEO) and film['test']==sha(SOURCE) and film['frameRate']==24,
         'Different film or receipt')
    root=OUT.parents[1]
    need(paired_result(root,data,film['versions'],'coop') and data['reconnected'],'No verified exchange')
    events=data['observations']
    ids=[v['pid'] for v in data['clients']]
    need(len(points)==len(film['clips'])==check_linked_game(events,ids)==verify_inventory(events,ids)['addresses'],
         'Supply one pair of highlight coordinates per shot')
    shots=[]
    reader=cv2.VideoCapture(str(VIDEO))
    first=0
    try:
        need(reader.isOpened() and reader.get(cv2.CAP_PROP_FPS)==24,'Cannot open both views')
        for i,(xy,c) in enumerate(zip(points,film['clips'],strict=True),1):
            capture,=[e for e in events if e['label']=='paired eyes '+str(i)]
            n=c['frames']
            need(c['number']==i and n==capture['overlap'],'Unknown cut')
            a=c['active']
            order=(a,1-a)
            need(capture['shooter']==ids[a] and capture['views']==c['sources'],'Different seats')
            centers=[xy[:2],xy[2:]]
            for k,(x,y) in enumerate(centers):
                sx,sy=film['originX'][order[k]],film['originY']
                need(sx+4<=x<sx+film['view'][0]-4 and sy+4<=y<sy+film['view'][1]-4,'Point outside the selected eye')
            patches=[[],[]]
            for _ in range(n):
                ok,img=reader.read()
                need(ok and img.shape[:2]==(1152,2048),'Frame missing or rescaled')
                for k,(x,y) in enumerate(centers):
                    patches[k].append(cv2.cvtColor(img[y-4:y+5,x-4:x+5],cv2.COLOR_BGR2GRAY))
            x,y=[onset(p) for p in patches]
            streams=[capture['offsetsUs'][seat] for seat in order]
            for stream in streams:
                need(len(stream)==n and stream==sorted(stream),'Wrong source frame times')
            s,o=x['offset'],y['offset']
            skew=sorted(abs(a-b) for a,b in zip(*streams))
            need(round(skew[-1]/1000,3)==c['maxMs'] and round(skew[int((n-1)*.95)]/1000,3)==c['p95Ms'],
                 'Two-eye clock verification failed')
            left,right=streams
            shots.append(dict(number=i,shooter=('host','guest')[a],centers=xy,
                              shooterFrame=first+s,observerFrame=first+o,framesApart=o-s,
                              startFrame=first,approach=[x,y],maxSkewMs=c['maxMs'],p95SkewMs=c['p95Ms'],
                              delayMs=(right[o]-left[s])/1000,
                              intervalMs=[(right[o-1]-left[s])/1000,(right[o]-left[s-1])/1000]))
            first+=n
        need(first==film['frames'] and not reader.read()[0],'Unexpected footage')
    finally:
        reader.release()
    return dict(film=film['sha256'],test=film['test'],frameRate=24,variantsPerEye=len(TESTS),shots=shots,
                method='First sustained change at the initial cue-ball highlight in each right eye. Zero-based frames. Source timestamps bracket each onset. Timing includes game simulation and rendering.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--point',action='append',type=int,nargs=4)
    cli.add_argument('--publish',action='store_true')
    args=cli.parse_args()
    if args.point:
        result=measure(args.point)
    else:
        old=read(REPORT)
        result=measure([v['centers'] for v in old['shots']])
        need(result==old,'The published measurements differ from the film')
    for v in result['shots']:
        print(v['number'],v['shooterFrame'],v['observerFrame'],v['delayMs'],'ms',v['intervalMs'])
    if args.publish:
        stage=REPORT.with_suffix('.writing')
        need(all(p.resolve()==p and not p.is_symlink() for p in (REPORT,stage)),'Unexpected folder')
        try:
            stage.write_text(json.dumps(result,indent=2),encoding='utf-8')
            stage.replace(REPORT)
        finally:
            stage.unlink(missing_ok=True)
