"""Filming with actual controller poses, no score or impact injection."""
from pathlib import Path
import os,sys,time,json,math
import waste_film as camera
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from archery.spec import LANES,WEAPONS

def capture(q,name):
    prev=(camera.WORK,camera.BIN)
    camera.WORK=q.root/'work/archery'
    camera.BIN=camera.WORK/'shots'
    try:Director(q).film(name)
    finally:camera.WORK,camera.BIN=prev

class Director:
    def __init__(self,q):
        self.q=q
        self.xr=q.xr
        self.doc=q.doc
        self.wait=q.wait
    def beat(self,delay,*lines):
        self.xr(*lines)
        if delay:time.sleep(delay)
    def shot(self,name,duration,fn):
        camera.shot(self.q,name,duration,fn,rate=24,sound=name not in ('counter','embedded','range','sign','tally','shelf','hero'))

    def first(self,night):
        self.q.carry(3 if night else 0)
        self.beat(1,'head pose 0 1.14 0 -8 -24 -4','hand l grip pose -.195 .85 -.49 12 31 -14',
             'hand r grip pose .345 .78 -.275 4 39 1','grip r 0')
        def action():
            self.beat(.72,'head to .016 1.12 -.025 -26 -48 -7 860','hand l to grip -.18 .84 -.52 7 41 -9 1100',
                       'hand r to grip .32 .54 -.046 0 43 0 695')
            self.beat(.21,'grip r 1')
            self.wait(lambda d:d['state']=='arrow','reach',1)
            self.beat(.64,'head to .02 1.129 -.022 -10 -24 -3 815',
                'hand l to grip .01 1 -.62 0 40 0 831',
                'hand r to grip .184 .86 -.232 6 31 -3 622')
            self.beat(.68,'hand r to grip -.025 1.03 -.29 0 40 0 612','head to 0 1.14 0 1.1 -12 0 770')
            self.wait(lambda d:d['state']=='drawing','nock',1)
            self.beat(1.21,'hand r to grip -.046 1.015 .05 0 40 0 1110' if night else 'hand r to grip -.051 1.0325 .05 0 40 0 1110','head to 0 1.14 0 0 -6 0 1150')
            self.wait(lambda d:d['charge']>.5,'draw',1)
            self.beat(.59,'head to 0 1.14 -.008 -.3 -5 .6 600')
            s=self.q.fire()
            if s['last']<=0:raise RuntimeError(('bad grouping',s))
            self.beat(1.21,'hand l to grip -.248 .77 -.445 -14 25 -33 1140',
                         'hand r to grip .264 .83 -.185 5 26 8 950',
                         'head to -.025 1.131 -.04 -6 -8 -1 1300')
        self.shot('night' if night else 'bow',7,action)


    def cross(self,w):
        self.q.carry(w)
        self.beat(.8,'head pose 0 1.14 0 0 -19 -3',
                  'hand l grip pose -.27 .78 -.4 0 40 0','hand r grip pose .135 .786 -.307 -21 28 18')
        def action():
            self.beat(.89,'hand r to grip .02 .87 -.13 0 40 0 840',
                'hand l to grip .015 .945 -.61 0 40 0 820','head to 0 1.14 0 1 -27 0 910')
            self.q.step('pulling','grip l 1')
            self.q.step('latched','hand l to grip .015 .935 -.074 0 40 0 774',delay=.82)
            self.beat(.88,'grip l 0','hand l to grip -.265 .56 -.09 0 40 0 790',
                      'head to -.01 1.12 0 21 -42 3 830')
            self.q.step('bolt','grip l 1')
            self.beat(.48,'hand l to grip -.205 .83 -.312 0 34 -12 450',
                      'head to 0 1.14 0 0 -25 0 990')
            self.q.step('loaded','hand l to grip .015 .94 -.242 0 40 0 542',delay=.63)
            self.beat(.53,'grip l 0','hand l to grip -.265 .69 -.328 0 40 -8 460')
            self.beat(1.28,'head to .021 1.132 -.024 0 -6 0 1130',
                    'hand r to grip .05 .843 -.27 .55 40.36 0 1040')
            self.beat(.41,'head to .024 1.13 -.031 -.6 -5 0 435')
            s=self.q.fire()
            if s['last']<=0:raise RuntimeError(('crossbow impact',s))
            self.beat(1.34,'hand r to grip .221 .782 -.32 -25 22 27 1250','head to .019 1.141 -.018 -7 -14 -6 1310')
        self.shot(WEAPONS[w].key,9,action)


    def clip_detail(self):
        self.q.stow()
        self.beat(.63,'hand l grip pose -.24 .57 -.13 0 36 0','hand r grip pose .235 .55 -.19 0 39 0',
                  'head pose 0 1.14 0 13 -8 -4')
        def score():
            self.beat(1.83,'head to 0 1.13 -.034 57 -8 0 1780')
            self.beat(1.66,'head to -.155 1.11 -.20 59 -6 0 1670')
        self.shot('counter',4,score)
        self.q.ttr('player.SetPos X -65361')
        self.q.ttr('player.SetPos Y 2514')
        self.beat(1.4,'head pose .17 1.155 .08 29 -10 -6')
        def detail():
            self.beat(2.61,'head to -.235 1.057 -.25 39 -8 0 2590')
            self.beat(1.62,'head to -.39 1.064 -.34 35 -9 4 1550')
        self.shot('embedded',5,detail)
        self.q.visit()


    def distance(self,lane,w,name):
        if self.doc()['item']!=w:self.q.carry(w)
        self.q.cross(w)
        self.beat(.72,'hand r to grip .156 .802 -.315 -11 34 14 630','head to 0 1.14 0 -2 -14 -3 670')
        def action():
            self.q.point(lane)
            s=self.q.fire()
            if s['lane']!=lane or not s['last']:raise RuntimeError(('lane',lane,s))
            self.beat(1.24,'hand r to grip .302 .71 -.273 -21 16 32 1140')
        self.shot(name,10 if lane==3 else 4,action)
    def clip_long(self):self.distance(2,2,'far')
    def clip_run(self):self.distance(3,4,'runner')
    def clip_mid(self):self.distance(1,1,'middle')
    def clip_near(self):self.distance(0,1,'near')

    def clip_tally(self):
        self.q.stow()
        self.beat(.6,'head pose 0 1.14 0 18 -8 -3','hand l grip pose -.24 .57 -.13 0 36 0','hand r grip pose .235 .55 -.19 0 39 0')
        def action():
            self.beat(1.65,'head to -.08 1.13 -.07 58 -7 0 1570')
            self.beat(2.2,'head to -.285 1.06 -.294 57 -7 0 1980')
        self.shot('tally',4,action)

    def clip_shelf(self):
        self.q.chet()
        self.q.chooseArrows()
        self.clip_checkout()

    def clip_checkout(self):
        self.beat(.55,'head to 0 1.14 0 99 -9 0 490')
        def action():
            self.beat(.92,'head to .003 1.135 -.015 99 -8 0 920')
            self.q.pay()
        self.shot('shelf',8,action)

    def clip_hero(self):
        self.q.stow()
        self.q.visit()
        self.q.ttr('set gamehour to 17.7')
        self.q.carry(3)
        self.beat(1.1,'hand l grip pose -.186 .80 -.51 16 26 -60',
                       'hand r grip pose .32 .54 -.16 0 36 0',
                       'head pose 0 1.14 0 -18 -21 4')
        def action():
            self.beat(1.86,'head to .035 1.138 -.025 0 -5 -2 2100',
                      'hand l to grip -.092 .928 -.525 -22 36 -54 1880')
            self.beat(1.6,'head to .016 1.147 -.01 10 5 -2 1510',
                      'hand l to grip -.245 .725 -.44 -39 24 -15 1475')
        self.shot('hero',4,action)

    def clip_fire(self):
        q=self.q
        if q.doc()['item']!=0:q.carry(0)
        q.loadType(1)
        before=q.botStat('GetAV Health')
        self.beat(.62,'hand l grip pose -.196 .84 -.519 11 32 -18',
            'hand r grip pose .32 .54 -.06 0 40 0','head pose 0 1.14 0 -17 -24 -3','grip r 0')
        def action():
            self.beat(.3,'grip r 1')
            self.beat(.72,'hand r to grip .126 .921 -.261 6 35 -3 681',
                  'hand l to grip .01 1 -.62 0 40 0 726','head to 0 1.14 0 .3 -8 0 882')
            self.q.step('drawing','hand r to grip -.025 1.03 -.29 0 40 0 532',delay=.63)
            self.q.step('drawing','hand r to grip -.023 1.064 .16 0 40 0 1021',delay=1.23)
            self.beat(.62,'head to .012 1.14 -.03 .3 -4 -.2 605')
            s=self.q.fire()
            self.beat(1.5,'hand l to grip -.252 .78 -.442 -18 20 -24 670','hand r to grip .31 .75 -.256 0 40 0 670',
              'head to .038 1.131 -.091 .65 -5 2 1280')
        self.shot('fire',6,action)
        if q.botStat('GetAV Health')>=before or q.botStat('GetHitWeapon')!=q.own(0x851):raise RuntimeError('Ashfall did not connect')

    def clip_emp(self):
        q=self.q
        q.carry(4)
        q.loadType(2)
        before=q.botStat('GetAV Health')
        q.cross(4)
        self.beat(.64,'hand r grip pose .174 .749 -.385 -9 17 24','head pose 0 1.14 0 -9 -22 -5')
        def action():
            self.beat(1.39,'head to .023 1.136 -.014 .2 -5 0 1150','hand r to grip .03 .87 -.27 0 37.1 0 1248')
            self.beat(.51,'head to .032 1.13 -.037 0 -4 0 636')
            q.fire()
            self.beat(1.35,'hand r to grip .219 .704 -.328 -12 25 14 939',
                      'head to .013 1.143 -.036 -1 -6 1.2 1141')
        self.shot('emp',4,action)
        if q.botStat('GetAV Health')>=before or q.botStat('GetHitWeapon')!=q.own(0x862):raise RuntimeError('Bluewire did not connect')

    def clip_bison(self):
        q=self.q
        if q.doc()['item']!=2:q.carry(2)
        q.loadType(0)
        q.cross(2)
        self.beat(.73,'hand r grip pose .195 .724 -.299 -19 21 -21','head pose 0 1.14 0 -11 -18 -3')
        def action():
            self.beat(1.26,'head to .022 1.129 -.021 .3 -5 .6 1145','hand r to grip .03 .87 -.27 0 37.1 0 1156')
            self.beat(.44,'head to .026 1.13 -.034 .4 -4 0 560')
            q.fire()
            self.beat(2.29,'hand r to grip .288 .653 -.377 -26 19 37 1157',
                      'head to .018 1.145 -.06 0 -8 1.2 1751')
        self.shot('finisher',5,action)
        if not q.botStat('GetDead') or q.botStat('GetHitWeapon')!=q.own(0x858):raise RuntimeError('Final hit not confirmed')

    def film(self,name):
        if name.startswith('clip_'):return getattr(self,name)()
        if name in ('bow','night'):return self.first(name=='night')
        if name in ('switchback','bison','copperhead'):return self.cross({'switchback':1,'bison':2,'copperhead':4}[name])
        raise ValueError(name)
