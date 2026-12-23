"""Exercise native dialogue, activator and quest records on disposable saves.

Setup moves to a free point in the room. Controller mode requires actual
crosshair focus and A on every target. Script mode drives Activate on the
placed references for breadth and checks both outcomes without fake clicks.
"""
import math
import time
from waste_playtest import REGIONS
from waste_cases import aim,activate
from waste_rooms import face,dismiss,where
from wastes.crosscountry.places import Plan,STEP,walkable
from wastes.crosscountry.interiors import ROOMS
from wastes.crosscountry.identity import home,button,resident
from wastes.crosscountry.residents import RESIDENTS

# Which side has a clear line to the machinery, looking towards +Y at zero.
ORIENT=((0,0,0),(0,0,90),(180,0,0),(0,0,0),(0,0,0),(0,0,0),(0,0,0),(0,180,0))
def approach(p,label):
    t=p.points[label]
    x,y=t.xy
    if label=='Host':yaw=t.position[3]-180
    elif label.startswith('Machine'):yaw=ORIENT[p.n-1][int(label[-1])]
    else:yaw=0
    a=math.radians(yaw)
    off=101
    dx,dy=x-off*math.sin(a),y-off*math.cos(a)
    def cost(tile):
        u,v=tile
        distance=math.hypot(u-x,v-y)
        if distance<70 or distance>139:return 1000+distance
        if label!='Host':
            px,py=p.points['Host'].xy
            if math.hypot(px-u,py-v)<61:return 800
        return math.hypot(u-dx,v-dy)+.3*abs(100-distance)
    tiles=walkable(p)
    u,v=min(((x+STEP//2,y+STEP//2) for x,y in sorted(tiles)),key=cost)
    assert cost((u,v))<500,(p.n,label,u,v)
    return u,v,math.degrees(math.atan2(x-u,y-v)),math.degrees(math.atan2(t.height-110,math.hypot(x-u,y-v)))
def stage(q,p,label,initial=False):
    x,y,yaw,degrees=approach(p,label)
    q.head(-6)
    q.move(p.i+8,x,y-48,-6,None,2.35 if initial else .48)
    q.until('player.GetParentCell',q.id(p.i))
    if initial:dismiss(q,'inside'+str(p.n))
    q.until('GetActiveMenuMode',0)
    print('Approach',p.n,label,where(q),round(yaw,2),round(degrees,2),flush=True)
    face(q,yaw,degrees)
def enter(q,p,night=False):
    q.go('set GameHour to '+('22.21' if night else '12.13'))
    # Let the actual interior identify itself even when the previous town
    # was still polling before MoveTo. This also exercises inside saves.
    stage(q,p,'Host',True)
    q.equal('player.IsInInterior',1)
    q.equal('GetGlobalValue FCWRegion',p.n)
    q.equal('GetGlobalValue FCWNight',int(night))
    q.equal('player.GetInCell '+p.k+'Room',1)
    q.equal(p.k+'Host.HasLoaded3D',1)
    q.equal(p.k+'Guest.GetDisabled',1)
def hit(q,p,key,real=False,again=False,quiet=False):
    name='Machine'+str(key)
    idx=button(p.r,key)
    if not again:stage(q,p,name)
    q.equal(p.k+name+'.HasLoaded3D',1)
    if real:
        if again:
            q.equal('GetCrosshairRef',q.id(idx))
            q.xr('btn a press 168')
            time.sleep(.59)
        else:
            hand=aim(q,q.id(idx),True)
            if not quiet or not hand:q.snap(f'hand-{p.n}-{key}')
            q.assert_(hand,('No controller focus',p.n,key))
    else:activate(q,idx)
    q.until('GetGlobalValue '+p.k+'HousePush',0,2)
    print('Used',p.n,key,'XR' if real else 'Activate',
          [q.global_(f'R{p.n}House'+j) for j in ('Step','State','Stage','Clue')],flush=True)
def talk(q,p,choice,after,real=False):
    target=resident(p.r)
    ref=q.id(target)
    if after>1:stage(q,p,'Host')
    film=real and getattr(q,'record_house',False) and after==1
    if film:performance(q,p,ref)
    elif real:q.assert_(aim(q,ref,True),('Talk',p.n))
    else:activate(q,target)
    q.until('GetActiveMenuMode',1009,6)
    q.equal('GetMenuTargetRef 1009',ref)
    if real:
        q.head(-3,q.aim_yaw)
        time.sleep(1.05)
        q.snap(f'host-{p.n}-{after}')
    # Let the greeting finish. This prevents confusing a skip with choosing a reply.
    if not film:time.sleep(4.9)
    if choice:
        from pete_scene import advance
        advance(q.xr,choice)
    if real:
        side=q.core().get('dialogueSideDegrees',0)
        q.head(-10,q.aim_yaw+(36 if side<0 else -32))
        time.sleep(.3)
        q.snap(f'answer-{p.n}-{after}')
    for attempt in range(2):
        if q.global_('R'+str(p.n)+'HouseState')==after:break
        q.xr('btn a press 175')
        time.sleep(.99)
        if q.global_('R'+str(p.n)+'HouseState')==after:break
    q.until('GetGlobalValue '+p.k+'HouseState',after,6)
    if real:
        q.head(-4,q.aim_yaw)
        time.sleep(.64)
        q.snap(f'line-{p.n}-{after}')
        time.sleep(5.3)
    if q.get('GetActiveMenuMode')==1009:
        q.go('CloseAllMenus')
        time.sleep(.74)
    q.until('GetActiveMenuMode',0)
    print('Dialogue result',p.n,choice,after,flush=True)
def try_job(q,p,real,aid):
    n=p.n
    u=p.k+'House'
    def val(k):return q.global_(f'R{n}House'+k)
    def expect(k,v):q.until('GetGlobalValue '+u+k,v,4)
    def check(i,step=None,again=False):
        hit(q,p,i,real,again,not aid)
        if step is not None:expect('Step',step)
    q.equal('GetStage '+u+'Job',0)
    if real:talk(q,p,0,1,True)
    else:q.set(f'R{n}HouseState',1)
    expect('Stage',10)
    q.equal('GetStage '+u+'Job',10)
    q.equal('GetObjectiveDisplayed '+u+'Job 10',1)
    if n==1:
        check(2,0)
        expect('State',1)
        check(0,1)
        check(1,2)
        check(2)
    elif n in (2,5):
        check(0)
        clue=int(val('Clue'))
        q.assert_(clue in (2,3),clue)
        if n==2:q.assert_(clue==2+q.global_('Night'),clue)
        check(4-clue)
        expect('State',1)
        check(clue-1)
    elif n==3:
        check(2)
        check(0,1)
        expect('State',1)
        time.sleep(4.45)
        expect('Step',0)
        check(0,1,True)
        check(0,2,True)
        check(1)
    elif n==4:
        q.go('player.AddItem WaterPurified 1 1')
        before=q.get('player.GetItemCount WaterPurified')
        check(2)
        check(1,0)
        q.equal('player.GetItemCount WaterPurified',before)
        check(0,1)
        check(1)
        q.equal('player.GetItemCount WaterPurified',before-1)
    elif n==6:
        check(0,0)
        check(1,3)
        check(1,6,True)
        check(2,4)
        check(0,4)
    else:
        if n==7:
            q.go('player.ForceAV Medicine '+('60' if aid else '10'))
            q.go('player.AddItem Stimpak 1 1')
            before=q.get('player.GetItemCount Stimpak')
        check(0,1)
        check(1,2)
        check(2)
        if n==7:q.equal('player.GetItemCount Stimpak',before-int(not aid))
    expect('Stage',20)
    expect('State',2)
    q.equal('GetStage '+u+'Job',20)
    q.equal('GetObjectiveCompleted '+u+'Job 10',1)
    q.equal(p.k+'Signal.GetDisabled',0)
    rep=q.global_('Rep')
    if real:talk(q,p,int(not aid),3 if aid else 5,True)
    else:q.set(f'R{n}HouseState',3 if aid else 5)
    expect('Stage',100)
    expect('State',4 if aid else 6)
    q.equal('GetQuestCompleted '+u+'Job',1)
    q.equal('GetGlobalValue FCWRep',rep+(1 if aid else -1))
    q.equal(p.k+'Signal.GetDisabled',int(not aid))
    q.equal('player.GetDead',0)
    print('Side job',n,RESIDENTS[n-1].name,'aid' if aid else 'take','complete',q.global_('Rep'),flush=True)
def check_rooms(q,ns,real=False,aid=True):
    q.go('SetGS iXPBase 30000')
    q.call('Begin','0 1')
    q.equal('GetGlobalValue FCWActive',1)
    for n in ns:
        p=Plan(REGIONS[n-1],ROOMS[n-1])
        enter(q,p,not aid)
        try:try_job(q,p,real,aid)
        except Exception:
            print('Episode',p.k,'menu',q.get('GetActiveMenuMode'),'zone',q.call('Zone'),
                  *[q.global_(f'R{n}House'+s) for s in ('State','Step','Stage','Push','Clue')],flush=True)
            q.snap('house-fail')
            raise

def visit(q,ns):
    """Collect door verdict independently of the long story take."""
    from waste_rooms import tour
    errors=[]
    try:tour(q,ns)
    except AssertionError as e:
        print('Recheck doors',str(e),flush=True)
        errors.append(str(e))
    q.go('SetGS iXPBase 30000')
    p=Plan(REGIONS[1],ROOMS[1])
    enter(q,p)
    q.record_house=True
    try:try_job(q,p,True,True)
    finally:q.record_house=False
    if errors:raise AssertionError(errors)

def performance(q,p,ref):
    from waste_film import shot,pan
    q.assert_(aim(q,ref,True,prepare=True),('Conversation focus',p.n))
    theta=q.aim_yaw
    def reach():
        q.equal('GetCrosshairRef',ref)
        q.xr('btn a press 166')
        time.sleep(.38)
        q.xr('hand r to grip .29 .59 -.15 2 16 0 740')
        pan(q,theta+1,-.5,861,.002,1.15,-.015,-.5)
        time.sleep(1.14)
        q.equal('GetMenuTargetRef 1009',ref)
        pan(q,theta-2,1.65,1880,-.021,1.17,-.034,.6)
        time.sleep(2.18)
        swing=q.core().get('dialogueSideDegrees',0)
        pan(q,theta+(30 if swing<0 else -30),-12,914,.02,1.152,-.032,.38)
        time.sleep(1.57)
        q.xr('btn a press 166')
        time.sleep(.39)
        pan(q,theta+1,1,872,-.025,1.166,-.03,-1)
        time.sleep(1.45)
        pan(q,theta-1.4,-1.5,2320,.011,1.14,-.056,.8)
        time.sleep(2.75)
        pan(q,theta-.4,2.9,2146,-.035,1.191,-.066,-.42)
    shot(q,'fc-stay-'+str(p.n),14,reach,sound=True)
