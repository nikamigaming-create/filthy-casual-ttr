"""Take off from Jean. The second client only looks and reads the world."""
import math,time
from native_truck import expr,position

def fly(pair,session,log,capture):
    host,guest=pair
    def xr(text):host.send(text,'command.txt')
    def flight():return host.read('flight-state.json')
    base='(GetFormFromMod "FC Jean Plane.esp" "000800")'
    lookup='Call (CompileScript "FCQATruck.txt") '+base
    cmd='Call (CompileScript "FCJeanFixture.txt") '
    if expr(guest,'Call (CompileScript "FCQACountPiece.txt") '+base+' 0')!=0:
        raise RuntimeError('Plane present before boarding')
    if expr(host,cmd+'1')!=1:raise RuntimeError('Jean scenery missing')
    samples=[]
    try:
        for n in (2,0):
            if n==0:host.send('PVHVertibirdREF.SetAngle Z 16')
            if expr(host,f'Call (CompileScript "FCVertibirdTest.txt") {n}')!=1:raise RuntimeError('Boarding fixture')
            time.sleep(2)
        if expr(host,cmd+'2')!=2:raise RuntimeError('Boarding rejected')
        # Loading the pilot, cockpit and shared vehicle spans multiple
        # updates. Check the host first so a missing pilot is distinguishable
        # from a replication failure.
        for _ in range(60):
            time.sleep(.5)
            plane=flight()
            if (plane.get('active') and plane.get('jean') and plane.get('motor')
                    and len(host.read('flight-control.json').get('sockets',[]))==2):
                break
        else:
            log('Plane not ready',plane,'piloting',
                expr(host,'GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")'))
            raise RuntimeError('Host never acquired the Jean cockpit and motor')
        log('Plane',plane)
        for attempt in range(12):
            ref=expr(guest,lookup+f' {attempt} "scan"')
            if ref!='00000000':break
            time.sleep(.5)
        log('Guest plane',ref)
        if not isinstance(ref,str) or not int(ref,16):raise RuntimeError('No unique plane on guest')
        if expr(guest,lookup+' 7 "0015296D"')!=1:raise RuntimeError('Original wreck remains on guest')
        sockets=host.read('flight-control.json').get('sockets',[])
        if len(sockets)!=2:raise RuntimeError('Missing cockpit controls')
        for side,(x,y,z) in zip('lr',sockets):
            xr(f'hand {side} to grip {x} {y-.20} {z} 0 10 0 870')
        time.sleep(1)
        xr('grip l 1\ngrip r 1')
        time.sleep(1)
        gx,gy,gz=[expr(guest,'player.GetPos '+a) for a in 'XYZ']
        az=expr(guest,'player.GetAngle Z')
        def sample():
            r,xyz=position(guest,lookup,ref,len(samples),flight,(1,2,6))
            x,y,z=[a-b for a,b in zip(xyz,(gx,gy,gz))]
            yaw=(az-math.degrees(math.atan2(x,y))+180)%360-180
            pitch=math.degrees(math.atan2(z-60,math.hypot(x,y)))
            guest.send(f'head to 0 1.55 0 {yaw} {pitch} 0 430','command.txt')
            samples.append(dict(r,guestRef=ref,guest=xyz))
            log('Flight',samples[-1])
        def action():
            sample()
            xr('stick r 0 .48\nstick l 0 .63\nhead to 0 1.16 -.13 0 -3 0 1300')
            try:
                for _ in range(9):
                    time.sleep(.42)
                    sample()
            finally:xr('stick r 0 0\nstick l 0 0')
        capture(pair,session,action)
    finally:
        restored=expr(host,cmd+'0')
        log('Jean scenery restore',restored)
        if restored!=0:raise RuntimeError('Failed to restore Jean scenery')
    return samples
