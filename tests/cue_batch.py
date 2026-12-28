"""Exercise the actual game in the isolated stationary range, in bounded sets.

Start a private session with the optional cue and bike builds. Use
  python -B tests/cue_batch.py 1 18 --lane
Keep a new session for first-win testing. This range supplies one sample of
each weapon. A hit requires the game's attacker, weapon, and health change.
"""
import argparse
import contextlib
import io
import sys
from installer_checks import run,RAW,GAME
from addon_evidence import current,need,read


def group(start,stop,lane=False,tag='swing'):
    need(1<=start<=stop<=86 and stop-start<24,'Choose 1 to 24 models')
    live=read(GAME/'live.json')
    need(live.get('tour') and live.get('bikes') and live['host']=='1.3.1' and
         tag.isascii() and tag.isalpha() and tag.islower() and len(tag)<=12,'Use a verified test profile')
    def trial(name,label,timeout=149):
        with contextlib.redirect_stdout(io.StringIO()):
            return run('tour lab '+name,label,timeout)
    if lane:trial('lane',f'{tag}-lane-{start}',195)
    trial('verify',f'{tag}-list-{start}',180)
    build,entries,models=current()
    need(all(live.get(k)==v for k,v in build.items()),'Reload the new build')
    failed=[]
    for number in range(start,stop+1):
        name=f'{tag}-{number}'
        c=models[number-1]
        try:
            rec=trial('hit '+str(number),name)
            hit=[e for e in rec['markers'] if e['label']=='melee contact' and e['loss']>0]
            need(len(hit)==1 and hit[0]['serial']==number and hit[0]['selfAfter']>=hit[0]['selfBefore'],
                 'Unverified outcome')
            e=hit[0]
            print(f"{number:02} {c['family']:7} {e['loss']:.3f} HP    swing {e['attempt']+1}    player {e['selfAfter']:.1f}",flush=True)
        except RuntimeError as e:
            check=RAW/(name+'.diag.json')
            if not check.is_file():raise
            result=read(check)
            if result['session']!=live or result.get('passed') or not result.get('reply'):raise
            reason=str(result['reply'][0])
            print(f'{number:02} review {reason[:120]}',flush=True)
            # An actual miss is a recorded failure. Stow safely and test
            # independent models. Never continue through an unsafe trial.
            if not any(x in reason for x in ('All swings missed','Hit before the forward stroke',
                                             'No intermediate mechanical travel','Target moved')):
                raise
            failed.append(number)
            trial('stow '+str(number),name+'-stow')
    print('Review',failed)
    return not failed


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('first',type=int)
    parser.add_argument('last',type=int)
    parser.add_argument('--lane',action='store_true')
    parser.add_argument('--tag',default='swing')
    a=parser.parse_args()
    sys.exit(0 if group(a.first,a.last,a.lane,a.tag) else 1)
