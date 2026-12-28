"""Create an offline playtest checklist for the known TTWVR 1.3 edition."""
from pathlib import Path
import json
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import ttr_release
from wastes.crosscountry.installer import BASE,CONFIG
from wastes.crosscountry.stories import JOBS, REGIONS
from wastes.crosscountry.residents import RESIDENTS
from wastes.crosscountry.witnesses import WITNESSES

TARGET=ROOT/'outputs/Filthy-Casuals-1.3-Checklist.html'
MODULAR=ROOT/'outputs/Filthy-Casuals-TTR-1.3-Playtest.zip'
HERE=Path(__file__).parent

def modules():
    def read(path):
        with ZipFile(path) as z:
            return [p.get('name') for p in ET.fromstring(z.read(CONFIG)).findall('.//plugin')]
    if ttr_release.sha(BASE)!='9460b4b177b56a887d87aec32429598a76310a454f9c2217f4e84c04042043ec':
        raise ValueError('Check the installer options before indexing')
    names=read(BASE)+['The Long Haul']
    if len(set(names))!=29 or len(names)!=29:raise ValueError('Expected 28 base options and The Long Haul')
    if MODULAR.exists():
        selected=read(MODULAR)
        if [n for n in selected if n!='The Long Haul']!=names[:-1] or selected.count('The Long Haul')!=1:
            raise ValueError('Reconcile installer and checklist')
    return names

def rows():
    names=modules()
    groups=[]
    ids=set()
    covered=set()
    def add(key,mods,name,action,expect,hint='',town=''):
        index=key.rstrip('*')
        if not re.fullmatch('[a-z0-9-]+',index) or index in ids:raise ValueError(index)
        ids.add(index)
        numbers=[] if mods=='-' else [int(n) for n in mods.split(',')]
        if any(n<1 or n>len(names) for n in numbers):raise ValueError(numbers)
        covered.update(numbers)
        groups[-1]['rows'].append(dict(id=index,star=key.endswith('*'),title=name,do=action,
            expect=expect,hint=hint,town=town,modules=[names[n-1] for n in numbers]))
    for line in (HERE/'headset-checklist.txt').read_text(encoding='utf8').splitlines():
        if line.startswith('#'):
            text,lead=line[1:].split('|')
            groups.append(dict(title=text,lead=lead,rows=[]))
        elif line=='%STOPS%':
            for i,(r,j,p,w) in enumerate(zip(REGIONS,JOBS,RESIDENTS,WITNESSES,strict=True),1):
                town=f'{i:02d}   /   {r.name}   /   {r.town}'
                add(f'job-{i}','29',j.name,
                    f'Find {j.lead} at dispatch. Read the objective on the Pip-Boy and choose how to finish the job.',
                    'The objective tracks your choice. Check the reward and a second conversation after settling.',
                    f'Look for the {j.thing}. The alternative check uses {j.skill} {j.check}.', town)
                add(f'room-{i}','29',p.name,
                    f'Find {p.lead} inside. Use the named objects, finish the task and return to the resident.',
                    'Speech, lip movement and subtitles match. The final reply reflects your choice. You can leave and re-enter.',
                    p.objective,town)
                add(f'clue-{i}','29',w.title,
                    f'Find {w.lead} on the street. Compare the first clue with the full trail on separate saves.',
                    'Both pieces count, even if found early. Check for a different resolution and only one payment.',
                    '',town)
        elif line:add(*line.split('|'))
    if covered!=set(range(1,30)) or sum(bool(row['town']) for g in groups for row in g['rows'])!=24:
        raise ValueError('Missing a feature or quest')
    return groups

def build():
    groups=rows()
    data=json.dumps(groups,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    template=(HERE/'headset-checklist.html').read_text(encoding='utf8')
    assert template.count('@@DATA@@')==1
    report=template.replace('@@DATA@@',data)
    tmp=TARGET.with_suffix('.pending')
    try:
        tmp.write_text(report,encoding='utf8')
        tmp.replace(TARGET)
    finally:tmp.unlink(missing_ok=True)
    print(TARGET, len(groups),'sections',sum(len(g['rows']) for g in groups),'checks, 29 options, 24 quests')
if __name__=='__main__':build()
