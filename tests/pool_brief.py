"""Build the private offline pool comparison page from the measured results."""
from pathlib import Path
from html import escape
from string import Template

from qa_terminal_report import OUT,need,read,sha,receipts
from pool_comparison import recheck


def phase_details(runs):
    groups=[]
    base=0
    for run in runs:
        geometry=run['geometry']
        for scan in geometry.get('phases',[]):
            idx=scan['index']
            raw=geometry['raw'][idx]
            body=[]
            for grid in scan['grids']:
                values=[e['errorPct'] for e in grid['probes'] if e['contact']]
                bounds='—'
                if values:
                    lo,hi=min(values),max(values)
                    bounds=f'{lo:+.2f}% to {hi:+.2f}%' if hi-lo>.005 else f'{lo:+.2f}%'
                body.append(f"""<tr><td>{grid['hz']} Hz</td><td>{len(values)} / 8</td><td>{bounds}</td></tr>""")
            groups.append(f"""<section><h3>Shot {base+idx+1} · {raw['offsetMm']:.1f} mm</h3>
                <table><thead><tr><th>Rate</th><th>Hits</th><th>Launch difference</th></tr></thead>
                <tbody>{''.join(body)}</tbody></table></section>""")
        base+=len(run['samples'])
    if not groups:return ''
    return f"""<details class="scan"><summary>What happens if the frame arrives a little later?</summary>
        <p>Each row samples the same motion at eight evenly spaced points in the frame cycle.
        The rear hand speed stays fixed. Values show the smallest and largest speed differences between
        TTWVR and PoolVR. The recording stops at the original hit, so some cycles end before PoolVR detects contact.</p>
        <p>These are timing experiments on the closest shot to centre and every shot outside the tip radius.
        They do not measure headset refresh or change the grade.</p><div>{''.join(groups)}</div></details>"""


def page(data,totals):
    # Every row in this plot corresponds to the original controller timestamps.
    steps=[s for run in data['replay'] for s in run['samples']]
    physical=[s for r in data['replay'] for s in r['geometry']['raw']]
    dense=[s for r in data['replay'] for s in r['geometry']['dense']]
    first=[s for r in data['replay'] for s in r['geometry'].get('first',[None]*len(r['samples']))]
    shifted=[s for r in data['replay'] for s in r['geometry'].get('retimed',[None]*len(r['samples']))]
    clock=[s for r in data['replay'] for s in r['geometry'].get('native',[None]*len(r['samples']))]
    def timing(row):
        if not row or row.get('leadMs') is None:return 'No bracket'
        v=row.get('handMps')
        rate=f'{v:.3f} m/s' if v is not None else 'Short history'
        return f"{row['leadMs']:.2f} ms before the frame · {rate}"
    grades=totals['verdicts']
    def pct(x):
        return '—' if x is None else f'{x:.2f}%'
    def detail(row):
        if row is None:return 'Unavailable'
        if row.get('unavailable'):return 'No valid 45 ms grip history'
        if not row['contact']:return 'No crossing bracket' if row.get('unbracketed') else 'Miss'
        tone='pass' if abs(row['errorPct'])<=5 else 'fail'
        result=f"""<span class="{tone}">{row['ballMps']:.3f} m/s ({row['errorPct']:+.2f}%)</span>"""
        if 'handMps' in row:result+=f" · grip {row['handMps']:.3f} m/s"
        if 'sampleOffsetMm' in row:
            result+=f""" · offset {row['sampleOffsetMm']:.2f} mm · slope {row['sampleSlopeDeg']:.2f}°"""
        return result+f""" · axial depth {row['depthMm']:.2f} mm · lead {row['leadMs']:.2f} ms"""
    actions=data['actions']
    hits=[x for x in actions if x['struck']]
    need(len(hits)==len(steps),'Timeline and shot total')
    film=OUT/'Cue-clearance-stereo.mp4'
    sight=next((x for x in hits if x.get('eye')=='stereo' and film.is_file()
                and x['video']==sha(film)),None)
    if sight:
        begin=max(0,sight['seconds']-4.2)
        video=f"""<div class="eye"><video controls playsinline muted preload="metadata" src="{film.name}#t={begin:.2f}" aria-label="Both final simulator eyes"></video>
        <div class="label">Both eyes &nbsp; / &nbsp; shot confirmed at {sight['seconds']:.1f} s</div></div>"""
    else:video=''
    scope='Within tolerance' if all(grades[k]['accepted'] for k in ('raw','dense','first','retimed')) else 'Needs review'
    scope+=' · Overall '+('pass' if totals['accepted'] else 'hold')
    meta=data['build']
    buttons=[]
    for tag,name in [('all','All strokes'),('free','Free'),('locked','Locked')]:
        buttons.append(f'<button data-type="{tag}" aria-pressed="{str(tag=="all").lower()}">{name}</button>')
    descriptions={'slip':'Rear hand slip','left-loss':'Lost left hand','right-loss':'Lost right hand',
                  'left-grip-loss':'Left grip lost','right-grip-loss':'Right grip lost',
                  'edge-left':'Left edge','edge-right':'Right edge','blocked':'Blocked line','quiet':'Feedback off',
                  'fullfree':'Lock off','pause':'Paused frame','longpause':'Expired lock'}
    bindings={'instant':'Full pull','front':'Front trigger','trigger':'Rear trigger','stick':'Stick click','free':'Free stroke'}
    bars=[]
    for n,(a,s,hit) in enumerate(zip(hits,steps,physical,strict=True),1):
        style,duration,kind,stance=a['controls']
        desc=descriptions.get(kind,bindings[style])
        dif=hit.get('errorPct')
        tone='fail' if dif is None or abs(dif)>5 else 'pass'
        difference=f'{dif:+.2f}%' if dif is not None else 'Miss'
        ref=f"{hit['ballMps']:.3f}" if hit['contact'] else '—'
        pos=50 if dif is None else min(99,max(1,50+dif*10))
        stroke=f"{a['case']} · {stance} · {duration} ms"
        verdict='Controls passed' if a['passed'] else 'Check '+', '.join(a['failures'])
        factor=f"{a['transfer']:.4f}" if a.get('transfer') is not None else 'unavailable'
        bars.append(f"""<details class="log" data-kind="{s['mode']}"><summary>
        <span class="index">{n:02d}</span><span>{escape(desc)}</span>
        <span class="number">{s['gameBallMps']:.3f}</span><span class="number">{ref}</span>
        <span class="track {tone}">{'' if dif is None else f'<i style="left:{pos:.2f}%"></i>'}</span>
        <span class="number {tone}">{difference}</span></summary>
        <div class="extra">{escape(stroke)}<br>Rear hand {s['handMps']:.3f} m/s &nbsp; · &nbsp; Cue {s['gameCueMps']:.3f} m/s &nbsp; · &nbsp;
        <br>Offset {hit['offsetMm']:.1f} mm &nbsp; · &nbsp; Elevation {hit['slopeDeg']:.1f}° &nbsp; · &nbsp; Level control {s.get('referenceBallMps','—')} m/s
        <br>Recorded intervals {detail(hit)}
        <br>Finer steps {detail(dense[n-1])}<br>First crossing, frame speed {detail(first[n-1])}
        <br>First crossing, speed at contact {detail(shifted[n-1])}
        <br>Native tip crossing {timing(clock[n-1])}<br>
        Axis difference {s['axisDifferenceDeg']:.2f}° &nbsp; · &nbsp; Last interval {s['lastStepMs']:.1f} ms
        <br>{escape(verdict)} · Transfer factor {factor}
        <br>Impact pulses {a['pulses']} &nbsp; · &nbsp; Health {a['before']} → {a['health']} &nbsp; · &nbsp; Bridge gap {str(a['bridgeMm'])+' mm' if a.get('bridgeMm') is not None else 'unverified'}
        </div></details>""")
    checks=[]
    for tag,title in [('nine-foot','Nine-foot table'),('saloon','Saloon table')]:
        rows=[x for x in data['game']['runs'] if x['table']==tag]
        checks.append(f'<div class="box"><h3>{title}</h3><b>{len(rows)} shots</b><p>Largest timing differences</p><p>First contact {max(x["firstMs"] for x in rows):.2f} ms<br>At rest {max(x["stopMs"] for x in rows):.2f} ms</p></div>')
    def status(section):
        return '<span class="pass">Pass</span>' if section['accepted'] else '<span class="fail">Hold</span>'
    ctl=grades['controls']
    results=[]
    for key,title in (('raw','Original intervals'),('dense','Finer steps'),('first','First crossing'),
                      ('retimed','Speed at contact'),
                      ('centre','Level control'),('centreDense','Level control at finer steps')):
        section=grades[key]
        results.append(f"""{title} · {status(section)} · {section['within']} of {section['total']} within 5%
                       · {section['measured']-section['matched']} misses · {section['total']-section['measured']} unavailable
                       · largest difference {pct(section['worstPct'])}""")
    results.append(f"""Controls · {status(ctl)} · {ctl['completed']} passed in {ctl['attempts']} attempts
                   · {len(ctl['noHits'])} without contact · {len(ctl['setups'])} stopped before the bridge""")
    for key,title in (('shot','Single hits'),('transfer','Transfer factor'),('motion','Ball travel'),
                      ('feedback','Simulator pulses'),('health','Health')):
        section=grades[key]
        results.append(f"""{title} · {status(section)} · {section['passed']} of {section['total']}""")
    if ctl['missing']:results.append('Missing controls · '+escape(', '.join(ctl['missing'])))
    interrupted='<h2>Comparison checks</h2><p>'+'<br>'.join(results)+'</p>'
    flagged=[a for a in actions if not a['passed']]
    if flagged:
        reasons=[]
        for a in flagged:
            status_text='outside coverage' if a['exempt'] else ', '.join(a['failures'])
            detail_text=a.get('reason')
            reasons.append(escape(' · '.join(filter(None,[a['case'],a['outcome'],detail_text,status_text]))))
        interrupted+=f'<details class="fault"><summary>{len(flagged)} attempts to review</summary><p>{"<br>".join(reasons)}</p></details>'
    interrupted+=phase_details(data['replay'])
    return Template(Path(__file__).with_suffix('.html').read_text(encoding='utf-8')).substitute(
        status=scope,video=video,hash=meta['archive'][:10],rev=totals['revision'][:8],total=len(hits),
        matched=totals['matched'],refined=totals['dense'],worst=pct(totals['error']),within=totals['within'],
        central=pct(totals['worst']),dense=pct(totals['denseError']),off='—' if totals['offset'] is None else f"{totals['offset']:.1f}",
        first=totals['first'],crossing=pct(totals['firstError']),
        timed=grades['retimed']['within'],timedMax=pct(grades['retimed']['worstPct']),
        interrupted=interrupted,attempts=len(actions),buttons=''.join(buttons),bars=''.join(bars),
        checks=''.join(checks),offline=f"{totals['offline']:,}",free=totals['modes']['free'],
        locked=totals['modes']['locked'])


if __name__=='__main__':
    build,entries=receipts()
    data=read(OUT/'PoolVR.json')
    from video_links import update
    result=update(OUT/'PoolVR.html',page(data,recheck(data,build,entries)))
    (OUT/'PoolVR.html').write_text(result,encoding='utf-8')
