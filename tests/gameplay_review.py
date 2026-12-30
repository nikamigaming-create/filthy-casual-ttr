"""Combine only independently verified, clock-aligned two-game captures."""
from pathlib import Path
import subprocess as sp
import json
from verify_vault import check_gameplay
folder=Path(__file__).resolve().parents[1]/'outputs'
args=[]
for mode in ('truck','pool'):
    path=folder/('Gameplay-'+mode)
    report=json.loads(path.with_suffix('.json').read_bytes())
    if report['mode']!=mode:raise ValueError('Wrong game mode')
    check_gameplay(report)
    clip=path.with_suffix('.mp4')
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',clip]))['streams']
    if not any(s['codec_type']=='video' and (s['width'],s['height'])==(1536,920) for s in streams):
        raise ValueError('Expected full paired right eyes')
    if not any(s['codec_type']=='audio' for s in streams):raise ValueError('Missing game audio')
    args.extend(['-i',clip])
dest=folder/'Two-games.mp4'
tmp=dest.with_suffix('.pending.mp4')
try:
    sp.run(['ffmpeg','-nostdin','-y','-v','error','-xerror',*args,
            '-filter_complex','[0:v]setsar=1[a];[1:v]setsar=1[b];[a][0:a][b][1:a]concat=n=2:v=1:a=1[v][s]',
            '-map','[v]','-map','[s]','-c:v','libx264','-preset','fast','-crf','16',
            '-c:a','aac','-b:a','192k','-movflags','+faststart',tmp],check=True,timeout=80)
    sp.run(['ffmpeg','-v','error','-xerror','-i',tmp,'-f','null','-'],check=True)
    tmp.replace(dest)
finally:
    tmp.unlink(missing_ok=True)
