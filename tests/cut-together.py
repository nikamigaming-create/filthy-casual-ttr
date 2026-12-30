"""Cut local 1.2 game captures. No replacement images or generated audio."""
import json
from pathlib import Path
import subprocess as sp
import sys
import numpy as np

out = Path(__file__).resolve().parents[1] / 'outputs'
shots = []
guide = '--guide' in sys.argv
modes = '--modes' in sys.argv
title = 'FC-Field-Guide' if guide else 'FC-Reload-Settings' if modes else 'Buckle-Up-Buttercup-Together'


def take(name, start, end, heading, line, view='RIGHT EYE', zoom=1):
    source = name[1:] if name.startswith('!') else 'FC-'+name+'-Live'
    shots.append((out/(source+'.mp4'), start, end, heading, line, view, zoom))


def words(message, y, size, color='fff0cc', font='bahnschrift', x='(w-text_w)/2'):
    return (f"drawtext=fontfile='C\\:/Windows/Fonts/{font}.ttf':text='{message}'"
            f":fontsize={size}:fontcolor=0x{color}:x={x}:y={y}")


def encode():
    missing = sorted({p.name for p,*_ in shots if not p.is_file()})
    if missing:
        raise FileNotFoundError('Capture required before editing: '+', '.join(missing))
    args, graph, pairs = [], [], []
    meta = [';FFMETADATA1']
    total = 0
    for i, (path, a, b, chapter, caption, view, zoom) in enumerate(shots):
        frames = round((b-a)*24)
        args += ['-ss', str(a), '-t', str(frames/24+.13), '-threads','1','-i',path]
        meta.extend(['[CHAPTER]','TIMEBASE=1/24',f'START={total}',f'END={total+frames}',f'title={chapter}'])
        print(total/24,chapter,flush=True)
        total += frames
        vf = ['setpts=PTS-STARTPTS','fps=24',f'trim=end_frame={frames}','setsar=1','format=yuv420p']
        info = json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
        v = info['streams'][0]
        if (v['width'],v['height']) == (1152,1248):
            vf.append('crop=1032:1104:60:72')  # remove previous titles only
        elif (v['width'],v['height']) != (1032,1104):
            raise ValueError(path)
        if zoom != 1:
            assert 'CAMERA' in view
            vf += [f'crop=trunc(iw/{zoom}/2)*2:trunc(ih/{zoom}/2)*2','scale=1032:1104:flags=lanczos']
        film = not (guide or modes)
        if film:
            vf += ['pad=1080:1296:24:96:color=0x151510',
                   words(chapter if i<4 or i==len(shots)-1 else 'Buckle Up, Buttercup',25,42,'ffca68','ROCKB'),
                   words(caption if i<4 or i==len(shots)-1 else chapter,1210,30),words('TTWVR  1.2    /    XR SIM    /    '+view,1256,20,'caaf89')]
        else:
            vf += ['pad=1080:1350:24:106:color=0x111a18',
                   words('FILTHY CASUALS     /     1.2',39,27,'efbd68',x='28'),
                   words('XR SIM    /    '+view,39,24,'ebd9b6',x='w-text_w-28'),
                   words(chapter,1230,40,'ffca68','ROCKB'),
                   words(caption,1290,30)]
        vf += ['scale=864:-2:flags=lanczos','setsar=1']
        graph.append(f'[{i}:v]'+','.join(vf)+f'[v{i}]')
        levels = np.frombuffer(sp.check_output(['ffmpeg','-v','error','-ss',str(a),'-t',str(frames/24),
                    '-i',path,'-vn','-ac','2','-ar','48000','-f','f32le','-']),'<f4')
        rms = np.sqrt(np.mean(levels**2))
        if not rms > 1e-5 or len(levels)<frames*4000-2400:
            raise RuntimeError(f'Missing game audio in {path}')
        gain = min(.12/rms,.86/np.max(abs(levels)))
        graph.append(f'[{i}:a]aresample=48000,atrim=end_sample={frames*2000},asetpts=PTS-STARTPTS,'
                     f'volume={gain},afade=in:d=0.035,afade=out:st={frames/24-.06}:d=0.06[a{i}]')
        pairs.append(f'[v{i}][a{i}]')
    graph.append(''.join(pairs)+f'concat=n={len(shots)}:v=1:a=1[v][a]')
    temp = out/(title+'.tmp.mp4')
    filters = temp.with_suffix('.filters')
    try:
        filters.write_text(';'.join(graph),encoding='utf8')
        sp.run(['ffmpeg','-v','error','-y','-xerror',*args,'-f','ffmetadata','-i','pipe:0',
                '-filter_complex_threads','3','-filter_complex_script',filters,
                '-map','[v]','-map','[a]','-map_chapters',str(len(shots)),
                '-c:v','libx264','-threads','6','-crf','19','-preset','fast','-maxrate','2600k',
                '-bufsize','4500k','-c:a','aac','-b:a','192k','-movflags','faststart',temp],
                input=('\n'.join(meta)+'\n').encode(),check=True)
        sp.run(['ffmpeg','-v','error','-xerror','-i',temp,'-f','null','-'],check=True)
        info = json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',temp]))
        v,a = info['streams'][:2]
        if (int(v['nb_frames'])!=total or abs(float(a['duration'])-total/24)>.06 or
                a['channels']!=2 or len(info['chapters'])!=len(shots)):
            raise ValueError((total,v['nb_frames'],a['duration'],len(info['chapters'])))
        print(title,total/24,temp.stat().st_size)
        temp.replace(out/(title+'.mp4'))
    finally:
        filters.unlink(missing_ok=True)
        temp.unlink(missing_ok=True)

def settings():
    for a,b,h,l in [
        (0,2,'FILTHY   /   Quick','Reload mode and Weapon tutorials are linked.'),
        (2,4.5,'Tutorials on','Enabling tutorials selects Manual.'),
        (4.5,7,'Tutorials off','Turning guides off keeps Manual selected.'),
        (7,9.5,'Manual','You can switch the guides back on here.'),
        (9.5,14.75,'Automatic','Select Automatic to turn off tutorials.')]:
        take('ReloadModes',a,b,h,l)


if modes:
    settings()
elif guide:
    take('Book',2,6.5,'Physical Controls Book','Turn the pages to browse the controls.')
    take('Quick',4,7,'FILTHY menus','Quick groups the most common settings.')
    settings()
    take('ReloadModes',10,14,'HUD and dialogue','Quick also has the caption switch.')
    take('Comfort',6.9,10,'Height and grip pressure','Comfort shows seated height and both grip thresholds.')
    take('Comfort',10,14,'Walking response','Set the stick deadzone and walking pace.')
    take('Layouts',14,19,'Saved controls','Edit controller bindings and save a profile.')
    take('Light',3,7.5,'Wrist flashlight','Watch the light move across the felt.')
    take('SteadyHands',1,4.5,'Fingers','Hand movement in the saloon.')
    take('Gear',.1,3.1,'Holsters and auto mouth use','Choose a layout and set auto mouth use in Gear.')
    take('Wheels',.8,6,'Weapon wheel','A advances a page. X goes back.')
    take('Wheels',8,13,'Aid wheel','Press B to close the wheel.')
    take('BottleReturn',0,5,'Empty bottles','Keep the bottle after a drink.')
    take('SaloonRecipe',0,5,'Saloon recipes','Turn two empty bottles into a glass.')
    take('Gear',10,13,'World','Find pool, recording, settlements and troops here.')
    take('Sunny-Break',2,8,'Pool','Sunny takes the opener.')
    take('SteadyPhoto',1,6,'Eyebot','The recorder follows the action.')
    take('World',24,27,'Free building and plans','The settlement menu shows the free building switch.')
    take('Build',1,6,'Settlement','A placement at the water tower.')
    take('Watchpost',6,11,'Recruitment','On patrol at the post.')
    take('SteadyOrders',5,9,'Troops','Field orders at the outpost.')
    take('RideLookYao',.1,2.9,'Creature riding','A look at the yao guai.')
    take('BuckleTrack008966',2,6,'Ground driving','Sunny and Rex on the dry lake.','TRACKING CAMERA',1.22)
    take('!Buckle-Up-Buttercup',677/24,756/24,'Vertibird','A passenger check before departure.')
    take('PeerRackHost',0,5,'Multiplayer','First player at the table.')
    take('PeerRackGuest',0,5,'Multiplayer','The same rack from the other seat.')
    take('ManualPages',0,4,'Manual','Browse the reference pages.')
    take('SupportLog',0,4,'Support logger','Record a support session.')
else:
    road = '!Buckle-Up-Buttercup'
    ride = '!Buttercup-Mojave-Ride'
    cam = 'TRACKING CAMERA'
    take('CrewRackOpen',3.65,8.95,'Last one to Vegas…','Goodsprings   /   Prospector Saloon')
    take('CrewRackStroke',3.2,6.9,'…buys the next round.','Your shot')
    take('CrewRackReply',0.45,5.75,'Double or nothing?','Sunny Smiles')
    take(ride, .45,4.85,'Buckle Up, Buttercup','The long way to the Strip',cam+'   /   STAGED RIDE',1.28)
    take(ride,5.75,7.75,'Rex','Still keeping pace','RIGHT EYE   /   STAGED RIDE')
    take(ride,9.05,11.85,'The pack','Sunny, Victor and Rex',cam+'   /   STAGED RIDE',1.18)
    take(ride,13.05,15.2,'Full gallop','Across the dry lake','RIGHT EYE   /   STAGED RIDE')
    take('BuckleTrack00D4D8',2.3,8.3,'Two up','Sunny rides pillion',cam,1.26)
    take(road,301/24,374/24,'Shotgun','A glance across the Jeep')
    take('BuckleTrack008966',3.1,7.8,'Room for three','Rex gets the back seat',cam,1.26)
    take(road,426/24,458/24,'The pickup','Sunny')
    take('BuckleTrack006CB3',5.4,9.4,'The pickup','Rex rides in back',cam,1.28)
    take(road,507/24,551/24,'Heavy haul','One last stretch of road')
    take(road,551/24,602/24,'Heavy haul','Out of the dust',cam)
    take(road,602/24,677/24,'Vertibird','Above the Mojave',cam)
    take(road,677/24,756/24,'All aboard','Cabin check')
    take(road,756/24,823/24,'After sundown','The prop plane')
    take(road,823/24,895/24,'Vegas in sight','The lights of Vegas',cam)
    take(road,895/24,972/24,'Still with us?','Sunny and Rex')
    take(road,972/24,1126/24,'Buckle Up, Buttercup','Filthy Casuals   /   New Vegas VR',cam)

encode()
