"""Only used by private-playtest.py on the isolated MO2 profile."""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from wastes.crosscountry.records import DATA,ESP,MO,PROFILE,WORK
from wastes.crosscountry.atlas import REGIONS
from wastes.crosscountry.gates import GATES
FILES={}
CASE=os.environ.get('FC_WASTE_CASE','smoke')
NO_ROAD=CASE in ('off','club','trailkit','lastcall','baselinecraft','quietcraft',
                 'bookcraft','workshop','workhelp')

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mapped(path):
    """A world is close to a gigabyte. Let Windows page it instead of holding it all."""
    import mmap
    if not path.stat().st_size:return b''
    with path.open('rb') as f:return mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
def world_plugins():
    names={'fallout-1':'FCFallout1.esp','fallout-2':'FCFallout2.esp'}
    return [names[w] for w in os.environ.get('FC_WASTE_WORLDS','').split(',') if w]
def stage(root,profile,mod,existing=None):
    if root!=ROOT or profile!=MO/'profiles'/PROFILE or mod!=MO/'mods'/PROFILE:
        raise RuntimeError('The Long Haul fixture requires the private QA profile')
    if '--waste-packaged' in sys.argv:
        from wastes.crosscountry.installer import selection,files as payload
        entries=selection(not NO_ROAD)
        built=payload()
        if not NO_ROAD and any(data!=built[key.as_posix()].read_bytes() for key,data in entries.items()):
            raise RuntimeError('Repackage before verification')
    else:entries={} if NO_ROAD else {f.relative_to(DATA):f.read_bytes() for f in DATA.rglob('*') if f.is_file()}
    expected=os.getenv('FC_QA_EXPECTED_WASTE')
    if expected:
        if NO_ROAD:
            if entries:raise RuntimeError('The Long Haul was not deselected')
        else:
            digest_set=hashlib.sha256()
            for rel,data in sorted(entries.items()):
                if rel.as_posix()=='docs/The-Long-Haul.txt':continue
                digest_set.update(rel.as_posix().encode()+b'\0')
                digest_set.update(hashlib.sha256(data).digest())
            if digest_set.hexdigest()!=expected:raise RuntimeError('Expansion changed before staging')
    files={}
    heap=os.environ.get('FC_WASTE_QA_HEAP')
    if heap:
        # Isolated comparisons only. The installed xNVSE configuration is
        # never edited and this test override must not enter the installer.
        from wastes.crosscountry.records import GAME
        rel=Path('NVSE/nvse_config.ini')
        original=(GAME/rel).read_bytes()
        pattern=b'DefaultHeapInitialAllocMB = 500'
        if (mod/rel).exists() or original.count(pattern)!=1 or heap not in ('384','640','768'):
            raise ValueError('Invalid private xNVSE comparison')
        files[mod/rel]=original.replace(pattern,pattern[:-3]+heap.encode())
    for rel,data in entries.items():
        dest=(mod/rel).resolve()
        if mod.resolve() not in dest.parents or dest.exists():raise RuntimeError(f'Occupied QA slot {dest}')
        files[dest]=data
    if not NO_ROAD:
        if mod/ESP not in files:raise RuntimeError('Missing built expansion')
        files[mod/'NVSE/user_defined_functions/FCWProbe.txt']=(root/'tests/fixtures/FCWProbe.txt').read_bytes()
        for filename in ('plugins.txt','loadorder.txt'):
            path=profile/filename
            # Archery and Races may already have populated the private list.
            data=existing[path] if existing and path in existing else path.read_bytes()
            if ESP.lower().encode() in data.lower():raise RuntimeError('Preserving private plugin list')
            files[path]=data.rstrip()+b'\r\n'+ESP.encode()+b'\r\n'
        worlds=[w for w in os.environ.get('FC_WASTE_WORLDS','').split(',') if w]
        if worlds:
            from wastes.classic.build import payload as world_files
            for world in worlds:
                plugin,made=world_files(world)
                without=os.environ.get('FC_WORLD_WITHOUT')  # Leaves some built files out, to find which ones cause a fault.
                if without:made={r:f for r,f in made.items() if without not in r.as_posix()}
                base=mod.resolve()
                folders={}
                for rel,path in made.items():
                    if '..' in rel.parts:raise RuntimeError(f'Occupied QA slot {rel}')
                    dest=base/rel
                    # Thousands of files in a few folders: list each folder once instead of asking for every file.
                    if rel.parent not in folders:folders[rel.parent]={n.lower() for n in os.listdir(dest.parent)} if dest.parent.is_dir() else set()
                    if dest.name.lower() in folders[rel.parent] or dest in files:raise RuntimeError(f'Occupied QA slot {dest}')
                    files[dest]=mapped(path)
                for filename in ('plugins.txt','loadorder.txt'):files[profile/filename]+=plugin.encode()+b'\r\n'
                print('Staging optional world',world,len(made),'files',flush=True)
    if CASE in ('drive','passenger','recovery','preview','trailer','journey','cockpit','loop','flyover','belt','east','viaduct','split','checkpoint','nightshift','relay','coast','bypass','beams','layover','loaded','junctions'):
        files[mod/'NVSE/user_defined_functions/FCWDriveProbe.txt']=(root/'tests/fixtures/FCWDriveProbe.txt').read_bytes()
        if CASE=='beams':
            files[mod/'NVSE/user_defined_functions/FCWBeamProbe.txt']=(root/'tests/fixtures/FCWBeamProbe.txt').read_bytes()
    if CASE in ('trailer','speak','suite','dispatches','portraits','highlights','bright','torch','club','trailkit','lastcall','visit','loop','flyover','belt','east','viaduct','split'):
        os.environ['FC_AUDIO_FLOAT']='1'
    if CASE=='departure':
        from waste_departure import mirror
        mirror(profile,mod,files)
    FILES.clear()
    FILES.update({p:digest(p) if p.exists() else None for p in files})
    print('Staging The Long Haul',CASE,len(entries),'files',sum(map(len,entries.values())),flush=True)
    return files

def launch(run,root,profile,mod,marker,session):
    if not {'--the-long-haul','--qa-only','--reduced'}<=set(sys.argv):raise ValueError('Use isolated staging only')
    if not all((p/marker).is_file() for p in (profile,mod)):raise ValueError('Missing QA markers')
    if 'LocalSaves=true' not in (profile/'settings.ini').read_text():raise ValueError('Requires local saves')
    if profile.name!=PROFILE or mod.name!=PROFILE:raise ValueError('Wrong profile')
    stock={profile/'saves'/('FC_Stocked.'+s) for s in ('fos','nvse')}
    original={f:digest(f) for f in stock}
    test='FC_The_Waste' if CASE=='departure' else 'FC_RoadQa'
    if any((profile/'saves').glob(test+'.*')):raise RuntimeError('Preserving existing road fixture')
    baseline={d:digest(d) for d in (profile/'plugins.txt',profile/'loadorder.txt')}
    if session.exists():raise RuntimeError('Private fixture in use')
    os.environ['FC_XRSIM_DELIVERY']='1' if CASE=='trailer' or '--waste-hd' in sys.argv else '2'
    cold={'name':test,'reload':False,'files':[profile/'saves'/(test+'.'+s) for s in ('fos','nvse')]}
    try:
        run(cold)
        if cold['reload']:
            if any(not path.exists() for path in cold['files']):raise RuntimeError('Incomplete co-save')
            run(cold)
            if not cold.get('verified'):raise RuntimeError('Missing cold-load evidence')
            if CASE=='departure':
                from waste_departure import publish
                publish(cold)
            if cold.get('failed_exits'):raise RuntimeError(('Save checks completed with exit faults',cold['failed_exits']))
    finally:
        if any(not p.exists() or digest(p)!=h for p,h in original.items()):raise RuntimeError('Stocked save pair changed')
        if any(not p.exists() or digest(p)!=h for p,h in baseline.items()):raise RuntimeError('Private plugin list changed')
        if any((digest(p) if p.exists() else None)!=h for p,h in FILES.items()):raise RuntimeError('Restore expansion probe')
        if CASE in ('reload','drive','passenger','departure'):
            for p in cold['files']:p.unlink(missing_ok=True)
        print('Private plugin selection and stocked pair unchanged. Temporary payload removed.',flush=True)

class Test:
    def __init__(self,root,session,pid,ttr,xr,state,expr,core,take,await_play,cold):
        self.root=root
        self.session=session
        self.pid=pid
        self.go=ttr
        self.xr=xr
        self.state=state
        self.get=expr
        self.core=core
        self.take=take
        self.await_play=await_play
        self.cold=cold
        self.mod=int(expr('GetModIndex "FCTheLongHaul.esp"'))
        self.ok=0
        self.failed_views=[]
    def id(self,i):
        return f'{(self.mod<<24)|(i&0xffffff):08X}'
    def assert_(self,value,label):
        if not value:raise AssertionError(label)
        self.ok+=1
    def equal(self,expr,value):
        result=self.get(expr)
        self.assert_(result==value,(expr,result,value))
        return result
    def until(self,q,v,seconds=8):
        stop=time.monotonic()+seconds
        while True:
            val=self.get(q)
            if val==v:
                self.ok+=1
                return val
            if time.monotonic()>stop:raise RuntimeError(('Timed out',q,v,val))
            time.sleep(.09)
    def global_(self,k):return self.get('GetGlobalValue FCW'+k)
    def set(self,k,val):self.go('set FCW'+k+' to '+str(val))
    def call(self,name,args=''):
        return self.get(f'Call (CompileScript "FCTheLongHaul/{name}.txt")'+(' '+args if args else ''))
    def head(self,pitch=-7,yaw=0):
        self.xr('input clear',f'head pose 0 1.14 0 {yaw} {pitch} 0',
                'hand l grip pose -.36 .57 -.06 0 0 0','hand r grip pose .36 .57 -.06 0 0 0')
    def move(self,i,dx=0,dy=0,dz=0,yaw=None,delay=2.2):
        self.go(f'player.MoveTo {self.id(i)} {round(dx)} {round(dy)} {round(dz)}')
        time.sleep(delay)
        if yaw is not None:
            self.head()
            time.sleep(.24)
            diff=(self.get('player.GetAngle Z')-yaw+180)%360-180
            self.head(-5,round(diff,2))
        time.sleep(.5)
    def snap(self,name):
        label='waste-'+name
        for retry in range(3):
            try:
                self.take(label)
                break
            except RuntimeError as exc:
                if not str(exc).startswith(('Incomplete stereo feed','Uneven stereo feed',
                                            'Insufficient time in the composed-eye feed')):raise
                print(label,'rejected take',str(exc),flush=True)
                if retry>=2:
                    self.failed_views.append(label)
                    print('Missing stereo view',label,flush=True)
                    return
                time.sleep(1)
        path=self.root/'work/eye-review'
        path.mkdir(exist_ok=True)
        (path/(label+'.jpg')).write_bytes((self.session/(label+'.jpg')).read_bytes())
        print('Composed pair',name,[round(self.get(f'player.GetPos {k}')) for k in 'XYZ'],
              'heading',round(self.get('player.GetAngle Z')),flush=True)
    def script_check(self):
        failures=[]
        for p in sorted((DATA/'NVSE/user_defined_functions/FCTheLongHaul').glob('*.txt')):
            value=self.get(f'CompileScript "FCTheLongHaul/{p.name}"')
            if not value or value=='00000000':failures.append(p.name)
        print('Function compile failures',failures,flush=True)
        return failures
    def smoke(self):
        print('On load',self.mod,'registered',self.global_('Track'),'zone',self.call('Zone'),
              'quest',self.get('GetQuestRunning FCWRoute01'),flush=True)
        failures=self.script_check()
        self.go('set GameHour to 15.4')
        self.go('player.SetGhost 1')
        self.head()
        self.move(GATES[0].base+1,0,-360,0,24)
        self.snap('pass')
        self.move(REGIONS[0].world+8,32,-755,14,340,4)
        self.snap('yard')
        print('Region',self.global_('Region'),'world',self.get('player.GetParentWorldspace'),
              'Kit',self.get('FCWR1Contact.HasLoaded3D'),flush=True)
        self.move(REGIONS[0].world+14,-1220,0,10,90)
        self.snap('cable')
        self.move(GATES[4].base+1,0,0,2,180,3)
        self.snap('first')
        self.assert_(not failures,failures)
        self.equal('GetGlobalValue FCWTrack',1)
        self.equal('GetGlobalValue FCWRegion',1)
        self.equal('GetQuestRunning FCWRoute01',1)
        self.equal('player.GetParentWorldspace',self.id(REGIONS[0].world))
    def run(self):
        for probe in ('FCWProbe.txt','FCWDriveProbe.txt','FCWBeamProbe.txt'):
            if any(p.name==probe for p in FILES):
                value=self.get(f'CompileScript "{probe}"')
                self.assert_(value and value!='00000000',('Test script did not compile',probe))
        heap=self.get('GetDefaultHeapSize')
        expected=os.environ.get('FC_WASTE_QA_HEAP')
        print('Game heap',heap,'override',expected or 'none',flush=True)
        if expected:
            self.assert_(heap in (int(expected),int(expected)*1048576),('Inactive heap comparison',heap))
        if NO_ROAD:
            self.assert_(self.mod in (-1,255),('Expansion should be absent',self.mod))
            self.equal('IsModLoaded "FCTheLongHaul.esp"',0)
            if CASE in ('bookcraft','workshop','workhelp'):
                from waste_garden import workbench
                workbench(self,CASE)
            if CASE in ('baselinecraft','quietcraft'):
                from waste_garden import run
                run(self,'stockcraft' if CASE=='baselinecraft' else CASE)
            if CASE in ('trailkit','lastcall'):
                import fc_outing
                getattr(fc_outing,CASE)(self)
            if CASE=='club':
                from filthy_cinema import suite
                suite(self)
            return
        self.assert_(0<self.mod<255,self.mod)
        if CASE=='departure':
            from waste_departure import check
            check(self)
        elif CASE=='smoke':self.smoke()
        else:
            from waste_cases import play
            play(self,CASE)

def check(*args):
    q=Test(*args)
    try:
        q.run()
        if q.failed_views:
            print('Actions finished with missing views',CASE,flush=True)
            raise RuntimeError(('Rejected stereo views',q.failed_views))
    finally:print('The Long Haul',CASE,q.pid,q.ok,'assertions passed',flush=True)
