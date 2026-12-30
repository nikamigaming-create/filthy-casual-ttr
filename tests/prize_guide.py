"""Local field book for the *current* powered cue and motorcycle builds.
Publish only actual game observations. A range draw never counts as a win.
"""
import argparse
import csv
import io
import json
import re
import sys
from collections import Counter
from addon_evidence import ROOT,OUT,current,need,qa,sha
sys.path.insert(0,str(ROOT/'pool-vr'))
from tour import catalog,cues


def offered(person, event):
    """Keep a menu offer separate from an award or an actual rack."""
    text = event['terms'].splitlines()
    name = person.name.replace('"', '').upper()
    need(event['opponent'] == person.name and len(text) == 3 and
         name in text[0] and text[-1] == 'First win only', 'Wrong offer', person.name)
    if person.number == 1:
        need(all(re.search(r'(?<![0-9])'+str(p['caps'])+r'(?![0-9])',event['terms'])
                 for p in person.prizes), 'Missing tier in Sunny offer')
    else:
        need(catalog.LEVELS[person.level].upper() in text[0] and person.prize in text[1]
             and re.search(r'(?<![0-9])'+str(catalog.CAPS[person.level])+r'\s+caps\b', text[1], re.I),
             'Wrong reward or tier', person.name)
    return event['terms']


def video_for(build):
    movie = OUT/'Power-Up.mp4'
    manifest = OUT/'Power-Up-manifest.json'
    if movie.is_file() and manifest.is_file():
        meta = json.loads(manifest.read_bytes())
        if meta.get('build') == build:
            need(meta['simulator'] and meta['eye'] == 'right' and not meta['audio']
                 and meta['sha256'] == sha(movie), 'Review powered cue video')
            return meta['sha256']
    return None


def collect():
    build,entries,models=current()
    rooms,people=catalog.read()
    rivals={p.number:p for p in people}
    workshop=cues.workshop(rooms,people)
    rows={}
    for model,c in zip(models,workshop,strict=True):
        need(all(model[k]==getattr(c,k) for k in model),'Stale loadout',c.serial)
        p=rivals[c.seat]
        rows[c.serial]=dict(serial=c.serial,seat=c.seat,opponent=c.maker,
            region='Mojave' if p.region=='NV' else 'Capital',room=c.stop,availability=p.availability,
            listed=c.enabled,level=c.grade,caps=c.caps,prize=c.name,mechanism=c.unit.title,
            family=c.family,finish=c.finish,damage=c.damage,critical=c.critical,
            offers=[],records=[],deployed=[],stowed=[],safeExit=[],hits=[],misses=[],wins=[],losses=[],breaks=[],interruptions=[],
            payments=[],rematches=[],reloads=[],earnedHits=[],safety=[])
    proof={}
    ids={(m['seat'],m['level']):m['serial'] for m in models}
    for name,(p,r,events) in sorted(entries.items()):
        if not events or events[0].get('case')!='tour':continue
        valid=qa.check_record(r)
        # A fixture draw is never a first win. Even a failed run keeps its
        # negative evidence. Never infer credit from a filename or a photo.
        def log(row,col,e,**data):
            if name not in proof:
                proof[name]=dict(pid=r['session']['pid'],sha256=sha(p),complete=valid,
                    input=r['session']['shotConfig'])
            row[col].append(dict(run=name,frame=e['frame'],at=e['t'],**data))
        history=[e for e in events if e['label']=='tour match']
        if not valid and history:
            h=history[-1]
            n=ids[h['number'],h['level']]
            if not any(v['label']=='tour miss' for v in events):
                last=next((v for v in reversed(events) if v['label']=='tour turn'),{})
                log(rows[n],'interruptions',events[-1],generation=h['gen'],shot=last.get('shots'),
                    resumed=h.get('resumed'),reason=str(r['reply'])[:128])
        draws={}
        for e in events:
            key=e['label']
            if valid and key=='tour terms':
                person=rivals[e['number']]
                text=offered(person,e)
                need(any(v['label']=='tour cancelled' and v['number']==person.number
                         and v['frame']>=e['frame'] for v in events), 'No menu exit', name)
                for option in person.prizes:
                    row=rows[ids[person.number,catalog.LEVELS.index(option['skill'])]]
                    need(row['listed'],'Disabled challenge shown',name)
                    log(row,'offers',e,text=text)
                continue
            if valid and key=='tour payment test':
                n=ids[e['number'],e['skill']]
                row=rows[n]
                a,b=e['before'],e['after']
                need(e['fixture'] is True and row['listed'] and a[2]==0 and e['paid']==1
                     and e['repeat']==2 and not e['wrongActor'] and e['again']==b and
                     b==[a[0]+row['caps'],max(1,a[1]),2],'Wrong payout or replay',name,n)
                log(row,'payments',e,before=a,after=b,duplicateBlocked=True,wrongActorBlocked=True)
                continue
            if valid and key in ('rematch left','reward restored'):
                n=ids[e['number'],rivals[e['number']].level]
                row=rows[n]
                need(e['before']==e['after'] and e['after'][1:]==[1,2],'Lost prize',name)
                if key=='rematch left':
                    need(not e['payments'] and any(s['label']=='tour break' and s['number']==e['number']
                         for s in events),'No rematch',name)
                    log(row,'rematches',e,inventory=e['after'])
                else:
                    saved=next(v for v in events if v['label']=='reward saved')
                    need(not e['active'] and saved['room']==e['room'] and saved['before']==e['before']
                         and abs(e['prior']-e['between'])>2 and abs((e['hour']-e['prior']+12)%24-12)<1,
                         'No confirmed reload',name)
                    log(row,'reloads',e,inventory=e['after'])
                continue
            if key in ('tour break','tour miss','tour final'):
                seat=e['number']
                n=ids.get((seat,history[-1]['level'] if history else rivals[seat].level))
                if n is None:continue
                row=rows[n]
                if key=='tour miss':log(row,'interruptions',e)
                if valid and key=='tour break' and e['shots']==1 and e['alignedFrames']>0:
                    need(e['contact'].startswith('Native cue contact:') and
                         any(s['label']=='tour stance' and s['identity']==e['identity'] and
                             s['number']==e['number'] for s in events),'No physical contact event',name)
                    log(row,'breaks',e,frames=e['alignedFrames'],actor=f"{e['identity']:08X}")
                if valid and key=='tour final':
                    need(e['finished'] and e['shots']==len(e['swings'])+e['rival'] and
                         e['before'][2]==0 and e['expected']==e['after'],'Incomplete match',name)
                    won=e['winner']==0
                    if won:
                        need(e['before'][1]==0 and e['after']==[e['before'][0]+row['caps'],1,2] and
                             len(e['settlement'])==1 and e['settlement'][0].endswith('result=1'),'First win',name)
                    else:need(e['after']==e['before'] and not e['settlement'],'Incorrect loss',name)
                    log(row,'wins' if won else 'losses',e,shots=e['shots'],playerSwings=len(e['swings']),
                        attempts=sum(v['label']=='pace address' for v in events),
                        retries=sum(v['label']=='pace miss' for v in events),
                        before=e['before'],after=e['after'])
                    safe=next((s for s in events if s['label']=='rack safety'),None)
                    if safe:
                        need(safe['before']<=safe['after'] and safe['stockAfter']>=safe['stockBefore']
                             and not safe['drawn'] and safe['originalGhost']==safe['afterGhost'],
                             'Unsafe exit',name)
                        log(row,'safety',safe,hp=[safe['before'],safe['after']],
                            house=[safe['stockBefore'],safe['stockAfter']],ghost=safe['afterGhost'])
                continue
            n=e.get('serial')
            if n not in rows:continue
            row=rows[n]
            if key=='melee contact':
                if not valid or not e['loss']:
                    log(row,'misses',e,attempt=e['attempt']+1,loss=round(e['loss'],3),ms=e['frameTime'])
                else:
                    need(e['weapon']==next(x['form'] for x in events if x['label']=='practice target') and
                         int(e['weapon'],16)&0xffffff==models[n-1]['form'] and e['attacker']=='00000014'
                         and e['selfAfter']==e['selfBefore'] and e['hp']<e['initial'] and e['cues']==1
                         and e['family']==row['family'] and e['attack']==row['damage'],'Unverified hit',name)
                    log(row,'hits',e,weapon=e['weapon'],attacker=e['attacker'],ms=e['frameTime'],
                        attempt=e['attempt']+1,loss=round(e['loss'],3),before=e['initial'],after=e['hp'],
                        player=e['selfAfter'],copies=e['cues'])
                    # An already-owned cue alone proves nothing. Link the
                    # winning game and the combat sample in the same process.
                    if events[0]['args'][:2]==['lab','real']:
                        inv=next(x for x in events if x['label']=='inventory check')
                        need(not inv['fixture'] and inv['count']==1 and inv['form']==e['weapon'] and
                             inv['serial']==n,'Unexpected practice weapon',name)
                        log(row,'earnedHits',e,weapon=e['weapon'],loss=round(e['loss'],3))
            if not valid:continue
            if key=='live weapon':
                need(e['damage']==row['damage'] and e['critical']==row['critical'] and
                     e['name']==row['prize'] and e['listed']==row['listed'],'Weapon discrepancy',name)
                log(row,'records',e,form=e['ref'])
            if key=='slide out' and e['rows']:draws[n]=e
            if key=='cue drawn' and n in draws:
                trace=draws[n]
                end=trace['rows'][-1]
                need(e['telescope'] and e['travel']==1 and e['locks']==7 and end[1]==7 and
                     any(.12<s[2]<.88 for s in trace['rows']) and
                     bool(e['powered'])!=trace['table'] and bool(e['gripPinned'])==trace['table'],
                     'Bad power or timing',name)
                log(row,'deployed',e,ms=e['ms'],inPlay=trace['table'],lamps=e['lights'])
            if key=='pocket':
                need(e['copies']==1 and not e['out'] and e['selfAfter']==e['selfBefore'],'Stow',name)
                log(row,'stowed',e,copies=e['copies'],hp=e['selfAfter'])
            if key=='receipt' and e.get('before') and e.get('after'):
                a,b=e['before'],e['after']
                if a[0]==b[0]==1 and a[3]==b[3] and not b[2] and not b[4]:
                    log(row,'safeExit',e,copies=b[0],hp=b[3])
    for r in rows.values():
        for hit in r['earnedHits']:
            def earlier(x):
                return (proof[x['run']]['pid']==proof[hit['run']]['pid'] and x['frame']<hit['frame'])
            prior=[w for w in r['wins'] if earlier(w)]
            need(prior,'No matching win',hit['run'])
            won=max(prior,key=lambda x:x['frame'])
            hit['firstWin']=won['run']
            hit['reload']=any(earlier(x) and x['frame']>won['frame'] and x['inventory']==won['after']
                              for x in r['reloads'])
    active=[r for r in rows.values() if r['listed']]
    closed=[r for r in rows.values() if not r['listed']]
    need(len(active)==83 and len(closed)==3 and len({r['seat'] for r in active})==81,'Roster')
    counts={k:sum(bool(r[k]) for r in rows.values()) for k in
            ('offers','records','deployed','hits','misses','wins','losses','stowed','safeExit','breaks','interruptions',
             'payments','rematches','reloads','earnedHits','safety')}
    counts.update(active=len(active),opponents=len({r['seat'] for r in active}),
                  activeHits=sum(bool(r['hits']) for r in active),sites=len({r['room'] for r in active}),
                  rooms=sum(r.enabled for r in rooms.values()),tables=sum(len(r.tables) for r in rooms.values() if r.enabled))
    return dict(build=build,counts=counts,rows=active+closed,proof=proof,video=video_for(build),
                units={k:v.description for k,v in cues.UNITS.items()},
                free=[r.title for r in rooms.values() if r.enabled and not any(p.stop==r.stop for p in people)])


def write(path,content):
    need(path.resolve()==path and path.parent==OUT and path.parent.resolve()==OUT,'Local field guide only')
    tmp=path.with_suffix(path.suffix+'.part')
    need(not tmp.exists() and tmp.resolve()==tmp,'Unsafe path')
    try:
        with tmp.open('x',encoding='utf-8',newline='') as f:f.write(content)
        tmp.replace(path)
    finally:tmp.unlink(missing_ok=True)


def publish(data):
    need(data['counts']['records']==86,'Read every loaded form first')
    OUT.mkdir(exist_ok=True)
    buf=io.StringIO()
    writer=csv.writer(buf)
    fields=('opponent','room','region','availability','level','caps','prize','mechanism','finish','damage','critical')
    writer.writerow(['Serial',*(n.capitalize() for n in fields),'Loaded','Full extension','Range hits',
                     'Uncredited swings','Observed HP loss','Verified break','Verified first win',
                      'Payout fixture','Rematch exit','Reload','Earned melee hit','Interrupted tests','Offer read in game'])
    for r in data['rows']:
        if not r['listed']:continue
        writer.writerow([r['serial'],*(r[f] for f in fields),bool(r['records']),bool(r['deployed']),
                         len(r['hits']),len(r['misses']),r['hits'][0]['loss'] if r['hits'] else '',
                         bool(r['breaks']),bool(r['wins']),bool(r['payments']),
                         bool(r['rematches']),bool(r['reloads']),bool(r['earnedHits']),len(r['interruptions']),bool(r['offers'])])
    need(len(list(csv.reader(io.StringIO(buf.getvalue()))))==84,'CSV length')
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    template=(ROOT/'tests/prize_guide.html').read_text(encoding='utf8')
    need(template.count('<!--DATA-->')==1 and '</script' not in raw.lower(),'Invalid template')
    write(OUT/'Opponents.csv','\ufeff'+buf.getvalue())
    write(OUT/'Cues.json',json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))
    movie = '<a href="Power-Up.mp4">Watch Snowblind ↗</a>' if data['video'] else ''
    need(template.count('<!--MOVIE-->')==1, 'Missing video slot')
    template=template.replace('<!--MOVIE-->',movie)
    from video_links import update
    doc=template.replace('<!--DATA-->',raw)
    write(OUT/'Prizes.html',update(OUT/'Prizes.html',doc))


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--publish',action='store_true')
    parsed=args.parse_args()
    data=collect()
    print(data['counts'])
    print('Hits by type',dict(Counter(r['family'] for r in data['rows'] if r['hits'])))
    print('Retest',[(r['serial'],len(r['misses'])) for r in data['rows'] if r['misses'] and not r['hits']])
    if parsed.publish:publish(data)
