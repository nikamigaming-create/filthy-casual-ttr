"""Pin the private 1.3.1 playtest as a single set, without installing or copying game data."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json

import addon_evidence as evidence
import installer_independent as base
from installer_loadout import ORDER
from qa_terminal_report import HOST,FILES,OUT,POWERED,ROOT,need,read,sha

DEST=OUT/"Loadout.json"


def build():
    sources={k:ROOT/'outputs'/path for k,path in FILES.items()}
    sources.update(powered=ROOT/'outputs'/POWERED,bikeRecipe=evidence.RIDE)
    for p in sources.values():need(p.resolve()==p and p.is_file(),'Missing or linked file',p.name)
    ids={k:sha(p) for k,p in sources.items()}
    with ZipFile(sources["archive"]) as z:
        base.verify_payload(z.namelist())
        need(z.testzip() is None,'Damaged archive')
        base_count=len(z.namelist())
    with ZipFile(sources["reader"]) as z:
        need(z.testzip() is None,'Damaged reader')
        need(any(n.lower().endswith('robcofilthyqa.dll') for n in z.namelist()),'Missing reader')
    for key in ("tour","powered"):
        p=sources[key]
        meta=read(p.with_suffix('.json'))
        need(meta['base']==ids['archive'] and meta['host']==HOST["hostSha"] and
             meta['archive']==ids[key],key,'Incompatible package')
        if key=="powered":
            need(meta['parent']==ids['tour'] and ids[key]==sha(evidence.TOUR) and
                 meta==read(evidence.TOUR.with_suffix('.json')),'Rebuild and stage both overlays')
        import hashlib
        with ZipFile(p) as z:
            need(z.testzip() is None and len(z.namelist())==len(meta['files']) and
                 {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==meta['files'],
                 'Content mismatch',key)
    ride=read(evidence.RIDE)
    need(ride['runtime']==HOST["hostSha"] and len(ride['files'])==40,'Mismatched local bike import')
    for folder,members in ((ROOT,ride['source']),(evidence.RIDE.with_suffix(''),ride['files'])):
        for n,h in members.items():
            p=folder/n
            need(p.resolve().is_relative_to(folder) and sha(p)==h,'Different local input',n)
    modules,names=evidence.runtime_files(meta,ride)
    need(names==set(ORDER),'Recheck ESP order')
    return dict(version=1,scope='Private TTWVR simulator playtest only',game=HOST,packages={
            k:dict(file=p.relative_to(ROOT).as_posix(),sha256=ids[k]) for k,p in sources.items()},
            installerFiles=base_count,localBikeFiles=len(ride['files']),
            selector='All available modules including Archery and Support',
            tourChoice='Use exactly one Tour. Powered includes the normal Tour.',
            privateStack=['archive','powered','bikeRecipe','reader'],
            recipe='Run tools/roadside_bikes.py against the owned 8b installation. Keep the resulting local files private.',
            simulatedModules=modules,profilePluginOrder=ORDER,
            exclusions=['Physical headset acceptance','Flat game acceptance','Public distribution'])


def assemble():
    """Refresh fixed QA slots from the current installer. Never edit a live mod folder."""
    import os
    import subprocess
    import sys
    env=dict(os.environ,FC_TTR_VERSION="1.3",FC_TTR_REVISION="1.3.1",PYTHONDONTWRITEBYTECODE="1")
    def tool(path,*args):
        subprocess.run([sys.executable,'-B','tools/'+path+'.py',*args],cwd=ROOT,env=env,check=True)
    # Check the ZIP against its inputs before generating dependent plugins.
    tool('terminal_installer','--verify')
    tool('pool_tour')
    tool('powered_cues')
    tool('powered_cues','--verify')
    tool('roadside_bikes')
    tool('qa_terminal')
    # Playtest evidence is generated only after a live session. Transfer the
    # standard archive now so the untested loadout can be pinned first.
    dest=ROOT/'outputs'/FILES['tour']
    src=ROOT/'build/table-tour'/dest.name
    manifest=read(src.with_suffix('.json'))
    need(sha(src)==manifest['archive'] and manifest['host']==HOST['hostSha'] and
         manifest['base']==sha(ROOT/'outputs'/FILES['archive']),'Different Table Tour inputs')
    need(dest.parent.resolve()==dest.parent,'Unexpected QA destination')
    dest.parent.mkdir(exist_ok=True)
    for p in (dest,dest.with_suffix('.json')):
        need(p.resolve()==p and not p.is_symlink(),'Linked playtest output')
    if dest.exists() or dest.with_suffix('.json').exists():
        previous=read(dest.with_suffix('.json'))
        need(previous['archive']==sha(dest) and previous['host']==HOST['hostSha'],
             'Unrecognized standard Tour slot')
    for data in (src,src.with_suffix('.json')):
        final=dest.parent/data.name
        tmp=final.with_suffix(final.suffix+'.pending')
        need(tmp.resolve()==tmp and not tmp.exists() and data.resolve()==data,'Unexpected staging file')
        try:
            with tmp.open('xb') as f:f.write(data.read_bytes())
            need(sha(tmp)==sha(data),'Incomplete standard overlay')
            tmp.replace(final)
        finally:tmp.unlink(missing_ok=True)
    tool('powered_cues','--publish')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--publish',action='store_true',help='Refresh the fixed local QA receipt')
    parser.add_argument('--assemble',action='store_true',
                        help='Rebuild both Tour variants, local Roadside recipe and QA Terminal, then pin them')
    a=parser.parse_args()
    if a.assemble:assemble()
    data=build()
    text=json.dumps(data,indent=2,sort_keys=True,ensure_ascii=True)+'\n'
    need(DEST.resolve()==DEST and OUT.resolve()==OUT,'Wrong destination')
    if a.publish or a.assemble:
        OUT.mkdir(exist_ok=True)
        tmp=DEST.with_suffix('.pending')
        need(tmp.resolve()==tmp and not tmp.exists(),'Unexpected staging file')
        with tmp.open('x',encoding='ascii',newline='\n') as f:f.write(text)
        try:
            need(tmp.read_text(encoding='ascii')==text,'Incomplete write')
            tmp.replace(DEST)
        finally:tmp.unlink(missing_ok=True)
    need(DEST.is_file() and DEST.read_text(encoding='ascii')==text,'The local set has changed')
    print('Verified private set',sha(DEST),len(data['simulatedModules']),'DLLs',len(ORDER),'plugins')


if __name__=='__main__':main()
