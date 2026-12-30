"""Run isolated, serial expansion playtests. Retain only current-build summaries.

Use the same verified in-process candidate checks as the core feature suite.
Omit --run to check the fingerprints and print the plan without launching.
"""
import argparse
import hashlib
import json
import os
from datetime import datetime,timezone
from pathlib import Path
import re
import runpy
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from wastes.crosscountry.records import DATA,OUT,ESP
suite=runpy.run_path(str(ROOT/'tests/filthy-candidate.py'))
import fc_session
import ttr_release as ttr_host
REPORT=OUT/('The-Long-Haul-Checks-1.3.json' if ttr_host.VERSION=='1.3' else 'The-Long-Haul-Checks.json')

def fingerprint():
    h=hashlib.sha256()
    for path in sorted(DATA.rglob('*')):
        if path.is_file():
            h.update(path.relative_to(DATA).as_posix().encode()+b'\0')
            h.update(bytes.fromhex(suite['sha'](path)))
    return h.hexdigest()

def arguments(packaged):
    routes={'command':[], 'pause':['--pause-quit'], 'title':['--pause-quit','--return-first']}
    route=os.environ.get('FC_WASTE_QA_QUIT','command')
    if route not in routes:raise ValueError('Unknown QA quit path')
    return (suite['common']+['--paper-test','--the-long-haul']+
            (['--waste-packaged'] if packaged else [])+routes[route])

def settings(packaged):
    args=arguments(packaged)
    files,env=suite['candidate'](args)
    files.update(payload=fingerprint(),plugin=suite['sha'](DATA/ESP))
    files['privateVfs']=env.get('FC_QA_PRIVATE_VFS')=='1'
    files['heapSetting']=env.get('FC_WASTE_QA_HEAP','default')
    files['quitRoute']=env.get('FC_WASTE_QA_QUIT','command')
    files['testSources']=hashlib.sha256(b''.join(
        path.read_bytes() for path in sorted([*ROOT.glob('tests/waste*.py'),
                                              *ROOT.glob('tests/fixtures/FCW*Probe.txt'),
                                              ROOT/'tests/usvfs_launch.py',
                                              ROOT/'tests/private-playtest.py']))).hexdigest()
    if packaged:
        from wastes.crosscountry.installer import PACKAGE
        files['package']=suite['sha'](PACKAGE)
    return files,env

def run(native,case,packaged):
    if (ROOT/'work/private-playtest').exists():raise RuntimeError('Private session already in use')
    args=arguments(packaged)
    files,env=settings(packaged)
    env['FC_WASTE_CASE']=case
    env['FC_QA_EXPECTED_WASTE']=files['payload']
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    cmd=[sys.executable,'-B','-u','tests/private-playtest.py',str(native),*args]
    count=0
    checks=[]
    scenarios=[]
    exits=[]
    rejects=[]
    evidence=[]
    images=[]
    failed_views=[]
    actions=[]
    # --the-long-haul owns the private lock across the cold-start pair in
    # private-playtest.py. Acquiring it again here would block our child.
    busy=False
    with subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
               text=True,errors='replace') as child:
        for line in child.stdout:
            message=line.strip()
            if 'fc_session.Busy:' in message:busy=True
            m=re.fullmatch(r'The Long Haul (\w+) (\d+) (\d+) assertions passed',message)
            if m and m[1]==case:
                count+=int(m[3])
                checks.append(int(m[3]))
            if message.startswith('Actions finished with missing views '):actions.append(len(scenarios))
            if message.startswith('Scenario completed '):scenarios.append(message.endswith(' True'))
            if message.startswith('Missing stereo view '):failed_views.append(message.split()[-1])
            if message.startswith('Game exit '):exits.append(message)
            if message.startswith('Composed pair '):images.append(message.split()[2])
            if re.search(r'^\w*(Error|Exception):',message):rejects.append(message[:340])
            if message.startswith(('Game heap ','Shop steps ','Shop return ','Shop loot ','Shop failure ','Shop yard ',
                      'Shop focus drift ','Shop inert ','Shop path ','Street take ','Street actor ',
                      'Street exit ','Street reply ','Street barter ','Inquiry result ',
                      'Garden harvested ','Garden craft ','Garden failure ','Garden first response ',
                      'Road samples ','Road condition ','Road arrival ','Road leg ','Road interruption ',
                      'Road pause ','Road resume ','Steering contact ',
                      'Native room ','Native dialogue ','Native item ','Native return ','Native visit failure ',
                      'Street walk ','Border ','Road entry ','Upper crossing ','Lower crossing ','Wire hit ',
                      'Map cursor ','Road result ','Controller freight ','Road hit ','Night ','Fatal ','Stranded ',
                      'West Pass ','Road pair written ','Save after restart ','Verified crossing, ',
                      'Used ','Dialogue result ','The Long Haul ','Rejected for ','Scenario completed ','Game exit ',
                      'Expedition ','Run result ','Patrol ','Survey result ')):
                evidence.append(message[:240])
            print(line,end='',flush=True)
    if busy:raise fc_session.Busy('The private game slot is occupied')
    if not scenarios and not checks:raise RuntimeError('Fixture did not reach the game')
    need=2 if case in ('reload','departure') else 1
    finished=scenarios==[True]*need and not failed_views
    play=(len(scenarios)==need and all(ok or i in actions for i,ok in enumerate(scenarios)) and
          len(checks)==need and min(checks)>0)
    shutdown=exits==['Game exit 0x00000000 forced=False clean=True']*need
    ok=play and finished and shutdown and child.returncode==0 and not rejects
    name=('package-' if packaged else 'local-')+case
    if files['heapSetting']!='default':name+='-heap'+files['heapSetting']
    if files['quitRoute']!='command':name+='-'+files['quitRoute']
    prior={k:v for k,v in json.loads(REPORT.read_text(encoding='utf8')).items()
           if v.get('scenarios') or v.get('checks')} if REPORT.exists() else {}
    prev=prior.get(name,{})
    totals=dict(tries=0,play=0,clean=0,both=0)
    if prev.get('files')==files:totals.update(prev.get('attempts',{}))
    for k,v in zip(totals,(1,play,shutdown,ok)):totals[k]+=int(v)
    prior[name]=dict(files=files,started=stamp,args=args,case=case,checks=checks,assertions=count,
                     scenarios=scenarios,process=child.returncode,play=play,shutdown=shutdown,passed=ok,
                     exits=exits,errors=rejects[-6:],observations=evidence[-100:],eyeReviews=images,
                     missingViews=failed_views,
                     attempts=totals)
    tmp=REPORT.with_suffix('.tmp')
    tmp.write_text(json.dumps(prior,indent=2),encoding='utf8')
    tmp.replace(REPORT)
    print('Case summary',name,'gameplay',play,'quit',shutdown,'assertions',count,'overall',ok,flush=True)
    return ok

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cases',nargs='+')
    cli.add_argument('--packaged',action='store_true')
    cli.add_argument('--native',type=Path)
    cli.add_argument('--run',action='store_true')
    config=cli.parse_args()
    if config.run and (not config.native or not config.native.is_dir()):cli.error('Specify --native')
    if any(not re.fullmatch(r'[a-z][a-z0-9-]{0,32}',s) for s in config.cases):cli.error('Bad case name')
    if not config.run:
        files,_=settings(config.packaged)
        print('Candidate',files['plugin'],'simulator',files['simulator'])
        print(*config.cases)
        return 0
    failed=False
    for case in config.cases:
        failed|=not run(config.native.resolve(),case,config.packaged)
    return int(failed)

if __name__=='__main__':
    try:sys.exit(main())
    except fc_session.Busy as exc:
        print(str(exc),flush=True)
        sys.exit(2)
