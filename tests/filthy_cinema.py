"""Filthy Casuals on the private TTR profile. Only the live final eye enters the cut.

All contacts and camera moves go through the simulator or native commands.
External views have independent camera paths. A take can contain both views,
but the edit must never cross the camera handoff without its own view label.
"""
from __future__ import annotations
import time,math
from waste_driver import Wheel,external
from waste_film import shot,look,pan,nod,BIN
from waste_playtest import REGIONS,GATES
from waste_cases import aim,activate

def highway(q,car):
    from waste_road import Lane,Surface,Patrol
    r=REGIONS[0]
    surface=Surface(r)
    mask=int(q.global_('R1Layout'))-1
    print('Photograph plan',mask,flush=True)
    q.go('set GameHour to 9.83')
    q.go('fw FCWR1Sky')
    q.xr('hand r grip pose .22 .66 -.19 0 18 6','hand l grip pose -.24 .67 -.18 0 22 -9')
    look(q,-5,-27,-.018,1.165,.009,-.3)
    time.sleep(2)
    wheel=Wheel(q,car)
    patrol=Patrol(wheel,Lane(surface,mask))
    def roll_for(seconds,limit):
        start=time.monotonic()
        while time.monotonic()-start<seconds:patrol.update(limit)
    def acquire():
        pan(q,2,-22,1320,-.014,1.13,-.026,1)
        wheel.grip()
        pan(q,4,-12,1210,-.038,1.17,-.032)
        roll_for(1.55,16)
        pan(q,-19,-8,795,.048,1.16,-.012,-1.4)
        roll_for(1.24,17)
        pan(q,3,-13,890,-.011,1.153,.014,.8)
        roll_for(1.53,17)
        with external(q,'2.92 1.18 -4.7 148 -5 0'):
            q.xr('spectator to 3.5 1.84 -2.43 125 -13 -2 4120')
            roll_for(4.44,17)
            q.xr('spectator pose -2.13 1.86 -1.44 -126 -21 0')
            q.xr('spectator to -2.53 1.52 -.43 -103 -11 0 4450')
            roll_for(4.8,17)
        pan(q,-2,-16,630,.004,1.163,.012)
        roll_for(1.43,16)
        wheel.stop()
    try:
        shot(q,'fc-wheel',19,acquire,sound=True)
        # Keep steering between takes. Wait at a straight until the composer
        # catches up. Start the next frame sequence before the first corner.
        print('After first straight',wheel.road(),flush=True)
        if wheel.road()['y']>66500:patrol.go(66500,16,20)
        wheel.stop()
        s=1 if mask&1 else -1
        def bends():
            pan(q,7*s,-15,2520,.05*s,1.142,.017,-s)
            roll_for(3,17.6)
            pan(q,16*s,-11,880,-.061*s,1.174,-.03,-1.1*s)
            roll_for(1.39,18)
            pan(q,5*s,-18,1450,-.034*s,1.132,-.019,.7*s)
            roll_for(1.81,18)
            pan(q,-6*s,-11,920,.012*s,1.177,-.017,.7*s)
            roll_for(1.42,18)
            pan(q,12*s,-14,1110,-.033*s,1.16,.018,-.8*s)
            roll_for(1.53,18)
            pan(q,2*s,-16,1180,.01,1.142,.018)
            roll_for(1.74,18)
            # Changing the observer must never release either grip. Use the
            # same update loop through the camera move so steering stays live.
            flag=q.session/'external-eye.flag'
            if flag.exists():raise RuntimeError('Active external view')
            try:
                q.xr('spectator pose 3.3 2.35 6.72 23 -14 1')
                flag.touch()
                roll_for(.38,17)
                q.xr('spectator to 5.5 8.8 13.3 21 -25 0 5720')
                roll_for(6.02,17)
                q.xr('spectator pose -7.8 26 14.8 -22 -46 0')
                roll_for(.25,17)
                q.xr('spectator to -6.5 48 8.4 -31 -65 1 5700')
                roll_for(5.8,17)
            finally:
                flag.unlink(missing_ok=True)
                q.xr('spectator off')
            pan(q,-4*s,-11,1080,-.012,1.17,.01,-1)
            roll_for(1.74,16)
            pan(q,15*s,-9,1140,.005,1.18,.008)
            roll_for(2.75,16)
            wheel.stop()
        shot(q,'fc-turns',28,bends,sound=True)
        print('Pullout',wheel.road(),flush=True)
        q.assert_(wheel.report().get('grabbed')==[1,1],'Wheel contact')
        q.assert_(max(abs(a[4]) for a in patrol.samples)<260,'Pavement')
        q.assert_(max(abs(a[6]) for a in patrol.samples)>9,'Steering')
    finally:
        wheel.stop(True)
        patrol.report()

def suite(q):
    from field_parity import enter_quick,raise_wrist,tap_pipboy
    q.go('player.SetWeaponOut 0')
    q.head()
    q.go('player.SetGhost 1')
    q.go('player.MoveTo 0010A47F 0 -245 0')
    time.sleep(4)
    q.go('player.SetAngle Z 0')
    q.go('set GameHour to 10.2')
    q.xr('input clear','head pose 0 1.16 0 0 -10 0','hand l grip pose -.29 .73 -.25 6 19 -16','hand r grip pose .31 .72 -.23 -5 17 16')
    time.sleep(2.2)
    def curl():
        q.xr('head to .015 1.13 -.046 0 -19 0 990','hand r to grip .145 .948 -.356 -28 46 57 970',
             'hand l to grip -.182 .893 -.343 22 37 -46 1040')
        time.sleep(1.08)
        for side in ('r','l'):
            q.xr('touch '+side+' index on','touch '+side+' primary on')
            for value in (.14,.26,.42,.63,.81,.96):
                q.xr(f'grip {side} {value}')
                time.sleep(.068)
            time.sleep(.45)
        q.xr('hand r to grip .18 .9 -.34 -8 34 -6 1090','hand l to grip -.18 .942 -.374 11 35 -4 1200',
             'grip l 0','touch l primary off','touch l index off','head to -.01 1.15 -.021 -5 -15 1.1 1150')
        time.sleep(.59)
        q.xr('grip r 0','touch r primary off','touch r index off')
        time.sleep(.86)
        q.xr('hand r to grip .35 .66 -.13 0 12 2 760','hand l to grip -.35 .66 -.13 0 18 -6 850',
              'head to .008 1.14 .012 0 -9 0 910')
    shot(q,'fc-hands',6,curl)
    time.sleep(.62)
    q.head(-11)
    time.sleep(.7)
    def launchers():
        for hand,hold,tap in ((1,'l','r'),(0,'r','l')):
            for button,delay in [(hold+' on',.19),(tap+' on',.09),(tap+' off',.105),(tap+' on',.16)]:
                q.xr('thumbrest '+button)
                time.sleep(delay)
            q.xr('thumbrest l off','thumbrest r off')
            time.sleep(.42)
            a=q.core()
            q.assert_(a['openHand']==hand and len(a['previews'])>3,('Wheel',a['openHand']))
            print('Wheel',hand,a['wheelPages'],flush=True)
            pan(q,5.6,-13,1060,-.045,1.124,-.044,.8)
            time.sleep(1.12)
            q.xr('btn a press 185')
            pan(q,-6.5,-11,1430,.042,1.169,-.036,-.8)
            time.sleep(1.61)
            q.xr('btn b press 176')
            pan(q,.5,-9,800)
            time.sleep(.84)
    shot(q,'fc-gear',11,launchers,sound=True)
    q.head(-11)
    q.assert_(q.core()['openHand']==-1,'Stow')
    q.xr('hand l grip pose -.23 .75 -.27 0 24 -8','hand r grip pose .2 .78 -.3 0 18 9')
    def lift():
        raise_wrist(q.xr)
        press=enter_quick(q.xr,q.state,q.pid,True)
        print('Raised wrist',press,flush=True)
        q.xr('hand l to grip .145 1.035 -.455 -137.95 19.6 -167.1 1110',
             'hand r to grip .32 .72 -.24 5 36 9 950','head to 0 1.11 0 6 -31 0 1030')
        time.sleep(1.29)
        pan(q,5,-27,1620,-.009,1.126,.055,.5)
        time.sleep(1.82)
        p=q.state('wrist-settings-state.json')
        q.assert_(p.get('title')=='FILTHY / QUICK' and p.get('onArm'),'Wrist menu')
        q.xr('head to 0 1.11 0 7 -25 0 1200','hand l to grip -.07 .97 -.45 -12 47 152 1300',
             'hand r to grip -.045 .96 -.28 0 -15 0 1210')
        time.sleep(1.5)
        tap_pipboy(q.xr)
        q.assert_(q.core()['menu'],'Paused Pip-Boy')
    shot(q,'fc-wrist',13,lift)
    tap_pipboy(q.xr)
    q.head(-7)
    q.until('GetActiveMenuMode',0)
    bright(q)

def bright(q):
    q.go('set GameHour to 16.7')
    q.go('player.MoveTo 0010A47F 0 -45 0')
    time.sleep(2.2)
    q.go('player.SetAngle Z 0')
    q.xr('input clear','head pose 0 1.11 0 0 -21 0','hand l grip pose -.28 .75 -.25 0 12 0','hand r grip pose .13 .81 -.39 -78.74 13.11 130.72')
    item=q.core()['book']['form']
    q.assert_(item,'Missing book')
    ref=f'{item:08X}'
    if not q.get('player.GetItemCount '+ref):q.go('player.AddItem '+ref+' 1 1')
    q.go('player.EquipItem '+ref)
    q.go('player.SetWeaponOut 1')
    time.sleep(3)
    q.assert_(q.core()['book']['active'],'Book closed')
    def leaf():
        q.xr('hand l to grip -.17 .82 -.42 78.74 13.11 -130.72 1520','head to .015 1.11 -.02 -3 -22 0 1620')
        time.sleep(1.9)
        q.xr('hand l to grip -.16 .82 -.41 78.74 13.11 -130.72 970')
        time.sleep(1.19)
        for n in range(3):
            q.xr('trigger r .94')
            time.sleep(.26)
            q.xr('trigger r 0')
            pan(q,5-2.5*n,-26,1100,.03-.021*n,1.116,.042)
            time.sleep(1.21)
            print('Reading',str(q.core()['book'])[:116],flush=True)
    shot(q,'fc-pages',10,leaf,sound=True)
    q.xr('btn b press 180')
    time.sleep(1.5)
    q.assert_(not q.core()['book']['active'],'Stow the book')
    torch(q)

def torch(q,street=False):
    q.head()
    q.go('player.SetWeaponOut 0')
    q.go('set GameHour to 23.8')
    if street:q.go('player.MoveTo 0010636F -87 -670 66')
    else:q.go('cow WastelandNV -14 -20')
    time.sleep(6.5)
    q.go('player.SetAngle Z 0')
    yaw=0
    q.xr(f'head pose 0 1.16 0 {yaw} -21 0','hand l grip pose -.19 1.02 -.4 0 -17 -7')
    time.sleep(2)
    def lamp():
        time.sleep(.46)
        q.go('TogglePipBoyLight 1')
        for a,p,ms in ((-29,47,1180),(-45,49,1470),(-16,42,1540),(5,46,1250)):
            rad=math.radians(yaw)
            x=-.2*math.cos(rad)-.43*math.sin(rad)
            z=.2*math.sin(rad)-.43*math.cos(rad)
            q.xr(f'head to 0 1.16 -.01 {yaw+a*.73} {-7+(p-46)/2} {a*.08} {ms+50}',
                 f'hand l to grip {x:.4f} 1.08 {z:.4f} {yaw+a} {p} -7 {ms}')
            time.sleep(ms*.001+.16)
        print('Wrist light',str(q.core()['wristLight'])[:278],flush=True)
    shot(q,'fc-search' if street else 'fc-light',8,lamp,sound=street)
    q.go('TogglePipBoyLight 0')

def portrait(q,r,hour):
    from waste_rooms import dismiss
    from wastes.crosscountry.stories import JOBS
    j=JOBS[r.number-1]
    q.head()
    q.go('set GameHour to '+str(hour))
    q.move(r.world+5,-16,-108,12,5,3.6)
    q.go('fw '+r.key+'Sky')
    time.sleep(1.55)
    dismiss(q,'actor'+str(r.number))
    person=q.id(r.world+5)
    q.head(-3)
    time.sleep(.53)
    focus=aim(q,person,True,prepare=True)
    theta=q.aim_yaw
    print('Ready',j.lead,theta,focus,q.get('GetCrosshairRef'),flush=True)
    def meet():
        if focus and q.get('GetCrosshairRef')==person:q.xr('btn a press 166')
        else:activate(q,r.world+5)
        time.sleep(.38)
        q.xr('hand r to grip .32 .63 -.17 3 28 0 870')
        pan(q,theta+1.8,-4,790,-.019,1.147,-.024,1)
        time.sleep(.93)
        if q.get('GetActiveMenuMode')==0:
            print('Reactivating actor after approach',person,flush=True)
            activate(q,r.world+5)
        q.equal('GetMenuTargetRef 1009',person)
        pan(q,theta-3.7,-1.5,2410,.012,1.175,-.066,-.7)
        time.sleep(2.65)
        pan(q,theta-1,-4,1040,.02,1.16,-.03,.5)
        time.sleep(1)
        q.xr('btn a press 178')
        time.sleep(1.44)
        if q.get('GetActiveMenuMode')==1009:
            p=q.core()
            swing=p.get('dialogueSideDegrees',0)
            print('Voice',j.lead,swing,q.global_(f'R{r.number}State'),flush=True)
            pan(q,theta+(36 if swing<0 else -32),-11,980,.026,1.144,-.038,-.8)
            time.sleep(2.19)
            pan(q,theta-1,-4,980,.022,1.17,-.047,.8)
    shot(q,'fc-local-'+str(r.number),13,meet,sound=True)
    if q.get('GetActiveMenuMode')==1009:
        q.go('CloseAllMenus')
        time.sleep(.94)
    q.head()

def portraits(q):
    from waste_cases import dispatch
    dispatch(q)
    for n,hour in ((1,16.86),(2,14.6),(7,18.12)):portrait(q,REGIONS[n-1],hour)

def highlights(q):
    from waste_rooms import dismiss
    for r,yaw,height,distance in zip(REGIONS,[34,24,7,-11,37,-14,12,-26],
                                   [22,28,26,29,38,29,37,31],[28,38,42,33,29,41,32,38]):
        d=r.number
        q.head()
        q.go('set GameHour to '+str([16.9,15.4,17.3,9.3,15.7,14.35,16.2,17.6][d-1]))
        q.move(r.world+8,0,136,11,None,3.7)
        q.go('fw '+r.key+'Sky')
        time.sleep(2.2)
        dismiss(q,str(d)+'air')
        turn=(q.get('player.GetAngle Z')+180)%360-180
        print('Place',d,r.name,r.town,turn,flush=True)
        def pose(bearing,up,back):
            yaw=turn-bearing
            a=math.radians(yaw)
            return f'{math.sin(a)*back:.4f} {up} {math.cos(a)*back:.4f} {yaw:.4f} {-math.degrees(math.atan2(up-2.8,back)):.3f} 0'
        with external(q,pose(yaw,height,distance)):
            end=pose(yaw+21,height*.53,distance*.64)
            shot(q,'fc-area-'+str(d),5,lambda:q.xr('spectator to '+end+' 4780'))
