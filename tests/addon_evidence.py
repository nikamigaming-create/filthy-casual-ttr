"""Recreate local add-on evidence from the simulated game and its exact loadout.

Only observations from the current builds and identified game processes count.
The supported base game and TTWVR adapter are checked by qa_terminal_report.
No external scene, proxy or game-window frame can enter these films.
"""
from collections import defaultdict
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
import qa_terminal_report as qa
from installer_loadout import correct_order

ROOT,RAW,OUT,need,read,sha=qa.ROOT,qa.RAW,qa.OUT,qa.need,qa.read,qa.sha
TOUR=ROOT/"build/table-tour/FC Table Tour - Powered QA.zip"
RIDE=ROOT/"build/vehicle-vr/roadside-local.json"


def runtime_files(manifest,ride):
    """Identify every library and game plugin on the complete Archery route."""
    expected={}
    plugins=set()
    def add(path,digest):
        name=Path(path).name.casefold()
        if name.endswith('.dll'):expected[name]=digest
        if name.endswith('.esp'):plugins.add(name)
    for kind in ('archive','reader'):
        with ZipFile(ROOT/'outputs'/qa.FILES[kind]) as package:
            for member in package.namelist():
                if kind=='archive' and member.startswith('Standard/'):continue
                if member.casefold().endswith(('.dll','.esp')):
                    add(member,hashlib.sha256(package.read(member)).hexdigest())
            if kind=='archive':
                need(len(ride['bridges'])==3 and all(hashlib.sha256(package.read(k)).hexdigest()==v
                     for k,v in ride['bridges'].items()),'Different bike input bridge in base')
    for files in (manifest['files'],ride['files']):
        for path,digest in files.items():add(path,digest)
    runtime=ROOT/'xrsim/runtime.json'
    path=read(runtime)['runtime']['library_path']
    need((runtime.parent/path).resolve()==ROOT/'xrsim/build/bvr_xrsim32.dll','Use the checkout XR simulator')
    expected['bvr_xrsim32.dll']=sha(runtime.parent/path)
    expected['ttwvr.dll']=qa.HOST['hostSha']
    need(len(expected)==15 and len(plugins)==13 and
         {'seatedinput.dll','filthycasualvehiclesinput.dll','robcofilthyqa.dll'}<=expected.keys(),
         'Unexpected full-stack selection')
    return expected,plugins


def verify_runtime(session,requirements,key):
    expected,plugins=requirements
    need(session.get('route')=='all' and not session.get('choices') and session.get('modules')==expected,
         'Different modules or route',key)
    order=session.get('plugins',{})
    need(correct_order(order) and {name.casefold() for name in order}==plugins,'Different game plugins or order',key)
    need(type(session.get('pid')) is int and session['pid']>0,'Missing process identity',key)


def current(*,challenge=False):
    manifest=read(TOUR.with_suffix('.json'))
    ride=read(RIDE)
    base={k:sha(ROOT/'outputs'/f) for k,f in qa.FILES.items()}
    need(manifest['archive']==sha(TOUR) and manifest['parent']==base.pop('tour') and
         manifest['base']==base['archive'] and manifest['host']==ride['runtime']==qa.HOST['hostSha'],
         'Different tour, base or TTWVR version')
    models=manifest['prizes']
    need(len(models)==86 and [m['serial'] for m in models]==list(range(1,87)) and
         sum(m['enabled'] for m in models)==83 and len(manifest['art'])==64,
         'A probe or incomplete model build cannot be used')
    with ZipFile(TOUR) as z:
        need(z.testzip() is None and len(z.namelist())==len(manifest['files']) and
             {k:hashlib.sha256(z.read(k)).hexdigest() for k in z.namelist()}==manifest['files'],
             'Archive contents changed')
    for p,h in ride['source'].items():
        path=ROOT/p
        need(path.resolve().is_relative_to(ROOT) and sha(path)==h,'Recipe changed',p)
    for f,h in ride['files'].items():
        path=RIDE.with_suffix('')/f
        need(path.resolve().is_relative_to(RIDE.with_suffix('')) and sha(path)==h,'Bike files changed',f)
    requirements=runtime_files(manifest,ride)
    build={**qa.HOST,**base,'tour':manifest['archive'],'bikes':sha(RIDE)}
    if challenge:
        from guest_update import NAME, validate, RECEIPT
        patch=validate(read(RECEIPT))
        expected,_=requirements
        need(expected[NAME]==patch['before'],'Different parent for guest update')
        expected[NAME]=patch['after']
        build.update(challenge=patch['sha256'],kit=patch['base'])
    entries={}
    for suffix in ('.diag.json','.check.json'):
        for p in RAW.glob('*'+suffix):
            r=read(p)
            session=r.get('session',{})
            # A display-time experiment has a different simulator DLL. Its
            # receipts must never award a mark in the release checklist.
            if 'frameTest' in session:continue
            if ('challenge' in session)!=challenge:continue
            if any(session.get(k)!=val for k,val in build.items()):continue
            verify_runtime(session,requirements,p)
            key=p.name[:-len(suffix)]
            events=r.get('markers',r.get('events',[]))
            need(key not in entries,'Duplicate case name',key)
            if qa.check_record(r):
                need(events[0]['label']=='begin' and events[0]['pid']==session['pid']
                     and events[-1]['label']=='complete','Partial event set',key)
            entries[key]=(p,r,events)
    need(entries,'No results from the exact add-on builds')
    return build,entries,models


def validate_film(kind,chapters,entries,timeline):
    inside=[]
    for segment in timeline:
        _,r,events=entries[segment['label']]
        need(r['case']==('tour' if kind=='cues' else 'field'),'Wrong feature')
        for e in events:
            if segment['sourceFirst']<=e['t']*24<segment['sourceStop']:
                inside.append((segment['label'],e))
    def only(key,label):return [e for k,e in inside if k==key and e['label']==label]
    def one(key,label):
        matches=only(key,label)
        need(len(matches)==1,key,label)
        return matches[0]
    def find(label):
        keys={k for k,e in inside if e['label']==label}
        need(keys,'Missing scene',label)
        return keys
    if kind=='cues':
        for k in find('pocket'):
            closed=one(k,'pocket')
            need(closed['copies']==1 and closed['selfAfter']==closed['selfBefore'] and
                 not closed['guard'] and not closed['out'],'Unsafe stow',k)
        for k in find('drill scored'):
            hits=one(k,'drill scored')
            stowed=one(k,'after stow')
            # Leave the automatic fixture cleanup outside the cut. Still
            # require a final health and inventory read after its completion.
            result,=[e for e in entries[k][2] if e['label']=='range closed']
            need(result['frame']>=stowed['frame'] and result['hp']==stowed['hp'] and
                 stowed['cues']==1 and not stowed['guard'],'Cleanup check changed',k)
            actors=only(k,'drill hit')
            swings=[e for e in only(k,'drill sweep') if e['after']<e['before']]
            need(hits['count']==3 and hits['serial']==14 and len(actors)==len(swings)==3 and
                 len({e['actor'] for e in actors})==3 and result['copies']==1 and not result['protected'],
                 'Need three separate laser cue hits and clean stow',k)
            for i,(a,s) in enumerate(zip(actors,swings,strict=True)):
                need(a['number']==s['number']==i and a['actor']==s['target']
                     and s['attacker']=='00000014' and s['inventory']==1 and result['hp']==s['player']
                     and int(s['weapon'],16)&0xffffff==0x80c and s['after']==hits['remaining'][i],
                     'Target or attacker changed',i)
    else:
        for chapter,segment in zip(chapters,timeline,strict=True):
            _,_,events=entries[segment['label']]
            ext=[e for e in events if e['label']=='separate camera']
            if not ext:continue
            end=[e for e in events if e['label']=='headset view restored']
            need(len(ext)==len(end)==1 and 'external' in ext[0]['view'] and
                 ext[0]['t']*24<segment['sourceFirst']<segment['sourceStop']<end[0]['t']*24 and
                 'outside view' in ' '.join(chapter['title']).lower(),'Unlabelled external shot')
        for k in find('corner result'):
            r=one(k,'corner result')
            need(0<=min(r['palmMM']) and max(r['palmMM'])<8 and min(r['palmSamples'])>=25 and
                 r['travel']>90 and r['hp'][0]==r['hp'][1] and r['fuel'][0]>r['fuel'][1] and
                 r['degrees'][0]<-1.2 and r['degrees'][1]>1.2,'Unverified turning',k)
        issued=[e for _,e in inside if e['label']=='machine issued']
        need(any(e['before']==e['after']+1 and e['receipt']['fuel']==1000 and
                 e['originalSuppressed'] for e in issued),'Missing manual first fill')
        find('seat saved')
        find('relatched')
        find('backing result')
        find('no clutch')
        need({e['frameType']for _,e in inside if e['label']=='corner result'}=={1,2,3},'Missing ride')
        need(any(e['fuel']==[0,0] and e['distance']<3 for _,e in inside if e['label']=='ride result'),
             'Need a stationary empty-tank check')
        from roadside_report import collect
        report=collect(True)
        keys={k for k,e in inside}
        need(any({r['repair'],r['adjust'],r['retrieve']}<=keys for r in report['garage']),
             'Film does not show the same garage test')


def film(kind,plan=False):
    import qa_terminal_reel as reel
    build,entries,_=current()
    chapters=read(RAW/f'chapters-{kind}.json')['chapters']
    for chapter in chapters:chapter['badge']=kind
    title,stem={'cues':('Table Tour | Powered cues','Power-Up'),
                'bikes':('Roadside motorcycles','Road-Test')}[kind]
    def verify(timeline):validate_film(kind,chapters,entries,timeline)
    if plan:
        verify([reel.source(c,entries)[1] for c in chapters])
    reel.render(chapters,entries,build,OUT,stem,stem+'-manifest',title,verify,plan)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument("kind",choices=['cues','bikes','audit'])
    parser.add_argument('--plan',action='store_true')
    args=parser.parse_args()
    if args.kind=='audit':
        build,entries,models=current()
        print('Matching cases',len(entries),'from',len(set(r['session']['pid'] for p,r,e in entries.values())),'launches')
    else:film(args.kind,args.plan)
