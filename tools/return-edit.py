"""Assemble the background renders with native effects, 1440 x 810, 24 fps."""
from pathlib import Path
import runpy,wave,subprocess as sp,sys
import numpy as np,cv2 as cv
r=runpy.run_path('tools/ranger-cut.py')
d=Path('work/return-to-goodsprings')
# Half-open frame ranges. Only the desert walk uses the earlier Blender render.
cuts=[
 ('sign',0,62),('gate',72,137),('notice',0,72),
 ('horizon',3,71),('boots',151,214),('eyes',73,131),('cave',132,211),
 ('book',220,287),('arrival',288,336),('bunk',720,767),('desk',336,408),
 ('flight',408,480),('pilot',780,824),('chase',527,552),('breach',552,622),
 ('return',624,720),('ranger',840,900),('title',72,144)]
start={};n=0
for tag,a,b in cuts:
    start[tag]=n/24;n+=b-a
print(start,n,n/24,flush=True)
mix=np.zeros((n*2000,2))
def cue(tag,dt,name,gain,pan=0,limit=30,skip=0,fade=.09,loop=False,soft=0):
    i=round((start[tag]+dt)*48000)
    a=r['effect'](name)[round(skip*48000):]
    size=min(len(mix)-i,round(limit*48000))
    if loop:a=np.tile(a,(1+size//len(a),1))
    a=a[:size].copy()
    if soft:
        sigma=.1325*48000/soft
        a=cv.GaussianBlur(a,(1,0),sigmaX=sigma,sigmaY=sigma)
    edge=min(round(48000*fade),len(a)//2)
    a[-edge:]*=np.linspace(1,0,edge)[:,None]
    a[:min(1800,edge)]*=np.linspace(0,1,min(1800,edge))[:,None]
    mix[i:i+len(a)]+=a*gain*[1-pan,1+pan]
def footsteps(tag,offset,num,level):
    for j in range(num):
        side='left' if j%2==0 else 'right'
        key=side+chr(92)+'fst_dirt_walk_0'+str(1+j%4 if j%2==0 else 5+j%4)+'.wav'
        cue(tag,offset+.627*j,key,level,.12*(-1)**j)
for j in range(10):
    cue('sign',j*4.5,'amb_windgust_mellow_0%d.ogg'%(1+j%4),.14 if j not in [5,6] else .04,limit=6,fade=1.1)
cue('sign',.08,'sfx_metalcreakb_os_1.ogg',.28,-.32)
cue('sign',.15,'ambr_crickets_oasis_02_2d_lp.ogg',.074,limit=7,fade=1)
cue('gate',-.33,'fx_nellis_distant_explo_01.wav',.52,.22)
cue('gate',1,'sfx_vultures_01.wav',.23,.28)
cue('notice',-.03,'obj_bookspecial_pageturn_01.wav',.39)
cue('notice',.33,'sfx_distantmetalrumble_0s_01.ogg',.41,limit=3.3,fade=.55)
cue('horizon',0,'ambr_plains_windgust_01.ogg',.29,limit=5.1,fade=.9)
cue('horizon',.21,'sfx_desert_hawk_os_01.ogg',.21,-.43)
footsteps('horizon',.154,5,.18)
footsteps('boots',.012,5,.46)
footsteps('eyes',.532,4,.33)
footsteps('cave',.38,4,.31)
cue('cave',.8,'ambr_cave_crumble_01.ogg',.2,.4,limit=2.76)
cue('book',0,'obj_bookspecial_focus.wav',.38)
cue('book',.44,'obj_bookspecial_pageturn_01.wav',.55)
cue('book',.94,'ui_radio_static_lp.wav',.18,limit=.82,loop=True)
cue('book',1.68,'ui_radio_signalfound2.wav',.42)
cue('arrival',-1.3,'sfx_vertibird_approach.wav',.52,-.1,limit=3.3,skip=11,fade=.18)
cue('arrival',-.13,'obj_vertibird_blades_b_lp.wav',.46,limit=2.17,loop=True)
cue('bunk',0,'obj_vertibird_blades_a_lp.wav',.25,limit=start['flight']-start['bunk'],loop=True,soft=765)
cue('desk',.25,'sfx_metalcreaksmall_os_01.ogg',.18,.29)
cue('bunk',.74,'ui_pipboy_holotape_start.wav',.25,-.27)
cue('flight',-.7,'obj_vertibird_takeoff.wav',.42,limit=3.8,skip=1.6,fade=.22)
cue('flight',0,'obj_vertibird_blades_c_lp.wav',.38,limit=3,loop=True)
cue('pilot',0,'obj_vertibird_blades_a_lp.wav',.4,limit=1.85,loop=True,soft=1000)
cue('pilot',.28,'ui_radio_signallost.wav',.23)
cue('chase',-.09,'obj_vertibird_blades_b_lp.wav',.34,limit=2.85,loop=True,fade=1.2)
cue('breach',0,'fx_nellis_distant_explo_02.wav',.75)
cue('breach',.06,'amb_ceilingcrumble_02.ogg',.72,.18)
cue('breach',.32,'sfx_metalcreak_os_2.ogg',.32,-.21)
cue('breach',.67,'ambr_cave_crumble_03.ogg',.49,-.23)
footsteps('return',.05,7,.29)
cue('return',.09,'sfx_windgust_b01.ogg',.23,.16)
cue('return',2.28,'sfx_desert_hawk_os_03.ogg',.22,-.2)
footsteps('ranger',.54,4,.48)
cue('title',-.04,'sfx_distantmetalrumble_0s_02.ogg',.31)
cue('title',.39,'ui_pipboy_holotape_stop.wav',.34)
mix[:6700]*=np.linspace(0,1,6700)[:,None]
mix[-31000:]*=np.linspace(1,0,31000)[:,None]
with wave.open(str(d/'mix.wav'),'wb') as w:
    w.setparams((2,2,48000,0,'NONE',''))
    w.writeframes((np.tanh(mix*1.65)*30000).astype('<i2').tobytes())
if '--audio' in sys.argv:sys.exit()
cmd='ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s 1440x810 -r 24 -i - -i work/return-to-goodsprings/mix.wav -c:v h264_nvenc -preset p6 -cq 15 -b:v 0 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart work/return-to-goodsprings/movie.mp4'
def frames(tag,a,b):
    if tag in ('horizon','eyes','cave'):
        for frame in r['shot']('Threshold',a/24,b-a):yield cv.resize(frame,(1440,810),interpolation=cv.INTER_AREA)
    else:
        for j in range(a,b):
            name=f'plate{j:03}.jpg' if tag in ('notice','title') else f'{j:04}.jpg'
            yield cv.imread(str(d/name))
with sp.Popen(cmd.split(),stdin=sp.PIPE) as enc:
    idx=0
    for tag,a,b in cuts:
        for f in frames(tag,a,b):
            assert f is not None and f.shape==(810,1440,3),(tag,idx)
            fade=min(1,idx/10,(n-1-idx)/15)
            small=cv.resize(f,(360,202),interpolation=cv.INTER_AREA)
            hot=cv.subtract(small,(192,186,177,0))
            f=cv.addWeighted(f,1.,cv.resize(cv.GaussianBlur(hot,(0,0),4),(1440,810)),.32,0)
            if fade<1:f=cv.convertScaleAbs(f,alpha=fade)
            enc.stdin.write(f.tobytes());idx+=1
    enc.stdin.close()
    assert enc.wait()==0 and idx==n
(d/'movie.mp4').replace('outputs/FC-Return-to-Goodsprings.mp4')
