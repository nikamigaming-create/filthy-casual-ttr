"""The host starts one rack. Each player must see the other player shoot through native replication."""
import csv
import subprocess
import sys
from pathlib import Path
import json
import os
import time
from pool_tracking import prepare_stroke,RetryAddress

def play(pair,session,log,trace):
    host,guest=pair
    host.send('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 4')
    for _ in range(100):
        match=host.rack()
        if match.get('mode')==4 and not match.get('equipmentPause'):break
        time.sleep(.15)
    else:raise RuntimeError('No host rack')
    if match['shots']!=0:raise RuntimeError('Busy host rack')
    log('rack opened',host.pid,'guest mode',guest.rack().get('mode'))
    # Resolve the prize cue in this QA load order from the game's own global record.
    time.sleep(2)
    log('second rack',guest.rack().get('mode'))
    cue_id=0x4346
    for line in trace.recent():
        import re
        m=re.search(r'global ([0-9A-F]{2})000803 is 4[.]000 here: shared',line)
        if m:
            cue_id=(int(m[1],16)<<24)|0x802
            break
    opening=take_turn(host,guest,session,log,match,cue_id)
    opening['guestInitial']=opening.pop('observerInitial')
    if os.environ.get('FC_QA_PEER_HASHES'):
        # The private script allows the visitor to play the other turn.
        # Never create a second rack or inject any ball or turn state.
        reply=guest.rack()
        if (reply.get('turn')!=1 or reply.get('shots')!=1 or reply.get('finished') or reply.get('inhand')
                or reply.get('balls')!=opening['guest']['balls']):
            raise RuntimeError('Opening shot did not leave a playable visitor turn')
        log('Visitor turn on existing rack',guest.pid,reply['shots'])
        opening['reply']=take_turn(guest,host,session,log,reply,cue_id)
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
    xr('input clear','hand l to grip -.22 .82 -.26 0 15 0 350','hand r to grip .22 .82 -.26 0 -15 0 350')
    time.sleep(.5)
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
        xr('hand r to grip .24 1.09 .13 0 0 0 520')
        time.sleep(.65)
        xr('grip r 1')
        time.sleep(.4)
        xr('hand r to grip .24 .98 -.33 0 -5 0 620')
        time.sleep(1)
        cue=state('pool-weapon.json')
        log('held cue',cue['equipped'],cue['drawn'],cue.get('poseState'))
    if cue['equipped']!=cue_id or not cue['drawn']:raise RuntimeError('Cue draw failed')
    def setup(cmd):
        if cmd!='CloseAllMenus' or core().get('menu'):shooter.send(cmd)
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
    def contacts():
        path=shooter.dir/'pool-contact.csv'
        if not path.exists():return []
        with path.open() as f:
            return [r for r in csv.DictReader(f) if float(r['speed'])>0 and int(r['latched'])]
    try:
        stroke()
        xr('trigger l 0')
        for _ in range(120):
            left,right=shooter.rack(),observer.rack()
            observed|=bool(right.get('moving'))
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
    contact=contacts()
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
    return dict(contact=contact,shooter=shooter.pid,observer=observer.pid,observed=observed,
                host=left if shooter.seat==1 else right,guest=right if shooter.seat==1 else left,
                initial=match,observerInitial=other)
