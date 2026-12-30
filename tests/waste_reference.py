"""Same-profile observation at native map markers and authored road stops.

Positioning is explicit, then only the simulated headset and stick are used
for the short walk. These samples compare streets, scenery, directional cues
and controller travel. They cannot certify a whole campaign or a quest path.
"""
import math
import json
import re
import time
from waste_playtest import REGIONS

# marker, world, travel heading, look at each end, local staging offset
NATIVE={
    1:('goodsprings',0x000cdf51,0x000da726,0,(-30,38),(0,0,12)),
    2:('springvale',0x0601d4e3,0x0607ea1f,15,(28,-35),(0,0,12)),
    3:('highroad',0x04009504,0x04002f73,65,(22,-32),(0,0,12)),
    4:('lookout',0x0a00de1b,0x0a000802,15,(-29,35),(0,0,12)),
    5:('zion',0x020094d3,0x0200683b,105,(26,-33),(0,0,12)),
    6:('novac',0x0009289b,0x000da726,0,(-30,35),(0,0,12)),
    7:('motorcourt',0x0a00c5d4,0x0a000802,0,(28,-28),(0,0,12)),
    8:('divide',0x040083a0,0x04002f73,90,(26,-32),(0,0,12)),
}

def submission_sweep(q,enabled,sites=(),repeats=3):
    """Compare the same simulated turns with both optional load orders.

    Run from the Races probe in a fresh FC_Stocked fixture. A positive site
    is a native marker, a negative site a road town, and 0 the cemetery.
    No capture, file polling or console traffic during the timed section.
    """
    if q.session.resolve()!=q.root.resolve()/'work/private-playtest' or not 1<=repeats<=5:
        raise ValueError('Use the bounded private simulator')
    q.check('IsModLoaded "FCTheLongHaul.esp"',int(enabled))
    q.check('IsModLoaded "FCPlayableRaces.esp"',1)
    q.verify(0)
    if enabled:
        index=int(q.expr('GetModIndex "FCTheLongHaul.esp"'))
        if not 0<index<255:raise ValueError(index)
    q.neutral()
    q.xr('video off')
    q.go('SetGS iXPBase 30000','player.SetWeaponOut 0','player.SetGhost 1')
    log=q.session/'xrsim.log'
    output=q.session/'road-sweep.json'
    runs=[]
    for n in sites or (0,2):
        if n==0:
            label,marker,world,heading,offset='cemetery','GoodspringsCemeteryMapMarker',0xDA726,198,(0,45,10)
        elif n>0:
            label,marker,world,heading,_,offset=NATIVE[n]
            marker=f'{marker:08X}'
        else:
            if not enabled:raise ValueError('Road not installed')
            r=REGIONS[-n-1]
            side=1 if r.town_y>=0 else -1
            world=(index<<24)|(r.world&0xffffff)
            label,marker='town'+str(-n),f'{world+8:08X}'
            heading,offset=(0 if side>0 else 180),(242*r.side,-1180*side,4)
        q.neutral()
        q.go('set GameHour to 14.13','player.MoveTo '+marker+' '+' '.join(map(str,offset)))
        time.sleep(5)
        q.dismiss()
        q.check('player.GetParentWorldspace',f'{world:08X}')
        q.go('player.SetAngle Z '+str(heading))
        time.sleep(1.6)
        origin=[round(q.expr('player.GetPos '+axis),1) for axis in 'XYZ']
        yaw=(q.expr('player.GetAngle Z')-heading+180)%360-180
        q.pose(f'head pose 0 1.14 0 {yaw-48} -9 0',delay=2.1)
        k=0
        interruptions=0
        while k<repeats:
            if q.expr('GetActiveMenuMode')==1001:
                q.dismiss()
            q.check('GetActiveMenuMode',0)
            before=q.state()
            size=log.stat().st_size
            q.xr('framegaps start',f'head to 0 1.14 0 {yaw+48} -3 0 4900')
            try:
                time.sleep(5)
                q.xr(f'head to 0 1.14 0 {yaw-48} -9 0 4900')
                time.sleep(5)
            finally:
                q.xr('framegaps stop')
            after=q.state()
            # The stock low-level fixture can queue Point Lookout / radio
            # announcements well after crossing into the Capital Wasteland.
            # Discard the complete interrupted interval, never mix menus in.
            if q.expr('GetActiveMenuMode')==1001:
                interruptions+=1
                if interruptions>4:raise RuntimeError('Too many interrupted road samples')
                print('Discarded interval with discovery notice',label,flush=True)
                q.dismiss()
                q.pose(f'head pose 0 1.14 0 {yaw-48} -9 0',delay=2.1)
                continue
            q.check('GetActiveMenuMode',0)
            q.check('player.GetParentWorldspace',f'{world:08X}')
            with log.open('rb') as stream:
                stream.seek(size)
                line,=re.findall(rb'submission gaps ([^\r\n]+)',stream.read())
            stats={key:float(val) for key,val in (item.split('=') for item in line.decode().split())}
            diffs={key:after[key]-before[key] for key in
                   ('endFrames','layeredFrames','framesDiscarded','endsOutOfOrder')}
            if (not after['sessionRunning'] or after['refreshHz']!=before['refreshHz'] or
                    stats['count']<100 or stats['p95_ms']<=0 or diffs['framesDiscarded'] or
                    diffs['endsOutOfOrder'] or diffs['layeredFrames']!=diffs['endFrames'] or
                    abs(diffs['endFrames']-stats['count'])>15):
                raise RuntimeError(('Invalid frame window',diffs,stats))
            runs.append(dict(site=label,position=origin,hz=after['refreshHz'],**stats,**diffs))
            output.write_text(json.dumps(dict(pid=q.pid,enabled=enabled,runs=runs),indent=2))
            print('Road sweep',enabled,label,k+1,origin,line.decode(),diffs,flush=True)
            k+=1
    q.neutral()

def pose(q):
    return [round(q.get('player.GetPos '+k),1) for k in 'XYZ']

def notices(q,label):
    for i in range(3):
        if q.get('GetActiveMenuMode')!=1001:break
        if q.global_('Map') or q.global_('Action'):break
        print('Stock alert',label,i,flush=True)
        q.snap(label+'-alert'+str(i))
        q.xr('btn a press 185')
        time.sleep(1.2)
    q.until('GetActiveMenuMode',0)

def walk(q,case):
    local=case.startswith('streets')
    if local:q.call('Begin','0 1')
    numbers=[int(i) for i in case[7 if local else 5:]] or list(range(1,9))
    q.go('SetGS iXPBase 30000')
    q.go('player.SetWeaponOut 0')
    # Isolate walkability from enemies at a staged spawn. Combat scenarios
    # run in separate processes with normal detection and unprotected HP.
    q.go('tdetect')
    print('Street sample',case,'detection off','load',q.mod,'weight',
          q.get('player.GetAV InventoryWeight'),q.get('player.GetAV CarryWeight'),flush=True)
    for n in numbers:
        if local:
            r=REGIONS[n-1]
            label,marker,world='town'+str(n),q.id(r.world+8),q.id(r.world)
            side=1 if r.town_y>=0 else -1
            heading,looks,offset=(0 if side>0 else 180),(-30*r.side,35*r.side),(242*r.side,-1180*side,4)
        else:
            label,marker,world,heading,looks,offset=NATIVE[n]
            marker=f'{marker:08X}'
            world=f'{world:08X}'
        q.go('set GameHour to 14.13')
        q.head()
        q.go('player.MoveTo '+marker+' '+' '.join(map(str,offset)))
        time.sleep(3)
        q.until('player.GetParentWorldspace',world,16)
        notices(q,label)
        q.go('player.SetAngle Z '+str(heading))
        q.head(-4)
        time.sleep(.94)
        before=pose(q)
        base=q.get('player.GetAngle Z')
        yaw=(base-heading+180)%360-180
        label='street-'+label
        q.head(-4,yaw+looks[0])
        time.sleep(.64)
        q.snap(label+'-a')
        q.xr(f'head to 0 1.14 0 {yaw} -6 0 830')
        time.sleep(1.1)
        try:
            q.xr('stick l 0 .93')
            time.sleep(2.7)
            print('Walking',label,pose(q),'health',q.get('player.GetAV Health'),
                  'in combat',q.get('player.IsInCombat'),flush=True)
            q.snap(label+'-b')
        finally:q.xr('stick l 0 0')
        time.sleep(.55)
        after=pose(q)
        notices(q,label)
        q.head(-4,yaw+looks[1])
        time.sleep(.64)
        q.snap(label+'-c')
        distance=round(math.dist(before[:2],after[:2]))
        print('Street walk',label,'world',world,'start',before,'end',after,
              'horizontal',distance,'weather',q.get('GetCurrentWeather'),
              'blocked' if distance<220 else 'moved',flush=True)
        q.equal('player.GetDead',0)
        q.equal('player.GetParentWorldspace',world)
        q.assert_(abs(after[2]-before[2])<700,('Fell from sample route',label,before,after))

# Exterior door, linked interior door, room, world, exterior and interior
# staging offsets. The coordinates come from each native door's return XTEL.
# No door choice, ownership, locks, welcome dialogue or contents changed.
ROOMS={
    1:('store','00106373','00105BD6','001057F1','000DA726',(-64,-87,12),(-76,72,9)),
    2:('zion','0200942A','02009457','02009426','0200683B',(95,-43,-10),(-43,-85,-7)),
    3:('motel','0A00CDDB','0A00E8AE','0A00E796','0A000802',(-2,-77,-77),(0,78,-76)),
    4:('office','0A00CDE8','0A00E8E3','0A00E795','0A000802',(0,-76,-77),(0,77,-77)),
    5:('saloon','0010636F','0010618E','00106185','000DA726',(0,-118,4),(61,85,10)),
}

def native_position(q,ref,offset):
    q.head(-4)
    q.go('player.MoveTo '+ref+' '+' '.join(map(str,offset)))
    time.sleep(2.4)
    print('Native staging',ref,pose(q),'distance',q.get('player.GetDistance '+ref),flush=True)

def focus(q,ref,label,activate=True,photo=False):
    from waste_cases import aim
    q.head(-4)
    time.sleep(.37)
    found=aim(q,ref,True,prepare=True,align=True)
    if photo or not found:q.snap(label)
    q.assert_(found,('Could not focus',label,ref))
    if activate:
        if q.get('GetCrosshairRef')!=ref:
            q.assert_(aim(q,ref,True,prepare=True),('Target changed',label,ref))
        q.equal('GetCrosshairRef',ref)
        q.xr('btn a press 164')
        time.sleep(1)
        print('Native activate',ref,'menu',q.get('GetActiveMenuMode'),'cell',q.get('player.GetParentCell'),flush=True)
    return q.aim_yaw

def scavenge(q,label,ref,base,offset=None):
    if offset:native_position(q,ref,offset)
    count='player.GetItemCount '+base
    initial=q.get(count)
    focus(q,ref,label+'-pickup',photo=True)
    final=q.get(count)
    q.assert_(final>initial,('No transfer',ref,initial,final))
    print('Native item',label,ref,base,'owned',initial,'to',final,flush=True)

def sample_inside(q,n,label):
    if n==1:
        # The shopkeeper can move. Use his actual position in the save.
        npc='00104C79'
        q.until('player.GetParentCell',ROOMS[n][3])
        native_position(q,npc,(104,0,4))
        q.equal('player.GetParentCell',ROOMS[n][3])
        heading=focus(q,npc,label+'-seller')
        q.until('GetActiveMenuMode',1009)
        q.equal('GetMenuTargetRef 1009',npc)
        time.sleep(3.8)
        q.head(-6,heading-30)
        q.snap(label+'-dialogue')
        print('Native dialogue',label,npc,flush=True)
        q.xr('btn b press 171')
        time.sleep(1.1)
        if q.get('GetActiveMenuMode')==1009:
            print('Native leave conversation by diagnostic cleanup',flush=True)
            q.go('CloseAllMenus')
            time.sleep(.6)
        q.until('GetActiveMenuMode',0)
    if n==2:
        # Square up with the open face. Looking down the length of the
        # shelf puts a row of books directly across the controller ray.
        scavenge(q,label+'-near','0200EA58','0013B2B1',(-6,85,-20))
        scavenge(q,label+'-far','0200EA5B','0013B2B2')
    if n==3:scavenge(q,label,'0A00F0D1','00034067')
    if n==4:
        # The Room 1G key is loose on the TV table in the motel office.
        # The reverse XTEL door carries the lock. Use the real key, with
        # no change to either end of that pair and no lockpick skill edit.
        scavenge(q,label+'-key','0A00FCE0','0A00FCDE',(78,0,-48))

def compare(q,case):
    from waste_rooms import face
    q.go('tdetect')
    q.go('SetGS iXPBase 30000')
    q.go('player.SetWeaponOut 0')
    failures=[]
    for n in map(int,case[6:] or '1243'):
        name,outside,inside,cell,world,near,back=ROOMS[n]
        label='vs-'+name
        q.go('set GameHour to 14.3')
        try:
            native_position(q,outside,near)
            q.until('player.GetParentWorldspace',world,16)
            notices(q,label)
            origin=pose(q)
            if n in (3,4):
                def inspect(op):
                    return q.get(f'Call (CompileScript "FCWProbe.txt") (GetFormFromMod "PointLookout.esm" "{outside[2:]}") {op}')
                print('Native lock',label,'locked',inspect(2),'disabled',inspect(3),
                      'state',inspect(4),flush=True)
                if n==3:
                    q.assert_(q.get('player.GetItemCount 0A00FCDE')>0,
                              'Visit the office and collect the key before entering 1G')
            focus(q,outside,label+'-out',photo=True)
            if n in (3,4) and q.get('player.GetParentCell')!=cell:
                time.sleep(2)
                print('Native latch',label,'after A',inspect(4),q.get('GetCrosshairRef'),
                      q.get('GetActiveMenuMode'),flush=True)
                if q.get('player.GetParentCell')!=cell and not q.get('GetActiveMenuMode'):
                    q.snap(label+'-latch')
                    if q.get('GetCrosshairRef')==outside and not inspect(2):
                        q.xr('btn x press 180')
                        time.sleep(1.2)
                        print('Native latch',label,'after X',inspect(4),q.get('player.GetParentCell'),
                              q.get('GetActiveMenuMode'),flush=True)
            q.until('player.GetParentCell',cell,16)
            time.sleep(1.6)
            notices(q,label)
            q.equal('player.IsInInterior',1)
            start=pose(q)
            face(q,{1:270,2:180,3:11,4:0,5:0}[n],-5)
            q.snap(label+'-room')
            print('Native room',name,start,flush=True)
            sample_inside(q,n,label)
            if n in (1,2,4):native_position(q,inside,back)
            focus(q,inside,label+'-return')
            q.until('player.GetParentWorldspace',world,18)
            time.sleep(1.6)
            notices(q,label)
            q.equal('player.IsInInterior',0)
            q.equal('player.GetDead',0)
            pos=pose(q)
            print('Native return',name,pos,'offset',round(math.dist(pos,origin)),flush=True)
            q.assert_(math.dist(pos,origin)<190,('Different doorstep',pos,origin))
        except (AssertionError,RuntimeError) as exc:
            failures.append((name,str(exc)))
            print('Native visit failure',name,str(exc),flush=True)
            if q.get('GetActiveMenuMode'):raise
    q.assert_(not failures,failures)
