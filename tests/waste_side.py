"""Side streets. Set the starting point only. Require real XR focus and
activation for both halves of a door. A diagnostic move is never a pass.
"""
from __future__ import annotations
import json, math, time
from waste_cases import aim
from waste_playtest import REGIONS,WORK
from waste_rooms import where,dismiss,neutral,face
from wastes.crosscountry.effects import FINDS,LINKS,links
from wastes.crosscountry.waysides import key,address
from wastes.crosscountry.places import walkable,STEP
from wastes.crosscountry.backrooms import SidePlan

def ordered(r):
    # Exercise every key before its target. Either spare works at the farm.
    pending=set(range(3))
    while pending:
        ready={k for k in pending if not any(dest==k and src in pending for src,dest,_ in LINKS[r.number-1])}
        if not ready:raise ValueError(('Key cycle',r.name))
        yield from sorted(ready)
        pending-=ready

def targets(p):
    t=p.points['Effects']
    x,y=t.xy
    choices=[]
    w,h=t.size
    block=[box for _,box in p.solids if box!=(x-w,x+w,y-h,y+h)]
    for a,b in walkable(p):
        u,v=a+STEP/2,b+STEP/2
        d=math.hypot(x-u,y-v)
        if not 72<=d<=138:continue
        # Discard points with an intervening solid on the controller ray.
        for j in range(1,13):
            dx,dy=u+(x-u)*j/13,v+(y-v)*j/13
            if any(l<dx<h and z<dy<q for l,h,z,q in block):break
        else:
            turn=math.degrees(math.atan2(x-u,y-v))
            err=abs((t.position[3]-turn+180)%360-180)
            choices.append((abs(d-94)+.3*err+.005*math.hypot(u,v),u,v,turn))
    return sorted(choices)

def attempt(q,ref,tag):
    neutral(q)
    acquired=aim(q,q.id(ref),True)
    if not acquired:q.snap(tag+'-miss')
    q.assert_(acquired,('No controller focus',tag,q.id(ref),where(q)))

def porch(entry,advance=0):
    # Measured clear spans between rendered lattice and end posts, from
    # each threshold: 130..220 at Three and 120..210 at Eight.
    x,y,z,yaw=entry['outside']
    a,b=entry['door'][:2]
    gap=(175,165)[entry['index']]
    turn=math.radians(yaw)
    face=math.atan2(x-a,y-b)
    return (x+gap*math.sin(turn)+advance*math.sin(face),
            y+gap*math.cos(turn)+advance*math.cos(face))

def visit(q,r,entry,photos,walk=False,stage=True):
    ix=entry['index']
    i=address(r,ix)
    stem=key(r,ix)
    tag=f'way{r.number}{ix}'
    a,b,c,d=entry['door']
    x,y,z,yaw=entry['outside']
    q.head()
    if stage:q.move(i+1,x-a,y-b,z-c,None,3.2)
    else:
        from waste_hike import sidewalk
        sidewalk(q,porch(entry,155),tag+'-approach',13)
        sidewalk(q,porch(entry),tag+'-rail-in',15)
        sidewalk(q,(x,y),tag+'-porch-in',16)
    q.until('player.GetParentWorldspace',q.id(r.world),18)
    dismiss(q,tag)
    q.until('GetGlobalValue FCWRegion',r.number)
    q.until('GetActiveMenuMode',0)
    q.equal(stem+'In.HasLoaded3D',1)
    q.equal(stem+'In.GetDisabled',0)
    print('Shop front',tag,entry['title'],where(q),'distance',q.get('player.GetDistance '+q.id(i+1)),flush=True)
    face(q,math.degrees(math.atan2(a-x,b-y)),-16)
    if photos:q.snap(tag+'-street')
    attempt(q,i+1,tag+'-entry')
    q.until('player.GetParentCell',q.id(i),17)
    time.sleep(1.1)
    q.until('GetActiveMenuMode',0)
    q.equal('player.IsInInterior',1)
    q.equal(stem+'Out.HasLoaded3D',1)
    q.equal(stem+'Effects.HasLoaded3D',1)
    q.equal(stem+'Effects.GetItemCount '+stem+'Note',1)
    q.equal(stem+'Effects.GetLocked',int(ix in links(r)))
    for src,dest,_ in LINKS[r.number-1]:
        if src==ix:q.equal(stem+'Effects.GetItemCount '+key(r,dest)+'Key',1)
    for base,count in FINDS[r.number-1][ix].contents:
        q.equal(stem+f'Effects.GetItemCount {base:08X}',count)
    pos=where(q)
    q.assert_(math.dist(pos,[0,41,0])<72,('Interior spawn',tag,pos))
    face(q,0,-6)
    print('Shop inside',tag,entry['title'],pos,flush=True)
    if photos:q.snap(tag+'-room')
    if walk:
        from waste_hike import stride
        p=SidePlan(r,ix)
        spots=targets(p)
        point=spots[0][1:3]
        stride(q,p,point,tag+'-in')
        take(q,r,ix,onsite=True)
        stride(q,p,(0,13),tag+'-out')
        q.equal('player.GetParentCell',q.id(i))
    face(q,180,-4)
    attempt(q,i+2,tag+'-exit')
    q.until('player.GetParentWorldspace',q.id(r.world),18)
    time.sleep(1.5)
    pos=where(q)
    q.equal('player.IsInInterior',0)
    q.equal('player.GetDead',0)
    q.assert_(math.dist(pos,[x,y,z])<84,('Landing',tag,pos,x,y,z))
    print('Shop return',tag,pos,'error',round(math.dist(pos,[x,y,z]),2),flush=True)
    # Head straight off the porch in the direction of the exit marker.
    if entry['title'].startswith('Kingman Room'):
        from waste_hike import sidewalk
        after=sidewalk(q,porch(entry),tag+'-porch-out',13)
    else:
        face(q,yaw,-6)
        try:
            q.xr('stick l 0 .62')
            time.sleep(.67)
        finally:q.xr('stick l 0 0')
        time.sleep(.4)
        after=where(q)
    distance=math.dist(after[:2],pos[:2])
    print('Shop steps',tag,'to',after,'distance',round(distance,1),flush=True)
    q.assert_(distance>86 and abs(after[2]-pos[2])<90,('Porch obstructed',tag,pos,after))
    if entry['title'].startswith('Kingman Room'):
        # Leave the walkway by the gap on this side of the door. A lateral
        # walk within the railing alone would not prove access to the yard.
        out=math.degrees(math.atan2(x-a,y-b))
        yard=sidewalk(q,porch(entry,168),tag+'-rail-out',14)
        d=(yard[0]-after[0])*math.sin(math.radians(out))+(yard[1]-after[1])*math.cos(math.radians(out))
        print('Shop yard',tag,after,yard,'progress',round(d,1),flush=True)
        q.assert_(d>142 and abs(yard[2]-pos[2])<90,('Yard obstructed',tag,after,yard))

def courtyard(q):
    from waste_hike import sidewalk
    r=REGIONS[1]
    rooms=json.loads((WORK/'roads.json').read_text())['roads'][1]['shops']
    q.go('player.SetGhost 0')
    q.go('player.SetWeaponOut 0')
    q.go('set GameHour to 15.25')
    q.call('Begin','0 1')
    # Just one placement on the road. No door or inventory commands.
    q.move(r.world+8,r.side*242,-1944+595,1,None,3.2)
    q.until('player.GetParentWorldspace',q.id(r.world),18)
    dismiss(q,'courtyard')
    q.until('GetGlobalValue FCWRegion',2)
    q.equal('player.GetItemCount '+key(r,0)+'Key',0)
    face(q,90)
    q.snap('kingman-entry')
    # Turn between the bags at the shaded bench and the foot of the
    # stairs. Neither is passable, even though both look low enough.
    sidewalk(q,(-10476,-5933),'kingman-yard')
    sidewalk(q,(-10167,-5920),'kingman-bags')
    sidewalk(q,(-10142,-5798),'kingman-stairs')
    sidewalk(q,(-10024,-5817),'kingman-eight')
    visit(q,r,rooms[1],True,walk=True,stage=False)
    q.equal('player.GetItemCount '+key(r,0)+'Key',1)
    sidewalk(q,(-10027,-5792),'kingman-walk')
    sidewalk(q,(-10056,-4750),'kingman-middle')
    face(q,44)
    q.snap('kingman-turn')
    sidewalk(q,(-9960,-3984),'kingman-next')
    sidewalk(q,(-9654,-3965),'kingman-three')
    visit(q,r,rooms[0],True,walk=True,stage=False)
    sidewalk(q,(-9665,-3966),'kingman-pillar')
    sidewalk(q,(-10030,-3920),'kingman-leave')
    sidewalk(q,(r.lane,-3920),'kingman-road')
    q.equal('player.GetParentWorldspace',q.id(r.world))
    q.equal('player.GetDead',0)

def run(q,case):
    q.go('tdetect')
    q.go('SetGS iXPBase 30000')
    q.go('set GameHour to 14.3')
    q.call('Begin','0 1')
    survey=json.loads((WORK/'roads.json').read_text())['roads']
    failures=[]
    mode=case.rstrip('12345678')
    for n in map(int,case[len(mode):] or '12345678'):
        r=REGIONS[n-1]
        for ix in ordered(r):
            entry=survey[n-1]['shops'][ix]
            try:
                if mode=='ways':visit(q,r,entry,True)
                elif mode=='effects':take(q,r,ix)
                elif mode=='ramble':visit(q,r,entry,False,walk=True)
                else:raise ValueError(mode)
            except (AssertionError,RuntimeError) as exc:
                print('Shop failure',n,ix,repr(exc),flush=True)
                failures.append((n,ix,str(exc)))
                q.xr('input clear')
                if q.get('GetActiveMenuMode')!=0:raise
    q.assert_(not failures,failures)


def take(q,r,ix,onsite=False):
    # This is the focused interaction test. The separate entrance test stays
    # outside until the real door has loaded the room.
    tag=f'bag{r.number}{ix}'
    p=SidePlan(r,ix)
    stem=p.k
    case=stem+'Effects'
    x,y,z,_=p.points['Effects'].position
    ref=p.i+6
    q.head()
    spots=targets(p)
    q.assert_(bool(spots),('No standing room',tag))
    success=False
    tried=[]
    for _,u,v,yaw in spots:
        if any(math.hypot(u-a,v-b)<56 for a,b in tried):continue
        if len(tried)>=3:break
        if onsite:
            if tried:break
            neutral(q)
        else:
            q.move(ref,u-x,v-y,8-z,yaw,2.6 if not tried else 1.0)
        dismiss(q,tag)
        q.until('player.GetParentCell',q.id(p.i),14)
        q.equal(case+'.HasLoaded3D',1)
        q.until('GetActiveMenuMode',0)
        tried.append((u,v))
        print('Shop target',tag,(u,v),where(q),q.get('player.GetDistance '+case),flush=True)
        if aim(q,q.id(ref),True,prepare=True,align=True) and q.get('GetCrosshairRef')==q.id(ref):
            success=True
            break
    if not success or (not onsite and r.number in (1,4,8)):q.snap(tag)
    q.assert_(success,('Unreachable',tag,tried))
    items=[stem+'Note']
    items.extend(key(r,dest)+'Key' for src,dest,_ in LINKS[r.number-1] if src==ix)
    items.extend(f'{item:08X}' for item,_ in p.story.contents)
    def stock():return [q.get(case+'.GetItemCount '+item) for item in items]
    initial=stock()
    q.assert_(initial[0]==1 and all(initial),('Missing goods',tag,items,initial))
    locked=q.get(case+'.GetLocked')
    q.assert_(locked==int(ix in links(r)),('Wrong lock',tag,locked))
    if locked:q.assert_(q.get('player.GetItemCount '+stem+'Key')>0,('Key missing',tag))
    def inventory():return [q.get('player.GetItemCount '+item) for item in items[1:]]
    before=inventory()
    print('Shop loot',tag,p.story.label,'locked',locked,'contents',initial,flush=True)
    left=initial
    # The VR panel shows the button associated with the hand that owns
    # the panel. Check the left-hand action if two right presses do nothing.
    button='a'
    for j in range(sum(min(5,int(count)) for count in initial)+5):
        found=q.get('GetCrosshairRef')
        if found!=q.id(ref):
            print('Shop focus drift',tag,j,found,q.get('GetCrosshairRefEx'),where(q),flush=True)
            if not aim(q,q.id(ref),True,prepare=True):break
        q.xr('btn '+button+' press 160')
        time.sleep(.83)
        mode=q.get('GetActiveMenuMode')
        if mode:
            print('Shop choice',tag,mode,flush=True)
            q.snap(tag+'-menu')
            q.xr('btn a press 160' if mode==1001 else 'btn b press 160')
            time.sleep(.9)
        left=stock()
        print('Shop pickup',tag,j,left,button,flush=True)
        if not any(left):break
        if left==initial and j==1:
            print('Shop inert',tag,where(q),q.get('GetCrosshairRef'),q.get('GetCrosshairRefEx'),flush=True)
            q.snap(tag+'-inert')
            button='x'
        if left==initial and j>=2:break
        if button=='x' and left!=initial:print('Shop left hand',tag,left,flush=True)
    q.assert_(not any(left),('Items left',tag,left))
    q.equal(case+'.GetLocked',0)
    after=inventory()
    q.assert_([v-u for u,v in zip(before,after)]==initial[1:],('Transfer',tag,before,after))
    q.equal('player.GetDead',0)
    q.head()
