"""Film the actual wheel-to-hand and mouth gestures outside the saloon."""
import time,math
from waste_film import shot,pan,look
from filthy_cinema import torch

def street(q):
    q.head(-7)
    q.go('player.SetWeaponOut 0')
    q.go('player.SetGhost 1')
    q.go('player.AddItem 001264FE 1 1')
    q.go('player.EquipItem 001264FE 1 1')
    q.go('set GameHour to 14.73')
    q.go('player.MoveTo 0010636F -74 -913 58')
    time.sleep(6)
    q.go('player.SetAngle Z 0')
    time.sleep(1.6)
    print('Outside saloon',q.get('player.GetParentWorldspace'),[q.get('player.GetPos '+k) for k in 'XYZ'],flush=True)
    q.equal('player.GetParentWorldspace','000DA726')
    q.snap('outside')

def open_wheel(q,n):
    tap,hold=('r','l') if n else ('l','r')
    for key,delay in [(hold+' on',.16),(tap+' on',.07),(tap+' off',.089),(tap+' on',.125)]:
        q.xr('thumbrest '+key)
        time.sleep(delay)
    q.xr('thumbrest l off','thumbrest r off')
    time.sleep(.46)
    a=q.core()
    q.assert_(a['openHand']==n and len(a['previews'])>=2,('Wheel',n,a['openHand']))
    print('Wheel',n,a['wheelPages'],[hex(i['form'])for i in a['previews']],flush=True)

def touch(q,slot):
    # Enter the near outer slot from the same side. The native palm
    # contact is what draws it. There is no scripted selection here.
    for i in range(3):
        a=q.core()
        if a['openHand']==-1:return
        p=q.state()['handR']['pos']
        t=next(s['tracking']for s in a['previews'] if s['slot']==slot)
        pos=[m+n-v for m,n,v in zip(p,t,a['selectorPalms'][1])]
        q.xr('hand r to grip '+' '.join(f'{k:.5f}' for k in pos)+(' 0 0 0 830' if not i else ' 0 0 0 340'))
        time.sleep(1.23 if not i else .61)
    q.assert_(q.core()['openHand']==-1,'Palm contact')

def trailkit(q):
    street(q)
    def equipment():
        q.xr('hand r grip pose .41 .76 -.19 0 0 0','hand l grip pose -.31 .81 -.32 -9 12 -2')
        look(q,0,-12)
        time.sleep(.55)
        open_wheel(q,1)
        pan(q,6,-9,1230,-.046,1.126,-.067,.93)
        time.sleep(1.32)
        q.xr('btn a press 185')
        pan(q,-5,-11,1040,.051,1.168,-.044,-1.02)
        time.sleep(1.12)
        q.xr('btn x press 181')
        pan(q,1,-8,917,.013,1.156,-.04)
        time.sleep(1.02)
        touch(q,1)
        q.xr('hand r to grip .14 1.042 -.50 7 66 5 885')
        pan(q,-3,-8,780,.025,1.149,-.022,-1)
        time.sleep(1.77)
        q.equal('player.IsWeaponOut',1)
        q.xr('hand r to grip .35 .73 -.18 2 -19 8 1140')
        time.sleep(1.22)
    shot(q,'fc-draw',10,equipment,sound=True)
    q.snap('grip')
    q.go('player.SetWeaponOut 0')
    time.sleep(1.5)
    q.head(-9)
    def aid():
        open_wheel(q,0)
        pan(q,-3,-13,1080,.032,1.13,-.054,.89)
        time.sleep(1.21)
        q.xr('btn a press 180')
        pan(q,4,-11,1040,-.039,1.173,-.032,-1.07)
        time.sleep(1.3)
        q.xr('btn x press 180')
        time.sleep(.45)
        touch(q,1)
        q.xr('hand r to grip .18 .98 -.41 8 42 -12 1010')
        pan(q,-3,-13,950,.021,1.144,-.042,-1)
        time.sleep(2)
        a=q.core()
        print('Palm contact',a['nativeGrabRef'],hex(a['nativeGrabBase']),flush=True)
        q.assert_(a['nativeGrabRef'] and a['nativeGrabHand']==1,'Aid in hand')
        q.xr('hand r to grip .35 .72 -.18 0 16 -15 850')
        time.sleep(.98)
    shot(q,'fc-bag',9,aid,sound=True)
    q.snap('carry')
    q.head(-12)
    open_wheel(q,0)
    touch(q,6)
    q.assert_(q.core()['nativeGrabRef']==0,'Aid returned to inventory')
    torch(q,True)

def lastcall(q):
    q.head(-17)
    q.go('player.SetGhost 1')
    q.go('set GameHour to 17.4')
    q.go('player.SetWeaponOut 0')
    q.go('player.AddItem 001264FE 1 1')
    q.go('player.EquipItem 001264FE 1 1')
    q.go('player.MoveTo 0010A47F 0 -245 0')
    time.sleep(4)
    q.go('player.SetAngle Z 0')
    q.xr('input clear','head pose 0 1.16 0 0 -12 0','hand l grip pose -.29 .73 -.25 6 19 -16','hand r grip pose .31 .72 -.23 -5 17 16')
    time.sleep(2.1)
    q.snap('bar')
    drink(q)

def drink(q):
    q.go('player.AddItem 00032C75 1 1')
    # The fixture chooses the one bottle on the wheel with a known empty.
    def pick(command):
        file=q.session/'game-command.txt'
        with file.open('x') as f:f.write(command)
        time.sleep(.66)
        if file.exists():raise RuntimeError(command)
    q.xr('hand r grip pose .31 .82 -.32 0 0 0')
    pick('sc_aid')
    pick('sc_pick 00032C75')
    q.xr('hand r to grip .21 .837 -.407 0 5 0 1080')
    pan(q,-5,-16,1160,.016,1.146,-.012,-1)
    time.sleep(3.22)
    a=q.core()
    q.assert_(a['heldFood'] and a['mouthArmed'] and a['nativeGrabBase']==0x32c75,'Real whiskey')
    count=q.get('player.GetItemCount 00032C75')
    def salute():
        pan(q,-2,-10,1390,.005,1.155,-.009,.81)
        q.xr('hand r to grip .13 .947 -.386 0 0 0 1050')
        time.sleep(1.36)
        for n in range(3):
            a=q.core()
            if not a['heldFood']:break
            target=[p+m-b for p,m,b in zip(q.state()['handR']['pos'],a['mouthTracking'],a['heldTracking'])]
            target[2]-=.128
            target[1]-=.043
            q.xr('hand r to grip '+' '.join(map(str,target))+' 0 0 0 '+('945' if n==0 else '480'))
            time.sleep(1.78 if n==0 else 1.31)
        q.xr('hand r to grip .202 .855 -.417 0 19 0 1320')
        pan(q,-5,-14,1350,.021,1.129,-.023,-.9)
        time.sleep(1.86)
    shot(q,'fc-drink',7,salute,sound=True)
    a=q.core()
    print('Drink',a['heldFood'],a['emptyBottleRef'],hex(a['nativeGrabBase']),a['aidGripLatch'],flush=True)
    q.assert_(a['emptyBottleRef'] and a['emptyBottleRef']==a['nativeGrabRef'] and a['nativeGrabBase']==0x5b6ce,'Empty in hand')
    q.equal('player.GetItemCount 00032C75',count)
    q.snap('empty')
    pick('sc_track_bottle %08X'%a['emptyBottleRef'])
    q.xr('grip r 1')
    time.sleep(.28)
    def toss():
        q.xr('hand r to grip .26 1.212 -.242 0 32 8 763')
        time.sleep(.9)
        q.xr('hand r to grip .235 .738 -.745 0 16 2 244','grip r squeeze 119')
        pan(q,-6,-32,622,.044,1.128,-.122,-1.4)
        time.sleep(.72)
        q.xr('hand r to grip .31 .697 -.316 1 21 2 720')
        pan(q,-3,-18,927,.037,1.142,-.09,1.15)
        time.sleep(1.73)
    shot(q,'fc-toss',4,toss,sound=True)
    now=q.core()
    q.assert_(now['nativeGrabRef']==0,'Release manual grip')
    print('Glass after throw',a['bottleBreaks'],now['bottleBreaks'],flush=True)
