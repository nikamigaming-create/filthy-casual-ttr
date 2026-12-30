"""Audit saved video without editing a frame. Only a reviewed digest is a
candidate for a release link. Unknown, missing and changed files stay on hold.
"""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote,unquote

import video_flicker as vf
import eye_edge_audit as edges

OUT=vf.OUT
HERE=OUT/'FC-QA-Terminal'
CHOICES=HERE/'Video-decisions.json'
INVENTORY=HERE/'Video-review.json'
PAGE=HERE/'Video-review.html'
ACTIVE=('FC-QA-Terminal','FC-Core-1.3.1')
STATES=('Reviewed','Hold','Inspect','Unreviewed','Unreadable')


def read(p):
    if p.resolve()!=p:raise ValueError('Unsafe review path')
    return json.loads(p.read_bytes())


def write(path,body):
    if path.resolve()!=path or path.parent!=HERE:raise ValueError('Unsafe report path')
    tmp=path.with_suffix(path.suffix+'.pending')
    if tmp.resolve()!=tmp:raise ValueError('Unsafe staging path')
    try:
        tmp.write_text(body,encoding='utf-8')
        tmp.replace(path)
    finally:tmp.unlink(missing_ok=True)


def choice(path,status,why):
    decide([(path,status,why,None)])


def decide(observations):
    files=set(vf.videos())
    old=read(CHOICES) if CHOICES.is_file() else {}
    for path,status,why,expected in observations:
        if status not in ('Hold','Reviewed') or len(why.strip())<20:
            raise ValueError('Record a specific observation')
        if path not in files or path.resolve()!=path:raise ValueError('Unknown local movie')
        key=path.relative_to(OUT).as_posix()
        current=vf.digest(path)
        if expected is not None and expected!=current:raise ValueError('Changed film '+key)
        old[key]=dict(sha256=current,state=status,note=why)
        fine=fine_result(current)
        if fine:old[key]['fineReview']=fine['version']
        bands=band_result(current)
        if bands:old[key]['bandReview']=bands['version']
    write(CHOICES,json.dumps(old,ensure_ascii=False,sort_keys=True,indent=1))


def checks(eye):
    return [kind for kind,marked in (
        ('dark edge',eye['borderFrames']>0),
        ('exposure',eye['pulseFrames']>0),
        ('alternating detail',max(eye['trains'],default=[0])[0]>=2.8),
        ('local reversal',max(eye['stable'],default=[0])[0]>=2.5),
        ('abrupt return',max(eye['returns'],default=[0])[0]>=7.5)
    ) if marked]


def fine_result(fp):
    import fine_video as fine
    path=fine.CACHE/(fp+'.json')
    r=read(path) if path.is_file() else {}
    return r if r.get('version')==fine.VERSION and r.get('sha256')==fp else {}


def band_result(fp):
    import frame_bands as bands
    path=bands.CACHE/(fp+'.json')
    r=read(path) if path.is_file() else {}
    return r if r.get('version')==bands.VERSION and r.get('sha256')==fp else {}


def inventory(choices):
    rows=[]
    for path in vf.videos():
        fp=vf.digest(path)
        key=path.relative_to(OUT).as_posix()
        group=key.split('/')[0]
        base=dict(file=key,sha256=fp,active=group in ACTIVE,state='Unreadable',flags=[],frames=0,
                  eyes={},fps=0,note='')
        rows.append(base)
        a=vf.CACHE/(fp+'.json')
        b=edges.CACHE/(fp+'.json')
        if not a.is_file() or not b.is_file():continue
        first,second=read(a),read(b)
        if (first['version']!=vf.SCHEMA or not edges.compatible(second)
            or first['sha256']!=fp or second['sha256']!=fp
            or any(first[k]!=second[k] for k in ('frames','fps','width','height'))):continue
        flags=sorted({k for eye in second['eyes'].values() for k in checks(eye)})
        if first['bursts']>=.90*first['fps']*3:flags.append('rapid changes')
        fine=fine_result(fp)
        bands=band_result(fp)
        extra=[]
        def matches(report):
            return (report and set(report.get('eyes',{}))==set(second['eyes']) and
                    all(first[k]==report.get(k) for k in ('frames','fps','width','height')))
        if matches(fine):
            if any(x['edges'] for x in fine['eyes'].values()):extra.append('thin border')
            if any(max(x['heat'],default=[0])[0]>=12*x['window']for x in fine['eyes'].values()):
                extra.append('narrow detail')
            flags.extend(extra)
            base['fine']=fine
        else:
            fine={}
        if matches(bands):
            if any(v['triggers'] for v in bands['eyes'].values()):flags.append('dark band')
            base['bands']=bands
        else:
            bands={}
        base.update(frames=first['frames'],fps=first['fps'],width=first['width'],height=first['height'],
                    eyes=second['eyes'],flags=flags,peakChanges=first['peaks'],burst=first['bursts'],
                    state='Inspect' if flags else 'Unreviewed')
        reviewed=choices.get(key)
        if reviewed and reviewed['sha256']==fp and reviewed['state'] in ('Hold','Reviewed'):
            pending=[]
            if fine and reviewed.get('fineReview')!=fine['version']:pending.extend(extra)
            if bands and 'dark band' in flags and reviewed.get('bandReview')!=bands['version']:
                pending.append('dark band')
            if reviewed['state']=='Hold':
                base.update(reviewed)
            elif pending:
                base.update(state='Inspect',note='Another check found '+', '.join(pending)+'. Review the marked frames.')
            elif not fine or not bands:
                base.update(state='Unreviewed',note='Awaiting the remaining picture checks.')
            else:
                base.update(reviewed)
    return rows


def summarize(rows):
    return dict(files=len(rows),unique=len({r['sha256']for r in rows}),frames=sum(r['frames'] for r in rows),
                seconds=round(sum(r['frames']/r['fps'] for r in rows if r['fps']),2),
                fine=sum(bool(r.get('fine')) for r in rows),bands=sum(bool(r.get('bands')) for r in rows),
                states=dict(Counter(r['state'] for r in rows)),signals=dict(Counter(x for r in rows for x in r['flags'])))


def detail(row):
    def names(k):
        return {'panel':'Game view','image':'Picture','left':'Left','right':'Right'}[k]
    parts=[]
    for key,eye in row['eyes'].items():
        times=[]
        for cat,text in [('edges','Border'),('flashes','Exposure'),('trains','Alternation'),('stable','Local change')]:
            peak=max(eye[cat],default=[0,0])
            if peak[0]<(2.8 if cat=='trains' else 2.5 if cat=='stable' else .001):continue
            times.append(f'{text} at {peak[1]/row["fps"]:.2f}s')
        fine=row.get('fine',{}).get('eyes',{}).get(key)
        if fine:
            if fine['edges']:
                width,frame,lag,side=max(fine['edges'])
                edge_name=dict(T='top',B='bottom',L='left',R='right')[side]
                times.append(f'Thin {edge_name} edge at {frame/row["fps"]:.2f}s')
            if fine['heat'] and max(fine['heat'])[0]>=12*fine['window']:
                times.append(f'Narrow detail at {max(fine["heat"])[1]/row["fps"]:.2f}s')
        bands=row.get('bands',{}).get('eyes',{}).get(key)
        if bands and bands['peaks']:
            _,frame,axis,pos=max(bands['peaks'])
            times.append(f'Dark band at {frame/row["fps"]:.2f}s ({axis} {pos})')
        if times:parts.append(names(key)+' · '+', '.join(times))
    return '<br>'.join(parts)


def table_row(r):
    key=r['file']
    name=escape(Path(key).stem)
    parent=escape(Path(key).parent.as_posix() if '/' in key else 'Earlier work')
    line=r['note'] or ', '.join(r['flags']) or ('No scan result' if r['state']=='Unreadable' else 'No review trigger at this sensitivity')
    if r['state']=='Reviewed' and r['active']:
        name=f'<a href="../{quote(key)}">{name} ↗</a>'
    seconds=r['frames']/r['fps'] if r['fps'] else 0
    scope='Current' if r['active'] else 'Earlier'
    from video_links import row_id
    return (f'<tr id="{row_id(key)}" data-group="{scope}" data-state="{r["state"]}">'
            f'<td><b>{name}</b><small>{parent} &nbsp; {seconds:.1f} s</small></td>'
            f'<td><strong class="{r["state"]}">{r["state"]}</strong></td>'
            f'<td>{escape(line)}<small>{detail(r)}</small></td></tr>')


def render(rows,stats,now):
    signals=sum(bool(r['flags'])for r in rows)
    count=lambda k:stats['states'].get(k,0)
    chosen=[r for r in rows if r['active'] and r['state']=='Reviewed']
    nd=len(rows)-count('Unreadable')
    body=''.join(table_row(r)for r in sorted(rows,key=lambda r:(not r['active'],STATES.index(r['state']),r['file'].lower())))
    text=(HERE.parents[1]/'tests/video_review.html').read_text(encoding='utf-8')
    for key,value in dict(FILES=len(rows),COMPLETE=nd,UNIQUE=stats['unique'],FRAMES=f"{stats['frames']:,}",
                     SIGNALS=signals,ACTIVE=now['files'],REVIEWED=len(chosen),HOLD=count('Hold'),
                     FINE=stats['fine'],BANDS=stats['bands'],NOSCAN=count('Unreadable'),ROWS=body).items():
        text=text.replace('@@'+key+'@@',str(value))
    return text


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--publish',action='store_true')
    parser.add_argument('--screen',action='store_true',help='Process missing or changed local clips first')
    parser.add_argument('--choice',nargs=3,metavar=('FILE','DECISION','NOTE'))
    args=parser.parse_args()
    if args.choice:
        key,state,note=args.choice
        choice(OUT/key,state,note)
        if not args.publish:return
    if args.screen:
        import fine_video as fine
        import frame_bands as bands
        vf.cv2.setNumThreads(1)
        for cache in (vf.CACHE,edges.CACHE,fine.CACHE,bands.CACHE):
            cache.mkdir(exist_ok=True)
            if cache.resolve()!=cache:raise ValueError('Unsafe cache')
        for p in vf.videos():
            vf.process(p)
            edges.process(p)
            fine.read_and_check(p)
            bands.analyse(p)
    choices=read(CHOICES) if CHOICES.is_file() else {}
    rows=inventory(choices)
    if not rows:raise RuntimeError('Empty video library')
    stats=summarize(rows)
    now=summarize([r for r in rows if r['active']])
    print('All',stats,'Current pages',now,flush=True)
    if args.publish:
        report=dict(version=2,summary=stats,current=now,videos=rows)
        write(INVENTORY,json.dumps(report,indent=1,ensure_ascii=False))
        write(PAGE,render(rows,stats,now))
        from video_links import enforce
        enforce(True)
    if stats['states'].get('Unreadable'):raise SystemExit(1)


if __name__=='__main__':main()
