"""Check both local inventories around a real shared rack.

TTWVR's shared mode has no NPC and pays neither player a prize. Compare
each player's own holdings, never assume the two characters own the same
things. No inventory writes, fake winner or score override.
"""
from functools import lru_cache
import math


@lru_cache(maxsize=1)
def catalog():
    from tour_cases import people,form
    prizes = [p for person in people for p in person.prizes]
    keys = tuple(p['key'] for p in prizes)
    refs = tuple(form(p['plugin'],p['form']) for p in prizes)
    if len(set(keys))!=86 or len(set(refs))!=len(prizes) or len(prizes)!=86:
        raise ValueError('Prize list changed')
    return keys,refs


def snapshot(pair,stage,observe):
    from native_truck import query_frame
    keys,refs = catalog()
    prefix = ['Player.GetAV Health','player.GetItemCount 0000000F','player.GetItemCount 00004346',
              'IsModLoaded "FC Table Tour.esp"','IsModLoaded "Filthy Sunny Stakes.esp"']
    queries = prefix + ['player.GetItemCount ('+ref+')' for ref in refs]
    queries.extend('PlayerRef.AuxVarGetFlt "'+key+'"' for key in keys)
    rows = []
    for client in pair:
        values = []
        for start in range(0,len(queries),8):
            batch = [f'({q} + 0 * {client.pid})' for q in queries[start:start+8]]
            _,v = query_frame(client,batch,lambda:None)
            values.extend(v)
        hp,caps,house,tour,stakes = values[:5]
        if tour!=1 or stakes!=1 or len(values)!=len(queries):
            raise ValueError('Missing prize source on player '+str(client.seat))
        rows.append(dict(pid=client.pid,seat=client.seat,health=hp,caps=caps,house=house,
                         cues=values[5:5+len(refs)],wins=values[5+len(refs):]))
    observe('shared inventory '+stage,keys=list(keys),players=rows)


def verify(events,players):
    def need(ok):
        if not ok:raise ValueError('Missing shared-play inventory evidence')
    start,end = 'shared inventory before','shared inventory after'
    tags = [v['label'] for v in events]
    required = ['local controls',start,'requested exchange','pool readback',end]
    need([tag for tag in tags if tag in required]==required)
    controls = events[tags.index(required[0])]['players']
    need(len(players)==len(controls)==2 and players==[v['pid'] for v in controls] and
         controls[0]['mask']==controls[1]['mask'] and controls[0]['mask'] and
         all(c.get('hands')==2 for c in controls))
    keys,_ = catalog()
    before,after = (events[tags.index(key)] for key in (start,end))
    for sample in (before,after):
        need(sample.get('keys')==list(keys) and len(sample['players'])==2)
        for i,v in enumerate(sample['players']):
            need(v['pid']==players[i] and v['seat']==i+1 and
                 len(v['wins'])==len(v['cues'])==len(keys))
            need(type(v['health']) in (int,float) and math.isfinite(v['health']) and v['health']>0)
            counts = [v['caps'],v['house'],*v['cues'],*v['wins']]
            need(all(type(a) in (int,float) and math.isfinite(a) and int(a)==a and a>=0 for a in counts))
            need(v['house']>0)
    for a,b in zip(before['players'],after['players']):
        need(all(a[k]==b[k] for k in ('caps','house','cues','wins')) and a['health']<=b['health'])
    shots = [v for v in events if v['label'] in ('shared opening shot','shared second shot')
             or v['label'].startswith('continuing shot ')]
    gear = [v for v in events if v['label']=='cue at address']
    need(len(gear)==len(shots)>=2 and {v['actor'] for v in gear}==set(players))
    for i,(shot,item) in enumerate(zip(shots,gear),1):
        need(tags.index('requested exchange')<events.index(item)<events.index(shot)<tags.index('pool readback'))
        need(item['actor']==shot['actor'] and item['seat']==players.index(shot['actor'])+1 and
             item['shot']==i and item['rack']==shot['rack'] and item['base']==0x4346 and item['drawn']==1)
    return dict(rewards=len(keys),seats=2,addresses=len(gear),unchanged=True)
