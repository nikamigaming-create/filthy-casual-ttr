'''Film a real approach through a verified pair of load doors. Controlled
player position in a disposable QA save, followed by a tracked right-eye pan.'''
import json
import math
import re
import time

def door_chain(q,stop):
    import csv
    with (q.root/'pool-vr/tour/rooms.psv').open(encoding='ascii') as f:
        room,=[r for r in csv.DictReader(f,delimiter='|') if r['stop']==stop]
    links=json.loads((q.root/'work/release-audit/doors.json').read_text())
    # Interior route back to the street. Prefer a public entrance to a back door.
    routes={'camp':['CampMCTermInt02'],'vault':['2EOVault21GiftShop'],
        'nine':['UnderworldConcourse','MuseumAmericanEntrance'],'carol':['UnderworldConcourse','MuseumAmericanEntrance'],
        'conc':['MuseumAmericanEntrance'],'ace':['TOPSCasino'],'pent':['TOPSCasino'],'lucky':['Lucky38CasinoFloor01'],
        'suites':['Tenpenny01'],'riv':['RCHangar'],'rudder':['RCStairwell']}
    path=routes.get(stop,[])
    result=[]
    name=room['cell']
    for j in range(6):
        if name not in links:break
        options=[a for a in links[name] if not a['conditional'] or (name=='Tenpenny01' and a['exterior'])]
        if j<len(path):
            options=[a for a in options if a['approach'][0]==path[j]]
        else:
            options=[a for a in options if a['exterior'] and a['approach'][0]!='GamorrahWorld']
        if not options:break
        result.insert(0,options)
        if options[0]['exterior']:break
        name=options[0]['approach'][0]
    if not result or not result[0][0]['exterior']:raise ValueError('No verified paired doors for '+name)
    return result

def run(q,mark,ready,method,stop,*args):
    def check(ok,why):
        if not ok:raise RuntimeError(why)
    state=q.session/'tour-lens.json'
    if method=='pan':
        cut=json.loads(state.read_text())
        check(stop==cut['stop'] and q.state()['pid']==cut['pid'],'Set up the correct location')
        check(q.expr('GetActiveMenuMode')==0 and q.expr('player.GetParentCell')==cut['cell'],'Entrance changed')
        pos=q.expr(tuple('player.GetPos '+c for c in 'XYZ'))
        check(math.dist(pos,cut['camera'])<12,'Viewpoint moved')
        rotate,pitch=map(float,args or ('14','0'))
        check(abs(rotate)<=40 and abs(pitch)<=22,'Pan too large')
        q.pose('head pose 0 1.53 0 0 0 0',delay=.32)
        yaw=(q.expr('player.GetAngle Z')-cut['facing']+180)%360-180
        cut['yaw']=yaw
        q.xr(f'head pose -.06 1.53 0 {yaw+rotate} {pitch+6} 0')
        time.sleep(.9)
        mark(q,'entrance',**cut)
        q.xr(f'head to .08 1.55 -.12 {yaw-rotate*.18} {pitch} 0 4600')
        time.sleep(5.35)
        check(q.expr('player.GetParentCell')==cut['cell'] and q.expr('GetActiveMenuMode')==0,'View interrupted')
        mark(q,'door',stop=stop,frameEnd=q.state()['frame'])
        return
    ready(q)
    check(method=='entrance' and not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'),'Stop the game first')
    leg,choice,goal=[int(v) for v in (list(args)+['0','0','300'][len(args):])]
    options=door_chain(q,stop)
    door=options[leg][choice]
    name,number=door['outside']
    check(name in ('falloutnv.esm','fallout3.esm','taleoftwowastelands.esm'),'Unexpected door source')
    doorId=q.expr(f'GetFormFromMod "{name}" "{number:06X}"')
    check(isinstance(doorId,str) and re.fullmatch(r'[0-9a-fA-F]{8}',doorId) and int(doorId,16),'No live door')
    target=door['door'][:3]
    origin=door['arrival'][:3]
    angle=door['arrival'][5]
    q.neutral()
    hour=20 if stop in ('king','gom','ncr','wrangler','tops','ace','vault','pent') and leg==0 else 13
    q.go('player.SetWeaponOut 0',f'Set GameHour To {hour}',
         f'player.MoveTo {doorId} '+' '.join(str(round(a-b)) for a,b in zip(origin,target)))
    time.sleep(5)
    if q.expr('GetActiveMenuMode')==1009:q.go('CloseAllMenus')
    q.await_play()
    q.dismiss()
    if door['conditional']:
        check(not q.expr(f'(GetFormFromMod "{name}" "{number:06X}").GetDisabled'),'Inactive door')
    start=q.expr(tuple('player.GetPos '+c for c in 'XYZ'))
    check(math.dist(start,origin)<145 and q.expr('GetActiveMenuMode')==0,('Unable to reach the approach',doorId,start,origin))
    cell=q.expr('player.GetParentCell')
    world=q.expr('player.GetParentWorldspace')
    def ray(a,b):
        return 'GetP2PRayCastRange '+' '.join('%.2f'%v for v in [*a,*b])+' 6'
    def rays(entries):
        data={}
        keys=list(dict.fromkeys(entries))
        for i in range(0,len(keys),16):
            batch=tuple(keys[i:i+16])
            data.update(zip(batch,q.expr(batch)))
        return [data[k] for k in entries]
    tries=[]
    for yaw in (angle,angle-24,angle+24,angle-47,angle+47):
        for k in (1,.75,.51,.32,.21):
            tries.append([origin[0]+math.sin(math.radians(yaw))*k*goal,origin[1]+math.cos(math.radians(yaw))*k*goal])
    hits=rays([ray((*p,origin[2]+105),(*p,origin[2]-138)) for p in tries])
    eyes=[(*xy,origin[2]+v-138) for xy,v in zip(tries,hits) if abs(v-138)<(122 if door['exterior'] else 68)]
    check(eyes,'No visible street')
    sight=rays([ray((x,y,z+95),(*target[:2],target[2]+h)) for x,y,z in eyes for h in (46,88,121)])
    scored=[]
    for k,p in enumerate(eyes):
        distances=sight[k*3:k*3+3]
        if min(distances[:2])>42:continue
        off=math.atan2(p[0]-target[0],p[1]-target[1])-math.radians(angle)
        score=math.dist(target,p)*(.64+.36*math.cos(off))-1.15*sum(max(d-26.,0) for d in distances)-.40*abs(p[2]-origin[2])
        scored.append((score,p))
    check(scored,('No clear view of the marked door',doorId))
    attempts=[]
    for _,point in sorted(scored,reverse=True)[:6]:
        facing=math.degrees(math.atan2(target[0]-point[0],target[1]-point[1]))%360
        q.go('player.SetPosEx '+' '.join('%.2f'%v for v in (point[0],point[1],point[2]+4)),f'player.SetAngle Z {facing:.2f}')
        q.pose('head pose 0 1.53 0 0 0 0','hand l grip pose -.25 .75 -.05 0 0 0','hand r grip pose .25 .75 -.05 0 0 0',delay=1.6)
        actual=q.expr(tuple('player.GetPos '+c for c in 'XYZ'))
        if q.expr('GetActiveMenuMode')==1009:
            q.go('CloseAllMenus')
            time.sleep(.7)
        check(q.expr('player.GetParentWorldspace')==world,'Wrong approach')
        check(not q.expr('GetActiveMenuMode') and not q.expr('player.IsInCombat'),'Interrupted approach')
        attempts.append(round(math.dist(actual,point)))
        if attempts[-1]<32:break
    else:raise RuntimeError(('Unsafe stand',stop,attempts))
    facing=math.degrees(math.atan2(target[0]-actual[0],target[1]-actual[1]))%360
    cut=dict(stop=stop,leg=leg,door=doorId,cell=q.expr('player.GetParentCell'),world=world,outer=door['exterior'],
        origin=door['approach'][1],inside=door['origin'][1],camera=actual,target=target,facing=facing,pid=q.state()['pid'])
    state.write_text(json.dumps(cut))
    mark(q,'scouted',**cut)
