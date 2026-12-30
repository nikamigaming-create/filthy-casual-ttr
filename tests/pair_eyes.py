"""Short, silent proof from each game. Only the two private composed feeds qualify."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work/release-audit'
RAW=WORK/'linked-eyes'
FPS=24
SIZE=(774,828)


def require(ok,why):
    if not ok:raise RuntimeError(why)


def read(f):
    try:return json.loads(f.read_bytes())
    except (OSError,ValueError):return {}


def verify(path,pid,begin,end):
    d=read(path.with_suffix('.json'))
    ready=read(path.with_suffix('.ready.json'))
    frames=d.get('frames',[])
    require(d.get('source')=='private simulator final composited stereo' and
            d.get('pid')==pid==ready.get('pid') and d.get('transportVersion')==2 and
            d.get('eye')=='right' and not d.get('audio',True) and d.get('ffmpegExit')==0 and
            (d.get('width'),d.get('height'))==SIZE and d.get('fps')==FPS and
            len(frames)==d.get('encodedFrames') and len(frames)>=FPS*2,'Invalid private right eye')
    start=ready['startQpcSeconds']
    stamps=[r['sourceQpc']/r['qpcFrequency'] for r in frames]
    require(all(r.get('projectionViews')==2 and r.get('layers',0)>0 for r in frames)
            and all(a['sourceFrame']<=b['sourceFrame'] for a,b in zip(frames,frames[1:]))
            and all(a<=b for a,b in zip(stamps,stamps[1:])) and stamps[0]<=begin<end<=stamps[-1]+.2
            and stamps[0]>=start-1 and d['repeatedFrames']<len(frames)*.4 and
            end<=start+len(frames)/FPS+.18,'Dropped or stale paired view')
    return dict(pid=pid,file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                start=start,first=stamps[0],last=stamps[-1],n=len(frames),repeats=d['repeatedFrames'],
                sampled=stamps,
                fps=FPS,width=SIZE[0],height=SIZE[1],eye='right',source=d['source'],audio=False)


@contextmanager
def capture(shooter,observer,match,log):
    turn=match['shots']+1
    if os.getenv('FC_PAIR_EYES')!='1' or not match.get('linkSeat') or turn>3:
        yield
        return
    pair=sorted((shooter,observer),key=lambda c:c.seat)
    require([c.seat for c in pair]==[1,2] and len({c.pid for c in pair})==2 and turn in (1,2,3) and
            os.getenv('FC_QA_PACKAGE')=='1' and os.getenv('FC_QA_PAIR_131') in ('coop','pool') and
            os.getenv('FC_PAIR_FILM')=='0','Unexpected recording request')
    require(RAW.resolve()==RAW and all(Path(c.dir).resolve()==ROOT/'work/private-playtest'/str(c.seat) for c in pair),
            'Unverified private profile')
    RAW.mkdir(exist_ok=True)
    for p in [WORK,ROOT/'work/private-playtest',ROOT/'work/package-qa']:
        require(p.resolve()==p,'Invalid game workspace')
    total=0
    for p in [WORK,ROOT/'work/private-playtest',ROOT/'work/package-qa']:
        for f in p.rglob('*'):
            try:total+=f.lstat().st_size
            except FileNotFoundError:pass
    require(total+49_000_000<900_000_000,'Review prior takes first')
    stop=RAW/'end.stop'
    clips=[RAW/f'shot{turn}-seat{c.seat}.mp4' for c in pair]
    files=[f for clip in clips for f in (clip,clip.with_suffix('.json'),clip.with_suffix('.ready.json'))]+[stop]
    require(all(p.resolve()==p and not p.exists() for p in files),'Previous take pending review')
    jobs=[]
    accepted=False
    try:
        for c,clip in zip(pair,clips,strict=True):
            c.send('spectator off\ncapture size 774 828\ncapture lens 0 0\nvideo mono','command.txt')
            jobs.append(subprocess.Popen([sys.executable,'-B',ROOT/'tests/record-eyes.py',
                '--busy','--pid',str(c.pid),'--eye','right','--encoder','h264_nvenc','--fps',str(FPS),
                '--threads','2','--max-kbps','5480','--seconds','30','--stop-file',stop,'--out',clip],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW))
        for _ in range(185):
            require(all(j.poll() is None for j in jobs),'Paired compositor unavailable')
            if all(read(clip.with_suffix('.ready.json')).get('pid')==c.pid for c,clip in zip(pair,clips)):break
            time.sleep(.06)
        else:raise RuntimeError('Missing paired final eye')
        time.sleep(1.85)
        begin=time.perf_counter()
        yield
        end=time.perf_counter()
        time.sleep(.58)
        stop.touch()
        require(all(j.wait(timeout=18)==0 for j in jobs),'One eye failed to encode')
        views=[verify(clip,c.pid,begin,end)for c,clip in zip(pair,clips)]
        # Discard a fixed 750 ms of encoder startup in both views before
        # the stroke starts. Never cut time out of a player's turn.
        start=max(v['start'] for v in views)+.75
        stamps=[v.pop('sampled')[round((start-v['start'])*FPS):] for v in views]
        common=min(map(len,stamps))
        offsets=[[round((q-start)*1e6) for q in channel[:common]] for channel in stamps]
        skew=sorted(abs(a-b)*.001 for a,b in zip(*offsets,strict=True))
        require(len(skew)>FPS*2,'Views do not overlap')
        log('paired eyes',dict(shooter=shooter.pid,turn=turn,begin=begin,end=end,rack=match['linkRack'],
            site=match['linkSite'],views=views,overlap=len(skew),offsetsUs=offsets,maxMs=round(skew[-1],3),
            p95Ms=round(skew[int((len(skew)-1)*.95)],3)))
        accepted=True
    finally:
        stop.touch(exist_ok=True)
        for j in jobs:
            try:j.wait(timeout=12)
            except subprocess.TimeoutExpired:
                j.kill()
                j.wait()
        for c in pair:
            try:c.send('video off','command.txt')
            except (OSError,RuntimeError):pass
        for p in files:
            if p.resolve()==p and not (accepted and p in clips):p.unlink(missing_ok=True)
