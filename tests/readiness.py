"""Build the private handoff from current short receipts, using no previous media by default."""
import argparse
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

import current_set
from installer_loadout import paired_result,check_linked_game
import qa_terminal_report as qa
from qa_terminal_report import ROOT,OUT,RAW,read,need,sha,check_record


def loose_cues(entries):
    """Require the same native object through catch, handoff, stroke and release."""
    results={}
    failed=[]
    clips=[]
    film=OUT/'Wall-cue-stereo.mp4'
    controls={}
    drift={}
    stops={}
    for name,(path,r,ev) in sorted(entries.items()):
        if not ev or ev[0].get('case')!='tour':continue
        args=ev[0].get('args') or []
        if len(args)<2 or args[0]!='loose':continue
        if not check_record(r):
            problem=str(r.get('reply',[]))
            causes=[
                ('Missing visible native cue','The previously used cue no longer had a visible pose.'),
                ('Left grip did not catch','The left glove missed the catch.'),
                ('Insufficient support','The cue moved off line before the next stroke.'),
                ('Cue lost coming back','A fresh, held cue pose could not be confirmed after the stall.'),
                ('Need one deliberate','A new squeeze rearmed the cue but the stroke missed.'),
                ("'tip'",'The handoff lost its cue-tip reading.')]
            stops[name]=next((msg for key,msg in causes if key in problem),'The run stopped before all checks passed.')
            if 'capture' in r and not r.get('frameCount'):stops[name]+=' No final-eye frames were accepted.'
        if args[1] in ('static','empty'):
            if not check_record(r):
                failed.append(name)
                continue
            for e in ev:
                if e['label'] in ('fixed still','fixed after pause'):
                    gap,left_xr,left_grip,left_hand,right_xr,right_grip,right_hand=e['maxima']
                    controls.setdefault(name,dict(stage=e['stage'],receipt=sha(path)))[e['label']]=dict(
                        gapMs=gap,n=e['n'],xrMm=max(left_xr,right_xr),nativeMm=max(left_grip,right_grip),
                        palmMm=max(left_hand,right_hand),
                        samples=[[round(row[0]*1000),*row[6:9]] for row in e['trace']])
            continue
        if args[1] not in ('strike','loss','pause'):continue
        before=next((e for e in ev if e['label']=='held before interruption'),None)
        for e in ev:
            if before and e['label']=='settling':
                import math
                def delta(key):
                    return round(1000*max(math.dist(before[key],s[key]) for s in e['history']),1)
                drift[name]=dict(receipt=sha(path),passed=check_record(r),stage=args[1],elapsed=e['elapsed'],
                                 xrMm=delta('grip'),nativeMm=delta('native'),palmMm=delta('palm'),
                                 lineErrorMm=round(1000*e['maximum'],1),
                                 samples=[[round(s['t']*1000),*[round(1000*math.dist(before[k],s[k]),1)
                                          for k in ('grip','native','palm')]] for s in e['history']])
        if not check_record(r):
            failed.append(name)
            continue
        action=args[1]
        slot=int(args[2]) if len(args)>2 else 0
        def one(label):
            m=[e for e in ev if e['label']==label]
            need(len(m)==1,'Ambiguous prop marker',name,label)
            return m[0]
        origin=one('props on arrival')
        ref=origin['cues'][slot][0]
        need(origin['available'] and len({v[0] for v in origin['cues']})==4 and
             one('grip target')['glove']['candidate']==ref,'Wrong pickup target',name)
        stages=[('left catch',1),('shared grip',3),('takeover',2),('lifted',2),('prior to squeeze',2)]
        if action=='strike':stages+=[('withdrawn',2),('loose stroke',2)]
        else:stages+=[('restored before release',2),('sweep without release',2),('fresh stance',2),
                      ('after fresh stroke',2)]
        stages+=[('prop released',0)]
        prev=0
        for label,held in stages:
            step=one(label)
            need(step['frame']>prev and step['ref']==ref and step['held']==held,'Handoff lost',name,label)
            if held:need(step['shots']==int(label in ('loose stroke','after fresh stroke')),'Early stroke',name)
            prev=step['frame']
        first=one('trigger at rail')
        last=one('native loose impact')
        lift=one('lifted')
        aim=one('prior to squeeze')
        need(first['advanced']>0 and first['usable']=='1' and last['contacts']==first['contacts']+1 and
             last['blocked']=='0' and float(last['lastSpeed'])>0,'Unverified loose contact',name)
        if action!='strike':
            old=one('trigger still held')
            sweep=one('after held sweep')
            again=one('fresh trigger')
            need(old['waiting']==sweep['waiting']=='1' and old['advanced']==sweep['advanced']<again['advanced']
                 and old['contacts']==sweep['contacts']==first['contacts'] and
                 one('sweep without release')['beyond']>.02 and again['usable']=='1','Bridge came back early',name)
            if action=='pause':
                held=one('held frames')
                need(held['seconds']>=1.2 and 0<=held['frames']<=2,'No long pause',name)
            else:
                lost=one('lost bridge grip')
                need(lost['valid'] and not lost['grip'],'No isolated grip loss',name)
        out=one('left table')
        need(out['hp']==out['initial']==origin['health'] and out['active']==0 and
             .75<lift['behind']<1.45 and lift['lateral']<=.065 and aim['error']<.015,'Unsafe grip or exit',name)
        results[name]=dict(receipt=sha(path),pid=r['session']['pid'],ref=ref,slot=slot,action=action,hp=out['hp'],
                           gripMm=round(lift['lateral']*1000,1),aimMm=round(aim['error']*1000,1),
                           speed=float(last['lastSpeed']))
        if (r.get('capture') or {}).get('eye')=='stereo' and film.is_file() and sha(film)==r['videoSha256']:
            clips.append(dict(file=film.name,title='Wall cue handoff · stereo',
                              seconds=round(r['frameCount']/r['capture']['fps'])))
    if {v['action'] for v in results.values()}!={'strike','loss','pause'}:return None
    if {v['slot'] for v in results.values()}!={0,1,2,3}:return None
    need(len({v['ref'] for v in results.values()})==4,'Four distinct props required')
    return dict(trials=results,incomplete=failed,media=clips,stops=stops,controls=controls,drift=drift,
                unstable=any(t['xrMm']<1 and t['palmMm']>20 for t in drift.values()) or
                         any(c['fixed after pause']['xrMm']<1 and c['fixed after pause']['palmMm']>20
                             for c in controls.values()))


def rack_changes(entries):
    """Match menu intent to the actual rack and exit in a single attempt."""
    required={('full',k) for k in ('cancel','back','tab','end','eight','six')}|{('arm','six')}
    clips=[]
    failed=[]
    reviewed={}
    film=OUT/'Rack-change-stereo.mp4'
    for name,(p,r,ev) in sorted(entries.items()):
        if not ev or ev[0].get('case')!='tour':continue
        args=ev[0].get('args') or []
        if args[:1]!=['six']:continue
        view=args[1] if len(args)>1 else 'full'
        action=args[2] if len(args)>2 else 'six'
        if (view,action) not in required:continue
        dismissals=[e for e in ev if e['label']=='discarded request']
        if not check_record(r) or len(dismissals)!=int(action in ('cancel','back','tab')):
            # Exclude ambiguous captures even when the rack was preserved.
            failed.append(name)
            continue
        def one(label):
            chosen=[e for e in ev if e['label']==label]
            need(len(chosen)==1,'Ambiguous rack marker',label,name)
            return chosen[0]
        rack=one('new rack')
        hp=one('six exit')
        prior=rack['generation']
        need(rack['shots']==0 and rack['mode']==1 and len(rack['balls'])==16 and
             hp['initial']==hp['hp']>0 and hp['cues']==hp['before']>0 and
             one('tour left')['active']==0,'Unclean rack boundary',name)
        target=one('confirm target')
        need(target['action']==action and target['opponent']=='practice','Wrong game action',name)
        row={'pid':r['session']['pid'],'receipt':sha(p),'health':hp['hp'],'cues':hp['cues'],'prior':prior}
        start=target['frame']
        if view=='full':
            queued=one('queued on screen')['frame']
            release=one('exit tap')
            closed=one('closed with trigger')
            need(start<queued<release['frame']<=closed['frame'] and not closed['menu'] and
                 release['heldFrames']>=3 and release['ms']>90,'No normal release',name)
            start=closed['frame']
            row['exitMs']=release['ms']
        if action in ('cancel','back','tab'):
            prior_rack=one('original rack retained')
            dismissal=one('discarded request')
            after=one('after cancel')
            need(dismissal['method']==('select' if action=='cancel' else action) and
                 queued<dismissal['frame']<start<after['frame']<=prior_rack['frame'] and
                 after['prior']==after['generation']==prior_rack['generation']==prior and after['active'] and
                 after['shots']==prior_rack['shots']==0,'Rack changed on cancel',name)
            if action=='cancel':
                need(one('canceled on screen')['screen']=='POOL','No cancellation seen',name)
            else:
                dest=one('left pool page')['screen']
                need(dest==dismissal['to'] and dest!='POOL','Did not actually leave Pool',name)
                row['destination']=dest
        elif action=='end':
            end=one('end confirmed')
            need(start<end['frame'] and end['prior']==prior and not end['active'],'Rack survived End',name)
        else:
            fresh=one('fresh rack')
            need(start<=fresh['frame'] and fresh['prior']==prior!=fresh['generation'] and
                 fresh['shots']==0 and fresh['rules']==(2 if action=='six' else 0),'Wrong replacement',name)
            row['next']=fresh['generation']
            if action=='six':
                reds=one('six reds')
                stroke=one('six stroke')
                need(reds['generation']==fresh['generation'] and reds['balls']==list(range(13)) and
                     stroke['frame']>reds['frame'] and stroke['previous']==0 and stroke['shots']==1 and
                     stroke['speed']>0 and stroke['mode'] in ('free','locked') and
                     stroke['hp']==hp['initial'],'Unconfirmed six-red break',name)
                line=[e for e in ev if e['label']=='sight check' and e['clear']]
                if stroke['mode']=='locked':
                    need(line and min(line[-1]['leftMm'],line[-1]['rightMm'])>=120,
                         'Unverified aim clearance',name)
                    row.update(leftMm=line[-1]['leftMm'],rightMm=line[-1]['rightMm'])
                row.update(speed=stroke['speed'],strike=stroke['t'],retries=stroke['retries'])
                if (view=='full' and (r.get('capture') or {}).get('eye')=='stereo' and
                        film.is_file() and sha(film)==r['videoSha256']):
                    clips.append(dict(file=film.name,title='Rack change and break · stereo',
                                      seconds=round(r['frameCount']/r['capture']['fps'])))
        reviewed.setdefault(view+'-'+action,{})[name]=row
    if set(reviewed)!={v+'-'+k for v,k in required}:return None
    need(len(clips)<=1,'Multiple copies of the same rack film')
    return dict(checks=reviewed,incomplete=failed,media=clips)


def pool_task(mode,rec):
    """Corroborate the particular private run, independent of its filename."""
    from pair_sites import sites
    events=rec["observations"]
    players=[v["pid"] for v in rec["clients"]]
    need(rec.get("sharedRack") is True,"Missing shared rack")
    count=check_linked_game(events,players)
    def single(label):
        event,=[v for v in events if v["label"]==label]
        return event
    site=single("requested exchange")["site"]
    row=dict(shots=count,site=site)
    if mode=="away":
        need(site!=1 and count>=3,"Missing away exchange")
        row["venue"]=sites()[site][0].title
    elif mode=="scratch":
        reply=single("shared second shot")
        placed=single("placement before 3")
        resumed=single("continuing shot 3")
        need(count>=3 and reply["inhand"]==1 and single("shared opening shot")["inhand"]==0 and
             single("scratch attempt")["seat"]==players.index(reply["actor"])+1 and
             reply["actor"]!=placed["actor"]==resumed["actor"] and
             placed["balls"][0]!=reply["states"][0],"No observed scratch, placement and resumed shot")
    elif mode=="pool":
        from pair_rematch import validate
        keys=("pool readback","closed rack","early rematch","timer cleared","new rack")
        need([v["label"] for v in events if v["label"] in keys]==list(keys),"Rematch order")
        validate(*(single(k)["players"] for k in keys[:-1]),single(keys[-1]))
    elif mode=="coop":
        row["rejoin"]=rec.get("reconnected") is True
    else:raise ValueError(mode)
    return row


def collect():
    build=current_set.build()
    need(json.loads(json.dumps(build))==read(current_set.DEST),'Republish the current input set')
    pack=build['packages']
    base=pack['archive']['sha256']
    mo=read(ROOT/'outputs/FC-1.3.1-Review/mo2-receipt.json')
    routes=mo['tests']
    need(mo['archive']==base and set(routes)==set('quick limited poolonly extended custom optional guide bundles preview all'.split()),'MO2 routes')
    need(all(not row['missing'] and not row['extra'] and not row['changed'] and row['files']>0 and
         row['pages'] in (1,7,8) and row['previews'] for row in routes.values()),'MO2 copy mismatch')
    out=dict(version=1,loadout=sha(current_set.DEST),packages=pack,counts=dict(mo=len(routes),
             quick=routes['quick']['files'],expanded=routes['extended']['files'],custom=routes['all']['files']),
             total=len(qa.ITEMS),session={},media=[],results=None)
    from stereo_stroke import verified_excerpt
    excerpt=verified_excerpt(base)
    if excerpt:
        out['scratchExcerpt']=excerpt
        out['media'].append(dict(file=excerpt['file'],title='Scratch and replacement · stereo · simulator experiment',
                                 seconds=round(excerpt['frames']/excerpt['fps'],2)))
    if (OUT/'Local.html').is_file() and (OUT/'Local-match.json').is_file():
        from local_playtest_kit import RECEIPT, KIT
        from local_start import render as install_page
        receipt=read(RECEIPT)
        match=read(OUT/'Local-match.json')
        if receipt.get('loadout')==out['loadout']:
            need(receipt['inputs']==pack and receipt['sha256']==sha(KIT)
                 and (OUT/'Local.html').read_text(encoding='utf-8')==install_page(receipt,match),
                 'Refresh local install page for this private kit')
            out['local']=dict(archive=receipt['sha256'],members=receipt['members'],source=match['source'])
    hovers=[v for r in routes.values() for v in r.get('hover',[])]
    if hovers:
        need(all(r.get('hover') for r in routes.values()) and
             all(0<=v['error']<4.0 and v['heading'] and v['image'] for v in hovers),'Incomplete MO2 preview review')
        out['counts'].update(illustrations=len({v['image'] for v in hovers}),previewChecks=len(hovers))
    arms=OUT/'Reach.json'
    if arms.exists() and read(arms)['retest']['archive']==base:
        report=read(arms)
        for key in ('earlier','retest','extended'):
            if key not in report:continue
            row=report[key]
            file=RAW/(row['test']+'.diag.json')
            need(file.resolve()==file and sha(file)==row['receipt'] and
                 check_record(read(file))==(key!='earlier'),'Reach evidence changed')
            if key!='earlier':need(row['archive']==base,'Mixed arm measurements')
        for key in ('tracking','ride'):
            if key not in report:continue
            row=report[key]
            need(row['archive']==base and len(row['evidence'])==2,'Different arm recovery run')
            for label,h in row['evidence'].items():
                p=RAW/(label+'.diag.json')
                need(p.resolve()==p and sha(p)==h and check_record(read(p)),'Missing hand poses')
        out['reach']={k:{a:r[a] for a in ('peakMM','seconds','peakCm') if a in r} for k,r in report.items()}
        if 'road' in report:
            from shoulder_report import road_trip
            row=report['road']
            names=list(row['evidence'])
            need(names[0]==next(iter(report['ride']['evidence'])) and
                 names[3]==list(report['ride']['evidence'])[1] and
                 road_trip(names,report['ride']['pid'])==row,'Different motorcycle calibration')
            out['bikeContact']={k:row[k] for k in ('sampleCount','palmMM','palmSamples','peakCm','samples')}
            film=read(RAW/(names[1]+'.check.json'))
            out['media'].append(dict(file=row['video'],title='Standard bike · stereo',
                                     seconds=round(film['frameCount']/film['capture']['fps'])))
    live=dict(archive=base,hostSha=qa.HOST['hostSha'],tour=pack['powered']['sha256'])
    for mode in ('coop','modules','truck','motorcycle','pool','away','scratch'):
        key={'pool':'pool-rematch','away':'pool-away','scratch':'pool-scratch'}.get(mode,mode)
        path=RAW/f'pair-{key}.json'
        if not path.exists():continue
        rec=read(path)
        if rec.get('archive')!=base or rec.get('tour')!=live['tour']:continue
        row=out['session'][mode]=dict(receipt=sha(path),connected=bool(rec.get('connected')),valid=False)
        selection=live|({'bikes':pack['bikeRecipe']['sha256']} if mode=='motorcycle' else {})
        try:
            if not paired_result(ROOT,rec,selection,'pool' if mode in ('away','scratch') else mode):continue
            if mode in ('coop','pool','away','scratch'):
                row.update(pool_task(mode,rec))
                if mode=='coop' and row.get('shots'):
                    from pair_inventory import verify
                    row['inventory']=verify(rec['observations'],[v['pid'] for v in rec['clients']])
            if mode=='modules':
                from pair_local import verify as check_inputs
                row['inputs']=check_inputs(rec['observations'],[v['pid'] for v in rec['clients']])
            if mode=='pool':row['returnShot']=bool(rec.get('returnTrial') and rec.get('reconnected'))
            row['cleanExitCount']=len(rec.get('cleanExits',[]))
            row['valid']=True
        except (ValueError,KeyError,TypeError,RuntimeError):pass
    failures=RAW/'pair-rechecks.json'
    if failures.exists():
        out['interruptions']=[v for v in read(failures) if
                              v['build']==base and v['host']==live['hostSha'] and v['tour']==live['tour']]
    pair=out['session'].get('coop',{})
    linked=OUT/'Shared-table.json'
    if pair.get('valid') and linked.exists():
        clip=read(linked)
        source=RAW/'pair-coop-film.json'
        if source.exists() and clip['test']==sha(source) and clip['versions']==live:
            filmed=read(source)
            need(paired_result(ROOT,filmed,live,'coop') and filmed.get('sharedRack') and filmed.get('reconnected'),
                 'Unverified film session')
            from pair_inventory import verify as check_inventory
            out['filmedExchange']=check_inventory(filmed['observations'],[v['pid'] for v in filmed['clients']])
            file=OUT/'Shared-table.mp4'
            need(sha(file)==clip['sha256'],'Different two-player film')
            out['media'].append(dict(file=file.name,title='Pool from both seats',seconds=round(clip['frames']/clip['frameRate'])))
            timings=OUT/'Shared-timing.json'
            if timings.is_file():
                t=read(timings)
                if t['film']==clip['sha256'] and t['test']==clip['test']:
                    need(len(t['shots'])==len(clip['clips']) and t['frameRate']==clip['frameRate'],'Timing scope')
                    out['onsets']=[r['delayMs'] for r in t['shots']]
    progress=RAW/'terminal-current/progress.json'
    probe=RAW/'guard-away.check.json'
    pv=OUT/'PoolVR.json'
    racks=OUT/'Rack-change-stereo.mp4'
    if (progress.exists() or racks.exists() or (OUT/'Wall-cue-stereo.mp4').exists() or (probe.exists() and read(probe)['session']['archive']==base)
            or (pv.exists() and read(pv).get('build',{}).get('archive')==base)):
        wanted,entries=qa.receipts()
        props=loose_cues(entries)
        if props:
            out['wall']=props
            out['media'].extend(props['media'])
        if racks.is_file():
            changes=rack_changes(entries)
            if changes:
                out['racks']=changes
                out['media'].extend(changes['media'])
        if all(k in entries for k in ('guard-soda','guard-miss','guard-away','guard-cross-b','guard-missing',
                                       'guard-l3','guard-interrupt','guard-pose','guard-stall','guard-grip','guard-menu')):
            from aid_report import pickup_result
            row=out['pickup']=pickup_result(entries)
            out['media'].append(dict(file=row['video'],title='Holster and bottle · stereo',seconds=row['seconds']))
            out['media'].append(dict(file=row['repeat']['file'],title='Left turn and pickup · stereo',
                                     seconds=row['repeat']['seconds']))
        if pv.is_file() and read(pv)['build']==wanted:
            from pool_comparison import recheck
            out['poolVR']=recheck(read(pv),wanted,entries)
            for key,name,title in [('sight-square','Cue-clearance-stereo','Rail stroke · stereo'),
                                   ('line-haptics','Cue-room-stereo','Wider stance and relock · stereo'),
                                   ('short-bridge19','Short-bridge-stereo','Short bridge · stereo'),
                                   ('long-bridge19','Long-bridge-stereo','Long bridge · stereo')]:
                if key not in entries:continue
                _,r,_=entries[key]
                film=OUT/(name+'.mp4')
                if (check_record(r) and (r.get('capture') or {}).get('eye')=='stereo'
                        and film.is_file() and sha(film)==r['videoSha256']):
                    out['media'].append(dict(file=film.name,title=title,
                                             seconds=round(r['frameCount']/r['capture']['fps'])))
    if progress.exists():
        sheet,actions=qa.ledger(entries)
        complete=OUT/'Results.json'
        out['results']={v:sheet.count(k) for k,v in qa.LABELS.items()}
        if complete.exists() and read(complete).get('build')==wanted and read(complete)['sheet']==sheet:
            need(len(actions)==len(sheet)==len(qa.ITEMS) and '.' not in sheet,'Incomplete reader')
            qa.table(sheet,actions,entries)
            out['report']=sha(complete)
        # A batch is ready once every mark has notes and a filmed press.
        if actions and not out.get('report') and (RAW/'observations.json').exists():
            if set(map(int,read(RAW/'observations.json')))==set(actions):
                from qa_key_clips import index
                rows,sources=qa.table(sheet,actions,entries,partial=True)
                qa.attach_footage(sources,entries,OUT)
                out['reader']=[]
                for row in sorted(rows,key=lambda r:(r['section'],r['part'])):
                    n=row['number']-1
                    last=actions[n][-1]
                    film=index(n,last,entries)
                    clips=[sources[e['receipt']] for e in row['evidence'] if sources[e['receipt']].get('footage')]
                    out['reader'].append(dict(number=n+1,group=row['group'],title=row['title'],verdict=row['verdict'],
                        note=row['note'],hand=last['hand'],method=last['method'],inputDelta=last['inputDelta'],
                        haptic=last['hapticMs'],button=film,withdrawal=last["withdrawalPulses"],
                        clips=[dict(file=c['footage'],sha256=c['videoSha256'],eye=c['eye']) for c in clips]))
    return out

def describe(d):
    c=d['counts']
    art=(f" Matched {c['illustrations']} illustrations across {c['previewChecks']} preview checks." if 'illustrations' in c else '')
    yield ('MO2 installer','Checked',f"{c['mo']} selections with fixture masters. Quick copied {c['quick']} files, Expanded {c['expanded']}, full Custom {c['custom']}. No file differences."+art,
           '../FC-1.3.1-Review/mo2-receipt.json')
    arms=d.get('reach',{})
    if 'retest' in arms:
        desc=f"Peak drift on the short route fell from {arms['earlier']['peakMM']:.1f} mm to {arms['retest']['peakMM']:.1f} mm."
        if 'extended' in arms:
            desc+=f" The full stack measured {arms['extended']['peakMM']:.1f} mm."
        if 'ride' in arms:desc+=f" Post-ride palm gap peaked at {arms['ride']['peakCm']:.1f} cm."
        yield ('Arm tracking','Checked' if 'ride' in arms else 'Partial',desc,'Reach.html')
    if 'bikeContact' in d:
        r=d['bikeContact']
        yield ('Motorcycle grip','Checked',
               f"Both turns and braking. The largest gap at the bars was {max(r['palmMM']):.1f} mm in {sum(r['palmSamples'])} readings. "
               f"{r['samples']} more on-foot poses passed after reloading outdoors.",'Reach.html')
    if 'pickup' in d:
        row=d['pickup']
        yield ('Aid wheel','Checked',
               f"{row['shots']} Scotch selections and two sodas, including five left turns and a left-hand touch. B, timeout and tracking loss preserved the stack. All {len(row['recovered'])} transfer interruptions returned the original item. Both Scotch empties stowed once.",
               row['video'])
    if 'wall' in d:
        row=d['wall']
        url='Wall-cues.html'
        issue=''
        if row['drift']:
            worst=max(row['drift'].values(),key=lambda d:d['palmMm'])
            issue=(f" Peak hand movement after interruption was {worst['palmMm']:.0f} mm "
                   f"with {worst['xrMm']:.0f} mm of controller travel in that trial.")
        yield ('Wall cues','Hold' if row['incomplete'] or row['unstable'] else 'Checked',
               'All four cues made a shot after a left-to-right handoff. '
               'Loss of grip tracking and a long pause both required a fresh squeeze. '
               f"{len(row['incomplete'])} incomplete attempts.{issue}",url)
    if 'racks' in d:
        row=d['racks']
        url=row['media'][0]['file'] if row['media'] else ''
        yield ('Pip-Boy rack changes','Checked',
               'Selecting again, Back and changing pages each kept the rack. End closed it. Eight-ball restarted with 16 balls. '
               'Full and wrist menus each started a 13-ball six-red rack with one physical shot. '
               f"{len(row['incomplete'])} interrupted or ambiguous attempts are recorded separately.",url)
    if 'poolVR' in d:
        row=d['poolVR']
        yield ('PoolVR speed comparison','Checked' if row['accepted'] else 'Hold',
               f"{row['scripts']} live script shots. {row['total']} hits in {row['attempts']} attempts. "
               f"At the recorded frames, {row['within']} of {row['total']} launches were within 5%. "
               + (f"The largest difference was {row['error']:.2f}%. " if row['error'] is not None else "No original-frame contacts. ")
               + f"With speed measured at first contact, {row['verdicts']['retimed']['within']} of {row['total']} were within 5%.",'PoolVR.html')
    result=d.get('results')
    desc='Run the reader with the current add-ons. Check each task before pressing a key.'
    if result:desc=' · '.join(f'{result[k]} {k.lower()}' for k in ('Pass','Flag','Skipped','Open'))
    yield ('RobCo QA Terminal','Hold' if result and result['Flag'] else
           'Checked' if result and result['Pass']==d['total'] and d.get('report') else 'Open',desc,
           'Field-report.html' if d.get('report') else '')
    for mode,name in [('coop','Settled racks'),('pool','New shared rack'),('scratch','Scratch and placement'),
                      ('away','Second venue'),('modules','Independent controls'),('truck','Multiplayer truck'),('motorcycle','Multiplayer bike')]:
        r=d['session'].get(mode,{})
        if not r:
            yield (name,'Open','No result yet for this selection.','')
            continue
        if mode=='coop':
            desc='Both players connected. ' if r['connected'] else 'Connection unconfirmed. '
            desc+=(f"{r['shots']} shots with matching states for all 16 balls. " if r.get('shots') else 'A two-way exchange remains unconfirmed. ')
            desc+='Rejoin verified in this run.' if r.get('rejoin') else 'Rejoin unconfirmed.'
            if r.get('inventory'):
                desc+=f" Both players kept their caps, house cues and {r['inventory']['rewards']} prize records."
            passed=r['valid'] and r.get('rejoin') and bool(r.get('inventory'))
        else:
            passed=r['valid']
            desc='Still needs a matching two-client result.'
            if passed:
                if mode=='pool':
                    desc='The game refused an early rematch. Both clients saw the new rack and its first shot after the cooldown.'
                    if r.get('returnShot'):desc+=' The guest rejoined before the new break.'
                elif mode=='scratch':desc='The second shot scratched. Both clients agreed on the new cue ball position and the next shot.'
                elif mode=='away':desc=f"{r['shots']} shots at {r['venue']}. All 16 balls matched on both clients."
                elif mode=='modules':
                    desc='Opposite grips, lamp toggles and two different wheels on each client. Closing one left the other open.'
                else:desc='Both clients measured the same vehicle in motion.'
        yield (name,'Checked' if passed else 'Hold',desc,'')
    if d.get('interruptions'):
        yield ('Connection stability','Hold',
               f"{len(d['interruptions'])} interrupted attempts. See the session notes for the failing stage.",
               'Readiness.json')
    if d.get('onsets'):
        gaps=', '.join(f"{v/1000:.2f}" for v in d['onsets'])
        yield ('Spectator timing','Hold',
               f"The white ball moved {gaps} seconds later on the other player’s screen. These are differences between recorded views.",
               'Shared-timing.json')
    if d.get('filmedExchange'):
        yield ('Remote cue pose','Hold',
               'Both right eyes show the rack. The spectator still needs a clear view of the shooter’s cue lined up with the ball.',
               'Shared-table.mp4')

def reader_rows(data):
    """Review a finished batch without showing an old final video or score."""
    if not data.get('reader'):return ''
    groups={}
    names={'trigger':'trigger','index':'simulated index tip','poke':'controller tip'}
    for row in data['reader']:
        source=names[row['method']]
        verdict=row['verdict']
        grade='Checked' if verdict=='Pass' else 'Hold'
        clips=[f'<a href="{quote(c["file"])}">{escape(c["file"][:-4].replace("-"," "))}</a>' for c in row['clips']]
        press=f'<a href="{quote(row["button"]["file"])}">Terminal press</a>'
        groups.setdefault(row['group'],[]).append(
            f'<article><strong>{row["number"]:02d} · {escape(row["title"])}</strong> '
            f'<b class="{grade}">{escape(verdict)}</b><p>{escape(row["note"])}</p>'
            f'<small>{row["hand"].capitalize()} {source} · {row["haptic"]} ms acknowledgement · later pulses {row["withdrawal"]}</small>'
            f'<p class="paths">{" · ".join([press]+clips)}</p></article>')
    items=''.join(f'<details><summary>{escape(group)} <code>{len(tests)}</code></summary>{"".join(tests)}</details>'
                  for group,tests in groups.items())
    return (f'<h2 id="reader">RobCo QA Terminal · {len(data["reader"])}/{data["total"]}</h2>'
            '<p>Open a round for its recorded marks and available gameplay clips. '
            'The final restart check is still pending.</p><div class="rounds">'+items+'</div>')


def render(d):
    cards=[]
    for name,grade,description,url in describe(d):
        title=escape(name)
        if url:title=f'<a href="{escape(url)}">{title} ↗</a>'
        cards.append(f'<section><div><h3>{title}</h3><b class="{grade}">{grade}</b></div><p>{escape(description)}</p></section>')
    stack=''
    for name,key in [('Terminal installer','archive'),('Powered Tour','powered'),('RobCo Filthy QA Terminal','reader')]:
        p=d['packages'][key]
        href=quote('../'+p['file'].removeprefix('outputs/'))
        stack+=f'<li><a href="{href}">{name}</a><code>{p["sha256"][:12]}</code></li>'
    media=''.join(f'<li><a href="{quote(m["file"])}">{escape(m["title"])}</a><code>{m["seconds"]} s</code></li>' for m in d['media'])
    media=f'<h2>Watch the tests</h2><ul>{media}</ul>' if media else ''
    if d.get('scratchExcerpt'):
        media+=('<p>The stereo excerpt begins after setup. It uses a test version of the simulator '
                'with extra rendering above and below the view. The original motion and both eyes are intact. '
                'It does not count as a headset or release test. <a href="Scratch-stereo.json">Timing and inputs</a></p>')
    local=''
    if d.get('local'):
        local=('<p class="local"><a href="Local.html"><strong>Get the complete local kit ↗</strong></a> '
               '· One private MO2 install with Powered Tour, motorcycles and the QA terminal. '
               'Keep it on this PC.</p>')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Filthy Casuals • Private playtest</title>
<style>
:root{{--bg:#0c1d1b;--card:#132d28;--rule:#355249;--white:#edf0db;--lit:#b7f2aa;--amber:#ffcd81}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--white);font:17px/1.52 system-ui}}
main{{max-width:1090px;padding:36px 5vw 60px;margin:auto}}
header{{border-top:7px solid var(--amber);padding:21px 0 10px}}
header div,section div,li{{display:flex;align-items:baseline;justify-content:space-between;gap:.6em;flex-wrap:wrap}}
.mono,b,small,code{{font:600 14px/1.5 Consolas,monospace;letter-spacing:.04em}}
.mono,b{{text-transform:uppercase;color:var(--amber)}}
.mono span:nth-child(1){{letter-spacing:.14em}}
h1,h2,h3,p{{margin:0}}h1{{font-size:clamp(40px,7vw,78px);line-height:1.04;letter-spacing:-.045em;margin:.43em 0 .28em}}
h2{{font-size:clamp(26px,4vw,37px);letter-spacing:-.03em;margin:1.15em 0 .52em}}
h3{{line-height:1.2;font-size:20px}}p{{max-width:720px;color:#c3d5c7}}
a,.Checked{{color:var(--lit)}}a{{text-underline-offset:.21em;text-decoration-thickness:1px}}
a:hover,a:focus{{color:var(--white)}}.Hold{{color:#ffab8c}}.Open{{color:#bed1c8}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(345px,100%),1fr));gap:10px}}
section{{padding:19px 21px 21px;background:var(--card);border:1px solid var(--rule);border-radius:6px}}
section p{{font-size:16px;margin-top:10px}}ul{{padding:0;margin:8px 0 14px;list-style:none}}
li{{border-bottom:1px solid var(--rule);padding:12px 0}}code{{color:#a6beb6}}footer{{margin-top:32px;border-top:1px solid var(--rule);padding:23px 0}}
.comfort{{margin:16px 0 22px;padding:4px 18px 6px;background:var(--card);border:1px solid var(--rule);border-left:4px solid var(--amber)}}
.comfort p{{margin:.4rem 0 1rem;max-width:66ch}}
.rounds{{margin-top:1em}}details{{border-top:1px solid var(--rule)}}summary{{padding:12px 3px;cursor:pointer;color:var(--lit);font-weight:600}}
summary code{{float:right}}article{{padding:16px 20px;background:var(--card);margin:0 0 9px;overflow-wrap:anywhere}}
article p{{margin-top:6px}}article small{{display:block;color:var(--amber);margin:10px 0}}.paths a{{display:inline-block;padding:3px 0}}
summary:focus-visible,a:focus-visible{{outline:2px solid var(--amber);outline-offset:4px}}
.local{{border-left:3px solid var(--amber);padding:14px 18px;background:var(--card);margin-top:18px}}
@media(max-width:500px){{main{{padding-top:20px}}h1{{line-height:1.1}}section{{padding:16px}}}}
</style></head><body><main>
<header><div class="mono"><span>Filthy Casuals</span><span>TTWVR 1.3.1 &nbsp; / &nbsp; XR SIM</span></div>
<h1>Private playtest</h1>
<p>Results for build <code>{d['packages']['archive']['sha256'][:10]}</code> on the local simulator. Test saves and settings are isolated from your own. Check the open items before relying on a module in your headset.</p></header>
{local}
<details id="comfort" class="comfort">
<summary>Short headset check · about 10–15 minutes</summary>
<p>Use this once the build is cleared for a headset trial. Start on a spare save near the Prospector Saloon with both hands free. The estimate covers play time after loading. The simulator keeps a separate sheet.</p>
<p><b>1 · Hands and menus</b><br>Bring the controllers together at your chest and hold both grips for a second. Release, grab a side rail and park the terminal where you can read it with both eyes. Press DOWN once and lift your finger. Try UP with the trigger. Check the angle and the two taps. STOW the terminal.</p>
<p><b>2 · Wrist and light</b><br>Keep your wrist straight. Bring your right hand near the bezel, hold right trigger and tap right grip to FILTHY. Release the trigger. Try X, then move the beam from glove to head. Look around. Hold right trigger and tap right grip back to a stock page before lowering your arm.</p>
<p><b>3 · One practice shot</b><br>Inside the Prospector, select Practice and use the equipped house cue. Rest your front hand, steer at half left trigger and lock at full pull. Try one gentle stroke. Feel for a lock tap and a second tap on contact. Check that the two hands line up without a bent wrist.</p>
<p><b>4 · Movement</b><br>Outside on clear ground, turn both ways and stop. If a tested vehicle is ready on level ground, sit, steer gently, brake to a stop and get out. Check eye height, hand reach and whether the horizon stays steady. Leave this step open if no vehicle is ready.</p>
<p>Stop at any uncomfortable flash or unexpected motion. Recall the terminal, use the stick to find the group and PARTS for the individual task. FLAG a problem, then release the key. Leave untried tasks open. Only choose PASS when you have done the full task on that card.</p>
</details>
{reader_rows(d)}
{media}
<h2>Test results</h2><div class="grid">{''.join(cards)}</div>
<h2>Test setup</h2>
<p>Use a separate MO2 profile with TTWVR 1.3.1 and its required mods. Select full Custom to test every module. Powered contains the standard Tour. Enable only one Tour.</p>
<p>For a smaller install, Quick Start includes the aid wheel. Automatic drinking needs Expanded or the <strong>Eat and drink by hand</strong> option in Custom.</p>
<ul>{stack}</ul>
<p>Motorcycles require the local 8b models. Generate that overlay with <a href="../../tools/roadside_bikes.py">the import script</a>. Keep the locally generated models private.</p>
<h2>Using the terminal</h2>
<p>The short check above covers comfort. The full reader has 41 tasks. Select a group and press PARTS to open a task. STOW keeps the marks. Use the results below for the repeated tests, including rewards and multiplayer.</p>
<footer><p><a href="Loadout.json">Build hashes and plugin order</a> &nbsp; · &nbsp; <a href="../../docs/QA-131.md">Test instructions</a> &nbsp; · &nbsp; <a href="Readiness.json">Results</a></p>
<p>Physical headset, flat-screen play and public distribution remain unverified. These results apply to the actions shown. They do not certify general multiplayer compatibility or clean shutdown.</p></footer>
</main></body></html>"""


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    data=collect()
    print([(n,v) for n,v,_,_ in describe(data)])
    files=[('Readiness.json',json.dumps(data,indent=2)),('Start.html',render(data))]
    if 'wall' in data:
        from loose_report import render_wall
        files.append(('Wall-cues.html',render_wall(data)))
    if 'poolVR' in data:
        from pool_brief import page
        files.append(('PoolVR.html',page(read(OUT/'PoolVR.json'),data['poolVR'])))
    for name,body in files:
        dest=OUT/name
        need(dest.resolve()==dest,'Linked report')
        if name.endswith('.html'):
            from video_links import update
            body=update(dest,body)
        if args.publish:dest.write_text(body,encoding='utf-8')


if __name__=='__main__':main()
