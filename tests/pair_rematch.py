"""Exercise normal linked-table departure, immediate refusal and re-entry."""
import os
import time

from native_truck import query_frame


def need(v,reason):
    if not v:raise RuntimeError(reason)


def waiting(row,site,previous):
    # A closed rack's last snapshot can still be on disk. Require the new
    # host view while it is actually waiting to issue the second seat.
    rack=row.get('linkRack')
    return (row.get('mode')==4 and not row.get('equipmentPause') and
            type(rack)==int and 0<rack<8192 and rack!=previous and
            row.get('linkSite')==site and row.get('linkSeat')==1 and
            row.get('shots')==row.get('linkSerial')==row.get('linkCanAct')==0 and
            not row.get('moving') and not row.get('finished'))


def validate(prior,closed,refused,cooled,shot):
    rows=[closed,refused,cooled]
    need(len(prior)==2 and all(len(r)==2 for r in rows),'Two ready players required')
    rack=prior[0]['linkRack']
    site=prior[0]['linkSite']
    need(all(r['linkRack']==rack and r['linkSite']==site and r['linkReady']==1 and r['shots']==2
             and not r['moving'] and not r['finished'] for r in prior),'Invalid old rack')
    for before,after,ready in zip(*rows,strict=True):
        need(all(r['active']==0 and r['rack']==rack and r['cueGuard']==0 for r in [before,after,ready]),
             'Overlapping match or lingering cue protection')
        need(before['rest']>18 and
             0<before['elapsed']<after['elapsed']<ready['elapsed'] and
             34<=ready['elapsed']<=80 and
             all(34<=v['elapsed']+v['rest']<=56 for v in (before,after)),
             'No measured cooldown interval')
        need(0<after['rest']<before['rest']<=36.01 and ready['rest']==0 and
             after['request']==0,'Early rematch or timer did not clear')
    need(shot['rack']!=rack and 1<=shot['rack']<8192 and shot['site']==site and shot['active']==[1,1] and
         shot['serial']==[1,1] and shot['ack']==[1,1] and shot['motions'] and shot['contacts']==1 and
         shot['shots']==[1,1] and len(shot['states'])==2 and len(set(shot['states']))==1 and
         len(shot['states'][0])==64 and not set(shot['states'][0])-set('0123456789abcdef'),
         'Unconfirmed new rack')


def check(pair,session,note,trace,observe,rejoin=None):
    from pair_continuation import settle,digest
    from native_pool import play
    from pair_sites import selected,sites
    need(os.getenv('FC_QA_PAIR_131')=='pool' and os.getenv('FC_PAIR_EYES')!='1' and
         os.getenv('FC_QA_PAIR_SHOTS')=='2','Only the short dedicated two-player trial')
    number=selected()
    room,ref=sites()[number]
    obj=f'(GetFormFromMod "{room.source()}" "{ref:06X}")'
    first=pair[0].rack()
    previous=settle(pair,first['linkRack'],first['linkSerial'])
    need(previous[0]['linkSite']==number,'Wrong table')
    counter=0
    def read(c):
        nonlocal counter
        counter+=1
        keys=('active','rest','rack','cueGuard','request')
        expr=['PlayerRef.AuxVarGetFlt "*_FC_PoolActive"','PlayerRef.AuxVarGetFlt "*_FC_PoolLinkRest"',
              'FCProspectorTableRack','PlayerRef.AuxVarGetFlt "_FC_CueGuard"',
              'PlayerRef.AuxVarGetFlt "*_FC_PoolRequest"']
        values=query_frame(c,[f'({e} + 0 * {counter*10+c.seat})' for e in expr])[1]
        return dict(zip(keys,values,strict=True),elapsed=round(time.monotonic()-began,3))
    began=time.monotonic()
    for c in pair:
        for _ in range(3):
            if read(c)['active']==0:break
            c.send('btn b press 158','command.txt')
            time.sleep(1.1)
        c.send('input clear','command.txt')
        c.send('player.SetWeaponOut 0')
    time.sleep(.8)
    closed=[read(c) for c in pair]
    observe('closed rack',players=closed)
    need(all(r['active']==0 and r['rest']>0 for r in closed),'Both seats must leave')
    for c in pair:c.send('player.AuxVarSetRef "*_FC_TourTable" '+obj)
    pair[0].send('Call (CompileScript "FilthyCasualPool/TableSeat.txt") 1')
    time.sleep(1.85)
    refused=[read(c) for c in pair]
    observe('early rematch',players=refused)
    need(all(r['active']==0 and r['rest']>0 and r['rack']==first['linkRack'] for r in refused),
         'A second rack started inside cooldown')
    stop=time.monotonic()+53
    while time.monotonic()<stop:
        time.sleep(2.7)
        cooled=[read(c) for c in pair]
        if not any(r['rest'] for r in cooled):break
    else:raise RuntimeError('Cooldown failed to end')
    observe('timer cleared',players=cooled)
    if rejoin:
        from pair_sites import move_to_table
        need(number==1,'Reconnect at the Prospector only')
        rejoin()
        # Leaving TTWVR may restore the guest's pre-join save. Return to
        # the same physical table, without setting any game or link state.
        need(move_to_table(pair,observe)==number,'Different venue after reconnect')
        time.sleep(1.85)
    for c in pair:c.send('player.AuxVarSetRef "*_FC_TourTable" '+obj)
    new=play(pair,session,note,trace,linked=True,opening_only=True,previous_rack=first['linkRack'])
    results=[new[k] for k in ('host','guest')]
    trial=dict(site=results[0]['linkSite'],rack=results[0]['linkRack'],ack=[v['linkAck']for v in results],
               shooter=new['shooter'],observer=new['observer'],
               active=[read(c)['active'] for c in pair],serial=[v['linkSerial'] for v in results],
               shots=[v['shots'] for v in results],states=[digest(v) for v in results],
               motions=new['observed'],contacts=len(new['contact']))
    observe('new rack',**trial)
    validate(previous,closed,refused,cooled,trial)
