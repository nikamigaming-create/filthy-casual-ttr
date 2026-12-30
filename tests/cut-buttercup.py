"""Cut only the four validated right-eye captures produced by --buttercup."""
from pathlib import Path
import subprocess
import json

out=Path(__file__).resolve().parents[1]/'outputs'
shots=[('Profile',.25,7.75,'01   /   WALK AND HALT'),
       ('Board',1.6,7.55,'02   /   MOUNT'),
       ('',.4,11.8,'03   /   TROT AND TURN'),
       ('Exit',0,1.8,'04   /   DISMOUNT')]
cmd=['ffmpeg','-nostdin','-v','error','-y']
filters=[]
for i,(key,start,end,label) in enumerate(shots):
    path=out/f'FC-Ride{key}Buttercup.mp4'
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',path]))['streams'][0]
    if (info['width'],info['height'],info['r_frame_rate'])!=(1032,1104,'24/1') or float(info['duration'])<end:
        raise ValueError(path)
    cmd+=['-i',path]
    font="drawtext=fontfile='C\\:/Windows/Fonts/bahnschrift.ttf'"
    filters.append(f'[{i}:v]trim=start={start}:end={end},setpts=PTS-STARTPTS,pad=1240:1240:104:75:color=0x141612,'
                   f"{font}:text='GIDDYUP BUTTERCUP':fontsize=33:fontcolor=0xFFCC57:x=104:y=24,"
                   f"{font}:text='{label}':fontsize=25:fontcolor=0xFAEBD1:x=w-104-text_w:y=28,"
                   f"{font}:text='TTWVR  1.2     /     IN-GAME XR SIMULATOR':fontsize=21:fontcolor=0xD6CEB6:x=104:y=1198,"
                   f"{font}:text='RIGHT EYE':fontsize=21:fontcolor=0xD6CEB6:x=w-104-text_w:y=1198[v{i}]")
filters.append('[v0][v1][v2][v3]concat=n=4:v=1:a=0,format=yuv420p[v]')
dest=out/'FC-Buttercup.mp4'
cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-c:v','libx264','-threads','6','-preset','fast','-crf','17','-movflags','+faststart',dest]
subprocess.run(cmd,check=True)
subprocess.run(['ffmpeg','-v','error','-xerror','-i',dest,'-f','null','-'],check=True)
print(dest,dest.stat().st_size)
