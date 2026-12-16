"""Record both verified final-eye feeds and the first game audio, on the common QPC clock."""
import json
import os
import subprocess as sp
import sys
import time
from game_sound import mux


def record(root, session):
    pids=json.loads((session/'record-pair').read_text())
    if len(set(pids))!=2 or len(pids)!=2:raise RuntimeError('Expected separate games')
    stop=session/'end-pair'
    clips=[session/f'peer{i}.mp4' for i in (1,2)]
    jobs=[]
    def launch(cmd):
        proc=sp.Popen(cmd,stdout=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW)
        jobs.append(proc)
        return proc
    try:
        audio=launch([root/'build/game-audio.exe',str(pids[0]),clips[0].with_suffix('.packets'),'38',stop])
        if audio.stdout.readline().strip()!=b'ready':raise RuntimeError('No game audio')
        for pid,clip in zip(pids,clips):
            launch([sys.executable,root/'tests/record-eyes.py','--encoder','h264_nvenc','--eye','right',
                    '--fps','24','--pid',str(pid),'--out',clip,'--seconds','32','--stop-file',stop])
        for _ in range(180):
            if all(clip.with_suffix('.ready.json').exists() for clip in clips):break
            if any(p.poll() is not None for p in jobs):raise RuntimeError('Missing eye')
            time.sleep(.05)
        else:raise RuntimeError('No final eye')
        (session/'rolling').touch()
        for _ in range(320):
            if stop.exists() or (session/'done').exists():break
            time.sleep(.1)
        if not stop.exists():raise RuntimeError('Exchange incomplete')
        for job in jobs:
            if job.wait(timeout=8):raise RuntimeError('Capture error')
        meta=[json.loads(c.with_suffix('.json').read_text()) for c in clips]
        starts=[]
        for pid,m in zip(pids,meta):
            print('Right eye',pid,m['encodedFrames'],m['repeatedFrames'],flush=True)
            if m['pid']!=pid or m['eye']!='right' or any(f['projectionViews']!=2 for f in m['frames']):
                raise RuntimeError('Wrong source')
            first=m['frames'][0]
            starts.append(first['sourceQpc']/first['qpcFrequency'])
        mux(clips[0],meta[0])
        offsets=[max(starts)-t for t in starts]
        print('Trim on QPC',offsets,flush=True)
        mode=os.environ.get('FC_VAULT_MODE')
        if mode:target=session/'vault.mp4'
        tmp=session/'combined.mp4'
        args=[]
        for c,t in zip(clips,offsets):args.extend(['-ss',str(t),'-i',c])
        font="drawtext=fontfile='C\\:/Windows/Fonts/bahnschrift.ttf'"
        vf=("[0:v][1:v]hstack=shortest=1,scale=1536:-2:flags=lanczos,pad=1536:920:0:48:color=0x111917,"
            +font+":text='PLAYER ONE    /    RIGHT EYE':x=24:y=13:fontcolor=0xffce67:fontsize=23,"
            +font+":text='PLAYER TWO    /    RIGHT EYE':x=792:y=13:fontcolor=0xffce67:fontsize=23,"
            +font+":text='FILTHY CASUALS    /    TWO LOCAL GAMES    /    XR SIMULATOR    /    SESSION':x=(w-text_w)/2:y=881:fontsize=20:fontcolor=0xf6e2bc[v]")
        if mode:
            label={'coop':'CO-OP','pool':'POOL','truck':'ARMY TRUCK','crew':'SUNNY + REX','horse':'BUTTERCUP','plane':'JEAN PLANE','tdm':'TEAM DEATHMATCH','ffa':'FREE FOR ALL'}[mode]
            vf=vf.replace('SESSION','VAULT-TEC    /    '+label)
        sp.run(['ffmpeg','-nostdin','-v','error','-xerror',*args,'-filter_complex',vf,'-map','[v]','-map','0:a',
                '-c:v','libx264','-preset','veryfast','-crf','18','-c:a','aac','-b:a','192k','-shortest','-movflags','faststart',tmp],check=True,timeout=24)
        sp.run(['ffmpeg','-v','error','-xerror','-i',tmp,'-f','null','-'],check=True)
        tmp.replace(target)
        (session/'recorded').touch()
    finally:
        stop.touch()
        for job in jobs:
            if job.poll() is None:
                job.kill()
                job.wait()
