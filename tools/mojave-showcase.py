"""Cut only reviewed full final-eye takes. All titles and graphics are editorial."""
import sys, tempfile, wave
import cv2 as cv, numpy as np, subprocess as sp, math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parents[1]/'outputs'
cv.setNumThreads(3)
live='--score' not in sys.argv
W,H=1920,1080
E=960
gold='#ffbf59'
cream='#ffedc9'
mint='#a5d9ad'
muted='#8eafa2'
rng=np.random.default_rng(800)
def font(f,sz):
    return ImageFont.truetype('C:/Windows/Fonts/'+f,sz)
def label(d,x,y,t,size,color=cream,style='consolab.ttf',anchor='lt'):
    d.text((x,y),t,font=font(style,size),fill=color,anchor=anchor)
def panel(i,n=0):
    p=Image.new('RGB',(E,H),'#101f1e')
    d=ImageDraw.Draw(p)
    for x in range(24,E,32):
        for y in range(24,H,32):d.point((x,y),'#557660')
    # Survey lines behind the masthead and the type
    for r in range(30,800,19):
        pts=[]
        for th in np.arange(0,6.32,.013):
            R=r+(.04*math.cos(th*7+r/170)+.09*math.cos(th*3))*r
            pts.append((842+R*math.cos(th),182+.71*R*math.sin(th)))
        d.line(pts,'#1d3430',2)
    for x in [36,924]:
        for y in [38,1041]:
            d.line((x-8,y,x+8,y),muted,2);d.line((x,y-8,x,y+8),muted,2)
    d.rounded_rectangle((76,72,167,128),8,fill=gold)
    label(d,121,100,'FC',43,'#172621','AGENCYB.TTF','mm')
    label(d,191,86,'FILTHY CASUALS   /   MOJAVE',30)
    label(d,881,87,f'{i+1:02}   /   {len(names):02}',27,mint,anchor='rt')
    d.line((77,163,882,163),'#4a6358',2)
    tag,one,two,a,b,c=chapters[i]
    label(d,76,228,tag,30,gold)
    for y,word,color in [(300,one,cream),(457,two,gold)]:
        label(d,70,y,word,158,color,'AGENCYB.TTF')
    d.line((78,651,882,651),'#4a6358',2)
    if names[i]=="Radio":
        stations=['POWER OFF','Radio New Vegas','Mysterious Broadcast','Sierra Madre Broadcast']
        label(d,78,690,'GAME STATION   /   '+('OFF' if not n else '5 AVAILABLE'),26,mint)
        label(d,76,747,stations[n],54,cream,'FRAMDCN.TTF')
        for k in range(81):
            x=80+10*k;d.line((x,835,x,835+(28 if not k%10 else 12)),muted,2)
        x=80+160*n
        d.polygon([(x-8,821),(x+8,821),(x,835)],gold)
        d.line((x,830,x,868),gold,5)
        label(d,78,898,'Right stick     Hold for power   /   Tap to tune',29,cream,'bahnschrift.ttf')
    else:
        label(d,76,698,a,49,cream,'FRAMDCN.TTF')
        label(d,78,771,b,34,mint,'bahnschrift.ttf')
        label(d,78,828,c,34,mint,'bahnschrift.ttf')
    a=np.asarray(p).astype(np.int16)
    a+=rng.normal(0,2.7,(H,E,1)).astype(np.int16)
    return np.clip(a,0,255).astype('uint8')[:,:,::-1].copy()
chapters=[
 ('01    GOODSPRINGS     /     POOL HALL','SUNNY','BREAKS','Watch the cue ball.','Sunny takes the opening shot.','Follow the spread across the felt.'),
 ('02    MOJAVE     /     DRIVER SEAT','ROOM TO','STEER','This Jeep remembers.','Left stick slides the seat. Right sets height.','Press A to save, or B to cancel.'),
 ('03    MOJAVE     /     JEEP','ON THE','DIAL','','',''),
 ('04    MOJAVE     /     TEST DRIVE','OPEN','ROAD','Take the wheel or use the stick.','The right trigger gives you gas.','Squeeze the left to brake.'),
 ('05    VERTIBIRD     /     PILOT SEAT','EYES','FORWARD','The green screen is live.','A nose camera feeds the console.','Look down to check the ground below.'),
 ('06    WATCHPOST     /     FIELD TOUR','THROUGH','THE GATE','A shift at the watchpost.','Past the guards, the tents sit inside','a perimeter of sandbags and towers.')]
names=['Sunny-Break','Seat','Radio','Jeep','Flight','Watchpost']
length=[324,249,318,210,279,300]
if live:
    entries=[
      ('Sunny-Break',144,20,'GOODSPRINGS    /    SALOON','SUNNY','BREAKS','Loser buys the next round.','Sunny breaks in nine-ball.','The next shot goes to the player.'),
      ('Match',1197,20,'PROSPECTOR SALOON    /    NINE-BALL','YOUR','SHOT','Keep an eye on the one.','The lowest ball goes first.','Sink the nine to take the rack.'),
      ('Eight',165,19,'PRACTICE    /    TABLE 01','EIGHT','BALL','A full rack.','Seven solids, seven stripes,','and the eight in the middle.'),
      ('Nine',150,19,'PRACTICE    /    TABLE 02','NINE','BALL','The diamond rack.','Start with the lowest numbered ball.','The nine sits in the center.'),
      ('SixRed',144,19,'PRACTICE    /    TABLE 03','SIX','REDS','Six reds and six colors.','A short snooker rack on the','same saloon table.'),
      ('Wheels',414,22,'INVENTORY    /    WHEELS','WHAT YOU','CARRY','Weapons first, then aid.','Hold one thumbrest. Double-tap','the other to open the wheel.'),
      ('Book',404,19,'FIELD MANUAL    /    CONTROLS','KUPO\'S','BOOK','Take it with you.','Hold the book in your left hand.','Turn the pages with the triggers.'),
      ('Hands',306,21,'HANDS    /    GRIP','FINGERS','& GRIP','Make a fist.','Squeeze to curl your fingers.','Let go to open your hand.'),
      ('Light',335,22,'PIP-BOY    /    LAMP','AFTER','DARK','Point your wrist.','Keep the light on the table','while you look around the room.'),
      ('ReloadModes',414,20,'PIP-BOY    /    QUICK','RELOAD','GUIDE','Tutorials switch on Manual.','Switch to Automatic to put','the guide away.'),
      ('Automatic',225,17,'QUICK    /    AUTOMATIC','LAST','ROUND','One left.','Automatic takes care of the refill.','Choose Manual for the tutorial.'),
      ('Comfort',456,20,'PIP-BOY    /    COMFORT','LIGHT','TOUCH','Dropping things?','Lower the release setting to','keep hold with a lighter grip.'),
      ('Gear',557,21,'PIP-BOY    /    GEAR','PACK','LIGHT','Eight holsters.','Save your layout before you','try a new one.'),
      ('Layouts',579,20,'PIP-BOY    /    CONTROLS','PICK A','SLOT','Save a set of bindings.','Load a different profile when','you switch controllers.'),
      ('Settings',568,16,'PIP-BOY    /    FILTHY','SET IT','YOUR WAY','Six pages in the full Pip-Boy.','Light, comfort and gear are here.','WORLD opens the gameplay modules.'),
      ('Build',201,15,'SETTLEMENTS    /    WATER','FIRST','WELL','Choose a site.','Point to preview, tap to review,','then tap again to place.'),
      ('Watchpost',297,16,'SETTLEMENTS    /    TOUR','ON','WATCH','Inside the gate.','Look for the guards among the','sandbags, tents and towers.'),
      ('Seat',246,17,'DRIVER SEAT    /    JEEP','MAKE IT','YOURS','This Jeep remembers.','Slide with the left stick. Lift with the right.','A saves your seat. B cancels.'),
      ('Radio',330,17,'MOJAVE    /    RADIO','ON THE','DIAL','','',''),
      ('Jeep',297,15,'ROAD TEST    /    JEEP','OPEN','ROAD','Radio off. Engine on.','Turn with both hands. Release the rim','to steer with the left stick.'),
      ('Flight',315,16,'VERTIBIRD    /    IN FLIGHT','ABOVE','THE DUST','The green screen is live.','Left hand on the collective.','Right hand on the cyclic.'),
      ('Ride',170,15,'CREATURES    /    BIGHORNER','HOLD','ON','A two-hand mount.','Approach the animal from its side.','Reach for the withers with both hands.'),
      ('Wrist',318,15,'WRIST-BOY    /    FILTHY','ON YOUR','WRIST','From the wrist to the air.','Open FILTHY, then launch','the RobCo Eyebot.')]
    entries=[e for e in entries if (out/('FC-'+e[0]+'-Live.mp4')).exists()]
    compare=all(any(e[0]==k for e in entries) for k in ['Eight','Nine'])
    if compare:entries=[e for e in entries if e[0]!='Nine']
    names=[e[0] for e in entries]
    length=[e[1] for e in entries]
    chapters=[(f'{i+1:02}   '+e[3],*e[4:]) for i,e in enumerate(entries)]
def path(i):
    return out/('FC-'+names[i]+('-Live' if live else '')+'.mp4')
panels=[[panel(i,n) for n in range(4 if names[i]=="Radio" else 1)] for i in range(len(names))]
def half(i,j):
    n=(int(j>=29)+int(j>=120)+int(j>=225)) if names[i]=="Radio" else 0
    a=panels[i][n].copy()
    cv.line(a,(78,957),(881,957),(65,82,75),3)
    cv.line(a,(78,957),(78+int(803*j/length[i]),957),(89,191,255),4)
    return a
def offset(name):
    return (201 if name=='Wrist' else 150 if name in ('Match','Ride') else 0) if live else 0
def source(i,alternate=None):
    cap=cv.VideoCapture(str(path(i) if alternate is None else alternate))
    rate=cap.get(cv.CAP_PROP_FPS)
    assert cap.isOpened() and abs(rate-(24 if names[i] in ("Watchpost","Match","Ride","Automatic","Book") else 30))<.01
    if offset(names[i]):cap.set(cv.CAP_PROP_POS_FRAMES,round(rate*offset(names[i])/30))
    last=-1
    for j in range(length[i]):
        k=int(j*rate/30)
        if k!=last:
            ok,p=cap.read()
            if not ok or p.shape[:2]!=(1104,1032):raise ValueError(names[i])
            h=round(1104*E/1032)
            view=np.full((H,E,3),12,np.uint8)
            view[(H-h)//2:(H-h)//2+h]=cv.resize(p,(E,h),interpolation=cv.INTER_AREA)
            last=k
        yield view
    cap.release()
def blend(outgoing,incoming,k,reverse):
    f=min(1,max(0,k));x=round(E*f*f*(3-2*f))
    if reverse:x=E-x
    a=incoming.copy()
    if reverse:a[:,:x]=outgoing[:,:x]
    else:a[:,x:]=outgoing[:,x:]
    if 0<x<E:cv.line(a,(x,0),(x,H),(89,191,255),6)
    return a
# Encode only after checking each game stream. No score, effects or audio from other applications.
def soundtrack(folder):
    if not live:return out/'FC-Dust-on-the-Dial.wav'
    track=folder/'game.wav'
    with wave.open(str(track),'wb') as wav:
        wav.setparams((2,2,48000,0,'NONE','NONE'))
        for i,e in enumerate(entries):
            pcm=sp.check_output(['ffmpeg','-loglevel','error','-i',str(path(i)),'-map','0:a:0','-ac','2','-ar','48000','-f','s16le','-'])
            n=length[i]*1600
            start=offset(names[i])*1600
            audio=np.frombuffer(pcm,dtype='<i2').reshape(-1,2)[start:start+n].astype(float)
            if len(audio)!=n or np.max(abs(audio))<30:raise ValueError(e[0])
            audio*=min(10**(e[2]/20),29000/np.max(abs(audio)))
            ramp=np.linspace(0,1,2400)[:,None]
            audio[:2400]*=ramp
            audio[-2400:]*=ramp[::-1]
            wav.writeframes(audio.astype('<i2').tobytes())
    return track
tmp=tempfile.TemporaryDirectory(dir=out)
scratch=Path(tmp.name)
title='Field report' if live else 'Dust on the Dial'
destination=out/('FC-Field-Report.mp4' if live else 'FC-Mojave-Showcase.mp4')
def metadata():
    lines=[';FFMETADATA1']
    frame=0
    for i,count in enumerate(length):
        caption='Eight-ball and nine-ball' if live and compare and names[i]=='Eight' else ' '.join(chapters[i][1:3]).title()
        lines.extend(['[CHAPTER]','TIMEBASE=1/30','START='+str(frame),'END='+str(frame+count),'title='+caption])
        frame+=count
    path=scratch/'chapters.txt'
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return path
cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','30','-i','-','-i',str(soundtrack(scratch)),'-f','ffmetadata','-i',str(metadata()),'-map','0:v','-map','1:a','-map_chapters','2','-c:v','libx264','-threads','6','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-movflags','+faststart','-metadata','title=Filthy Casuals | '+title,str(scratch/'cut.mp4')]
with sp.Popen(cmd,stdin=sp.PIPE) as enc:
    assert not live or len(entries)>=5
    prior=None
    for i in range(len(names)):
        print(names[i],flush=True)
        split=source(i,out/'FC-Nine-Live.mp4') if live and compare and names[i]=='Eight' else None
        for j,eye in enumerate(source(i)):
            card=half(i,j)
            if split:
                card=next(split).copy()
                eye=eye.copy()
                for image,text in [(eye,'08  /  EIGHT-BALL'),(card,'09  /  NINE-BALL')]:
                    cv.rectangle(image,(35,63),(446,130),(30,35,17),-1)
                    cv.line(image,(35,63),(35,130),(89,191,255),6)
                    cv.putText(image,text,(59,110),cv.FONT_HERSHEY_DUPLEX,1.16,(167,217,227),2,cv.LINE_AA)
            if i and j<27:
                eye=blend(prevcard,eye,j/10,i%2==1)
                card=blend(prior,card,(j-12)/14,i%2==1)
            frame=np.hstack((eye,card) if i%2==0 else (card,eye))
            if (i==0 and j<12) or (i==len(names)-1 and j>=length[i]-31):
                frame=cv.convertScaleAbs(frame,alpha=j/12 if i==0 else (length[i]-1-j)/31)
            if names[i]=="Flight" and 28<j<90:
                # Follow the actual green instrument. Skip if the display leaves the view.
                roi=eye[220:675,125:755]
                b,g,r=cv.split(roi)
                mask=((g>125)&(g>r*1.28)&(g>b*1.4)).astype('uint8')
                _,_,stats,centers=cv.connectedComponentsWithStats(mask)
                if len(stats)>1:
                    ix=1+np.argmax(stats[1:,4])
                    x,y=np.rint(centers[ix]).astype(int)+[125+(E if i%2 else 0),220]
                    if stats[ix,4]>350:
                        ink=(89,191,255)
                        cv.line(frame,(x+94,y),(x+148,y),ink,3,cv.LINE_AA)
                        cv.line(frame,(x+148,y),(x+201,y-53),ink,3,cv.LINE_AA)
                        cv.rectangle(frame,(x+200,y-77),(x+397,y-31),(19,37,34),-1)
                        cv.putText(frame,'NOSE CAM',(x+216,y-44),cv.FONT_HERSHEY_DUPLEX,.9,ink,2,cv.LINE_AA)
            enc.stdin.write(frame.data)
        prior,prevcard=eye,card
    enc.stdin.close()
    if enc.wait():raise RuntimeError('Export failed')

(scratch/'cut.mp4').replace(destination)
tmp.cleanup()
