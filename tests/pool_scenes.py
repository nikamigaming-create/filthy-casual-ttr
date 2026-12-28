"""Scenes at the saloon's pool table.

    picture pool_game eight     a whole game against Sunny, played by hand
    picture pool_lean           can a person lean out over the cloth?
    picture pool_long_think     stand over a shot for two minutes, then open the Pip-Boy
    picture pool_bump           the cue brushes Sunny in the middle of a game; she must not mind
    picture pool_walk_out       leave in the middle of a game; the wheel and Pip-Boy must still work

Nothing here sets a ball, a score or a turn. pool_person.py plays, the mod keeps the rules.
"""
import math
import runpy
import time
from pathlib import Path

import pool_table
from pool_person import CannotReach, PoolPerson

HERE=Path(__file__).resolve().parent
PICTURES=runpy.run_path(str(HERE/'picture_scenes.py'))
MOD_LOG=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/FilthyCasualPool.log')

TABLE='00107D7B'
OUTSIDE='0010636F -74 -913 58'
CAPS='0000000F'
AGAINST_SUNNY,TWO_PLAYERS=2,4     # The mod runs a guest as the second player.
# The table's request number, its rules and the mode it reports.
GAMES={'eight':(2,0,AGAINST_SUNNY),'nine':(6,1,AGAINST_SUNNY),'snooker':(10,2,AGAINST_SUNNY),
       'pete':(13,1,TWO_PLAYERS),'chet':(14,1,TWO_PLAYERS)}
GUESTS={'pete':'Pete','chet':'Chet'}
PRACTICE_REQUEST=5
IDLE_CAMERA_AFTER=120   # Seconds without a button or stick. The game's own number.
STALLED_AFTER=100       # Seconds. Sunny takes up to 45 to give up on a shot.
MOST_MISCUES=4


# ---- The match, as the mod reports it ----

def match_state(q):
    return q.state('pool-match-state.json') or {}


def result(q):
    return q.state('pool-result.json') if (q.session/'pool-result.json').is_file() else {}


def balls_left(match):
    return sum(ball[4] for ball in match.get('balls',[]))


def wait_for(what,test,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        found=test()
        if found:return found
        time.sleep(.2)
    raise RuntimeError('Never happened: '+what)


def my_turn(match):
    return bool(match) and not any(match.get(k) for k in ('turn','moving','shotPending','equipmentPause','finished'))


def show_log(lines=16):
    """The end of the mod's log. The session puts the old one back when it closes, so it has to be read now."""
    kept=[line[:170] for line in MOD_LOG.read_text(errors='replace').splitlines() if 'Stroke geometry' not in line]
    print('POOL LOG',*kept[-lines:],sep='\n  ',flush=True)


def last_blow(q,who):
    """Who hit this person last, with what, and are they fighting about it?"""
    return {what:q.expr(f'{who}.{what}') for what in ('IsInCombat','GetHitAttacker','GetHitWeapon','GetHitHealthDamage')}


def still_playing(q):
    """The mod calls a game off when somebody starts a fight or leaves. Playing on would only hide it."""
    mode=q.expr('GetActiveMenuMode')
    if mode!=0:raise RuntimeError(('Native menu interrupted play',mode))
    if q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):return
    print('CALLED OFF','you',last_blow(q,'player'),'Sunny',last_blow(q,'SunnyRef'),flush=True)
    show_log()
    raise RuntimeError('The game was called off')


def slow_frames():
    """Frames our own pool code held up, longest first."""
    took=[float(line.split('took ')[1].split()[0]) for line in MOD_LOG.read_text(errors='replace').splitlines() if 'SLOW FRAME' in line]
    return sorted(took,reverse=True)


# ---- Getting there and starting ----

SALOON={'Sunny':'00104E85','Cheyenne':'0010588E'}


def go_to_table(q):
    PICTURES['_ready'](q)
    q.xr('human off')
    q.go(f'player.MoveTo {TABLE} 187 0 -24','player.SetAngle Z 270')
    time.sleep(4)
    q.dismiss()
    q.neutral()


def leave_open_game(q):
    for _ in range(4):
        if not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'):return
        q.xr('btn b press 180')
        time.sleep(1.6)
    raise RuntimeError('The old game will not close')


ASK_AT_MOST=3
OPPONENT_TAKES=3
START_NEEDS=('MenuMode','GetActiveMenuMode','player.IsInCombat','player.IsWeaponOut','player.GetEquippedObject 5',
             'player.GetParentCell','PlayerRef.AuxVarGetFlt "*_FC_PoolActive"','PlayerRef.AuxVarGetFlt "*_FC_PoolRequest"',
             'SunnyRef.GetParentCell','SunnyRef.IsInCombat','SunnyRef.GetDisabled','SunnyRef.GetCurrentAIPackage',
             'SunnyRef.GetCurrentStablePackage','VFreeformGoodsprings.bMetSunny')


def start_game(q,game):
    request,rules,mode=GAMES[game]
    leave_open_game(q)
    # The stereo sampler can still hold a completed read for one tick.
    for stale in ('pool-match-state.json','pool-result.json'):
        for attempt in range(60):
            try:
                (q.session/stale).unlink(missing_ok=True)
                break
            except PermissionError:
                if attempt==59:raise
                time.sleep(.025)
    def racked():
        match=match_state(q)
        return match if match.get('mode')==mode and match.get('rules')==rules else None
    def ask():
        q.go(f'PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" {request}')
        return wait_for(f'a rack of {game}-ball',racked,12)
    try:
        for asked in range(1,ASK_AT_MOST+1):
            try:match=ask();break
            except RuntimeError:
                # On a first visit the table is still being set up, and the mod says to try again in a moment.
                print('ASKED',asked,'times, no rack yet',flush=True)
                if asked==ASK_AT_MOST:raise
    except RuntimeError:
        print('STATE',{k:v for k,v in match_state(q).items() if k!='balls'},q.state('pool-state.json'),flush=True)
        print('WHY NOT',{what:q.expr(what) for what in START_NEEDS},flush=True)
        show_log()
        raise
    print('GAME',game,'racked',balls_left(match),'balls',flush=True)


# ---- A whole game ----

class Scorekeeper:
    """Follows the match and says what happened, once per change."""
    def __init__(self,q,game):
        self.q=q
        self.opponent=GUESTS.get(game,'Sunny')
        self.seen=None
        self.changed_at=time.monotonic()
        self.played={'you':0,self.opponent:0}

    def watch(self,match):
        now=(match.get('shots',0),match.get('turn'),bool(match.get('moving')))
        if now!=self.seen:
            self.tell(match)
            self.seen=now
            self.changed_at=time.monotonic()
        elif time.monotonic()-self.changed_at>STALLED_AFTER:
            show_log()
            raise RuntimeError(f'The game stopped moving: {str(match)[:260]}')

    def tell(self,match):
        if not self.seen or match.get('shots',0)<=self.seen[0]:return
        who=self.opponent if self.seen[1] else 'you'
        self.played[who]+=1
        board=(self.q.state('pool-chalkboard.json') or {}).get('scores')
        print('SHOT',match['shots'],who,'left',balls_left(match),'in hand',match.get('inhand'),'board',board,flush=True)


def take_shot(q,person,match,film,*,choices=None):
    """Try the best shot, then the next best, until one can be reached. Films it on request."""
    person.draw_cue()
    for shot in (pool_table.choose_shots(match) if choices is None else choices):
        still_playing(q)
        person.intended=False
        try:
            person.address(match,shot)
            print('PLAYING',shot.ball,'into',shot.pocket,flush=True)
            if film:PICTURES['_shoot'](q,film,14,lambda:person.play(match,shot))
            else:person.play(match,shot)
            return True
        except CannotReach as why:
            print('CANNOT',shot.ball,'into',shot.pocket,why,flush=True)
            person.rejected=getattr(person,'rejected',0)+1
            if not (q.state('pool-weapon.json') or {}).get('equipped'):
                raise RuntimeError('Cue unequipped during the approach')
        finally:
            q.xr('human off')
            person.relax()
        if match_state(q).get('shots',0)>match['shots']:
            if not person.intended:
                raise RuntimeError(('Shot fired before the forward swing',match['shots']+1))
            return True
    return False


def watch_opponent(q,film,who='SunnyRef'):
    """Stand up and follow the other player round the table with my eyes while they take their turn."""
    q.pose('head pose 0 1.52 0 0 -14 0','hand l grip pose -.24 1.0 -.24 6 30 -14','hand r grip pose .25 .98 -.22 -6 30 12',delay=.6)
    x,y=[q.expr('player.GetPos '+k) for k in 'XY']
    facing=math.radians(q.expr('player.GetAngle Z'))
    def follow():
        end=time.monotonic()+13
        while time.monotonic()<end:
            dx,dy=[q.expr(f'{who}.GetPos {k}')-v for k,v in (('X',x),('Y',y))]
            right,ahead=dx*math.cos(facing)-dy*math.sin(facing),dx*math.sin(facing)+dy*math.cos(facing)
            turn=max(-165,min(165,-math.degrees(math.atan2(right,ahead))))
            q.xr(f'head to {-turn*.0006:.3f} 1.52 0 {turn:.1f} -13 {turn*.03:.1f} 1300')
            time.sleep(.8)
    PICTURES['_shoot'](q,film,14,follow)


def pool_game(q,game='eight',minutes='12',film='',*,resume=False):
    """A complete game against Sunny. film: a name for the takes, or nothing."""
    if not resume:go_to_table(q)
    caps=q.expr('player.GetItemCount '+CAPS)
    if resume:
        state=match_state(q)
        if (result(q) or not state or (state['rules'],state['mode'])!=GAMES[game][1:]
            or not q.expr('PlayerRef.AuxVarGetFlt "*_FC_PoolActive"')):raise ValueError('No live match to resume')
        print('Continuing incomplete test after shot',state['shots'],flush=True)
    else:start_game(q,game)
    person,score=PoolPerson(q),Scorekeeper(q,game)
    if not person.assisted():
        # Leave room to rest the front hand before choosing a line, especially
        # beside a rail where the wrist can briefly slide along the cloth.
        person.tip_gap=.135
        person.eyes_behind=.94
        person.bridge_order=(.62,.50,.36,.24)
    person.natural=bool(film)
    miscues=filmed=watched=0
    failed_at=None
    end=time.monotonic()+60*float(minutes)
    while not result(q):
        if time.monotonic()>end:raise RuntimeError(f'Out of time with {balls_left(match_state(q))} balls left')
        match=match_state(q)
        score.watch(match)
        if not my_turn(match):
            if film and match.get('turn') and not match.get('moving') and watched<OPPONENT_TAKES:
                watch_opponent(q,f'{film}-sunny-{watched}')
                watched+=1
            time.sleep(.2)
            continue
        if match.get('inhand'):
            still_playing(q)
            print('BALL IN HAND',flush=True)
            q.xr('btn a press 180')
            time.sleep(.9)
        elif take_shot(q,person,match,film and f'{film}-{filmed%4}'):
            filmed+=1
        else:
            miscues+=1
            # Every candidate line has already been tried. Keep one retry
            # for an interrupted approach. Leave the rack in place for QA.
            if failed_at==match['shots'] or miscues>MOST_MISCUES:
                raise RuntimeError(('No shot could be played after',match['shots']))
            failed_at=match['shots']
        score.changed_at=time.monotonic()       # My own thinking time is not a stall.
    print('Rejected approaches',getattr(person,'rejected',0),flush=True)
    info=report(q,game,score,miscues,caps,partial=resume)
    info.update(rejected=getattr(person,'rejected',0),input='easy' if person.assisted() else 'physical')
    if not person.assisted():
        import os
        info['lock']='front' if os.getenv('FC_QA_FRONT')=='1' else 'stick'
    if getattr(person,'shoulder',False):
        q.xr('human off','trigger l 0','trigger r 0','head to 0 1.14 0 0 -10 0 680',
             'hand r to grip .2 .95 .15 0 0 0 680')
        time.sleep(.9)
        q.xr('grip r 0')
        time.sleep(.6)
    return info


def report(q,game,score,miscues,caps_before,*,partial=False):
    time.sleep(2.5)     # The caps and the chalk follow the last ball.
    final=result(q)
    pending=match_state(q)
    if pending.get('shots')==final.get('shots') and score.seen and pending.get('shots',0)>score.seen[0]:
        score.watch(pending)
    board=(q.state('pool-chalkboard.json') or {}).get('scores')
    caps=q.expr('player.GetItemCount '+CAPS)-caps_before
    print('PARTIAL' if partial else 'RESULT',game,'winner',score.opponent if final.get('winner') else 'you','shots',final.get('shots'),'played',score.played,'turns with no shot',miscues,
          'board',board,'caps',caps,flush=True)
    print('SLOW FRAMES',len(slow_frames()),'longest',slow_frames()[:5],'ms',flush=True)
    if not final.get('finished'):raise RuntimeError('It ended without a winner')
    if not partial and final.get('shots',0)>3 and not all(score.played.values()):raise RuntimeError('Only one side played')
    return dict(game=game,partial=partial,result=final,board=board,caps=caps,played=score.played,miscues=miscues,
                winner=score.opponent if final.get('winner') else 'you')


# ---- Checks of one thing each ----

def pool_lean(q):
    """Lean out over the cloth with a cue. The head has to get there, and come back to where it stood."""
    PICTURES['_ready'](q)
    q.xr('human off','head pose 0 1.5 0 0 -20 0')
    leave_open_game(q)
    q.go(f'PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" {PRACTICE_REQUEST}',f'player.MoveTo {TABLE} -150 0 0','player.SetAngle Z 90')
    time.sleep(3)
    q.dismiss()
    person=PoolPerson(q)
    person.draw_cue()
    q.xr('head pose 0 1.5 0 0 -20 0')
    time.sleep(1)

    def to_centre():
        x,_,z=person.table()[1][2]-q.state()['head']['pos']
        return math.hypot(x,z),(x,z)
    upright,(x,z)=to_centre()
    yaw=math.degrees(math.atan2(-x,-z))
    for lean in (.6,1.0,1.4):
        person.look((lean*x/upright,1.12,lean*z/upright),yaw,-20,700)
        time.sleep(.6)
        print(f'LEAN {lean} m, {to_centre()[0]*100:.0f} cm from the middle',flush=True)
    leaning=to_centre()[0]
    person.look((0,1.5,0),0,-20,700)
    time.sleep(1)
    back=to_centre()[0]
    print(f'LEAN back up, {back*100:.0f} cm from the middle, started at {upright*100:.0f}',flush=True)
    if leaning>upright-1.25:raise RuntimeError('The table pushed the player away')
    if abs(back-upright)>.15:raise RuntimeError('The player did not end up where they started')


def pool_bump(q,mark=lambda *args,**kw:None):
    """Swing the cue through Sunny and her dog, as anyone does by accident in a small room."""
    go_to_table(q)
    def sample(name):
        who=f'(StringToRef "{SALOON[name]}")'
        return [q.expr(k) for k in (who+'.GetAV Health',who+'.GetIsGhost',who+'.IsInCombat','player.GetAV Health')]
    start={name:sample(name) for name in SALOON}
    mark(q,'truce before',**start)
    if any(any(s[1:3]) or s[0]<=0 for s in start.values()):raise RuntimeError('Need healthy, calm actors')
    try:
        start_game(q,'eight')
        wait_for('my turn',lambda:my_turn(m:=match_state(q)) and m.get('shots'),90)
        person=PoolPerson(q)
        person.draw_cue()
        for name,form in SALOON.items():
            who=f'(StringToRef "{form}")'
            q.go(f'player.MoveTo {form} 70 0 0','player.SetAngle Z 270')
            time.sleep(1.5)
            before=sample(name)
            still_playing(q)
            if not before[1]:raise RuntimeError(name+' unprotected before swing')
            person.sweep_cue()
            time.sleep(1.5)
            after=sample(name)
            mark(q,'protected '+name,before=before,after=after,weapon=q.expr('player.GetEquippedObject 5'),
                 distance=q.expr('player.GetDistance '+form),**last_blow(q,who))
            still_playing(q)
            if not after[1] or after[2] or after[0]<before[0] or after[3]<before[3]:
                raise RuntimeError(name+' not protected during play')
    finally:
        leave_open_game(q)
        q.go('player.SetWeaponOut 0')
        time.sleep(3)
        left={name:sample(name) for name in SALOON}
        mark(q,'truce after',**left)
    for name,s in left.items():
        if any(s[1:3]) or s[0]<start[name][0]:raise RuntimeError(name+' after the truce')


def pool_pockets(q):
    """Everything the test character carries, and what is worn."""
    for n in range(int(q.expr('player.GetNumItems'))):
        item=f'(player.GetInventoryObject {n})'
        form,count,worn=(q.expr(x) for x in (item,f'player.GetItemCount {item}',f'player.GetEquipped {item}'))
        print('CARRIES',n,form,'x',count,'worn' if worn else '',flush=True)


def pool_die(q,where='match',times='2'):
    """The player dies and the game loads the last save by itself. where: match with the cue in hand, or plain."""
    for n in range(1,int(times)+1):
        go_to_table(q)
        if where=='match':
            start_game(q,'eight')
            wait_for('my turn',lambda:my_turn(m:=match_state(q)) and m.get('shots'),60)
            PoolPerson(q).draw_cue()
            print('KNOCKS COUNT FROM',q.expr('GetNumericGameSetting "fPhysicsDamageSpeedMin"'),flush=True)
        q.go('player.SetGhost 0','player.Kill')
        time.sleep(25)
        wait_for('the last save',lambda:not q.expr('player.GetDead') and q.expr('player.GetAV Health')>0,60)
        time.sleep(5)
        print('DIED AND CAME BACK',where,n,'knocks count from',q.expr('GetNumericGameSetting "fPhysicsDamageSpeedMin"'),flush=True)


def pool_seat(q,game='pete',who='EasyPeteRef'):
    """What a guest is doing in the first seconds of a match."""
    go_to_table(q)
    start_game(q,game)
    ask=(f'({who}.GetDialogueTarget != 0) + 2*{who}.IsInCombat + 4*{who}.GetDisabled + 8*{who}.GetDead'
         f' + 16*({who}.GetCurrentStablePackage == EasyPeteEat12x2)')
    began,last=time.monotonic(),None
    while time.monotonic()-began<25:
        now=q.expr(ask)
        if now!=last:print('SEAT %.2f'%(time.monotonic()-began),now,q.expr(f'{who}.GetDialogueTarget'),flush=True);last=now


def pool_reload(q,times='20'):
    """Load the last save over and over, the way the game does after every death."""
    for n in range(1,int(times)+1):
        q.go('load FC_Stocked')
        q.await_play()
        print('LOADED',n,flush=True)


def pool_long_think(q):
    """Hands still, no buttons. The game's idle camera must not start: it keeps the Pip-Boy shut."""
    go_to_table(q)
    start_game(q,'eight')
    wait_for('my turn',lambda:my_turn(m:=match_state(q)) and m.get('shots'),60)
    PoolPerson(q).draw_cue()
    q.xr('input clear')
    time.sleep(IDLE_CAMERA_AFTER+15)
    q.open_device()
    print('THOUGHT for',IDLE_CAMERA_AFTER+15,'s, Pip-Boy opens',flush=True)
    PICTURES['_shut'](q)


def pool_walk_out(q,cue='1',wheel='1',times='4'):
    """Walk out in the middle of a game. cue: with it drawn. wheel: open the weapon wheel before the Pip-Boy."""
    person=PoolPerson(q)
    for n in range(1,int(times)+1):
        go_to_table(q)
        start_game(q,'eight')
        wait_for('my turn',lambda:my_turn(m:=match_state(q)) and m.get('shots'),60)
        if int(cue):person.draw_cue()
        q.go('player.MoveTo '+OUTSIDE)
        time.sleep(6)
        q.dismiss()
        q.neutral()
        if int(wheel):
            q.command('sc_weapons')
            time.sleep(1.5)
            if not q.core().get('previews'):raise RuntimeError('No weapon wheel outside')
            q.xr('btn b press 180')
            time.sleep(1.5)
        q.open_device()
        print('WALKED OUT',n,'cue',cue,'wheel',wheel,'Pip-Boy opens',flush=True)
        PICTURES['_shut'](q)
