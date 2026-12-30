"""Additional observations on one already-authenticated private local game.

Both players act through the same stock command and controller paths as
single-player QA. Do not inject a visitor rack, remote actor or packet.
"""
import os
import re
import time

supported={'pool','modules','truck','motorcycle'}


def require(value,reason):
    if not value:raise RuntimeError(reason)


def actions(pair,observe):
    """Record what each client has locally. This alone proves no replication."""
    data=[]
    for client,sign in zip(pair,(1,-1),strict=True):
        client.send(f"head to 0 1.155 0 {24*sign} -17 0 1129\n"
                    f"hand l to grip -.168 .924 -.354 {-12*sign} 19 -5 1363\n"
                    f"hand r to grip .230 .804 -.246 {7*sign} 22 5 1321","command.txt")
    time.sleep(1.86)
    for client in pair:
        client.send('sc_state')
        time.sleep(.23)
        state=client.read('addon-state.json')
        require(state.get('pid')==client.pid and state.get('menu')==0,'In-game client unavailable')
        equipment=client.read('pool-weapon.json')
        data.append(dict(pid=client.pid,mask=state.get('featureMask'),
                         hands=len(state.get('nativeGripTracking',[])),
                         equipped=equipment.get('equipped'),drawn=equipment.get('drawn')))
    observe('local controls',players=data)
    require(data[0]['mask']==data[1]['mask'] and data[0]['mask'] and
            all(x['hands']==2 for x in data),'Local controls mismatch')


def rack(pair,session,observe,trace,rejoin=None):
    """Use both normal table callbacks. Only the host can open the shared rack."""
    from native_pool import play
    require(not os.getenv('FC_QA_PEER_HASHES') and os.getenv('FC_PAIR_FILM')=='0','Use unmodified gameplay only')
    from pair_sites import move_to_table
    site=move_to_table(pair,observe)
    requested=int(os.environ.get('FC_QA_PAIR_SHOTS','2'))
    require(requested in (2,3,4),'Brief private exchange')
    observe('requested exchange',site=site,shots=requested)
    pair[1].send('head to 0 1.155 0 27 -20 0 1228','command.txt')
    time.sleep(4.2)
    events=[]
    events_by_field={}
    strokes=[]
    labels=('Mode','Rack')+tuple(side+tag for side in ('Host','Guest') for tag in
                                 ('Rack','Beat','Site','Closed'))
    entries=tuple(f'Play{i:02}{col}' for i in range(16) for col in ('Ticket','X','Y','Stamp','Seen'))
    fields=labels+entries
    def collect():
        try:
            for raw in trace.recent():
                m=re.search(r'quests: global [0-9A-F]{2}([0-9A-F]{6}) (is |set to )',raw)
                if not m:continue
                field=int(m[1],16)-0x803
                if 0<=field<len(fields):
                    key=fields[field]+('Out' if m[2]=='is ' else 'In')
                    events_by_field[key]=events_by_field.get(key,0)+1
        except (OSError,RuntimeError,ValueError,AssertionError):
            # Gameplay is independently verified from the two rack snapshots.
            events_by_field['incomplete']=1
            trace.reset()
    def note(*args):
        collect()
        tag=str(args[0])
        if tag=='paired eyes':
            observe('paired eyes '+str(args[1]['turn']),**args[1])
        if tag=='cue at address':
            observe(tag,**args[1])
        if tag=='scratch attempt':
            observe('scratch attempt',seat=args[1],pocket=list(args[2]))
        if tag=='sight check':
            observe('sight check',seat=args[1],measurement=args[2],clear=args[3])
        if tag in ('held cue','wheel cue','wheel released'):
            observe('equipment check',stage=tag,values=list(args[1:]))
        if tag=='spectator at rail':
            observe('spectator at rail',seat=args[1],position=args[2])
        if tag=='addressed':
            strokes.append(dict(seat=args[1],gap=args[2],miss=args[3],attempt=args[4],end=True))
        elif tag=='missed address':
            strokes.append(dict(seat=args[1],reason=args[2],end=True))
        elif tag=='Address gap':
            if not strokes or strokes[-1]['end']:
                strokes.append(dict(samples=0,best=1000,phase=0,end=False))
            entry=strokes[-1]
            entry.update(samples=entry['samples']+1,best=min(entry['best'],float(args[1])),
                         phase=max(entry['phase'],int(args[2])))
        elif strokes and tag in ('Address','Reposition before stroke','Measured table','Stroke'):
            strokes[-1]['end']=True
        if tag in ('host waiting','join table requested','mutual rack confirmed','host shot settled','reply settled',
                   'Visitor turn on existing rack','Host retained turn','rack opened','second rack','verified both starting racks','held cue contacts','Unfinished stroke','Rack difference after shot'):
            events.append(tag)
    def info(player):
        row=player.rack()
        return {k:row.get(k) for k in ('mode','shots','turn','frames','finished','equipmentPause','linkSeat','linkRack','linkSite','moving','shotPending','inhand',
                                        'linkSerial','linkReady','linkCanAct','linkPlay','linkAck','linkSilent','linkLast','linkWait','linkFinishing')}|{'balls':len(row.get('balls') or [])}
    from native_truck import query_frame
    def inspect(side):
        watch=labels+entries[:10]
        names=['FCProspectorTable'+k if k in ('Mode','Rack') else 'FCLink'+k for k in watch]
        try:
            expressions=[f'({k} + 0 * {side.pid})' for k in names]
            readings=[]
            for i in range(0,len(expressions),8):
                readings.extend(query_frame(side,expressions[i:i+8])[1])
            return dict(zip(watch,readings,strict=True))
        except (OSError,ValueError,RuntimeError,KeyError):return {'sample':False}
    trace.reset()
    started=time.monotonic()
    try:
        opening=play(pair,session,note,trace,linked=True)
        from pair_continuation import continuation,digest
        a,b=opening['host'],opening['guest']
        require(a['linkSite']==b['linkSite']==site,'Unexpected site')
        require(opening['observed'] and opening['contact'] and a['balls']==b['balls'] and
                a['turn']==b['turn'] and a['shots']==b['shots']==1,'Unconfirmed shot')
        observe('shared opening shot',actor=opening['shooter'],visitor=opening['observer'],
                contacts=len(opening['contact']),turn=a['turn'],balls=len(a['balls']),moved=True,
                ack=[a['linkAck'],b['linkAck']],inhand=a['inhand'],
                states=[digest(a),digest(b)],rack=a['linkRack'],site=a['linkSite'],serial=a['linkSerial'])
        if 'placement' in opening:observe('placement before 2',**opening['placement'])
        reply=opening['reply']
        a,b=reply['host'],reply['guest']
        require(reply['shooter']==pair[opening['host']['turn']].pid and opening['shooter']==pair[0].pid and
                reply['observed'] and reply['contact'] and a['balls']==b['balls'] and
                a['turn']==b['turn'] and a['shots']==b['shots']==2 and
                a['linkRack']==b['linkRack']==opening['host']['linkRack'] and
                a['linkSerial']==b['linkSerial']==2+int('placement' in opening),'Unconfirmed return shot')
        observe('shared second shot',actor=reply['shooter'],visitor=reply['observer'],
                contacts=len(reply['contact']),turn=a['turn'],balls=len(a['balls']),moved=True,
                ack=[a['linkAck'],b['linkAck']],inhand=a['inhand'],
                states=[digest(a),digest(b)],rack=a['linkRack'],site=a['linkSite'],serial=a['linkSerial'])
        continuation(pair,session,observe,note,reply)
    except Exception as exc:
        # The innermost source location is sufficient. No game or connection text.
        tb=exc.__traceback__
        while tb.tb_next:tb=tb.tb_next
        observe('pool stopped',stage=tb.tb_frame.f_code.co_name,line=tb.tb_lineno)
        raise
    finally:
        collect()
        observe('address checks',trials=strokes)
        observe('pool readback',players=[info(c) for c in pair],seconds=round(time.monotonic()-started,2),events=events)
        observe('shared game globals',engines=[inspect(c) for c in pair],events=events_by_field)
    if os.getenv('FC_QA_PAIR_REMATCH')=='1':
        from pair_rematch import check
        try:check(pair,session,note,trace,observe,rejoin)
        except Exception as exc:
            tb=exc.__traceback__
            while tb.tb_next:tb=tb.tb_next
            observe('rematch stopped',stage=tb.tb_frame.f_code.co_name,line=tb.tb_lineno)
            raise


def run(mode,pair,session,observe,trace,rejoin=None):
    require(len(pair)==2 and pair[0].pid!=pair[1].pid and mode in supported,'Require two actual game processes')
    actions(pair,observe)
    if mode=='modules':
        from pair_local import run as local_controls
        local_controls(pair,observe)
    if mode=='pool':
        check_inventory=os.getenv('FC_QA_PAIR_131')=='coop' and os.getenv('FC_TOUR_QA')
        if check_inventory:
            from pair_inventory import snapshot
            snapshot(pair,'before',observe)
        rack(pair,session,observe,trace,rejoin)
        if check_inventory:snapshot(pair,'after',observe)
    if mode in ('truck','motorcycle'):
        from pair_transport import drive
        try:drive(mode,pair,observe)
        except Exception as exc:
            tb=exc.__traceback__
            while tb.tb_next:tb=tb.tb_next
            observe('vehicle test stopped',stage=tb.tb_frame.f_code.co_name,line=tb.tb_lineno)
            raise
