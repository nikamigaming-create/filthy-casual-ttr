"""Validate live holster, cancellation and single-item transfer traces."""
from math import dist
from qa_terminal_report import OUT,need,sha,check_record


def pickup_result(entries,prefix="guard"):
    sources={}
    pid=None
    def case(label,name,*args):
        nonlocal pid
        key=prefix+"-"+label
        path,record,events=entries[key]
        need(check_record(record) and events[0]['case']==name and events[0]['args']==list(args) and
             events[-1]['label']=='complete','Wrong or unfinished pickup test',label)
        if pid is None:pid=record['session']['pid']
        need(record['session']['pid']==pid,'Different play session',key)
        sources[key]=sha(path)
        return events
    def one(events,name):
        row,=[v for v in events if v['label']==name]
        return row
    gear=case("ready","terminal","feature","favorites")
    layout=one(gear,"after layout load")
    need(layout['three']=='0000434F' and layout['five']=='000E3778' and
         any(e['label']=='option' and e['row']=='Load layout' and e['values'][1]=='2 Saved'
             and e['note']=='Holster profile loaded.' for e in gear),'Saved Diamond did not load')
    distances=[]
    for label,action in (('away','withdraw'),('cancel','cancel'),('expire','expire'),
                         ('withdraw','withdraw'),('end','end'),('far','far'),('lost','lost'),('miss','miss'),('grip','grip')):
        events=case(label,"field","aid"+action)
        init=one(events,'prior')
        count=init['after']
        need(count==init['count']+1,'Wrong starting inventory')
        if action in ('miss','lost','grip'):
            for k in ('tracking lost','still lost'):
                p=one(events,k)
                need(p['valid']==(action=='grip') and not p['gripValid'] and not p['held'] and not p['grip'] and p['count']==count,
                     'Invalid hand started a pickup',action)
            end=one(events,'safe recovery')
            need(not end['held'] and not end['pending'],'Stale pickup request')
            continue
        if action not in ('end','far'):
            p=one(events,'kept before pickup')
            need(p['waiting'] and p['prompt'] and not p['held'] and p['hand']==-1 and p['count']==count,
                 'Unprotected pickup before clearance')
            grip=one(events,'hand position')
            s=grip['holsters']['slots']
            need(s[2] is not None and s[4] is not None,'Missing slot centers')
            distances.append(round(100*dist(grip['point'],s[2]),2))
        if action in ('cancel','expire'):
            p=one(events,'pickup canceled')
            need(p['wheel']==p['hand']==-1 and not p['waiting'] and p['action']=='aid'+action and
                 p['count']==count and (p['seconds']<3.85 if action=='cancel' else p['seconds']>=4),
                 'Canceled pickup affected inventory')
            continue
        samples=[r for r in events if r['label']=='transfer']
        need([s['stage'] for s in samples]==['before','initial','settled','late','stow'],'Incomplete hand history')
        need(not samples[0]['nativeGrabRef'] and not samples[4]['nativeGrabRef'],'Occupied start or end')
        held=samples[1:4]
        ref=held[0]['nativeGrabRef']
        need(ref and all(s['nativeGrabRef']==s['engineGrabRef']==ref and s['nativeGrabHand']==s['aidHand']==1
                         and s['heldFood'] and not s['aidWaiting'] and s['nativeGrabBase']==0x151a1 for s in held),
             'Reference or hand changed')
        end=one(events,'returned')
        need(one(events,'balance')['now']==count-1 and end['hand']==-1 and end['count']==count,
             'Lost or duplicated item')
    need(max(distances)<10.8,'Grip did not start in the slot margin')
    recovered=[]
    for interruption in ('interrupt','pose','stall','menu'):
        events=case(interruption,'field','aid'+interruption)
        start=one(events,'prior')
        if interruption=='menu':
            drop=one(events,'menu interrupted')
            need(drop['valid'] and drop['grip'] and drop['frames']>0 and drop['old']==drop['current'] and
                 drop['active'] in (1001,1059,1077) and drop['menu'] and drop['pending'] and not drop['held']
                 and not drop['confirmed'],'Missing native workbench pause')
        else:
            drop=one(events,'session interrupted')
            need(not drop['valid'] and drop['frames']>0 and drop['pace']=='free' and
                 (drop['old']!=drop['current'])==(interruption=='interrupt'),'No interruption',interruption)
        original=drop['worldRef']
        checks=[e for e in events if e['label']=='returned to play']
        need(len(checks)==2 and checks[1]['t']-checks[0]['t']>1.5 and
             all(c['original']==original and c['restored']==int(original,16) and not c['exists'] and
                 c['session']==drop['old'] and c['valid'] and not c['pending'] and not c['held'] and
                 not c['confirmed'] and c['count']==c['expected']==start['after']==start['count']+1
                 for c in checks),'Lost, copied or delayed transfer',interruption)
        recovered.append(original)
    need(len(set(recovered))==4,'Expected four independent drops')
    turns=('center','arc','center','look','left')
    for i,route in enumerate(turns):
        key='w'+str(i)
        seq=case(key,'terminal','feature','wheel','aid',route)
        for e in seq:
            if e['label']=='clearance prompt':
                need(e['pending'] and e['prompt'] and not e['held'] and e['remaining']==e['original'],
                     'Premature handoff')
        held=one(seq,'aid equipped')
        need(held['hand']==1 and held['food'] and held['reference'] and held['base']==0x151a1 and
             held['original']==held['remaining']+1,'Wheel did not transfer one bottle')
        if i in (2,4):
            ev=case(key+'-use','field','drink')
            a=one(ev,'drink source')
            empty=one(ev,'empty bottle')
            put=one(ev,'empty stowed')
            need(a['wheel'] and a['reference']==held['reference'] and a['full']==held['original'] and
                 empty['held'] and empty['hand']==1 and put['cleared'] and put['now']==put['was']+1 and
                 put['remaining']==held['remaining']==one(ev,'drink')['remaining'],'Wrong bottle return')
    soda=case('soda','terminal','feature','wheel','soda','center')
    ret=one(soda,'soda return')
    end=one(soda,'release')
    need(ret['base']==0x22103 and ret['initial']-1==ret['remaining']==end['remaining'] and
         ret['hand']==1 and end['hand']==-1,'Incorrect soda release')
    for k,route in [('absent','guardlost'),('missing','missing')]:
        seq=case(k,'terminal','feature','wheel','soda',route)
        if k=='absent':need(one(seq,'open before loss')['wheel']==0,'Wheel never opened')
        hold=one(seq,'protected wheel')
        stop=one(seq,'stopped pickup')
        need(not hold['valid'] and not hold['pending'] and not stop['pending'] and
             hold['hand']==hold['wheel']==stop['wheel']==stop['hand']==-1 and
             stop['count']==hold['count']==hold['original'],'Wheel did not stop on tracking loss')
    for k,route in [('cross','guard'),('cross-b','guardcancel')]:
        seq=case(k,'terminal','feature','wheel','soda',route)
        hold=one(seq,'protected selection')
        need(any(e['label']=='touch target' and e['hand']=='l' for e in seq) and
             hold['pending'] and hold['prompt'] and hold['right'] and not hold['held'] and
             hold['remaining']==hold['original'],'No guarded cross-hand touch')
        if k=='cross':
            held=one(seq,'aid equipped')
            ret=one(seq,'soda return')
            need(held['hand']==1 and held['food'] and held['reference'] and held['base']==0x1519e and
                 ret['base']==0x22103 and hold['original']-1==held['remaining']==ret['remaining'] and
                 one(seq,'release')['hand']==-1,'Cross-hand pickup did not return a single empty')
        else:
            stop=one(seq,'stopped pickup')
            need(stop['hand']==-1 and not stop['pending'] and stop['count']==hold['original'],
                 'Cross-hand cancellation changed inventory')
    _,take,_=entries[prefix+'-away']
    film=OUT/'Pickup-stereo.mp4'
    need(take['capture']['eye']=='stereo' and sha(film)==take['videoSha256'],'Wrong pickup film')
    repeated=[]
    for i in range(4):
        key='l'+str(i)
        seq=case(key,"terminal","feature","wheel","aid","left")
        e=one(seq,'aid equipped')
        need(e['food'] and e['hand']==1 and e['base']==0x151a1 and e['reference'] and
             e['original']==e['remaining']+1,'Lost item on repeated left turn')
        for check in seq:
            if check['label']=='clearance prompt':
                need(check['pending'] and check['prompt'] and not check['held'] and
                     check['remaining']==e['original'],'Premature transfer on left turn')
        repeated.append(e['original'])
    need(len(set(repeated))==1,'Unbalanced stows between attempts')
    _,left,_=entries[prefix+'-l0']
    repeat=OUT/'Pickup-left-turn-stereo.mp4'
    need(left['capture']['eye']=='stereo' and sha(repeat)==left['videoSha256'],'Wrong left-turn film')
    return dict(pid=pid,recovered=recovered,nearCm=distances,shots=len(turns)+len(repeated),sources=sources,video=film.name,
                repeat=dict(file=repeat.name,sha256=left['videoSha256'],count=len(repeated),
                            seconds=round(left['frameCount']/left['capture']['fps'])),
                sha256=take['videoSha256'],seconds=round(take['frameCount']/take['capture']['fps']))


if __name__=='__main__':
    from qa_terminal_report import receipts
    data=pickup_result(receipts()[1])
    print(data["nearCm"],len(data["sources"]),"verified pickup checks")
