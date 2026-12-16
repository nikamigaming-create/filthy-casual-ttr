"""Long-form game-sound cut. Only project Blender renders and reviewed final eyes."""
from pathlib import Path
import subprocess as sp
import wave,json,sys
import cv2 as cv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import portal_fx as fx
cv.setNumThreads(2)
out=fx.base/'outputs'
fps=24
spf=48000//fps
def source(k):return out/f'FC-{k}-Live.mp4'
# The lower plate follows the action, never the camera. Times are seconds into the cut.
takes=[
('Book',0,15,"Kupo's book",[(0,"Controls|Field manual"),(5.2,"Right trigger|Turn the page")]),
('Settings',0,20,'Pip-Boy',[(0,'Quick|Settings'),(4,'Wrist light'),(7,'Comfort'),(10.5,'Gear'),(14,'Bindings'),(17,'World')]),
('Comfort',7.75,8.75,'Grip pressure',[(0,'Grip at 55%|Release at 25%'),(4,'Walking pace|Finger tracking')]),
('SteadyHands',0,11.75,'Finger tracking',[(0,'Left hand|Squeeze & release'),(5.75,'Right hand|Squeeze & release')]),
('LightMenu',0,22.5,'Wrist light',[(0,'Brightness|Beam width'),(6,'Reach|Light color'),(14,'Lamp position|Head shadow')]),
('Light',0,12,'Wrist aiming',[(0,'Light on'),(4,'Follow the beam'),(9.6,'Light off')]),
('BeamColor',0,17,'Light color',[(0,'Warm white'),(3.5,'White'),(6.86,'Green'),(10.14,'Amber'),(13.56,'Warm white')]),
('BeamShape',0,17,'Beam settings',[(0,'Width|12 degrees'),(3.81,'Width|62 degrees'),(6.95,'Brightness|0.3'),(10.45,'Brightness|3.0'),(13.8,'Width|32 degrees')]),
('BeamReach',0,14,'Reach setting',[(0,'5 meters'),(3.66,'40 meters'),(6.86,'5 meters'),(10.2,'15 meters')]),
('BeamMount',0,20.75,'Lamp position',[(0,'Forward|+5.7 cm'),(3.52,'Height|10 cm'),(7.1,'Forward|-4.3 cm'),(10.2,'Height|6 cm'),(13.52,'Head shadow|Off'),(16.89,'Head shadow|On')]),
('Wheels',0,15.25,'Inventory',[(0,'Weapon wheel'),(3.2,'Next page'),(7.8,'Aid wheel'),(11,'Next page')]),
('Gear',0,8,'Holsters',[(0,'Save & load|Layouts'),(4,'Previews|Edit markers')]),
('Layouts',0,20,'Profiles',[(0,'Gear|Wheel slots'),(4,'Wheel editor'),(8,'Quick settings'),(12,'Controllers'),(15.5,'Slot 1|Bindings')]),
('ReloadModes',0,14.5,'Reload modes',[(0,'Tutorial on|Manual reload'),(4.6,'Tutorial off|Still manual'),(7.2,'Tutorial on|Manual reload'),(10.5,'Automatic|Tutorial off')]),
('SteadyAuto',0,8,'Auto reload',[(0,'Last round'),(3.7,'Reloaded|12 rounds')]),
('Eight',0,7,'Eight-ball',[(0,'Practice|Full rack')]),
('Nine',0,7,'Nine-ball',[(0,'Practice|Diamond rack')]),
('SixRed',0,7,'Snooker',[(0,'Six reds|Six colors')]),
('Match',0,45,'Nine-ball',[(0,'Sunny breaks'),(7,'Cue selection'),(13,'Pool VATS'),(18,'Watch the roll'),(26,'Next shot'),(34,'Sunny returns')]),
('World',14.5,21,'Settlements',[(0,'World menu'),(4.5,'Building plans|Settler jobs'),(15,"Who’s Who|Faction lists")]),
('Build',0,10.5,'Construction',[(0,'Piece preview'),(3.2,'Place a well')]),
('Watchpost',0,17,'The watchpost',[(0,'Main gate'),(5.5,'Guard posts'),(11,'Camp perimeter')]),
('SteadyRide',0,13,'Bighorner',[(0,'Mounted travel'),(4,'Turn right'),(8,'Slow to a stop')]),
('Seat',0,9,'Driver seat',[(0,'Adjust position'),(4,'Height & reach'),(7,'Save position')]),
('Radio',0,11,'Car radio',[(0,'Power on'),(.97,'Radio|New Vegas'),(4,'Mysterious|Broadcast'),(7.5,'Sierra Madre|Broadcast')]),
('Jeep',0,10.8,'Driving',[(0,'Grip steering'),(6.45,'Stick steering|Knee support')]),
('Wrist',7.5,11.4,'Eyebot',[(0,'Wrist preview'),(5.25,'Remote flight')]),
('Flight',0,11,'Vertibird',[(0,'Nose camera'),(4.8,'Cyclic|& collective')])]
def frames(sec):return round(sec*fps)
def read_audio(key):
    a=sp.check_output(['ffmpeg','-v','error','-i',str(source(key)),'-map','0:a:0','-ac','2','-ar','48000','-f','s16le','-'])
    return np.frombuffer(a,'<i2').reshape(-1,2)
def play(w,key,offset,length,fade=.035):
    raw=read_audio(key)
    seg=raw[round(offset*48000):round(offset*48000)+length*spf].astype('float32')
    assert len(seg)==length*spf and np.max(abs(seg))>20,key
    seg*=min(27,25900/np.max(abs(seg)),2400/max(1,np.sqrt(np.mean(seg**2))))
    n=min(len(seg)//3,round(48000*fade))
    ramp=np.linspace(0,1,n)[:,None]
    seg[:n]*=ramp;seg[-n:]*=ramp[::-1]
    w.writeframes(seg.astype('<i2').tobytes())
def plaque(label,lower):
    W=360;H=180 if lower else 131
    im=Image.new('RGB',(W,H),'#15140f')
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((2,2,W-3,H-3),13,fill='#191c16',outline='#796036',width=5)
    draw.rounded_rectangle((10,10,W-11,H-11),8,fill='#081711',outline='#322c1a',width=3)
    for x in (21,W-22):
        for y in (21,H-22):
            draw.ellipse((x-5,y-5,x+5,y+5),fill='#9b8452')
            draw.line((x-4,y+2,x+4,y-2),fill='#342510',width=2)
    for y in range(31,H-30,4):draw.line((25,y,W-25,y),fill='#10231d')
    rows=label.upper().split('|')
    for i,row in enumerate(rows):
        size=50 if lower else 53
        while True:
            font=ImageFont.truetype('C:/Windows/Fonts/FRADMCN.TTF',size)
            if draw.textlength(row,font=font)<W-52:break
            size-=1
        draw.text((W//2,H//2+(i-(len(rows)-1)/2)*54),row,font=font,anchor='mm',fill='#acecba' if lower else '#ffcb70')
    return np.array(im)[:,:,::-1]
def game(key,start,duration,title,labels):
    cap=cv.VideoCapture(str(source(key)))
    rate=cap.get(cv.CAP_PROP_FPS)
    assert cap.isOpened() and rate in (24,30)
    cap.set(cv.CAP_PROP_POS_FRAMES,round(start*rate))
    f=fx.bezel.copy()
    f[95:226,66:426]=plaque(title,False)
    labels={frames(t):plaque(label,True) for t,label in labels}
    n=frames(duration)
    try:
        for j in range(n):
            ok,p=cap.read()
            assert ok and p.shape[:2]==(1104,1032),(key,j)
            if j in labels:f[793:973,1494:1854]=labels[j]
            cv.resize(p,(898,960),dst=f[60:1020,511:1409],interpolation=cv.INTER_LINEAR)
            if key=='Book' and j<15:
                yield cv.convertScaleAbs(f,alpha=j/15,beta=238*(1-j/15))
            elif key=='Eight' and j>=n-36:
                ix=min(44,round((j-n+36)*1.25))
                g=cv.resize(cv.imread(str(fx.work/f'eight{ix:03}.png'),cv.IMREAD_UNCHANGED),(1920,1080))
                alpha=g[:,:,3:4].astype('float32')*(min(1,(j-n+36)/5)/255)
                yield (g[:,:,:3]*alpha+f*(1-alpha)).astype('uint8')
            else:yield f
            if int((j+1)*rate/fps)-int(j*rate/fps)==2:cap.grab()
    finally:cap.release()
def encode(name,iterator):
    dest=fx.work/name
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','24','-i','-','-an',
        '-c:v','h264_nvenc','-preset','p4','-rc','vbr','-cq','17','-b:v','0','-maxrate','22M','-bufsize','40M','-pix_fmt','yuv420p','-g','48',str(dest)]
    count=0
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for p in iterator:
            assert p.shape==(1080,1920,3)
            enc.stdin.write(np.ascontiguousarray(p).data)
            count+=1
        enc.stdin.close()
        if enc.wait():raise RuntimeError(name)
    return count
def gameplay():
    for take in takes:
        print(take[0],flush=True)
        yield from game(*take)
    back=fx.credits()
    for i in range(108):
        p=fx.logo(back.copy(),min(89,round(1.25*i)))
        yield cv.convertScaleAbs(p,alpha=min(1,(107-i)/18))
if __name__=='__main__' and '--body' in sys.argv:
    count=encode('show.mp4',gameplay())
    assert count==sum(frames(t[2]) for t in takes)+108

def journey():
    for i in range(723):
        if i==534:
            for j in range(88):
                pic=cv.resize(cv.imread(str(fx.work/f'{j:03}.jpg')),(1920,1080))
                yield fx.particles(pic,j)
        p=cv.resize(cv.imread(str(fx.work/f'trek{i:04}.jpg')),(1920,1080))
        if i>=534:
            small=cv.resize(p,(480,270),interpolation=cv.INTER_AREA)
            g=cv.subtract(small[:,:,1],small[:,:,2])
            small[g<36]=0
            glow=cv.addWeighted(cv.GaussianBlur(small,(0,0),4),.09,cv.GaussianBlur(small,(0,0),13),.08,0)
            p=cv.add(p,cv.resize(glow,(1920,1080)))
        if 675<=i<699:
            # Wrap the leading edge of the crossing in luminous mist.
            a=fx.ease((i-675)/10)*fx.ease((699-i)/7)
            mist=cv.resize(cv.imread(str(fx.work/f'trek{696+(i-675)//2:04}.jpg')),(1920,1080))
            y,x=np.ogrid[:270,:480]
            mask=np.clip(2.1-((x-230)/64)**2-((y-180)/128)**2,0,1)
            alpha=cv.resize((mask*a).astype('float32'),(1920,1080))[:,:,None]
            p=(p*(1-alpha)+mist*alpha).astype('uint8')
        if i>708:
            a=fx.ease((i-708)/14)
            p=cv.convertScaleAbs(p,alpha=1-a,beta=238*a)
        elif i<18:p=cv.convertScaleAbs(p,alpha=fx.ease(i/18))
        yield p

def finish():
    d=fx.work
    assert encode('journey.mp4',journey())==811
    with wave.open(str(d/'game.wav'),'wb') as w:
        w.setparams((2,2,48000,0,'NONE','NONE'))
        for k,s,n in [('Watchpost',1.5,300),('Watchpost',1.6,90),('Book',0,232),('Wrist',10,189)]:
            play(w,k,s,n,.12)
        for k,s,t,*_ in takes:play(w,k,s,frames(t))
        play(w,'Book',8,108,.45)
    (d/'list.txt').write_text("file 'journey.mp4'\nfile 'show.mp4'\n")
    for intro,name in [(True,'Mojave-Trailer'),(False,'Field-Report')]:
        chapters=[('The crossing',811)] if intro else []
        chapters.extend((title,frames(t)) for k,s,t,title,_ in takes)
        chapters.append(('Filthy Casuals / astr0n1c',108))
        pos=0
        with open(d/'chapters.txt','w',encoding='utf8') as meta:
            print(';FFMETADATA1',file=meta)
            for label,n in chapters:
                print(f'[CHAPTER]\nTIMEBASE=1/24\nSTART={pos}\nEND={pos+n}\ntitle={label}',file=meta)
                pos+=n
        inputs=['-f','concat','-safe','0','-i','list.txt'] if intro else ['-i','show.mp4','-ss',str(811/24)]
        dst=out/f'FC-{name}.mp4'
        tmp=dst.with_suffix('.partial.mp4')
        sp.run(['ffmpeg','-v','error','-y',*inputs,'-i','game.wav','-f','ffmetadata','-i','chapters.txt','-map','0:v:0','-map','1:a:0','-map_chapters','2','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart',str(tmp)],cwd=d,check=True)
        info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(tmp)]))['streams']
        assert int(info[0]['nb_frames'])==pos and abs(float(info[1]['duration'])-pos/24)<.05
        tmp.replace(dst)
        print(name,pos/24)
if __name__=='__main__' and '--body' not in sys.argv:
    if '--finish' not in sys.argv:encode('show.mp4',gameplay())
    finish()
