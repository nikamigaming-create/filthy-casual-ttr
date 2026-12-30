"""Turn native offers and refusals into a local test route. A prompt alone
does not count as a working conversion or ride."""
import argparse
import collections
import csv
import io
import json
import math

from addon_evidence import OUT,qa,current,sha,need
from roadside_survey import MAP,read

CAUSES={1:'heading unavailable',2:'too close',3:'uneven centre',4:'back wheel unsupported',
        5:'front wheel unsupported',6:'grade or step',7:'approach blocked',8:'length blocked',
        9:'overhead obstruction',10:'width blocked'}


def collect():
    build,cases,_=current()
    registry=read(MAP)
    need(registry['bikes']==build['bikes'],'Stale map')
    rows={r['index']:{**r,'observations':[],'status':'untested','detail':''} for r in registry['sites']}
    need(len(rows)==len(registry['sites']),'Registry index clash')
    for name,(p,rec,events) in sorted(cases.items(),key=lambda row:row[1][0].stat().st_mtime_ns):
        if not events or events[0].get('case')!='field' or events[0]['args'][:2]!=['motorcycle','survey']:continue
        query=int(events[0]['args'][2])
        row=rows[query]
        valid=qa.check_record(rec)
        found=[e for e in events if e['label']=='parking survey']
        entry=dict(source=name,pid=rec['session']['pid'],sha=sha(p),completed=valid)
        row['observations'].append(entry)
        if not valid:
            entry.update(result='interrupted',last=events[-1]['label'])
            if row['status']=='untested':row['status']='interrupted'
            continue
        need(len(found)==1,'Missing field result',name)
        e=found[0]
        need((e['index'],e['master'],e['local'],e['world'])==
             (query,row['master'],row['ref'],row['world']),'Unrelated location',name)
        entry.update(result=e['result'],frame=e['frame'],tries=e.get('tries',[]))
        if e['result']=='repair offered':
            bike,=[v for v in events if v['label']=='parked bike']
            pose=entry['tries'][-1]
            need(int(e['ref'],16)&0xFFFFFF==int(row['ref'],16) and e['ref']==bike['source']
                 and int(bike['base'],16)&0xFFFFFF==int(row['base'],16)
                 and e['cans']>=1 and pose['visible'] and pose['code']==2 and pose['reason']=='offer'
                 and math.dist(bike['position'],row['xyz'])<26 and math.dist(pose['position'],bike['position'])<166
                 and abs(e['ground']-bike['position'][2])<51,'Insufficient offer evidence',name)
            entry.update(ref=e['ref'],cans=e['cans'],ground=e['ground'])
        if row['status']!='repair offered':
            row['status']=e['result']
            row['detail']=', '.join(dict.fromkeys(CAUSES[t['code']] for t in entry['tries']
                                  if t['visible'] and t['reason']=='blocked' and t.get('code') in CAUSES))
            if e['result']=='repair offered':
                row['detail']='Offer shown' if len(entry['tries'])==1 else 'Offer shown after moving'
    summary=collections.Counter(r['status'] for r in rows.values())
    return dict(build=build,counts=dict(summary),map=sha(MAP),sites=list(rows.values()),
        scope='Private simulator. The nearest named map marker is a reference point. An offer means the parked prop passed the live checks at least once. Fuel, deployment and riding require their own tests.')


def publish(report):
    from prize_guide import write
    need(report['counts'].get('untested',0)==0,'Visit every registered site first')
    output=io.StringIO()
    writer=csv.writer(output)
    writer.writerow(['Site','Region','Nearest map marker','Distance in game units','World',
                     'Parked ID','Result','Observation','X','Y','Z','Attempts'])
    for r in report['sites']:
        marker=r.get('nearest','')
        need(not marker.startswith(('=','+','-','@','\t')),'Suspicious label')
        writer.writerow([r['index'],'Capital' if r['master']=='fallout3.esm' else 'Mojave',marker,
                         r.get('distance',''),r['world'],r['master']+' / '+r['ref'],r['status'],r['detail'],
                         *r['xyz'],len(r['observations'])])
    write(OUT/'Parking.csv','\ufeff'+output.getvalue())
    write(OUT/'Parking.json',json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    report=collect()
    print(report['counts'])
    for r in report['sites']:
        if r['status'] not in ('repair offered','untested'):
            print(r['index'],r.get('nearest',''),r['status'],r['detail'])
    if args.publish:publish(report)
