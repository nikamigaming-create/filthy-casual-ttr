"""Private post-drive shots, recorded in game with isolated stereo audio."""
import time, math, sys

def park(film,xr,state,session):
    def exit_car():
        xr('trigger r 0','trigger l 0','stick l 0 0','head to 0 1.12 0 0 -18 0 750')
        time.sleep(1)
        xr('btn b press 400')
        time.sleep(1.4)
        xr('head to 0 1.12 0 -74 -15 0 1500')
        time.sleep(1.8)
    if not film('FC-Park',5,exit_car):raise RuntimeError('Bad exit cadence')

def drink(film,xr,state,session,core,expr,ttr):
    def cmd(line):
        (session/'game-command.txt').write_text(line)
        time.sleep(.42)
    x,y=[expr('player.GetPos '+axis) for axis in 'XY']
    yaw=math.degrees(math.atan2(-51972-x,-18922-y))
    ttr(f'player.SetAngle Z {yaw}')
    xr('input clear','head pose 0 1.49 0 0 -5 0','hand l grip pose -.25 .71 .04 0 10 -30','hand r grip pose .29 .99 -.45 -90 0 0')
    time.sleep(.8)
    ttr('player.SetWeaponOut 0')
    ttr('player.AddItem 00032C75 1')
    cmd('sc_aid')
    cmd('sc_pick 00032C75')
    time.sleep(.9)
    a=core()
    if not a['heldFood']:raise RuntimeError('No whiskey in hand')
    xr('hand r to grip .24 1.06 -.42 -90 0 0 650')
    time.sleep(.9)
    before=expr('player.GetItemCount 00032C75')
    flag=session/'external-eye.flag'
    def toast():
        # Keep the mouth and eye in the same tracking space while consuming.
        time.sleep(.45)
        for i in range(3):
            a=core()
            if not a['heldFood']:break
            pos=state()['handR']['pos']
            target=[p+m-b for p,m,b in zip(pos,a['mouthTracking'],a['heldTracking'])]
            print('Mouth',pos,target,a['mouthTracking'],a['heldTracking'],flush=True)
            target[2]-=.09 if i==0 else .01
            xr('hand r to grip '+' '.join(map(str,target))+' -90 0 0 '+('1350' if i==0 else '500'))
            time.sleep(1.55 if not i else .7)
        time.sleep(.55)
        xr('hand r to grip .17 .85 -.42 0 55 0 1120')
        time.sleep(1.45)
    try:
        drink_ok=film('FC-Whiskey',2 if '--toast' in sys.argv else 5,toast)
    finally:
        flag.unlink(missing_ok=True)
        xr('spectator off')
    a=core()
    print('Whiskey',a['nativeGrabBase'],a['emptyBottleRef'],a['nativeGrabRef'],flush=True)
    if (not a['emptyBottleRef'] or a['nativeGrabRef']!=a['emptyBottleRef'] or a['nativeGrabBase']!=0x5B6CE
        or expr('player.GetItemCount 00032C75')!=before):raise RuntimeError('Drink handoff failed')
    cmd('sc_track_bottle %08X'%a['emptyBottleRef'])
    xr('grip r 1','head to 0 1.24 0 0 -32 0 700')
    time.sleep(.8)
    def smash():
        xr('head to 0 1.32 0 0 -15 0 1000','hand r to grip .38 1.44 .05 0 30 3 720')
        time.sleep(.85)
        xr('hand r to grip .18 .12 -.75 0 30 3 235','grip r squeeze 110')
        time.sleep(.8)
        xr('hand r to grip .34 .55 -.28 0 50 8 900')
        time.sleep(1.5)
    if not film('FC-Smash',4,smash):raise RuntimeError('Bad smash take')
    result=core()
    print('Whiskey glass',a['bottleBreaks'],result['bottleBreaks'],result['nativeGrabRef'])
    if not drink_ok:raise RuntimeError('Bad drink take')
    if result['bottleBreaks']!=a['bottleBreaks']+1:raise RuntimeError('Unconfirmed glass impact')

def drive_party(film,xr,state,session,road,model,ids):
    team=state('companion-seating.json').get('riders',[])
    print('Riders',team,road(),flush=True)
    if sorted(r['ref'] for r in team)!=ids:raise RuntimeError('Missing riders')
    rim=state('vehicle-state.json')
    hub,edge,top=[rim[k] for k in ('center','right','up')]
    def wheel(turn):
        for side,sign in zip('lr',(-1,1)):
            xyz=[a+sign*(math.sqrt(1-turn*turn)*(b-a)+turn*(d-a)) for a,b,d in zip(hub,edge,top)]
            xyz[1]-=.2
            xr('hand '+side+' to grip '+' '.join(map(str,xyz))+' 0 0 0 810')
    if len(ids)>1:wheel(0)
    time.sleep(1)
    xr('grip l 1','grip r 1')
    time.sleep(.75)
    print('Hands',state('vehicle-state.json'),flush=True)
    def look(ref,ms):
        x,y,z=next(r['face'] for r in team if r['ref']==ref)
        hx,hy,hz=(-.28,1.25,-.08) if ref==ids[0] else (.07,1.36,-.43)
        yaw=math.degrees(math.atan2(hx-x,hz-z))
        pitch=math.degrees(math.atan2(y-hy-.57,math.hypot(hx-x,hz-z)))
        xr(f'head to {hx} {hy} {hz} {yaw} {pitch} 0 {ms}')
    flag=session/'external-eye.flag'
    if '--crew-track' in sys.argv:
        def follow():
            xr('trigger r .39')
            start=time.monotonic()
            bike=len(ids)==1
            for frame in range(300):
                t=time.monotonic()-start
                if t>11:break
                f=(1-math.cos(math.pi*t/11))*.5
                a=math.radians(142-102*f)
                radius=(2.55 if bike else 4.32)+.44*math.cos(t*.54)
                height=(1.28 if bike else 1.68)+.25*math.sin(t*.5)
                xr(f'spectator pose {radius*math.sin(a)} {height} {radius*math.cos(a)} {math.degrees(a)} {-9 if bike else -11} 0')
                time.sleep(max(0,start+(frame+1)/24-time.monotonic()))
            xr('trigger r 0','trigger l 1')
            time.sleep(1.5)
            if sorted(r['ref'] for r in state('companion-seating.json')['riders'])!=ids:
                raise RuntimeError('Lost passengers in tracking take')
        try:
            xr('spectator pose 1.84 1.28 -2.35 142 -9 0' if len(ids)==1 else 'spectator pose 2.93 1.68 -3.75 142 -11 0')
            flag.touch()
            time.sleep(.5)
            if not film('FC-BuckleTrack'+model,13,follow):raise RuntimeError('Crew tracking capture')
        finally:
            flag.unlink(missing_ok=True)
            xr('spectator off','grip l 0','grip r 0','trigger l 0','trigger r 0')
        return
    def route():
        look(ids[0],1410)
        time.sleep(2.3)
        look(ids[1],1230)
        time.sleep(2.15)
        xr('head to 0 1.12 0 0 -16 0 1740')
        time.sleep(1.85)
        print('Leaving',road(),flush=True)
        xr('trigger r .56' if '--jean' in sys.argv else 'trigger r .49')
        start=time.monotonic()
        swung=False;back=False;braked=False
        while time.monotonic()-start<8.5:
            elapsed=time.monotonic()-start
            r=road()
            if elapsed>1.65 and not swung:
                xr('spectator pose 3.9 1.65 -2.4 122 -15 0')
                flag.touch()
                swung=True
            if elapsed>4.45 and not back:
                flag.unlink(missing_ok=True)
                xr('spectator off','head to 0 1.19 0 0 -8 0 850')
                back=True
            if not braked and (elapsed>6.4 or ('--jean' in sys.argv and r['y']>-20230)):
                xr('trigger r 0','trigger l 1')
                print('Brake',r,flush=True)
                braked=True
            time.sleep(.08)
        xr('trigger l 0')
        print('Arrival',road(),state('vehicle-state.json'),state('companion-seating.json'),flush=True)
    try:
        if not film('FC-Buckle'+model,16,route):raise RuntimeError('Cabin capture')
    finally:
        flag.unlink(missing_ok=True)
        xr('spectator off','grip l 0','grip r 0','trigger l 0','trigger r 0')

    if '--seat-audit' in sys.argv:
        def floor_views():
            xr('head pose 0 1.19 -.06 0 -64 0')
            time.sleep(2)
            current=state('companion-seating.json')['riders']
            for ref in ids:
                x,y,z=next(r['face'] for r in current if r['ref']==ref)
                xr(f'head pose {x} {y+.04} {z-.17} 0 -64 0')
                time.sleep(2)
            xr('head pose 0 1.13 0 0 -12 0')
        if not film('FC-SeatAudit'+model,6,floor_views):raise RuntimeError('Cabin audit timing')

def fly_party(film,xr,state,session,sockets):
    flag=session/'external-eye.flag'
    xr('grip l 1','grip r 1')
    time.sleep(1)
    team=state('companion-seating.json')['riders']
    print('Air cast',team,flush=True)
    if sorted(r['ref'] for r in team)!=[0x104E85,0x10D8DF]:raise RuntimeError('Air crew')
    def audit():
        def look_down():
            xr('head pose 0 1.19 -.02 0 -65 0')
            time.sleep(2)
            x,y,z=next(r['face'] for r in team if not r['doggo'])
            xr(f'head pose {x} {y+.06} {z-.14} 0 -68 0')
            time.sleep(2)
            xr(f'head pose {x+.42} {y-.27} {z-.24} 106 -28 0')
            time.sleep(2)
            xr('head pose 0 1.16 -.1 0 -8 0')
            time.sleep(1)
        if not film('FC-SeatAudit'+('Plane' if '--prop' in sys.argv else 'Bird'),7,look_down):raise RuntimeError('Seat audit cadence')
        from seat_fit import inspect,verify_flight
        kind='plane' if '--prop' in sys.argv else 'bird'
        inspect(session/'seat-fit.csv',kind)
        verify_flight(session/'seat-fit.csv',kind)
    if '--seat-audit' in sys.argv and '--prop' not in sys.argv:audit()
    def flight():
        start=state('flight-state.json')
        print('Start air',start,flush=True)
        if '--prop' in sys.argv and not start.get('jean'):raise RuntimeError('Stock plane unavailable')
        plane='--prop' in sys.argv
        if plane:
            if '--jean' in sys.argv:
                xr('spectator pose 7 2 9 38 -10 0')
                flag.touch()
            xr('stick r 0 .48')
        xr('head to 0 1.16 -.13 0 -26 0 1000','stick l 0 .63')
        time.sleep(2.2)
        xr('head to 0 1.16 -.13 0 -3 0 1300')
        time.sleep(1.7)
        if plane:
            xr('spectator pose -9 2 -6 -124 -10 0','stick r -.29 .48')
        else:xr('stick l 0 .14','stick r 0 .66','spectator pose 10 4 -6 120 -18 0')
        flag.touch()
        if plane:
            time.sleep(1.55)
            print('Bank',state('flight-state.json'),flush=True)
            xr('stick r .29 .48')
            time.sleep(1.55)
            xr('stick r 0 .48')
            time.sleep(.6)
        else:time.sleep(3.7)
        flag.unlink(missing_ok=True)
        if plane:xr('spectator off','stick l 0 .6')
        else:xr('spectator off','stick r 0 0','stick l 0 0')
        for r in team:
            x,y,z=r['face']
            yaw=math.degrees(math.atan2(-x,-z))
            pitch=math.degrees(math.atan2(y-1.68,math.hypot(x,z)))
            xr(f'head to 0 1.15 0 {yaw} {pitch} 0 1550')
            time.sleep(2.55)
        if '--strip' in sys.argv:
            xr('head to 0 1.2 0 0 -7 0 1350','stick l 0 0' if plane else 'stick l 0 .7')
            time.sleep(2)
            xr('stick l 0 0','stick r 0 .50' if plane else 'stick r 0 .9','spectator pose 2 4 13 8 -13 0')
            flag.touch()
            time.sleep(6)
            xr('stick r 0 0')
        crew,controls,end=state('companion-seating.json'),state('flight-control.json'),state('flight-state.json')
        print('Air end',crew,controls,end,flush=True)
        if plane:
            import numpy as np
            rows=np.loadtxt(session/'jean-heads.csv',delimiter=',')
            for col in (1,5,9):
                pts=rows[:,col:col+3]
                name='pilot' if col==1 else hex(int(rows[-1,col-1]))
                print('Cabin',name,np.percentile(pts,[0,50,100],axis=0).round(1).tolist(),flush=True)
        if sorted(r['ref'] for r in crew['riders'])!=[0x104E85,0x10D8DF] or controls['gripped']!=[1,1]:
            raise RuntimeError('Lost crew or flight control')
        if '--strip' in sys.argv:
            distance=lambda r:math.hypot(r['x']+18889,r['y']-96472)
            if distance(start)-distance(end)<6000:raise RuntimeError('Missed Strip approach')
    try:
        if not film(('FC-JeanTakeoff' if '--jean' in sys.argv else 'FC-BuckleProp') if '--prop' in sys.argv else 'FC-BuckleAir',22 if '--strip' in sys.argv else 14,flight):raise RuntimeError('Bad air take')
    finally:
        flag.unlink(missing_ok=True)
        xr('spectator off')
        if '--seat-audit' in sys.argv and '--prop' in sys.argv:audit()
