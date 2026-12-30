"""Bind a fresh PoolVR run, two in-game script probes and physical stroke replays.

This reads only the ignored private QA work area. Run on Windows after replay
and before clearing the reference scratch. The comparison retains every miss.
"""
import argparse
import json
import math
import re
import subprocess
import sys

from pool_live_check import audit,compare
from pool_reference import REV, SCALE
from pool_contact_timing import axial,summary as native_timing
from qa_terminal_report import OUT, RAW, ROOT, FILES, need, read, sha, receipts

REF=RAW/'poolvr-ref'
PACKAGE=ROOT/'outputs'/FILES['archive']
SELECTED=['LICENSE','requirements.txt','poolvr/__init__.py','poolvr/cue.py','poolvr/decorators.py',
          'poolvr/game.py','poolvr/gl_primitives.py','poolvr/gl_rendering.py','poolvr/gl_techniques.py',
          'poolvr/table.py','poolvr/vr_input.py','poolvr/physics','poolvr/shaders']


SUITES={'PoolVR shots':10,'Saloon shots':10,'World scale':15,'Cut sweep':4725,
        'Cue transfer':27,'Cue controls':104,'Measured VR strokes':8,'Pocket mouths':15}


def validate_controls(ctl):
    rows=ctl['cases']
    need(ctl['revision']==REV and len(rows)==13 and
         [r['pace'] for r in rows[:10]]==[.1,.25,.5,.75,1.,1.5,2.,2.5,3.,4.] and
         all(r['contact'] and r['masses']==[.54,.1406] and
             abs(r['tip']-r['pace'])<.001 for r in rows[:10]),'Incomplete control sweep')
    need([(r['side'],r['short'],r['contact']) for r in rows[10:]]==
         [(.045,0.,False),(0.,.006,False),(.006,0.,True)],'Incorrect negative controls')
    need(all(r['hz']==90 and r['masses']==[.54,.1406] for r in rows),'Control inputs changed')
    need(all(abs(r['gain']-2/(1+.1406/.54))<.001 for r in rows[:10]),'Speed control changed')
    return rows


def control_comparison():
    def git(*args):
        return subprocess.check_output(['git','-C',str(REF),'-c','core.autocrlf=false',*args],text=True).strip()
    need(REF.resolve()==REF and git('rev-parse','FETCH_HEAD')==REV,'Different reference build')
    git('diff','--quiet',REV,'--',*SELECTED)
    files=git('ls-tree','-r','--name-only',REV,'--',*SELECTED).splitlines()
    need(files and all((REF/name).is_file() for name in files),'Incomplete checkout')
    rows=validate_controls(read(REF/'control.json'))
    logs=subprocess.check_output([sys.executable,'-B',str(ROOT/'tests/pool_physics/run.py'),
                                  '--reference',str(REF/'reference.json'),'--saloon',str(REF/'saloon.json')],
                                 cwd=ROOT,timeout=180,text=True)
    parts={label:[int(a),int(b)] for label,a,b in re.findall(
        r'^(.+?)  (\d+)/(\d+) passed$',logs,re.M)}
    need(parts=={k:[v,v] for k,v in SUITES.items()},'Incomplete x86 suite')
    return dict(reference=REV,sourceFiles=len(files),controls=rows,offline=parts,
                referenceOutputs={p:sha(REF/(p+'.json')) for p in ('reference','saloon','control')})


def script_check(label):
    normal,world=[RAW/f'{label}-{name}.json' for name in ('normal','saloon')]
    checked=audit(PACKAGE,normal,world)
    events=[]
    for path,goal,scale,metres in [(normal,'reference',0.,SCALE),(world,'saloon',1.,1./315)]:
        fresh=read(REF/(goal+'.json'))
        need(fresh['revision']==REV==checked['reference'] and fresh['metresPerUnit']==metres,'Wrong reference')
        compare(read(path),fresh,scale,events)
    checked['runs']=events
    checked.update(session=read(normal)['session']['pid'],sources=[sha(normal),sha(world)])
    return checked


def geometry(axis,delta):
    """Game units in, signed horizontal offset and radial offset in millimetres out."""
    size=math.hypot(*axis)
    need(size>0 and math.isfinite(size),'Invalid cue axis')
    axis=[x/size for x in axis]
    slope=math.hypot(*axis[:2])
    need(slope>.25,'Nearly vertical cue')
    along=sum(x*y for x,y in zip(axis,delta))
    off=[v-along*d for v,d in zip(delta,axis)]
    side=(off[0]*axis[1]-off[1]*axis[0])/slope
    return dict(sideMm=side*1000/70,offsetMm=math.hypot(*off)*1000/70,
                slopeDeg=math.degrees(math.asin(axis[2])),gapMm=along*1000/70)


def measured(rows,lead_ms=0.):
    """Interpolate the native path at the reference hit. Never extend the recording."""
    stamp=int(rows[-1]['qpc'])-lead_ms*int(rows[-1]['hz'])/1000
    # Geometry lead times are rounded to 0.00001 ms.
    need(int(rows[0]['qpc'])-.000006*int(rows[-1]['hz'])/1000<=stamp<=int(rows[-1]['qpc']),
         'Reference hit outside the recording')
    i=next(i for i in range(1,len(rows)) if int(rows[i]['qpc'])>=stamp)
    a,b=rows[i-1:i+1]
    f=max(0.,(stamp-int(a['qpc']))/(int(b['qpc'])-int(a['qpc'])))
    def at(k):
        return float(a[k])*(1-f)+float(b[k])*f
    return geometry([at('axis'+k) for k in 'XYZ'],[at('ball'+k)-at('tip'+k) for k in 'XYZ'])


def verify_scale(sample,hit):
    table,cue=float(hit['tableScale']),float(hit['cueScale'])
    # Pre-scale replays always used a 7 mm tip. Only a unit cue can match.
    need(sample.get('tableScale',table)==table and sample.get('cueScale',1.)==cue and
         abs(sample.get('cueRadiusMm',7.)-7*cue)<1e-6,'Different replay scale')


def sample_times(rows):
    """Recreate the two distinct replay clocks, in milliseconds before the shot."""
    last=int(rows[-1]['qpc'])
    times=[(int(r['qpc'])-last)/int(rows[-1]['hz']) for r in rows]
    start=next(i for i,t in enumerate(times) if t>=-.1)
    times=times[max(0,start-1):]
    dense=[times[0]]
    for lo,hi in zip(times,times[1:]):
        count=math.ceil(240*(hi-lo))
        need(1<=count<=120,'Invalid sample gap')
        dense.extend(lo+(hi-lo)*j/count for j in range(1,count+1))
    return dict(raw=[-1000*t for t in times],dense=[-1000*t for t in dense])


def hand_sample(rows,sample,modern):
    """Rebuild a 45 ms secant from raw grip positions without the game speed."""
    hit=rows[-1]
    hz=int(hit['hz'])
    need(hz>0 and len(rows)>=2 and all(int(r['hz'])==hz for r in rows),'Inconsistent clock')
    stamp=int(hit['qpc'])
    t=[(int(r['qpc'])-stamp)/hz for r in rows]
    need(t[0]<=-.045 and all(b>a for a,b in zip(t,t[1:])),'Interrupted contact history')
    i=next(j for j in range(len(t)-1) if t[j]<=-.045<t[j+1])
    phase=1 if sample['mode']=='free' else 2
    need(all(int(r['phase'])==phase and int(r['latched']) for r in rows[i:]) and
         all(0<b-a<=.10001 for a,b in zip(t[i:],t[i+1:])),'Inactive bridge during delivery')
    vector=lambda r,k:[float(r[k+c]) for c in 'XYZ']
    axis=vector(hit,'axis')
    size=math.hypot(*axis)
    need(abs(size-1)<.001,'Invalid cue axis')
    axis=[x/size for x in axis]
    project=lambda v:sum(x*y for x,y in zip(axis,v))
    f=[project(vector(r,'drive')) for r in rows]
    at=f[i]+(-.045-t[i])/(t[i+1]-t[i])*(f[i+1]-f[i])
    speed=(f[-1]-at)/.045
    need(speed>0 and abs(sample['handMps']-speed)<1e-5 and
         abs(sample['lastStepMs']+t[-2]*1000)<.001,'Replay used a different grip or time interval')
    scale=float(hit['tableScale' if modern else 'scale'])
    need(scale>0 and abs(sample['ballRadiusMm']-12000*scale/315)<.001,'Different ball size')
    if modern:
        cue=float(hit['cueScale'])
        verify_scale(sample,hit)
        need(cue>0 and cue==float(hit['scale']) and
             all(abs(float(r['tableScale'])-scale)<.0001 and abs(float(r['cueScale'])-cue)<.0001
                 for r in rows[i:]),'Cue or table changed during delivery')
    # The resampled geometry only contains recorded data from the last
    # 100 ms plus the original frame immediately before that interval.
    start=next((j for j,x in enumerate(t) if x>=-.1),len(t)-1)
    return -1000*t[max(0,start-1)]


def expected_shot(rows):
    """Retain a bad physical transfer for the report when the recording itself is valid."""
    hit=rows[-1]
    scale,cue=float(hit['tableScale']),float(hit['cueScale'])
    position=measured(rows)
    slope=math.cos(math.radians(position['slopeDeg']))
    arm=position['sideMm']*max(0.,1.-7*cue/max(1e-9,position['offsetMm']))
    ratio=min(1.,abs(arm)/(12000*scale/315))
    gain=(1+.1406/.54)*slope/(1+.1406/.54+2.5*ratio**2)
    launch=min(1600.,float(hit['speed'])*gain*315/scale*2/(1+.1406/.54))
    return dict(nativeGeometry=position,expectedTransfer=gain,expectedLaunch=launch,tableScale=scale)


def verify_phases(angles,packet,samples):
    """Reconstruct each optional diagnostic clock independently of PoolVR."""
    raw=angles['raw']
    picked={i for i,r in enumerate(raw) if r['offsetMm']>r['cueRadiusMm']}
    if raw:
        picked.add(min(range(len(raw)),key=lambda i:raw[i]['offsetMm']))
    need([x['index'] for x in angles['phases']]==sorted(picked),'Phase scan sample set')
    for row in angles['phases']:
        idx=row['index']
        source=packet['contacts'][idx]['raw']
        baseline=samples[idx]
        limit=sample_times(source)['raw'][0]
        need([g['hz'] for g in row['grids']]==[72,80,90,120,240,480,960],'Phase scan rates')
        for grid in row['grids']:
            need(len(grid['probes'])==8,'Phase scan count')
            for i,probe in enumerate(grid['probes']):
                if not probe['contact']:
                    need(probe=={'contact':False},'Phase scan miss with a speed')
                    continue
                lead=probe['leadMs']
                tick=lead*.001*grid['hz']-i/8
                need(0<=lead<=limit+.000006 and tick>=-.000006 and abs(round(tick)-tick)<.000006,
                     'Phase scan outside clock')
                pose=measured(source,lead)
                need(abs(probe['depthMm']-(baseline['ballRadiusMm']-pose['gapMm']))<.002 and
                     math.isfinite(probe['ballMps']) and probe['ballMps']>0 and
                     abs(100*(baseline['gameBallMps']/probe['ballMps']-1)-probe['errorPct'])<.02,
                     'Phase scan differs from stroke')


def strokes(label,build):
    raw=RAW/(label+'.strokes.json')
    replay=RAW/(label+'.replay.json')
    packet=read(raw)
    result=read(replay)
    live=packet['session']
    need(all(live.get(k)==v for k,v in build.items()) and live['physical'] and live['pid']==result['pid'] and
         result['reference']==REV and result['archive']==build['archive'],'Wrong recorded player')
    n=len(packet['contacts'])
    count=0
    need(len(packet['report'])==n and
         all(b['index']>a['index'] for a,b in zip(packet['contacts'],packet['contacts'][1:])),
         'Inconsistent source count')
    modern=packet.get('schema')==2
    if modern:
        need(result.get('source')==sha(raw) and result.get('schema')==2,'Unbound grip replay')
    ages=[]
    clocks=[]
    for sample,entry in zip(result['samples'],packet['contacts'],strict=True):
        ages.append(hand_sample(entry['raw'],sample,modern))
        clocks.append(sample_times(entry['raw']))
    for path,section in (('raw',result),('dense',result['substeps'])):
        samples=section['samples']
        need(len(samples)==n==section['total'],'Missing strokes')
        errors=[]
        for sample,entry,line,age,clock in zip(samples,packet['contacts'],packet['report'],ages,clocks,strict=True):
            shot_match=re.search(r'ball=([\d.]+) scale=([\d.]+) mode=(free|locked)(?: transfer=([\d.]+))?',line)
            need(shot_match,'Missing native shot record')
            launch,scale,mode,factor=shot_match.groups()
            transfer=float(factor or 1.)
            need(age==hand_sample(entry['raw'],sample,modern),'Different replay clock')
            centre=sample.get('centreBallMps',sample['gameBallMps'])
            need(0<transfer<=1.000001 and 0<float(launch)<1600 and sample['mode']==mode and
                 (not factor or 'centreBallMps' in sample) and sample.get('transfer',1.)==transfer and
                 abs(float(scale)-float(entry['raw'][-1]['tableScale' if modern else 'scale']))<.001 and
                 abs(float(launch)*float(entry['raw'][-1]['tableScale' if modern else 'scale'])/315-sample['gameBallMps'])<1e-5 and
                 abs(centre*transfer-sample['gameBallMps'])<1.1e-5,'Controller replay changed')
            need(abs(sample['gameCueMps']-float(entry['raw'][-1]['speed']))<.001 and
                 sample['gameBallMps']>0 and sample['mode'] in ('locked','free'),'Wrong physical contact')
            if modern:
                need(factor and 'transfer' in sample,'Missing native transfer')
                sample.update(nativeLaunch=float(launch),**expected_shot(entry['raw']))
            if sample['referenceContact']:
                need(0<=sample['frameLeadMs']<=age+.006 and sample['referenceBallMps']>0 and math.isfinite(sample['errorPct']) and
                     any(abs(sample['frameLeadMs']-t)<=.00501 for t in clock[path]) and
                     abs(sample['errorPct']-100*(centre/sample['referenceBallMps']-1))<.01,
                     'Invalid speed')
                errors.append(abs(sample['errorPct']))
        need(len(errors)==section['matched'] and max(errors,default=None)==section['worstPct'],'Invalid comparison count')
        count+=int(n>0 and section['matched']==n and section['worstPct']<=5.)
    angle_file=RAW/(label+'.angles.json')
    angles=read(angle_file)
    need(angles['source']==sha(raw) and angles['control']==sha(replay) and angles['reference']==REV,
         'Unrelated shot geometry')
    retimed='retimed' in angles
    need(('native' in angles)==retimed and (not retimed or modern),'Partial timing data')
    if retimed:
        need(angles['native']==[native_timing(c['raw']) for c in packet['contacts']],
             'Native crossing differs from the raw poses')
    within=retimed
    methods=['raw','dense']+(['first'] if modern else [])+(['retimed'] if retimed else [])
    for key in methods:
        need(len(angles[key])==n,'Incomplete geometry records')
        for idx,(actual,baseline,entry,age,clock) in enumerate(zip(angles[key],result['samples'],packet['contacts'],ages,clocks,strict=True)):
            rows=entry['raw']
            if modern:verify_scale(actual,rows[-1])
            final=measured(rows)
            need(all(abs(actual[k]-final[k])<.001 for k in ('offsetMm','slopeDeg')),'Different shaft geometry')
            if not actual['contact']:
                within=False
                continue
            need(actual['ballMps']>0 and math.isfinite(actual['errorPct']) and
                 abs(100*(baseline['gameBallMps']/actual['ballMps']-1)-actual['errorPct'])<.02 and
                 0<=actual['leadMs']<=age+.006,'Nonphysical replay')
            if key in ('first','retimed'):
                need(0<actual['bracketUs']<=.017,'Inadequate first-contact bracket')
                if key=='retimed':
                    first=angles['first'][idx]
                    speed=axial(rows,actual['leadMs'])
                    need(first['contact'] and first['leadMs']==actual['leadMs'] and
                         first['bracketUs']==actual['bracketUs'] and speed is not None and
                         speed>0 and abs(speed-actual['handMps'])<.00005,
                         'Different crossing or driver velocity')
            else:
                # Earlier recordings rounded lead time to hundredths of a millisecond.
                tolerance=.000006 if modern else .00501
                need(any(abs(actual['leadMs']-t)<=tolerance for t in clock[key]),'Wrong replay sampling time',key)
            if 'cueRadiusMm' in actual:
                contact=measured(rows,actual['leadMs'])
                need(abs(actual['sampleOffsetMm']-contact['offsetMm'])<.002 and
                     abs(actual['sampleSlopeDeg']-contact['slopeDeg'])<.002 and
                     abs(actual['depthMm']-(baseline['ballRadiusMm']-contact['gapMm']))<.002,
                     'Reference sample differs from the recorded path')
            within=within and abs(actual['errorPct'])<=5.
    if 'phases' in angles:verify_phases(angles,packet,result['samples'])
    result.update(gapWindows=packet.get('gapWindows',[]),source=sha(raw),measurement=sha(replay),geometry=angles,geometryHash=sha(angle_file),
                  centralControl=count==2,accepted=within and count==2)
    return result


SCENARIOS={'edge-left','edge-right','slip','left-loss','right-loss','left-grip-loss',
           'right-grip-loss','quiet','blocked','fullfree','pause','longpause'}
STYLES={'free','front','trigger','stick','instant'}


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def feedback(events,style,kind,speed):
    """Check controller requests. Delivery to a physical controller is unobserved."""
    locks=[e for e in events if e['label']=='lock feedback']
    impacts=[e for e in events if e['label']=='impact feedback']
    recover=kind.endswith('-loss') or kind in ('slip','longpause')
    if len(locks)!=(0 if style=='free' else 2+int(recover)) or len(impacts)!=1:return False
    if kind=='quiet':
        return all(all(e.get(k)==0 for k in ('count','ms','strength')) and
                   e.get('ns',0)==0 for e in locks+impacts)
    if any((e.get('count'),e.get('ms'),e.get('strength'),e.get('ns'))!=(1,17,43,17000000)
           for e in locks):return False
    impact=impacts[0]
    rate=min(1.,speed/3.5)
    ms=10+int(10*rate)
    return (impact.get('count')==1 and impact.get('ms')==ms and
            impact.get('ns',ms*1000000)==ms*1000000 and
            abs(impact.get('strength',-99)-(32+int(88*rate)))<=1 and
            0<=impact.get('contactDelayMs',-1)<=150)


def check_stance(row,events,one):
    style,_,kind,_=row['controls']
    checks=row['checks']
    def phase(label,n):
        e=one(label)
        return e.get('phase')==n and e.get('shots')==0
    def in_order(*labels):
        actual=[e['label'] for e in events if e['label'] in labels]
        return actual==list(labels)
    checks['bridge']=phase('bridge',1) and phase('withdrawn',1 if style=='free' else 2)
    if style!='free':
        checks['lock']=(phase('locked',2) and phase('unlocked',1) and phase('relocked',2) and
                        in_order('locked','unlocked','relocked','withdrawn','stroke'))
    if kind=='fullfree':
        checks['free trigger']=style=='free' and not one('locked')
    if kind=='blocked':
        checks['blocked line']=(phase('blocked by table',1) and phase('clear of table',1) and
                                in_order('blocked by table','clear of table','stroke'))
    if kind=='pause':
        checks['short pause']=(phase('after frame pause',2) and one('after frame pause').get('heldFrames',0)>0
                               and in_order('locked','after frame pause','unlocked'))
    if kind in ('edge-left','edge-right'):
        side=one('strike transfer').get('sideMm')
        checks['edge']=number(side) and side*(1 if kind=='edge-left' else -1)>=15 and phase('aim offset',1)
        row['edgeMm']=side
    recover=kind.endswith('-loss') or kind in ('slip','longpause')
    if style=='instant' or recover:
        planted=[e for e in events if e['label']=='replanted']
        row['replanted']=len(planted)
        checks['replant']=(len(planted)==2*int(style=='instant')+int(recover) and
                           all(0<=e.get('handDeltaMm',-1)<=2 and 0<=e.get('angle',-1)<=.1 and
                               0<=e.get('tipMm',-1)<=2 for e in planted))
    if not recover:return
    if kind=='slip':
        checks['slip']=(one('off line').get('lateralMm',0)>=150 and one('off line').get('phase')==0)
        before=['off line','returned after slip']
    elif kind=='longpause':
        checks['expiry']=one('expired lock').get('elapsed',0)>=1.05 and phase('expired lock',0)
        before=['expired lock']
    else:
        lost=one('tracking lost')
        checks['tracking']=(lost.get('hand')==kind[0] and lost.get('gripValid') is False and
                            lost.get('aimValid') is ('-grip-' in kind) and lost.get('phase')==0)
        before=['tracking lost','tracked again']
    if kind!='slip':before+=['sweep before release','back before release']
    before+=['release after interruption']
    checks['recovery']=(all(phase(k,0) for k in before[1:]) and phase('new bridge',1) and phase('new lock',2)
                        and in_order('relocked',*before,'new bridge','new lock','withdrawn','stroke'))


def check_hit(row,events,one,s):
    style,_,kind,_=row['controls']
    checks=row['checks']
    stroke=one('stroke')
    launch=one('accepted')
    power=one('strike transfer')
    contact=one('shaft contact')
    row.update(cue=s['gameCueMps'],seconds=stroke['t'],bridgeMm=contact.get('maxBridgeMm'),
               rearMm=contact.get('maxRearMm'),transfer=power.get('factor'))
    # The native log prints scale to three decimals. Verify its rounding
    # separately. Only the full precision CSV scale converts launch to m/s.
    scale=s['tableScale']
    native=s['nativeLaunch']
    checks['launch']=(launch.get('mode')==s['mode'] and launch.get('launch')==native and
                      abs(launch.get('scale',0)-scale)<=.00051 and
                      abs(native*scale/315-s['gameBallMps'])<=.0000051)
    checks['transfer']=(power.get('factor')==s['transfer'] and power.get('launch')==native and
                        abs(s['transfer']-s['expectedTransfer'])<=.0008 and
                        abs(native-s['expectedLaunch'])<=.511 and
                        abs(power.get('expected',-1)-native)<=.511 and
                        all(abs(power.get(k,math.inf)-s['nativeGeometry'][k])<.002
                            for k in ('sideMm','offsetMm')))
    forward=launch.get('forward',0)
    checks['motion']=(stroke.get('shots')==1 and bool(stroke.get('moving')) and forward>=.2 and
                      0<=launch.get('side',-1)<=max(1.,.075*forward)+.005)
    checks['shaft']=(all(number(n) and 0<=n<=60 for n in (row['bridgeMm'],row['rearMm'])) and
                     contact.get('phase')==(1 if style=='free' else 2) and
                     0<contact.get('maxFrameMs',0)<=100 and contact.get('delivery',0)>=2)
    checks['release']=one('released').get('phase')==0 and one('released').get('shots')==1
    checks['feedback']=feedback(events,style,kind,s['gameCueMps'])
    check_stance(row,events,one)


def menu_window(pid,events,entries,control):
    """Prove a shot was bracketed by two actual settings changes in one game."""
    from qa_terminal_report import check_record
    key={'quiet':'Cue feedback','fullfree':'Front trigger lock'}[control]
    changes=[]
    for name,(p,r,marks) in entries.items():
        if not marks or r['session']['pid']!=pid or marks[0].get('case')!='pool_menu':continue
        for m in marks:
            if m['label'] in (key+' OFF',key+' ON'):
                ok=check_record(r) and m.get('screen')=='POOL' and 0<=m.get('selected',-1)<m.get('rows',0)
                changes.append((m['frame'],m['label'],name,ok,sha(p)))
    changes.sort()
    prior=[v for v in changes if v[0]<events[0]['frame']]
    after=[v for v in changes if v[0]>events[-1]['frame']]
    if not prior or not after:return None
    off,on=prior[-1],after[0]
    if not (off[3] and on[3] and off[1]==key+' OFF' and on[1]==key+' ON'):return None
    return dict(setting=key,disabled=off[2],restored=on[2],receipts=[off[4],on[4]])


def actions(replay,entries):
    """Keep all attempts. Only a recorded hit consumes one replay sample."""
    from qa_terminal_report import check_record
    rows=[]
    for run in replay:
        pending=iter(run['samples'])
        cases=sorted((events[0]['frame'],name) for name,(_,r,events) in entries.items()
                     if events and r['session']['pid']==run['pid'] and events[0].get('case')=='pool_hands')
        need(cases,'Missing controller attempts for session')
        for _,name in cases:
            path,r,events=entries[name]
            def one(label):
                matches=[e for e in events if e['label']==label]
                need(len(matches)<=1,'Repeated marker in single-stroke check',name,label)
                return matches[0] if matches else {}
            stroke=one('stroke')
            hits=stroke.get('traceHits',int(stroke.get('speedMps') is not None))
            need(hits in (0,1),'Multiple contacts in a single-stroke receipt',name)
            exit_event=one('left table')
            hp=exit_event.get('hp')
            initial=exit_event.get('initial')
            tried=bool(stroke)
            setup=not tried and not one('withdrawn') and not one('bridge') and not check_record(r)
            checks=dict(receipt=check_record(r),shot=hits==1 and stroke.get('shots')==1,
                        health=number(initial) and number(hp) and hp==initial and
                            all(number(e.get('hp')) and e['hp']>=initial for e in events
                                if e['label'].startswith('health during ') and e['label']!='health during setup'),
                        exit=exit_event.get('active')==0)
            row=dict(pid=run['pid'],receipt=sha(path),case=name,controls=events[0]['args'],
                     complete=check_record(r),struck=hits==1,health=hp,before=initial,
                     pulses=one('impact feedback').get('count'),checks=checks,
                     outcome='hit' if hits else 'no hit' if tried else 'setup' if setup else 'interrupted')
            # Only publish measured fields and fixed reasons. The host
            # exception can also contain full local paths and debug text.
            if not row['complete']:
                error=str(r.get('reply') or '')
                lost=re.search(r'Broken stroke trace[^,]*,\s*\d+,\s*[0-9.eE+-]+,\s*([0-9.eE+-]+)',error)
                if lost:
                    row['reason']=f"Pose gap of {1000*float(lost[1]):.1f} ms during setup or delivery"
                elif 'Could not steer' in error and all(one(k) for k in ('bridge','pivot','back')):
                    pivot=one('pivot')['t']
                    delta=max(pivot-one('bridge')['t'],one('back')['t']-pivot)
                    released=one('back').get('phase')==0
                    row['reason']=('Bridge released' if released else 'Steering did not return to the line')+f" · {delta:.2f} s between checks"
                    # Script checks and native XR frames run on independent clocks.
                    # A paused frame can precede the first failed check.
                    drops=[g for g in one('cue observation').get('worst',[])
                           if g.get('kind')=='XR frame' and number(g.get('ms'))
                           and g.get('before',{}).get('latched') is True
                           and g.get('after',{}).get('latched') is False
                           and g['before'].get('phase')==1 and g['after'].get('phase')==0]
                    if drops:
                        g=max(drops,key=lambda item:item['ms'])
                        row['releaseGapMs']=g['ms']
                        row['reason']+=f". The lock cleared across a {g['ms']:.0f} ms XR frame gap."
                elif 'Wrong lock feedback' in error:
                    row['reason']='Lock pulse did not match the expected setting'
                elif 'Expected one contact' in error and tried and not hits:
                    from pool_controller_replay import gap_at_stroke
                    gap=gap_at_stroke(events,run.get('gapWindows',[]))
                    if gap:
                        row['gap']=gap
                        row['reason']=(f"Tip crossed the ball-centre plane across a {gap['logGapMs']:.1f} ms logging gap. "
                                       f"The next recorded step was {gap['nextStepMs']:.1f} ms. Contact unconfirmed. No launch.")
            modern=run.get('schema')==2
            if modern:need(len(row['controls'])==4,'Unknown grip test',name)
            if hits:
                s=next(pending,None)
                need(s and number(stroke.get('speedMps')) and abs(stroke['speedMps']-s['gameCueMps'])<1e-5
                     and (s['mode']=='free')==(row['controls'][0]=='free'),'Contact and play order differ',name)
                if modern:
                    check_hit(row,events,one,s)
                    kind=row['controls'][2]
                    if kind in ('quiet','fullfree'):
                        row['menu']=menu_window(run['pid'],events,entries,kind)
                        checks['setting']=bool(row['menu'])
                else:
                    row.update(cue=s['gameCueMps'],seconds=stroke['t'],bridgeMm=one('shaft contact').get('maxBridgeMm'),
                               rearMm=one('shaft contact').get('maxRearMm'))
                    checks['legacy']=False
            # An address failure before the first bridge is outside shot coverage.
            # Even there, damage or a table left active requires investigation.
            row['exempt']=setup and checks['health'] and checks['exit']
            row['failures']=[key for key,ok in checks.items() if not ok]
            row['passed']=not row['failures']
            if r.get('videoSha256') and row['complete']:
                row.update(eye=r['capture']['eye'],video=r['videoSha256'])
            rows.append(row)
        need(next(pending,None) is None,'No matching controller action for an accepted contact')
    return rows


def control_status(runs,rows):
    need(len({r['pid'] for r in runs})==len(runs),'Repeated replay')
    done=[a for a in rows if a['complete'] and a['struck'] and a['passed']]
    missing=sorted(SCENARIOS-{a['controls'][2] for a in done})
    missing+=sorted(STYLES-{a['controls'][0] for a in done})
    if not any(a.get('replanted')==2 and a['controls'][0]=='instant' for a in done):missing.append('two replants')
    failed=[a['case'] for a in rows if not a['passed'] and not a['exempt']]
    modern=all(r.get('schema')==2 for r in runs)
    return dict(accepted=modern and not missing and not failed,missing=missing,failed=failed,
                completed=len(done),attempts=len(rows),hits=sum(a['struck'] for a in rows),
                noHits=[a['case'] for a in rows if a['outcome']=='no hit'],
                setups=[a['case'] for a in rows if a['exempt']],legacy=not modern)


def coverage(runs,rows):
    return control_status(runs,rows)['accepted'] and all(r['accepted'] and r['centralControl'] for r in runs if r['samples'])


def verdicts(runs,rows):
    """Distinguish recorded timing, resampling, normalized controls and live gameplay."""
    total=sum(len(r['samples']) for r in runs)
    def assess(samples,key='contact'):
        hits=[s for s in samples if s[key]]
        worst=max((abs(s['errorPct']) for s in hits),default=None)
        within=sum(abs(s['errorPct'])<=5 for s in hits)
        return dict(accepted=total>0 and within==total,total=total,measured=len(samples),
                    matched=len(hits),within=within,worstPct=worst)
    sections={k:assess([s for r in runs for s in r['geometry'].get(k,[])]) for k in ('raw','dense','first','retimed')}
    sections['centre']=assess([s for r in runs for s in r['samples']],'referenceContact')
    sections['centreDense']=assess([s for r in runs for s in r['substeps']['samples']],'referenceContact')
    sections['controls']=control_status(runs,rows)
    for key in ('shot','transfer','motion','feedback','health'):
        events=[r for r in rows if r['struck'] or key=='health' or key=='shot' and not r['exempt']]
        passed=sum(bool(r['checks'].get(key)) for r in events)
        sections[key]=dict(accepted=bool(events) and passed==len(events),passed=passed,total=len(events))
    return sections


def recheck(report,build,entries):
    """Verify the retained run after retiring the upstream compiler and sources."""
    labels=report['labels']
    need(report['build']==build and
         all(re.fullmatch('[a-z0-9-]{1,42}',k) for k in [labels['game'],*labels['strokes']]),'Other comparison')
    replay=[strokes(k,build) for k in labels['strokes']]
    observed=actions(replay,entries)
    need(report['actions']==observed,'Stroke receipts changed')
    need(replay==report['replay'] and report['accepted']==coverage(replay,observed),'Replay changed')
    grades=verdicts(replay,observed)
    need(grades==report['verdicts'] and report['accepted']==all(g['accepted'] for g in grades.values()),
         'Comparison verdicts changed')
    name=labels['game']
    normal,world=[RAW/f'{name}-{table}.json' for table in ('normal','saloon')]
    game=report['game']
    audited=audit(PACKAGE,normal,world)
    need(game==dict(audited,session=read(normal)['session']['pid'],sources=[sha(normal),sha(world)])
         and game['session'] in [r['pid'] for r in replay] and len(game['runs'])==20,'Probe changed')
    inputs=report['calibration']
    need(inputs['reference']==REV and inputs['sourceFiles']==31 and
         inputs['offline']=={k:[v,v] for k,v in SUITES.items()} and
         set(inputs['referenceOutputs'])=={'reference','saloon','control'},'Calibration changed')
    validate_controls(dict(revision=REV,cases=inputs['controls']))
    if (REF/'control.json').exists():need(inputs['controls']==read(REF/'control.json')['cases'],'Control result changed')
    samples=[s for r in replay for s in r['samples']]
    modes={m:sum(s['mode']==m for s in samples) for m in ('free','locked')}
    need(modes==report['recorded'],'Stroke mix changed')
    for tag,h in inputs['referenceOutputs'].items():
        need(tag in ('reference','saloon','control'),'Wrong reference data')
        path=REF/(tag+'.json')
        if path.exists():need(sha(path)==h,'Reference data changed')
    raw=[s for r in replay for s in r['geometry']['raw']]
    dense=[s for r in replay for s in r['geometry']['dense']]
    first=[s for r in replay for s in r['geometry'].get('first',[])]
    return dict(revision=REV,accepted=report['accepted'],scripts=len(game['runs']),verdicts=grades,
                attempts=len(report['actions']),within=sum(s['contact'] and abs(s['errorPct'])<=5 for s in raw),
                matched=sum(s['contact'] for s in raw),dense=sum(s['contact'] for s in dense),
                error=max((abs(s['errorPct']) for s in raw if s['contact']),default=None),
                denseError=max((abs(s['errorPct']) for s in dense if s['contact']),default=None),
                first=sum(s['contact'] for s in first),
                firstError=max((abs(s['errorPct']) for s in first if s['contact']),default=None),
                offset=max((s['offsetMm'] for s in raw),default=None),
                offline=sum(n for n,_ in inputs['offline'].values()),
                modes=report['recorded'],raw=sum(r['matched'] for r in replay),
                total=sum(r['total'] for r in replay),worst=max((r['worstPct'] for r in replay if r['matched']),default=None),
                interpolated=sum(r['substeps']['matched'] for r in replay))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--label',default='ref14',help='in-game physics probes, before -normal or -saloon')
    p.add_argument('--replay',nargs='+',default=['ref14'],help='one or more collected simulator sessions')
    p.add_argument('--publish',action='store_true')
    args=p.parse_args()
    need(all(re.fullmatch('[a-z0-9-]{1,42}',k) for k in [args.label,*args.replay]),'Unexpected name')
    build,entries=receipts()
    calibration=control_comparison()
    game=script_check(args.label)
    runs=[strokes(k,build) for k in args.replay]
    need(len(set(r['pid'] for r in runs))==len(runs),'Do not repeat a process')
    need(game['session'] in [r['pid'] for r in runs] and len(game['runs'])==20,'Missing comparison game')
    samples=[s for r in runs for s in r['samples']]
    modes={m:sum(s['mode']==m for s in samples) for m in ('free','locked')}
    observed=actions(runs,entries)
    accepted=coverage(runs,observed)
    report=dict(build=build,calibration=calibration,game=game,replay=runs,recorded=modes,
                accepted=accepted,verdicts=verdicts(runs,observed),labels=dict(game=args.label,strokes=args.replay),
                scope='Headless jzitelli/poolvr.py and TTWVR x86 simulation. Compare the measured angle and offset, with a separate centred control. No headset or spin claim.',
                protocol='Original time steps, steps up to 1/240 s, and a bisected first contact at the measured angle. Repeat the crossing with the 45 ms grip velocity ending at that time. The level centre control runs at both sample rates. Every contact must match within 5%.')
    print('Live scripts',len(game['runs']),'Worst', {key:max(row[key] for row in game['runs']) for key in ('units','stopMs','firstMs','degrees')})
    print('Recorded',modes,'matched',sum(k['matched'] for k in runs),'of',len(samples),
          'max error %', max((k['worstPct'] for k in runs if k['matched']),default=None),
          'worst angle',max((k['maxAxisDifferenceDeg'] for k in runs if k['samples']),default=None))
    report['actions']=observed
    total=recheck(report,build,entries)
    for key,status in total['verdicts'].items():
        print(key,'PASS' if status['accepted'] else 'HOLD',status)
    print('Measured pitch and offset',total['within'],'within 5% of',total['total'],'worst',total['error'])
    if args.publish:
        OUT.mkdir(exist_ok=True,parents=True)
        (OUT/'PoolVR.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    need(accepted,'See all misses and outliers in the comparison')


if __name__=='__main__':
    main()
