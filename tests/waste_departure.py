"""Build a doorstep starter in the isolated simulator, then test the real load.

No stock, quest, difficulty or protection changes. The road is rolled by the
player's first departure. Only a new, verified FOS and co-save leave QA.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import time

import play_waste as slot
from stocked_restart import fingerprints
from waste_playtest import GATES,ESP,digest
from waste_reload import write_pair
from waste_cases import aim


def mirror(profile,mod,files):
    if '--waste-packaged' not in sys.argv or profile.name!='FC Private Playtest':
        raise RuntimeError('Departure uses an isolated packaged session')
    slot.preflight()
    slot.check()
    if any((slot.PROFILE/'saves').glob('FC_The_Waste.*')):
        raise FileExistsError('Keeping the existing West Pass save')
    for ext in ('.fos','.nvse'):
        key=Path('saves')/('FC_Stocked'+ext)
        if digest(profile/key)!=digest(slot.PROFILE/key):
            raise RuntimeError('Different starter in test slot')
    # Include the extra five plugins, resources and exact master order, even
    # when they are irrelevant to the starting position. The harness restores
    # these files and checks their pre-test digests on exit.
    src=slot.base.mod
    for rel,sha in json.loads(slot.base.manifest.read_text()).items():
        path=(mod/rel).resolve()
        if mod.resolve() not in path.parents or path in files:
            raise RuntimeError('Unexpected overlay '+rel)
        if not path.is_file() or digest(path)!=sha:
            files[path]=(src/rel).read_bytes()
    expected=json.loads((slot.MOD/slot.MARK).read_text())
    if any(slot.digest(files.get(mod/k,b''))!=v for k,v in expected.items()):
        raise RuntimeError('The installed road files differ from the package')
    for name in ('plugins.txt','loadorder.txt'):
        files[profile/name]=(slot.PROFILE/name).read_bytes()
    print('West Pass matching selection',len(expected),'road files',flush=True)


def check(q):
    c=q.cold
    g=GATES[0]
    target=q.id(g.base+5)
    q.head()
    installed=json.loads(slot.base.manifest.read_text())
    plugins=[name for name in installed if name.lower().endswith('.esp')]
    for esp in plugins:
        q.equal(f'IsModLoaded "{esp}"',1)
    print('West Pass active plugins',len(plugins)+1,flush=True)
    if not c['reload']:
        q.move(g.base+5,-6,-88,12,None,4)
        q.until('player.GetParentWorldspace','000DA726',20)
        q.go('player.SetAngle Z 0')
        q.head(-10)
        time.sleep(1.8)
    else:
        q.assert_(c['pid']!=q.pid and fingerprints(c['files'])==c['saved'],'Cold pair changed')
    q.until('player.GetParentWorldspace','000DA726')
    q.until('GetGlobalValue FCWTrack',1)
    q.until('GetActiveMenuMode',0)
    for key in ('Active','Map','Action','Loan','Lock'):
        q.equal('GetGlobalValue FCW'+key,0)
    q.equal('player.GetDead',0)
    q.equal('player.IsInCombat',0)
    q.equal('FCWGate00Loan.HasLoaded3D',1)
    pos=[q.get('player.GetPos '+k) for k in 'XYZ']
    caps=q.get('player.GetItemCount Caps001')
    distance=q.get('player.GetDistance '+target)
    q.assert_(caps>=75 and 30<distance<120,'Cannot hire at starting position')
    print('West Pass starter',q.pid,'reload',c['reload'],'position',pos,'distance',distance,
          'caps',caps,'time',q.get('GetGlobalValue GameHour'),'plugin',q.mod,flush=True)
    if not c['reload']:
        c.update(position=pos,caps=caps,plugin=q.mod)
        q.snap('west-starter')
        write_pair(q)
        return
    q.assert_(caps==c['caps'] and c['plugin']==q.mod,'Save changed on reload')
    q.assert_(max(abs(a-b) for a,b in zip(c['position'],pos))<12,'Starter shifted')
    q.snap('west-loaded')
    # Exercise the unmodified hiring interaction. Never save over the starter.
    q.assert_(aim(q,target,True,align=True,prepare=True),'Cannot reach mailbox')
    q.equal('GetCrosshairRef',target)
    q.xr('btn a press 215')
    q.until('GetActiveMenuMode',1001)
    q.equal('GetGlobalValue FCWMap',1)
    q.xr('btn a press 178')
    q.until('GetGlobalValue FCWLoan',1)
    q.equal('player.GetItemCount Caps001',caps-75)
    q.equal('GetGlobalValue FCWAtGate',1)
    q.assert_(fingerprints(c['files'])==c['saved'],'Starter was modified')
    print('West Pass verified fresh process and XR rental',caps,'to',caps-75,flush=True)
    c.update(verified=True)


def publish(c):
    dest=slot.PROFILE/'saves'
    if (os.name!='nt' or c['name']!='FC_The_Waste' or not c.get('verified')
            or fingerprints(c['files'])!=c['saved'] or dest.resolve().parent!=slot.PROFILE.resolve()
            or (slot.PROFILE/slot.MARK).read_text()!=slot.NAME):
        raise RuntimeError('Cannot publish unverified pair')
    # Stage on the same volume. Publish the FOS last, using exclusive Windows
    # rename semantics. Never overwrite a player's save of the same name.
    with tempfile.TemporaryDirectory(dir=slot.ROOT/'work',prefix='fc-departure-') as tmp:
        staged=[Path(tmp)/p.name for p in c['files']]
        for new,src in zip(staged,c['files'],strict=True):
            new.write_bytes(src.read_bytes())
        if fingerprints(staged)!=c['saved']:raise RuntimeError('Corrupt staged save')
        written=[]
        try:
            for p in reversed(staged):
                p.rename(dest/p.name)
                written.append(p)
        except BaseException:
            for p in written:
                if digest(dest/p.name)==c['saved'][staged.index(p)].hex():
                    (dest/p.name).rename(p)
            raise
        print('West Pass starter ready',dest,flush=True)
