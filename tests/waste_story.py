"""Use native conversations and quest journals, with setup markers for travel."""
import time
from waste_playtest import REGIONS
from waste_cases import activate,aim

def first(q):
    r=REGIONS[0]
    print('Dispatch',q.global_('R1Threat'),q.global_('R1Charge'),q.global_('Night'),flush=True)
    q.move(r.world+5,0,-101,6,0,2)
    target=q.id(r.world+5)
    print('Talking to Kit',q.get('FCWR1Contact.GetPos X'),q.get('FCWR1Contact.GetPos Y'),q.get('FCWR1Contact.HasLoaded3D'),q.get('FCWR1Contact.GetDead'),flush=True)
    if not aim(q,target):print('Activate contact',activate(q,r.world+5),flush=True)
    print('Menu',q.get('GetActiveMenuMode'),q.get('GetMenuTargetRef 1009'),flush=True)
    q.head(-4,q.aim_yaw)
    q.snap('hello')
    q.equal('GetMenuTargetRef 1009',target)
    state=q.core()
    print('Panel',state.get('dialogueSideDegrees'),state.get('dialoguePlacements'),flush=True)
    turn=state.get('dialogueSideDegrees',0)
    q.head(-13,q.aim_yaw+(38 if turn<0 else -29))
    q.snap('job')
    q.xr('btn a press 160')
    time.sleep(1.8)
    print('Answer',q.get('GetActiveMenuMode'),q.global_('R1State'),q.global_('R1Stage'),flush=True)
    q.snap('offer')
    time.sleep(4.6)
    if q.get('GetActiveMenuMode')==1009:
        from pete_scene import advance
        steps=1+int(q.get('player.GetAV Repair')>=30)
        print('Moving down',steps,flush=True)
        advance(q.xr,steps)
        q.snap('choices')
        q.xr('btn a press 185')
        time.sleep(2.35)
    print('Result',q.get('GetActiveMenuMode'),q.global_('R1State'),q.global_('R1Stage'),q.get('GetStage FCWR1Job'),flush=True)
    if q.get('GetActiveMenuMode')==1009:
        q.go('CloseAllMenus')
        print('Forced menu close for independent world test',flush=True)
        time.sleep(.7)
    q.head()
    q.until('GetGlobalValue FCWR1Stage',10)
    q.move(r.world+6,-102,0,16,90)
    if not aim(q,q.id(r.world+6)):print('Task activation',activate(q,r.world+6),flush=True)
    q.snap('fuse')
    q.until('GetGlobalValue FCWR1Stage',20)
    q.equal('GetStage FCWR1Job',20)
