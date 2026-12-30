"""Assemble only Blender renders. Run from checkout with python -B tools/trek-edit.py."""
import runpy,wave,subprocess as sp
from pathlib import Path
import numpy as np,cv2 as cv
r=runpy.run_path('tools/ranger-cut.py')
d=Path('work/trek-bearing')
cut=[('Threshold',0,72),('bearing',0,48),('Threshold',72,60),('bearing',48,48),('Threshold',132,134),('Ranger-Stage',0,192),('Summon',0,108)]
n=sum(x[2] for x in cut)
mix=np.zeros((n*2000,2))
def cue(t,name,gain,pan=0):
    i=round(t*48000)
    a=r['effect'](name)[:len(mix)-i].copy()
    fade=min(4100,len(a)//3)
    a[-fade:]*=np.linspace(1,0,fade)[:,None]
    mix[i:i+len(a)]+=a*gain*[1-pan,1+pan]
for j in range(6):cue(j*4.8,'amb_windgust_mellow_0%d.ogg'%(1+j%2),.16)
for j,t in enumerate([.21,.81,1.4,2,2.59,5.23,5.83,6.42,7.04,9.66,10.28,10.87,11.51,12.21]):
    cue(t,('right\\fst_dirt_walk_05.wav','left\\fst_dirt_walk_01.wav')[j%2],.27 if j<5 else .41,.14*(-1)**j)
cue(2.91,'ui_pipboy_holotape_start.wav',.54)
cue(3.5,'amb_electricarc_small_a_01.ogg',.24)
cue(7.46,'ui_vats_camera_in.wav',.49)
cue(8.29,'ui_radio_signalfound2.wav',.35)
cue(13.08,'obj_bookspecial_focus.wav',.35)
cue(14.23,'obj_bookspecial_pageturn_01.wav',.65)
cue(14.73,'qstendpowerupturbine.wav',.37)
for j,name in enumerate(['ui_vats_enter.wav','ui_pipboy_holotape_start.wav','ui_vats_camera_in.wav','sfx_vertibird_approach.wav']):
    t=362/24+2*j
    cue(t,'amb_electricarc_small_a_0%d.ogg'%(1+j),.27,.28)
    cue(t+.12,name,.56)
t=554/24
cue(t,'qstendpowerupturbine.wav',.59)
cue(t+.63,'amb_electricarc_small_b_02.ogg',.28)
cue(t+1.38,'ui_vats_camera_in.wav',.46)
cue(t+3.13,'ui_radio_signalfound2.wav',.32)
mix[:6000]*=np.linspace(0,1,6000)[:,None]
mix[-32000:]*=np.linspace(1,0,32000)[:,None]
with wave.open(str(d/'mix.wav'),'wb') as w:
    w.setparams((2,2,48000,0,'NONE',''))
    w.writeframes((np.tanh(mix*1.55)*30600).astype('<i2').tobytes())
cmd='ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s 1920x1080 -r 24 -i - -i work/trek-bearing/mix.wav -c:v h264_nvenc -preset p6 -cq 15 -b:v 0 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart work/trek-bearing/film.mp4'
with sp.Popen(cmd.split(),stdin=sp.PIPE) as enc:
    idx=0
    for k,start,count in cut:
        seq=(cv.imread(str(d/f'{j:03}.jpg')) for j in range(start,start+count)) if k=='bearing' else r['shot'](k,start/24,count)
        for f in seq:
            assert f.shape==(1080,1920,3)
            if k!='bearing':f=r['bloom'](f)
            fade=min(1,idx/12,(n-1-idx)/20)
            flash=sum(max(0,1-abs(idx-hit)/4)**2 for hit in [362,410,458,506,554])
            if fade<1 or flash:f=cv.convertScaleAbs(f,alpha=fade,beta=flash*138)
            enc.stdin.write(f.tobytes())
            idx+=1
    enc.stdin.close()
    assert enc.wait()==0 and idx==n
(d/'film.mp4').replace('outputs/FC-Lost-Bearing.mp4')
