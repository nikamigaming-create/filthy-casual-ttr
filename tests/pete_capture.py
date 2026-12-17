"""Bounded, simultaneous right-eye delivery and stereo review with game-only sound."""
import json
import subprocess
import sys
import time
from game_sound import mux


def record(root,session,pid,xr,motion,seconds=50,*,review=True):
    if not 1<=seconds<=420:raise ValueError('Unbounded take')
    # A 420s take peaks below 840 MB including the source packets, stereo
    # review, temporary WAV and mux. Short runs use the original encoder.
    stop=session/'pete.stop'
    right=session/'right.mp4'
    stereo=session/'stereo.mp4'
    clips=[right]+([stereo] if review else [])
    children=[]
    def launch(cmd,**kwargs):
        child=subprocess.Popen([str(x) for x in cmd],creationflags=subprocess.CREATE_NO_WINDOW,**kwargs)
        children.append(child)
        return child
    try:
        audio=launch([root/'build/game-audio.exe',pid,right.with_suffix('.packets'),seconds+4,stop],stdout=subprocess.PIPE)
        if audio.stdout.readline().strip()!=b'ready':raise RuntimeError('Game audio capture failed')
        xr('video on')
        readers=[launch([sys.executable,'-B',root/'tests/record-eyes.py','--pid',pid,
                        '--eye',clip.stem,'--out',clip,'--seconds',seconds,'--fps',30 if clip==right else 15,
                        '--stop-file',stop,*(['--max-kbps',4300 if clip==right else 2400] if seconds>65 else [])])
                 for clip in clips]
        until=time.monotonic()+9
        while not all(c.with_suffix('.ready.json').exists() for c in clips):
            if any(p.poll() is not None for p in readers) or time.monotonic()>until:
                raise RuntimeError('Final eyes unavailable')
            time.sleep(.02)
        start=time.perf_counter()
        events=motion()
        if time.perf_counter()-start>seconds-.1:raise RuntimeError('Motion exceeds the bounded take')
        stop.touch()
        for child in children:
            if child.wait(timeout=22):raise RuntimeError('Could not finish take')
        out=root/'work/easy-pete'
        for clip in clips:
            sidecar=clip.with_suffix('.json')
            meta=json.loads(sidecar.read_bytes())
            if (meta['pid']!=pid or meta['eye']!=clip.stem or meta['transportVersion']!=2 or
                    not meta['frames'] or any(f['projectionViews']!=2 for f in meta['frames'])):
                raise RuntimeError('Wrong compositor or incomplete stereo projection')
            if clip==right:
                mux(clip,meta)
            for obj in (clip,sidecar):
                obj.replace(out/obj.name)
        (out/'cue.json').write_text(json.dumps(events,indent=2))
    finally:
        stop.touch(exist_ok=True)
        for child in children:
            if child.poll() is None:
                try:child.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
        xr('video off')
