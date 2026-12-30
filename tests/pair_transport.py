"""Direct the driver through XR, inspect the same vehicle from the other engine.

No second spawn, remote movement commands or game-state writes on the
observer after staging. No dependence on the retired private vault.
"""
import math
import time

from native_truck import expr,position


def need(ok,msg):
    if not ok:raise RuntimeError(msg)


def ready(pair,observe):
    for client in pair:
        client.send('player.SetWeaponOut 0')
        client.send('cow WastelandNV -14 -20',ack_timeout=32)
    time.sleep(8)
    for client,x,y,az in zip(pair,(-53775,-53510),(-78192,-77680),(0,245),strict=True):
        for _ in range(18):
            if expr(client,'GetActiveMenuMode')==0 and expr(client,'player.IsInInterior')==0:break
            time.sleep(.4)
        else:raise RuntimeError('Exterior not loaded')
        client.send(f'player.SetPosEx {x} {y} 5316\nplayer.SetAngle Z {az}')
        client.send('input clear\nhead to 0 1.16 0 0 -16 0 917\n'
                    'hand l to grip -.24 .73 -.21 -12 18 -8 909\n'
                    'hand r to grip .24 .73 -.21 12 18 8 1040','command.txt')
    time.sleep(2.9)
    area=[expr(p,'player.GetParentWorldspace') for p in pair]
    need(area[0]==area[1] and isinstance(area[0],str) and int(area[0],16),'Different exterior worldspaces')
    observe('exterior ready',sameWorld=True)


def check_drive(samples):
    need(len(samples)>=6,'Too few motion samples')
    need(all(len(s['driver'])==len(s['observer'])==2 and
             all(type(v) in (int,float) and math.isfinite(v) for v in s['driver']+s['observer']) for s in samples),
         'Unmeasured coordinates')
    need(all(type(v.get('t')) in (int,float) and math.isfinite(v['t']) and v['t']>=0 for v in samples),
         'Invalid motion timestamp')
    need(all(a['t']<b['t'] for a,b in zip(samples,samples[1:])),'Unordered motion')
    first,last=samples[0],samples[-1]
    travel=[math.dist(first[k],last[k]) for k in ('driver','observer')]
    gaps=[math.dist(v['driver'],v['observer']) for v in samples]
    # Allow a moving remote to trail by up to 1.5 metres but require
    # resynchronization within 0.5 metre at rest (69.99125 units/metre).
    need(min(travel)>70 and max(gaps)<105 and max(gaps[0],gaps[-1])<35 and
         abs(travel[0]-travel[1])<35,'Motion did not replicate')
    need(max(math.dist(last[k],samples[-2][k]) for k in ('driver','observer'))<7,'Still moving')
    return dict(travel=[round(v,2) for v in travel],maxError=round(max(gaps),2),stopError=round(gaps[-1],2))


def drive(kind,pair,observe):
    need(kind in ('truck','motorcycle'),'Unknown ground type')
    ready(pair,observe)
    bike=kind=='motorcycle'
    host,guest=pair
    base='(GetFormFromMod "UmDrivingVIIIb.esp" "'+('00ABE5' if bike else '00E3DC')+'")'
    lookup='Call (CompileScript "FCQATruck.txt") '+base
    def scan(side,i):
        return expr(side,lookup+f' {i} "scan"')
    def xr(*lines):
        host.send('\n'.join(lines),'command.txt')
    def valid(s):return isinstance(s,str) and len(s)==8 and int(s,16)>0
    blank=scan(guest,0)
    need(blank in (0,'00000000'),'Existing observer vehicle')
    ref=expr(host,'player.PlaceAtMe '+base+' 1 220 0')
    need(valid(ref) and ref.startswith('FF'),'No local vehicle')
    time.sleep(2.1)
    for i in range(8):
        if scan(host,i+1)==ref:break
        time.sleep(.7)
    else:raise RuntimeError('Unconfirmed placement')
    host.send(ref+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000 1')
    host.send(ref+'.Activate player 1')
    for _ in range(43):
        road=host.read('road-motion.json')
        rim=host.read('vehicle-state.json')
        if road.get('ref')==rim.get('car')==int(ref,16):break
        time.sleep(.41)
    else:raise RuntimeError('Missing driver state')
    observe('host boarded',kind=kind,ref=ref)
    for i in range(9):
        other=scan(guest,i+1)
        if valid(other):break
        need(other in (0,'00000000'),'Duplicate remote vehicle')
        time.sleep(.74)
    else:raise RuntimeError('Vehicle did not replicate')
    observe('remote vehicle',kind=kind,ref=other)
    def reach(twist=0):
        rim=host.read('vehicle-state.json')
        need(rim.get('car')==int(ref,16),'Lost assigned vehicle')
        left=rim['up'] if bike else [2*c-r for c,r in zip(rim['center'],rim['right'])]
        commands=[]
        for side,(x,y,z) in zip('lr',(left,rim['right']),strict=True):
            need(abs(x)<.83 and .51<y<1.8 and -1.31<z<.18,'Invalid grip target')
            commands.append(f'hand {side} to grip {x:.5f} {y-.20:.5f} {z:.5f} 0 {twist if side=="r" else 0} 0 1030')
        xr(*commands)
    time.sleep(1.3)
    reach()
    time.sleep(1.49)
    xr('grip l .94')
    time.sleep(.34)
    xr('grip r .95')
    time.sleep(.82)
    def held():
        return host.read('motorcycle.json' if bike else 'vehicle-state.json').get('held' if bike else 'grabbed')
    grips=held()
    observe('driver controls',hands=grips)
    need(grips==[1,1],'Driver did not acquire both controls')
    samples=[]
    started=time.monotonic()
    def sample():
        road,xy=position(guest,lookup,other,len(samples)+1,lambda:host.read('road-motion.json'))
        need(road.get('ref')==int(ref,16) and held()==[1,1],'Unexpected release')
        samples.append(dict(t=round(time.monotonic()-started,3),driver=[road['x'],road['y']],observer=xy))
    sample()
    try:
        if bike:reach(16)
        else:xr('trigger r .29')
        for _ in range(4):
            time.sleep(.56)
            sample()
    finally:
        xr('trigger r 0','trigger l .92')
        if bike:reach()
    for _ in range(4):
        time.sleep(.69)
        sample()
    xr('trigger l 0','grip l 0','grip r 0')
    observe('drive samples',ref=ref,remote=other,samples=samples)
    need(scan(guest,24)==other,'Remote vehicle was replaced')
    observe('shared drive',kind=kind,**check_drive(samples))
