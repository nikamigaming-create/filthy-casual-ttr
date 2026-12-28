"""Compare a failed baseline with fresh checks on the exact installed selection."""
import argparse
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile

from qa_terminal_report import ROOT,OUT,RAW,HOST,read,sha,need,check_record
from installer_release import verify_session,PACKAGE
import hashlib


def collect(label,current,extended=False):
    need(re.fullmatch('[a-z0-9-]+',label),'Unsafe label')
    p=RAW/(label+'.diag.json')
    need(p.resolve()==p,'Linked receipt')
    data=read(p)
    r=data['session']
    ev=data['markers']
    need(all(r.get(k)==v for k,v in HOST.items()),'Unsupported game')
    need(ev[0]['case']=='field' and ev[0]['pid']==r['pid'] and ev[0]['label']=='begin' and
         ev[0]['args']==['riglong' if extended else 'rigroad'],'Wrong test')
    need(all(a['t']<=b['t'] and a['frame']<=b['frame'] for a,b in zip(ev,ev[1:])),'Stale frame')
    rows=[e for e in ev if e['label']=='collars']
    need(len(rows)==(35 if extended else 10) and rows[0]['phase']=='start' and
         rows[1]['phase']=='ready' and all(e['local']==0 for e in rows[1:]) and
         [e['index']for e in rows[1:]]==list(range(len(rows)-1)) and
         rows[-1]['t']-rows[1]['t']>=(240 if extended else 60),'Need exterior samples')
    need(all(len(r['length'])==2 and all(math.isfinite(v) and v>0 for v in r['length'])for r in rows),'Bad offsets')
    delta=[max(abs(e['length'][i]-rows[0]['length'][i]) for e in rows) for i in (0,1)]
    if not extended:
        need(r['route']=='custom' and r['choices']=='FilthyMenu' and not r.get('plugins') and
             set(r['modules'])=={'filthycasualnativesettings.dll','seatedcontrols.dll','seatedinput.dll',
                                 'ttwvr.dll','bvr_xrsim32.dll'} and rows[0]['local']==1,'Not the isolated menu profile')
    if current:
        if extended:
            from addon_evidence import current as addon
            _,entries,_=addon()
            need(label in entries and entries[label][0]==p,'Different add-on stack')
        else:
            with ZipFile(PACKAGE)as z:
                dlls={(n.split('/')[-1].lower(),hashlib.sha256(z.read(n)).hexdigest())
                      for n in z.namelist() if n.lower().endswith('.dll')}
            verify_session(r,sha(PACKAGE),dlls)
        need(check_record(data) and ev[-1]['label']=='complete' and max(delta)<.65 and
             all(e['fit']['measured'] and e['fit']['stage']==31 and e['fit']['postCount']>0 and
                 e['fit']['rejected']==0 and 0<=e['fit']['residual']<.02 for e in rows) and
             all(a['fit']['samples']<b['fit']['samples'] and a['fit']['postCount']<b['fit']['postCount'] and
                 a['fit']['corrections']<=b['fit']['corrections'] for a,b in zip(rows,rows[1:])) and
             rows[-1]['fit']['corrections']>rows[1]['fit']['corrections'],'Unverified correction')
    else:
        need(not check_record(data) and r['archive']!=sha(PACKAGE) and max(delta)>1,'Not a failing baseline')
    return dict(archive=r['archive'],session=r['pid'],receipt=sha(p),test=label,
        seconds=round(rows[-1]['t']-rows[0]['t'],1),delta=[round(v,4) for v in delta],
        peakMM=round(max(delta)*1000/69.99125,2),passed=bool(current),
        samples=[dict(index=i,seconds=round(e['t']-rows[0]['t'],2),length=e['length'],frame=e['frame'],
                      changes=(e.get('fit') or {}).get('corrections',0)) for i,e in enumerate(rows)])


def suspension(guards,idle,parked=False):
    """Require fresh post-resume or post-dismount palms from the very same game."""
    from addon_evidence import current
    from qa_terminal_motion import validate_reach
    _,entries,_=current()
    p,log,steps=entries[guards]
    q,result,ev=entries[idle]
    pid=log['session']['pid']
    need(check_record(log) and check_record(result) and pid==result['session']['pid'] and
         steps[0]['args']==['rigpark' if parked else 'rigrecover'] and
         ev[0]['args'][:3]==['feature','motion','neutral_test'] and steps[-1]['frame']<ev[0]['frame'],
         'Different sessions or invalid order')
    events=[v for v in steps if v['label']=='arm suspension']
    need([v['phase'] for v in events]==['start','suspend','wait']+([] if parked else ['resume','steady']),
         'Wrong suspension sequence')
    a,b=events[1:3]
    gap=b['t']-a['t']
    need(gap>=(2.5 if parked else 22) and a['frame']<b['frame'] and a['fit']==b['fit'] and
         a['hands']==b['hands']==[parked,parked],'Unconfirmed suspension')
    if parked:
        need(len({e['bike']['ref'] for e in events})==1 and a['bike']['model'],'Unconfirmed ride')
    else:
        for i in (3,4):
            e=events[i]
            need(all(e['hands']) and e['fit']['stage']==31 and
                 e['fit']['postCount']>events[i-1]['fit']['postCount'],'Unconfirmed recovery')
    samples=[e for e in ev if e['label'].startswith('neutral ')]
    fits=[events[-1]['fit'],*(v['fit'] for v in samples)]
    need(all(d['stage']==31 and d['measured'] and d['ready'] and d['rejected']==0 and
             0<=d['residual']<.02 and d['postCount']>c['postCount'] and d['samples']>c['samples']
             for c,d in zip(fits,fits[1:])),'No fresh on-foot arm correction samples')
    res=validate_reach(samples)
    need(len(samples)==int(ev[0]['args'][-1])*3 and all(v['frame']>u['frame'] for u,v in zip(samples,samples[1:])),
         'Incomplete hand samples')
    recorded,=[e for e in ev if e['label']=='arm stability']
    need(all(recorded[k]==v for k,v in res.items()),'Different palm measurements')
    return dict(archive=log['session']['archive'],pid=pid,seconds=round(gap,1),
                evidence={guards:sha(p),idle:sha(q)},resumedPosts=fits[-1]['postCount']-fits[0]['postCount'],
                rejected=fits[-1]['rejected'],**res)


def road_trip(labels,pid):
    from addon_evidence import current
    from qa_terminal_motion import validate_reach
    _,entries,_=current()
    evidence={}
    cursor=-1
    receipts=[]
    for key,args in zip(labels,[['rigpark'],['motorcycle','upright'],['motorcycle','exit'],
                       ['feature','motion','neutral_test','3'],['rigcold'],['rigstand'],
                       ['feature','motion','neutral_test','3']],strict=True):
        path,data,ev=entries[key]
        need(check_record(data) and data['session']['pid']==pid and ev[0]['args']==args and
             cursor<ev[0]['frame']<ev[-1]['frame'],'Road trip sequence',key)
        cursor=ev[-1]['frame']
        evidence[key]=sha(path)
        receipts.append(ev)
    mounted,ride,_,dismount,cold,stand,foot=receipts
    bike=format(mounted[1]['bike']['ref'],'08X')
    take=entries[labels[1]][1]
    video='Road-test-stereo.mp4'
    need(take['capture']['eye']=='stereo' and sha(OUT/video)==take['videoSha256'],'Check stereo footage')
    end,=[ev for ev in ride if ev['label']=='corner result']
    seat,=[ev for ev in ride if ev['label']=='rider contact']
    need(seat['observations']==len(seat['fitMM'])>=25 and all(len(v)==3 for v in seat['fitMM'])
         and all(0<=d<8 for v in seat['fitMM'] for d in v) and seat['tracked'] and
         end['ref']==bike and end['upright'] and len(end['palmSamples'])==len(end['palmMM'])==2
         and min(end['palmSamples'])>=25 and all(0<=d<8 for d in end['palmMM']) and
         end['hp'][0]==end['hp'][1] and end['fuel'][0]>end['fuel'][1] and
         end['degrees'][0]<-1.2 and end['degrees'][1]>1.2,'Handlebar or rider check failed')
    prior,=[e for e in cold if e['label']=='outdoor save']
    restore=[e for e in cold if e['label']=='outdoor reload']
    need(len(restore)==3 and [e['iteration'] for e in restore]==[0,1,2] and
         abs(prior['hour']-prior['changed'])>2 and
         all(abs((e['hour']-prior['hour']+12)%24-12)<1 for e in restore) and
         next(e['fit']['postCount'] for e in reversed(dismount) if 'fit' in e)<prior['fit']['postCount']
         and 0<restore[0]['fit']['postCount']<prior['fit']['postCount'],'No calibration reset')
    collars=[e for e in stand if e['label']=='collars']
    neutral=[e for e in foot if e['label'].startswith('neutral ')]
    need(len(collars)==6 and len(neutral)==9 and all(e['local']==0 for e in collars),'Check exterior')
    fits=[e['fit'] for e in restore+collars+neutral]
    need(all(x['measured'] and x['ready'] and x['stage']==31 and x['rejected']==0 and
             0<=x['residual']<.02 for x in fits) and
         all(x['postCount']<y['postCount'] and x['samples']<y['samples'] for x,y in zip(fits,fits[1:])),
         'Unconfirmed recalibration')
    return dict(evidence=evidence,video=video,sha256=take['videoSha256'],pid=pid,
                before=prior['fit']['postCount'],after=[fits[0]['postCount'],fits[-1]['postCount']],
                saddleAndPegsMM=seat['hipAndBootMM'],sampleCount=seat['observations'],
                palmMM=end['palmMM'],palmSamples=end['palmSamples'],health=end['hp'],fuel=end['fuel'],
                **validate_reach(neutral))


def summary(report):
    info=''
    if 'extended' in report:
        row=report['extended']
        info+=f"<p>With the full private set loaded, the peak change was <b>{row['peakMM']:.1f} mm</b> over {row['seconds']:.0f} seconds and {len(row['samples'])} readings.</p>"
    for key,title in [('tracking','Both controllers lost tracking'),('ride','Seated on a motorcycle')]:
        if key not in report:continue
        r=report[key]
        info+=(f"<h3>{title}</h3><p>The on-foot correction paused for {r['seconds']:.1f} seconds. "
               f"Afterwards, the largest palm-to-grip gap was <b>{r['peakCm']:.2f} cm</b> over {r['samples']} poses. "
               f"Shoulder width ranged from {r['widthCm'][0]:.1f} to {r['widthCm'][1]:.1f} cm.</p>")
    if 'road' in report:
        r=report['road']
        info+=(f"""<h3>From the saddle to a fresh load</h3>
<p><a href="{r['video']}">Watch both eyes on the road</a> · Standard bike, simulator. Through steering and braking, the largest palm error was
<b>{max(r['palmMM']):.1f} mm</b> over {sum(r['palmSamples'])} readings of both grips. We checked the saddle and both foot pegs {r['sampleCount']} times. The rider kept all {r['health'][0]:g} health.</p>
<p>After dismount, we saved outdoors, moved the clock forward and loaded that save. The arm calibration counter restarted and advanced from {r['after'][0]} to {r['after'][1]}. The largest gap between the tracked controller and the simulated hand on foot was {r['peakCm']:.2f} cm over {r['samples']} new poses.</p>""")
    return '<h2>Full loadout</h2>'+info if info else ''


def graph(baseline,new,report):
    rows=''
    lines=''
    for r,c in ((baseline,'#ffad70'),(new,'#aff795')):
        for side,dash in enumerate(('','8 5')):
            path=' '.join(f"{40+74*e['index']},{296-(e['length'][side]-10)*29:.1f}" for e in r['samples'])
            lines+=f'<polyline points="{path}" stroke="{c}" stroke-width="3" stroke-dasharray="{dash}" fill="none"/>'
    grid=''.join(f'<path stroke="#34534a" d="M40 {y}H710"/><text x="6" y="{y+5}">{v}</text>'
                 for v in range(10,21,2) for y in (296-(v-10)*29,))
    for old,now in zip(baseline['samples'],new['samples'],strict=True):
        n=now['index']
        rows+=f'<tr><th>{("Indoors" if n==0 else "Outside" if n==1 else "Sample "+str(n-1))}</th>'
        for e in (old,now):
            rows+=f"<td>{e['seconds']:.1f}s</td><td>{e['length'][0]:.3f}</td><td>{e['length'][1]:.3f}</td>"
        rows+='</tr>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Filthy Casuals • Reach check</title><style>body{{background:#091b18;color:#e6f1dd;max-width:780px;margin:5vh auto;padding:0 4vw 6vh;font:17px/1.55 system-ui}}h1{{font-size:clamp(32px,6vw,54px);line-height:1.1;letter-spacing:-.035em}}h2{{margin:2em 0 .5em}}a,b,.now{{color:#aff795}}.old{{color:#ffad70}}.tag{{text-transform:uppercase;color:#efbf6c;font:700 14px Consolas,monospace;letter-spacing:.11em}}svg{{font:15px Consolas,monospace;fill:#b4d7bc;background:#102721;border-radius:10px;width:100%;padding:12px 0}}td,th{{text-align:right;padding:.48em .53em;border-bottom:1px solid #2b463f;white-space:nowrap}}th:first-child{{text-align:left}}table{{width:100%;border-collapse:collapse;font:15px Consolas,monospace}}div{{overflow-x:auto}}</style>
<p class="tag">Filthy Casuals &nbsp; / &nbsp; TTWVR 1.3.1 &nbsp; / &nbsp; XR simulator</p>
<h1>Does the shoulder stay in place?</h1>
<p>During a repeat trip from the house to the same stretch of road in Goodsprings, the largest measured change in either collarbone length fell from <b class="old">{baseline['peakMM']:.1f} mm</b> to <b>{new['peakMM']:.1f} mm</b>. The test used the same minimal menu selection and the same sequence of head turns in two new game processes.</p>
<h2>Local joint lengths in game units</h2>
<p><span class="old">Earlier failure · {baseline['archive'][:10]}</span> &nbsp; <span class="now">Retest · {new['archive'][:10]}</span><br>Solid lines show the left arm. Dashed lines show the right.</p>
<svg viewBox="0 0 740 343" role="img" aria-label="Line chart of the two shoulders on the same route. Values are listed below.">{grid}{lines}
<text x="40" y="326">Indoors</text><text x="136" y="326">Outside</text><text x="710" y="326" text-anchor="end">Last sample</text></svg>
<p>The points follow the same actions. The two runs took {baseline['seconds']} and {new['seconds']} seconds between readings. The stock skeleton has about 11.24 units between each collar and upper arm. The game reported both offsets directly. Hand reach and comfort require separate checks.</p>
<div><table><thead><tr><th>Step</th><th colspan="3" class="old">Earlier failure</th><th colspan="3" class="now">Retest</th></tr><tr><th></th><th>Time</th><th>Left</th><th>Right</th><th>Time</th><th>Left</th><th>Right</th></tr></thead><tbody>{rows}</tbody></table></div>
{summary(report)}
<p><a href="Reach.json">Measurements and build identifiers</a></p></html>"""


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('baseline')
    cli.add_argument('current')
    cli.add_argument('--extended')
    cli.add_argument('--tracking',nargs=2,metavar=('DROPOUT','PALMS'))
    cli.add_argument('--ride',nargs=2,metavar=('MOUNTED','DISMOUNTED'))
    cli.add_argument('--road',nargs=7,metavar=('MOUNT','STEREO','EXIT','IDLE','RELOAD','STAND','PALMS'))
    cli.add_argument('--publish',action='store_true')
    args=cli.parse_args()
    before=collect(args.baseline,False)
    after=collect(args.current,True)
    out=dict(earlier=before,retest=after)
    need(before['session']!=after['session'],'Reused process')
    if args.extended:out['extended']=collect(args.extended,True,True)
    print('Peak change in mm',[(k,v['peakMM'])for k,v in out.items()])
    for key,labels in (('tracking',args.tracking),('ride',args.ride)):
        if labels:
            out[key]=suspension(*labels,parked=key=='ride')
            print(key,out[key]['peakCm'],'cm',out[key]['samples'],'poses')
    if args.road:
        need(args.ride and args.ride==[args.road[0],args.road[3]],'Include matching dismount')
        out['road']=road_trip(args.road,out['ride']['pid'])
    from video_links import update
    page=update(OUT/'Reach.html',graph(before,after,out))
    if args.publish:
        for name,body in [('Reach.json',json.dumps(out,indent=2)),('Reach.html',page)]:
            dest=OUT/name
            need(dest.resolve()==dest,'Linked output')
            dest.write_text(body,encoding='utf8')
