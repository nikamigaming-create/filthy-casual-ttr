"""Local Table Tour guide from the exact roster, reviewed shots and runtime receipts.
Generate again while scratch still exists. Only selected clips and compact proof
records remain after the operator clears the private game.
"""
import csv,io,json,os,re,sys
from tour_cases import catalog,rooms,people,ROOT,require
from tour_cut import CURRENT,OUT,TAKES,SOURCE,RAW,read,sha,safe
from tour_camera import door_chain

def write(name,data,folder=OUT):
    p=safe(folder/name)
    t=safe(folder/(name+'.partial'))
    require(not t.exists(),'Busy guide export')
    try:
        with t.open('x',encoding='utf-8',newline='') as f:f.write(data)
        os.replace(t,p)
    finally:t.unlink(missing_ok=True)

def image_index(folder=TAKES,build=None,entries=None):
    result={}
    for path in sorted(folder.glob('*.json')):
        if path.name.endswith('.render.json'):continue
        v=read(safe(path))
        if build is not None:
            if v.get("build")!=build:continue
            require(v.get("case") in entries,"Missing current gameplay receipt")
            source,row,_=entries[v["case"]]
            require(sha(source)==v["receipt"] and row["accepted"] and not row["reply"] and
                    row["session"]["pid"]==v["pid"] and row["videoSha256"]==v["sourceSha"] and
                    v["archive"]==build["archive"] and v["overlay"]==build["tour"],
                    "Different gameplay take "+path.name)
        require(v['host']=='1.3.1' and v['hostSha']==CURRENT and v['eye']=='right' and v['source']==SOURCE,
                'Not an approved simulator shot')
        require(v['stop'] in rooms and rooms[v['stop']].enabled and path.stem+'.mp4'==v['file']
                and path.stem+'.jpg'==v['poster'] and sha(safe(folder/v['file']))==v['sha']
                and sha(safe(folder/v['poster']))==v['imageSha'],'Broken media '+path.name)
        if v['kind']=='break':
            n=v['number']
            a=people[n-1]
            require(a.name==v['name'] and a.stop==v['stop'] and int(v['actor'],16)&0xffffff==a.reference
                    and int(v['table'],16)&0xffffff in rooms[a.stop].tables
                    and v['contact'].startswith('Native cue contact:') and v.get('overlay'),'Wrong break '+path.name)
        elif v['kind'] in ('menu','win','prize'):
            a=people[v['number']-1]
            require(a.name==v['name'] and a.stop==v['stop'] and v.get('overlay'),'Wrong contestant')
            if v['kind']!='menu':
                r=a.reward(v['tier'])
                require(v['key']==r['key'] and v['cue']==r['cue'],'Wrong cue')
                if v['kind']=='prize':require(int(v['form'],16)&0xffffff==r['form'],'Wrong form')
        elif v['kind']=='practice':
            require(int(v['table'],16)&0xffffff in rooms[v['stop']].tables and v['balls']>=10,
                    'Wrong practice rack')
        else:require(v['kind'] in ('entry','exterior'),'Unrecognised media')
        result[path.stem]=v
    return result

def evidence(entries=None):
    target=safe(OUT/'proof.json')
    prior=read(target) if entries is None and target.exists() else dict(payment={},match={})
    paths=(*RAW.glob('*.diag.json'),*RAW.glob('*.check.json')) if entries is None else (v[0] for v in entries.values())
    for path in sorted(paths,key=lambda p:p.stat().st_mtime):
        d=read(safe(path))
        game=d.get('session',{})
        if not (isinstance(game,dict) and game.get('tour') and game.get('hostSha')==CURRENT
                and (d.get('passed') or d.get('accepted')) and d.get('reply')==[]):continue
        events=d.get('markers') or d.get('events') or []
        if not events or events[0].get('case')!='tour' or events[-1].get('label')!='complete':continue
        head=events[0]
        if head.get('pid')!=game['pid']:continue
        for e in events:
            if e.get('label') not in ('tour payment test','tour final'):continue
            a=people[e['number']-1]
            if not rooms[a.stop].enabled:continue
            fixture=e['label']=='tour payment test'
            if fixture:
                require(head['args'] in (['pay',a.stop],['pay',a.stop,str(a.number)]) and
                        e['fixture'] and e['paid']==1 and e['repeat']==2
                        and e['wrongActor']==0 and e['again']==e['after'],'Inconsistent fixture')
                tier=e['skill']
            else:
                match,=[v for v in events if v['label']=='tour match']
                if e['winner']!=0:continue
                require(e['finished'] and e['shots']==len(e['swings'])+e['rival'] and e['rival'] and e['swings']
                        and e['settlement'] and e['settlement'][0].endswith('result=1')
                        and match['number']==e['number'],'Bad match receipt')
                tier=match['level']
            prize=a.reward(tier)
            before=e['before']
            require(before[2]==0 and e['after']==[before[0]+prize['caps'],max(1,before[1]),2],'Incorrect prize amount')
            key=prize['key']
            item=dict(number=a.number,name=a.name,stop=a.stop,cue=prize['cue'],caps=prize['caps'],tier=tier,
                      hostSha=game['hostSha'],overlay=game['tour'],archive=game['archive'],
                      pid=game['pid'],source=path.name,sourceSha=sha(path),test=e)
            if not fixture:item['match']=match
            prior['payment' if fixture else 'match'][key]=item
    keys={r['key']:(a.number,r['cue'],r['caps']) for a in people if rooms[a.stop].enabled for r in a.prizes}
    for section in ('payment','match'):
        for key,v in prior[section].items():
            require(v['hostSha']==CURRENT and keys.get(key)==(v['number'],v['cue'],v['caps']),'Stale payout')
    return prior

COVER={'carol':('nine','nine','carol'),'conc':('nine','nine'),'ace':('tops','ace'),
       'suites':('ten','suites'),'market':('riv',),'pent':('tops','pent')}
DC={'meg','ten','duke','falls','rudder','nine','conc','carol','big','riv','suites','market'}

def export(powered=False):
    build=entries=None
    folder,clips=OUT,TAKES
    if powered:
        from addon_evidence import OUT as folder,current
        build,entries,_=current()
        clips=folder/'venues'
    safe(folder).mkdir(exist_ok=True)
    media=image_index(clips,build,entries)
    receipts=evidence(entries)
    roster=[]
    listed=[]
    class Local:root=ROOT
    for k,r in rooms.items():
        if not r.enabled:continue
        region='Capital Wasteland' if k in DC else 'Mojave'
        route=None if powered else COVER.get(k)
        chain=door_chain(Local,k)
        if route is None:route=[k]*len(chain)
        require(len(route)==len(chain),'Door count '+k)
        steps=[]
        for i,origin in enumerate(route):
            item=media.get(f'{origin}-door-{i}')
            if item:
                require(item['kind']==('entry' if i else 'exterior') and any(
                    int(item['door'],16)&0xffffff==x['outside'][1] for x in chain[i]),'Wrong address '+k)
            steps.append(item)
        players=[]
        for a in people:
            if a.stop!=k:continue
            require(a.region==('DC' if k in DC else 'NV'),'Geography '+a.name)
            take=media.get(f'{k}-{a.number:02d}')
            rewards=[]
            for rwd in a.prizes:
                key=rwd['key']
                won=key in receipts['match']
                paid=key in receipts['payment']
                prize=next((m for m in media.values() if m['kind']=='prize' and m['key']==key),None)
                victory=next((m for m in media.values() if m['kind']=='win' and m['key']==key),None)
                require(not victory or won,'Missing matching receipt')
                rewards.append(dict(rwd,won=won,paid=paid,shot=prize,victory=victory))
                listed.append((a.number,a.name,region,r.title,rwd['skill'],rwd['caps'],rwd['cue'],rwd['damage'],
                               a.availability,'Seen' if take else 'Pending','Passed' if paid else 'Pending',
                               'Won' if won else 'Pending'))
            players.append(dict(number=a.number,name=a.name,availability=a.availability,prizes=rewards,shot=take,
                                menu=media.get(f'{k}-{a.number:02d}-menu'),
                                alternate=media.get(f'{k}-{a.number:02d}-rail')))
        practice=media.get(k+'-practice')
        if powered and (practice or any(a['shot'] for a in players)):
            require(steps and all(steps),'Finish the approach for '+k)
        roster.append(dict(stop=k,title=r.title,region=region,kind=r.origin,tables=len(r.tables),steps=steps,
                           players=players,practice=practice))
    stats=dict(tables=sum(v['tables'] for v in roster),venues=len(roster),halls=sum(bool(v['players']) for v in roster),
               opponents=sum(len(v['players']) for v in roster),prizes=len(listed),
               filmed=sum(1 for v in roster for a in v['players'] if a['shot']),
               paid=len(receipts['payment']),won=len(receipts['match']),
               approaches=sum(bool(v['steps'][0]) for v in roster if v['players']))
    out=io.StringIO()
    table=csv.writer(out)
    table.writerow(('ID','Opponent','Region','Room','Level','Caps','First win cue','Base damage','Schedule',
                    'Visible break','Award test','Played win'))
    table.writerows(listed)
    movie=folder/'Table-Tour.mp4'
    trailer=movie.is_file()
    if powered and trailer:
        side=movie.with_suffix('.json')
        trailer=side.is_file() and read(side).get('build')==build and sha(movie)==read(side).get('sha')
    data=dict(stats=stats,roster=roster,host=CURRENT,trailer=trailer,build=build)
    write('Tour-list.csv' if powered else 'opponents.csv','\ufeff'+out.getvalue(),folder)
    write('proof.json',json.dumps(receipts,ensure_ascii=False,indent=2),folder)
    write('tour.json',json.dumps(data,ensure_ascii=False,indent=2),folder)
    template=ROOT/'tests/tour_gallery.html'
    if template.exists():
        html=template.read_text(encoding='utf-8')
        require(html.count('/*TABLE_TOUR_DATA*/')==1,'Missing guide data slot')
        if powered:
            html=html.replace('film/','venues/').replace('opponents.csv','Tour-list.csv')
            html=html.replace('Recordings span test builds of the optional tour on TTWVR 1.3.1.',
                              'Recordings use the same private Powered Tour build on TTWVR 1.3.1.')
        write('Table-Tour.html' if powered else 'index.html',
              html.replace('/*TABLE_TOUR_DATA*/',json.dumps(data,ensure_ascii=True).replace('<',r'\u003c')),folder)
    print(stats)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--powered',action='store_true')
    export(parser.parse_args().powered)
