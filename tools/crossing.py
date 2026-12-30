"""The short edit. Keep the whole composed game frame and native timing.
Two-up comparisons have distinct sources. Poster copy and chapters follow the action.
"""
from pathlib import Path
import cv2 as cv
import numpy as np
import subprocess as sp
import wave, tempfile, json, sys
out=Path(__file__).resolve().parents[1]/'outputs'
cv.setNumThreads(2)
fps=24

def detail(k,frame):
    if k in ('StakesEarned','SplitScore'):return frame[420:574,570:850]
    if k in ('SteadyPhoto','SteadyReplay'):
        m=cv.getRotationMatrix2D((247,643),-36,4.7)
        m[:,2]+=[153,-422]
        return cv.warpAffine(frame,m,(799,442),flags=cv.INTER_CUBIC)
    if k=='SteadyOrders':
        m=cv.getRotationMatrix2D((275,657),-36,4)
        m[:,2]+=[125,-436]
        return cv.warpAffine(frame,m,(799,442),flags=cv.INTER_CUBIC)
    return None

def movie(k):
    if k in ('Ranger-Stage','Summon'):return out/f'FC-{k}.mp4'
    if k=='Threshold':return out/'FC-Threshold.mp4'
    return out/('FC-'+k+('' if k=='Mojave-Trailer' else '-Live')+'.mp4')


def threshold_sound(n):
    import sys
    sys.path.insert(0,str(out.parent/'pool-vr'))
    from author_sunny_pose import BSA,archive
    bank=BSA(Path(archive.f.name).with_name('Fallout - Sound.bsa'))
    bed=np.zeros((n*2000,2),np.float32)
    def sound_at(key,at,level,pan=0,limit=15):
        clip=next(k for k in bank.entries if k.endswith(key))
        raw=sp.check_output(['ffmpeg','-v','error','-i','pipe:0','-ac','2','-ar','48000','-f','f32le','-'],input=bank.read(clip))
        a=np.frombuffer(raw,'<f4').reshape(-1,2)
        t=round(at*48000)
        a=a[:min(len(bed)-t,int(limit*48000))].copy()
        a*=level/max(.001,np.abs(a).max())
        fade=min(9600,len(a)//3)
        a[-fade:]*=np.linspace(1,0,fade)[:,None]
        bed[t:t+len(a)]+=a*[1-pan,1+pan]
    sound_at('amb_windgust_mellow_01.ogg',0,.23)
    sound_at('amb_windgust_mellow_02.ogg',4.5,.16)
    for i,t in enumerate([.26,.89,1.52,2.14,2.77,3.23,3.86,4.49,5.11,5.84,6.49,7.19,7.92,8.68]):
        side='right' if i%2 else 'left'
        sound_at(side+'\\fst_dirt_walk_0'+str((5+i//2%5) if i%2 else (1+i//2%4))+'.wav',t,.2 if i<5 else .39,.12*(-1)**i)
    sound_at('ambr_cave_crumble_01.ogg',6.9,.115)
    sound_at('obj_bookspecial_focus.wav',9.08,.23)
    sound_at('obj_bookspecial_pageturn_01.wav',10.23,.41)
    sound_at('qstendpowerupturbine.wav',10.92,.41)
    sound_at('ui_vats_enter.wav',12.56,.44)
    bed[:4200]*=np.linspace(0,1,4200)[:,None]
    bed[-2600:]*=np.linspace(1,0,2600)[:,None]
    return (bed*(26400/np.abs(bed).max())).astype('<i2').tobytes()

def sound(w,k,start,n):
    if k=='Threshold':
        w.writeframes(threshold_sound(n))
        return
    raw=sp.check_output(['ffmpeg','-v','error','-ss',str(start),'-i',str(movie(k)),'-t',str(n/fps),'-map','0:a','-ar','48000','-ac','2','-f','s16le','-'])
    seg=np.frombuffer(raw,'<i2').reshape(-1,2).astype('float32')[:n*2000]
    assert len(seg)>=n*2000-1000 and np.max(abs(seg))>20,k
    seg*=min(30,28600/np.max(abs(seg)),3100/max(1,np.sqrt(np.mean(seg**2))))
    ramp=np.linspace(0,1,1800)[:,None]
    seg[:1800]*=ramp;seg[-1800:]*=ramp[::-1]
    w.writeframes(seg.astype('<i2').tobytes()+bytes(4*(n*2000-len(seg))))

def shot(k,start,n):
    c=cv.VideoCapture(str(movie(k)))
    rate=c.get(cv.CAP_PROP_FPS)
    assert c.isOpened() and abs(rate-round(rate))<.01,k
    c.set(cv.CAP_PROP_POS_FRAMES,round(start*rate))
    try:
        for i in range(n):
            ok,x=c.read()
            assert ok,(k,i)
            yield x
            if int((i+1)*rate/fps)-int(i*rate/fps)==2:c.grab()
    finally:c.release()

from PIL import Image, ImageFont, ImageDraw
from functools import lru_cache
@lru_cache
def landscape():
    # Two background plates from the same project print, with a feathered sky.
    art=str(out.parent/'assets/mojave-road.png')
    def plate(vf):
        raw=sp.check_output(['ffmpeg','-v','error','-i',art,'-vf',vf,'-pix_fmt','bgr24','-f','rawvideo','-'])
        return np.frombuffer(raw,np.uint8).reshape(-1,910,3)
    sky=plate('crop=iw*0.29:ih*0.8:0:0,scale=910:1080')
    ground=plate('scale=-2:525,crop=910:525:iw-910:0')
    layer=sky.copy()
    layer[-525:]=ground
    a=np.linspace(0.,1.,36)[:,None,None]
    layer[-525:-489]=ground[:36]*a+sky[-525:-489]*(1-a)
    return layer

def lettering(kicker,headline,sub):
    printplate=Image.new('RGBA',(910,630))
    pen=ImageDraw.Draw(printplate)
    amber='#ffb633'
    cream='#ffe4a3'
    def line(text,y,size,face,color,shadow=False):
        while True:
            font=ImageFont.truetype('C:/Windows/Fonts/'+face+'.TTF',size)
            if pen.textlength(text,font=font)<812:break
            size-=2
        if shadow:
            for d in range(9,0,-1):
                pen.text((455+d,y+d),text,font=font,fill='#c5471a',anchor='mm')
        pen.text((455,y),text,font=font,fill=color,anchor='mm')
    if pen.textlength(kicker.upper(),font=ImageFont.truetype('C:/Windows/Fonts/FRADMCN.TTF',40))>460:
        raise ValueError('Kicker too wide '+kicker)
    for x in (67,701):
        pen.line((x,98,x+144,98),fill=amber,width=3)
        pen.line((x,107,x+144,107),fill=amber,width=1)
    line(kicker.upper(),102,40,'FRADMCN',amber)
    words=headline.split('|')
    for i,w in enumerate(words):
        line(w.upper(),292+(i-(len(words)-1)/2)*146,156,'BERNHC',cream,True)
    line(sub,516,55,'ROCKI',cream)
    return np.asarray(printplate)[:,:,[2,1,0,3]]

@lru_cache
def sign(name,width):
    plate=cv.imread(str(out/f'Filthy-{name}.png'),cv.IMREAD_UNCHANGED)
    return cv.resize(plate,(width,round(width*.6)),interpolation=cv.INTER_AREA)

def over(frame,plate,x,y,opacity=1.):
    dst=frame[y:y+plate.shape[0],x:x+plate.shape[1]]
    alpha=plate[:,:,3:4].astype(np.float32)*(opacity/255)
    dst[:]=dst*(1-alpha)+plate[:,:,:3]*alpha

def endcard(n):
    poster=cv.imread(str(out.parent/'assets/mojave-road.png'))
    bg=cv.resize(poster,(2880,1080),interpolation=cv.INTER_CUBIC)
    stamp=Image.new('RGBA',(1080,144))
    pen=ImageDraw.Draw(stamp)
    pen.text((540,52),'A MOD BY',font=ImageFont.truetype('C:/Windows/Fonts/FRADMCN.TTF',38),anchor='mm',fill='#ffb633')
    pen.text((540,106),'astr0n1c',font=ImageFont.truetype('C:/Windows/Fonts/ROCKB.TTF',59),anchor='mm',fill='#ffe4a3')
    credit=np.asarray(stamp)[:,:,[2,1,0,3]]
    for i in range(n):
        x=round(930*i/n)
        canvas=bg[:,x:x+1920].copy()
        shade=np.linspace(.85,.03,1920,dtype='float32')[:,None]
        canvas[:]=canvas*(1-shade)+np.array([37,50,6],np.float32)*shade
        t=min(i/18,1)
        logo=sign('Neon',1130)
        over(canvas,logo,64,93+round(90*(1-t)**3),min(1,t*2))
        over(canvas,credit,82,772,min(1,max(0,(i-10)/10)))
        if i>n-14:canvas=cv.convertScaleAbs(canvas,alpha=(n-1-i)/13)
        yield canvas

def compose(k,start,n,other):
    if k=='Mojave-Trailer':
        yield from endcard(n)
        return
    if k=='Threshold':
        for i,x in enumerate(shot(k,start,n)):
            if i<15:x=cv.convertScaleAbs(x,alpha=i/15)
            if i>=n-6:x=cv.convertScaleAbs(x,alpha=1,beta=195*((i-n+7)/6)**2)
            yield x
        return
    it=shot(k,start,n)
    canvas=np.zeros((1080,1920,3),np.uint8)
    canvas[:,:910]=landscape()
    canvas[:,901:905]=(56,159,230)
    canvas[:,905:910]=(23,66,180)
    entries=copy[k]
    for i,frame in enumerate(it):
        assert frame.shape==(1104,1032,3)
        for j,(at,*lines) in enumerate(entries):
            if i==round(at*fps):
                startframe=i
                if k=='Watchpost':
                    letters=np.zeros((630,910,4),np.uint8)
                    letters[8:482,60:850]=sign('Garage',790)
                    letters[482:602]=lettering(lines[0],'',lines[2])[456:576]
                else:
                    letters=lettering(*lines)
                alpha=letters[:,:,3:4].astype(np.float32)/255
                end=landscape()[:630].copy()
                end[:]=end*(1-alpha)+letters[:,:,:3]*alpha
        t=min(1.,(i-startframe)/10)
        shift=int(35*(1-t)**3)
        if t<1 or i==startframe+10:
            cv.addWeighted(landscape()[:630],1-t,end,t,0,dst=canvas[:630,:910])
            if shift:canvas[:540,:901]=np.roll(canvas[:540,:901],shift,0)
            canvas[:,901:905]=(56,159,230)
            canvas[:,905:910]=(23,66,180)
        # Preserve the full view on the right. Enlarge the actual instrument
        # on the left during the pilot's look across to the center console.
        patch=detail(k,frame)
        if k in ('Gear','Layouts','ReloadModes'):
            patch=frame[350:666,176:747]
        if k=='SteadyTurnOpen':
            x=round(np.interp(i/fps,[0,2,4.4,5.8,8.65],[232,156,55,33,171]))
            patch=frame[417:638,x:x+400]
        if k=='SteadyTurnStroke':
            patch=frame[429:700,156:646]
        if k=='SteadyTurnReply':
            patch=frame[380:680,155:698]
        if k=='SteadyGlass' and 3.6<=i/fps<=16:
            u=i/fps
            # Measured glass centers every half second in the reviewed take.
            ts=np.arange(3.5,16.1,.5)
            cx=round(np.interp(u,ts,[262,303,338,372,394,398,398,398,403,410,417,421,421,420,408,381,342,306,275,251,247,254,279,329,385,427]))
            y=round(np.interp(u,ts,[645,640,632,625,622,621,621,621,622,624,626,627,627,627,626,625,622,621,621,622,622,621,620,618,619,619]))
            patch=frame[y-80:y+80,cx-145:cx+145]
        if patch is not None:
            cv.rectangle(canvas,(37,552),(864,1015),(23,66,180),-1)
            cv.rectangle(canvas,(42,557),(859,1010),(56,159,230),-1)
            canvas[563:1005,51:850]=cv.resize(patch,(799,442),interpolation=cv.INTER_CUBIC)
        if k=='SteadyGlass' and i==round(16*fps)+1:
            canvas[540:,:901]=landscape()[540:,:901]
        cv.resize(frame,(1010,1080),dst=canvas[:,910:],interpolation=cv.INTER_AREA)
        if k=='Book' and i<9:
            yield cv.convertScaleAbs(canvas,alpha=1,beta=195*(1-i/9)**2)
        else:yield canvas

def export(timeline,name,visual=compose,audio=sound):
    with tempfile.TemporaryDirectory(dir=out.parent/'work') as td:
        d=Path(td)
        ff=['ffmpeg','-v','error','-y']
        pos=0
        with (d/'marks').open('w',encoding='utf8') as tags,wave.open(str(d/'mix.wav'),'wb') as w,sp.Popen(
            ff+['-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','24','-i','-','-an','-c:v','h264_nvenc','-preset','p5','-cq','17','-b:v','0','-maxrate','19M','-bufsize','38M','-pix_fmt','yuv420p','-g','48',str(d/'film.mp4')],stdin=sp.PIPE) as enc:
            w.setparams((2,2,48000,0,'NONE','NONE'))
            print(';FFMETADATA1',file=tags)
            for title,k,t,seconds,*other in timeline:
                n=round(seconds*fps)
                print(pos/fps,title,flush=True)
                print(f'[CHAPTER]\nTIMEBASE=1/24\nSTART={pos}\nEND={pos+n}\ntitle={title}',file=tags)
                audio(w,k,t,n)
                for frame in visual(k,t,n,other):
                    enc.stdin.write(frame.data)
                pos+=n
            enc.stdin.close()
            if enc.wait():raise RuntimeError('Video encode failed')
        tmp=d/'master.mp4'
        sp.run(ff+['-i','film.mp4','-i','mix.wav','-f','ffmetadata','-i','marks','-map','0:v','-map','1:a','-map_chapters','2','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart',str(tmp)],cwd=d,check=True)
        meta=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(tmp)]))['streams']
        assert int(meta[0]['nb_frames'])==pos and abs(float(meta[1]['duration'])-pos/24)<.05
        tmp.replace(out/f'FC-{name}.mp4')
        print('Duration',pos/fps)

copy={
 'Watchpost':[(0,'New Vegas VR','FILTHY|CASUALS','A mod by astr0n1c')],
 'Book':[(0,'Field manual','KUPO’S|BOOK','The Mojave has new rules.')],
 'BeamMidnight':[(0,'After sundown','LIGHTS|OUT','Good thing you packed one.')],
 'BeamDunes':[(0,'Wrist light','SPOTLIGHT','One narrow beam.'),(3.7,'Wrist light','FLOODLIGHT','Open up the beam.')],
 'BeamNeon':[(0,'Beam color','IN LIVING|COLOR','White, green or amber.')],
 'BeamSun0':[(0,'Back in daylight','HIGH|NOON','Even your shadow came along.')],
 'PracticeStroke':[(0,'Nine-ball','CALL YOUR|SHOT','VATS shows the line.'),(3.6,'Nine-ball','THE BREAK','The stroke is yours.')],
 'SteadyOpen':[(0,'Prospector Saloon','SUNNY|BREAKS','Nine-ball in Goodsprings.')],
 'SteadyStroke':[(0,'Prospector Saloon','YOU’RE UP','Mind the cushion.'),(6.3,'Nine-ball','NO LUCK','Back to Sunny.')],
 'Radio':[(0,'On the air','RADIO|NEW VEGAS','Find your frequency.')],
 'SteadyJeep':[(0,'Two ways to drive','TAKE THE|WHEEL','Both hands on the rim.'),(6.25,'Two ways to drive','HANDS OFF','Steer with the stick.')],
 'SteadyRoadster':[(0,'The roadster','OPEN ROAD','Plenty of gas. For now.')],
 'RideBrahmin':[(0,'Brahmin','TWO HEADS','No gas required.')],
 'RideBighorner':[(0,'Bighorner','HANG ON','Bighorners don’t need roads.')],
 'SteadyPilot':[(0,'Vertibird','LIFT OFF','Above the Mojave.'),(5.4,'Vertibird','NOSE CAM','Live on the dash.')],
 'SteadyHands':[(0,'Finger tracking','LIGHT|TOUCH','Loosen your grip.')],
 'Wheels':[(0,'Gear on the go','PACK LIGHT','Keep your favorites close.')],
 'Build':[(0,'Settlements','STAKE A|CLAIM','Build your own outpost.')]
}
copy.update({
 'SteadyGlass':[(0,'Vertibird','LIFT OFF','Climb out over the flats.'),
                 (3.6,'Flight instruments','FORWARD|VIEW','Live on the center console.'),
                 (16.04,'Vertibird','BANK LEFT','Follow the ridgeline.')],
 'SteadyRimJeep':copy['SteadyJeep'],
 'Seat':[(0,'Seat memory','MAKE IT|YOURS','Each car remembers its driver.')],
 'RideScorpion':[(0,'Giant radscorpion','MIND THE|TAIL','Plenty of legroom.')],
 'RideNightstalker':[(0,'Nightstalker','QUIET|RIDE','Until the tail starts rattling.')],
 'RideDeathclaw':[(0,'Deathclaw','SIXTY|SECONDS','Stay on that long. Then steer.')],
 'RideYao':[(0,'Yao guai','BAD IDEA','Especially the dismount.')],
 'BeamShape':[(0,'Brightness','LOW LIGHT','Keep it dim.'),(3.4,'Brightness','HIGH BEAM','Light up the room.')],
 'BeamReach':[(0,'Beam range','5 METERS','Close quarters.'),(3.35,'Beam range','40 METERS','At full reach.')],
 'ReloadModes':[(0,'Reload options','BY HAND','Tutorials use manual reloads.')],
 'SteadyAuto':[(0,'Automatic reload','ON AUTO','The tutorial steps aside.')],
 'Layouts':[(0,'Controller profiles','YOUR CALL','Remap the controls.')],
 'Gear':[(0,'Holsters','ON YOUR|HIP','Save a holster layout.')],
 'Wrist':[(0,'Eyebot','EYES IN|THE SKY','Bring the feed to your wrist.')],
 'Eight':[(0,'Prospector Saloon','EIGHT BALL','Stripes or solids?')],
 'SixRed':[(0,'Prospector Saloon','SIX REDS','A short game of snooker.')],
 'SplitScore':[(0,'Nine-ball winnings','HOUSE|PAYS','Regular cue + 150 caps')],
 'StakesEarned':[(0,'Nine-ball winnings','HOUSE|PAYS','Regular cue + 150 caps')],
 'SteadyPhoto':[(0,'Eyebot','SAY|CHEESE','A snapshot in green.')],
 'SteadyReplay':[(0,'Clip library','ROLL IT|BACK','Watch it on your wrist.')],
 'SteadyAdjust':[(0,'Settlement builder','A LITTLE|TO THE LEFT','Grip to turn and slide.')],
 'SteadyOrders':[(0,'Command radio','ALPHA,|COME IN','Squad orders on your wrist.'),(4.6,'Field kit','HOLD|POSITION','Alpha squad.')],
 'SteadyTurnOpen':copy['SteadyOpen'],
 'SteadyTurnStroke':[(0,'Nine-ball','YOUR TURN','Line it up with VATS.'),(5.05,'Nine-ball','EASY NOW','Leave her a tough one.')],
 'SteadyTurnReply':[(0,'Prospector Saloon','BACK TO|SUNNY','Nine in wins it.')],
})
intro=[('The crossing','Threshold',0,14),('Kupo\u2019s book','Book',1.2,10)]
lamps=[('Midnight','BeamMidnight',.6,6.56),('Spot and flood','BeamDunes',.5,6.9),
       ('Beam color','BeamNeon',1,8.84),('Brightness','BeamShape',7.16,6.55),('Beam range','BeamReach',.42,6.28),('Head shadow','BeamSun0',1.3,5.07)]
road=[('Driver seat','Seat',.45,7.8),('On the dial','Radio',3.88,6.85),
      ('Behind the wheel','SteadyRimJeep',.2,11.85),('Open road','SteadyRoadster',1.36,8.65),
      ('Brahmin','RideBrahmin',1.18,5.3),('Bighorner','RideBighorner',1.25,8.7),('Yao guai','RideYao',.75,7.8)]
if __name__=='__main__' and '--exchange' in sys.argv:
    road.extend([('Nightstalker','RideNightstalker',.65,9.95),
                 ('Giant radscorpion','RideScorpion',.4,9.85),
                 ('Deathclaw','RideDeathclaw',1.5,9.8)])
gear=[('Eyebot','Wrist',7.6,8.7),('Finger tracking','SteadyHands',.3,6.7),('Controller profiles','Layouts',15,5.7),
      ('Holster layouts','Gear',.24,5.3),('Wheel slots','Wheels',.5,8.8),('Reload tutorial','ReloadModes',.25,5.4),
      ('Automatic reload','SteadyAuto',.1,7.5)]
town=[('Settlement building','Build',1,8.3),('Filthy Casuals','Watchpost',8.65,7.95)]
badge=[('Filthy Casuals / astr0n1c','Mojave-Trailer',439,4.5)]
flight=[('Flying the Vertibird','SteadyGlass',.2,21.1)]
game=[('Eight-ball','Eight',.4,5.8),('Six-red snooker','SixRed',.33,5.8),('Sunny breaks','SteadyTurnOpen',.15,8.65)]
if __name__=='__main__':
    if '--stroke' in sys.argv or '--exchange' in sys.argv:
        game.append(('Your turn','SteadyTurnStroke',.2,10.9))
    if '--exchange' in sys.argv:
        game.extend([('Sunny replies','SteadyTurnReply',.12,9.41),('Nine-ball winnings','SplitScore',.12,3.55)])
        gear[1:1]=[('Eyebot snapshot','SteadyPhoto',.38,5.45),('Wrist playback','SteadyReplay',.5,5.94)]
        town.insert(1,('Fine placement','SteadyAdjust',.35,6.85))
        town.append(('Command radio and squad orders','SteadyOrders',2.2,8.85))
    export(intro+gear+lamps+game+town+road+flight+badge,'Crossing' if '--exchange' not in sys.argv else 'Crossing-Exchange')
