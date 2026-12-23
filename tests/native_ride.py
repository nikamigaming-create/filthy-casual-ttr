"""Exercise real host mount controls and read the guest's loaded creature."""
import math,time
from native_truck import expr,position

def ride(pair,session,log,capture):
    host,guest=pair
    def xr(text):host.send(text,'command.txt')
    def state():return host.read('bighorner-state.json')
    base='(GetFormFromMod "Filthy Casual Buttercup.esp" "000800")'
    lookup='Call (CompileScript "FCQATruck.txt") '+base
    if expr(guest,'Call (CompileScript "FCQACountPiece.txt") '+base+' 0')!=0:
        raise RuntimeError('Expected empty trail')
    horse=expr(host,'Call (CompileScript "FCButtercupCall.txt")')
    log('Summoned',horse)
    if not isinstance(horse,str) or not int(horse,16):raise RuntimeError('Missing horse')
    host.send(f'{horse}.SetAngle Z 0\nplayer.MoveTo {horse} 85 0 0\nplayer.SetAngle Z 270')
    xr('head pose 0 1.12 0 0 -15 0')
    time.sleep(2)
    r=state()
    log('Candidate',str(r)[:340])
    if r.get('ref')!=int(horse,16) or r['species']!='buttercup':raise RuntimeError('Wrong candidate')
    x,y,z=r['back']
    yaw=math.degrees(math.atan2(-x,-z))
    xr(f'head to 0 1.12 0 {yaw} -23 0 1050')
    time.sleep(1.2)
    for attempt in range(3):
        if state().get('active'):break
        xr('grip l 0\ngrip r 0')
        time.sleep(.25)
        host.send('sc_state')
        hands=host.read('addon-state.json')['nativeGripTracking']
        sim=host.read('state.json')
        x,y,z=state()['back']
        scale=1-.48/max(.01,math.hypot(x,z))
        for i,side in enumerate('lr'):
            p=sim['hand'+side.upper()]['pos']
            aim=[x*scale+(.09 if i else -.09),y+.12,z*scale]
            q=[a+b-d for a,b,d in zip(p,aim,hands[i])]
            xr('hand '+side+' to grip '+' '.join(map(str,q))+f' {yaw} 35 0 1100')
        time.sleep(1.3)
        xr('grip l 1\ngrip r 1')
        time.sleep(1.1)
    log('Mounted',str(state())[:350])
    if not state().get('active'):raise RuntimeError('No grip mount')
    xr('head to 0 1.12 0 0 -23 0 1280\nhand l to grip -.18 .84 -.38 8 20 -8 1250\nhand r to grip .18 .84 -.38 -8 20 8 1250')
    for _ in range(28):
        time.sleep(.4)
        if state().get('controlled'):break
    else:raise RuntimeError('No ride control')
    xr('grip l 0\ngrip r 0')
    ref=expr(guest,lookup+' 0 "scan"')
    log('Guest horse',ref)
    if not isinstance(ref,str) or not int(ref,16):raise RuntimeError('No unique guest mount')
    samples=[]
    def sample():
        r,xy=position(guest,lookup,ref,len(samples),state)
        data={k:r[k] for k in ('ref','active','controlled','species','animalPosition','speed','hoof','input','menu')}
        samples.append(dict(data,guest=xy,guestRef=ref))
        log('Ride',samples[-1])
    def action():
        sample()
        xr('stick l 0 .55\nhead to 0 1.12 -.01 4 -15 0 3200')
        try:
            for _ in range(24):
                time.sleep(.15)
                r=state()
                if r.get('speed',0)>.2 and r.get('input',[0])[0]>.15:break
            else:
                raise RuntimeError(('Mount did not start moving',r.get('menu'),r.get('input'),r.get('speed')))
            for i in range(6):
                guest.send(f'head to 0 1.55 0 {12+i*10} -7 0 650','command.txt')
                time.sleep(.4)
                sample()
        finally:xr('stick l 0 0')
        for _ in range(30):
            time.sleep(.15)
            if state().get('speed')==0:break
        else:raise RuntimeError('Mount did not stop after stick release')
        time.sleep(.9)
        sample()
    capture(pair,session,action)
    if expr(guest,lookup+' 1 "scan"')!=ref:raise RuntimeError('Lost shared mount')
    return samples
