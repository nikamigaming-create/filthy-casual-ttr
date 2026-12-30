"""A person at the pool table. Head and hands only, through the tracked headset and controllers.

Coordinates are the play space in metres: x right, y up, z back.
"""
import configparser
import os
import math
import time
from dataclasses import dataclass

import numpy as np

import pool_table

CUE='00004346'
WHITE_REF=0x920             # The balls are sixteen references in a row, the white first.
FIRST_BALL_ITEM=8           # Where they start in the equipment list.
METRES_PER_UNIT=1/70
EYES_ABOVE_FEET=56.57       # From the cloth's ball height down to the feet, in units.

FEET_BEHIND_WHITE=68        # Units, or further when the table is in the way.
FEET_FROM_TABLE=10
EYES_BEHIND_WHITE=.75      # Halfway between what the two arms can reach.
EYES_LEFT_OF_LINE=.04
EYES_ABOVE_WHITE=.25
SIDE_ON=20                  # Degrees the body turns so the bridge arm is not at full stretch.

TIP_BEHIND_WHITE=.09
BRIDGES_BEHIND_WHITE=(.50,.36,.24,.62)     # Best first.
CUE_SLOPE=.088              # The butt has to clear the rail.

# Hands at rest, from the eyes: right, up, back in metres, then yaw, pitch, roll. They turn with the body.
HANDS_AT_REST={'r':((.30,-.64,-.20),(0,54,12)),'l':((-.23,-.59,-.25),(0,40,-12))}
WRISTS_ON_CUE={'r':(0,-38,12),'l':(0,40,-12)}         # The right one points the cue ahead.
CUE_AT_EASE={'r':(.26,-.34,-.12),'l':(-.23,-.50,-.18)}      # Clear of the cloth, clear of the face.
CUE_AT_EASE_WRISTS={'r':(0,-22,12),'l':(0,40,-12)}
ARM=.80                     # Metres from the eyes to the furthest a hand gets.
LONGEST_CORRECTION=.30      # Metres in one go.

BESIDE_LINE=.003            # Metres either hand may be beside the shot line. Across the cue that is a fifth of a degree.
TIP_ROOM=.03                # Metres the tip may be above or below its place,
TIP_SHORT=.12               # metres it may hang back from it. A longer stroke makes up for that.
TIP_CLOSE=.06               # and metres it may be ahead. It still has to be clear of the white.
AIMING=1                    # The mod's own word for a planted bridge on the line.


class CannotReach(Exception):
    """This shot cannot be played from here. Try another."""


def unit(vector):
    length=np.linalg.norm(vector)
    if not length>1e-6:raise CannotReach(f'{vector} points nowhere')
    return vector/length


def level(vector):
    return unit(np.array([vector[0],0.,vector[2]]))


def heading(vector):
    """Yaw in degrees of a direction in the play space."""
    return math.degrees(math.atan2(-vector[0],-vector[2]))


def about(yaw,vector):
    """A direction in the body's frame, turned with the body."""
    c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
    x,y,z=vector
    return np.array([c*x+s*z,y,c*z-s*x])


def at_most(vector,longest):
    return vector*min(1,longest/max(1e-9,np.linalg.norm(vector)))


def numbers(*values):
    return ' '.join(f'{v:.4f}' for v in values)


@dataclass
class Cue:
    tip: np.ndarray
    rear: np.ndarray
    bridge: np.ndarray
    phase: int
    sequence: int=0
    pose: str=''
    acquired: bool=False
    qpc: int=0

    @property
    def axis(self):return unit(self.tip-self.rear)

    @property
    def length(self):return float(np.linalg.norm(self.tip-self.rear))


class PoolPerson:
    def __init__(self,scene):
        self.q=scene
        self.white_ref=WHITE_REF
        self.tip_gap=TIP_BEHIND_WHITE
        self.eyes_behind=EYES_BEHIND_WHITE
        self.bridge_order=None
        self.intended=False

    # ---- What they see ----

    def read(self,name,key):
        """The game rewrites these files every frame. Never act on half of one."""
        for _ in range(60):
            values=self.q.state(name) or {}
            if key in values:return values
            time.sleep(.03)
        raise RuntimeError(f'{name} never showed {key}')

    def cue(self):
        c=self.read('pool-weapon.json','tip')
        return Cue(*(np.array(c[k]) for k in ('tip','rearSocket','bridgeSocket')),c['stancePhase'],
                   c.get('pairedSequence',0),c.get('poseState',''),c.get('bridgeLatched',False),c.get('pairedQpc',0))

    def table(self):
        """The table's axes and centre: rows of world units, rows of play space metres."""
        t=self.read('pool-equipment.json','tableTracking')
        return np.array(t['tableWorld']),np.array(t['tableTracking'])

    def white(self):
        item=self.read('pool-equipment.json','items')['items'][FIRST_BALL_ITEM]
        if int(item['ref'])&0xffffff!=self.white_ref or not item['valid']:raise RuntimeError('The white is not on the table')
        return np.array(item['world']),np.array(item['tracking'])

    def guide(self):
        """The mod's own aiming line, which only shows for a proper stance."""
        return self.q.state('pool-planner.json') or {'visible':0,'reason':'never drawn'}

    # ---- How they move ----

    def hand(self,side):
        h=self.q.state()['handR' if side=='r' else 'handL']
        return np.array(h['pos']),h['ypr']

    def glide(self,ms,**to):
        """Move one or both grips, keeping the wrists as they are. to: r=position, l=position."""
        eyes=np.array(self.q.state()['head']['pos'])
        to={side:eyes+at_most(at-eyes,ARM) for side,at in to.items()}
        self.q.xr(*(f'hand {side} to grip {numbers(*at,*self.hand(side)[1])} {ms}' for side,at in to.items()))
        time.sleep(ms/1000)

    def move_hands(self,ms,**to):
        """The same, and wait for the cue to follow."""
        self.glide(ms,**to)
        self.wait_until_still()

    def wait_until_still(self):
        """The cue follows the hands a few frames late. Judge it only once it has caught up."""
        before=self.cue()
        looks_alike=0
        for _ in range(20):
            time.sleep(.08)
            now=self.cue()
            if now.sequence and before.sequence==now.sequence:continue
            moved=max(np.linalg.norm(now.rear-before.rear),np.linalg.norm(now.bridge-before.bridge))
            looks_alike=looks_alike+1 if moved<.002 else 0
            if looks_alike==3:return
            before=now

    def place_hands(self,ms,yaw,wrists,**to):
        """Put both hands somewhere, wrists turned with the body."""
        turned={side:(yaw+wrists[side][0],*wrists[side][1:]) for side in to}
        self.q.xr(*(f'hand {side} to grip {numbers(*at,*turned[side])} {ms}' for side,at in to.items()))
        time.sleep(ms/1000+.1)

    def hands_at_rest(self,yaw,ms=500):
        eyes=np.array(self.q.state()['head']['pos'])
        wrists={side:turn for side,(_,turn) in HANDS_AT_REST.items()}
        self.place_hands(ms,yaw,wrists,**{side:eyes+about(yaw,where) for side,(where,_) in HANDS_AT_REST.items()})

    def lift(self):
        """The game raises a seated player to standing height. Things on the table are measured after that."""
        grip=self.read('pool-equipment.json','nativeGrips')['nativeGrips'][0]['tracking']
        return np.array([0,grip[1]-self.hand('l')[0][1],0])

    def places_on_cue(self,aim,bridge_behind=BRIDGES_BEHIND_WHITE[0]):
        """Where each hand belongs for a cue that lies behind the white."""
        _,white=self.white()
        return {'r':white-aim*(self.tip_gap+self.cue().length),'l':white-aim*bridge_behind}

    def look(self,at,yaw,pitch,ms):
        self.q.xr(f'head to {numbers(*at)} {yaw:.1f} {pitch:.1f} 0 {ms}')
        time.sleep(ms/1000)

    def relax(self):
        # Both triggers need to be released in a frame the game processed
        # before withdrawing either hand. A simulator ack alone is too early.
        before=self.q.state()['frame']
        self.q.xr('trigger l 0','trigger r 0')
        until=time.monotonic()+3
        while time.monotonic()<until:
            status=self.q.state('pool-weapon.json') or {}
            if (self.q.state()['frame']>=before+4 and status and
                not status.get('stancePhase') and not status.get('bridgeLatched')):break
            time.sleep(.04)
        else:raise RuntimeError('No safe release before withdrawing hands')
        self.hands_at_rest(self.q.state()['head']['ypr'][0])

    def sweep_cue(self):
        """Wave the cue across whatever stands in front, low to high."""
        eyes=np.array(self.q.state()['head']['pos'])
        yaw=self.q.state()['head']['ypr'][0]
        for height in (-1.0,-.75,-.55,-.35,-.15):
            for side,ms in ((-.45,250),(.45,250)):
                self.place_hands(ms,yaw+(40 if side<0 else -40),{'r':(0,-10,0)},r=eyes+about(yaw,(side,height,-.45)))

    def draw_cue(self):
        q=self.q
        def ready():
            data=q.state('pool-weapon.json') or {}
            return data.get('drawn') and data.get('equipped') and 'tip' in data
        if ready() and q.expr('player.IsWeaponOut') and q.expr('player.GetEquippedObject 5')==CUE:
            self.seen_cue=True
            return
        if not q.expr('player.GetItemCount '+CUE):
            if getattr(self,'seen_cue',False):raise RuntimeError('Lost cue during play')
            print('QA cue supplied at setup',flush=True)
            q.go(f'player.AddItem {CUE} 1 1')
        from pool_posture import rest_for_draw
        rest_for_draw(q)
        self.shoulder=(q.root/'work/package-qa/live.json').exists() and not (
                q.root/'work/package-qa/mods/FC Private Playtest/NVSE/Plugins/FilthyField/WeaponWheel.ini').is_file()
        if self.shoulder:
            # Saloon Nine is independently selectable. Without the optional
            # wheel, equip through the native game during test setup.
            if q.expr('player.GetEquippedObject 5')!=CUE:
                q.go('player.EquipItem '+CUE+' 0 1')
                time.sleep(.85)
            # The equipped weapon stays stowed until drawn from the
            # shoulder. Keep grip held for the whole shot. Releasing it in
            # the air drops the cue in TTWVR 1.3.1.
            q.xr('hand r to grip .20 .95 .15 0 0 0 570')
            time.sleep(.78)
            q.xr('grip r 1')
            time.sleep(.7)
            q.xr('hand r to grip .27 .90 -.30 0 23 0 590')
            time.sleep(.8)
        else:
            q.command('sc_weapons')
            q.command('sc_pick '+CUE)
        for _ in range(60):
            if ready() and q.expr('player.GetEquippedObject 5')==CUE:
                self.seen_cue=True
                return
            time.sleep(.1)
        raise RuntimeError(('No visible equipped cue',q.expr('player.GetEquippedObject 5'),q.state('pool-weapon.json')))

    # ---- Getting down on a shot ----

    def address(self,match,shot):
        """Walk to the shot, lean in, plant the bridge and lay the cue on the line."""
        course=np.array(pool_table.direction(match['balls'][0][:2],shot.arrive))
        self.walk_behind(match,course)
        status=self.q.state('pool-weapon.json') or {}
        if not status.get('drawn') or not status.get('equipped') or 'tip' not in status:
            self.draw_cue()
        self.lean_in(course)
        aim=self.aim_in_play_space(course)
        self.take_bridge(aim,self.bridge_spots(match['balls'][0][:2],course))
        if self.read('pool-match-state.json','shots')['shots']!=match['shots']:
            raise RuntimeError('Match advanced while addressing the ball')
        # The guide publishes after the solved grip. Require it to appear,
        # allowing one short render hiccup before abandoning an approach.
        deadline=time.monotonic()+1.3
        while not self.guide().get('visible'):
            if time.monotonic()>=deadline:
                raise CannotReach('no aiming line: '+str(self.guide().get('reason')))
            time.sleep(.035)

    def walk_behind(self,match,course):
        """Feet back from the white and clear of the rail, a little left of the line."""
        world_axes,_=self.table()
        white,_=self.white()
        forward=course@world_axes[:2]
        footstep=pool_table.standing_offset(match['balls'][0][:2],course,FEET_BEHIND_WHITE,FEET_FROM_TABLE,
                                                self.eyes_behind/METRES_PER_UNIT,EYES_LEFT_OF_LINE/METRES_PER_UNIT)
        feet=white[:2]+np.array(footstep)@world_axes[:2,:2]
        # Leave the equipped cue in the rear hand while moving to the shot.
        self.q.xr('trigger l 0','trigger r 0','head to 0 1.2 0 0 -25 0 700')
        # All three at once. One after another leads through the table, and it crushes them.
        self.q.go(f'player.SetPosEx {numbers(*feet,white[2]-EYES_ABOVE_FEET)}',
                  f'player.SetAngle Z {math.degrees(math.atan2(forward[0],forward[1]))%360:.2f}')
        time.sleep(1.8)

    def aim_in_play_space(self,course):
        _,axes=self.table()
        flat=level(course@axes[:2])
        return unit(flat-np.array([0,CUE_SLOPE,0]))

    def lean_in(self,course):
        """Eyes over the cue, left shoulder turned in. The body follows the head, so look again after moving."""
        self.wait_until_still()
        previous=math.inf
        for attempt in range(7):
            lift=self.lift()
            aim=level(self.aim_in_play_space(course))
            right=np.array([-aim[2],0,aim[0]])
            _,white=self.white()
            eyes=white-aim*self.eyes_behind-right*EYES_LEFT_OF_LINE+np.array([0,getattr(self,'above_white',EYES_ABOVE_WHITE),0])-lift
            head=np.array(self.q.state()['head']['pos'])
            distance=float(np.linalg.norm(eyes-head))
            if distance<.02:return
            # When the game stops the body at the rail, the tracked table
            # can follow the attempted lean. The player can still set up from
            # farther back if the bridge and full backswing are within reach.
            past_limit=np.linalg.norm(eyes[[0,2]])>1.25
            if attempt and (past_limit or distance>previous-.008 or attempt==6):
                scene_head=head+lift
                delta=white-scene_head
                rear=white-self.aim_in_play_space(course)*(self.tip_gap+self.cue().length+.125)
                front=white-self.aim_in_play_space(course)*.50
                gap=float(delta@aim)
                side=float(delta@right)
                if (.68<=gap<=1.04 and abs(side)<.22 and .10<-delta[1]<.46
                        and max(np.linalg.norm(at-scene_head) for at in (rear,front))<=ARM):
                    print('STANDING BACK',round(gap,3),'beside',round(side,3),flush=True)
                    return
            previous=distance
            if past_limit:
                raise CannotReach('table moved out of reach, recheck position')
            from pool_posture import approach
            turn=heading(aim)-getattr(self,'side_on',SIDE_ON)
            approach(self.q,eyes,turn,-23,max(750,round(350+900*min(1,distance))))
            self.wait_until_still()
        if distance<.05:return
        raise CannotReach(f'still {distance*100:.0f} cm from where the eyes belong')

    def bridge_spots(self,white,course):
        """How far behind the white the hand can go. Spots inside the rail come last."""
        if self.bridge_order:return self.bridge_order
        return sorted(BRIDGES_BEHIND_WHITE,key=lambda behind:not pool_table.hand_fits(white,-course,behind/METRES_PER_UNIT))

    def take_bridge(self,aim,spots):
        """A ball can still be in the way of one spot. Then try the next."""
        blocked=None
        for bridge_behind in spots:
            self.q.xr('trigger l 0')
            try:
                self.lay_cue(aim,bridge_behind)
                self.squeeze_bridge()
                return self.bring_on_line(aim,BESIDE_LINE)
            except CannotReach as why:
                blocked=why
                current=self.q.state('pool-match-state.json')
                my_turn=current.get('linkSeat',0)-1 if current and current.get('linkSeat') else 0
                if current and (current.get('moving') or current.get('turn')!=my_turn):
                    raise RuntimeError('Match advanced while planting the bridge')
                if not self.q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):
                    raise RuntimeError('Table closed while planting the bridge')
        raise blocked

    def lay_cue(self,aim,bridge_behind):
        """Both hands to about the right place. The loose cue still bumps into the rail, so no closer than that."""
        lift=self.lift()
        head=np.array(self.q.state()['head']['pos'])
        targets={side:head+at_most(at-lift-head,ARM) for side,at in self.places_on_cue(aim,bridge_behind).items()}
        self.place_hands(900,heading(aim),WRISTS_ON_CUE,**targets)
        self.wait_until_still()

    def squeeze_bridge(self):
        # Press only after a fresh, plantable cue pose. A held trigger
        # belonging to the stock controls must not be stolen by pool.
        first=self.cue().sequence
        end=time.perf_counter()+.85
        while time.perf_counter()<end:
            state=self.q.state('pool-weapon.json') or {}
            if (state.get('pairedSequence',0)>first and state.get('poseState')=='paired' and
                    state.get('stanceReady') and state.get('stancePhase')==0):break
            time.sleep(.04)
        else:raise CannotReach('no supported bridge on a fresh controller pose')
        self.q.xr('trigger l .98' if self.assisted() else 'trigger l .50')
        deadline=time.perf_counter()+3
        while time.perf_counter()<deadline:
            time.sleep(.055)
            view=self.cue()
            if view.phase==AIMING and view.sequence!=first and view.acquired and view.pose=='paired':break
        else:
            state=self.q.state('pool-weapon.json') or {}
            why={k:state.get(k) for k in ('poseState','stanceReady','stancePhase','bridgeLatched','bridgeDistance','pairedSequence','equipped','drawn')}
            raise CannotReach(f'the bridge would not hold, {why}')
        self.wait_until_still()

    def bring_on_line(self,aim,tolerance):
        """Slide the bridge hand sideways onto the shot line, and aim the cue over it at the white with the back hand.

        The bridge hand rests on something. Its height is what it is, so the back hand goes up or down instead.
        """
        right=unit(np.array([-aim[2],0,aim[0]]))
        nearest,looks_without_gain=math.inf,0
        while looks_without_gain<3:
            cue=self.cue()
            if cue.phase!=AIMING:raise CannotReach('the bridge slipped')
            _,white=self.white()
            # At the rail the planted bridge may sit much higher than the
            # estimated wrist height. Sight through the *centre* of the
            # white from the measured bridge. A nominal slope here can send
            # the shaft into the wood a hand's width before contact.
            # When the rail constrains a wrist, the solved palm can be off
            # the calibrated cue line. Sight the visible shaft where it passes
            # the glove and check the actual palm gap independently below.
            station=cue.rear+cue.axis*float((cue.bridge-cue.rear)@cue.axis)
            aside=right*float((white-station)@right)
            bridge_to_ball=white-(station+aside)
            if float(bridge_to_ball@aim)<self.tip_gap+.02:
                raise CannotReach('the front hand would be ahead of the tip')
            elevation=unit(bridge_to_ball)
            tip=white-elevation*self.tip_gap
            rear=tip-elevation*cue.length
            center_error=float(np.linalg.norm(np.cross(white-cue.tip,cue.axis)))
            off=[float(np.linalg.norm(miss)) for miss in (aside,right*float((rear-cue.rear)@right),tip-cue.tip)]
            short=float((tip-cue.tip)@aim)
            if getattr(self,'aim_log',None):
                self.aim_log(dict(sequence=cue.sequence,
                    forward=round(float((white-cue.bridge)@aim),4),
                    missMm=round(1000*center_error,2),
                    sideMm=round(1000*float((white-cue.tip)@right),2),
                    bridgeMm=round(1000*float(aside@right),2),
                    handGapMm=round(1000*math.dist(station,cue.bridge),2),
                    rearMm=round(1000*off[1],2),
                    tipMm=round(1000*off[2],2), shortMm=round(1000*short,2),
                    axis=cue.axis.round(4).tolist()))
            if (max(off[:2])<tolerance and center_error<.012 and
                    abs((tip-cue.tip)[1])<TIP_ROOM and -TIP_CLOSE<short<TIP_SHORT):
                if math.dist(station,cue.bridge)>.032:raise CannotReach("Clear the rail and replant the front hand")
                return
            looks_without_gain=0 if max(off)<nearest-.002 else looks_without_gain+1
            nearest=min(nearest,max(off))
            adjust=.8*at_most(rear-cue.rear,LONGEST_CORRECTION)
            # A solved wrist may lag the controller at the rail. Do not drive
            # the grip through the white while correcting the angle. Keep
            # clearance for the player's actual backswing and pace test.
            room=max(0.,float((white-cue.tip)@cue.axis)-.085)
            adjust-=cue.axis*max(0.,float(adjust@cue.axis)-room)
            self.move_hands(310,l=self.hand('l')[0]+.8*at_most(aside,LONGEST_CORRECTION),r=self.hand('r')[0]+adjust)
        raise CannotReach('bridge {:.1f} cm and stroking hand {:.1f} cm beside the line, tip {:.0f} cm off'.format(*(100*far for far in off))
                          +f', {100*(tip-cue.tip)[1]:.0f} of them up and {100*short:.0f} ahead, slope {cue.axis[1]:.2f}')

    # ---- Playing it ----

    def play(self,match,shot):
        """A look at the pocket, back to the white, practice strokes, one last check of the line, then the shot."""
        q=self.q
        course=np.array(pool_table.direction(match['balls'][0][:2],shot.arrive))
        aim=self.aim_in_play_space(course)
        head=q.state()['head']
        eyes,yaw,pitch=np.array(head['pos']),head['ypr'][0],head['ypr'][1]
        to_pocket=self.turn_to(shot.pocket,eyes,yaw)
        up=lambda lift:eyes+np.array([0,lift,0])

        easy=self.assisted()
        if not easy:
            self.lock(match)
            if getattr(self,'sight_log',None):
                from shot_sight import frame
                frame(self,match['shots']+1,self.sight_log)
                head=q.state()['head']
                eyes,yaw,pitch=np.array(head['pos']),*head['ypr'][:2]
        if easy or getattr(self,'natural',False):q.xr('human on')
        # Look to the pocket with the grip held still. The gaze can span
        # most of a quadrant. Allow time for the turn in both directions.
        from pool_posture import glance_ms
        glance=glance_ms(.75*to_pocket,13)
        self.look(up(.012),yaw+.75*to_pocket,pitch+13,glance)
        time.sleep(.4)
        self.look(eyes,yaw,pitch,glance)
        self.practice_strokes(easy)
        if easy:
            self.bring_on_line(aim,2*BESIDE_LINE)
            self.intended=True
            self.release(match['shots'])
        else:self.stroke(match)
        self.look(up(.03),yaw+.35*to_pocket,pitch+9,glance_ms(.35*to_pocket,9))
        self.look(up(.05),yaw+.8*to_pocket,pitch+12,max(900,glance_ms(.45*to_pocket,3)))
        time.sleep(1)
        self.stand_up(eyes,yaw+.6*to_pocket)
        q.xr('human off')

    def stand_up(self,eyes,yaw):
        """Off the cloth, cue in the right hand, eyes still on the balls."""
        standing=eyes+about(yaw,(0,.24,.16))
        self.q.xr('trigger l 0',f'head to {numbers(*standing)} {yaw:.1f} -20 0 1100')
        self.place_hands(1100,yaw,CUE_AT_EASE_WRISTS,**{side:standing+about(yaw,where) for side,where in CUE_AT_EASE.items()})

    def turn_to(self,pocket,eyes,yaw):
        """How far the head turns to see the pocket, as far as a neck goes."""
        if not pocket:return 0
        _,axes=self.table()
        at=np.array([*pool_table.to_table(pocket),1])@axes
        return max(-38,min(38,(heading(at-eyes)-yaw+540)%360-180))

    def assisted(self):
        options=configparser.ConfigParser()
        options.read(self.q.session/'playtest.ini.pool.ini')
        return options.getboolean('Pool','EasyShot',fallback=False)

    def practice_strokes(self,easy=True):
        start,_=self.hand('r')
        axis=self.cue().axis
        # Real strokes must stop short of the white during practice.
        for along,ms in ((-.075,430),(.035 if easy else -.015,360),(-.085,470),(.030 if easy else -.01,380),(0,300)):
            self.glide(ms,r=start+along*axis)

    def lock(self,match):
        """Choose the line while still, before the practice swings."""
        if self.read('pool-match-state.json','shots')['shots']!=match['shots']:
            raise RuntimeError('Shot before lock')
        if self.cue().phase!=AIMING:raise CannotReach('bridge slipped before locking')
        self.q.xr('trigger l .98' if os.getenv('FC_QA_FRONT')=='1' else 'click r press 190')
        deadline=time.perf_counter()+1.35
        time.sleep(.35)
        while True:
            cue=self.cue()
            if cue.phase==2 and cue.pose=='paired':return
            if time.perf_counter()>=deadline:
                raise CannotReach(f'lock lost phase {cue.phase}, pose {cue.pose}, paired {cue.sequence}')
            time.sleep(.04)

    def stroke(self,match):
        start,_=self.hand('r')
        cue=self.cue()
        if cue.phase!=2:raise CannotReach('lost the line during the practice swings')
        delta=self.white()[1]-cue.tip
        gap=float(delta@cue.axis)
        miss=float(np.linalg.norm(delta-cue.axis*gap))
        if gap<.045 or gap>.245 or miss>.041:raise CannotReach(f'contact margin gap {gap:.3f} side {miss:.3f}')
        self.move_hands(430,r=start-cue.axis*.125)
        draw=self.cue()
        if draw.phase!=2:raise CannotReach('lost lock on the backswing')
        if self.read('pool-match-state.json','shots')['shots']!=match['shots']:
            raise RuntimeError('Unexpected shot before the swing')
        duration=round(1000*(gap+.125+.07)/(1.72 if match['shots']==0 else 1.38))
        print('STROKE',match['shots'],'ms',duration,'gap',round(gap,4),'miss',round(miss,4),flush=True)
        self.intended=True
        self.glide(duration,r=start+cue.axis*(gap+.07))
        end=time.monotonic()+2.8
        while time.monotonic()<end:
            if self.read('pool-match-state.json','shots')['shots']>match['shots']:return
            time.sleep(.05)
        raise CannotReach('forward stroke missed the white')

    def release(self,shots_before):
        """Squeeze to set the pace, let go to shoot."""
        self.q.xr('trigger r .77')
        time.sleep(.63)
        self.q.xr('trigger r 0')
        for _ in range(40):
            if self.read('pool-match-state.json','shots')['shots']>shots_before:return
            time.sleep(.05)
        cue=self.cue()
        white=self.read('pool-match-state.json','balls')['balls'][0][:2]
        raise CannotReach(f'the cue missed the white at {[round(v) for v in white]}, phase {cue.phase}, slope {cue.axis[1]:.3f}, tip {(cue.tip-self.white()[1]).round(3)} from it')
