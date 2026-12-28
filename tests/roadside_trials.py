"""Native 8b road tests in the isolated 1.3.1 simulator.

No actor movement, health, fuel, seat or controller state is written to
manufacture results. The pad and bike inventory are disposable fixtures.
"""
import json
import math
import os
import runpy
import time

MODELS=('00ABE5','00B482','00D4D8','01E222','00D4E5','00D4DE')
BASE='UmDrivingVIIIb.esp'
GAS='(GetFormFromMod "UmDrivingVIIIb.esp" "000AE1")'
UNITS='(GetFormFromMod "UmDrivingVIIIb.esp" "000AE0")'
REF='"*_FCQAMotor"'
R='(player.AuxVarGetRef '+REF+').'
TRIAL=(0x106342,0x10750C)
QUEST='GetRefVariable "CurrentCarRef" (GetFormFromMod "UmDrivingVIIIb.esp" "000ADE")'


def need(ok,*msg):
    if not ok:raise RuntimeError(msg)


def wait(label,fn,limit=7):
    end=time.monotonic()+limit
    while True:
        try:
            v=fn()
            if v:return v
        except (ValueError,FileNotFoundError):pass
        if time.monotonic()>end:raise RuntimeError(label)
        time.sleep(.09)


def neutral(q):
    q.pose("input clear","head to 0 1.16 .004 0 -12 0 903",
           "hand l to grip -.239 .713 -.227 -3 21 -6 955",
           "hand r to grip .238 .72 -.222 4 20 6 956",delay=1.4)


def setup(q,mark,model,amount,heading=180,pad=None):
    scenes=runpy.run_path(str(q.root/"tests/picture_scenes.py"))
    q.neutral()
    q.go("player.SetWeaponOut 0")
    scenes["_outside"](q,16.35)
    scenes["_open_ground"](q)
    neutral(q)
    need(1<=model<=len(MODELS) and amount in (0,1000),"Use known fixtures")
    need(not q.expr('GetActiveMenuMode') and not q.expr("player.IsInInterior"),"Return to open ground")
    if pad is not None:
        # PlaceAtMe may choose another nearby surface when the ground is
        # occupied. Stage the *new, unmounted* prop on the measured pad
        # before any drive, input or seat test. Do not move a live ride.
        x,y=((-67812,2810),(-67912,2760),(-67720,2810),(-67812,2440))[pad]
        z,angle=q.expr((f"GetTerrainHeight {x} {y}",'player.GetAngle Z'))
        need(8320<z<8420 and not q.expr('player.GetSitting'),'Open ground required')
        a=math.radians(angle)
        px,py=x-220*math.sin(a),y-220*math.cos(a)
        q.go(f'player.SetPosEx {px:.3f} {py:.3f} {z+46:.3f}')
        time.sleep(1.68)
        mark(q,'open pad',pad=pad,xyz=[x,y,z],approach=angle)
    form=f'(GetFormFromMod "{BASE}" "{MODELS[model-1]}")'
    who=q.expr("player.PlaceAtMe "+form+" 1 220 0")
    need(type(who)==str and len(who)==8 and who.startswith("FF"),"Unexpected reference",who)
    q.go("PlayerRef.AuxVarSetRef "+REF+" "+who)
    time.sleep(2.15)
    need(q.expr(R+'GetBaseObject')==q.expr(form),"Wrong bike")
    if pad is not None:
        need(reference(q)==who and not q.expr('player.GetSitting') and
             not q.expr(R+'GetVariable "Driving"') and not q.expr(R+'GetVariable "Dismount"'),
             'Fixture already in use')
        q.go(f'{who}.SetPosEx {x} {y} {z+13:.3f}')
        time.sleep(2.37)
    # Match the wheel and bar test pad used by the car. The fuel fixture is
    # separate from the roadside test, which has to pay with a real can.
    start=int(q.expr(R+"GetItemCount "+UNITS))
    if start:q.go(who+".RemoveItem "+UNITS+f" {start} 1")
    if amount:q.go(who+".AddItem "+UNITS+" 1000 1")
    need(heading in (0,90,180,270),"Known runway heading")
    q.go(who+".SetAngle Z "+str(heading))
    time.sleep(1.1)
    stats=[q.expr(k) for k in (R+"GetItemCount "+UNITS,R+"GetPos X",R+"GetPos Y",R+"GetPos Z",R+"GetAngle Z","player.GetAV Health")]
    mark(q,"test motorcycle",model=(1,2,3,2,3,3)[model-1],base=MODELS[model-1],item=who,fuel=stats[0],location=stats[1:4],heading=stats[4],hp=stats[5],fixture=True)
    if pad is not None:
        # Native separation can shift an unmounted bike. Accept a half
        # metre around the mark only if it settles on the road itself.
        offset=math.dist(stats[1:3],[x,y])/69.99125
        floor=q.expr(f'GetTerrainHeight {stats[1]} {stats[2]}')
        mark(q,'settled fixture',driftMetres=offset,aboveGround=stats[3]-floor)
        need(offset<.5 and abs(stats[3]-floor)<16 and abs(stats[3]-z)<24,
             'Fixture missed its pad',stats[1:4])
    need(stats[0]==amount and not q.expr(R+'GetDead') and abs((stats[4]-heading+180)%360-180)<2,
         "Fuel, heading or bike unavailable")


def reference(q):
    code=q.expr("player.AuxVarGetRef "+REF)
    need(type(code)==str and len(code)==8 and code.startswith('FF') and q.expr(R+'GetBaseObject')[-6:] in MODELS,'No trial bike')
    return code


def current(q,code,name="motorcycle"):
    f=q.session/(name+'.json')
    if not f.is_file() or time.time()-f.stat().st_mtime>1.8:return {}
    r=q.state(f.name)or {}
    return r if r.get("ref",r.get("car"))==int(code,16) else {}


def read(q,mark,why,code,quiet=False):
    v=wait('No current bike sample',lambda:current(q,code))
    car=wait('No current bar pose',lambda:current(q,code,'vehicle-state'))
    motion=current(q,code,'road-motion')
    wheels=current(q,code,'bike-wheels')
    seat=current(q,code,'seat')
    data=dict(item=code,model=v['model'],activeActions=v.get('activeActions'),contact=v.get('contact'),
              linked=v.get("linked"),chest=v.get('chestPitch'),reach=v.get('wristReach'),gap=v.get('gap'),hip=v.get('hipError'),ankles=v.get('ankleError'),mode=v['mode'],gear=v['gear'],held=v['held'],live=v['live'],ready=v['ready'],
              twist=v['twist'],throttle=v['throttle'],brake=v['brake'],clutch=v['clutch'],speed=v['speed'],
              steer=car["steer"],engine=car["gas"],bar=v["angle"],axles=v["axles"],
              sockets=[car['up'],car['right']],wheel=wheels,seat=seat,at=motion)
    if not quiet:mark(q,why,**data)
    return data


def seat_in(q,mark,code,adjust=False,controller=False):
    neutral(q)
    need(not q.expr("player.IsSneaking") and not q.expr('GetActiveMenuMode'),'Stand before boarding')
    before=q.expr(R+'AuxVarGetFlt "_FCSeatXYZ1"')
    if controller:
        # Keep the actual motorcycle in the reach reticle. Abort on an
        # unexpected target instead of activating some other door or item.
        need(q.expr(R+'GetDistance player')<166,'Approach the motorcycle')
        px,py,heading=q.expr(('player.GetPos X','player.GetPos Y','player.GetAngle Z'))
        x,y=[q.expr(R+'GetPos '+axis)for axis in 'XY']
        yaw=(heading-math.degrees(math.atan2(x-px,y-py))+180)%360-180
        need(abs(yaw)<64,'Stand beside the bike and face the seat',yaw)
        for pitch,side in ((-24,0),(-17,-6),(-32,6),(-9,0),(-34,-9),(-20,11),(-42,0)):
            q.pose(f'head to 0 1.15 .03 {yaw+side:.2f} {pitch} .5 715',
                   f'hand r to grip .165 .827 -.327 {yaw+12:.2f} {3-pitch*.35:.1f} 1 709',delay=1.08)
            if q.expr("GetCrosshairRef")==code:break
        else:raise RuntimeError(('Could not aim at saddle',code,q.expr('GetCrosshairRef')))
        mark(q,'aim at saddle',item=code,yaw=yaw+side,pitch=pitch,pressMs=161)
        q.pose('btn a press 161',delay=1.01)
    else:
        q.go(code+'.Activate player 1')
    wait('Motorcycle not active',lambda:current(q,code,'seat'),20)
    time.sleep(1.31)
    seated=read(q,mark,'mounted',code)
    need(q.expr(QUEST)==code and seated['seat']['ref']==int(code,16),'Wrong occupant')
    s=seated['seat']
    if before:
        need(s["saved"]==before and not s['offer'],"Saved seat was not restored",before,s)
        mark(q,'restored',stored=before,seat=s)
    if adjust:
        need(s['offer'],'Seat already set')
        q.pose('btn x press 163',delay=1.14)
        need(current(q,code,'seat').get('editing'),'X did not open the seat')
        try:
            q.pose('stick l 0 .84','stick r 0 .86',delay=.23)
        finally:q.pose('stick l 0 0','stick r 0 0',delay=.77)
        new=read(q,mark,"seat adjustment",code)
        need(new['seat']['editing'] and new["seat"]["cm"][1]>0 and new['seat']['cm'][2]>0 and
             abs(new['speed'])<.05 and not new['engine'],'Seat moved engine',new)
        q.pose("btn a press 162",delay=1.67)
        saved=current(q,code,'seat')
        observed=q.expr(R+'AuxVarGetFlt "_FCSeatXYZ1"')
        need(not saved['editing'] and saved['saved']==observed and new['seat']['cm']==saved['cm'] and
             saved['saved']!=s['saved'],'A did not save',saved,observed)
        mark(q,"seat saved",stored=observed,seat=saved,first=s['cm'])
    return seated


def reach(q,code,turn=0,twist=0,ms=876):
    car=current(q,code,"vehicle-state")
    need(bool(car),"Bike is not mounted")
    lines=[]
    for h,m,key in (("l",-1,"up"),("r",1,"right")):
        x,y,z=car[key]
        need(all(math.isfinite(v) for v in (x,y,z)) and abs(x)<.79 and .54<y<1.7 and
             -1.31<z<.18,"Bar target unavailable",key,car)
        # A push on one grip leaves room to pull the other one back.
        lines.append(f"hand {h} to grip {x:.4f} {y-.20:.4f} {z+turn*m:.4f} 0 {twist if h=='r' else 0} 0 {ms}")
    q.pose(*lines,delay=ms*.001+.47)


def hold(q,mark,code):
    # Return both controls to neutral before a new approach. This must
    # include a real release if tracking dropped while the grip was held.
    v=read(q,mark,"before grasp",code)
    need(abs(v["speed"])<.12,"Cannot acquire bars while moving")
    q.pose("grip l 0","grip r 0","trigger l 0","trigger r 0",delay=.64)
    q.pose("head to 0 1.165 .028 0 -28 0 1137",delay=.75)
    reach(q,code,ms=1345)
    q.pose("grip l .936",delay=.434)
    q.pose("grip r .951",delay=1.04)
    v=read(q,mark,"grasp",code)
    need(v["linked"] and v["held"]==[1,1] and v["ready"] and abs(v["engine"])<.005,"Both hands on the grips",v["held"],v["sockets"])
    return v


def bars(q,mark,code):
    start=hold(q,mark,code)
    for tag,amount in (("sweep right",.066),("center",0),("sweep left",-.066),("straight",0)):
        reach(q,code,amount,ms=1167)
        v=read(q,mark,tag,code)
        need(v["held"]==[1,1] and abs(v["engine"])<.01 and abs(v['speed'])<.12,
             "Unexpected throttle or release",tag)
        need(v["wheel"].get("moved") and abs(v["bar"]-v["wheel"]["fork"])<.038,
             "No live fork",v["wheel"])
        if amount:need(abs(v["bar"])>.055 and v["bar"]*amount>0,"Steering input disagrees",amount,v["bar"])
        else:need(abs(v["bar"])<.042,"No return to center")
    end=v
    need(math.hypot(*(end["at"][k]-start["at"][k]for k in 'xy'))<3.6,"Stationary drift")


def shift(q,mark,code):
    v=read(q,mark,'transmission',code)
    if v["held"]!=[1,1]:v=hold(q,mark,code)
    old=v["mode"]
    q.pose("click l press 1170",delay=1.84)
    v=read(q,mark,"gearbox selected",code)
    need(v['mode']==(old+1)%3 and v['gear']==1 and v['held']==[1,1] and not v['engine'],
         'Expected one mode step',old,v["mode"])
    if v['mode']!=1:return
    q.pose("stick l 0 .82",delay=.41)
    q.pose("stick l 0 0",delay=.61)
    need(read(q,mark,'no clutch',code)['gear']==1,'Changed gear with clutch engaged')
    q.pose("trigger l .954",delay=.91)
    try:
        for i in (2,3,4,3,2,1,0,-1,0,1):
            want=1 if i>v["gear"] else -1
            q.pose(f"stick l 0 {want*.875}",delay=.409)
            q.pose("stick l 0 0",delay=.637)
            v=read(q,mark,"gear change",code)
            need(v["gear"]==i and v["clutch"]>.8 and not v["engine"] and abs(v["speed"])<.09,
                 "Shift error",i,v["gear"],v["clutch"])
    finally:q.pose("stick l 0 0","trigger l 0",delay=.87)


def brake(q,code,emergency=False):
    mode=current(q,code).get('mode')
    lever="l" if mode==2 else "r"
    if mode==2:q.xr("trigger r 0")
    q.pose("trigger "+lever+" .945",delay=.38)
    if not emergency:reach(q,code,ms=572)


def drive(q,mark,code,pitch=18,travel=True):
    need(abs(pitch)<=28,'Use a small twist')
    s=read(q,mark,'drive ready',code)
    if s["held"]!=[1,1]:s=hold(q,mark,code)
    need(abs(s["speed"])<.09 and s['ready'] and s['gear']==1,'At rest in first gear')
    before=q.expr(R+"GetItemCount "+UNITS)
    need(bool(before)==travel,'Check trial fuel first')
    q.pose("head to 0 1.154 .012 0 -12 0 1147",delay=1.53)
    start=read(q,mark,'before launch',code)
    try:
        if s['mode']==2:q.pose("trigger r .63",delay=1.19)
        else:reach(q,code,twist=pitch,ms=828)
        gas=read(q,mark,"roll on",code)
        time.sleep(1.62 if travel else 1.18)
        rolling=read(q,mark,"on road",code)
        brake(q,code)
        halt=read(q,mark,"left brake" if s["mode"]==2 else "right brake",code)
        need(halt["brake"]>.7 and not halt["engine"],"Brake did not override throttle")
        wait('No stop',lambda:abs(current(q,code).get('speed',99))<.06,9)
        time.sleep(1.12)
        parked=read(q,mark,"stopped",code)
    finally:
        brake(q,code,True)
        if current(q,code):reach(q,code,ms=618)
        q.pose('trigger l 0','trigger r 0',delay=1.7)
    end=read(q,mark,"brake released",code)
    after=q.expr(R+"GetItemCount "+UNITS)
    def dist(a,b):return math.hypot(*(a['at'][k]-b['at'][k]for k in 'xy'))
    delta=dist(start,parked)
    creep=dist(parked,end)
    mark(q,"ride result",model=s["model"],mode=s["mode"],distance=round(delta,3),creep=round(creep,3),
         fuel=[before,after],hp=q.expr("player.GetAV Health"))
    need(creep<3.5 and abs(end['speed'])<.06 and not end['engine'],'Rolled away after stop',creep)
    need(all(x["held"]==[1,1] for x in (gas,rolling,halt,parked,end)),'Lost grip')
    need(gas['throttle']>.13 or rolling['throttle']>.13 or max(gas['speed'],rolling['speed'])>.2,
         "No request",pitch,gas['twist'],rolling['twist'])
    if travel:
        need(delta>13 and max(gas["speed"],rolling["speed"])>.11 and before>after>=0,"Motion or fuel not proven")
        for key in ('front','rear'):
            need(abs(rolling["wheel"][key]-start["wheel"][key])>.03,'No axle motion',key)
    else:need(delta<3 and after==before==0,"Moved with an empty tank")


def rider_sample(sample):
    """Measure actual fitted hips and boots, also when starting already latched."""
    need(sample.get('linked') and sample.get('live') and sample.get('ready') and
         sample.get('held')==[1,1],'Lost seated tracking or either grip')
    errors=[sample.get('hip'),*(sample.get('ankles') or ())]
    need(len(errors)==3 and all(isinstance(v,(float,int)) and math.isfinite(v) and v>=0 for v in errors),
         'Incomplete rider measurements',errors)
    return [value*1000/69.99125 for value in errors]


def corners(q,mark,code,upright=False):
    """Seated ride with real bar targets, measured bike movement and hand data."""
    start=read(q,mark,'road test',code)
    need(abs(start['speed'])<.08 and start['gear']==1,'Start at rest facing open terrain')
    if start["held"]!=[1,1]:start=hold(q,mark,code)
    fit=[rider_sample(start)]
    before=q.expr(R+'GetItemCount '+UNITS)
    hp=q.expr('player.GetAV Health')
    need(before>50 and start['at'].get('arcade') and start['axles']==2,
         'Need fuel, a live drive and both wheels supported')
    # The alternate posture is a seated rider sitting back about 12 cm.
    # Use the same eye, whole field of view and arm reach in both takes.
    depth,pitch=(.133,-24) if upright else (.012,-16)
    q.pose(f"head to 0 1.165 {depth} 0 {pitch-2} .5 1280",delay=1.78)
    samples=[]
    last=-1
    label=''
    def pull(target,throttle,turn,ms):
        nonlocal last,label
        label=target
        inputs=[]
        for h,m,(x,y,z) in zip('lr',(-1,1),start['sockets']):
            angle=throttle if h=='r' and start['mode']!=2 else 0
            inputs.append(f"hand {h} to grip {x:.4f} {y-.2:.4f} {z+m*turn:.4f} 0 {angle} 0 {ms}")
        if start['mode']==2:
            inputs.append('trigger r '+str(.39 if throttle else 0))
        inputs.append(f"head to 0 1.16 {depth} {-turn*174:.2f} {pitch} {-turn*41:.2f} {ms}")
        q.xr(*inputs)
        sample(ms*.001+.19)
    def sample(seconds):
        nonlocal last
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            v=read(q,mark,'',code,True)
            m,w=v['at'],v['wheel']
            if m and w and w['clock']!=last:
                last=w['clock']
                fit.append(rider_sample(v))
                need(v['held']==[1,1] and w['moved'] and v['axles']>=1,'Lost bike tracking',label,v)
                samples.append([label,last,m['x'],m['y'],m['angle'],v['speed'],v['bar'],
                                w['fork'],w['front'],w['rear'],w['bank'],w['pitch'],
                                v['engine'],v['brake'],v['twist']])
            time.sleep(.05)
    try:
        pull('take off',13,0,853)
        pull('right',11,.049,762)
        sample(.55)
        pull('center',0,0,620)
        pull('left',0,-.052,778)
        sample(.67)
        pull('upright',0,0,764)
        label='brake'
        q.xr('trigger '+('l' if start['mode']==2 else 'r')+' .951')
        sample(1.64)
    finally:
        brake(q,code,True)
        if current(q,code):reach(q,code,ms=642)
        q.pose('trigger l 0','trigger r 0',delay=1.92)
    parked=read(q,mark,'after corners',code)
    fit.append(rider_sample(parked))
    worst=[max(row) for row in zip(*fit,strict=True)]
    mark(q,'rider contact',observations=len(fit),tracked=True,hipAndBootMM=[round(d,3) for d in worst],
         fitMM=[[round(d,4) for d in row] for row in fit])
    need(len(fit)==len(samples)+2 and max(worst)<8,'Rider came off the saddle or pegs',worst)
    after=q.expr(R+'GetItemCount '+UNITS)
    mark(q,'chassis motion',columns=['action','ms','x','y','yaw','speed','bar','fork','front','rear','bank','pitch','throttle','brake','twist'],samples=samples)
    need(len(samples)>23,'Insufficient wheel samples')
    error=[[],[]]
    path=q.session/'rim-contact.csv'
    if path.exists():
        for row in path.read_text().splitlines():
            v=row.split(',')
            if len(v)>=11 and samples[0][1]<=int(v[0])<=samples[-1][1]:
                error[int(v[1])].append(float(v[3])/69.99125)
    def peak(i):return [min(v[i]for v in samples),max(v[i]for v in samples)]
    gap=[round(max(m,default=-1)*1000,1)for m in error]
    distance=sum(math.hypot(b[2]-a[2],b[3]-a[3])for a,b in zip(samples,samples[1:]))
    angles=[(b[4]-a[4]+180)%360-180 for a,b in zip(samples,samples[1:])]
    sides=[round(sum(a for a in angles if a*sign>0),2) for sign in (-1,1)]
    mark(q,'corner result',ref=code,frameType=start['model'],mode=start['mode'],degrees=sides,
         travel=round(distance,1),fuel=[before,after],hp=[hp,q.expr('player.GetAV Health')],
         bankRad=peak(10),pitchRad=peak(11),forkRad=peak(7),speed=peak(5),
         palmMM=gap,palmSamples=[len(v)for v in error],upright=upright)
    need(min(map(len,error))>=25 and all(0<=d<8 for d in gap),'Check hand on bar',gap)
    need(all(peak(k)[0]<-a and peak(k)[1]>a for k,a in [(7,.05),(10,.006),(11,.001)]),
         'Fork, bank or suspension failed')
    need(distance>90 and before>after and sides[0]<-1.2 and sides[1]>1.2 and hp==q.expr('player.GetAV Health'),
         'No measured bends or fuel drop')
    need(abs(parked['speed'])<.06 and not parked['engine'] and abs(parked['wheel']['bank'])<.005,
         'Motorcycle not parked')


def profile(q,mark,code,side=1,style=0):
    """Independent XR camera. HMD and grip controls stay on the seated rider."""
    need(side in (1,-1) and style in (0,1,2,3,4,5),'Choose camera side and distance')
    rider=read(q,mark,'rider position',code)
    need(rider['axles']==2 and abs(rider['speed'])<.05,'Start parked on both wheels')
    # Tracking space follows the seat. The runtime computes both eyes
    # from the same orbit as any submitted quads. No game camera changes.
    tracks=((142,56,2.46,2.56,.34,.84,.62,-.11),
            (74,112,.771,.666,.127,.211,.243,-.438),
            (115,84,2.75,2.21,.54,.32,.46,-.12))
    if style<3:
        start,stop,r0,r1,h0,h1,high,z=tracks[style]
    else:
        # Close-up of an actual axle, independently measured from each
        # model's bar sockets. Rear and front use the same field of view.
        grip_y,grip_z,front,back={
            1:(45,73,(65.23,26.64),(-46.48,27.21)),
            2:(27,90,(72.24,28.45),(-51.02,28.66)),
            3:(19,99,(93.05,28.22),(-52.05,27.87))
        }[rider['model']]
        y,height=back if style in (3,5) else front
        left,right=rider['sockets']
        high=(left[1]+right[1])*.5+(height-grip_z)/69.99125-.076
        z=(left[2]+right[2])*.5-(y-grip_y)/69.99125
        start,stop,r0,r1,h0,h1=78,105,.836,.747,.079,.102
        if style==5:
            # The Standard has low panniers on both sides. Look under
            # the tail along the wheel without clipping into the road.
            start,stop,r0,r1,h0,h1=37,1,1.09,.88,.047,.070
            high-=.129
    line=f'spectator orbit 0 {high} {z} {start*side} {stop*side} {r0} {r1} {h0} {h1} 0 .065 18430'
    mark(q,'separate camera',view='external orbit',command=line)
    try:
        q.pose(line,delay=.82)
        corners(q,mark,code,True)
    finally:
        q.pose('spectator off',delay=.94)
    mark(q,'headset view restored')


def wheel_view(q,mark,code,diagnose=0):
    """Independent view around a stationary bike, including the shielded rear tyre."""
    begin=read(q,mark,'parked view',code)
    need(begin['axles']==2 and abs(begin['speed'])<.03 and begin['model']==1,'Park on both wheels')
    line='spectator orbit 0 .325 1.092 -112 112 1.47 1.38 .038 .002 0 .024 15700'
    mark(q,'separate camera',view='external orbit',command=line)
    flag='GetNifBlockFlag "Motorbike:21" 0'
    if diagnose:
        need(not q.expr(R+flag) and code==reference(q),'Check visibility on the local fixture')
        mark(q,'diagnostic only',chassisHidden=True)
        line='spectator orbit 0 .345 1.092 105 -32 1.09 1.12 .018 .005 0 .024 15700'
    try:
        if diagnose:
            q.expr(R+'SetNifBlockFlag "Motorbike:21" 0 1')
            need(q.expr(R+flag),'Chassis not isolated')
        q.pose(line,delay=15.96)
    finally:
        if diagnose and reference(q)==code:
            q.expr(R+'SetNifBlockFlag "Motorbike:21" 0 0')
            need(not q.expr(R+flag),'Chassis not restored')
        q.pose('spectator off',delay=.82)
    mark(q,'headset view restored')
    after=read(q,mark,'stopped view',code)
    need(after['axles']==2 and abs(after['speed'])<.03,'Vehicle moved')


def reverse(q,mark,code):
    """Back away from the parking spot. A held twist must not relaunch."""
    before=read(q,mark,'backing setup',code)
    need(before['mode']==0 and before['gear']==1 and abs(before['speed'])<.06,'Auto at rest')
    if before['held']!=[1,1]:before=hold(q,mark,code)
    hp=q.expr('player.GetAV Health')
    fuel=q.expr(R+'GetItemCount '+UNITS)
    need(fuel>30,'Refuel first')
    start=read(q,mark,'backing start',code)
    try:
        q.pose('stick l 0 -.91',delay=.86)
        r=read(q,mark,'reverse selected',code)
        need(r['gear']==-1 and not r['engine'] and r['held']==[1,1],'Unexpected reverse input')
        reach(q,code,twist=14,ms=682)
        q.pose('click l press 1109',delay=1.56)
        rolling=read(q,mark,'reverse motion',code)
        need(rolling['mode']==0 and rolling['gear']==-1 and rolling['speed']<-.24 and
             rolling['twist']>9,'Mode change in motion or no reverse')
        q.pose('stick l 0 0',delay=.91)
        wait('Automatic stop did not engage',lambda:abs(current(q,code).get('speed',99))<.05)
        time.sleep(1.16)
        stopped=read(q,mark,'held through stop',code)
        need(stopped['gear']==1 and stopped['twist']>9 and not stopped['engine'] and
             not stopped['ready'] and abs(stopped['speed'])<.05,'Relaunch from held twist')
    finally:
        q.xr('stick l 0 0')
        brake(q,code,True)
        if current(q,code):reach(q,code,ms=650)
        q.pose('trigger l 0','trigger r 0',delay=1.65)
    end=read(q,mark,'reset throttle',code)
    heading=math.radians(start['at']['angle'])
    delta=[stopped['at'][k]-start['at'][k]for k in 'xy']
    backward=-delta[0]*math.sin(heading)-delta[1]*math.cos(heading)
    creep=math.dist([stopped['at'][k]for k in 'xy'],[end['at'][k]for k in 'xy'])
    after=q.expr(R+'GetItemCount '+UNITS)
    mark(q,'backing result',reverse=round(backward,2),creep=round(creep,2),model=start['model'],
         hp=[hp,q.expr('player.GetAV Health')],fuel=[fuel,after])
    need(backward>14 and creep<3.5 and abs(end['speed'])<.06 and end['ready'] and not end['throttle'] and
         fuel>after>=0 and q.expr('player.GetAV Health')==hp,'No reverse travel or unsafe stop')


def drop_grip(q,mark,code):
    """A released right hand cuts power. Grip alone must not restart torque."""
    v=read(q,mark,'release setup',code)
    need(v['mode']==0 and abs(v['speed'])<.06,'Auto at rest')
    if v['held']!=[1,1]:hold(q,mark,code)
    try:
        reach(q,code,twist=12,ms=648)
        roll=read(q,mark,'release rolling',code)
        need(roll['speed']>.19 and roll['engine']>.1,'No motion')
        q.pose('grip r 0',delay=.49)
        released=read(q,mark,'throttle dropped',code)
        need(released['held']==[1,0] and not released['engine'] and not released['ready'],'Orphan throttle')
        q.pose('trigger l .91',delay=.68)
        wait('Left lever did not stop',lambda:abs(current(q,code).get('speed',99))<.06)
        still=read(q,mark,'left lever',code)
        need(still['brake']>.7 and not still['engine'],'No left brake')
        q.pose('trigger l 0',delay=.89)
        q.pose('grip r .94',delay=1.29)
        new=read(q,mark,'relatched',code)
        need(new['held']==[1,1] and new['ready'] and abs(new['twist'])<1 and
             not new['engine'] and abs(new['speed'])<.06,'Grip changed throttle')
    finally:
        brake(q,code,True)
        q.pose('grip r 0','trigger l 0',delay=.55)
        if current(q,code):reach(q,code,ms=744)
        q.pose('trigger r 0','trigger l 0',delay=.72)
    hold(q,mark,code)


def cutoff(q,mark,code,kind):
    """Release the powered hand in manual, trigger or reverse while rolling.
    No actuator, brake command or artificial velocity is injected."""
    need(kind in ('manual','trigger','reverse'),'Unknown stop exercise')
    mode={'manual':1,'trigger':2,'reverse':0}[kind]
    start=read(q,mark,'cutoff setup',code)
    need(start['mode']==mode and start['gear']==1 and abs(start['speed'])<.06,'Select mode at rest',mode)
    if start['held']!=[1,1]:hold(q,mark,code)
    hp=q.expr('player.GetAV Health')
    try:
        if kind=='reverse':
            q.pose('stick l 0 -.94',delay=.86)
            need(read(q,mark,'reverse gear',code)['gear']==-1,'No reverse')
        if kind=='trigger':q.pose('trigger r .437',delay=1.1)
        else:reach(q,code,twist=14,ms=770)
        moving=read(q,mark,'cutoff motion',code)
        need(moving['throttle']>.15 and moving['speed']*(-1 if kind=='reverse' else 1)>.21,'Not rolling')
        if kind=='reverse':
            q.pose('grip r 0','grip l 0',delay=.46)
        else:
            q.pose('grip r 0',delay=.44)
        dropped=read(q,mark,'cutoff dropped',code)
        need(dropped['held']==([0,0] if kind=='reverse' else [1,0]) and
             not dropped['ready'] and not dropped['throttle'],'Power after release')
        if kind=='manual':q.pose('trigger r .94',delay=.65)
        if kind=='trigger':q.pose('trigger l .93',delay=.63)
        wait('No braking on release',lambda:abs(current(q,code).get('speed',99))<.065)
        time.sleep(.97)
        stopped=read(q,mark,'cutoff stop',code)
        need(stopped['brake']>.8 and abs(stopped['speed'])<.07 and not stopped['throttle'] and
             not stopped['engine'] and not stopped['ready'],'Missing brake or drift',stopped)
        if kind=='trigger':
            q.pose('trigger l 0','grip r .94',delay=1.43)
            latched=read(q,mark,'power still held',code)
            need(latched['held']==[1,1] and not latched['ready'] and not latched['throttle'] and
                 abs(latched['speed'])<.06,'Held trigger restarted bike')
    finally:
        q.pose('stick l 0 0','trigger r 0','trigger l 0','grip r 0','grip l 0',delay=.69)
        if current(q,code):
            brake(q,code,True)
            q.pose('trigger l 0','trigger r 0',delay=.65)
    end=hold(q,mark,code)
    mark(q,'cutoff result',test=kind,mode=mode,health=[hp,q.expr('player.GetAV Health')],
         speed=moving['speed'],off=dropped['throttle'],braking=stopped['brake'],last=stopped['speed'],
         rearmed=end['ready'],neutral=end['throttle'],ref=code)
    need(q.expr('player.GetAV Health')==hp and end['gear']==1 and abs(end['speed'])<.06,'Unsafe recovery')


def exit_bike(q,mark,code):
    v=read(q,mark,'before exit',code)
    need(abs(v["speed"])<.16 and not v["seat"].get('editing'),'Stop first')
    q.pose("grip r 0","grip l 0","trigger r 0","trigger l 0",delay=.72)
    neutral(q)
    q.pose('btn b press 172',delay=4.35)
    wait('No dismount',lambda:not current(q,code),9)
    mark(q,'on foot',item=code,stored=q.expr(R+'AuxVarGetFlt "_FCSeatXYZ1"'),
         hp=q.expr("player.GetAV Health"),menu=q.expr("GetActiveMenuMode"),seated=q.expr("player.GetSitting"))


def crouch(q,wanted):
    if bool(q.expr("player.IsSneaking"))!=wanted:
        q.pose("stick r 0 -.94",delay=.217)
        q.pose("stick r 0 0",delay=1.38)
    need(bool(q.expr("player.IsSneaking"))==wanted,"Crouch gesture")


def site(q,mark,index,side):
    need(index in (0,1) and side in (1,-1),"Goodsprings test sites")
    scenes=runpy.run_path(str(q.root/"tests/picture_scenes.py"))
    scenes['_outside'](q,15.8)
    q.go("player.SetWeaponOut 0")
    neutral(q)
    name=f'(GetFormFromMod "FalloutNV.esm" "{TRIAL[index]:06X}")'
    src=q.expr(name)
    need(src==f'{TRIAL[index]:08X}',"Parked reference not loaded",src)
    s=name+'.'
    xyz=q.expr(tuple(s+'GetPos '+k for k in "XYZ"))
    heading=q.expr(s+'GetAngle Z')
    theta=math.radians(heading-90)
    dx,dy=math.cos(theta)*112*side,-math.sin(theta)*112*side
    q.go(f'player.SetPosEx {xyz[0]+dx:.2f} {xyz[1]+dy:.2f} {xyz[2]+41:.2f}')
    time.sleep(1.53)
    face=math.degrees(math.atan2(-dx,-dy))
    for _ in range(5):
        delta=(face-q.expr("player.GetAngle Z")+180)%360-180
        if abs(delta)<10:break
        try:q.pose("stick r "+(".85" if delta>0 else "-.85")+" 0",delay=min(1.12,max(.112,abs(delta)/103)))
        finally:q.pose("stick r 0 0",delay=.706)
    q.pose("head to 0 1.154 .023 0 -21 -1 956",delay=1.35)
    crouch(q,True)
    time.sleep(1.21)
    mark(q,"roadside site",source=src,base=q.expr(s+'GetBaseObject'),position=xyz,angle=heading,
         distance=q.expr(s+'GetDistance player'),disabled=q.expr(s+"GetDisabled"),aim=q.expr('GetCrosshairRef'),
         cans=q.expr("player.GetItemCount "+GAS),offer=q.state('roadside.json'))


def accept(q,mark,option,method="controller"):
    expected={"keep":"Leave it","restore":"Retrieve","repair":"Use 1 gas can","store":"Return bike"}
    need(option in expected,"Choose known menu action")
    old=q.state('roadside.json') or {}
    need(old.get('step')=='offer' and old.get('ref') in TRIAL and old.get('focus'),'No qualified bike',old)
    uid=old['ref']
    anchor=f'(GetFormFromMod "FalloutNV.esm" "{uid:06X}").'
    pre=q.expr("player.GetItemCount "+GAS)
    q.pose('btn x press 984',delay=1.96)
    mode=q.expr('GetActiveMenuMode')
    mark(q,'long press',duration=984,menu=mode,effect=q.state('roadside.json'),offer=old)
    need(mode==1001,'No offer appeared',mode)
    box='MessageMenu/NOGLOW_BRANCH/MM_MainRect/'
    title=q.expr('GetUIString "'+box+'MM_MessageText/string"')
    for k in (0,1):
        node=box+'MM_ButtonList/MM_Button:'+str(k)
        label=q.expr('GetUIString "'+node+'/string"')
        if label==expected[option]:
            need(method in ('controller','native') and k==int(option=='keep'),'Unknown button order')
            mark(q,"roadside choice",selected=label,row=k,text=title,method=method)
            time.sleep(1.59)
            if method=='controller':
                if k==0:
                    try:q.pose('stick l 0 -.91',delay=.148)
                    finally:q.pose('stick l 0 0',delay=.84)
                q.pose('btn a press 153',delay=.77)
                mark(q,'confirm button',row=k,down=int(k==0),pressMs=153,menu=q.expr('GetActiveMenuMode'))
                need(q.expr('GetActiveMenuMode')==0,'Confirmation did not close')
            else:
                need(q.expr('ClickMenuButton "'+node+'" 1')==1,'Menu action not accepted')
            break
    else:raise RuntimeError(('Unexpected prompt',title))
    time.sleep(1.44)
    last=q.state('roadside.json')or {}
    if last.get('step')=='starting':
        time.sleep(2.96)
        last=q.state('roadside.json')or {}
    fresh,hidden,ride=[q.expr(k) for k in ("player.GetItemCount "+GAS,anchor+"GetDisabled",anchor+'AuxVarGetRef "_FCRepaired"')]
    mark(q,'machine issued',item=ride,originalSuppressed=hidden,before=pre,after=fresh,receipt=last)
    need(fresh==pre-int(option=='repair'),'Gas can count mismatch',pre,fresh)
    need(bool(hidden)==(option in ('repair','restore')),'Parked bike mismatch')
    if option=='keep':return
    need(type(ride)==str and ride.startswith("FF") and len(ride)==8,"No ride in this save",ride)
    q.go("player.AuxVarSetRef "+REF+" "+ride)
    time.sleep(.66)
    need(reference(q)==ride and bool(q.expr(R+"GetDisabled"))==(not hidden),'Conflicting bikes')
    tank=q.expr(R+"GetItemCount "+UNITS)
    old_yaw=q.expr(anchor+"GetAngle Z")
    new_yaw=q.expr(R+"GetAngle Z")
    mark(q,'parked ownership',fuel=tank,item=ride,owner=q.expr(R+'AuxVarGetRef "_FCParkedAt"'),
         staticYaw=old_yaw,rideYaw=new_yaw,
         seat=q.expr(R+'AuxVarGetFlt "_FCSeatXYZ1"'))
    if option in ('repair','restore'):
        need(abs((new_yaw-(old_yaw-90)+180)%360-180)<2,'New bike turned',old_yaw,new_yaw)
    if option=='repair':need(tank==1000,'Wrong first fill',tank)
    crouch(q,False)
    if option=='restore':
        recovered=parked(q,TRIAL.index(uid))
        mark(q,'retrieved',state=recovered)
        need(not recovered['stored'] and recovered['item']==ride and recovered['fuel']==tank
             and recovered['seat'] and recovered['cans']==pre,'Lost stored bike',recovered)


def parked(q,index):
    """Read the persistent links from the original bike, never a cached ID."""
    need(index in (0,1),'Unknown test site')
    source=f'(GetFormFromMod "FalloutNV.esm" "{TRIAL[index]:06X}")'
    repaired=source+'.AuxVarGetRef "_FCRepaired"'
    identity=q.expr(repaired)
    need(type(identity)==str and len(identity)==8 and identity.startswith('FF'),'Lost bike link')
    machine='('+repaired+').'
    # Keep reference-specific calls separate from the race query bundle.
    metadata=[q.expr(expr) for expr in (source,source+'.GetDisabled',machine+'GetBaseObject',machine+'GetDisabled',
                     machine+'AuxVarGetRef "_FCParkedAt"',machine+'AuxVarGetFlt "_FCSeatXYZ1"',
                     machine+'GetItemCount '+UNITS,machine+'GetItemCount 0000000F',
                     "player.GetItemCount "+GAS,"player.GetParentCell","player.GetAV Health")]
    a,hidden,base,off,b,seat,tank,cargo,cans,cell,hp=metadata
    need(a==f'{TRIAL[index]:08X}'==b and base[-6:]==MODELS[0] and seat and hp and
         {hidden,off}=={0,1},'Broken bike ownership',metadata)
    return dict(item=identity,source=a,stored=bool(off),fuel=tank,cargo=cargo,seat=seat,
                cell=cell,cans=cans,hp=hp)


def cargo(q,mark,index):
    # Eleven caps supplied to a confirmed test motorcycle. No change to the player.
    s=parked(q,index)
    need(s['item']==reference(q) and not s['stored'],'Only the mounted fixture after dismount')
    q.go(s['item']+'.AddItem 0000000F 11 1')
    time.sleep(.53)
    after=parked(q,index)
    mark(q,'sample cargo',before=s,after=after,fixture=True)
    need(after['cargo']==s['cargo']+11,'Could not add cargo to the test vehicle')


def reload_bike(q,mark,index):
    profile=q.root/'work/package-qa/profiles/FC Private Playtest'
    saves=profile/'saves'
    need(os.getenv('FC_QA_PACKAGE')=='1' and q.state()['pid']==q.pid and
         saves.resolve()==saves and saves.is_dir() and
         'LocalSaves=true' in (profile/'settings.ini').read_text(),'Private local saves required')
    name='FC_QA_StoredBike'+str(int(index))
    files=[saves/(name+e) for e in ('.fos','.nvse')]
    need(not list(saves.glob(name+'.*')) and all(p.resolve()==p for p in files),'Existing file')
    q.neutral()
    time.sleep(1.25)
    need(not q.expr('GetActiveMenuMode') and not q.expr('player.IsInCombat') and
         not q.expr('player.GetSitting'),'Return to a quiet spot on foot')
    old=parked(q,index)
    need(old['stored'] and old['cargo']>=11,'Store the test bike with the sample cargo first')
    t0=q.expr('GetCurrentTime')
    q.go('save '+name)
    wait('Save files missing',lambda:all(p.is_file() and p.stat().st_size>1024 for p in files),42)
    time.sleep(3.)
    mark(q,'garage save',state=old,hour=t0,sizes=[p.stat().st_size for p in files])
    q.go('Set GameHour To '+str((int(t0)+4)%24))
    time.sleep(1.56)
    changed=q.expr('GetCurrentTime')
    need(abs(changed-t0)>2,'No clock change')
    q.go('load '+name)
    q.await_play()
    q.dismiss()
    time.sleep(3.5)
    now=q.expr('GetCurrentTime')
    new=parked(q,index)
    mark(q,'garage reload',state=new,hour=now,between=changed,prior=t0)
    need(old==new and abs((now-t0+12)%24-12)<1,'Lost motorcycle data on load',old,new)


def run(q,mark,action,*args):
    live=json.loads((q.root/'work/package-qa/live.json').read_bytes())
    need(q.session.resolve()==q.root/'work/private-playtest' and live["pid"]==q.pid and live.get('bikes') and
         live['bikes']==os.getenv('FC_BIKE_QA') and live["host"]=='1.3.1','Only the verified local profile')
    need(not q.expr('player.AuxVarGetFlt "*_FC_PoolActive"'),"Finish pool")
    if action=="survey":
        program=runpy.run_path(str(q.root/"tests/roadside_survey.py"))
        return program["inspect"](q,mark,int(args[0]),neutral,crouch)
    if action=="site":return site(q,mark,int(args[0]),int(args[1]))
    if action=="accept":return accept(q,mark,*args)
    if action=="cargo":return cargo(q,mark,int(args[0]))
    if action=="reload":return reload_bike(q,mark,int(args[0]))
    if action=="can":
        count=q.expr("player.GetItemCount "+GAS)
        q.go("player.AddItem "+GAS+" 1 1")
        time.sleep(1.38)
        mark(q,"gas can fixture",before=count,after=q.expr("player.GetItemCount "+GAS))
        return
    if action in ("spawn","pair","pad"):
        test_pad=int(args[2]) if action=="pad" else None
        if test_pad is not None:need(0<=test_pad<=3,'Choose an open pad')
        setup(q,mark,int(args[0]),int(args[1])if len(args)>1 else 1000,
              int(args[2]) if action!="pad" and len(args)>2 else 180,test_pad)
        if action=="spawn":return
    code=reference(q)
    if action in ("seatxr","boardxr"):return seat_in(q,mark,code,action=="seatxr",True)
    if action in ("pair","pad","seat","board"):return seat_in(q,mark,code,action!="board")
    if action=="exit":return exit_bike(q,mark,code)
    if action=="profile":return profile(q,mark,code,*map(int,args))
    if action=="rear":return wheel_view(q,mark,code,*map(int,args))
    if action=="reverse":return reverse(q,mark,code)
    if action=="cutoff":return cutoff(q,mark,code,*args)
    if action=="release":return drop_grip(q,mark,code)
    if action=="bars":return bars(q,mark,code)
    if action in ("corners","upright"):return corners(q,mark,code,action=="upright")
    if action=="modes":return shift(q,mark,code)
    if action in ("twist","dry"):return drive(q,mark,code,int(args[0]) if args else 18,action!="dry")
    if action=="read":return read(q,mark,"present",code)
    if action=="relax":
        neutral(q)
        return read(q,mark,"hands free",code)
    if action=="film":
        bars(q,mark,code)
        drive(q,mark,code,int(args[0]) if args else 18)
        exit_bike(q,mark,code)
        return
    raise ValueError('Unknown vehicle test')
