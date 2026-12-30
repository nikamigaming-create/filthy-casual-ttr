"""Cut complete final-eye takes on shot boundaries and keep their process audio."""
from pathlib import Path
import json,sys,subprocess as sp
out=Path(__file__).resolve().parents[1]/'outputs'
small='--share' in sys.argv
name='Buckle-Up-Buttercup'+('-Crew' if '--crew-cut' in sys.argv else '')
master=out/(name+'.mp4')
target=out/(name+'-Share.mp4') if small else master
temp=target.with_suffix('.tmp.mp4')
shots=[]
def shot(name,start,end,chapter,external=False):
    shots.append((out/('FC-'+name+'-Live.mp4'),start,end,chapter,external))
horse='RideTrailButtercup'
jeep='Buckle008966'
shot(horse,.10,4.87,'THE TRAIL',True)
shot(horse,5.34,7.62,'REX')
shot(horse,9.12,12.68,'THE PACK',True)
shot(horse,13.17,15.14,'FULL GALLOP')
shot(jeep,.16,1.49,'SHOTGUN')
shot(jeep,6.23,7.92,'DRY LAKE')
shot(jeep,8.32,10.47,'DRY LAKE',True)
shot('Buckle006CB3',.89,2.24,'THE PICKUP')
shot('Buckle006CB3',8.42,10.46,'THE PICKUP',True)
shot('Buckle00E3DC',.45,2.27,'HEAVY HAUL')
shot('Buckle00E3DC',8.43,10.55,'HEAVY HAUL',True)
shot('BuckleAir',4.23,7.36,'VERTIBIRD',True)
shot('BuckleAir',9.31,12.61,'ALL ABOARD')
shot('BuckleProp',.15,2.96,'DEPARTURE')
shot('BuckleProp',4.34,7.35,'ON COURSE',True)
shot('BuckleProp',9.45,12.66,'THE CREW')
shot('BuckleProp',15.4,21.8,'THE STRIP',True)
if '--crew-cut' in sys.argv:
    shots=[x for x in shots if 'BuckleProp' not in x[0].name]
if '--road' in sys.argv:
    shots=[x for x in shots if 'Buckle00' in x[0].name]
    target=out/'Buttercup-Passengers.mp4'
    temp=target.with_suffix('.tmp.mp4')
if '--inspection' in sys.argv:
    if small:raise ValueError('Run --inspection by itself')
    shots.clear()
    shot(jeep,.16,6.18,'JEEP   /   SHOULDER CHECK')
    for model,label in [('008966','JEEP'),('006CB3','PICKUP'),('00E3DC','TRUCK'),('Bird','VERTIBIRD'),('Plane','PROP PLANE')]:
        shot('SeatAudit'+model,0,7 if model in ('Bird','Plane') else 6,label)
    target=out/'Buttercup-Seat-Inspection.mp4'
    temp=target.with_suffix('.tmp.mp4')
def run(*args):
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-y',*args],check=True)
def encode():
    if small:
        run('-i',master,'-vf','scale=864:936:flags=lanczos','-c:v','libx264','-threads','6','-preset','fast','-crf','20','-maxrate','2700k','-bufsize','4000k','-c:a','copy','-movflags','faststart',temp)
        return
    args=[];fx=[];inputs=''
    font="drawtext=fontfile='C\\:/Windows/Fonts/bahnschrift.ttf'"
    for i,(source,a,b,chapter,external) in enumerate(shots):
        frames=round((b-a)*24)
        args+=['-ss',str(a),'-t',str(b-a+.12),'-threads','2','-i',source]
        view='TRACKING CAMERA' if external else 'VR    /    RIGHT EYE'
        label='STAGED RIDE' if 'Trail' in source.name else 'IN GAME'
        if 'SeatAudit' in source.name:
            label='CABIN INSPECTION'
            view='DIAGNOSTIC   /   RIGHT EYE'
        vf=['setpts=PTS-STARTPTS','fps=24',f'trim=end_frame={frames}','setsar=1','format=yuv420p','pad=1152:1248:60:72:color=0x141615',
            f"{font}:text='BUCKLE UP, BUTTERCUP':fontsize=32:fontcolor=0xFFCA53:x=60:y=22",
            f"{font}:text='{chapter}':fontsize=26:fontcolor=0xFAEBD1:x=w-60-text_w:y=25",
            f"{font}:text='TTWVR  1.2     /     XR SIMULATOR     /     {label}':fontsize=22:fontcolor=0xD6CEB6:x=60:y=1200",
            f"{font}:text='{view}':fontsize=22:fontcolor=0xD6CEB6:x=w-60-text_w:y=1200"]
        fade=.74 if i==len(shots)-1 else .052
        if not i:vf.append('fade=in:d=0.24')
        if fade>.1:vf.append(f'fade=out:st={b-a-fade}:d={fade}')
        fx.append(f'[{i}:v]'+','.join(vf)+f'[v{i}]')
        # One gain per shot to match quiet and loud process capture intervals.
        import numpy as np
        levels=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',source,'-vn','-ac','2','-ar','48000','-f','f32le','-']),'<f4')
        rms=np.sqrt(np.mean(levels**2))
        if not rms>1.e-5:raise RuntimeError(f'Missing audio in {source}')
        gain=min(.14/rms,.87/np.max(abs(levels)))
        print(chapter,round(float(gain),3))
        fx.append(f'[{i}:a]aresample=48000,atrim=end_sample={frames*2000},asetpts=PTS-STARTPTS,volume={gain},afade=in:d=0.052,afade=out:st={b-a-fade}:d={fade}[a{i}]')
        inputs+=f'[v{i}][a{i}]'
    fx.append(inputs+f'concat=n={len(shots)}:v=1:a=1[v][a]')
    run(*args,'-filter_complex_threads','3','-filter_complex',';'.join(fx),'-map','[v]','-map','[a]','-c:v','libx264','-threads','6','-preset','fast','-crf','16','-c:a','aac','-b:a','224k','-movflags','faststart',temp)
try:
    encode()
    run('-i',temp,'-f','null','-')
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',temp]))['streams']
    print(v['duration'],a['duration'],sum(b-a for _,a,b,*_ in shots))
    if a['channels']!=2 or abs(float(v['duration'])-sum(b-a for _,a,b,*_ in shots))>.4:raise ValueError('Incomplete cut')
    try:temp.replace(target)
    except PermissionError:
        # A player can still hold the previous export open on Windows.
        target=target.with_suffix('.current.mp4')
        temp.replace(target)
    print(target,v['duration'],target.stat().st_size)
finally:
    temp.unlink(missing_ok=True)
