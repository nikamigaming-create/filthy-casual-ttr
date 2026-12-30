"""Build comparisons from menu readbacks and the matching in-game passes."""
from pathlib import Path
import cv2 as cv,numpy as np,subprocess as sp,json,wave,tempfile
from PIL import Image,ImageDraw,ImageFont
cv.setNumThreads(2)
out=Path(__file__).resolve().parents[1]/'outputs'
def path(k):return out/f'FC-{k}-Live.mp4'
def mark(key,i):
    return json.loads((out/('FC-'+key+'.json')).read_text())[i]
def pair(key,x,y,name):
    def side(i):
        t,row,value=mark(key,i)
        if key=='BeamMount' and i<4:
            axis=5 if name.endswith('FORWARD') else 6
            value=next(mark(key,j)[2] for j in range(i,-1,-1) if mark(key,j)[1]==axis)
        return key,t+.45,value.upper()
    return (name,side(x),side(y))
comparisons=[
 ('FILTHY   /   LIGHT',('LightMenu',2.2,'OPEN LIGHT'),('Light',1.85,'AIM WITH YOUR WRIST')),
 pair('BeamColor',0,1,'BULB COLOR'),
 pair('BeamColor',2,3,'BULB COLOR'),
 pair('BeamShape',0,1,'BEAM WIDTH'),
 pair('BeamShape',2,3,'BRIGHTNESS'),
 pair('BeamReach',0,1,'REACH SETTING'),
 pair('BeamMount',1,2,'LAMP   /   FORWARD'),
 pair('BeamMount',2,3,'LAMP   /   UPWARD'),
 pair('BeamMount',4,5,'HEAD SHADOW SETTING')]
def panel(name,key,start,label,n):
    img=Image.new('RGBA',(960,1080))
    draw=ImageDraw.Draw(img)
    for y,s,face,size,ink in [(64,name,'consolab',33,'#ffb749'),(921,label,'FRADMCN',80,'#fff2cd')]:
        font=ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size)
        box=draw.textbbox((56,y),s,font,anchor='lt')
        draw.rectangle((32,y-16,box[2]+22,box[3]+15),fill='#0d2822')
        draw.rectangle((32,y-16,39,box[3]+15),fill='#ffbb44')
        draw.text((56,y),s,font=font,anchor='lt',fill=ink)
    p=np.asarray(img)
    mask=p[:,:,3]>0
    cap=cv.VideoCapture(str(path(key)))
    rate=cap.get(cv.CAP_PROP_FPS)
    assert rate>=24,key
    cap.set(cv.CAP_PROP_POS_FRAMES,round(start*rate))
    for j in range(n):
        ok,eye=cap.read()
        assert ok and eye.shape[:2]==(1104,1032),key
        f=np.zeros((1080,960,3),np.uint8)
        f[26:1053]=cv.resize(eye,(960,1027),interpolation=cv.INTER_AREA)
        f[mask]=p[mask,:3][:,::-1]
        yield f
        if int((j+1)*rate/24)-int(j*rate/24)>1:cap.grab()
    cap.release()
lengths=[86]+[62]*(len(comparisons)-1)
with tempfile.TemporaryDirectory(dir=out) as tmp:
    temp=Path(tmp)
    with wave.open(str(temp/'sound.wav'),'wb') as audio:
        audio.setparams((2,2,48000,0,'NONE','NONE'))
        for (name,a,b),n in zip(comparisons,lengths):
            raw=sp.check_output(['ffmpeg','-v','error','-ss',str(b[1]),'-i',str(path(b[0])),'-ar','48000','-ac','2','-f','s16le','-'])
            samples=np.frombuffer(raw,'<i2').reshape(-1,2)[:n*2000].astype(float)
            assert len(samples)==n*2000
            samples*=min(14,27500/np.max(abs(samples)))
            samples[:960]*=np.linspace(0,1,960)[:,None]
            samples[-960:]*=np.linspace(1,0,960)[:,None]
            audio.writeframes(samples.astype('<i2').tobytes())
    with sp.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','24','-i','-','-i',str(temp/'sound.wav'),'-c:v','libx264','-crf','16','-preset','veryfast','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(temp/'light.mp4')],stdin=sp.PIPE) as proc:
        for (name,a,b),n in zip(comparisons,lengths):
            print(name,a,b,flush=True)
            for j,(first,second) in enumerate(zip(panel(name,*a,n),panel(name,*b,n))):
                f=np.hstack((first,second))
                cv.line(f,(960,0),(960,1080),(80,175,232),4)
                if j<8 and name!=comparisons[0][0]:
                    pos=round(1920*(1-(1-j/8)**3))
                    f[:,pos:]=prev[:,pos:]
                proc.stdin.write(f.data)
            prev=f
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Light comparison failed')
    (temp/'light.mp4').replace(out/'FC-Light-Guide.mp4')
