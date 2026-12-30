"""Host-only vehicle setup. Query the other engine for matching world references."""
import math,os,re,time
from pathlib import Path

path=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/SeatedControls.log')
def query_frame(client,formulas,observe=None):
    """One inbox read runs every expression on the same game update."""
    old=path.read_bytes()
    patterns=[re.compile('TEST EXPR '+re.escape(formula)+r' => ok=1 type=(\d+) number=([^ ]+) form=([0-9A-Fa-f]+)')
              for formula in formulas]
    # The ordinary 100 ms polling step lets a fast aircraft travel up to
    # another 100 units before the observer reads the host publication.
    client.send('\n'.join('expr '+formula for formula in formulas),ack_interval=.003 if observe else .1)
    # Deleting the inbox acknowledges the guest tick. Observe the host now,
    # before waiting for the log to flush. Never select the closest sample.
    host=observe() if observe else None
    for _ in range(40):
        data=path.read_bytes()
        text=data.decode('latin1')
        values=[]
        start=0
        for pattern in patterns:
            hit=next((m for m in pattern.finditer(text,start)
                      if data[m.start():m.end()]!=old[m.start():m.end()]),None)
            if not hit:break
            values.append(hit[3] if hit[1]=='2' else float(hit[2]))
            start=hit.end()
        else:return host,values
        time.sleep(.08)
    raise RuntimeError(('No fresh game answer',formulas[len(values)]))

def expr(client,formula):
    return query_frame(client,[formula])[1][0]

def position(guest,lookup,ref,serial,observe,axes=(1,2)):
    formulas=[f'({lookup} {axis} "{ref}") + (0 * {serial})' for axis in axes]
    host,values=query_frame(guest,formulas,observe)
    if not host or any(not isinstance(v,float) or not math.isfinite(v) for v in values):
        raise RuntimeError('Missing paired vehicle position')
    return host,values

def drive(pair,session,log,capture):
    host,guest=pair
    crew=os.environ['FC_VAULT_MODE']=='crew'
    base='(GetFormFromMod "UmDrivingVIIIb.esp" "00E3DC")'
    serial=0
    def observe(axis):
        nonlocal serial
        serial+=1
        return expr(guest,f'(Call (CompileScript "FCQACountPiece.txt") {base} {axis}) + (0 * {serial})')
    if observe(0)!=0:raise RuntimeError('Truck already present on guest')
    truck=expr(host,'player.PlaceAtMe '+base+' 1 220 0')
    if not isinstance(truck,str) or not int(truck,16):raise RuntimeError('Missing truck')
    log('Host truck',truck)
    time.sleep(2)
    lookup='Call (CompileScript "FCQATruck.txt") '+base
    # Do not activate a newly placed vehicle while its cell is loading.
    # Both the quest and this test need the same enabled host reference.
    for attempt in range(12):
        local=expr(host,lookup+f' {attempt} "scan"')
        if local==truck:break
        if local!='00000000':raise RuntimeError(('Unexpected host truck',truck,local))
        time.sleep(.5)
    else:raise RuntimeError('Host truck did not load')
    if crew:
        for who,x in [('SunnyRef',-310),('RexRef',310)]:
            host.send(f'{who}.MoveTo {truck} {x} 0 0\n{who}.SetPlayerTeammate 1')
        time.sleep(1)
    host.send(truck+'.AddItem (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0") 1000')
    host.send(truck+'.Activate player 1')
    for _ in range(40):
        road=host.read('road-motion.json')
        if road.get('ref')==int(truck,16):break
        time.sleep(.35)
    else:
        log('Host driving query',expr(host,'GetRefVariable "CurrentCarRef" (GetFormFromMod "UmDrivingVIIIb.esp" "000ADE")'),
            'menu',expr(host,'GetActiveMenuMode'),'motion',road)
        raise RuntimeError('No driving state on host')
    log('Host driving',road)
    for _ in range(6):
        count=observe(0)
        log('Independent guest truck count',count)
        if count:break
        time.sleep(.7)
    if count!=1:raise RuntimeError('Expected exactly one shared truck')
    ref=expr(guest,lookup+' 0 "scan"')
    if not isinstance(ref,str) or not int(ref,16):raise RuntimeError(('No guest vehicle reference',ref))
    log('Guest vehicle',ref)
    def coord(axis):
        nonlocal serial
        serial+=1
        return expr(guest,f'({lookup} {axis} "{ref}") + (0 * {serial})')
    rim=host.read('vehicle-state.json')
    hub,edge=[rim[k] for k in ('center','right')]
    for side,sign in zip('lr',(-1,1)):
        xyz=[a+sign*(b-a) for a,b in zip(hub,edge)]
        xyz[1]-=.2
        host.send('hand '+side+' to grip '+' '.join(map(str,xyz))+' 0 0 0 800','command.txt')
    time.sleep(1)
    host.send('grip l 1\ngrip r 1','command.txt')
    time.sleep(.8)
    grips=host.read('vehicle-state.json').get('grabbed')
    log('Wheel grips',grips)
    gx,gy=[expr(guest,'player.GetPos '+axis) for axis in 'XY']
    facing=expr(guest,'player.GetAngle Z')
    angle=math.radians(road['angle'])
    yaw=math.degrees(math.atan2(road['x']+140*math.sin(angle)-gx,road['y']+140*math.cos(angle)-gy))
    delta=(yaw-facing+180)%360-180
    log('Guest view',gx,gy,facing,yaw,delta)
    guest.send(f'head to 0 1.55 0 {-delta} -6 0 750','command.txt')
    samples=[]
    def sample(check=False):
        r,xy=position(guest,lookup,ref,len(samples),lambda:host.read('road-motion.json'))
        samples.append(dict(host=r,guest=xy,guestRef=ref,grips=grips))
        if crew:
            samples[-1]['crew']=host.read('companion-seating.json')
            if check:samples[-1]['distances']=[coord(a) for a in (4,5)]
        log('Truck motion',samples[-1])
    def action():
        sample(True)
        if crew:
            for rider in samples[-1]['crew'].get('riders',[]):
                x,y,z=rider['face']
                yaw=math.degrees(math.atan2(-x,-z))
                pitch=math.degrees(math.atan2(y-1.45,math.hypot(x,z)))
                host.send(f'head to 0 1.45 0 {yaw} {pitch} 0 800','command.txt')
                time.sleep(1.45)
            host.send('head to 0 1.45 0 0 -8 0 800','command.txt')
            time.sleep(.95)
        host.send('trigger r .28','command.txt')
        try:
            for _ in range(3):
                time.sleep(.55)
                sample()
        finally:host.send('trigger r 0\ntrigger l 1','command.txt')
        for _ in range(3):
            time.sleep(.65)
            sample()
        host.send('trigger l 0','command.txt')
    if os.environ.get('FC_PAIR_FILM')=='1':capture(pair,session,action)
    else:action()
    for attempt in range(3):
        legacy=observe(0)
        final=expr(guest,lookup+f' {attempt+1} "scan"')
        log('Guest after braking, building counter and unique vehicle',legacy,final)
        if final==ref:break
        if final==-1:raise RuntimeError('Duplicate guest trucks')
        time.sleep(.5)
    if legacy>1 or final not in (ref,'00000000'):raise RuntimeError('Guest truck changed or duplicated')
    cell=expr(guest,lookup+f' 3 "{ref}"')
    log('Guest parent cell after scan',cell)
    if not isinstance(cell,str) or not int(cell,16):raise RuntimeError('No guest parent cell')
    sample(True)
    samples[-1].update(worldScan=final,cell=cell,buildingCount=legacy)
    return samples
