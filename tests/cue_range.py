"""An offline, disposable three-target melee drill for the powered cue overlay.
The game handles every weapon hit. There is no damage or forced flinch command.
"""
import math
import os
import runpy
import time

BOT='0001CF73'  # A generic hovering robot from the owner's master, never a named actor.
LANE=(-65770,2170,8382)


def require(ok,*why):
    if not ok:raise RuntimeError(why)


def bearing(pos,yaw):
    x,y,z,turn,tilt,bank=pos
    t=math.radians(yaw)
    return (x*math.cos(t)+z*math.sin(t),y,z*math.cos(t)-x*math.sin(t),yaw+turn,tilt,bank)


def drill(q,mark,model,count='3',style='cross',distance='76',height='0'):
    require(os.getenv('FC_TOUR_POWERED')=='1' and q.root/'work/private-playtest'==q.session.resolve(),
            'Only the loaded offline test profile')
    api=runpy.run_path(str(q.root/'tests/cue_trials.py'))
    pose,read,trace=api['pose'],api['numbers'],api['trace']
    code=api['code_for'](q,model)
    size,distance,height=int(count),int(distance),int(height)
    require(size in (1,3) and style in ('cross','low','rise','high') and 46<=distance<=103
            and -25<=height<=20,'Pick a safe pattern')
    require(model and not api['active'](q) and not q.expr('GetActiveMenuMode'),'Unavailable')
    feet=q.expr(tuple('player.GetPos '+a for a in 'XYZ'))
    require(math.dist(feet,LANE)<15,'Use the marked range',feet)
    pre=read(q,code)
    require(not any(pre[i] for i in (2,4,5)),'Stow before the drill',pre)
    if not pre[0]:q.go('player.AddItem '+code+' 1 1')
    q.xr('human on')
    api['idle'](q)
    origin=q.expr('player.GetAngle Z')
    require(abs((origin+180)%360-180)<10,'Return to firing line',origin)
    yaw=([0.] if size==1 else [-53.,0.,53.])
    targets=[]
    headings=[]
    hits={}
    def slot(i):return '"*_FCQADrill'+str(i)+'"'
    def read_bot(i,what):return q.expr('(player.AuxVarGetRef '+slot(i)+').'+what)
    def construct(i,face):
        a=math.radians(origin-face)
        x=feet[0]+distance*math.sin(a)
        y=feet[1]+distance*math.cos(a)
        ref=q.expr(f'player.PlaceAtMe {BOT} 1 {int(distance)} 0')
        require(type(ref)==str and len(ref)==8 and ref.startswith('FF') and ref not in targets,'Spawn failed')
        targets.append(ref)
        q.go(f'PlayerRef.AuxVarSetRef {slot(i)} {ref}',ref+'.SetRestrained 1',
             ref+'.SetAV Aggression 0',ref+'.StopCombat',ref+'.SetAV Health 140',
             f'{ref}.SetPos X {x:.2f}',f'{ref}.SetPos Y {y:.2f}',f'{ref}.SetPos Z {feet[2]+height:.2f}',
             f'{ref}.SetAngle Z {(origin-face+180)%360:.2f}')
        require(read_bot(i,'GetBaseObject')==BOT,'Wrong robot')
    def position(i):
        at=[read_bot(i,'GetPos '+a) for a in 'XYZ']
        gap=math.hypot(at[0]-feet[0],at[1]-feet[1])
        hp=read_bot(i,'GetAV Health')
        mark(q,'range robot',number=i,actor=targets[i],position=at,distance=round(gap,2),health=hp)
        require(abs(gap-distance)<17 and hp>0 and not read_bot(i,'GetDead'),'Invalid target',at)
        headings.append(math.degrees(math.atan2(at[0]-feet[0],at[1]-feet[1]))%360)
        return hp
    def look(a,tilt,t):
        return pose('h',bearing((.008,1.157,-.004,0,tilt,.65),a),t)
    def hand(v,a,t):return pose('r',bearing(v,a),t)
    def pivot(target):
        # Relax wrist to the belt, turn the whole body, then sight inside 9 deg.
        q.pose(look(0,-3,1040),hand((.257,.765,-.218,2,0,6),0,1305),
               pose('l',(-.221,.733,-.22,-7,23,-8),987),delay=1.65)
        for n in range(5):
            heading=q.expr('player.GetAngle Z')
            delta=(target-heading+180)%360-180
            if abs(delta)<9:
                mark(q,'turn complete',heading=heading,target=target,offset=delta)
                return -delta
            try:
                q.pose('stick r '+('.85' if delta>0 else '-.85')+' 0',
                       delay=min(.82,max(.108,abs(delta)/103)))
            finally:
                q.pose('stick r 0 0',delay=.62)
        raise RuntimeError(('Cannot line up safely',heading,target))
    def sweep(i,face,high,reverse=False):
        p=28 if style=='high' else 23 if style=='rise' else 10
        rest=(.288,.88,-.254,-15,21,5)
        begin=(.381,.894+high,-.216,-27,p,7)
        end=(-.099,.834+high,-.425,31,p-2,-5)
        ms=317 if not reverse else 346
        if reverse:begin,end=end,begin
        q.pose(look(face,8,1274),hand(rest if not reverse else end,face,1226),
               pose('l',bearing((-.224,.721,-.227,-7,26,-10),face),1149),delay=1.51)
        q.pose(look(face-4,10,802),hand(begin,face,1087),delay=1.52)
        trace(q,mark,'target ready',model)
        ready=read_bot(i,'GetAV Health')
        require(ready==start[i],'Unexpected contact on backswing',i,ready)
        q.pose(look(face+6,7,645),hand(end,face,ms),delay=1.08)
        current=read_bot(i,'GetAV Health')
        hit=read_bot(i,'GetHitWeapon')
        attacker=read_bot(i,'GetHitAttacker')
        stats=read(q,code)
        mark(q,'drill sweep',number=i,target=targets[i],weapon=hit,attacker=attacker,ms=ms,
             before=ready,after=current,player=stats[3],inventory=stats[0],yaw=face)
        require(stats[0]==1 and stats[1]==code and stats[2] and stats[3]>=pre[3] and not stats[4],
                'Lost power, cue or health',stats)
        if current<ready:
            require(hit==code and attacker=='00000014','Unverified hit',hit,attacker)
            time.sleep(.8)
            hits[i]=current
            return True
        return False
    try:
        for i,facing in enumerate(yaw):construct(i,facing)
        time.sleep(1.31)
        start=[position(i) for i in range(size)]
        require(not q.expr('player.IsInCombat'),'Not a practice setup')
        mark(q,'range open',count=size,name=model.name,weapon=code,hp=pre[3],serial=model.serial,
             supplied=not bool(pre[0]))
        time.sleep(1.23)
        api['present'](q,mark,model,grant=False)
        q.pose(hand((.206,.895,-.354,20,16,9),0,1560),look(4,-8,1435),delay=2.94)
        trace(q,mark,'power up',model)
        h={'low':-.194,'cross':0,'rise':.116,'high':.226}[style]
        for i,facing in enumerate(yaw):
            require(read_bot(i,'GetAV Health')==start[i],'Premature contact',i)
            facing=pivot(headings[i]) if size==3 else facing
            contact=sweep(i,facing,h)
            if not contact:contact=sweep(i,facing,h+(-.112 if h>.17 else .116),True)
            require(contact,'No contact',i)
            mark(q,'drill hit',number=i,actor=targets[i],serial=model.serial)
        if size==3:pivot(0)
        q.pose(look(0,-13,1457),hand((.267,.925,-.315,35,14,8),0,1540),delay=2.77)
        hp=[read_bot(i,'GetAV Health') for i in range(size)]
        require(hp==[hits[i] for i in range(size)],'Extra hit between targets',hp,hits)
        require(all(b<a for a,b in zip(start,hp)),'Robot did not take damage')
        mark(q,'drill scored',count=size,before=start,remaining=hp,name=model.name,serial=model.serial)
        api['put_away'](q,mark,model,code)
        time.sleep(1.06)
    finally:
        # Only temporary references that this invocation just created.
        for i,ref in enumerate(targets):
            if q.expr('player.AuxVarGetRef '+slot(i))==ref and read_bot(i,'GetBaseObject')==BOT:
                q.go(ref+'.StopCombat',ref+'.Disable','PlayerRef.AuxVarErase '+slot(i))
        q.xr('human off')
    final=read(q,code)
    mark(q,'range closed',number=len(targets),hp=final[3],protected=final[4],copies=final[0])
    require(final[3]>=pre[3] and not final[2] and not final[4] and final[0]==1,'Check player after drill')
