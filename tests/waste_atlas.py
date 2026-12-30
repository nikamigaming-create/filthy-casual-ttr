"""Native road plan, map and marker checks in a private, fresh game."""
import time
from waste_playtest import REGIONS
from waste_cases import dispatch
from wastes.crosscountry.switches import CHOICES

def match_view(q,r,plan,label):
    """Compare both sides. Never move the spectator to follow a rerolled mesh."""
    import json
    from waste_film import shot,BIN
    from waste_driver import external
    views=[]
    for idx,way in enumerate(('north','south')):
        y=61824*(1-2*idx)
        q.head(-7)
        q.move(r.world+0x550+idx*2+((plan>>idx)&1),0,8800*(1-2*idx),59,None,2.4)
        q.go(f'player.SetPosEx 0 {y} 32')
        q.go('set GameHour to 15.6')
        q.go('fw '+r.key+'Sky')
        time.sleep(1.9)
        point=[q.get('player.GetPos '+k) for k in 'XYZ']
        heading=180*(1-idx)
        turn=(q.get('player.GetAngle Z')-heading+180)%360-180
        sky=q.get('GetCurrentWeather')
        print('Road overlook',way,label,point,turn,sky,flush=True)
        q.assert_(abs(point[0])<18 and abs(point[1]-y)<18,point)
        name='ridge-'+way+'-'+label
        with external(q,f'0 46 0 {turn} -29 0'):
            q.snap(name)
            shot(q,name,2,lambda:None)
        views.append(dict(clip=name,eye='right',type='spectator',weather=sky,plan=plan,
                          player=point,heading=heading,turn=turn,height=46,pitch=-29))
        if not idx:
            q.head(-6,turn)
            time.sleep(.4)
            q.snap('grade-'+label)
    (BIN/f'views-{label}.json').write_text(json.dumps(views,indent=2))

def service_yard(q,r):
    from waste_cases import activate
    from waste_driver import external
    key=r.key+'StopRun0'
    q.move(r.world+0x6a0,r.side*106,0,19,None,2.5)
    q.head()
    time.sleep(.3)
    q.head(-31,round((q.get('player.GetAngle Z')+90*r.side+180)%360-180,2))
    q.snap('yard')
    q.equal('GetGlobalValue '+key,0)
    q.assert_(activate(q,r.world+0x6a0)==10,'Native salvage activation')
    q.until('GetGlobalValue '+key,1)
    q.assert_(activate(q,r.world+0x6a0)==10,'Second activation')
    q.equal('GetGlobalValue '+key,1)
    watch=[q.get(r.key+k+'.GetDisabled') for k in ['Staff0','Robber0','Robber1']]
    print('Day watch',q.global_('R1Shift'),watch,flush=True)
    shift=q.global_('R1Shift')
    q.assert_(watch==[shift<=1,shift!=0,True],watch)
    with external(q,'0 18 16 0 -29 0'):
        q.snap('yard-air')
    q.go('set GameHour to 19.02')
    q.until('GetGlobalValue FCWNight',1)
    time.sleep(.8)
    q.equal('GetGlobalValue FCWR1Day',0)
    q.assert_(watch==[q.get(r.key+k+'.GetDisabled') for k in ['Staff0','Robber0','Robber1']],
              'Yard watch changed in sight')

def verify(q,r):
    plan=int(q.global_(f'R{r.number}Layout'))-1
    flags=[]
    markers=[]
    for i,name in enumerate(CHOICES):
        flags.append(1-int(q.get(r.key+name+'.GetDisabled')))
        for v in (0,1):
            ref=r.key+(name if i<2 else name.replace('Wash','Closed'))+str(v)
            markers.append(1-int(q.get(ref+'.GetDisabled')))
    print('Road plan',r.number,plan,flags,markers,'threat',q.global_(f'R{r.number}Threat'),flush=True)
    q.assert_(plan in range(16),plan)
    q.assert_(sum(b<<i for i,b in enumerate(flags))==plan,('Persistence mismatch',plan,flags))
    for i,bit in enumerate(flags):
        expected=[1-bit,bit] if i<2 else [bit,1-bit]
        q.assert_(markers[2*i:2*i+2]==expected,('Map marker',i,markers,expected))
    return plan

def world_map(q,label,keep=False):
    q.head(-9,0)
    time.sleep(.54)
    def open_data():
        for action in range(6):
            current=q.get('GetActiveMenuMode')
            print('Starting Pip-Boy',label,current,flush=True)
            if current==1023:return True
            if current==1001:
                from waste_rooms import dismiss
                dismiss(q,label+'-map')
                time.sleep(.55)
            elif current==0:
                q.go('TogglePipBoy 1002')
                time.sleep(1.74)
            elif current in (1002,1035):
                q.xr('trigger r .99')
                time.sleep(.3)
                q.xr('grip r 1')
                time.sleep(.24)
                q.xr('grip r 0')
                time.sleep(.37)
                q.xr('trigger r 0')
                time.sleep(.6)
            else:
                time.sleep(.5)
        return q.get('GetActiveMenuMode')==1023
    q.assert_(open_data(),('Could not open Data',label,q.get('GetActiveMenuMode')))
    time.sleep(.34)
    def ui(path):
        return q.get('GetUIFloat "MapMenu/GLOW_BRANCH/MM_MainRect/'+path+'"')
    def show():
        print('Map',label,q.get('GetActiveMenuMode'),q.core().get('menu'),ui('visible'),ui('MM_Tabline/_CurrentTab'),
              ui('MM_WorldMap_ClipWindow/visible'),[ui('MM_WorldMap_ClipWindow/MM_WorldMap_ParentImage/'+k) for k in ('width','height','x','y')],flush=True)
    show()
    if ui('MM_WorldMap_ClipWindow/visible')==1:q.snap(label)
    else:
        for active,rest in [('grip r 1','grip r 0')]*6:
            if q.get('GetActiveMenuMode')!=1023:
                q.assert_(open_data(),'Lost Data page')
                if ui('MM_WorldMap_ClipWindow/visible')==1:break
            q.xr(active)
            time.sleep(.27)
            q.xr(rest)
            time.sleep(.75)
            print(active,'local',ui('MM_LocalMap_ClipWindow/visible'),'world',ui('MM_WorldMap_ClipWindow/visible'),flush=True)
            if ui('MM_WorldMap_ClipWindow/visible')==1:break
        show()
        q.snap(label+'-next')
    q.map_found=ui('MM_WorldMap_ClipWindow/visible')==1
    if q.map_found:
        from wastes.crosscountry.cartography import paper
        r=REGIONS[int(q.global_('Region'))-1]
        chart=paper(r)
        pos=[q.get('player.GetPos '+k) for k in 'XY']
        live=[ui('MM_WorldMap_ClipWindow/MM_WorldMapCursor/_'+k) for k in 'xy']
        target=chart.cursor(*pos)
        print('Live XY',pos,live,'expected',target,flush=True)
        q.assert_(all(abs(x-y)<.002 for x,y in zip(live,target)),(live,target))
    if not q.map_found:raise AssertionError(('Missing world map',label,q.get('GetActiveMenuMode')))
    if getattr(q,'roll_maps',False):
        from waste_film import shot,pan
        q.head(-11,2)
        time.sleep(.55)
        shot(q,'fc-'+label,4,lambda:pan(q,-2,-8,3470,.034,1.155,-.098,-.3))
    if keep:return
    if q.get('GetActiveMenuMode')==1023:
        from field_parity import tap_pipboy
        tap_pipboy(q.xr)
        if q.get('GetActiveMenuMode')==1023:
            q.go('TogglePipBoy 1023')
            time.sleep(1.6)
    q.until('GetActiveMenuMode',0)

def scout(q):
    r=REGIONS[0]
    failures=q.script_check()
    print('Checking',failures,flush=True)
    q.assert_(not failures,failures)
    dispatch(q)
    q.equal('GetGlobalValue FCWTrip',1)
    plan=verify(q,r)
    world_map(q,'map-west')
    service_yard(q,r)
    q.move(r.world+8,0,-350,37,0,2.9)
    q.until('GetGlobalValue FCWR1Day',1)
    print('Shift changed away from Dunn Pump, same hour',q.get('GetGlobalValue GameHour'),flush=True)
    if q.map_found:world_map(q,'map-center')
    q.go('set GameHour to 21.02')
    time.sleep(1)
    q.equal('GetGlobalValue FCWNight',1)
    q.assert_(verify(q,r)==plan,'Night changed topology')
    watch=[q.get(r.key+k+'.GetDisabled') for k in ['Staff0','Robber0','Robber1']]
    print('Night watch',watch,flush=True)
    shift=q.global_('R1Shift')
    q.assert_(watch==[True,shift>6,shift>=4],watch)
    q.go('set GameHour to 13.02')
    time.sleep(1)
    match_view(q,r,plan,'one')
    q.move(r.world+0x550+(plan&1),0,-12,68,0,3)
    q.snap('high-one')
    q.move(r.world+0x540+(1-(plan>>2&1)),0,-728,123,0,3)
    if q.get('GetActiveMenuMode')==1001:
        print('Vanilla map tutorial',flush=True)
        q.xr('btn a press 175')
        q.until('GetActiveMenuMode',0)
    q.snap('wash-one')
    from waste_span import post
    post(q,4)
    q.equal('GetGlobalValue FCWWon',0)
    post(q,1)
    q.equal('GetGlobalValue FCWTrip',2)
    nextplan=verify(q,r)
    q.assert_(nextplan%4!=plan%4,('Repeated highway',plan,nextplan))
    q.assert_(nextplan//4!=plan//4,('Repeated closure',plan,nextplan))
    match_view(q,r,nextplan,'two')
    q.move(r.world+0x550+(nextplan&1),0,-12,68,0,3)
    q.snap('high-two')
    if q.map_found:world_map(q,'map-bend')
    q.move(r.world+0x540+(1-(nextplan>>2&1)),0,-728,123,0,3)
    q.snap('wash-two')
    q.equal('player.GetDead',0)
    q.assert_(q.map_found,'World map did not open')

def album(q):
    """One native Data map per biome with a location assertion and stereo evidence."""
    from waste_rooms import dismiss
    q.go('SetGS iXPBase 30000')
    q.call('Begin','0 1')
    for r in REGIONS:
        q.head()
        q.move(r.world+8,17,-664,14,None,3.4)
        q.until('player.GetParentWorldspace',q.id(r.world),12)
        dismiss(q,str(r.number)+'pass')
        q.until('GetGlobalValue FCWRegion',r.number)
        verify(q,r)
        q.roll_maps=r.number in (1,3,6,7,8)
        world_map(q,'map-r'+str(r.number))
        q.equal('player.GetDead',0)
