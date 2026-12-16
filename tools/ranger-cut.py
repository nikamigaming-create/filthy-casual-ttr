"""A separate short. Native 24 fps reveals, complete eye, game effects only."""
from crossing import *
import sys
sys.path.insert(0,str(out.parent/'pool-vr'))
import author_sunny_pose as native
sounds=native.BSA(Path(native.archive.f.name).with_name('Fallout - Sound.bsa'))

@lru_cache
def effect(name):
    key=next(k for k in sounds.entries if k.endswith(name))
    pcm=sp.check_output(['ffmpeg','-loglevel','error','-i','pipe:0','-ar','48000','-ac','2','-f','f32le','-'],input=sounds.read(key))
    audio=np.frombuffer(pcm,'<f4').reshape(-1,2)
    return audio/max(.0001,np.abs(audio).max())

def score(w,k,t,n):
    if k not in ('Threshold','Ranger-Stage','Summon','Credit'):
        return sound(w,k,t,n)
    bed=np.zeros((n*2000,2))
    def at(name,time,gain,skip=0):
        offset=round(time*48000)
        if offset>=len(bed):return
        src=effect(name)[round(skip*48000):][:len(bed)-offset]
        bed[offset:offset+len(src)]+=src*gain
    at('amb_windgust_mellow_01.ogg',0,.10,t%2)
    if k=='Threshold':
        for j in range(4):
            at(('right\\fst_dirt_walk_05.wav','left\\fst_dirt_walk_01.wav')[j%2],.18+j*.57,.53)
    elif k=='Ranger-Stage':
        at('amb_electricarc_small_a_0%d.ogg'%(1+t//2),.04,.30)
        at(['ui_vats_enter.wav','ui_pipboy_holotape_start.wav','ui_vats_camera_in.wav','sfx_vertibird_approach.wav'][t//2],.18,.61)
        at('ui_vats_ready.wav',1.01,.20)
    elif k=='Summon':
        at('qstendpowerupturbine.wav',0,.57)
        at('amb_electricarc_small_b_02.ogg',.63,.27)
        at('ui_vats_camera_in.wav',1.38,.49)
        at('ui_radio_signalfound2.wav',3.2,.33)
    else:
        at('ui_vats_camera_out.wav',0,.53)
        at('ui_pipboy_holotape_stop.wav',2.55,.39)
    bed[:720]*=np.linspace(0,1,720)[:,None]
    bed[-4100:]*=np.linspace(1,0,4100)[:,None]
    w.writeframes((np.tanh(bed)*28800).astype('<i2').tobytes())

def bloom(img):
    small=cv.resize(img,(480,270),interpolation=cv.INTER_AREA)
    hot=cv.subtract(small,(148,148,148,0))
    hot=cv.addWeighted(cv.GaussianBlur(hot,(0,0),2),.85,cv.GaussianBlur(hot,(0,0),11),1.15,0)
    return cv.add(img,cv.resize(hot,(1920,1080)))

def cut(k,t,n,words):
    if k=='Credit':
        mark=cv.imread(str(out.parent/'assets/astr0n1c-credit.png'))
        stamp=cv.resize(mark,(1024,1024))
        logo=sign('Neon',862)
        base=np.zeros((1080,1920,3),np.uint8)
        base[28:1052,876:1900]=stamp
        over(base,logo,20,204)
        text=Image.new('RGBA',(870,175));p=ImageDraw.Draw(text)
        for y,label,font,color in [(32,'A MOD BY','FRADMCN','#ffbb52'),(108,'astr0n1c','ROCKB','#ffe4bd')]:
            p.text((435,y),label,font=ImageFont.truetype('C:/Windows/Fonts/'+font+'.TTF',40 if y==32 else 72),anchor='mm',fill=color)
        over(base,np.asarray(text)[:,:,[2,1,0,3]],12,702)
        for i in range(n):
            yield cv.convertScaleAbs(base,alpha=min(1,(n-1-i)/13),beta=102*max(0,1-i/5)**2)
        return
    if k in ('Threshold','Ranger-Stage','Summon'):
        for i,frame in enumerate(shot(k,t,n)):
            canvas=bloom(frame)
            if k=='Threshold':canvas=cv.convertScaleAbs(canvas,alpha=min(1,i/7))
            if k=='Ranger-Stage' and i>=n-4:canvas=cv.add(canvas,(22*(i+5-n),26*(i+5-n),9*(i+5-n),0))
            yield canvas
        return
    # Desert print on the left, continuous full-eye composition on the right.
    poster=landscape().copy()
    plate=lettering(*words)
    for i,frame in enumerate(shot(k,t,n)):
        canvas=np.empty((1080,1920,3),np.uint8)
        canvas[:,:910]=poster
        over(canvas,plate,0,round(24*max(0,1-i/6)**3))
        patch=detail(k,frame)
        if patch is not None:
            canvas[557:1011,45:856]=(56,159,230)
            canvas[563:1005,51:850]=cv.resize(patch,(799,442),interpolation=cv.INTER_CUBIC)
        canvas[:,901:910]=(56,159,230)
        cv.resize(frame,(1010,1080),dst=canvas[:,910:],interpolation=cv.INTER_AREA)
        yield canvas

timeline=[
 ('Dust','Threshold',.25,2.42),
 ('The Ranger','Threshold',3.46,1.75),
 ('Jeep','Ranger-Stage',0,2),
 ('Grip steering','SteadyRimJeep',1,2.75,'Jeep','GRAB THE|WHEEL',''),
 ('Stick steering','SteadyRimJeep',6.45,2.46,'Jeep','LET GO','Steer with the stick.'),
 ('Tuning in','Radio',5,1.83,'Mojave radio','TUNE IN',''),
 ('Roadster','SteadyRoadster',4,1.92,'Roadster','FLOOR IT',''),
 ('The fort','Ranger-Stage',2,2),
 ('Water','Build',3.25,2.12,'Settlement','WATER|FIRST',''),
 ('Fine placement','SteadyAdjust',2.3,3,'Settlement','SLIDE IT|OVER',''),
 ('Guard post','Watchpost',11,2.3,'Settlement','THEN|WALLS',''),
 ('Radio orders','SteadyOrders',4.25,5.85,'Alpha squad','HOLD|POSITION',''),
 ('Eyebot','Wrist',12.25,2.1,'Eyebot','SCOUT|AHEAD',''),
 ('Snapshot','SteadyPhoto',1.2,3.2,'Eyebot','SAY|CHEESE',''),
 ('Playback','SteadyReplay',1.6,4.4,'Clip library','ROLL IT|BACK',''),
 ('Finger tracking','SteadyHands',2,1.95,'Finger tracking','LIGHT|TOUCH',''),
 ('Equipment','Wheels',3,2.42,'Gear','PACK|LIGHT',''),
 ('After dark','BeamMidnight',2,1.84,'Wrist light','NIGHT|SHIFT',''),
 ('Color','BeamNeon',4,2.12,'Wrist light','PICK A|COLOR',''),
 ('The table','Ranger-Stage',4,2),
 ('Sunny breaks','SteadyTurnOpen',3.5,3.75,'Nine-ball','SUNNY|BREAKS',''),
 ('Your shot','SteadyTurnStroke',4.6,4.65,'Pool VATS','YOUR|SHOT',''),
 ('Sunny replies','SteadyTurnReply',3.3,3.85,'Goodsprings','HER TURN',''),
 ('Winnings','SplitScore',.15,3.32,'Nine-ball','HOUSE|PAYS','Regular cue + 150 caps'),
 ('Nightstalker','RideNightstalker',3.35,2.4,'Nightstalker','OFF ROAD',''),
 ('Giant radscorpion','RideScorpion',3.67,2.33,'Radscorpion','NO GAS',''),
 ('Deathclaw','RideDeathclaw',4,2.92,'Deathclaw','HOLD ON',''),
 ('Vertibird','Ranger-Stage',6,2),
 ('Flight','SteadyGlass',1,2.68,'Vertibird','LIFT OFF',''),
 ('The dash','SteadyGlass',9.12,2.45,'Cockpit','NOSE CAM',''),
 ('Bank','SteadyGlass',16.6,3.04,'Vertibird','BANK LEFT',''),
 ('Last call','Summon',0,4.5),
 ('Filthy Casuals / astr0n1c','Credit',0,3.5)]
if __name__=='__main__':export(timeline,'Ranger',cut,score)
