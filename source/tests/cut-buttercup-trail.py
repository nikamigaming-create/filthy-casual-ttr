"""Continuous game capture with optional camera switches. Retain all of the composed eye and its original cadence."""
from pathlib import Path
import json, sys
import subprocess as sp

out=Path(__file__).resolve().parents[1]/'outputs'
party='--party' in sys.argv
mix=party or '--mix' in sys.argv
source=out/('FC-RideTrailButtercup-Live.mp4' if mix else 'FC-RideTrailButtercup.mp4')
target=out/('Buttercup-Ride.mp4' if mix else 'FC-Buttercup-Trail.mp4')
small='--share' in sys.argv
if party:target=out/('Buttercup-Ride-Share.mp4' if small else 'Buttercup-Mojave-Ride.mp4')
def info(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams'][0]
s=info(source)
if (s['width'],s['height'])!=(1032,1104) or float(s['duration'])<19:
    raise ValueError(s)
font="drawtext=fontfile='C\\:/Windows/Fonts/bahnschrift.ttf'"
fx=['pad=1152:1248:60:72:color=0x111611',
    f"{font}:text='GIDDYUP BUTTERCUP':fontsize=31:fontcolor=0xFFCC57:x=60:y=23",
    f"{font}:text='TTWVR  1.2     /     THIRD PERSON     /     XR SIMULATOR':fontsize=22:fontcolor=0xD6CEB6:x=60:y=1201",
    f"{font}:text='REAL TIME':fontsize=22:fontcolor=0xD6CEB6:x=w-60-text_w:y=1201"]
for start,end,label in [(0,5.25,'WALK'),(5.25,10.6,'TROT'),(10.6,15.45,'GALLOP'),(15.45,21,'HALT')]:
    fx.append(f"{font}:text='{label}':fontsize=27:fontcolor=0xFAEBD1:x=w-60-text_w:y=24:enable='gte(t,{start})*lt(t,{end})'")
audio=['-an']
if mix:
    # Preserve the entire continuous stereo game capture, including cuts
    # between views. One level adjustment, no added samples or time warp.
    from subprocess import PIPE
    report=sp.run(['ffmpeg','-v','info','-i',source,'-vn','-af','volumedetect','-f','null','-'],stderr=PIPE,text=True,check=True).stderr
    peak=float(report.split('max_volume: ')[-1].split()[0])
    gain=-1.6-peak
    print('Game sound peak dBFS',peak,'gain',gain)
    audio=['-map','0:v:0','-map','0:a:0','-af',f'volume={gain}dB,afade=t=in:d=0.15,afade=t=out:st=18.9:d=1.1','-c:a','aac','-b:a','224k']
    fx=[v.replace("THIRD PERSON     /     XR SIMULATOR","VR + TRACKING CAMERA     /     XR SIMULATOR") for v in fx]
    if party:
        fx=[v.replace('VR + TRACKING CAMERA     /     XR SIMULATOR','XR SIMULATOR     /     STAGED GROUP RIDE').replace('REAL TIME','SUNNY   /   REX   /   VICTOR') for v in fx]
        fx=[v for v in fx if ':enable=' not in v]
        for start,end,label in [(0,5.1,'TRACKING CAMERA'),(5.1,7.8,'VR   /   RIGHT EYE'),(7.8,12.9,'TRACKING CAMERA'),(12.9,15.35,'VR   /   RIGHT EYE'),(15.35,21,'TRACKING CAMERA')]:
            fx.append(f"{font}:text='{label}':fontsize=25:fontcolor=0xFAEBD1:x=w-60-text_w:y=27:enable='gte(t,{start})*lt(t,{end})'")
    fx+=['fade=in:d=0.18','fade=out:st=19.25:d=0.75']
rate=['-crf','16']
if small:
    fx+=['scale=960:1040:flags=lanczos']
    rate=['-crf','20','-maxrate','3100k','-bufsize','4200k']
tmp=target.with_suffix('.tmp.mp4')
try:
    sp.run(['ffmpeg','-v','error','-nostdin','-y','-i',source,'-vf',','.join(fx),*audio,'-c:v','libx264','-threads','6','-preset','fast',*rate,'-pix_fmt','yuv420p','-movflags','+faststart',tmp],check=True)
    sp.run(['ffmpeg','-v','error','-xerror','-i',tmp,'-f','null','-'],check=True)
    t=info(tmp)
    if (s['nb_frames'],s['r_frame_rate'])!=(t['nb_frames'],t['r_frame_rate']):
        raise ValueError(t)
    try:
        tmp.replace(target)
    except PermissionError:
        target=target.with_suffix('.current.mp4')
        tmp.replace(target)
    print(target,t['nb_frames'],t['duration'])
finally:
    tmp.unlink(missing_ok=True)
