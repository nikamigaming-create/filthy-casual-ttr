"""Bounded, composed right-eye photography on the private QA profile."""
from __future__ import annotations
import json
import os
import math
import re
import time
import sys
import subprocess
from waste_playtest import WORK,REGIONS,GATES

BIN=WORK/'shots'

def shot(q,name,seconds,motion,rate=24,*,sound=False):
    if not re.fullmatch('[a-z0-9-]+',name) or not 1<=seconds<=33:raise ValueError(name)
    BIN.mkdir(exist_ok=True)
    # Never expose an unfinished clip for review. Windows keeps a reading
    # decoder's handle open, which can otherwise block the audio replacement.
    finished=BIN/(name+'.mp4')
    target=BIN/(name+'.recording.mp4')
    ready=target.with_suffix('.ready.json')
    info=target.with_suffix('.json')
    if sum(f.stat().st_size for f in WORK.rglob('*') if f.is_file())+(seconds+4)*2_900_000>760_000_000:
        raise RuntimeError('Review and retire previous takes before recording')
    target.unlink(missing_ok=True)
    ready.unlink(missing_ok=True)
    info.unlink(missing_ok=True)
    q.xr('video '+getattr(q,'video_mode','on'))
    accepted=False
    audio=None
    packets=target.with_suffix(".packets")
    try:
        if sound:
            packets.unlink(missing_ok=True)
            audio=subprocess.Popen([str(q.root/'build/game-audio.exe'),str(q.pid),str(packets),str(seconds+4)],
                                   stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
            if audio.stdout.readline().strip()!=b'ready':raise RuntimeError('Game sound activation failed')
        cmd=[sys.executable,str(q.root/'tests/record-eyes.py'),'--eye','right','--pid',str(q.pid),
             '--encoder',getattr(q,'encoder','h264_nvenc'),'--max-kbps',str(getattr(q,'kbps',15000)),'--fps',str(rate),'--seconds',str(seconds),'--out',str(target)]
        proc=subprocess.Popen(cmd,creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL)
        try:
            for _ in range(220):
                if ready.exists() and ready.stat().st_size:break
                if proc.poll() is not None:raise RuntimeError('No final eye')
                time.sleep(.045)
            else:raise RuntimeError('Waiting for the final eye')
            motion()
        finally:
            try:status=proc.wait(timeout=seconds+12)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
        if status:raise RuntimeError('The take failed')
        meta=json.loads(info.read_text())
        frames=meta['frames']
        if (meta['pid']!=q.pid or meta['eye']!='right' or meta['transportVersion']!=2 or
            any(f['projectionViews']!=2 for f in frames) or len(frames)!=rate*seconds or
            meta['width']<774 or meta['height']<828):raise RuntimeError('Not a complete right eye')
        print('Take',name,len(frames),'frames',meta['width'],meta['height'],'repeats',meta['repeatedFrames'],
              'seconds',round(meta['wallSeconds'],2),flush=True)
        if abs(frames[-1]['wallSeconds']-seconds)>.45 or meta['repeatedFrames']>len(frames)*(.6 if name.startswith('check-') else float(os.getenv('FC_QA_REPEATS','.1'))):
            raise RuntimeError(('Dropped recording cadence',name,frames[-1]['wallSeconds'],meta['repeatedFrames']))
        if audio:
            if audio.wait(timeout=9):raise RuntimeError('Game sound capture failed')
            from game_sound import mux
            try:mux(target,meta)
            except RuntimeError as quiet:
                # A still moment can be truly silent. Only the picture's own scenes accept that.
                if str(quiet)!='No game signal' or not getattr(q,'silence_ok',False):raise
                print('Silent take',name,flush=True)
        target.replace(finished)
        info.replace(finished.with_suffix('.json'))
        accepted=True
    finally:
        if audio:
            if audio.poll() is None:
                audio.kill()
                audio.wait()
            packets.unlink(missing_ok=True)
            for ext in ('.wav','.mux.mp4'):target.with_suffix(ext).unlink(missing_ok=True)
        q.xr('video off')
        ready.unlink(missing_ok=True)
        if not accepted:
            target.unlink(missing_ok=True)
            info.unlink(missing_ok=True)

def pan(q,yaw,pitch,ms,x=0,y=1.14,z=0,roll=0):
    q.xr(f'head to {x} {y} {z} {yaw} {pitch} {roll} {ms}')
def look(q,yaw,pitch,x=0,y=1.14,z=0,roll=0):
    q.xr(f'head pose {x} {y} {z} {yaw} {pitch} {roll}')
def nod(q,seconds,p0,p1):
    look(q,*p0)
    time.sleep(.8)
    return lambda:pan(q,*p1[:2],int((seconds-.15)*1000),*p1[2:])

def drive_in(q,car):
    q.go('set GameHour to 16.86')
    q.head(-7)
    time.sleep(.8)
    origin=q.state('road-motion.json')
    def dash():
        q.xr('trigger r .76')
        pan(q,-10,-9,2750,-.044,1.152,-.024)
        time.sleep(2.65)
        pan(q,3,-7,2230,.014,1.17,-.019)
        time.sleep(2.15)
        pan(q,0,-4,3780,.005,1.19,-.042)
        time.sleep(4.65)
        pan(q,-4,-10,3470,-.038,1.15,-.024)
        time.sleep(3.6)
    try:
        shot(q,'sandy',14,dash)
    finally:
        q.xr('trigger r 0','trigger l 1')
        time.sleep(1.5)
        q.xr('trigger l 0')
    ended=q.state('road-motion.json')
    print('Highway distance',origin,ended,flush=True)
    q.assert_(origin['y']-ended['y']>8500,'Must drive on native wheels')
    q.assert_(abs(ended['x'])<339,('Left the road',ended))
    q.xr('btn b press 340')
    time.sleep(3.2)
    from waste_cases import probe
    q.assert_(not probe(q,car),'Exit')
    q.head(-8)
    q.move(REGIONS[0].world+14,-1530,-64,13,90,3)
    q.snap('pullin')
    q.move(REGIONS[0].world+8,0,-1220,14,343,3)
    q.snap('plaza')
    q.move(REGIONS[0].world+0x100,-79,1250,13,180,3)
    q.snap('trap')
