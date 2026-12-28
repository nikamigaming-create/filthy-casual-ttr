"""Edit current native captures into a shareable portrait field tour.

All footage stays at recorded speed. Cuts select completed pauses from the
capture's own timeline. No old captures or invented gameplay are substituted.
"""
from pathlib import Path
import json,subprocess,math,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'outputs/casual-guide'; OUT=ROOT/'outputs/vehicle-showcase/current-field-tour'
OUT.mkdir(parents=True,exist_ok=True)
FONT=Path('C:/Windows/Fonts')
def font(size,bold=False):return ImageFont.truetype(str(FONT/('consolab.ttf' if bold else 'consola.ttf')),size)
def timeline(name):return json.loads((SRC/(name+'-timeline.json')).read_text(encoding='utf-8-sig'))
def stamp(name):return json.loads((SRC/(name+'-provenance.json')).read_text(encoding='utf-8-sig'))
parts=[]
def add(name,start,duration,title,detail):
 p=stamp(name)
 if not p['startedUtc'].startswith('2026-11-15'): # local Nov 14 evening is UTC Nov 15
  raise RuntimeError('Refusing stale capture: '+name+' '+p['startedUtc'])
 parts.append(dict(source=name,start=max(0,start),duration=duration,title=title,detail=detail,pid=p['pid']))
base=timeline('current-base-courtyard')
add('current-base-courtyard',0,8,'HOME IN THE LONG HAULLAND','Headquarters / workshop / stocked supplies')
for e in base:
 if e['action']=='Native supplies and separate storage lockers':add('current-base-courtyard',e['seconds']+2,7,'A PLACE FOR EVERYTHING','Fuel, repairs and ammunition kept in storage')
names={'01008A':'Elderville','007B0B':'Deathcar','00EF58':'Corvega Coupe'}
add('current-base-aerial',3,12,'THE OUTPOST FROM ABOVE','Headquarters / supplies / troops / motor pool')
for row in range(2):
 name=f'current-grounded-fleet-{row}'; events=timeline(name)
 for i,e in enumerate(events[:-1]):
  next_t=events[i+1]['seconds']; ident=e['action'].split()[-1]
  title=names.get(ident,' '.join(e['action'].split()[:-1]))
  add(name,e['seconds']+.5,min(3.5,next_t-e['seconds']-.6),title.upper(),'THE MOTOR POOL  /  OPTIONAL VEHICLE ADDON')
driving=timeline('current-roadster-contact')
for key,length,title in [('Take the wheel',3.5,'HANDS ON THE WHEEL'),('Accelerate along the road',13,'OUT ON THE ROAD'),('Brake and stop',4,'BRAKE AND STOP')]:
 e=next(x for x in driving if x['action']==key)
 add('current-roadster-contact',e['seconds'],length,title,'Left stick drives / triggers remain available')

flight=timeline('current-base-flyover')
for key,length,title,detail in [
 ('Pilot view and stocked native aircraft',9,'TAKE THE PILOT SEAT','Classic Vertibird / native cockpit'),
 ('Bank and translate',6,'ROOM TO MANOEUVRE','Pitch and bank follow flight input'),
 ('Aircraft primary weapon',4,'ONBOARD FIREPOWER','Native aircraft weapons'),
 ('Native landing',12,'BACK ON THE GROUND','Land and return to the outpost')]:
 e=next(x for x in flight if x['action']==key)
 end=next(x['seconds'] for x in flight if x['action']=='Finished')
 add('current-base-flyover',e['seconds'],min(length,end-e['seconds']),title,detail)
def plate(index,p):
 im=Image.new('RGB',(1080,1920),(12,20,17));d=ImageDraw.Draw(im)
 for y in range(0,1920,5):d.line((0,y,1080,y),fill=(14,23,19))
 amber=(239,196,102);muted=(157,178,144)
 d.rounded_rectangle((34,34,1046,1886),radius=20,outline=amber,width=3)
 d.text((72,70),'FILTHY CASUALS',font=font(55,True),fill=amber)
 d.text((76,139),'FIELD OPERATIONS  /  MOTOR DIVISION',font=font(23),fill=muted)
 d.line((70,186,1010,186),fill=amber,width=2)
 title=p['title'];size=min(49,int(930/max(1,len(title))/.60))
 d.text((72,223),title,font=font(size,True),fill=amber)
 d.rectangle((56,321,1024,1358),outline=amber,width=2)
 # Gameplay window is 960 x 1027, preserving the complete native eye aspect.
 d.text((74,1412),p['detail'],font=font(min(24,int(930/max(1,len(p['detail']))/.60))),fill=muted)
 d.line((72,1483,1008,1483),fill=(74,88,65),width=2)
 d.text((76,1530),'BUILD A HOME.',font=font(39,True),fill=amber)
 d.text((76,1590),'TAKE THE WHEEL.',font=font(39,True),fill=amber)
 d.text((76,1650),'OWN THE SKY.',font=font(39,True),fill=amber)
 d.text((76,1798),f'TALE OF TWO REALITIES     {index+1:02d} / {len(parts):02d}',font=font(23),fill=muted)
 path=OUT/f'plate-{index:02d}.png';im.save(path);return path
manifest=[]
for i,p in enumerate(parts):
 name=p['source'];plate_path=plate(i,p);dest=OUT/f'segment-{i:02d}.mp4';duration=p['duration']
 # This is a complete eye, with a short photographic fade between scenes.
 meta=json.loads((SRC/(name+'-stereo.json')).read_text());audio_start=max(0,p['start']-meta['audioStartOffsetSeconds'])
 if meta.get('audioErrors'):raise RuntimeError('Capture audio failed: '+name)
 graph=f'[0:v]crop=iw/2:ih:0:0,scale=960:1027,setsar=1,fps=30[eye];[1:v][eye]overlay=60:326,fade=t=in:st=0:d=0.16,fade=t=out:st={max(0,duration-.20):.3f}:d=0.20,format=yuv420p[v];[2:a]afade=t=in:st=0:d=0.10,afade=t=out:st={max(0,duration-.20):.3f}:d=0.20[a]'
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',format(p['start'],'.6f'),'-i',str(SRC/(name+'-stereo.mp4')),'-loop','1','-i',str(plate_path),'-ss',format(audio_start,'.6f'),'-i',str(SRC/(name+'-stereo.wav')),'-filter_complex',graph,'-map','[v]','-map','[a]','-t',str(duration),'-c:v','libx264','-preset','fast','-crf','22','-threads','4','-c:a','aac','-b:a','160k',str(dest)]
 
 if i >= (int(sys.argv[1]) if len(sys.argv)>1 else 0):subprocess.run(cmd,check=True)
 manifest.append({**p,'file':dest.name});print(dest.name,flush=True)
listing=OUT/'concat.txt';listing.write_text(''.join("file '"+p['file']+"'\n" for p in manifest))
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(OUT/'gameplay-edit.mp4')],check=True)
# User-owned music; mix beneath the authentic engine / gun / ambience track.
music=ROOT/'work/showcase-music/Blues-Jam-in-F.wav'
length=sum(p['duration'] for p in manifest)
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(OUT/'gameplay-edit.mp4'),'-ss','12','-i',str(music),'-filter_complex',f'[1:a]loudnorm=I=-22:TP=-2:LRA=10,afade=t=in:d=1,afade=t=out:st={length-3:.3f}:d=3[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',str(OUT/'Filthy-Casuals-Base-Fleet-Flight-Mobile.mp4')],check=True)
(OUT/'edit-manifest.json').write_text(json.dumps(manifest,indent=2))
print(OUT/'Filthy-Casuals-Base-Fleet-Flight-Mobile.mp4')
