"""Bind Core installer checks, gameplay receipts and media to the player ZIP."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

import core_playtest as play
from core_playtest import core, read, require, RAW

OUT = core.REVIEW
TITLES = {'quick':'Quick start','extended':'Expanded','custom':'All custom options'}
SHOTS = {'quick':('Quick start',127,1), 'expanded':('Expanded',157,1),
         'custom':('Mixed choices + Back',123,4),'guide':('Guide only',2,4),
         'comfort':('Four optional tweaks',12,4),'aid':('Eat and drink by hand',49,4),
         'all':('All custom options',167,4)}
VIDEOS = {'core-quick-arm':'Wrist-Boy.mp4', 'core-quick-pocket':'Holster-stereo.mp4',
          'core-quick-aid-1':'Pickup-stereo.mp4', 'core-quick-lamp':'Lamp-stereo.mp4',
          'core-extended-sip':'Drink-stereo.mp4','core-extended-seat':'Reload-stereo.mp4',
          'core-custom-sip':'Empty-stereo.mp4','core-custom-drop':'Smash.mp4'}
TEXT = {
    'arm':'Cycle the wrist tabs', 'full':'Compare full Pip-Boy tabs', 'arm-editor':'Wrist bindings and Back',
    'full-editor':'Full-screen bindings and Back', 'gear':'Change and restore gear settings',
    'wheels':'Page through both wheels and cancel', 'fingers':'Grip and finger response',
    'day':'Move outside in daylight', 'save':'Save, reload and restore the controller profile',
    'layout':'Save a holster layout', 'favorites':'Restore both favorites', 'pocket':'Preview and draw the pistol',
    'gun':'Draw from the weapon wheel', 'clear-gun':'Put the weapon away',
    'lost':'Lose tracking with the wheel open', 'missing':'Try with the right hand untracked',
    'clear-end':'Confirm both hands are free', 'night':'Return after dark', 'lamp':'Wrist and headlamp aiming',
    'sip':'Drink by hand', 'clear':'Release items and close the wheel',
    'safe':'Stow before reloading', 'ready':'Ready the pistol', 'auto':'Fire in automatic reload mode',
    'manual':'Turn on the manual reload guide', 'raise':'Raise the pistol', 'fire':'Fire one round',
    'mag':'Fetch the spare magazine', 'seat':'Insert and confirm the new round count',
    'drop':'Drink, let the empty bottle fall, and it smashes', 'throw':'Throw an empty bottle', 'low':'Set an empty bottle down whole',
    'height':'Move head and hands by 20 cm', 'grip':'Squeeze and release on both sides',
    'gait':'Walk, run, sprint and stop', 'turn':'Turn on the spot', 'reset':'Return to open ground',
}
for i in range(1,6):
    TEXT['aid-'+str(i)] = 'Pick up a drink, attempt ' + str(i)
    TEXT['clear-'+str(i)] = 'Stow and check the empty hand, attempt ' + str(i)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def installed():
    result = read(OUT/'mo2-receipt.json')
    require(result['archive'] == sha(core.OUT) and set(result['tests']) == set(SHOTS), 'Wrong MO2 report')
    for name, (_,count,pages) in SHOTS.items():
        run = result['tests'][name]
        require(run['files']==count and run['pages']==pages and run['backChecked']==(name=='custom')
                and all(run[k]==[] for k in ('missing','extra','changed','syntheticMasters')),
                'Incorrect private MO2 file comparison for ' + name)
        require(len(run['hover'])==(3 if pages==1 else 18) and all(0<=r['error']<4
                and r['enabled'] for r in run['hover']), 'Preview check failed for ' + name)
    return result


def observed(path, data, events, action, eye):
    session = data['session']
    require(data['reply']==[] and events[0]['label']=='begin' and
            events[0]['pid']==session['pid'] and events[-1]['label']=='complete'
            and events[0]['case']==events[-1]['case']==action.split()[0] and
            events[0]['args']==action.split()[1:] and events[-1]['frame']>=events[0]['frame'] and
            len([e for e in events if e['label']=='begin'])==1, 'Invalid gameplay receipt '+path.name)
    if eye:
        c = data['capture']
        require(data['accepted'] and data['sameSession'] and c['pid']==session['pid'] and c['eye']==eye
                and c['source']=='private simulator final composited stereo' and not c['audio']
                and data['frameCount']==data['stereoPairs']>1 and data['gaps']==0
                and data['duplicates']<data['frameCount']-1, 'Wrong game footage')
    else:
        require(data['passed'] and 'capture' not in data, 'Wrong receipt type')
    by = {}
    for e in events:
        by.setdefault(e['label'],[]).append(e)
    if action.endswith(' tabs') or action.endswith(' tabs tracked'):
        cycle = by['tab cycle'][0]['titles']
        pages = {e['screen']:(e['rows'],e['values']) for e in by['core tab']}
        require(sorted(pages)==cycle and all(p[0] and len(p[0])==len(p[1]) for p in pages.values()),
                'Unvisited or empty tab')
        return pages
    if action == 'core turn':
        turn = by['turn'][-1]
        a,b,c,d=turn['yaw']
        left,right,rest=[(y-x+180)%360-180 for x,y in ((a,b),(b,c),(c,d))]
        require(left*right<0 and min(abs(left),abs(right))>3 and abs(rest)<1.5 and
                turn['hand']==turn['open']==-1 and not turn['armed'] and
                turn['reader'] is False and turn['capture'] is None, 'Unexpected Core turn')
    if action in ('core gait','core gait stride'):
        stages = ('deadzone','walking','running','full stick','clicked','stopped')
        require(all(len(by.get(k,[])) == 1 for k in stages), 'Missing gait sample')
        rest, walk, run, full, sprint, stop = [by[k][0]['speed'] for k in stages]
        ap = by['clicked'][0]['ap']
        require(rest < 3 and stop < 3 and walk > 15 and min(run,full) > walk * 1.25
                and sprint > full * 1.12 and ap[0] > ap[1], 'Gaits or AP mismatch')
        if action.endswith('stride'):
            starts = by['start point']
            require([e['phase'] for e in starts]==list(stages[1:-1]) and
                    all(max(abs(a-b) for a,b in zip(e['origin'], starts[0]['origin'])) < 8
                        for e in starts), 'Different sprint starting position')
    if action.startswith('core wheel aid '):
        page = by['wheel page']
        item = by['aid equipped'][-1]
        require(all(e['items'] and e['page']==e['expected'] and e['hand']==0 for e in page)
                and item['base']==0x151A1 and item['remaining']==item['original']-1 and item['hand']==1,
                'No matching right-hand transfer')
    if action=='core wheel clear':
        require(by['hands clear'][-1]['wheel']==by['hands clear'][-1]['held']==-1,'Hand still occupied')
    if action.startswith('core wheel soda ') and action.split()[-1] in ('center','stow'):
        check = by['soda return'][-1]
        require(check['remaining']==check['initial']-1 and not check['food'], 'No consumption')
        if session['route']=='custom':
            empty = by['soda stowed'][-1]
            require(empty['now']==empty['later']==empty['was']+1,'Wrong empty bottle count')
        else:
            empty = by['no bottle return'][-1]
            require(empty['before']==empty['after'] and not check['empty'],'Unselected bottle return')
    if action in ('core wheel soda drop','core wheel soda throw','core wheel soda low'):
        fate = by['bottle let go'][-1]
        require(fate['broke']==fate['expected']==int(not action.endswith('low')) and fate['hand']==-1,'Wrong end of the empty bottle')


def verdict(attempts):
    if not attempts:return 'Open'
    if not attempts[-1]['ok']:return 'Hold'
    return 'Checked' if all(a['ok'] for a in attempts) else 'Retested'


def report():
    manifest = read(OUT/'Manifest.json')
    archive = sha(core.OUT)
    require(manifest['sha256']==archive, 'Mismatched ZIP')
    mo2 = installed()
    receipts = {}
    verified = {}
    for ext in ('.check.json','.diag.json'):
        for p in sorted(RAW.glob('core-*'+ext)):
            if p.resolve()!=p or not p.is_file():raise ValueError('Unexpected receipt')
            data = read(p)
            s = data['session']
            if s['archive']!=archive:continue
            key = p.name[:-len(ext)]
            if s['pid'] not in verified:
                play.verify(s,s['route'])
                verified[s['pid']]=s
            require(verified[s['pid']]==s and key not in receipts, 'Conflicting sessions or receipts')
            receipts[key]=(p,data)
    groups = {}
    for route in play.CASES:
        tests = []
        screens = {}
        for name,(action,eye) in play.plan(route).items():
            key = play.key(route,name)
            attempts = []
            for label,(p,data) in sorted(receipts.items(),key=lambda k:k[1][0].stat().st_mtime_ns):
                if label!=key and not label.startswith(key+'-'):continue
                events = data.get('markers',data.get('events',[]))
                if events and events[0].get('args')!=action.split()[1:]:continue
                require(data['session']['route']==route, 'Unexpected route')
                success = data.get('accepted',data.get('passed')) is True
                row = dict(receipt=sha(p),case=label,ok=success,pid=data['session']['pid'])
                if success:
                    pages = observed(p,data,events,action,eye)
                    if pages:screens[name]=pages
                    row.update(events=len(events),start=events[0]['frame'],end=events[-1]['frame'])
                    if eye:
                        row.update(eye=eye,frames=data['frameCount'],repeats=data['duplicates'],
                                   videoSha256=data['videoSha256'])
                        clip = OUT/VIDEOS[key]
                        if clip.is_file() and sha(clip)==data['videoSha256']:
                            row['video']=clip.name
                attempts.append(row)
            status = verdict(attempts)
            item = dict(key=key,action=action,label=TEXT[name],status=status,attempts=attempts)
            if key=='core-custom-gait' and 'core-custom-stride' in receipts:
                p, d = receipts['core-custom-stride']
                require(d['session']['route'] == route, 'Wrong walking profile')
                events = d['markers']
                if d.get('passed'):
                    observed(p, d, events, 'core gait stride', '')
                item['sameStart'] = dict(ok=d.get('passed') is True, pid=d['session']['pid'],
                    receipt=sha(p), samples=[{k:e[k] for k in ('label','speed','ap','start','pos')}
                                            for e in events if 'speed' in e])
                if not d.get('passed'):item['status']='Hold'
            tests.append(item)
        if set(screens)=={'arm','full'}:
            require(screens['arm']==screens['full'], 'Wrist and full Pip-Boy labels or values differ for '+route)
        groups[route]=dict(tests=tests,pages=screens.get('full',{}) if 'arm' in screens else {})
    return dict(archive=archive,hostSha=manifest['ttwvrSha256'],sessions=verified,groups=groups,
                mo2=sha(OUT/'mo2-receipt.json'),previews=sum(len(r['hover']) for r in mo2['tests'].values()))


def link(href, caption, cls=''):
    return f'<a class="{cls}" href="{quote(href)}">{escape(caption)}</a>'


def page(report):
    archive = report['archive']
    body = []
    for name, group in report['groups'].items():
        ok = sum(t['status'] in ('Checked','Retested') for t in group['tests'])
        detail = []
        for t in group['tests']:
            video = next((r['video'] for r in t['attempts'] if 'video' in r), None)
            caption = link(video,t['label'])+' &#8599;' if video else escape(t['label'])
            status = t['status']
            note = ' &middot; '+str(len(t['attempts']))+' attempts' if len(t['attempts'])>1 else ''
            if key:=next((a for a in t['attempts'] if not a['ok']),None):
                if key['case']=='core-quick-pocket':
                    caption += ('<p>The first reach brought the other holster under the resting hand. '
                                'The second preview took over. With the left hand clear I drew and '
                                'returned the pistol. Check two-hand overlap in a headset.</p>')
                elif key['case']=='core-custom-gait':
                    caption += ('<p>Two runs reached the same obstacle. Moving sideways met another one. '
                                'The last run started farther back on the same road.</p>')
                elif key['case']=='core-custom-turn':
                    caption += ('<p>The first test requested the separate QA reader’s hand state. '
                                'Core omits that add-on. The retest checked turns both ways, '
                                'centering and release in the game.</p>')
            if t.get('sameStart',{}).get('ok'):
                samples = {r['label']:round(r['speed']) for r in t['sameStart']['samples']}
                caption += ('<p>From the same start in game units per second, '
                            f"{samples['walking']} walking, {samples['running']} running, "
                            f"{samples['full stick']} at full stick and {samples['clicked']} sprinting.</p>")
            if t['key']=='core-extended-sip' and video:
                caption += '<p>The bottle briefly fills the left view. Check near-field comfort in the headset.</p>'
            detail.append(f'<li><div>{caption}</div><b class="{status}">{status}{note}</b></li>')
        size = len(group['tests'])
        summary = f'<summary>{TITLES[name]} <small>{ok} / {size}</small></summary>'
        parity = ''
        if group['pages']:
            tabs = group['pages']
            parity = ('<p>Both Pip-Boys showed the same labels and values across '
                      f'{len(tabs)} tabs and {sum(len(labels) for labels,_ in tabs.values())} rows.</p>')
        body.append(f'<details>{summary}{parity}<ul>{"".join(detail)}</ul></details>')
    groups = ''.join(body)
    comparisons = ''.join(f'<li><span>{escape(title)}</span><b>{n} files</b></li>' for title,n,_ in SHOTS.values())
    gallery = [('quick-1','Quick start'),('expanded-1','Expanded'),('all-2','Hands and inventory'),
               ('all-3','Pip-Boy and weapons'),('all-4','Comfort and supplies')]
    for f,_ in gallery:
        require((OUT/('mo2-'+f+'.png')).is_file(),'Run MO2 with --screens')
    nav = ''.join(f'<button type="button" data-src="mo2-{f}.png" aria-pressed="{str(i==0).lower()}">{title}</button>'
                  for i,(f,title) in enumerate(gallery))
    total = sum(len(g['tests']) for g in report['groups'].values())
    ok = sum(t['status'] in ('Checked','Retested') for g in report['groups'].values() for t in g['tests'])
    template = Path(__file__).with_name('core_start.html').read_text('utf-8')
    for k,v in (('PACKAGE',quote('../'+core.OUT.name)),('SHA',archive),('SECTIONS',groups),('INSTALLS',comparisons),
                ('GALLERY',nav),('COUNT',f'{ok} / {total}'),('PREVIEWS',str(report['previews']))):
        require('@@'+k+'@@' in template, 'Missing slot '+k)
        template = template.replace('@@'+k+'@@',v)
    from video_links import update
    return update(OUT/'Start.html',template)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--publish',action='store_true')
    args=cli.parse_args()
    data = report()
    for route,g in data['groups'].items():
        print(route, {x:sum(t['status']==x for t in g['tests']) for x in ('Checked','Retested','Hold','Open')})
    if args.publish:
        for name,content in [('Runtime.json',json.dumps(data,indent=2)),('Start.html',page(data))]:
            dest=OUT/name
            pending=dest.with_suffix('.writing')
            require(dest.resolve()==dest and pending.resolve()==pending and not pending.exists(),'Unsafe output')
            try:
                pending.write_text(content+'\n',encoding='utf-8',newline='\n')
                pending.replace(dest)
            finally:
                pending.unlink(missing_ok=True)


if __name__=='__main__':
    main()
