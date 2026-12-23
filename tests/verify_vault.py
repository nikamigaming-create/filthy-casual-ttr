"""Verify a Vault-Tec QA report after both games have exited."""
import json
from pathlib import Path
import sys

def check_samples(report):
    if report.get('mode') not in ('truck','crew','horse','plane','pool','coop','tdm','ffa'):raise ValueError('Unsupported mode')
    if report['mode']=='plane':
        import math
        samples=report['plane']
        if len(samples)<6 or len({s['guestRef'] for s in samples})!=1 or len({s['car'] for s in samples})!=1:
            raise ValueError('Missing or changed plane')
        for s in samples:
            if not (s['active'] and s['jean'] and s['car'] and int(s['guestRef'],16) and s['motor']):
                raise ValueError('No active Jean plane or motor')
            if not math.dist([s[k] for k in 'xyz'],s['guest'])<160:raise ValueError('Aircraft positions diverged')
        for path in ([[s[k] for k in 'xyz'] for s in samples],[s['guest'] for s in samples]):
            if not (path[-1][2]-path[0][2]>90 and math.dist(path[0][:2],path[-1][:2])>180):
                raise ValueError('Missing takeoff')
    if report['mode']=='horse':
        import math
        samples=report['horse']
        if len(samples)<6 or len({s['guestRef'] for s in samples})!=1 or len({s['ref'] for s in samples})!=1:
            raise ValueError('Missing or changed horse')
        for s in samples:
            if not (s['ref'] and int(s['guestRef'],16) and s['active'] and s['controlled'] and s['species']=='buttercup'):
                raise ValueError('No mounted Buttercup')
            if not math.dist(s['animalPosition'][:2],s['guest'])<90:raise ValueError('Horse drift')
        if not all(math.dist(samples[0][k][:2],samples[-1][k][:2])>100 for k in ('animalPosition','guest')):
            raise ValueError('Missing travel')
        if not math.dist(samples[-1]['animalPosition'][:2],samples[-1]['guest'])<10:raise ValueError('Horse stop mismatch')
    if report['mode'] in ('truck','crew'):
        import math
        samples=report['truck']
        if report['mode']=='crew':
            for s in samples:
                if sorted(i['ref'] for i in s['crew']['riders'])!=[0x104e85,0x10d8df] or s['crew']['vehicle']!=s['host']['ref']:
                    raise ValueError('Missing real companion seat')
            for s in [samples[0],samples[-1]]:
                if len(s['distances'])!=2 or not all(0<d<200 for d in s['distances']):raise ValueError('Guest missing passengers')
        roads=[s['host'] for s in samples]
        points=[[r['x'],r['y']] for r in roads]
        observed=[s['guest'] for s in samples]
        refs={s['guestRef'] for s in samples}
        if len(refs)!=1 or not int(next(iter(refs)),16):raise ValueError('Changed guest truck')
        if len(samples)<7 or len({r['ref'] for r in roads})!=1 or not all(a['tick']<b['tick'] for a,b in zip(roads,roads[1:])):
            raise ValueError('Missing fresh truck samples')
        if not all(math.dist(p[0],p[-1])>70 for p in (points,observed)):raise ValueError('Truck did not travel')
        if not all(math.dist(a,b)<70 for a,b in zip(points,observed)):raise ValueError('Truck positions diverged')
        if not all(math.dist(p[-2],p[-1])<10 for p in (points,observed)):raise ValueError('Truck still moving after brake')
    pids=report['pids']
    if len(set(pids))!=2 or len(pids)!=2:raise ValueError('expected two games')
    if len(report['before'])!=2 or len(report['after'])!=2:raise ValueError('missing peer sample')
    for i,(first,last) in enumerate(zip(report['before'],report['after'])):
        for sample in (first,last):
            if sample['player']!=2-i or sample['state']!=2 or sample['info']!=1 or sample['bones']!=87 or not int(sample['actor'],16):
                raise ValueError('incomplete remote body')
        if first['actor']!=last['actor'] or first['place']!=last['place'] or not 0<first['poses']<last['poses']:
            raise ValueError('changed actor or stale poses')
    if report['mode'] in ('tdm','ffa'):
        expected={'tdm':'team deathmatch','ffa':'free for all'}[report['mode']]
        if expected+' in megaton (bots off)' not in report['match']['host'].lower():
            raise ValueError('Wrong match type or bots enabled')
        rows=report['match']['status']
        if len(rows)!=2 or not all(' 2 in it,' in row and 'phase 3,' in row for row in rows):
            raise ValueError('Expected two players')
    if report['mode']!='pool':return
    check_pool(report['pool'],pids,'candidate' in report)

def check_pool(pool,pids,exchange):
    turns=[pool]
    if exchange or 'reply' in pool:
        if 'reply' not in pool:raise ValueError('Missing guest stroke')
        turns.append(pool['reply'])
    keys=('mode','shots','rules','turn','winner','finished','inhand','balls')
    for index,shot in enumerate(turns):
        if len(turns)==2:
            if (shot['shooter'],shot['observer'])!=(pids[index],pids[1-index]):
                raise ValueError('Wrong player for shot')
            if index:
                for first,last in (('initial','guest'),('observerInitial','host')):
                    for key in (*keys,'generation'):
                        if shot[first][key]!=pool[last][key]:raise ValueError('Rack changed before guest turn')
        if shot.get('observed') is not True:raise ValueError('Observer did not see motion')
        if not any(int(c['latched'])==1 and float(c['speed'])>0 for c in shot['contact']):
            raise ValueError('No measured strike')
        start=shot['initial']
        if start['shots']!=index or start['turn']!=index or start['balls'][0][:2]==shot['host']['balls'][0][:2]:
            raise ValueError('Wrong turn or cue ball did not move')
        for state in (shot['host'],shot['guest']):
            if (state['mode']!=4 or len(state['balls'])!=16 or state['shots']!=index+1 or
                    state['moving'] or state['shotPending']):raise ValueError('Incomplete stroke')
        for key in keys:
            if shot['guest'][key]!=shot['host'][key]:raise ValueError('Observer diverged in '+key)

def check_gameplay(report):
    check_samples(report)
    modules=report['plugins']
    required={'filthycasual'+name+'.dll' for name in ('enclave','nativesettings','pool','poolinput','settlements','vehicles','vehiclesinput')}
    required.update(('filthyfieldcomfort.dll','seatedcontrols.dll'))
    if len(modules)!=2 or modules[0]!=modules[1] or required-modules[0].keys():
        raise ValueError('Incomplete or mismatched Filthy Casuals modules')
    if report['mode']=='pool':
        p=report['pool']
        if p['guestInitial']['balls']!=p['initial']['balls'] or p['guestInitial']['shots']!=0:
            raise ValueError('Opening racks differ')
    if report.get('disconnected') is not True:raise ValueError('Missing native disconnect checks')

def check(report):
    check_gameplay(report)
    if report['mode'] in ('truck','crew') and report['truck'][-1]['worldScan']!=report['truck'][-1]['guestRef']:
        raise ValueError('Parked truck missing from world scan')
    if report.get('cleanExits')!=report['pids']:
        raise ValueError('Missing clean shutdown for both games')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--gameplay-only',action='store_true')
    parser.add_argument('paths',nargs='+')
    args=parser.parse_args()
    for path in args.paths:
        report=json.loads(Path(path).read_text())
        if args.gameplay_only:
            check_gameplay(report)
            print(path,'gameplay passed, clean exits',len(report['cleanExits']),'of 2')
        else:
            check(report)
            print(path,'passed')
