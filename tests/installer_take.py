"""Run one bounded, silent, final-eye case in tests/installer_qa.py's private game."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import time
import threading
import numpy as np
from picture_director import send,ROOT,SESSION

RAW=ROOT/'work/release-audit'
GAME=ROOT/'work/package-qa'
def session_archive(live):
    edition=live.get('edition','Terminal')
    if edition=='Flashlight':return ROOT/'build/flashlight-download/Filthy-Flashlight-TTWVR-1.3.1.zip'
    if edition not in ('Core','Terminal'):raise ValueError('Unknown private installer')
    return ROOT/f'outputs/Filthy Casuals TTWVR 1.3.1 - {edition}.zip'


def read(path):
    # Live tracking state is rewritten every frame. Re-open an incomplete
    # snapshot briefly. A readable but different PID must still fail at once.
    retries=6 if path==SESSION/'state.json' else 0
    for attempt in range(retries+1):
        try:return json.loads(path.read_text())
        except (OSError,ValueError):
            if attempt==retries:return {}
            time.sleep(.015)


def lamp_light(frames,marks):
    """Share of each eye that the wrist lamp brightens, against the same pose with the light off."""
    def view(label):
        t=next(m['t'] for m in marks if m['label']==label)
        near=[f for f in frames if t-.7<=f['wallSeconds']<=t]
        return np.mean([np.frombuffer(base64.b64decode(f['luma96']),np.uint8) for f in near],axis=0).reshape(96,192)
    brighter=view('return to wrist')-view('native extinguished')>4
    return dict(left=round(float(brighter[:,:96].mean()),4),right=round(float(brighter[:,96:].mean()),4))


def run(label,case,args,seconds,fps,kbps,eye='stereo',encoder='libx264',busy=False,source_check=False):
    if any(p.resolve()!=p for p in (GAME,SESSION,RAW)):raise ValueError('Use private capture directories')
    RAW.mkdir(exist_ok=True)
    if not re.fullmatch('[a-z0-9-]{1,42}',label) or not 4<=seconds<=1200 or not 1<=fps<=30 or not 500<=kbps<=8000:
        raise ValueError('Check size and name')
    # Count on-disk entries without following junctions or Linux symlink targets.
    total=0
    for folder in (RAW,GAME,SESSION):
        for p in folder.rglob('*'):
            try:total+=p.lstat().st_size
            except FileNotFoundError:
                # The simulator publishes telemetry by renaming a temporary file.
                if folder!=SESSION or not p.name.endswith(('.tmp','.pending')):raise
    if source_check and seconds*fps>3000:raise ValueError('Use 3000 frames or fewer for the luminance check')
    luma_bytes=(26076 if eye=='stereo' else 13788) if source_check else 0
    if total+(seconds+4)*(kbps*125+fps*(500+luma_bytes))>900_000_000:
        raise RuntimeError(f'Finish reviewing the previous recording before continuing ({total} bytes in use)')
    output=RAW/(label+'.mp4')
    receipt=RAW/(label+'.check.json')
    stop=RAW/(label+'.stop')
    ready=output.with_suffix('.ready.json')
    live=read(GAME/'live.json')
    pid=live['pid']
    archive=session_archive(live)
    if live.get('host')!='1.3.1' or hashlib.sha256(archive.read_bytes()).hexdigest()!=live.get('archive'):
        raise RuntimeError('Installer has changed since launch')
    if (read(SESSION/'state.json').get('pid')!=pid or not (SESSION/'races-ready.json').exists()
        or (SESSION/'races-probe.json').exists() or (SESSION/'external-eye.flag').exists()):
        raise RuntimeError('Not a live private package session')
    for p in (output,output.with_suffix('.json'),stop,ready,receipt):
        if p.exists():raise FileExistsError(p)
    events=SESSION/'audit-events.jsonl'
    events.unlink(missing_ok=True)
    samples=[]
    previous_rack=read(SESSION/'pool-match-state.json').get('generation')
    finish=threading.Event()
    def sample():
        last=None
        while not finish.wait(.18):
            match=read(SESSION/'pool-match-state.json')
            if not match or (case=='pool_game' and match.get('generation')==previous_rack):continue
            board=read(SESSION/'pool-chalkboard.json')
            now={k:match[k] for k in ('generation','mode','rules','turn','shots','moving','inhand','lowest','winner','playerGroup','opponentGroup','breakShot','pointsA','pointsB') if k in match}
            balls=[i for i,v in enumerate(match.get('balls',[])) if v[4]]
            now.update(left=len(balls),liveBalls=balls,scores=board.get('scores'))
            if now!=last:
                samples.append(dict(t=round(time.perf_counter()-start,3),**now))
                last=now
    worker=threading.Thread(target=sample,daemon=True)
    result=None
    proc=None
    width,height=live.get('frameSize',(800,600))
    # This compositor can publish the entire composed right eye directly.
    # Diagnostic stereo runs still transport both eyes without cropping.
    feed='video mono' if eye=='right' else 'video on'
    send(['xr','spectator off',f'capture size {width} {height}','capture lens 0 0',feed])
    try:
        # Optional, scoped to this short recording and its encoder only.
        flags=subprocess.CREATE_NO_WINDOW
        if busy:flags|=subprocess.ABOVE_NORMAL_PRIORITY_CLASS
        proc=subprocess.Popen([sys.executable,'-B',str(ROOT/'tests/record-eyes.py'),'--pid',str(pid),
                *(['--busy'] if busy else []),
                *(['--source-check'] if source_check else []),
                '--eye',eye,'--encoder',encoder,'--threads','2','--fps',str(fps),'--seconds',str(seconds),'--max-kbps',str(kbps),
                '--out',str(output),'--stop-file',str(stop)],creationflags=flags,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        end=time.monotonic()+15
        while proc.poll() is None and time.monotonic()<end:
            if read(ready).get('pid')==pid:break
            time.sleep(.06)
        else:raise RuntimeError('No live final-eye recorder')
        start=read(ready)['startQpcSeconds']
        if case.startswith('pool_'):worker.start()
        result=send(['case','audit',case,*args],timeout=seconds+40)
        time.sleep(.7)
    finally:
        finish.set()
        if worker.is_alive():worker.join(2)
        stop.touch()
        try:
            if proc is not None:
                try:console=proc.communicate(timeout=35)[0]
                except subprocess.TimeoutExpired:
                    proc.kill()
                    console=proc.communicate()[0]
                if proc.returncode:print('Recorder failed',proc.returncode,console[-1400:].decode('utf8','replace'))
        finally:
            if (SESSION/'races-ready.json').is_file():
                try:send(['xr','video off'],timeout=6)
                except (SystemExit,OSError):pass
            for p in (stop,ready):p.unlink(missing_ok=True)
    meta=read(output.with_suffix('.json'))
    marks=[json.loads(l) for l in events.read_text(encoding='utf-8').splitlines()] if events.is_file() else []
    for m in marks:m['t']=round(m['t']-start,3)
    record=dict(label=label,case=case,args=args,session=live,events=marks,reply=result,table=samples,
                capture={k:v for k,v in meta.items() if k!='frames'})
    if case.startswith('pool_'):record['matchEnd']=read(SESSION/'pool-result.json')
    frames=meta.get('frames',[])
    if source_check:
        size=24576 if eye=='stereo' else 12288
        if not frames or any(len(f.get('luma96',''))!=size for f in frames):
            raise ValueError('Missing pre-encode samples')
        record['lumaSha256']=hashlib.sha256(''.join(f['luma96'] for f in frames).encode('ascii')).hexdigest()
        if any('transaction' in f for f in frames):
            joined=[f['transaction'] for f in frames]
            record['transactionSha256']=hashlib.sha256(json.dumps(joined,sort_keys=True).encode()).hexdigest()
    record.update(stereoPairs=sum(f['projectionViews']==2 for f in frames),frameCount=len(frames),
                  duplicates=sum(b['sourceFrame']==a['sourceFrame'] for a,b in zip(frames,frames[1:])),
                  gaps=sum(b['sourceFrame']<a['sourceFrame'] for a,b in zip(frames,frames[1:])))
    if output.is_file():
        with output.open('rb') as stream:
            record['videoSha256']=hashlib.file_digest(stream,'sha256').hexdigest()
    record['sameSession']=read(GAME/'live.json')==live
    record['accepted']=False
    receipt.write_text(json.dumps(record,indent=2))
    print('Reply',result,'Frames',len(frames),'stereo',record['stereoPairs'],'markers',len(marks),
          'repeats',record['duplicates'],'max lag',round(max((f['wallSeconds']-i/fps for i,f in enumerate(frames)),default=0),3),flush=True)
    if (result!=[] or not marks or marks[-1]['label']!='complete' or not frames or proc.returncode
        or not record['sameSession'] or not record.get('videoSha256')
        or marks[0]['label']!='begin' or marks[0]['pid']!=pid or marks[0]['case']!=case
        or marks[0]['args']!=args or marks[-1]['case']!=case or sum(m['label']=='begin' for m in marks)!=1
        or meta['pid']!=pid or meta['eye']!=eye or meta['audio'] or record['gaps']
        or meta.get('source')!='private simulator final composited stereo'
        or meta.get('width')!=width*(2 if eye=='stereo' else 1) or meta.get('height')!=height
        or record['duplicates']>=len(frames)-1
        or marks[-1]['t']>frames[-1]['wallSeconds']+.1 or record['stereoPairs']!=len(frames)):
        raise SystemExit('Case or final-eye evidence failed. See '+str(receipt))
    if case=='lamp' and source_check:
        record['lampLight']=lamp_light(frames,marks)
        receipt.write_text(json.dumps(record,indent=2))
        print('Lamp brightens',record['lampLight'],flush=True)
        if eye!='stereo' or min(record['lampLight'].values())<.02:
            raise SystemExit('The lamp is on but lights nothing. See '+str(receipt))
    record['accepted']=True
    receipt.write_text(json.dumps(record,indent=2))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('case')
    cli.add_argument('args',nargs='*')
    cli.add_argument('--eye',choices=('stereo','right'),default='stereo')
    cli.add_argument('--encoder',choices=('libx264','h264_nvenc'),default='libx264')
    cli.add_argument('--busy',action='store_true',help='Give the short recording and encoder above-normal priority')
    cli.add_argument('--source-check',action='store_true',help='Record private per-frame eye brightness before encoding')
    cli.add_argument('--seconds',type=int,default=120)
    cli.add_argument('--fps',type=int,default=12)
    cli.add_argument('--kbps',type=int,default=2400)
    run(**vars(cli.parse_args()))
