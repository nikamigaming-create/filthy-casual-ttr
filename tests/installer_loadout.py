"""Validate native identities for this checkout's *isolated* playtest profile."""
import hashlib
import json
import math
import re
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

import installer_independent as inventory

# Ascending order in the private profile after filtering by selected modules.
# Do not prescribe absolute form IDs to a player's normal mod list.
ORDER=tuple(s.casefold() for s in (
    'Filthy Saloon Supplies.esp','RobCo Eyebot.esp','Filthy Casual Pool.esp',
    'Filthy Casual Pool Equipment.esp','Filthy Casual Faction Company.esp',
    'Filthy Sunny Stakes.esp','Filthy Casual Controls Book.esp','Filthy City Plans.esp',
    'FCArchery.esp','FCEasyPeasy.esp','FCSaloonNine.esp','FC Table Tour.esp',
    'RobCo Filthy QA Terminal.esp'))


def correct_order(observed):
    if not isinstance(observed,dict):return False
    if not all(isinstance(k,str) and type(i) is int and 0<i<255 for k,i in observed.items()):return False
    index={n.casefold():i for n,i in observed.items()}
    if len(observed)!=len(index) or len(index)!=len(set(index.values())):return False
    if not index.keys()<=set(ORDER):return False
    actual=sorted(index,key=index.get)
    return actual==[k for k in ORDER if k in index]


def simulator_digest(root):
    config=root/'xrsim/runtime.json'
    path=json.loads(config.read_bytes())['runtime']['library_path']
    dll=root/'xrsim/build/bvr_xrsim32.dll'
    if (config.parent/path).resolve()!=dll:raise ValueError('Use the checkout XR simulator')
    return hashlib.sha256(dll.read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def base_files(package,digest):
    if hashlib.sha256(package.read_bytes()).hexdigest()!=digest:raise ValueError('Different ZIP')
    with ZipFile(package) as z:
        inventory.verify_payload(z.namelist())
        return [(name.split('/',1)[0],name.rsplit('/',1)[1].casefold(),hashlib.sha256(z.read(name)).hexdigest())
                for name in z.namelist() if name.casefold().endswith(('.dll','.esp'))]


def selected_files(files,route,choices):
    if route=='custom':
        request=set(choices.split(','))
        if not request<=inventory.MODULES or len(request)!=len(choices.split(',')):raise ValueError('Invalid custom selection')
    else:
        routes={'quick':inventory.QUICK,'extended':inventory.EXPANDED,'all':inventory.MODULES}
        if choices or route not in routes:raise ValueError('Unknown route or choices')
        request=routes[route]
    selected=inventory.expected(request)
    modules={}
    plugins=set()
    for folder,name,digest in files:
        if folder not in selected:continue
        if name.endswith('.dll'):
            if name in modules:raise ValueError('Repeated runtime library')
            modules[name]=digest
        else:plugins.add(name)
    return modules,plugins


def check_linked_game(observations,players):
    """Require a continuous, ordered exchange with actual matching ball states."""
    from pair_sites import sites
    def need(ok):
        if not ok:raise ValueError('Uncorroborated shared rack')
    def digest(values):
        need(type(values) is list and len(values)==2 and values[0]==values[1] and
             type(values[0]) is str and len(values[0])==64 and not set(values[0])-set('0123456789abcdef'))
        return values[0]
    def one(label):
        hits=[row for row in observations if row.get('label')==label]
        need(len(hits)==1)
        return hits[0]
    need(len(players)==len(set(players))==2)
    request=one('requested exchange')
    count,site=request.get('shots'),request.get('site')
    need(type(count) is int and count in (2,3,4) and type(site) is int and site in sites())
    if site!=1:
        venue=one('shared venue')
        r,ref=sites()[site]
        text=venue.get('reference','')
        need(venue.get('players')==players and venue.get('site')==site and venue.get('stop')==r.stop and
             type(text) is str and re.fullmatch(r'[0-9a-fA-F]{8}',text) and text[:2].upper()!='FF' and
             int(text,16)&0xffffff==ref and observations.index(venue)<observations.index(request))
    else:
        need(not any(v.get('label')=='shared venue' for v in observations))
    names=['shared opening shot','shared second shot','continuing shot 3','continuing shot 4']
    expected=['requested exchange']
    if any(v.get('label')=='scratch attempt' for v in observations):
        from pool_table import POCKETS
        trial=one('scratch attempt')
        need(observations.index(request)<observations.index(trial)<observations.index(one(names[0])) and
             trial.get('pocket') in [list(p) for p in POCKETS] and
             trial.get('seat')==players.index(one(names[1])['actor'])+1)
    actor=serial=scratch=0
    rack=one(names[0]).get('rack')
    need(type(rack) is int and 1<=rack<8192)
    states=set()
    placements=set()
    for index,label in enumerate(names[:count],1):
        if index==3:
            pulse=one('renewed rack')
            expected.append('renewed rack')
            matrix=pulse.get('heartbeats',[])
            need(pulse.get('serial')==serial and pulse.get('actor')==actor+1 and
                 len(matrix)==2 and all(len(row)==2 for row in matrix) and
                 all(type(v) in (int,float) and 3<=v<1024 and int(v)==v for row in matrix for v in row) and
                 len({v for row in matrix for v in row})==1)
        if scratch:
            key=f'placement before {index}'
            placed=one(key)
            expected.append(key)
            serial+=1
            need(placed.get('serial')==serial and placed.get('actor')==players[actor] and
                 placed.get('rack')==rack and placed.get('site')==site and placed.get('play')==2 and
                 placed.get('seat')==actor+1 and placed.get('turn')==actor and
                 placed.get('ack')==[serial,serial] and placed.get('before')==1 and placed.get('after')==0)
            need(placed.get('ms')==173)
            for key,live in [('whiteBefore',0),('whiteAfter',1)]:
                white=placed.get(key)
                need(type(white) is list and len(white)==2 and white[0]==white[1] and
                     type(white[0]) is list and len(white[0])==3 and white[0][2]==live and
                     all(type(n) in (int,float) and math.isfinite(n) for n in white[0]))
            # Match the loaded pool scripts' pocket and ValidPosition bounds.
            from pool_table import POCKETS
            x,y,_=placed['whiteBefore'][0]
            # cloth::mouth checks the six radii and the full rectangular edge.
            need(any((x-a)**2+(y-b)**2<841 for a,b in POCKETS) or
                 x<0 or x>1000 or y<0 or y>500)
            x,y,_=placed['whiteAfter'][0]
            need(14<=x<=986 and 14<=y<=486 and
                 (38<=y<=462 or (38<=x<=962 and abs(x-504)>=38)))
            placements.add(digest(placed.get('balls')))
        serial+=1
        v=one(label)
        expected.append(label)
        need(v.get('actor')==players[actor] and v.get('visitor')==players[1-actor] and
             v.get('balls')==16 and v.get('contacts',0)>0 and v.get('moved') is True and
             v.get('turn') in (0,1) and v.get('serial')==serial and v.get('site')==site and
             v.get('rack')==rack and v.get('ack')==[serial,serial] and v.get('inhand') in (0,1))
        need(index>1 or v.get('actor')==players[0])
        states.add(digest(v.get('states')))
        actor,scratch=v['turn'],v['inhand']
    need(not placements.intersection(states))
    need(len(states)==count and {one(k)['actor'] for k in names[:count]}==set(players))
    expected.append('pool readback')
    need([v['label'] for v in observations if v['label'] in names+expected or
          v['label'].startswith(('placement before ','continuing shot ','renewed rack'))]==expected)
    finals=one('pool readback')['players']
    need(len(finals)==2)
    for seat,final in enumerate(finals,1):
        need(final.get('mode')==4 and final.get('linkSeat')==seat and final.get('linkRack')==rack and
             final.get('linkSite')==site and final.get('balls')==16 and final.get('turn')==actor and
             final.get('shots')==count and final.get('inhand')==scratch and final.get('linkReady')==1 and
             final.get('linkPlay')==1 and all(final.get(k)==0 for k in
                 ('moving','shotPending','finished','equipmentPause','linkFinishing')) and
             final.get('linkCanAct')==int(actor==seat-1) and final.get('linkAck')==final.get('linkSerial')==serial)
    return count


def check_shared_drive(observations,mode):
    from pair_transport import check_drive
    keys=['exterior ready','host boarded','remote vehicle','driver controls','drive samples','shared drive']
    rows=[v for v in observations if v.get('label') in keys]
    if [v['label'] for v in rows]!=keys:raise ValueError('Incomplete or unordered vehicle evidence')
    world,local,other,driver,data,summary=rows
    if world.get('sameWorld') is not True or driver.get('hands')!=[1,1]:
        raise ValueError('No shared exterior or driver controls')
    for k,vehicle in [('ref',local),('remote',other)]:
        ref=vehicle.get('ref')
        if (vehicle.get('kind')!=mode or type(ref) is not str or not re.fullmatch('[0-9a-fA-F]{8}',ref) or
                (k=='ref' and not ref.startswith('FF')) or
                not int(ref,16) or data.get(k)!=ref):
            raise ValueError('Different vehicles')
    expected=check_drive(data['samples'])
    if summary!=dict(label='shared drive',kind=mode,**expected):raise ValueError('Shared ride is unproven')


def check_rejoin(observations):
    labels=[v['label'] for v in observations]
    statuses=[v for v in observations if v['label']=='rejoin status']
    if (labels.count('reconnected')!=1 or 'reconnect stopped' in labels or
            labels[-5:]!=['rejoin status']*4+['reconnected'] or len(statuses)!=4 or
            [s.get('seat') for s in statuses]!=[1,2,1,2]):
        raise ValueError('Incomplete or unordered rejoin')
    end=observations[-1]
    for v in statuses:
        if (v.get('stage')!=2 or v.get('info')!=1 or
                any(type(v.get(k)) is not int or v[k]<=0 for k in ('bones','poses','peer')) or
                any(not re.fullmatch('[A-Fa-f0-9]{8}',str(v.get(k))) or not int(v[k],16) for k in ('body','cell'))):
            raise ValueError('No bound remote actor')
    if (len({v['cell'] for v in statuses})!=1 or
            end.get('start')!=[x['poses'] for x in statuses[:2]] or
            end.get('end')!=[x['poses'] for x in statuses[2:]]):
        raise ValueError('Rejoin readbacks disagree')
    for a,b in zip(statuses[:2],statuses[2:]):
        if (a['poses']>=b['poses'] or a['peer']!=b['peer'] or a['body']!=b['body'] or
                (a['peer']<2 if a['seat']==1 else a['peer']!=1)):
            raise ValueError('No renewed stream')


def check_returned_break(events,pids):
    """A completed cooldown, new peer samples, then a real fresh opening stroke."""
    from pair_rematch import validate
    tags=[e['label'] for e in events]
    def need(ok):
        if not ok:raise ValueError('Missing post-rejoin opening shot')
    keys=['pool readback','closed rack','early rematch','timer cleared','reconnected','new rack']
    need([v for v in tags if v in keys]==keys and tags[-1]=='new rack' and
         'reconnect stopped' not in tags and tags.count('rejoin status')==4)
    end=tags.index('reconnected')
    need(end-5==tags.index('timer cleared'))
    check_rejoin(events[:end+1])
    shot=events[-1]
    need([shot.get('shooter'),shot.get('observer')]==pids)
    gear=[row for row in events[end+1:] if row['label']=='cue at address']
    need(len(gear)==1 and gear[0]['actor']==pids[0] and gear[0]['seat']==gear[0]['shot']==1 and
         gear[0]['rack']==shot['rack'] and gear[0]['base']==0x4346 and gear[0]['drawn']==1)
    rows=[events[tags.index(k)]['players'] for k in keys[:4]]
    try:
        validate(*rows,shot)
    except RuntimeError as exc:
        raise ValueError('Invalid returned rack') from exc


def paired_result(root,record,live,mode):
    """Only the isolated two-seat gameplay selection. Grade movement separately from shared play."""
    def check(ok,reason):
        if not ok:raise ValueError(reason)
    check(record.get('mode')==mode and record.get('archive')==live['archive'] and
          record.get('host')==live['hostSha'] and record.get('tour')==live.get('tour') and
          record.get('omitted')==['Support'],'Different multiplayer selection')
    archive=root/'outputs/Filthy Casuals TTWVR 1.3.1 - Terminal.zip'
    mods,plugins=selected_files(base_files(archive,live['archive']),'all','')
    mods.pop('000_filthycasualssupport.dll')
    mods.update({'ttwvr.dll':live['hostSha'],'bvr_xrsim32.dll':simulator_digest(root)})
    robot=hashlib.sha256((root/'build/qa-pair/FCEasyPeasy.dll').read_bytes()).hexdigest()
    check(record.get('qaOnly')==dict(robot=robot,secondImage='3217997145d4d9f57625fcb2005bd2540b6f1b045bae0ed9e1beb9c80aea40d7'),
          'Unverified test harness')
    mods['fceasypeasy.dll']=robot
    if record.get('tour'):plugins.add('fc table tour.esp')
    if mode=='motorcycle':
        stamp=root/'build/vehicle-vr/roadside-local.json'
        digest=hashlib.sha256(stamp.read_bytes()).hexdigest()
        check(record.get('bikes')==live.get('bikes')==digest,'Wrong local motorcycle builds')
        vehicle,=[v for n,v in json.loads(stamp.read_bytes())['files'].items() if n.casefold().endswith('.dll')]
        mods['filthycasualvehicles.dll']=vehicle
    else:
        check(not record.get('bikes'),'Unexpected motorcycle overlay')
    seats=record['clients']
    check(len(seats)==2 and seats[0]['pid']!=seats[1]['pid'] and seats[0]['plugins']==seats[1]['plugins'],
          'Different seat selections')
    for c in seats:
        check(type(c.get('pid')) is int and c['pid']>0 and c.get('modules')==mods and
              correct_order(c['plugins']) and {n.casefold() for n in c['plugins']}==plugins,'Different seat loadout')
    if record.get('passed') is False:return False
    check(all(record.get(x) is True for x in ('hostRequested','hostAcknowledged','passwordConfirmed','bindReport',
          'joinRequested','connected','disconnected','passed')) and record.get('bindConflict') is False and
          record.get('voiceRequests')==[True,True] and record.get('departure')==['offline','offline'],'Unconfirmed session')
    check(len(record['before'])==len(record['after'])==2,'Missing position samples')
    for i,(a,b) in enumerate(zip(record['before'],record['after'])):
        check(a['peer']==b['peer']==2-i and a['body']==b['body'] and int(a['body'],16)>0 and
              min(a['bones'],b['bones'])>0 and 0<a['poses']<b['poses'] and int(a['cell'],16) and int(b['cell'],16),
              'Inactive remote player')
    for phase in ('before','after'):
        check(record[phase][0]['cell']==record[phase][1]['cell'],'Different play areas')
    if mode=='modules':
        from pair_local import verify as verify_inputs
        verify_inputs(record['observations'],[c['pid'] for c in seats])
    if mode in ('truck','motorcycle'):
        check_shared_drive(record['observations'],mode)
    if record.get('sharedRack'):
        check_linked_game(record['observations'],[c['pid'] for c in seats])
    if record.get('returnTrial'):
        check(mode=='pool' and record.get('reconnected') and record.get('sharedRack'),'No returning guest')
        check_returned_break(record['observations'],[c['pid'] for c in seats])
    elif record.get('reconnected'):
        check_rejoin(record['observations'])
        if record.get('sharedRack'):
            tags=[v['label'] for v in record['observations']]
            check(tags.count('pool readback')==1 and tags.index('pool readback')<len(tags)-5,
                  'Rejoin not observed after gameplay')
    return True
