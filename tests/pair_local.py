"""Operate real inputs on opposite sides of one connected TTWVR session.

This checks client-local controls. A private menu or a hand that moves locally
is never counted as a replicated world object.
"""
import math
import time


def need(ok,label):
    if not ok:
        raise ValueError('Paired controls: '+label)


def state(client):
    p=client.dir/'addon-state.json'
    before=p.stat().st_mtime_ns if p.is_file() else None
    client.send('sc_state')
    for _ in range(60):
        data=client.read(p.name)
        if data and p.stat().st_mtime_ns!=before and data.get('pid')==client.pid:
            return data
        time.sleep(.05)
    raise RuntimeError('No fresh local state for seat '+str(client.seat))


def sample(client):
    data=state(client)
    light=data['wristLight']
    return dict(pid=client.pid,seat=client.seat,frame=client.read('state.json')['frame'],
                mask=data['featureMask'],menu=data['menu'],hand=data['openHand'],
                page=data['wheelPage'],forms=[v['form'] for v in data['previews']],
                tips=[h['tips'] for h in data['fingerGestures']],
                gestures=data['gestureGameplayAllowed'],lamp=bool(light['nativeOn']),
                projected=light['projectedDraws'],faults=light['projectedFailures'])


def run(pair,observe):
    def xr(client,*lines):
        client.send('\n'.join(lines),'command.txt')
    def snapshot(phase,delay=.82):
        time.sleep(delay)
        samples=[]
        for client in pair:
            try:
                samples.append(sample(client))
            except (OSError,RuntimeError,KeyError,ValueError):
                observe('missing input sample',phase=phase,seat=client.seat,
                        alive=[c.alive() for c in pair],received=[s['frame'] for s in samples])
                raise
        observe('player inputs',phase=phase,players=samples)
        return samples
    def toggle(index,on):
        pair[index].send('TogglePipBoyLight '+str(int(on)))
    def wheels(order):
        # The two players ask for different menus with their normal thumbrests.
        for event,wait in [('hold',.19),('tap',.135),('release',.127),('tap',.18),('end',0)]:
            start=time.monotonic()
            for client,hand in zip(pair,order,strict=True):
                tap,hold='lr'[hand],'rl'[hand]
                if event=='end':xr(client,'thumbrest l off','thumbrest r off')
                else:xr(client,'thumbrest '+(hold if event=='hold' else tap)+(' off' if event=='release' else ' on'))
            time.sleep(max(0,start+wait-time.monotonic()))
    original=None
    try:
        for client in pair:
            client.send('player.SetWeaponOut 0')
            xr(client,'input clear','head to 0 1.162 0 0 -19 0 1160',
               'hand l to grip -.167 .964 -.428 8 42 -9 1050',
               'hand r to grip .167 .964 -.428 -8 42 9 1094')
        original=snapshot('relaxed',1.82)
        for index,row in enumerate(original):
            if row['lamp']:toggle(index,False)
        for first in (0,1):
            for i,client in enumerate(pair):
                side='lr'[i^first]
                xr(client,'grip '+side+' .87','touch '+side+' index on','trigger '+side+' .88')
            snapshot('curl '+str(first))
            for client in pair:xr(client,'input clear')
            snapshot('release '+str(first))
        for i in (0,1):
            toggle(i,True)
            snapshot('lit '+str(i),1.35)
            toggle(i,False)
            snapshot('off '+str(i))
        for client in pair:
            xr(client,'hand l to grip -.35 .60 -.10 0 0 0 1180','hand r to grip .35 .60 -.10 0 0 0 1180')
        time.sleep(1.57)
        for i in (0,1):
            wheels([i,1-i])
            snapshot('wheel '+str(i))
            xr(pair[i],'btn b press 172')
            snapshot('one closed '+str(i))
            xr(pair[1-i],'btn b press 169')
            snapshot('both closed '+str(i))
    finally:
        for i,client in enumerate(pair):
            if not client.alive():continue
            xr(client,'input clear')
            if original:toggle(i,original[i]['lamp'])


def verify(events,players):
    phases=['relaxed','curl 0','release 0','curl 1','release 1',
            'lit 0','off 0','lit 1','off 1','wheel 0','one closed 0','both closed 0',
            'wheel 1','one closed 1','both closed 1']
    data=[e for e in events if e['label']=='player inputs']
    inputs,=[e['players'] for e in events if e['label']=='local controls']
    need(data and len(players)==len(set(players))==2 and [c['pid'] for c in inputs]==players and
         events.index(data[0])>next(i for i,e in enumerate(events) if e['label']=='local controls'),'identity')
    need([r['phase'] for r in data]==phases,'sequence')
    states={r['phase']:r['players'] for r in data}
    need(all(len(v)==2 for v in states.values()),'two samples per step')
    mask=inputs[0]['mask']
    need(mask and mask==inputs[1]['mask'],'modules')
    curls=[]
    lamps=[]
    for i,pid in enumerate(players):
        frame=-1
        start=states['relaxed'][i]
        for phase in phases:
            row=states[phase][i]
            need(row['pid']==pid and row['seat']==i+1 and row['menu']==0 and row['mask']==mask
                 and type(row['frame']) is int and row['frame']>frame,'fresh game state')
            frame=row['frame']
            wheel=-1
            if phase.startswith('wheel '):wheel=int(phase[-1])^i
            elif phase.startswith('one closed ') and int(phase[-1])!=i:wheel=1
            need(row['hand']==wheel and (row['page']==0 and len(row['forms'])>0 if wheel>=0 else not row['forms']),
                 phase+' wheel on seat '+str(i+1))
            if phase!='relaxed':
                need(type(row['lamp']) is bool and row['lamp']==(phase=='lit '+str(i)),phase+' lamp')
            if phase not in phases[:5]:continue
            need(row['gestures'] and len(row['tips'])==2 and
                 all(len(hand)==5 and all(len(pt)==3 and all(math.isfinite(x) for x in pt) for pt in hand)
                     for hand in row['tips']),'hand data')
            for h in (0,1):
                shift=[math.dist(u,v) for u,v in zip(start['tips'][h],row['tips'][h])]
                if phase=='curl '+str(i^h):
                    need(shift[1]>.5 and max(shift[2:])>.6,'missing curl')
                    curls.append([pid,h,round(shift[1],2),round(max(shift[2:]),2)])
                else:need(max(shift)<.65,'unexpected hand motion')
        lit=states['lit '+str(i)][i]
        need(lit['projected']>start['projected']>=0 and start['faults']==lit['faults']==0,'projection')
        lamps.append(lit['projected']-start['projected'])
        need(states['wheel 0'][i]['forms']!=states['wheel 1'][i]['forms'],'menus did not change')
    return dict(players=2,phases=len(phases),curls=len(curls),wheels=4,projected=lamps)
