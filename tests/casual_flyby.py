"""Broadcast take. Use both real grip inputs and separately labelled chase eye."""
import math
import time

def fly_party(film,xr,state,session,sockets):
    flag=session/'external-eye.flag'
    if flag.exists() or len(sockets)!=2:raise RuntimeError('Missing free camera or controls')
    team=state('companion-seating.json')['riders']
    def telemetry():
        value=state('flight-state.json')
        hands=state('flight-control.json').get('gripped')
        print('Flying',[value.get(k) for k in ('x','y','z','lift','sx','sy','live')],hands,flush=True)
        if not value.get('live') or hands!=[1,1]:raise RuntimeError('Control released')
        if sorted(r['ref'] for r in state('companion-seating.json')['riders'])!=[0x104E85,0x10D8DF]:
            raise RuntimeError('Crew separated')
        return tuple(value[k] for k in 'xyz')
    def control(side,dx,dy,dz,ms):
        x,y,z=sockets['lr'.index(side)]
        xr(f'hand {side} to grip {x+dx} {y-.20+dy} {z+dz} 0 10 0 {ms}')
    xr('grip l 1','grip r 1','head to -.02 1.125 -.075 -3 -33 0 740')
    time.sleep(1.1)
    initial=telemetry()
    try:
        def fly():
            time.sleep(.39)
            control('l',0,.091,0,1320)
            xr('head to -.069 1.13 -.093 11 -24 .6 1450')
            time.sleep(1.76)
            xr('head to -.018 1.167 -.14 2 -13 -.9 1040')
            time.sleep(1.2)
            telemetry()
            xr('spectator pose 11 2 -10 131 -8 0')
            flag.touch()
            time.sleep(.32)
            xr('spectator to 12 5 -3 102 -20 -.6 3870')
            time.sleep(1.09)
            control('r',0,0,-.067,1350)
            time.sleep(2.99)
            raised=telemetry()
            xr('spectator pose -14 4.7 9.1 -55 -14 1.6')
            control('l',0,0,0,560)
            xr('spectator to -8 8.7 18.5 -22 -23 -.7 4710')
            time.sleep(4.96)
            flag.unlink()
            xr('spectator off')
            for r in sorted(team,key=lambda t:t['doggo']):
                x,y,z=r['face']
                yaw=math.degrees(math.atan2(-x,-z))
                pitch=math.degrees(math.atan2(y-1.68,math.hypot(x,z)))
                xr(f'head to .025 1.15 -.02 {yaw} {pitch} .8 1210')
                time.sleep(2.22)
            end=telemetry()
            if math.dist(end,initial)<1800 or raised[2]-initial[2]<190:raise RuntimeError('Insufficient flight')
            xr('head to 0 1.141 -.091 -3 -18 0 960')
            time.sleep(1.3)
            xr('spectator pose 6 4.9 17 16 -15 0')
            flag.touch()
            xr('spectator to 12.4 10 14 37 -25 -2 5100')
            time.sleep(5.3)
            telemetry()
            control('r',0,0,0,610)
        if not film('FC-Flyby',24,fly):raise RuntimeError('Rejected flight take')
    finally:
        flag.unlink(missing_ok=True)
        xr('spectator off')
