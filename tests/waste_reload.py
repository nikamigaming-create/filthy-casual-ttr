"""A private cold restart mid-job, including the actual paired xNVSE save."""
import json
import time
from stocked_restart import fingerprints
from waste_cases import dispatch
from waste_atlas import verify
from waste_rooms import use,dismiss
from waste_house import stage,hit,talk
from waste_playtest import REGIONS,WORK
from wastes.crosscountry.places import Plan
from wastes.crosscountry.interiors import ROOMS

def write_pair(q):
    c=q.cold
    if any(path.exists() for path in c['files']):raise RuntimeError('Preserve existing pair')
    q.go('save '+c['name'])
    previous=None
    for _ in range(30):
        time.sleep(.62)
        try:
            current=fingerprints(c['files']) if all(path.stat().st_size>0 for path in c['files']) else None
        except (PermissionError,FileNotFoundError):
            previous=None
            continue
        if current and previous==current:
            c.update(saved=current,reload=True,pid=q.pid)
            print('Road pair written',q.pid,[f.stat().st_size for f in c['files']],flush=True)
            return
        previous=current
    raise RuntimeError('Missing or changing QA save')

def resume(q):
    p=Plan(REGIONS[0],ROOMS[0])
    r=p.r
    c=q.cold
    k=r.key+'House'
    entry=json.loads((WORK/'roads.json').read_bytes())['roads'][0]['inside']
    a,b,d,_=entry['entrance']
    x,y,z,_=entry['exit']
    def street():
        q.move(p.i+1,x-a,y-b,z-d,None,3.6)
        q.until('player.GetParentWorldspace',q.id(r.world),15)
        dismiss(q,'restart')
        q.until('GetActiveMenuMode',0)
        q.until('GetGlobalValue FCWRegion',1)
        q.until('GetGlobalValue FCWR1Layout',c['plan']+1)
        q.equal('GetGlobalValue FCWLock',0)
    def observe():
        return (q.get('player.GetParentCell'),q.get('GetStage '+k+'Job'),
                q.get('GetObjectiveDisplayed '+k+'Job 10'),
                *(q.global_(name) for name in ('Active','Trip','Seed','Passes','Region',
                  'R1Threat','R1Layout','R1Shift','R1HouseState','R1HouseStep',
                  'R1HouseStage','Rep')),q.get('player.GetItemCount SpareParts'))
    q.go('SetGS iXPBase 30000')
    if not c.get('reload'):
        dispatch(q)
        c['plan']=verify(q,r)
        street()
        q.assert_(use(q,p.i+1,p.i),'XR entrance before restart')
        stage(q,p,'Host',True)
        talk(q,p,0,1,True)
        q.until('GetGlobalValue '+k+'Stage',10)
        hit(q,p,0)
        q.until('GetGlobalValue '+k+'Step',1)
        q.equal('GetStage '+k+'Job',10)
        q.equal('GetObjectiveDisplayed '+k+'Job 10',1)
        q.equal('GetActiveMenuMode',0)
        c['memory']=observe()
        print('Save before restart',c['memory'],flush=True)
        write_pair(q)
        return
    q.assert_(c['pid']!=q.pid,'Expected a different game process')
    q.assert_(fingerprints(c['files'])==c['saved'],'The pair changed across restart')
    q.until('GetGlobalValue FCWTrack',1)
    q.until('GetActiveMenuMode',0)
    q.until('player.GetParentCell',q.id(p.i))
    current=observe()
    print('Save after restart',current,flush=True)
    q.assert_(current==c['memory'],('Changed story or route on restart',c['memory'],current))
    q.equal(p.k+'Host.HasLoaded3D',1)
    hit(q,p,1)
    q.until('GetGlobalValue '+k+'Step',2)
    hit(q,p,2)
    q.until('GetGlobalValue '+k+'Stage',20)
    talk(q,p,0,3,True)
    q.until('GetGlobalValue '+k+'Stage',100)
    q.equal('GetQuestCompleted '+k+'Job',1)
    q.equal('GetGlobalValue FCWRep',current[-2]+1)
    q.equal('player.GetItemCount SpareParts',current[-1]+2)
    # Use the real door twice more to see the restored exterior and visitor.
    q.move(p.i+8,0,-26,-4,None,.94)
    q.assert_(use(q,p.i+2,r.world),'XR departure after cold-load')
    q.until(p.k+'Guest.GetDisabled',0)
    q.assert_(verify(q,r)==c['plan'],'Unexpected route change')
    street()
    q.assert_(use(q,p.i+1,p.i),'XR on return')
    q.until(p.k+'Guest.HasLoaded3D',1)
    q.equal(p.k+'Signal.GetDisabled',0)
    q.equal('GetQuestCompleted '+k+'Job',1)
    q.equal('player.GetItemCount SpareParts',current[-1]+2)
    q.equal('player.GetDead',0)
    c.update(verified=True)
    print('Verified crossing, story, pay and return visitor',c['pid'],q.pid,flush=True)
