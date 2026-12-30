'''Condense current 1.3.1 receipts. Private QA results only.

A successful run is a consistency check. It does not declare headset readiness
or a clean application exit. Only the supplied final-eye takes are copied.
'''
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import zipfile
from installer_loadout import base_files,correct_order,selected_files,simulator_digest

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work/release-audit'
OUT=ROOT/'outputs/FC-1.3.1-Review'
PACKAGE=ROOT/'outputs/Filthy Casuals TTWVR 1.3.1 - Terminal.zip'
HOST='08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'
GAME='518c87f58a6c4d9826e9ef8fbb7f4213882fa70822675610d45aea2464502a57'
REFERENCE='af1b7415daadc21a227372f3ca403244a3ab4e74'


def need(ok,why):
    if not ok:raise ValueError(why)


def safe(path):
    need(path.resolve()==path and not path.is_symlink(),f'Unexpected path {path}')
    return path


def digest(path):
    with safe(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def read(path):
    return json.loads(safe(path).read_text(encoding='utf8'))


def token(name):
    need(re.fullmatch(r'[a-z0-9-]{1,58}',name),'Use a local test label')
    return name


def verify_session(data,archive,dlls):
    need(data['host']=='1.3.1' and data['hostSha']==HOST and data['exe']==GAME and data['archive']==archive,
         'Wrong package or game')
    need(not any(k in data for k in ('tour','bikes','reader')),'Separate add-on session')
    need(type(data.get('pid')) is int and data['pid']>0,'Missing game process')
    route=data.get('route')
    libs,plugins=selected_files(base_files(PACKAGE,archive),route,data.get('choices',''))
    need('seatedcontrols.dll' in libs and set(libs.items())<=dlls,'Missing core libraries')
    libs.update({'ttwvr.dll':HOST,'bvr_xrsim32.dll':simulator_digest(ROOT)})
    need(data.get('modules')==libs,'Different installed modules or simulator')
    order=data.get('plugins')
    need(correct_order(order) and {n.casefold() for n in order}==plugins,'Different plugins or order')


def details(m):
    # Time offsets and observations. Exclude local paths, full menu dumps,
    # unbounded trace rows, user-entered strings and player save state.
    data={k:m[k] for k in ('t','frame','label','shots','phase','style','turn','sideAngle',
        'frontDriftMm','returnMm','tipDriftMm','angleDrift','poses','contactFrameMs','driftDegrees',
        'speedMps','traceHits','duration','maxRearMm','maxBridgeMm','delivery','maxFrameMs','active',
        'page','total','which','onArm','arm','rows','screen','mode','selected','selection','visible',
        'latched','score','lane','ready','released','travel','rise','distance','driving','piloting',
        'height','reason','elapsed','game','partial','winner','result','board','played','miscues',
        'rejected','input','clips','frames','focus','heldFrames','fps','count','direction','angle',
        'pageCount','bank','slot','control','hand','initial','remaining','state','actual','menu',
        'original','row','alternate','ms','strength','lock','forward','side','gripErrorMm','drawMm',
        'held','empty','other','ns','contactDelayMs','mode','launch','scale','points','mps','lampBound','headFound','nativeOn','angleDegrees',
        'room','name','cell','levelSpots','tableHits','table','pilot','releasedMs')
        if k in m and isinstance(m[k],(bool,int,float,str)) and len(str(m[k]))<=110}
    for key,fields in (
            ('controls',('state','selection','library','confirm','clips','arm')),
            ('photo',('status','rendered','displayed','savedProof')),
            ('movie',('frames','restoredFrames','copies','status','maxRenderUs')),
            ('decode',('frame',))):
        src=m.get(key)
        if isinstance(src,dict):
            data[key]={k:src[k] for k in fields if type(src.get(k)) in (bool,int,float)}
    if m['label']=='rail survey':
        data['spots']=[bool(p['clear']) for p in m['readings']]
        data['probes']=m['probes']
    if m['label']=='tab cycle':
        data['titles']=list(m.get('titles',[]))
    if m['label'] in ('pool controls','parity'):
        for key in ('rows','values','titles','pages'):
            if key in m and isinstance(m[key],list) and all(isinstance(v,str) and len(v)<90 for v in m[key]):
                data[key]=m[key]
    if m['label']=='light results':
        data.update({k:v for k,v in m.items() if type(v) is bool})
    if m['label']=='match':
        for k in ('result','board','played','swings'):data[k]=m[k]
    return data


def record(payload,archive,dlls,tests):
    s=payload['session']
    verify_session(s,archive,dlls)
    m=payload.get('markers') or payload.get('events')
    need(m and m[0]['label']=='begin' and m[0]['pid']==s['pid'] and m[0]['case'] and
         sum(e['label']=='begin' for e in m)==1,'Unexpected case start')
    success=(payload['reply']==[] and m[-1]['label']=='complete' and m[-1]['case']==m[0]['case'])
    if 'passed' in payload:need(success==payload['passed'],'Inconsistent case')
    key=str(s['pid'])
    if key in tests['sessions']:need(tests['sessions'][key]==s,'PID reused with a different package')
    tests['sessions'][key]=s
    record=dict(session=key,case=' '.join([m[0]['case'],*m[0]['args']]),passed=success,
                events=[details(e) for e in m])
    if not success:
        # Keep a short failure type without the game state, paths or local data.
        reply=str((payload.get('reply') or ['incomplete'])[0]).strip("(' ")
        reason=re.split(r"['\\:\[\{]",reply,1)[0].strip()
        record['reason']=reason[:90] if re.fullmatch('[a-zA-Z0-9 .,()/+-]+',reason) else 'incomplete'
    return record


def evidence(video,tests,archive,dlls,copies):
    key,sep,name=video.partition('=')
    if not sep:name=key
    raw=safe(WORK/(token(key)+'.mp4'))
    clip=safe(OUT/(token(name)+'.mp4'))
    payload=read(WORK/(key+'.check.json'))
    case=record(payload,archive,dlls,tests)
    cap=payload['capture']
    need(payload['label']==key and case['passed'] and payload.get('sameSession') and payload.get('accepted') and
         cap['source']=='private simulator final composited stereo' and cap['eye'] in ('stereo','right') and
         not cap['audio'] and str(cap['pid'])==case['session'] and
         payload['stereoPairs']==payload['frameCount']>0 and not payload['gaps'] and
         payload['duplicates']<payload['frameCount'] and
         digest(raw if raw.exists() else clip)==payload.get('videoSha256'),'Unverified video '+key)
    need(name not in tests['takes'],'Repeated video name')
    case.update(file=clip.name,sha256=payload['videoSha256'],width=cap['width'],height=cap['height'],
                frames=payload['frameCount'],duplicates=payload['duplicates'],eye=cap['eye'],fps=cap['fps'])
    if case['case'].startswith('pool_game '):
        # The native script increments the count at impact. Keep only the
        # first observation per shot. Never infer missing shots for the UI.
        seen=set()
        case['chapters']=[]
        for sample in payload.get('table',[]):
            shot=sample.get('shots')
            if not shot or shot in seen:continue
            seen.add(shot)
            case['chapters'].append(dict(label='Shot '+str(shot),t=sample['t']))
    camera=WORK/(key+'.camera.json')
    if camera.is_file():
        data=read(camera)
        src=safe(WORK/(key+'.camera.mp4'))
        dst=safe(OUT/'robot-view.mp4')
        save=next((e['movie'] for e in case['events'] if 'movie' in e),{})
        need(case['case']=='navigate arm record' and str(data['pid'])==case['session'] and
             data['archive']==archive and data['frames']==save.get('frames')==save.get('restoredFrames')
             and data['frames']>0 and save.get('status')==0 and
             data['sha256']==digest(src if src.exists() else dst) and
             not any('camera' in t for t in tests['takes'].values()),'Invalid Eyebot export')
        case['camera']=dict(file=dst.name,**data)
        if src.exists():copies.append((src,dst,data['sha256']))
    tests['takes'][name]=case
    if raw.exists():copies.append((raw,clip,case['sha256']))


def audit(args):
    safe(WORK)
    safe(OUT).mkdir(exist_ok=True)
    archive=digest(PACKAGE)
    copies=[]
    tests=dict(archive=archive,filename=PACKAGE.name,acceptance='Simulator only',
               sessions={},cases={},takes={},traces={},physics={})
    with zipfile.ZipFile(PACKAGE) as z:
        names=z.namelist()
        need(len(names)==len(set(k.casefold() for k in names)),'Duplicate paths')
        tests['members']=len(names)
        dlls={(p.split('/')[-1].lower(),hashlib.sha256(z.read(p)).hexdigest())
              for p in names if p.lower().endswith('.dll')}
    if not args.preview:
        mo=read(OUT/'mo2-receipt.json')
        names={'quick','limited','poolonly','extended','custom','optional','guide','bundles','preview','all'}
        need(mo['archive']==archive and set(mo['tests'])==names and mo['tests']['custom']['backChecked'] and
             mo['tests']['preview']['previewLocked']>0,
             'Run the current MO2 suite')
        for name,item in mo['tests'].items():
            need(item['files']>0 and item['pages']>0 and not any(item[k] for k in ('missing','changed','extra')),
                 'Unexpected MO2 results for '+name)
        tests['mo2']=mo
    for path in sorted(WORK.glob('*.diag.json')):
        data=read(path)
        if data.get('session',{}).get('archive')!=archive or any(k in data.get('session',{}) for k in ('reader','tour','bikes')):continue
        if (data.get('markers') or [{}])[0].get('case') in ('sites','entrance','pan','tour'):continue
        case=record(data,archive,dlls,tests)
        tests['cases'][token(path.name[:-len('.diag.json')])]=case
    for path in sorted(WORK.glob('*.check.json')):
        data=read(path)
        if data.get('session',{}).get('archive')!=archive or any(k in data.get('session',{}) for k in ('reader','tour','bikes')) or data.get('accepted'):continue
        # Failed takes are counted, never promoted to a review video. Preserve
        # the last observed match count without retaining the failed media.
        key='take-'+token(data['label'])
        if not data.get('events'):continue
        result=record(data,archive,dlls,tests)
        if result['passed']:
            result.update(passed=False,reason='Recording did not meet the final-eye checks')
        last=max((m.get('shots',0) for m in data.get('table',[])),default=0)
        if last:result['lastShot']=last
        need(key not in tests['cases'],'Two checks share a name')
        tests['cases'][key]=result
    for video in args.take:evidence(video,tests,archive,dlls,copies)
    for name in args.replay:
        d=read(WORK/(token(name)+'.replay.json'))
        need(d['archive']==archive and str(d['pid']) in tests['sessions'] and d['reference']==REFERENCE and
             d['total']==len(d['samples'])>0 and d['matched']==sum(s['referenceContact'] for s in d['samples']),
             'Unexpected replay '+name)
        if 'substeps' in d:
            sub=d['substeps']
            need(sub['total']==len(sub['samples'])==d['total'] and
                 sub['matched']==sum(s['referenceContact'] for s in sub['samples']) and
                 all(a['handMps']==b['handMps'] and a['gameBallMps']==b['gameBallMps']
                     for a,b in zip(sub['samples'],d['samples'])),'Wrong resampled inputs')
        tests['traces'][name]=d
    for name in args.physics:
        d=read(WORK/(token(name)+'-compare.json'))
        need(d['archive']==archive and d['hostSha']==HOST and d['gameSha']==GAME and
             d['reference']==REFERENCE and ('filthycasualpool.dll',d['pool']) in dlls and
             len({(r['table'],r['shot']) for r in d['runs']})==20==len(d['runs']),'Unexpected benchmark '+name)
        tests['physics'][name]=d
    need(tests['sessions'] and digest(PACKAGE)==archive,'Missing evidence or installer changed')
    text=json.dumps(tests,indent=2,allow_nan=False)+'\n'
    if not args.preview:
        for src,dst,sha in copies:
            tmp=safe(dst.with_suffix('.pending'))
            stream=tmp.open('xb')
            try:
                with stream as f,src.open('rb') as source:
                    shutil.copyfileobj(source,f)
                need(digest(tmp)==sha,'Copy failed')
                os.replace(tmp,dst)
            finally:tmp.unlink(missing_ok=True)
        output=safe(OUT/'verified.json')
        temp=safe(output.with_suffix('.pending'))
        with temp.open('x',encoding='utf-8') as stream:stream.write(text)
        os.replace(temp,output)
    print(archive,len(tests['sessions']),'sessions',len(tests['cases']),'cases',
          sum(not r['passed'] for r in tests['cases'].values()),'failed attempts',len(tests['takes']),'final-eye videos')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--take',action='append',default=[],help='reviewed raw capture label or label=release-name')
    cli.add_argument('--replay',action='append',default=[],help='pool_controller_replay label')
    cli.add_argument('--physics',action='append',default=[],help='pool_live_check label before -compare.json')
    cli.add_argument('--preview',action='store_true',help='Check only, without requiring MO2 or writing outputs')
    audit(cli.parse_args())
