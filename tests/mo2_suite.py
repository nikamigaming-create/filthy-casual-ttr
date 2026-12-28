'''Exercise the unmodified FOMOD installer on an isolated desktop. No real game.'''
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import time

import mo2_installer_qa as mo
from fc_catalog import MODS, MASTER_SET, POOL, choice_name
from fc_fomod import require

# Deliberately include no selection, missing masters, implicit dependencies,
# opt-in features, mutually exclusive DLL variants and two both-clicked bundles.
CASES={
    'quick':     ('quick', (), False, (1,)),
    'limited':   ('extended', (), False, (1,)),
    'poolonly':  ('extended', (), POOL, (1,)),
    'extended':  ('extended', (), True, (1,)),
    'custom':    ('custom', ('Flashlight','ControllerRemapping','CreatureRiding'), False, (2,3,5,6)),
    'optional':  ('custom', ('SaloonNine','Flashlight','EyebotRecorder','Archery'), True, (5,7)),
    'guide':     ('custom', (), False, (1,)),
    'bundles':   ('custom', ('MouthConsumption','CityPlans','FactionCompany'), True, (2,6)),
    'preview':   ('custom', (), False, (7,8)),
    'all':       ('custom', tuple(MODS), True, (2,3,4,5,6,7)),
}
REVIEW=mo.ROOT/'outputs/FC-1.3.1-Review'
RECEIPT=REVIEW/'mo2-receipt.json'
CUSTOM_PAGES=7

def digest():
    return hashlib.sha256(mo.OUT.read_bytes()).hexdigest()

def clear_private_copy():
    work=mo.WORK
    # Never adopt or clean an existing folder. Called only after we created it.
    require(work==mo.ROOT/'work/mo2-qa' and work.is_dir() and work.resolve(strict=True)==work,
            'Unexpected private MO2 location')
    require((work/'.fc-local-qa').is_file(),'Unrecognized private MO2 instance')
    for p in (work,*work.rglob('*')):
        require(not p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,'Link in MO2 scratch')
    for retry in range(5):
        try:
            shutil.rmtree(work)
            break
        except PermissionError:
            if retry==4:raise
            time.sleep(.5)

def check_previews(events,wizard):
    # Match the on-screen pixels against every different piece of art
    # from the installed ZIP. This detects a stale or blank first-page
    # preview even when the chosen module installs the correct files.
    from PIL import Image
    import io
    import numpy as np
    def sample(im):
        return np.asarray(im.convert('RGB').resize((162,84),Image.Resampling.LANCZOS),dtype=np.float32)
    with mo.ZipFile(mo.OUT) as package:
        xml=mo.ET.fromstring(package.read(mo.CONFIG))
        assets={p.get('name'):p.find('image').get('path').replace(chr(92),'/') for p in xml.iter('plugin')}
        images={path:sample(Image.open(io.BytesIO(package.read(path)))) for path in set(assets.values())}
    matrix=np.stack(list(images.values()))
    names=list(images)
    rows=[]
    for v in events:
        if v['event']!='hover':continue
        name=v['option']
        n,i=v['number'],v['row']
        with Image.open(mo.WORK/f'hover-{n}-{i}.png') as pix:
            actual=sample(pix)
        distance=np.mean(abs(matrix-actual),axis=(1,2,3))
        best=int(distance.argmin())
        path=names[best]
        require(name in assets and path==assets[name] and float(distance[best])<4.0 and v['match'],
                f'Wrong preview {name}, text {v["match"]}, image {path}, error {distance[best]:.3f}, caption {v["text"][:90]}')
        rows.append(dict(page=n,option=name,enabled=v['enabled'],selected=v['checked'],
                         image=path,error=round(float(distance[best]),3),heading=v['text'][:65]))
    for page in wizard:
        seen=[v for v in rows if v['page']==page['number']]
        require(seen and len({v['option'] for v in seen})==len(seen) and
                page['preview'] in [v['option'] for v in seen] and
                (not page['chosen'] or page['preview'] in page['chosen']),'Missing option preview')
    return rows


def exercise(name,archive,images):
    route,selected,active,pages=CASES[name]
    print('Testing',name,flush=True)
    require(not mo.WORK.exists() and not mo.WORK.is_symlink(),'Private MO2 folder already exists')
    owner=secrets.token_hex(16)
    environ=os.environ.copy()
    try:
        masters=set(MASTER_SET) if active is True else set(active or ())
        test_back=name=='custom'
        expected=mo.prepare(route,list(selected),masters,owner=owner,test_back=test_back,preview=name=="preview")
        mo.run()
        mo.inspect(expected)
        events=[json.loads(r) for r in (mo.WORK/'events.jsonl').read_text(encoding='utf8').splitlines()]
        result=json.loads((mo.WORK/'comparison.json').read_text())
        require(result['archive']==archive,'Archive changed during review')
        wizard=[v for v in events if v['event']=='page']
        back=[v for v in events if v['event']=='back']
        require(len(back)==int(test_back) and (not back or back[0]['chosen']==wizard[1]['chosen']),
                'Missing or incorrect Back preserving the first group')
        require(len(wizard)==result['pages']==(8 if name=='preview' else CUSTOM_PAGES if route=='custom' else 1),'Unexpected page count')
        require(all(v['number']==i+1 and v['next']==('Install' if i==len(wizard)-1 else 'Next')
                    for i,v in enumerate(wizard)),'Wizard navigation failed')
        require(all(any(tag=='screenshotLabel' and w>0 and h>0 for tag,w,h in v['images'])
                    for v in wizard),'Missing preview in native MO2 dialog')
        previews=check_previews(events,wizard)
        print('Verified previews',len(previews),flush=True)
        if route=='custom':
            clicks=sorted(k for v in wizard[1:] for k in v['chosen'])
            expected_clicks=sorted(map(choice_name,selected))
            if name=='preview':
                expected_clicks.append('View upcoming projects')
                require([v['disabled'] for v in events if v['event']=='preview']==[len(mo.installer.LOCKED)],
                        'Roadmap choices must be disabled')
            require(clicks==expected_clicks,f'Checkbox mismatch in {name} {clicks}')
        if images:
            for i in pages:
                target=REVIEW/f'mo2-{name}-{i}.png'
                require(target.resolve()==target,'Linked screenshot destination')
                shutil.copyfile(mo.WORK/f'page-{i}.png',target)
        return dict(route=route,previewLocked=len(mo.installer.LOCKED) if name=='preview' else 0,syntheticMasters=sorted(masters),backChecked=bool(back),modules=list(selected),files=result['files'],
                    pages=len(wizard),hover=previews,previews=[v['images'][0][1:] for v in wizard],
                    missing=result['missing'],extra=result['extra'],changed=result['changed'])
    finally:
        for k in set(os.environ)-set(environ):del os.environ[k]
        os.environ.update(environ)
        marker=mo.WORK/'.fc-local-qa'
        if marker.is_file() and marker.read_text(encoding='ascii')==owner:clear_private_copy()

def main():
    global REVIEW, RECEIPT, CASES, CUSTOM_PAGES
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--screens',action='store_true',help='Keep current wizard previews in the review directory')
    p.add_argument('--core',action='store_true',help='Test only the Core player ZIP')
    args=p.parse_args()
    if args.core:
        import fc_player
        mo.OUT=fc_player.OUT
        REVIEW=fc_player.REVIEW
        RECEIPT=REVIEW/'mo2-receipt.json'
        CUSTOM_PAGES=4
        CASES={
            'quick': ('quick', (), False, (1,)),
            'expanded': ('extended', (), False, (1,)),
            'custom': ('custom', ('Flashlight','ControllerRemapping','Walking'), False, (2,3,4)),
            'guide': ('custom', (), False, ()),
            'comfort': ('custom', ('Height','Grip','Walking','Bottles'), False, (4,)),
            'aid': ('custom', ('MouthConsumption',), False, (2,)),
            'all': ('custom', fc_player.OPTIONS, False, (2,3,4)),
        }
    require(REVIEW.resolve()==REVIEW and RECEIPT.resolve()==RECEIPT,'Unexpected receipt path')
    REVIEW.mkdir(exist_ok=True)
    archive=digest()
    report=dict(archive=archive,organizer=hashlib.sha256((mo.MO/'ModOrganizer.exe').read_bytes()).hexdigest(),
                fomod=hashlib.sha256((mo.MO/'plugins/installer_fomod.dll').read_bytes()).hexdigest(),
                tests={})
    for name in CASES:
        report['tests'][name]=exercise(name,archive,args.screens)
    require(digest()==archive,'Installer changed before publication')
    RECEIPT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('Native MO2 route checks passed',len(CASES),archive,flush=True)

if __name__=='__main__':main()
