"""Real-time edit of right-eye simulator takes with original game audio."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess as sp
import re,sys
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[1]
out=root/'outputs'
cuts=[
 ('SteadyTrip00ABE5',1.9,4.6,'ROAD CREW','Room for two'),
 ('SteadySeats00ABE5' if (out/'FC-SteadySeats00ABE5-Live.mp4').exists() else 'SteadyTrip00ABE5',10.55,2.2,'MOTORCYCLE','Back on the throttle'),
 ('SteadyCrew00D4D8',10.9,1.9,'CHOPPER','High bars'),
 ('SteadyCrew008966',1.7,3.3,'JEEP','ED-E flies escort'),
 ('SteadyTrip008966',1.8,5,'PASSENGERS','Sunny and Rex'),
 ('Wrist',5,6,'WRIST-BOY','Call the Eyebot'),
 ('RideBighorner',3,5,'MOUNTS','Across the scrub'),
 ('Flight',5,5,'FLIGHT','In the pilot seat'),
 ('Build',1.65,3.5,'CONSTRUCTION','At the water tower'),
 ('Watchpost',2,4.5,'THE OUTPOST','Guards on duty'),
 ('Night',2.4,3.6,'WRIST LIGHT','After dark'),
 ('Wheels',6,3.5,'GEAR','Quick access'),
 ('SteadyTurnStroke',6.5,4.5,'POOL','Line up a shot'),
 ('Sunny-Break',6.4,5,'GOODSPRINGS','One more rack'),
]
house='--house' in sys.argv
workshop=house or '--workshop' in sys.argv
if house:
    cuts=[
      ('SteadyTurntable',0,7.9,'WRIST','Rotating mesh preview'),
      ('SteadyBuilding',.35,3.7,'WORKSHOP','Place the bungalow'),
      ('SteadyApproach',.3,3.95,'FRONT DOOR','Walk up and enter'),
      ('SteadyFurnish',.1,7.6,'29 SCRAP','Table, bed and locker'),
      ('SteadyExit',.15,2.75,'INTERIOR','Back to the front door'),
      ('SteadyReturned',.1,3.6,'EXTERIOR','Outside again'),
      ('SteadyLivedIn',.12,7.5,'RE-ENTRY','Everything stayed put'),
    ]
elif workshop:
    cuts=[
      ('SteadyBungalow',.4,3.5,'EXTERIOR','Bungalow'),
      ('SteadyTent',.4,3.5,'SHELTER','Camp tent'),
      ('SteadyBlackjack',.4,3.5,'FURNITURE','Blackjack table'),
      ('SteadyHelipad',.4,3.5,'AIRFIELD','Landing pad'),
      ('SteadyHatch',.2,3.5,'ENTRANCE','Vault hatch'),
      ('SteadyVault',.25,5,'INTERIOR','Private vault'),
    ]
    if '--catalog' in sys.argv:
        cuts.insert(0,('SteadyWorkshop',0,6,'WRIST','Browse pieces'))
def font(size,face='bahnschrift'):
    return ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size)

def panel(index,tag,title,file):
    img=Image.new('RGBA',(1080,1350),'#132723')
    d=ImageDraw.Draw(img)
    gold='#FFC064'
    cream='#FFF1CF'
    d.rectangle((24,158,1055,1261),fill=(0,0,0,0))
    for x,dx in ((18,1),(1061,-1)):
        for y,dy in ((152,1),(1267,-1)):
            d.line([(x+dx*30,y),(x,y),(x,y+dy*30)],fill=gold,width=3)
    d.text((36,22),'FILTHY CASUALS   /   MOJAVE',font=font(26,'consolab'),fill=gold)
    d.text((33,56),title,font=font(59),fill=cream)
    d.text((1042,87),tag,font=font(29,'consolab'),fill=gold,anchor='rm')
    for i in range(len(cuts)):
        x=1042-(len(cuts)-i)*18
        d.polygon([(x,25),(x+12,25),(x+7,42),(x-5,42)],fill=gold if i<=index else '#3E5C52')
    d.text((36,1319),'TTWVR 1.2   /   XR SIMULATOR   •   RIGHT EYE',font=font(24,'consolab'),fill=cream,anchor='lm')
    d.text((1042,1319),f'{index+1:02d} / {len(cuts):02d}',font=font(24,'consolab'),fill=gold,anchor='rm')
    img.save(file)

ff=['ffmpeg','-hide_banner','-nostdin','-y']
with TemporaryDirectory(dir=root/'work',prefix='crew-edit-') as t:
    work=Path(t)
    files=[]
    for i,(name,start,seconds,tag,title) in enumerate(cuts):
        src=out/('FC-'+name+('.mp4' if workshop else '-Live.mp4'))
        if not src.is_file():raise FileNotFoundError(src)
        panel(i,tag,title,work/'panel.png')
        take=['-ss',str(start),'-t',str(seconds),'-i',str(src)]
        audio=['-an']
        if not workshop:
            levels=sp.run(ff+take+['-vn','-af','volumedetect','-f','null','-'],capture_output=True,check=True).stderr
            peak=float(re.search(rb'max_volume: ([\d.-]+) dB',levels)[1])
            gain=min(48,-5-peak)
            print(name,seconds,gain,flush=True)
            audio=['-map','0:a','-af',f'volume={gain}dB,afade=in:d=0.08,afade=out:st={seconds-.15}:d=0.15','-c:a','aac','-b:a','192k','-ar','48000']
        dest=work/f'{i}.mp4'
        graph='[0:v]fps='+('24' if workshop else '30')+',setsar=1,pad=1080:1350:24:158[eye];[eye][1:v]overlay=0:0:format=auto,format=yuv420p[v]'
        sp.run(ff+['-loglevel','error']+take+['-i',str(work/'panel.png'),'-filter_complex',graph,
              '-map','[v]',*audio,
              '-c:v','libx264','-preset','veryfast','-crf','18','-threads','6',str(dest)],check=True,timeout=90)
        files.append(f"file '{dest.name}'\n")
    (work/'cuts.txt').write_text(''.join(files))
    sp.run(ff+['-loglevel','error','-f','concat','-i',str(work/'cuts.txt'),'-c','copy','-movflags','+faststart',str(work/'edit.mp4')],check=True)
    (work/'edit.mp4').replace(out/('FC-Private-House.mp4' if house else 'FC-Workshop.mp4' if workshop else 'FC-Road-Crew.mp4'))
