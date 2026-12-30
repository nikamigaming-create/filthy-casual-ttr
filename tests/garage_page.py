"""Assemble an offline instrument sheet from the reviewed local ride and live site survey."""
import argparse
import json
from pathlib import Path
from addon_evidence import OUT,ROOT,read,sha,need
from prize_guide import write


def collect(survey=True):
    report=read(OUT/'Road-Test.json')
    video=read(OUT/'Road-Test-manifest.json')
    build=report['build']
    need(video['build']==build and video['sha256']==sha(OUT/'Road-Test.mp4')
         and video['eye']=='right' and not video['audio'],'Film and receipts differ')
    fuel=['startInput','mountInput','parkInput','retrieveInput','remountInput']
    eligible=[g for g in report['garage'] if all(g.get(k)=='controller' for k in fuel) and
              (g.get('declined') or {}).get('method')=='controller']
    need(eligible,'No fully controller-driven garage test')
    garage=eligible[-1]
    rides=[]
    for s in video['shots']:
        tag=s['label']
        check=report['receipts'][tag]
        need(s['receipt']==check['receipt'] and s['session']==check['pid'] and check['complete'],
             'Shot does not match a completed current run',tag)
        if 'corner result' not in s['eventLabels']:continue
        row,=[v for v in report['handling'] if v['case']==tag]
        if row['view']!='rider':continue
        trace=row['trace']
        need(len(trace)==row['samples'] and trace[0][0]==0 and trace[-1][0]>1000
             and all(len(p)==len(report['traceColumns'])==11 for p in trace)
             and all(a[0]<b[0] for a,b in zip(trace,trace[1:])),'Missing telemetry')
        rides.append(dict(**row,at=s['at']))
    rides.sort(key=lambda r:r['frameType'])
    need([r['frameType'] for r in rides]==[1,2,3],'No filmed turn for one type')
    sites=[]
    if survey:
        m=read(OUT/'Parking.json')
        need(m['build']==build and all(r['observations'] for r in m['sites']),'Incomplete visits')
        for s in m['sites']:
            sites.append(dict(region='Capital' if s['master']=='fallout3.esm' else 'Mojave',
                         **{k:s.get(k) for k in ('nearest','distance','index','ref','world','status','detail','xyz')},
                         attempted=len(s['observations'])))
    return dict(rides=rides,garage=garage,sites=sites,build=build,
                chapters=[dict(at=s['at'],title=s['title']) for s in video['shots']],
                errors=[r['case'] for r in report['review']])


def render(data):
    template=(Path(__file__).parent/'garage_page.html').read_text(encoding='utf8')
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    need('</script' not in raw.lower() and template.count('<!--REPORT-->')==1,'Invalid sheet')
    from video_links import update
    return update(OUT/'Garage.html',template.replace('<!--REPORT-->',raw))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    data=collect(args.publish)
    html=render(data)
    if args.publish:write(OUT/'Garage.html',html)
    else:
        target=ROOT/'work/release-audit/garage-preview.html'
        need(target.resolve()==target,'Unexpected preview path')
        target.write_text(html,encoding='utf-8')
    print(len(data['rides']),'filmed rides',len(data['sites']),'locations')
