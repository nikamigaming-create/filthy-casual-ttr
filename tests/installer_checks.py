'''Run one or more controller cases without recording on the private package session.
Print a short result and replace one small receipt per case in fixed QA scratch.
Usage: python -B tests/installer_checks.py "navigate arm tabs" "navigate full tabs"
'''
import argparse
import hashlib
import json
from pathlib import Path
import re
import time

from picture_director import ROOT,SESSION,send
from installer_take import RAW,GAME,read,session_archive

METHODS={
    'terminal','core','frame_clock','lamp','parity','wheels','navigate','bot','pool_hands','pool_menu',
    'pool_game','pool_resume','pool_lean','pool_walk_out','pool_bump','pool_long_think',
    'pool_reload','pool_die','pool_seat','stocked','field','venue','sites','entrance','pan','tour',
}
NOTES={'match','through contact','steering','free contact','stroke','frame gate','back in match',
       'tab cycle','light results','stow','after frame pause','tracking lost','backstroke','released',
       'parent','complete','parity','saved','cancel keeps clip','pool controls','accepted','off line','shaft contact'}

def require(ok,why):
    if not ok:raise RuntimeError(why)

def run(case,label=None,timeout=240):
    parts=case.split()
    require(parts and parts[0] in METHODS and all(re.fullmatch(r'[a-zA-Z0-9_.-]+',s) for s in parts),
            'Expected a private installer test case')
    label=label or '-'.join(parts).lower().replace('_','-').replace('.','-')
    require(re.fullmatch('[a-z0-9-]{1,58}',label) and 5<=timeout<=2400,'Invalid label or duration')
    live=read(GAME/'live.json')
    require(GAME.resolve()==GAME and RAW.resolve()==RAW and SESSION.resolve()==SESSION and
            live.get('host')=='1.3.1' and live.get('pid') and live['pid']==read(SESSION/'state.json').get('pid')
            and (SESSION/'races-ready.json').is_file() and not (SESSION/'races-probe.json').exists()
            and not (SESSION/'external-eye.flag').exists(),'An idle private 1.3.1 package session is required')
    require(hashlib.sha256(session_archive(live).read_bytes()).hexdigest()==live['archive'],'Archive changed since startup')
    RAW.mkdir(exist_ok=True)
    output=RAW/(label+'.diag.json')
    require(output.resolve()==output,'Unexpected receipt path')
    print('In game',case,'PID',live['pid'],flush=True)
    start=time.perf_counter()
    reply=send(['case','audit',*parts],timeout=timeout)
    path=SESSION/'audit-events.jsonl'
    events=[json.loads(s) for s in path.read_text(encoding='utf8').splitlines()] if path.is_file() else []
    markers=[m for m in events if m['t']>=start]
    for m in markers:
        m['t']=round(m['t']-start,3)
        if m['label'] in NOTES:
            print(str({k:v for k,v in m.items() if k not in ('tip','axis','rear','front','left','right','robot','perf')})[:470],flush=True)
    ok=bool(reply==[] and markers and markers[0]['label']=='begin' and markers[0]['pid']==live['pid']
            and markers[0]['case']==parts[0] and markers[0]['args']==parts[1:]
            and sum(m['label']=='begin' for m in markers)==1
            and markers[-1]['label']=='complete' and markers[-1]['case']==parts[0]
            and read(GAME/'live.json')==live)
    receipt=dict(session=live,markers=markers,reply=reply,passed=ok)
    output.write_text(json.dumps(receipt)+'\n',encoding='utf8')
    require(ok,f'{case} failed, {str(reply)[:200]}. See {output}')
    return receipt

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',nargs='+',help='Quote cases with arguments')
    parser.add_argument('--label',help='Fixed output stem for a single case')
    parser.add_argument('--timeout',type=int,default=240)
    args=parser.parse_args()
    if args.label and len(args.cases)!=1:parser.error('--label accepts one case')
    for case in args.cases:run(case,args.label,args.timeout)
