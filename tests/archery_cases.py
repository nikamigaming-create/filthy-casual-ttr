"""End-to-end tests. All draw, latch, selection and release edges go through OpenXR."""
from pathlib import Path
import time,sys,os,json,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from archery.spec import WEAPONS,LOADS,LANES

def check(value,label,*args):
    if not value:raise AssertionError((label,*args))
    print('Archery pass',label,*args,flush=True)

class Session:
    def __init__(self,root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit):
        self.root,self.session,self.pid=root,session,pid
        self.ttr,self.xr,self.doc,self.state,self.expr,self.core,self.take,self.await_play=ttr,xr,doc,state,expr,core,take,await_play
        self.own,self.equip,self.visit=own,equip,visit
    def wait(self,test,label='state change',duration=3):
        end=time.monotonic()+duration
        while time.monotonic()<end:
            d=self.doc()
            if d and test(d):return d
            time.sleep(.034)
        raise RuntimeError((label,d))
    def step(self,tag,*lines,delay=.18):
        if lines:self.xr(*lines)
        time.sleep(delay)
        return self.wait(lambda d:d['state']==tag,tag) if tag else self.doc()
    def value(self,expr):return self.expr('player.'+expr)
    def count(self,k):return self.value('GetItemCount '+self.own(k))
    def health(self):return self.value('GetAV Health')
    def stow(self):
        d=self.doc()
        if d['item']<0:return
        k=0x800+d['item']
        n=self.count(k)
        self.xr('btn b press 180')
        self.wait(lambda d:d['item']==-1,'B stows')
        time.sleep(.56)
        check(self.count(k)==n>0,'No dropped copy',d['item'],n)
    def carry(self,w):
        self.xr('input clear','hand l grip pose -.2 .8 -.4 0 40 0','hand r grip pose .25 .81 -.34 0 40 0')
        self.stow()
        self.equip(w)
        return self.wait(lambda d:d['item']==w and d['tracked'] and d['state']=='ready','equip '+str(w))
    def hipCheck(self):
        health=self.health()
        for i in (0,1,2,3,4):
            d=self.carry(i) if self.doc()['item']!=i else self.doc()
            self.xr('hand l grip pose -.12 .96 -.6 0 40 0','hand r grip pose .32 .55 .02 0 40 0','head pose 0 1.14 0 0 -16 0')
            time.sleep(2.5)
            self.xr('hand l grip pose -.32 .55 .02 0 40 0','hand r grip pose .12 .96 -.6 0 40 0')
            time.sleep(1.6)
            now=self.health()
            check(now==health and d['released']==self.doc()['released'],'Hip contact',i,health,now)
            self.stow()
    def cross(self,w=1):
        assert w in (1,2,4)
        self.step('ready','head pose 0 1.14 0 0 -6 0','hand r grip pose .02 .87 -.13 0 40 0','hand l grip pose .015 .945 -.61 0 40 0',delay=.43)
        self.step('pulling','grip l 1')
        self.step('latched','hand l to grip .015 .935 -.074 0 40 0 450',delay=.62)
        self.step('latched','grip l 0','hand l to grip -.265 .56 -.09 0 40 0 500',delay=.62)
        self.step('bolt','grip l 1')
        self.step('loaded','hand l to grip .015 .94 -.242 0 40 0 470',delay=.57)
        return self.step('loaded','grip l 0','hand l to grip -.28 .67 -.311 0 40 0 355',delay=.46)
    def fire(self):
        before=self.doc()
        self.xr('trigger r 1' if WEAPONS[before['item']].bolt else 'grip r 0')
        self.wait(lambda d:d['released']==before['released']+1,'single shot')
        self.xr('trigger r 0')
        time.sleep(.45)
        return self.wait(lambda d:not d['practiceFlying'] and d['state']=='ready')
    def field(self,w=1):
        self.stow()
        self.ttr('player.Setpos X -65770')
        time.sleep(.4)
        self.carry(w)
        self.cross(w)
        d=self.step('loaded','hand r grip pose .1 .87 -.28 0 28 0',delay=.4)
        s=self.fire()
        check(s['created']==d['created']+1 and s['impacts']==d['impacts']+1 and s['count']==d['count']-1,'Native bolt',s['nativePoint'])
        x,y,z=s['lastOrigin']
        vx,vy,vz=s['lastDirection']
        a,b,c=s['nativePoint']
        t=(b-y)/vy
        check(abs(x+t*vx-a)<2 and abs(z+t*vz-343*(t/s['speed'])**2-c)<5,'Native rail alignment',round(t,2),round(z+t*vz-c,3))

    def draw(self):
        self.step('ready','hand l grip pose .01 1.00 -.62 0 40 0','hand r grip pose .32 .54 -.06 0 40 0','head pose 0 1.14 0 0 -6 0','grip r 0',delay=.48)
        self.step('arrow','grip r 1')
        self.step('drawing','hand r to grip -.025 1.03 -.29 0 40 0 535',delay=.69)
        return self.step('drawing','hand r to grip -.051 1.0325 .05 0 40 0 690',delay=.86)

    def shots(self):
        self.stow()
        self.visit()
        self.carry(0)
        d=self.draw()
        self.take('archery-draw')
        e=self.fire()
        check(e['lane']==0 and e['last']>=6,'Near target',e['last'],e['impact'])
        self.xr('hand l to grip -.3 .73 -.38 0 40 0 480','hand r to grip .31 .88 -.19 0 40 0 450')
        time.sleep(.67)
        self.take('archery-impact')
        self.carry(1)
        self.cross()
        self.take('archery-cross')

    def stock(self):
        self.wait(lambda d:d['stocked']>=44,'initial stock')
        sales=['VendorContainerChetREF','VendortronContainerREF','VendorChestBuriedMoiraBrownRef',
            'VendorContainerTorresREF','VendorChestWolfgangREF','VendorChestHarithREF']
        for vendor in sales:
            n=[int(self.expr(vendor+'.GetItemCount '+s)) for s in ('FCAarrow','FCAbolt','FCAStockSeal')]
            check(n[0]>0 and n[1]>0 and n[2]==1,'Inventory',vendor,n)
        check(self.count(0x818)==0,'No stock seal in kit')
        check(self.expr('VendortronContainerREF.GetItemCount FCAcopperhead')==1,'Specialist')
        check(self.expr('VendorContainerChetREF.GetItemCount FCAcopperhead')==0,'General store')

    def trial(self):
        self.field()
        self.stock()

    def film(self,stem):
        import runpy
        runpy.run_path(str(self.root/'tests/archery_film.py'))['capture'](self,stem)

    def point(self,lane,aim=None,pan=True):
        d=self.doc()
        w=WEAPONS[d['item']]
        info=LANES[lane]
        tx,ty,tz=info.face
        if lane==3:tx+=info.travel if aim is None else aim
        speed=w.speed*(1 if d['ammo']==4 else LOADS[d['ammo']].speed)
        for i in range(3):
            x,y,z=d['origin']
            yaw=math.degrees(math.atan2(x-tx,ty-y))
            r=math.hypot(x-tx,ty-y)
            pitch=math.degrees(math.atan2(tz-z+343*(r/speed)**2,r))
            length=(835 if pan else 328) if i==0 else 188
            # Supply an ordinary controller pose. No camera or projectile writes.
            dx=.03-.254*math.sin(math.radians(yaw))
            dz=-.254*math.cos(math.radians(yaw))
            commands=[f'hand r to grip {dx} .849 {dz} {yaw} {40+pitch} 0 {length}']
            if i==0:commands.append(f'head to .005 1.14 -.015 {yaw} {pitch-5} 0 {length}')
            self.xr(*commands)
            time.sleep(length*.001+.14)
            d=self.doc()
        if lane==3:
            phase=math.pi/2 if tx>info.x else 1.5*math.pi
            lead=r/speed+.075
            self.wait(lambda a:abs((1.15*(a['time']+lead)-phase+math.pi)%(2*math.pi)-math.pi)<.126,'carriage at turnaround',7)
        return d
    def lane(self,lane,w=1):
        if self.doc()['item']!=w:self.carry(w)
        self.cross(w)
        self.point(lane)
        s=self.fire()
        check(s['lane']==lane and s['last']>0,'Lane',lane,s['last'],s['impact'],s['lastOrigin'],s['lastDirection'])
        return s
    def chet(self):
        self.stow()
        self.ttr('player.MoveTo 00104C79 20 -80 0')
        time.sleep(3.6)
        self.ttr('player.SetAngle Z 190')
        self.xr('head pose 0 1.14 0 100 -8 0','hand r grip pose -.26 1 -.02 92 47 0')
        self.ttr('GSChetRef.ShowBarterMenu')
        time.sleep(1.4)
        check(self.expr('GetActiveMenuMode')==1053 and self.expr('GetMenuTargetRef 1053')=='00104C79','Chet in barter')
    def chooseArrows(self):
        def stick(direction,wait=.13):
            self.xr('stick l '+direction)
            time.sleep(wait)
            self.xr('stick l 0 0')
            time.sleep(.19)
        for i in range(7):
            if self.expr('GetMenuItemFilter 1053 1')==5:break
            stick('1 0')
        check(self.expr('GetMenuItemFilter 1053 1')==5,'Ammo filter')
        for _ in range(4):
            stick('0 -1',2.5)
            if self.expr('(GetSelectedItemRef).GetBaseObject')==self.own(0x817):break
        field=self.own(0x810)
        for i in range(18):
            if self.expr('(GetSelectedItemRef).GetBaseObject')==field:break
            stick('0 1')
        check(self.expr('(GetSelectedItemRef).GetBaseObject')==field,'Field arrows selected',field)
    def pay(self):
        def goods():
            return [int(self.expr(a+'.GetItemCount '+b)) for b in ('FCAarrow','Caps001') for a in ('player','VendorContainerChetREF')]
        before=goods()
        self.step(None,'btn a press 180',delay=.68)
        if self.expr('GetActiveMenuMode')==1016:
            self.step(None,'btn a press 180',delay=.66)
        self.step(None,'btn x press 180',delay=.76)
        after=goods()
        check(after[0]==before[0]+before[1] and after[1]==0 and before[2]>after[2]>=0,'Barter transfer',before,after)
        self.step(None,'btn b press 180',delay=1)
    def buy(self):
        self.chet()
        self.chooseArrows()
        self.pay()
    def volley(self,angles):
        for yaw,pitch in angles:
            if self.doc()['item']!=1:self.carry(1)
            self.cross()
            s=self.step('loaded',f'hand r grip pose .1 .87 -.28 {yaw} {pitch+40} 0',delay=.35)
            self.fire()
            self.step(None,delay=.66)
    def robot(self,which='00167EF1',distance=490,health=0):
        # Disposable vanilla enemy in the flat part of the surveyed exterior.
        # Never use a persistent named character. Commands only affect this clone.
        assert self.root==ROOT and self.session==ROOT/'work/private-playtest'
        assert which in ('00167EF1','0001CF8F','0001CF8A')
        bot=self.expr(f'player.PlaceAtMe {which} 1 {distance} 0')
        assert isinstance(bot,str) and bot.startswith('FF')
        self.ttr(bot+'.SetRestrained 1')
        self.ttr(bot+'.SetAV Aggression 0')
        self.ttr(bot+'.SetAngle Z 180')
        self.ttr(bot+'.StopCombat')
        if health:self.ttr(bot+'.SetAV Health '+str(health))
        self.ttr('PlayerRef.AuxVarSetRef "*_FCQAArchery" '+bot)
        self.ttr(bot+'.SetPos X -65770')
        self.ttr(bot+'.SetPos Y '+str(distance+2170))
        self.ttr(bot+'.SetPos Z 8380')
        time.sleep(.55)
        info=[self.botStat(s) for s in ('GetPos X','GetPos Y','GetPos Z','GetAV Health')]
        check(info[-1]>0 and info[2]>8300,'Target',bot,info)
        return bot
    def botStat(self,stat):
        return self.expr('(player.AuxVarGetRef "*_FCQAArchery").'+stat)
    def rigBot(self):
        return self.expr('player.AuxVarGetRef "*_FCQAArchery"')
    def dispose(self):
        bot=self.rigBot()
        if isinstance(bot,str) and bot.startswith('FF'):
            self.ttr(bot+'.Disable')
            self.ttr('PlayerRef.AuxVarErase "*_FCQAArchery"')
    def loadType(self,kind):
        for i in range(6):
            if self.doc()['ammo']==kind:return
            self.step(None,'btn x press 177',delay=.53)
        raise ValueError(('No',kind))
    def fieldDraw(self,position=.16):
        self.draw()
        self.step('drawing',f'hand r to grip -.023 1.064 {position} 0 40 0 410',delay=.67)
    def fieldCross(self,w):
        self.cross(w)
        self.step('loaded','hand r grip pose .03 .87 -.27 0 37.1 0',delay=.55)
    def hit(self,w,load=0):
        before=self.botStat('GetAV Health')
        hp=self.health()
        if self.doc()['item']!=w:self.carry(w)
        self.loadType(load)
        if WEAPONS[w].bolt:self.fieldCross(w)
        else:self.fieldDraw()
        d=self.doc()
        s=self.fire()
        check(s['created']==d['created']+1 and s['impacts']==d['impacts']+1 and s['count']==d['count']-1,'Consumption',w,load)
        after=self.botStat('GetAV Health')
        source=self.botStat('GetHitWeapon')
        check(source==self.own(0x850+w*4+load) and before>after and self.health()==hp,
            'Target lost health',w,load,round(before-after,3),d['charge'],s['damage'],s['nativePoint'],source)
    def interruption(self):
        if self.doc()['item']!=0:self.carry(0)
        n=self.health()
        for gesture,reset in (('trigger l 1','trigger l 0'),('hand r valid off','hand r valid on'),('hand l valid off','hand l valid on')):
            d=self.draw()
            try:self.step(None,gesture,delay=.54)
            finally:self.step(None,'grip r 0',reset,delay=.55)
            t=self.wait(lambda a:a['tracked'] and a['state']=='ready','ready after '+gesture)
            check(d['released']==t['released'] and d['count']==t['count'] and n==self.health(),'Canceled draw',gesture)
        self.carry(1)
        d=self.cross(1)
        self.step(None,'hand r valid off',delay=.36)
        self.step(None,'trigger r 1','hand r valid on',delay=.6)
        self.step(None,'trigger r 0',delay=.53)
        t=self.wait(lambda a:a['tracked'] and a['state']=='ready','ready after trigger')
        check(d['released']==t['released'] and d['count']==t['count'] and n==self.health(),'No deferred trigger')
    def lineControl(self):
        self.stow()
        self.visit()
        self.carry(1)
        d=self.doc()
        health=self.health()
        check(d['line'] and d['ammo']==4 and d['targets']==15,'Free practice')
        shots=self.count(0x811)
        t=self.lane(0)
        check(self.count(0x811)==shots and t['created']==d['created'],'Blunt, no cost')
        self.loadType(0)
        t=self.lane(0)
        check(self.count(0x811)==shots-1 and t['created']==d['created'],'Paid, no damage')
        self.loadType(4)
        prior=self.count(0x803)
        for lane in [1,2,3,0]:t=self.lane(lane)
        check(t['best']>=t['score']>=48 and t['mask']==15 and t['round']==6,'Completed score',t['score'],t['best'])
        check(self.value('AuxVarGetFlt "_FC.Archery.Nightjar.1"')==1 and self.count(0x803)==max(1,prior),'Unique prize')
        t=self.step('ready','btn x press 1330',delay=1.74)
        check(t['ammo']==4 and not t['round'] and not t['score'] and t['best']>0 and self.health()==health,'Reset preserves best',t['best'])
        self.ttr('player.Setpos X -65770')
        t=self.wait(lambda a: not a['line'] and a['ammo']!=4,'Leaving range')
        check(t['count']==shots-1,'No free ammo off range')
    def mirrored(self):
        assert os.environ.get('FC_ARCHERY_MIRROR')=='1'
        call=self.xr
        def flip(x):
            words=x.split()
            if len(words)>=2 and words[0] in ('hand','grip','trigger') and words[1] in ('l','r'):
                words[1]={'l':'r','r':'l'}[words[1]]
                if words[0]=='hand' and words[2]!='valid':
                    for k in (4,7,9):words[k]=str(-float(words[k]))
            return ' '.join(words)
        self.xr=lambda *commands:call(*(flip(x) for x in commands))
        try:
            health=self.health()
            for w in (0,3,1,2,4):
                s=self.carry(w)
                bolt=WEAPONS[w].bolt
                check(s['hand']==int(not bolt) and s['ammo']==4,'Mirrored side',w)
                if bolt:self.fieldCross(w)
                else:self.draw()
                if w in (0,1):self.take('archery-left-'+str(w))
                t=self.fire()
                check(t['released']==s['released']+1 and t['created']==s['created'] and self.health()==health,'Mirrored release',w,t['last'])
            self.stow()
        finally:self.xr=call
    def boundary(self):
        self.stow()
        self.visit()
        d=self.carry(1)
        self.cross()
        self.ttr('player.setpos X -65770')
        self.wait(lambda s:not s['line'] and s['ammo']==0 and s['state']=='ready','Cancel moving off line')
        self.step(None,'trigger r 1',delay=.35)
        s=self.step('ready','trigger r 0')
        check(d['released']==s['released'] and d['created']==s['created'],'Line exit cannot fire')
        self.ttr('player.setpos X -65420')
        self.wait(lambda s:s['line'] and s['state']=='ready' and s['ammo']==4,'Enter practice')

def run(root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit,*cases):
    game=Session(root,session,pid,ttr,xr,doc,state,expr,core,take,await_play,own,equip,visit)
    for case in cases or ('hipCheck','field'):
        if isinstance(case,str):getattr(game,case)()
        else:getattr(game,case[0])(*case[1:])
