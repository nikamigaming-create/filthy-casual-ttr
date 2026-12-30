"""Make the local playtest card only for the exact tested archives."""
from pathlib import Path
from zipfile import ZipFile
from html import escape,unescape
import re
import json,sys,os,hashlib
import xml.etree.ElementTree as xml
from tour_cut import OUT,ROOT,CURRENT,RAW,safe,sha,read,require
from tour_gallery import write

REVIEW=ROOT/'outputs/FC-1.3.1-Review'
PATCH=ROOT/'build/table-tour/FC Table Tour - QA.zip'
card=read(REVIEW/'verified.json')
base=safe(ROOT/'outputs'/card['filename'])
pack=read(PATCH.with_suffix('.json'))
require(pack['host']==CURRENT and pack['base']==sha(base)==card['archive'] and
        pack['archive']==sha(safe(PATCH)) and card['mo2']['archive']==card['archive'],
        'Different tested build')
with ZipFile(base) as z:
    require(z.testzip() is None and len(z.infolist())==card['members'],'Base archive')
    install=z.read('Readme/docs/Filthy-field-install.txt').decode('utf8').replace('\r','')
    menu=xml.fromstring(z.read('fomod/ModuleConfig.xml'))
    choices=[(g.get('name'),[(x.get('name'),unescape(' '.join(re.sub('<[^>]*>', '',p) for p in x.findtext('description').split('</p>')[1:])).strip()) for x in g.iter('plugin')])
        for g in menu.iter('group') if not g.get('name').startswith(('01','Optional preview','Preview only.'))]
with ZipFile(PATCH) as z:
    require(z.testzip() is None and {k:hashlib.sha256(z.read(k)).hexdigest() for k in z.namelist()}==pack['files'],'Overlay archive')
    require('FC Table Tour.esp' in z.namelist(),'No tour plugin')
def evidence():
    receipt=safe(OUT/'playtest.json')
    old=read(receipt) if receipt.exists() else {}
    checks=old.get('checks',{}) if old.get('tour')==pack['archive'] else {}
    for src in sorted([*RAW.glob('*.diag.json'),*RAW.glob('*.check.json')]):
        d=read(src)
        s=d.get('session') or {}
        if s.get('tour')!=pack['archive'] or s.get('hostSha')!=CURRENT or s.get('archive')!=card['archive']:continue
        e=d.get('markers') or d.get('events') or []
        if not e or e[0].get('case')!='tour' or e[0].get('pid')!=s.get('pid'):continue
        passed=bool((d.get('passed') or d.get('accepted')) and d.get('reply')==[] and e[-1].get('label')=='complete')
        checks[src.name]=dict(passed=passed,pid=s['pid'],events=e,sourceSha=sha(src),
                              plugins=s['plugins'],modules=s['modules'],route=s['route'])
    ok=[v for v in checks.values() if v['passed'] and v['route']=='all' and v['events'][0].get('args')==['load']]
    require(ok and any(any(e['label']=='tour scripts' and e['tested']==pack['scripts'] and not e['errors']
            for e in v['events']) and sum(e['count'] for e in v['events'] if e['label']=='tour loaded')==pack['candidates']
            for v in ok),'No matching initialization case')
    return dict(host=CURRENT,installer=card['archive'],tour=pack['archive'],checks=checks,
        scope='Simulator only. Separate local tour build. No headset or multiplayer acceptance.')
record=evidence()
for p in (PATCH,PATCH.with_suffix('.json')):
    dest=safe(OUT/p.name)
    if dest.exists() and sha(dest)!=sha(p):
        require((OUT/'playtest.json').exists() and (sha(dest) if dest.suffix=='.zip' else read(dest)['archive'])==read(OUT/'playtest.json')['tour'],'Unmanaged earlier build')
    if not dest.exists() or sha(dest)!=sha(p):
        t=safe(dest.with_suffix(dest.suffix+'.part'))
        with t.open('xb') as f:f.write(p.read_bytes())
        require(sha(t)==sha(p),'Local copy')
        t.replace(dest)
write('playtest.json',json.dumps(record,indent=2))
template=(ROOT/'tests/playtest_card.html').read_text(encoding='utf8')
body=template.replace('@@BASE@@',card['archive']).replace('@@TOUR@@',pack['archive']).replace(
         '@@OPTIONS@@',json.dumps(choices,ensure_ascii=True).replace('<',r'\u003c')).replace(
         '@@MANUAL@@',escape(install)).replace('@@CONTROLS@@',escape((ROOT/'docs/CONTROLS-131.md').read_text(encoding='utf8').replace('**','')))
require('@@' not in body,'Slot')
write('Start-here.html',body)
print(len(choices),'groups',sum(len(q) for _,q in choices),'options',len(record['checks']),'local cases')
