"""One continuous take from the saloon approach through Easy Pete's conversation."""
import time
import math
import sys
from pete_capture import record

def advance(xr,rows):
    for _ in range(rows):
        xr('stick l 0 -.92')
        time.sleep(.12)
        xr('stick l 0 0')
        time.sleep(.22)

def read_panel(session,pid,state):
    report=session/'addon-state.json'
    report.unlink(missing_ok=True)
    with (session/'game-command.txt').open('x') as cmd:
        cmd.write('sc_state')
    for _ in range(65):
        snap=state(report.name)
        if snap.get('pid')==pid and snap.get('dialoguePlacements') and snap.get('dialogueSideDegrees'):
            return snap['dialogueSideDegrees'],snap['dialogueTargetDistance']
        time.sleep(.02)
    raise RuntimeError('Expected a placed World Panels dialogue')

def scene(root,session,pid,ttr,xr,state,expr):
    events=[]
    def mark(tag,**values):
        events.append(dict(tag=tag,clock=time.perf_counter(),**values))
        print(tag,values,flush=True)
    def look(yaw,pitch,ms,x=0,y=1.13,z=0,roll=0):
        xr(f'head to {x} {y} {z} {yaw} {pitch} {roll} {ms}')
    def press():
        xr('btn a press 148')
    def position(ref):
        return [expr(ref+'.GetPos '+axis) for axis in 'XYZ']
    def motion():
        mark('approach',player=start,actor=actor)
        time.sleep(.48)
        look(-177,-9,990)
        time.sleep(1)
        walking=[]
        try:
            xr('stick l 0 .38')
            for i in range(30):
                x=expr('player.GetPos X')
                walking.append(x)
                if i==2:look(-178,-19,1700,.015,1.125,0,-1)
                if i%2==0:
                    phase=1 if i%4==0 else -1
                    xr(f'hand r to grip -.24 .62 {.18+phase*.06} -177 -19 0 425',
                       f'hand l to grip .24 .61 {.19-phase*.06} -177 -24 0 425')
                if x-actor[0]<99:break
        finally:xr('stick l 0 0')
        time.sleep(.25)
        end=position('player')
        mark('stop',player=end,x=walking)
        dx,dy=actor[0]-end[0],actor[1]-end[1]
        distance=math.hypot(dx,dy)
        yaw=92.82-math.degrees(math.atan2(dx,dy))
        yaw=(yaw+180)%360-180
        if yaw>0:yaw-=360
        angle=math.degrees(math.atan2(-35,distance))
        look(yaw+6,angle,500)
        xr('hand r to grip -.18 .866 .344 -171 3 0 580')
        time.sleep(.89)
        if expr('GetCrosshairRef')!='00104C80':
            xr('hand r to grip -.18 .795 .32 -171 3 0 310')
            for swing,trim in ((6,2),(3,0),(0,-7),(0,6),(0,-14)):
                look(yaw+swing,angle+trim,360)
                time.sleep(.42)
                if expr('GetCrosshairRef')=='00104C80':break
            else:
                mark('miss',yaw=yaw,pitch=angle,target=expr('GetCrosshairRef'))
                time.sleep(.5)
                return events
        mark('talk',yaw=yaw,pitch=angle)
        press()
        time.sleep(.33)
        target=expr('GetMenuTargetRef 1009')
        mark('partner',form=target)
        if target!='00104C80':return events
        turn,dist=read_panel(session,pid,state)
        mark('panel',degrees=turn,distance=dist)
        side=1 if turn<0 else -1
        def glance(offset,*args):
            look(yaw+side*offset,*args)
        xr('hand r to grip -.24 .61 .18 -177 -21 0 610')
        # A full right-eye view needs a little extra yaw for a left panel.
        wide=38 if side==1 else 29
        glance(wide,-13,840,.014,1.12,.02)
        time.sleep(2.18)
        glance(wide+1,-15,640)
        time.sleep(2.16)
        revised='--saloon' in sys.argv
        for key,hold in [('back',2.26),('forty',3.7),('strip',7.14 if revised else 6.34),('chair',3.17 if revised else 2.95)]:
            mark(key)
            press()
            if key=='back':
                glance(wide,-14,640,0,1.12,.026)
                time.sleep(hold)
            elif key=='forty':
                glance(wide,-14,490,0,1.09,.035)
                time.sleep(.94)
                glance(4,-9,925,.029,.878,.28,-1)
                time.sleep(hold-.94)
            elif key=='strip':
                glance(wide,-14,860,.017,1.085,.038,-1)
                time.sleep(3.61)
                glance(2,-2,1150,.051,.824,.334,2)
                time.sleep(hold-3.61)
            else:
                glance(wide,-14,735,.016,1.08,.035)
                time.sleep(1.47)
                glance(-3,-2,945,-.023,.812,.32,-1)
                time.sleep(hold-1.47)
            glance(wide+1,-15,870)
            time.sleep(1.67)
            mode=expr('GetActiveMenuMode')
            mark('menu',mode=mode)
            if mode!=1009:raise RuntimeError('Closed dialogue too soon')
        advance(xr,2)
        time.sleep(.58)
        mark('prospector')
        press()
        glance(wide+1,-15,1000,-.017,1.14)
        time.sleep(5.35)
        glance(9,-10,1250,.008,1.02,.18,-1)
        time.sleep(4.4)
        glance(wide+1,-15,1150)
        time.sleep(2.3)
        mark('end',mode=expr('GetActiveMenuMode'),sit=expr('EasyPeteRef.GetSitting'))
        return events
    ttr('set GameHour to 9.28')
    ttr('player.MoveTo 0010634A 225 3 0')
    time.sleep(4.5)
    xr('head pose 0 1.13 0 -148 -5 0','hand r grip pose -.24 .62 .18 -177 -19 0',
       'hand l grip pose .24 .61 .19 -177 -24 0')
    ttr('EasyPeteRef.EvaluatePackage')
    for _ in range(30):
        if expr('EasyPeteRef.GetSitting')==3:break
        time.sleep(.65)
    else:raise RuntimeError('Pete is not seated')
    actor=position('EasyPeteRef')
    start=position('player')
    if expr('EasyPeteRef.GetCurrentPackage')!='0010655E':raise RuntimeError('Wrong chair package')
    time.sleep(1)
    record(root,session,pid,xr,motion,60)
    if events[-1]['tag']!='end' or events[-1]['sit']!=3 or events[-1]['mode']!=1009:
        raise RuntimeError('Conversation incomplete')
