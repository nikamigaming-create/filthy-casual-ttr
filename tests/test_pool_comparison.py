"""In-memory PoolVR audit regressions. No game, package, captures or reference installation."""
from copy import deepcopy
import json
import math
import unittest
from unittest.mock import Mock,patch

import pool_comparison as audit
from pool_brief import page
from pool_controller_replay import replay,scales


def attempt(style='front',kind='normal',*,frame=1,scale=.99977):
    side={'edge-left':22.,'edge-right':-22.}.get(kind,0.)
    mode='free' if style=='free' else 'locked'
    phase=1 if mode=='free' else 2
    sample=dict(gameCueMps=1.75,mode=mode,tableScale=scale,nativeLaunch=500.,
                transfer=.76 if side else 1.,expectedTransfer=.76 if side else 1.,expectedLaunch=500.,
                nativeGeometry=dict(sideMm=side,offsetMm=abs(side)),
                gameBallMps=round(500*scale/315,5),handMps=1.75,lastStepMs=10.,axisDifferenceDeg=0.,
                referenceContact=True,referenceBallMps=1.59,errorPct=0.)
    events=[]
    def mark(label,**values):
        events.append(dict(label=label,t=len(events),**values))
    def snap(label,state,**values):
        mark(label,phase=state,shots=0,**values)
    def plant():
        mark('replanted',handDeltaMm=1,angle=.08,tipMm=1)
    def lock():
        if kind=='quiet':mark('lock feedback',count=0,ms=0,strength=0,ns=0)
        else:mark('lock feedback',count=1,ms=17,strength=43,ns=17000000)
    mark('begin',frame=frame,case='pool_hands',args=[style,'330',kind,'square'])
    mark('health during rack',hp=100)
    snap('bridge',1)
    if side:snap('aim offset',1)
    if kind=='blocked':
        snap('blocked by table',1)
        snap('clear of table',1)
    if style!='free':
        lock()
        snap('locked',2)
        if style=='instant':plant()
        if kind=='pause':snap('after frame pause',2,elapsed=.4,heldFrames=1)
        snap('unlocked',1)
        lock()
        snap('relocked',2)
        if style=='instant':plant()
    if kind=='slip':
        mark('off line',lateralMm=180,phase=0)
        snap('returned after slip',0)
    if kind.endswith('-loss'):
        mark('tracking lost',hand=kind[0],gripValid=False,aimValid='-grip-' in kind,phase=0)
        snap('tracked again',0)
    if kind=='longpause':snap('expired lock',0,elapsed=1.25)
    if kind.endswith('-loss') or kind=='longpause':
        snap('sweep before release',0)
        snap('back before release',0)
    if kind.endswith('-loss') or kind in ('slip','longpause'):
        snap('release after interruption',0)
        snap('new bridge',1)
        lock()
        snap('new lock',2)
        plant()
    snap('withdrawn',phase)
    mark('stroke',shots=1,speedMps=1.75,moving=1,traceHits=1)
    mark('strike transfer',factor=sample['transfer'],sideMm=side,offsetMm=abs(side),expected=500.,launch=500.)
    mark('accepted',launch=500.,scale=round(scale,3),mode=mode,forward=1.,side=0.)
    if kind=='quiet':mark('impact feedback',count=0,ms=0,strength=0,ns=0)
    else:mark('impact feedback',count=1,ms=15,strength=76,contactDelayMs=30,ns=15000000)
    mark('shaft contact',maxRearMm=12,maxBridgeMm=15,maxFrameMs=15,delivery=8,phase=phase)
    mark('released',phase=0,shots=1)
    mark('left table',initial=100,hp=100,active=0)
    mark('complete',frame=frame+1)
    return sample,('receipt',dict(session=dict(pid=7),passed=True,reply=[]),events)


def event(entry,label):
    return next(e for e in entry[2] if e['label']==label)


def bind(samples,entries):
    contact=dict(contact=True,offsetMm=1.,slopeDeg=0.,leadMs=0.,depthMm=1.,sampleOffsetMm=1.,
                 sampleSlopeDeg=0.,ballMps=1.59,errorPct=.1)
    geometry={k:[contact.copy() for s in samples] for k in ('raw','dense','first','retimed')}
    run=dict(pid=7,schema=2,samples=samples,geometry=geometry,substeps=dict(samples=deepcopy(samples)),
             centralControl=True,accepted=True)
    with patch.object(audit,'sha',return_value='test'):
        return [run],audit.actions([run],entries)


def suite():
    cases=[('free','fullfree'),('instant','normal'),('trigger','left-loss'),('stick','right-loss')]
    cases+=[('front',kind) for kind in sorted(audit.SCENARIOS-{k for _,k in cases})]
    pairs=[attempt(style,kind,frame=10*i+4) for i,(style,kind) in enumerate(cases)]
    entries={str(i):entry for i,(_,entry) in enumerate(pairs)}
    for kind,key in (('quiet','Cue feedback'),('fullfree','Front trigger lock')):
        frame=10*next(i for i,(_,k) in enumerate(cases) if k==kind)+4
        for dt,value in ((-2,'OFF'),(2,'ON')):
            events=[dict(label='begin',case='pool_menu',frame=frame+dt-1),
                    dict(label=key+' '+value,screen='POOL',frame=frame+dt,selected=8,rows=11),
                    dict(label='complete',case='pool_menu',frame=frame+dt+1)]
            entries[kind+value]=('menu',dict(session=dict(pid=7),passed=True,reply=[]),events)
    return [s for s,_ in pairs],entries


class Controls(unittest.TestCase):
    def test_actual_settings_must_bracket_the_shot(self):
        for kind in ('quiet','fullfree'):
            for damage in ('missing','wrong game','wrong order','failed'):
                samples,entries=suite()
                name=kind+'ON'
                if damage=='missing':del entries[kind+'OFF']
                if damage=='wrong game':entries[name][1]['session']['pid']=746
                if damage=='wrong order':entries[name][2][1]['frame']=0
                if damage=='failed':entries[name][1]['passed']=False
                runs,rows=bind(samples,entries)
                bad=next(r for r in rows if r['controls'][2]==kind)
                self.assertIn('setting',bad['failures'])
                self.assertFalse(audit.coverage(runs,rows))

    def test_every_control_and_nonunit_scale(self):
        runs,rows=bind(*suite())
        self.assertTrue(audit.coverage(runs,rows),[(r['controls'],r['failures']) for r in rows if not r['passed']])
        self.assertTrue(all(v['accepted'] for v in audit.verdicts(runs,rows).values()))
        sample,entry=attempt()
        self.assertGreater(abs(500/315-sample['gameBallMps']),.00035)
        event(entry,'accepted')['scale']=1.01
        self.assertIn('launch',bind([sample],{'bad':entry})[1][0]['failures'])

    def test_missing_case_is_a_hold(self):
        runs,rows=bind(*suite())
        for kind in ('pause','quiet','blocked','fullfree','longpause'):
            partial=[r for r in rows if r['controls'][2]!=kind]
            self.assertIn(kind,audit.control_status(runs,partial)['missing'])
            self.assertFalse(audit.coverage(runs,partial))

    def test_timing_rejection_does_not_hide_the_hit(self):
        sample,entry=attempt()
        entry[1].update(passed=False,reply=["('Broken stroke trace', 22, 0.0078395, 0.2959965)"])
        runs,rows=bind([sample],{'paused':entry})
        self.assertTrue(rows[0]['struck'])
        self.assertIn('296.0 ms',rows[0]['reason'])
        self.assertFalse(rows[0]['passed'])

    def test_failed_shot_even_with_successful_retry(self):
        samples,entries=suite()
        s,failed=attempt(frame=250)
        failed[1]['passed']=False
        event(failed,'left table')['hp']=80
        event(failed,'impact feedback')['count']=0
        runs,rows=bind(samples+[s],dict(entries,failed=failed))
        self.assertEqual(set(rows[-1]['failures']),{'receipt','health','feedback'})
        self.assertFalse(audit.coverage(runs,rows))
        self.assertTrue(audit.verdicts(runs,rows)['first']['accepted'])
        self.assertFalse(audit.verdicts(runs,rows)['controls']['accepted'])

    def test_receipt_agreement_does_not_override_physical_transfer(self):
        for changes in (dict(expectedTransfer=.8),dict(expectedLaunch=484.)):
            sample,entry=attempt()
            sample.update(changes)
            runs,rows=bind([sample],dict(wrong=entry))
            self.assertIn('transfer',rows[0]['failures'])
            self.assertFalse(audit.verdicts(runs,rows)['transfer']['accepted'])

    def test_no_hit_and_setup_do_not_consume_next_sample(self):
        _,aborted=attempt(frame=1)
        _,missed=attempt(frame=2)
        s,hit=attempt(frame=3)
        aborted[1]['passed']=missed[1]['passed']=False
        aborted[2][:]=[aborted[2][0],event(aborted,'left table')]
        missed[2][:]=[missed[2][0],dict(label='stroke',traceHits=0,speedMps=None,shots=0),event(missed,'left table')]
        runs,rows=bind([s],dict(hit=hit,missed=missed,aborted=aborted))
        self.assertEqual([r['outcome'] for r in rows],['setup','no hit','hit'])
        self.assertTrue(rows[-1]['passed'])
        self.assertEqual(audit.control_status(runs,rows)['failed'],['missed'])
        event(aborted,'left table')['hp']=99
        self.assertFalse(bind([],dict(aborted=aborted))[1][0]['exempt'])

    def test_negative_receipts_cannot_pass_on_a_success_marker(self):
        for kind,label,patches,reason in [
            ('normal','health during rack',dict(hp=90),'health'),
            ('normal','impact feedback',dict(strength=23),'feedback'),
            ('normal','impact feedback',dict(ns=40000000),'feedback'),
            ('normal','impact feedback',dict(contactDelayMs=180),'feedback'),
            ('normal','lock feedback',dict(count=0),'feedback'),
            ('quiet','impact feedback',dict(count=1),'feedback'),
            ('normal','stroke',dict(shots=2),'motion'),
            ('normal','accepted',dict(forward=0.),'motion'),
            ('normal','shaft contact',dict(maxRearMm=95),'shaft'),
            ('normal','released',dict(phase=1),'release'),
            ('normal','left table',dict(active=1),'exit'),
            ('edge-left','strike transfer',dict(sideMm=-22.),'transfer'),
            ('edge-left','strike transfer',dict(factor=1.),'transfer'),
            ('left-grip-loss','tracking lost',dict(aimValid=False),'tracking'),
            ('right-loss','tracked again',dict(phase=1),'recovery'),
            ('slip','returned after slip',dict(shots=1),'recovery'),
            ('pause','after frame pause',dict(heldFrames=0),'short pause'),
            ('longpause','expired lock',dict(elapsed=.5),'expiry'),
            ('longpause','sweep before release',dict(shots=1),'recovery'),
            ('longpause','new bridge',dict(phase=2),'recovery'),
            ('longpause','replanted',dict(tipMm=4),'replant')]:
            with self.subTest(kind=kind,label=label,patches=patches):
                s,entry=attempt(kind=kind)
                event(entry,label).update(patches)
                row=bind([s],dict(negative=entry))[1][0]
                self.assertIn(reason,row['failures'])
                self.assertFalse(row['passed'])


def comparison_files():
    """A level shot moving along +Y. X carries the signed side offset."""
    scale,cue=.99977,1.15
    side=.022
    radius=12*scale/315
    transfer=round((1+.1406/.54)/(1+.1406/.54+2.5*((side-.007*cue)/radius)**2),6)
    launch=round(315/scale*transfer*2/(1+.1406/.54),3)
    ball=round(launch*scale/315,5)
    center=round(launch*scale/315/transfer,5)
    history=[]
    for qpc in (-25,0,25,50):
        history.append(dict(hz=1000,qpc=qpc,axisX=0,axisY=1,axisZ=0,driveX=0,driveZ=0,
                            driveY=qpc/1000,tipX=-70*side,tipY=70*(qpc/1000-.078),tipZ=0,
                            ballX=0,ballY=0,ballZ=0,latched=1,phase=2,scale=cue,cueScale=cue,
                            tableScale=scale,speed=int(qpc==50)))
    sample=dict(mode='locked',handMps=1.,gameCueMps=1.,tableScale=scale,cueScale=cue,cueRadiusMm=7*cue,
                gameBallMps=ball,centreBallMps=center,transfer=transfer,ballRadiusMm=radius*1000,
                lastStepMs=25.,referenceContact=True,frameLeadMs=0.,referenceBallMps=center,errorPct=0.)
    raw=dict(schema=2,session=dict(pid=7,physical=True,archive='zip'),contacts=[dict(index=3,raw=history)],
             report=[f'speed=1.000 m/s ref=4346 ball={launch} scale=1.000 mode=locked transfer={transfer}'])
    section=dict(samples=[sample],total=1,matched=1,worstPct=0.)
    replay=dict(**section,reference=audit.REV,schema=2,source='test',pid=7,archive='zip',substeps=deepcopy(section))
    angles=dict(source='test',control='test',reference=audit.REV)
    for k,lead in (('raw',0.),('dense',4.16667),('first',7.)):
        angles[k]=[dict(tableScale=scale,cueScale=cue,cueRadiusMm=7*cue,offsetMm=22.,slopeDeg=0.,
                        contact=True,ballMps=ball,errorPct=0.,sampleOffsetMm=22.,sampleSlopeDeg=0.,
                        leadMs=lead,depthMm=radius*1000-28-lead,bracketUs=.015)]
    angles.update(retimed=[dict(angles['first'][0],handMps=1.)],native=[audit.native_timing(history)])
    return dict(strokes=raw,replay=replay,angles=angles)


def replay_files(files):
    def reader(path):
        return deepcopy(files[path.name.split('.')[1]])
    with patch.object(audit,'read',side_effect=reader),patch.object(audit,'sha',return_value='test'):
        return audit.strokes('memory',dict(archive='zip'))


class Comparison(unittest.TestCase):
    def test_crossing_drives_the_same_45ms_window(self):
        files=comparison_files()
        rows=files['strokes']['contacts'][0]['raw']
        self.assertAlmostEqual(audit.axial(rows,7),1.)
        self.assertIsNone(audit.axial(rows,31))
        for bad in ('0',0):
            rows[0]['latched']=bad
            self.assertIsNone(audit.axial(rows,7))
        rows[0]['latched']=1
        with self.assertRaises(RuntimeError):audit.axial(rows,math.nan)
        for method,key,value in (('retimed','handMps',1.1),('retimed','leadMs',6),
                                 ('native','handMps',0.),('native','leadMs',20.)):
            changed=deepcopy(files)
            changed['angles'][method][0][key]=value
            with self.assertRaises(ValueError):replay_files(changed)
        del files['angles']['native']
        with self.assertRaises(ValueError):replay_files(files)
        del files['angles']['retimed']
        self.assertFalse(replay_files(files)['accepted'])

    def test_phase_grid_is_diagnostic_and_bound_to_each_shot(self):
        files=comparison_files()
        ball=files['angles']['raw'][0]['ballMps']
        depth=files['angles']['raw'][0]['depthMm']
        grids=[]
        for hz in (72,80,90,120,240,480,960):
            probes=[dict(contact=False) for i in range(8)]
            probes[1]=dict(contact=True,leadMs=125/hz,ballMps=ball/1.3,errorPct=30.,depthMm=depth-125/hz)
            grids.append(dict(hz=hz,probes=probes))
        files['angles']['phases']=[dict(index=0,grids=grids)]
        self.assertTrue(replay_files(files)['accepted'])
        for key in ('leadMs','errorPct','depthMm','ballMps'):
            bad=deepcopy(files)
            bad['angles']['phases'][0]['grids'][0]['probes'][1][key]+=.5
            with self.assertRaises(ValueError):replay_files(bad)
        grids[-1]['probes'].pop()
        with self.assertRaises(ValueError):replay_files(files)
        files['angles']['phases']=[]
        with self.assertRaises(ValueError):replay_files(files)

    def test_recording_with_only_misses(self):
        files=comparison_files()
        files['strokes'].update(contacts=[],report=[])
        data=json.dumps(files['strokes'])
        source,target=Mock(),Mock()
        source.read_text.return_value=data
        source.read_bytes.return_value=data.encode()
        with patch('builtins.print'):replay(source,target)
        files['replay']=json.loads(target.write_text.call_args.args[0])
        files['replay']['source']='test'
        files['angles'].update(raw=[],dense=[],first=[],retimed=[],native=[])
        run=replay_files(files)
        self.assertFalse(run['accepted'])
        _,entry=attempt()
        entry[1]['passed']=False
        entry[2][:]=[entry[2][0],dict(label='stroke',traceHits=0,speedMps=None,shots=0),event(entry,'left table')]
        with patch.object(audit,'sha',return_value='test'):
            rows=audit.actions([run],dict(miss=entry))
        grades=audit.verdicts([run],rows)
        self.assertEqual(grades['controls']['noHits'],['miss'])
        self.assertFalse(grades['shot']['accepted'])
        self.assertFalse(grades['raw']['accepted'])

    def test_separate_scale_and_crossing_geometry(self):
        files=comparison_files()
        rows=files['strokes']['contacts'][0]['raw']
        self.assertEqual(scales(rows[-1]),(.99977,1.15))
        self.assertEqual(scales(dict(scale=.91)),(.91,1.))
        for bad in (dict(cueScale=1.),dict(tableScale=1.,cueScale=-1.),dict(scale=math.nan)):
            with self.assertRaises(RuntimeError):scales(bad)
        self.assertAlmostEqual(audit.measured(rows,7)['gapMm'],35)
        self.assertAlmostEqual(audit.measured(rows,7)['sideMm'],22)
        self.assertTrue(replay_files(files)['accepted'])
        for k,v in (('cueRadiusMm',7.),('sampleOffsetMm',21.),('leadMs',8.),('bracketUs',.1),('depthMm',9.)):
            with self.subTest(field=k):
                changed=deepcopy(files)
                changed['angles']['first'][0][k]=v
                with self.assertRaises(ValueError):replay_files(changed)
        for key in ('raw','dense'):
            changed=deepcopy(files)
            changed['angles'][key]=changed['angles']['first']
            with self.assertRaisesRegex(ValueError,'sampling time'):replay_files(changed)

    def test_each_method_must_pass_independently(self):
        for method in ('raw','dense','first','retimed','centre','centreDense'):
            with self.subTest(method=method):
                files=comparison_files()
                if method.startswith('centre'):
                    section=files['replay'] if method=='centre' else files['replay']['substeps']
                    section.update(matched=0,worstPct=None)
                    section['samples'][0].update(referenceContact=False)
                else:
                    files['angles'][method][0].update(contact=False)
                    if method=='first':files['angles']['retimed'][0].update(contact=False)
                run=replay_files(files)
                self.assertFalse(run['accepted'])
                result=audit.verdicts([run],[])
                for key in ('raw','dense','first','retimed','centre','centreDense'):
                    self.assertEqual(result[key]['accepted'],method!=key and (method,key)!=('first','retimed'))

    def test_page_shows_failed_transfer_and_raw_outlier(self):
        samples,entries=suite()
        event(entries['0'],'strike transfer')['factor']=.5
        runs,rows=bind(samples,entries)
        runs[0]['geometry']['raw'][0]['errorPct']=6.
        grades=audit.verdicts(runs,rows)
        self.assertFalse(grades['raw']['accepted'])
        self.assertTrue(grades['dense']['accepted'] and grades['first']['accepted'])
        self.assertFalse(grades['transfer']['accepted'])
        records=[dict(table=name,firstMs=.5,stopMs=1.) for name in ('nine-foot','saloon')]
        data=dict(actions=rows,replay=runs,build=dict(archive='test'),game=dict(runs=records))
        n=len(rows)
        total=dict(verdicts=grades,revision=audit.REV,accepted=False,matched=n,dense=n,error=6.,within=n-1,
                   worst=0.,denseError=.1,offset=22.,first=n,firstError=.1,offline=1,modes=dict(free=1,locked=n-1))
        rendered=page(data,total)
        for text in ('Overall hold','Original intervals · <span class="fail">Hold','Finer steps · <span class="pass">Pass',
                     'First crossing · <span class="pass">Pass','Transfer factor · <span class="fail">Hold',
                     '+6.00%','axial depth 1.00 mm','Check transfer'):
            self.assertIn(text,rendered)


if __name__=='__main__':
    unittest.main()
