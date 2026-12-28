"""Private 1.3.1 tour filming. Record real paired doors before a live break.
Only a live final-eye take with a matching PID and successful markers can be
cut. Resumable after a failed or unavailable guest, with no stage doubles.
"""
import argparse
import json
import re
from types import SimpleNamespace
from addon_evidence import OUT,need,sha,read,ROOT,RAW,current,qa
from installer_checks import run as check
from installer_take import run as record,GAME
from tour_camera import door_chain
from tour_cut import clip,safe
from tour_cases import people,rooms,exists

FOLDER=OUT/'venues'


def fresh(stem):
    need(re.fullmatch('[a-z0-9-]{1,32}',stem),'Invalid case name')
    for i in range(99):
        label=f'reel-{stem}-{i}'
        if not list(RAW.glob(label+'.*')):return label
    raise RuntimeError('Too many retakes')


def check_game(cmd,stem,timeout=167):
    return check(cmd,fresh(stem),timeout)['markers']


def known(stem,build):
    side=safe(FOLDER/(stem+'.json'))
    if not side.is_file():return False
    row=read(side)
    need(row['file']==stem+'.mp4' and row['poster']==stem+'.jpg' and
         sha(safe(FOLDER/row['file']))==row['sha'] and
         sha(safe(FOLDER/row['poster']))==row['imageSha'],'Local edit',stem)
    return row.get('build')==build


def take(stem,case,start=None,stop=None):
    label=fresh(stem)
    cmd,*args=case.split()
    seconds={'pan':32,'practice':52,'break':135,'prize':69,'menu':76}.get(args[0] if cmd=='tour' else cmd)
    need(seconds and not any(p.is_symlink() for p in (FOLDER,RAW)),'Unsupported take',case)
    print('SHOT',label,case,flush=True)
    try:
        record(label,cmd,args,seconds,24,4900,'right','h264_nvenc',True)
        info=clip(label,start,stop,powered=True)
        need(info['case']==label and info['file']==stem+'.mp4','Unexpected clip')
        return info
    finally:
        # The validated cut, preview and receipts are retained. Unpublished
        # raw streams are bounded by installer_take and never accumulate.
        for ext in ('.mp4','.json'):
            p=safe(RAW/(label+ext))
            if p.is_file():p.unlink()


def reason(row):
    for k in ('GetDead','GetDisabled','IsInCombat','GetSleeping','GetUnconscious','GetShouldAttack player'):
        if row[k]:return k
    if row['number'] in (2,3):return ''
    if not row['present']:return 'away'
    if exists(row['GetDialogueTarget']):return 'talking'
    if row['allowed']==0:return 'on duty'
    return ''


def shoot_door(stop,leg,build,options):
    stem=f'{stop}-door-{leg}'
    if known(stem,build) and not options.again:return True
    check_game(f'entrance {stop} {leg} {options.choice} {options.distance}',stem+'-arrive')
    take(stem,f'pan {stop} {options.pan} {options.pitch}')
    return True


def scan(stop,options):
    if options.hour is not None:
        check_game(f'tour hour {options.hour}',stop+'-time')
    rows=check_game(f'tour room {stop} {options.table} {options.side}',stop+'-loc')
    return {e['number']:e for e in rows if e['label']=='tour local'}


def active(stop,cmd,stem):
    try:
        take(stem,cmd)
    except (ValueError,RuntimeError,SystemExit) as exc:
        print('MISS',stop,cmd,str(exc)[:185],flush=True)
        return False
    finally:
        check_game('tour leave',stem+'-leave',60)
    return True


def payments(stop,numbers):
    # Explicit, isolated UDF fixture, never a game win. Each actor receives
    # a wrong-identity call, the valid call, then a duplicate challenge.
    _,entries,_=current()
    done={e['number'] for _,r,events in entries.values() if qa.check_record(r)
          for e in events if e['label']=='tour payment test' and e.get('fixture')}
    rows=check_game('tour people '+stop,stop+'-paycheck')
    for row in rows:
        if row['label']!='tour local' or not row['present']:continue
        n=row['number']
        if n in done or n not in numbers or row['GetDead'] or row['GetDisabled']:continue
        check_game(f'tour pay {stop} {n}',stop+f'-fixture-{n}')


def shoot(stop,options,build):
    need(stop in rooms and rooms[stop].enabled,'Unavailable room',stop)
    doors=door_chain(SimpleNamespace(root=ROOT),stop)
    if not options.inside:
        for leg,choices in enumerate(doors):
            if options.leg is not None and leg!=options.leg:continue
            need(0<=options.choice<len(choices),'Door index out of bounds')
            shoot_door(stop,leg,build,options)
    if options.doors:return
    need(all(known(f'{stop}-door-{i}',build) for i in range(len(doors))),
         'Finish the approach shots first',stop)
    rows=scan(stop,options)
    group=[a.number for a in people if a.stop==stop]
    need(list(rows)==group,'Attendance mismatch',stop)
    numbers=options.numbers or group
    need(set(numbers)<=set(group),'Wrong participant for this room')
    if not group or options.practice:
        stem=stop+'-practice'
        if not known(stem,build) or options.again:
            active(stop,'tour practice '+stop,stem)
    if not options.practice and not options.only_pay:
        for n in numbers:
            stem=f'{stop}-{n:02d}'
            if known(stem,build) and not options.again:continue
            if len(numbers)>1:
                fresh_rows=check_game('tour people '+stop,stem+'-present')
                rows={r['number']:r for r in fresh_rows if r['label']=='tour local'}
            why=reason(rows[n])
            if why:
                print('WAIT',n,rows[n]['name'],why,flush=True)
                continue
            active(stop,f'tour break {n}',stem)
    if numbers and (options.pay or options.only_pay):
        payments(stop,numbers)
    for n in options.rewards or ():
        need(n in numbers,'Wrong prize room')
        level=people[n-1].level
        stem=f'{stop}-{n:02d}-cue{level}'
        if known(stem,build) and not options.again:continue
        events=check_game(f'tour count {n}',stem+'-owned')
        proof,=[e for e in events if e['label']=='prize count']
        need(not proof['active'] and proof['inventory'][1:]==[1,2],'Earn this reward before display',n)
        take(stem,f'tour prize {n} {level}')
    print('ROOM',stop,'outstanding',[n for n in group if not known(f'{stop}-{n:02d}',build)],flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('stops',nargs='+',choices=list(rooms))
    parser.add_argument('--numbers',type=int,nargs='+')
    parser.add_argument('--rewards',type=int,nargs='+')
    parser.add_argument('--side',type=int,choices=range(15),default=2)
    parser.add_argument('--table',type=int,default=0)
    parser.add_argument('--hour',type=int,choices=range(24))
    parser.add_argument('--choice',type=int,default=0)
    parser.add_argument('--leg',type=int)
    parser.add_argument('--distance',type=int,default=300)
    parser.add_argument('--pan',type=int,default=14)
    parser.add_argument('--pitch',type=int,default=0)
    for flag in ('pay','only-pay','again','doors','inside','practice'):
        parser.add_argument('--'+flag,action='store_true')
    options=parser.parse_args()
    build,_,_=current()
    session=read(GAME/'live.json')
    need(all(session.get(k)==v for k,v in build.items()) and not(options.inside and options.doors)
         and (not (options.numbers or options.rewards) or len(options.stops)==1),'Different session or conflicting options')
    failures=[]
    for stop in options.stops:
        need(read(GAME/'live.json')==session,'Private session changed')
        try:
            shoot(stop,options,build)
        except (ValueError,IndexError,RuntimeError) as e:
            failures.append(stop)
            print('PAUSE',stop,str(e)[:222],flush=True)
            if len(options.stops)==1 or 'Session' in str(e):raise
            check_game('tour leave',stop+'-safe',70)
    if failures:raise SystemExit('Review '+', '.join(failures))


if __name__=='__main__':
    main()
