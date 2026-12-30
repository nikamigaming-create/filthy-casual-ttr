"""Check a continuing linked game. Only the regular XR player can move a ball."""
import hashlib
import json
import os
import time

from native_pool import take_turn
from native_truck import query_frame


def need(value,reason):
    if not value:raise RuntimeError(reason)


def agreed(a,b,rack,serial):
    for seat,state in enumerate((a,b),1):
        if (state.get('linkSeat')!=seat or state.get('linkRack')!=rack or state.get('linkReady')!=1 or
            state.get('linkSerial')!=serial or state.get('linkAck')!=serial or state.get('mode')!=4 or
            state.get('moving') or state.get('shotPending') or state.get('equipmentPause') or
            len(state.get('balls',[]))!=16):return False
    return (all(a.get(k)==b.get(k) for k in ('turn','shots','inhand','linkSite','balls','finished','winner')) and
            a['turn'] in (0,1) and a['linkCanAct']==1-a['turn'] and b['linkCanAct']==a['turn'])


def settle(pair,rack,serial,seconds=14):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        a,b=(c.rack() for c in pair)
        if agreed(a,b,rack,serial):return a,b
        time.sleep(.12)
    raise RuntimeError('Waiting for two settled and acknowledged racks')


def digest(row):
    return hashlib.sha256(json.dumps(row['balls'],separators=(',',':')).encode('ascii')).hexdigest()


def pulse(pair,rack,serial,observe):
    # Read small exact integers, independent of the host log's limited precision.
    until=time.monotonic()+60
    while time.monotonic()<until:
        rows=[query_frame(c,[f'(FCLink{seat}Beat - {rack*1024} + 0 * {c.pid})' for seat in ('Host','Guest')])[1]
              for c in pair]
        if min(v for row in rows for v in row)>=3 and rows[0]==rows[1] and rows[0][0]==rows[0][1]:
            a,b=settle(pair,rack,serial)
            if max(a['linkSilent'],b['linkSilent'])<20:
                observe('renewed rack',heartbeats=rows,serial=serial,actor=a['turn']+1)
                return a,b
        time.sleep(1)
    raise RuntimeError('No third challenge and reply')


def spot(pair,a,b):
    """Let the next player place the white with the normal A command."""
    rack,serial,turn=a['linkRack'],a['linkSerial'],a['turn']
    need(agreed(a,b,rack,serial) and a['inhand']==1 and not a['finished'],'No confirmed scratch')
    actor=pair[turn]
    actor.send('btn a press 173','command.txt')
    now,peer=settle(pair,rack,serial+1)
    need(now['turn']==turn and now['shots']==a['shots'] and now['inhand']==0 and now['balls'][0][4] and
         now['linkSite']==a['linkSite'] and now['linkPlay']==peer['linkPlay']==2,'No clean in-hand placement')
    def white(first,second):
        return [[v['balls'][0][i] for i in (0,1,4)] for v in (first,second)]
    return now,peer,dict(actor=actor.pid,serial=serial+1,balls=[digest(now),digest(peer)],ms=173,
                         whiteBefore=white(a,b),whiteAfter=white(now,peer),
                         rack=rack,site=a['linkSite'],play=2,ack=[now['linkAck'],peer['linkAck']],
                         before=a['inhand'],after=now['inhand'],turn=turn,seat=actor.seat)


def continuation(pair,session,observe,note,second):
    limit=int(os.environ.get('FC_QA_PAIR_SHOTS','2'))
    need(2<=limit<=4,'Brief private run only')
    rack=second['host']['linkRack']
    serial=second['host']['linkSerial']
    if limit==2:return
    a,b=pulse(pair,rack,serial,observe)
    for shot in range(3,limit+1):
        turn=a['turn']
        actor,other=pair[turn],pair[1-turn]
        need(a['shots']==shot-1 and not a['finished'],'Rack already ended')
        if a['inhand']:
            a,b,row=spot(pair,a,b)
            serial+=1
            observe(f'placement before {shot}',**row)
        result=take_turn(actor,other,session,note,(a,b)[turn],0x4346)
        serial+=1
        a,b=settle(pair,rack,serial)
        need(a['shots']==shot and result['contact'] and result['observed'] and
             result['host']['balls']==a['balls'] and result['guest']['balls']==b['balls'],'Unconfirmed shot')
        observe(f'continuing shot {shot}',actor=actor.pid,visitor=other.pid,contacts=len(result['contact']),
                turn=a['turn'],serial=serial,ack=[a['linkAck'],b['linkAck']],balls=16,moved=True,
                inhand=a['inhand'],states=[digest(a),digest(b)],rack=rack,site=a['linkSite'])
