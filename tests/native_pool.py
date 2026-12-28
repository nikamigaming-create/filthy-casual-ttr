"""The host starts one rack. Each player must see the other player shoot through native replication."""
import csv
import subprocess
import sys
from pathlib import Path
import json
import os
import threading
import time
from pool_tracking import prepare_stroke,RetryAddress

def play(pair,session,log,trace,*,linked=False,opening_only=False,previous_rack=None):
    if previous_rack is not None:
        if not (linked and opening_only and 0<previous_rack<8192):
            raise ValueError('Invalid rematch request')
        from pair_sites import selected
        from pair_rematch import waiting
        site=selected()
    host,guest=pair
    if linked:
        host.send('Call (CompileScript "FilthyCasualPool/TableSeat.txt") 1')
    else:
        host.send('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 4')
    for _ in range(100):
        match=host.rack()
        if previous_rack is not None:
            if waiting(match,site,previous_rack):break
        elif match.get('mode')==4 and not match.get('equipmentPause'):break
        time.sleep(.15)
    else:raise RuntimeError('No host rack')
    if match['shots']!=0:raise RuntimeError('Busy host rack')
    log('rack opened',host.pid,'guest mode',guest.rack().get('mode'))
    # Resolve the prize cue in this QA load order from the game's own global record.
    time.sleep(2)
    if linked:
        if match.get('linkSeat')!=1 or not match.get('linkRack') or match.get('linkCanAct'):
            raise RuntimeError('Shared host was not waiting for a guest')
        log('host waiting')
        guest.send('Call (CompileScript "FilthyCasualPool/TableSeat.txt") 2')
        log('join table requested')
        for _ in range(85):
            start,peer=host.rack(),guest.rack()
            if (start.get('linkReady')==peer.get('linkReady')==1 and
                   start.get('linkSite')==peer.get('linkSite') and
                   start.get('linkRack')==peer.get('linkRack')==match['linkRack'] and
                   start.get('linkCanAct')==1 and peer.get('linkCanAct')==0 and peer.get('linkSeat')==2 and
                   start.get('shots')==peer.get('shots')==0 and start.get('balls')==peer.get('balls') and
                   len(start.get('balls',[]))==16):
                match=start
                log('mutual rack confirmed');break
            time.sleep(.15)
        else:raise RuntimeError('Unacknowledged rack')
    log('second rack',guest.rack().get('mode'))
    cue_id=0x4346
    for line in ([] if linked else trace.recent()):
        import re
        m=re.search(r'global ([0-9A-F]{2})000803 is 4[.]000 here: shared',line)
        if m:
            cue_id=(int(m[1],16)<<24)|0x802
            break
    opening=take_turn(host,guest,session,log,match,cue_id)
    opening['guestInitial']=opening.pop('observerInitial')
    if linked and opening_only:return opening
    if linked or os.environ.get('FC_QA_PEER_HASHES'):
        # The breaker can keep the turn. Follow the actual rules on both
        # screens, including a scratch, without writing any turn or ball.
        if linked:
            log('host shot settled')
            left,right=opening['host'],opening['guest']
            turn=left['turn']
            if left['inhand']:
                from pair_continuation import spot
                left,right,opening['placement']=spot(pair,left,right)
            reply=(left,right)[turn]
            if reply.get('linkCanAct')!=1 or reply.get('linkSeat')!=turn+1:
                raise RuntimeError('No permission for the next player')
        else:
            turn=1
            reply=guest.rack()
            if reply.get('inhand') or reply.get('balls')!=opening['guest']['balls']:
                raise RuntimeError('Opening shot did not leave a playable visitor turn')
        if reply.get('turn')!=turn or reply.get('shots')!=1 or reply.get('finished'):
            raise RuntimeError('No continuing turn')
        log('Visitor turn on existing rack' if turn else 'Host retained turn',pair[turn].pid,reply['shots'])
        opening['reply']=take_turn(pair[turn],pair[1-turn],session,log,reply,cue_id)
        log('reply settled')
    return opening

def take_turn(shooter,observer,session,log,match,cue_id):
    def state(file='state.json'):
        for _ in range(40):
            data=shooter.read(file)
            if data:return data
            time.sleep(.05)
        raise RuntimeError('Missing '+file)
    def core():
        shooter.send('sc_state')
        time.sleep(.3)
        return shooter.read('addon-state.json')
    def xr(*lines):
        if 'input clear' in lines and state('pool-weapon.json').get('drawn'):
            lines=(*lines,'grip r 1')
        shooter.send('\n'.join(lines),'command.txt')
    if cue_id!=0x4346:
        shooter.send('player.AddItem %08X 1 1'%cue_id)
        time.sleep(.5)
    log('saloon cue',hex(cue_id),'seat',shooter.seat)
    if match.get('linkSeat'):
        # Turn back from the spectator's view with both hands before the
        # wheel or shoulder draw. The shoulder follows the tracked body.
        xr('head to 0 1.155 0 0 -16 0 1850','trigger l 0','trigger r 0',
           'hand l to grip -.214 .866 -.214 -10 21 -6 1920',
           'hand r to grip .221 .873 -.216 10 20 6 1950')
        time.sleep(2.36)
    existing=state('pool-weapon.json')
    if match.get('linkSeat') and match.get('shots',0)>0 and existing.get('equipped')==cue_id and existing.get('drawn'):
        # Keep the same physical cue between turns. An extra wheel selection
        # can holster it just before the next bridge is planted.
        xr('trigger l 0','trigger r 0','grip r 1')
        time.sleep(.48)
    else:
        xr('input clear','hand l to grip -.22 .82 -.26 -8 18 -5 604','hand r to grip .22 .82 -.26 8 17 5 637')
        time.sleep(.84)
        xr('thumbrest l on')
        time.sleep(.18)
        for value in ('on','off','on'):
            xr('thumbrest r '+value)
            time.sleep(.1)
        for _ in range(10):
            wheel=core()
            if any(item['form']==cue_id for item in wheel.get('previews',[])):break
            xr('btn a press 160')
            time.sleep(.35)
        else:raise RuntimeError('Stock cue not available on wheel')
        for distance in (.25,.25,.08,0,0):
            if core()['openHand']<0:break
            pose=subprocess.check_output([sys.executable,str(Path(__file__).with_name('pool-weapon-pose.py')),'wheel',str(distance),f'{cue_id:08X}'],
                env=dict(os.environ,SEATED_TEST_DIR=str(shooter.dir)))
            xr('hand r to grip '+' '.join(map(str,json.loads(pose)['position']))+' 0 45 0 400')
            time.sleep(.48)
        time.sleep(1)
        log('wheel released',core().get('openHand'),state('pool-weapon.json').get('drawn'))
        xr('input clear')
        time.sleep(.3)
    cue=state('pool-weapon.json')
    log('wheel cue',cue['equipped'],cue['drawn'])
    for _ in range(80):
        other=observer.rack()
        if other.get('mode')==4 and other.get('shots')==match['shots'] and other.get('balls')==match['balls']:break
        time.sleep(.1)
    else:raise RuntimeError('Observer did not have the expected starting rack')
    log('verified both starting racks',len(other['balls']))
    if cue['equipped']==cue_id and not cue['drawn']:
        xr('hand r to grip .24 1.09 .13 0 0 0 884')
        time.sleep(1.08)
        xr('grip r 1')
        time.sleep(.4)
        xr('hand r to grip .24 .98 -.33 0 -5 0 857')
        time.sleep(1)
        cue=state('pool-weapon.json')
        log('held cue',cue['equipped'],cue['drawn'],cue.get('poseState'))
    if cue['equipped']!=cue_id or not cue['drawn']:raise RuntimeError('Cue draw failed')
    if match.get('linkSeat'):
        log('cue at address',dict(actor=shooter.pid,seat=shooter.seat,shot=match['shots']+1,
                                  rack=match['linkRack'],base=cue['equipped'],drawn=cue['drawn']))
    def setup(cmd):
        if cmd!='CloseAllMenus' or core().get('menu'):shooter.send(cmd)
    if match.get('linkSeat'):
        from pair_sites import watch_table
        if os.getenv('FC_PAIR_EYES')=='1':watch_table(observer,match,log)
        from pair_player import line_up
        stroke=line_up(shooter,match,state,core,xr,log)
    else:
        for attempt in (1,2,0):
            try:
                stroke=prepare_stroke(match,state,core,xr,setup,True,False,True,attempt,log,paired=True)
                break
            except RetryAddress:continue
        else:raise RuntimeError('Could not address white')
    filmed=os.environ.get('FC_PAIR_FILM')=='1'
    if filmed:
        pair=(shooter,observer)
        for client in pair:client.send('video on','command.txt')
        req=session/'record-pair.tmp'
        req.write_text(json.dumps([client.pid for client in pair]))
        req.replace(session/'record-pair')
        for _ in range(180):
            if (session/'rolling').exists():break
            time.sleep(.1)
        else:raise RuntimeError('Missing final eye')
    observed=False
    # A short scratch can settle while XR is still completing the follow-through.
    # Sample the remote process throughout the stroke without writing to either seat.
    def moving(row):
        return (row.get('mode')==4 and row.get('frames',-1)>other.get('frames',-1) and
                row.get('shots')==match['shots']+1 and
                (not match.get('linkSeat') or (row.get('linkSeat')==observer.seat and
                 row.get('linkSerial')==match['linkSerial']+1 and row.get('linkPlay')==1)) and
                row.get('linkRack')==match.get('linkRack') and row.get('linkSite')==match.get('linkSite') and
                row.get('moving')==1)
    found=threading.Event()
    done=threading.Event()
    def watch():
        while not done.wait(.025):
            try:
                if moving(observer.rack()):
                    found.set()
                    return
            except (RuntimeError,OSError):
                return
    def contacts():
        path=shooter.dir/'pool-contact.csv'
        if not path.exists():return []
        with path.open() as f:
            return [r for r in csv.DictReader(f) if float(r['speed'])>0 and int(r['latched'])]
    before_contacts=len(contacts())
    try:
        from pair_eyes import capture
        with capture(shooter,observer,match,log):
            watcher=threading.Thread(target=watch)
            watcher.start()
            try:
                stroke()
                xr('trigger l 0')
            finally:
                done.set()
                watcher.join()
            observed=found.is_set()
            for _ in range(120):
                left,right=shooter.rack(),observer.rack()
                observed|=moving(right)
                if all(r.get('shots')==match['shots']+1 and not r.get('moving') and not r.get('shotPending') for r in (left,right)):break
                time.sleep(.1)
            else:
                log('Unfinished stroke',shooter.seat,'contacts',len(contacts()),
                    'shooter shots',left.get('shots'),'observer shots',right.get('shots'),
                    'observer motion',observed)
                raise RuntimeError('No completed stroke')
            time.sleep(1)
    finally:
        if filmed:(session/'end-pair').touch()
    contact=contacts()[before_contacts:]
    log('held cue contacts',len(contact),'shooter shots',left['shots'],'observer shots',observer.rack().get('shots'))
    if not contact or left['balls']==match['balls']:raise RuntimeError('No measured cue contact')
    if filmed:
        for _ in range(320):
            if (session/'recorded').exists():break
            time.sleep(.1)
        else:raise RuntimeError('Recording did not complete')
    # Both snapshots must have advanced past the first stationary frame.
    # A partial JSON write isn't a rack. A complete, differing rack is a failure.
    first=(left['frames'],right['frames'])
    for _ in range(30):
        left,right=shooter.rack(),observer.rack()
        if all(r.get('frames',0)>f for r,f in zip((left,right),first)):break
        time.sleep(.1)
    else:raise RuntimeError('No fresh settled rack from both engines')
    if (any(r.get('shots')!=match['shots']+1 or r.get('mode')!=4 or r.get('moving') or
            r.get('shotPending') for r in (left,right)) or right.get('balls')!=left['balls']):
        log('Rack difference after shot',match['shots']+1,
            [(i,a,b) for i,(a,b) in enumerate(zip(left.get('balls',[]),right.get('balls',[]))) if a!=b][:4])
        raise RuntimeError('Observer did not receive the new rack')
    if not observed:raise RuntimeError('Observer missed the motion')
    if match.get("linkSeat"):
        if any(r.get('linkSeat')!=client.seat or r.get('linkReady')!=1 or r.get('linkRack')!=match['linkRack'] or
               r.get('linkPlay')!=1 or r.get('linkSerial')!=match['linkSerial']+1 or
               len(r.get('balls',[]))!=16 or r.get('turn')!=left.get('turn')
               for client,r in ((shooter,left),(observer,right))):
            raise RuntimeError('Unverified native shot sequence')
        from pair_continuation import settle
        ready=settle(tuple(sorted((shooter,observer),key=lambda c:c.seat)),match['linkRack'],match['linkSerial']+1)
        left,right=ready[shooter.seat-1],ready[observer.seat-1]
    return dict(contact=contact,shooter=shooter.pid,observer=observer.pid,observed=observed,
                host=left if shooter.seat==1 else right,guest=right if shooter.seat==1 else left,
                initial=match,observerInitial=other)
