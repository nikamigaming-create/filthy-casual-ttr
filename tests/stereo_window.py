"""Bounded composed-eye QA for a single action. Keep no movies after inspection."""
import contextlib
import json
from pathlib import Path
import subprocess
import sys
import time


def verify(meta,pid,minimum):
    frames=meta['frames']
    if (meta['pid']!=pid or meta['eye']!='stereo' or
            meta['source']!='private simulator final composited stereo' or meta['ffmpegExit'] or
            meta['fps']<=0 or meta['encodedFrames']!=len(frames) or len(frames)<max(2,meta['fps']*minimum) or
            any(f['projectionViews']!=2 or f['readRetryExhausted'] or f['qpcFrequency']<=0 for f in frames)):
        raise RuntimeError('Missing composed-eye samples')
    ids=[f['sourceFrame'] for f in frames]
    stamps=[f['sourceQpc']/f['qpcFrequency'] for f in frames]
    # Count the sampling interval of the last frame, with one frame of jitter.
    if stamps[-1]-stamps[0] < minimum-2/meta['fps']:
        raise RuntimeError('Insufficient time in the composed-eye feed')
    if any(a>b for a,b in zip(ids,ids[1:])) or any(a>b for a,b in zip(stamps,stamps[1:])):
        raise RuntimeError('Out of order final-eye sample')
    repeats=sum(a==b for a,b in zip(ids,ids[1:]))
    gaps=[b-a for a,b in zip(stamps,stamps[1:])]
    longest=max(gaps)
    if repeats!=meta['repeatedFrames'] or repeats>len(frames)*.05 or longest>.25:
        at=gaps.index(longest)+1
        raise RuntimeError(f'Uneven stereo feed, {repeats} repeats among {len(frames)} frames, '
                           f'longest gap {longest:.3f}s at frame {at}')
    return len(frames),repeats


def pixels(frames,require_motion=True):
    import numpy as np
    if len(frames)<2:
        raise RuntimeError('Missing stereo pairs')
    if np.array_equal(frames[:,:,0,:],frames[:,:,1,:]):
        raise RuntimeError('Identical left and right images throughout')
    movement=[]
    for i in (0,1):
        eye=frames[:,:,i,:].astype(np.float32)
        if (eye.std(axis=(1,2))<3).any():
            raise RuntimeError(f'Blank stereo eye {i}')
        delta=np.abs(eye[1:]-eye[:-1]).mean(axis=(1,2))
        movement.append(round(float(np.percentile(delta,95)),2))
    if require_motion and min(movement)<.2:
        raise RuntimeError('No visible motion in an eye')
    return movement


def display_pixels(frames):
    """Catch a frozen world or the old black right/bottom margins in either eye."""
    import numpy as np
    movement=pixels(frames)
    for i in (0,1):
        eye=frames[:,:,i,:]
        for edge in (eye[:,24:96,88:104],eye[:,96:112,22:90]):
            if np.max(edge.std(axis=(1,2)))<2:
                raise RuntimeError(f'Blank display edge in eye {i}')
    return movement


def check_display(clip):
    import numpy as np
    result=subprocess.run(['ffmpeg','-v','error','-i',str(clip),'-vf','scale=224:120',
                           '-pix_fmt','gray','-f','rawvideo','-'],stdout=subprocess.PIPE,timeout=24,check=True)
    print('Stereo movement',display_pixels(np.frombuffer(result.stdout,dtype=np.uint8).reshape(-1,120,2,112)),flush=True)


def bottle_indices(meta,marks):
    # Match each full tilt, replacement, and empty tilt to the corresponding
    # composed stereo frame. The runtime and Stopwatch share Windows QPC.
    frames=meta['frames']
    if len(marks)!=12 or any(a>=b for a,b in zip(marks,marks[1:])):
        raise RuntimeError('Missing drink pose samples')
    indices=[]
    for tick in marks:
        i=min(range(len(frames)),key=lambda j:abs(frames[j]['sourceQpc']-tick))
        if abs(frames[i]['sourceQpc']-tick)>.2*frames[i]['qpcFrequency'] or (indices and i<=indices[-1]):
            raise RuntimeError('Missing composed view at drink handoff')
        indices.append(i)
    return indices


def review(clip,label=None,indices=None):
    # Decode the whole take at reduced spatial resolution. Inspect both halves,
    # rather than inferring world coverage from the projection count alone.
    import numpy as np
    command=['ffmpeg','-v','error','-i',str(clip)]
    result=subprocess.run(command+['-vf','scale=224:120','-pix_fmt','gray','-f','rawvideo','-'],
                          stdout=subprocess.PIPE,timeout=24,check=True)
    frames=np.frombuffer(result.stdout,dtype=np.uint8).reshape(-1,120,2,112)
    movement=pixels(frames,require_motion=label is not None)
    if label is None:return len(frames),movement
    if indices:
        selected='+'.join(f'eq(n,{i})' for i in indices)
        vf=f"select='{selected}',scale=1120:-2,tile=3x4"
    else:
        # Six evenly spaced pairs from the same continuous take.
        start=len(frames)//12
        stride=max(1,len(frames)//6)
        vf=f"select='gte(n,{start})*not(mod(n-{start},{stride}))',scale=1216:-2,tile=2x3"
    subprocess.run(command+['-y','-vf',vf,'-frames:v','1',str(clip.parent/(label+'.jpg'))],
                   timeout=25,check=True)
    import os, shutil
    if os.environ.get('FC_REVIEW_SHEETS')=='1' and label in {
            'book-contacts-stereo','center-cap-stereo','wheel-pages-stereo','wheel-daylight-stereo','rim-stereo','road-stereo',
            'automatic-stereo','wrist-tour-stereo','bottle-handoff-stereo','bottle-half-stereo','bottle-grip-stereo',
            'bottle-grip-rejected','trail-buttercup','trail-deathclaw'}:
        target=clip.parent.parent/'eye-review'
        target.mkdir(exist_ok=True)
        shutil.copyfile(clip.parent/(label+'.jpg'),target/(label+'.jpg'))
    return len(frames),movement


@contextlib.contextmanager
def sample(session,xr,pid,label,limit,minimum):
    bottles=label in ('bottle-handoff-stereo','bottle-half-stereo','bottle-grip-stereo')
    if not 1<=minimum<=limit<=(105 if bottles else 45):
        raise ValueError('Review duration')
    clip=session/'motion.mp4'
    stop=clip.with_suffix('.stop')
    meta=clip.with_suffix('.json')
    if any(p.exists() for p in (clip,stop,meta)):
        raise RuntimeError('Occupied stereo capture')
    xr('video on')
    cmd=[sys.executable,str(Path(__file__).with_name('record-eyes.py')),
         '--pid',str(pid),'--eye','stereo','--fps','12','--seconds',str(limit),
         '--out',str(clip),'--stop-file',str(stop)]
    try:
        with subprocess.Popen(cmd,stdout=subprocess.DEVNULL) as proc:
            try:
                yield
            finally:
                stop.touch()
                try:proc.wait(timeout=22)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
        if proc.returncode:
            raise RuntimeError(f'No usable final-eye recording of {label}')
        data=json.loads(meta.read_text())
        try:
            count,repeats=verify(data,pid,minimum)
        except RuntimeError as error:
            # A frame-time hitch does not invalidate a separate still at
            # another time. Only inspect complete, ordered final-eye pairs.
            # Always propagate the original rejection for the motion test.
            marks=session/'bottle-poses.txt'
            if label=='bottle-grip-stereo' and str(error).startswith('Uneven stereo feed') and marks.is_file():
                try:
                    indices=bottle_indices(data,list(map(int,marks.read_text(encoding='utf-8-sig').splitlines())))
                    decoded,_=review(clip,'bottle-grip-rejected',indices)
                    if decoded==len(data['frames']):
                        print('Rejected grip recording, diagnostic stills at',indices,flush=True)
                except (RuntimeError,ValueError,subprocess.SubprocessError) as exc:
                    print('Grip diagnostic unavailable',exc,flush=True)
            raise
        indices=None
        if bottles:
            marks=session/'bottle-poses.txt'
            indices=bottle_indices(data,list(map(int,marks.read_text(encoding='utf-8-sig').splitlines())) if marks.is_file() else [])
        decoded,motion=review(clip,label,indices)
        if decoded!=count:raise RuntimeError('Truncated stereo clip')
        print('Stereo window',label,'frames',count,'repeated',repeats,'motion',motion,flush=True)
    finally:
        xr('video off')
        for path in (clip,stop,meta):
            path.unlink(missing_ok=True)


def drive(session,xr,pid,road,speed,state,rim=False):
    first=state('vehicle-state.json')
    hub,edge,top=(first[k] for k in ('center','right','up'))
    def angle(sine,ms):
        poses=[]
        for side,sign in [('l',-1),('r',1)]:
            xyz=[a+sign*((1-sine*sine)**.5*(b-a)+sine*(d-a)) for a,b,d in zip(hub,edge,top)]
            xyz[1]-=.2
            poses.append(f'hand {side} to grip '+ ' '.join(map(str,xyz))+' 0 0 0 '+str(ms))
        xr(*poses)
    if rim:
        angle(0,850)
        time.sleep(1.15)
        xr('grip l 1','grip r 1')
        time.sleep(.75)
        if state('vehicle-state.json').get('grabbed')!=[1,1]:
            raise RuntimeError('Expected two hands on wheel')
    window_start=road()['tick']
    with sample(session,xr,pid,'rim-stereo' if rim else 'road-stereo',39,30):
        try:
            for index in range(6):
                sign=1 if index%2==0 else -1
                start=road()
                xr('trigger r .48',f'stick l {0 if rim else sign*.29} 0',
                   f'head to {sign*.035} 1.12 0 {-sign*16} -17 0 1450')
                if rim:angle(.24*sign,900)
                time.sleep(1.5)
                moving=road()
                time.sleep(.55)
                end=road()
                if rim:
                    car=state('vehicle-state.json')
                    if car.get('grabbed')!=[1,1] or car['knees']>.01:
                        raise RuntimeError('Lost wheel or raised knees during grip')
                    angle(0,950)
                xr('trigger r 0','stick l 0 0','trigger l 1','head to 0 1.12 0 0 -22 0 1200')
                time.sleep(1.45)
                stopped=road()
                time.sleep(1.15)
                after=road()
                xr('trigger l 0')
                time.sleep(.8)
                yaw=(end['angle']-start['angle']+180)%360-180
                pace,final=speed(moving,end),speed(stopped,after)
                print('Stereo road',index,round(yaw,2),round(pace,3),round(final,3),flush=True)
                if not abs(yaw)>1 or pace<=1 or final>=.12:
                    raise RuntimeError('Incomplete turn or braking')
        finally:
            xr('trigger l 0','trigger r 0','stick l 0 0')
            if rim:xr('grip l 0','grip r 0')
    if rim:
        import numpy as np
        lines=(session/'rim-contact.csv').read_text().splitlines(True)
        points=np.loadtxt([line for line in lines if line.endswith('\n')],delimiter=',',ndmin=2)
        lines=(session/'rim-knees.csv').read_text().splitlines(True)
        knees=np.loadtxt([line for line in lines if line.endswith('\n')],delimiter=',',ndmin=2)
        knees=knees[knees[:,0]>=window_start]
        if len(knees)<300 or knees[-1,0]-knees[0,0]<30000:
            raise RuntimeError('Incomplete seated knee trace')
        for h in (0,1):
            contact=points[(points[:,1]==h)&(points[:,0]>=window_start)]
            if len(contact)<300 or contact[-1,0]-contact[0,0]<30000:
                raise RuntimeError('Incomplete wheel trace')
            cm=contact[:,3]/.6999125
            print('Rim hand',h,len(cm),'p95 and max cm',np.percentile(cm,[95,100]).round(2).tolist(),flush=True)
            if not np.isfinite(cm).all() or cm.max()>=5:raise RuntimeError('Palm missed rim')
            gaps=knees[:,1+h*2:3+h*2]/.6999125
            print('Rim knee',h,'min/median cm to rim and palm',np.percentile(gaps,[0,50],axis=0).round(2).tolist(),flush=True)
            if not np.isfinite(gaps).all() or gaps.min()<10:
                raise RuntimeError('Roadster knee joint too close to a steering contact')
        # Same publication as the seated knee distances. At the default
        # seat, the Roadster center stack starts at Y -20.4 and the wall
        # ahead of the left toe at -3.8. These are joint clearances, not a
        # substitute for stereo review of the actual clothing mesh.
        lines=(session/'seat-fit.csv').read_text().splitlines(True)
        pose=np.loadtxt([line for line in lines if line.endswith('\n')],delimiter=',',ndmin=2)
        pose=pose[(pose[:,2]==20)&(pose[:,0]>=window_start)&(pose[:,0]<=knees[-1,0])]
        if len(pose)<300 or pose[-1,0]-pose[0,0]<30000:
            raise RuntimeError('Incomplete Roadster seat trace')
        clear=np.column_stack((-20.4-pose[:,13],-3.8-pose[:,22]))/.6999125
        print('Rim cabin minimum cm to console and wall',clear.min(0).round(2).tolist(),flush=True)
        if not np.isfinite(clear).all() or clear.min()<7:
            raise RuntimeError('Seated knee or toe too close to the Roadster interior')
