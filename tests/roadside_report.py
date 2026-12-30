"""Audit live garage, gearing and suspension in the isolated motorcycle build."""
import argparse
from collections import defaultdict
import json
from math import cos, dist, isfinite, radians, remainder, sin, tau
from addon_evidence import current,qa,OUT,sha,need

def load():
    build,entries,_=current()
    events=defaultdict(list)
    review=[]
    hashes={}
    for tag,(p,r,ev) in entries.items():
        if not ev or ev[0].get('case')!='field' or ev[0]['args'][0]!='motorcycle':continue
        valid=qa.check_record(r)
        proc=r['session']['pid']
        hashes[tag]=dict(pid=proc,complete=valid,receipt=sha(p))
        if not valid:
            review.append(dict(case=tag,last=ev[-1]['label']))
            continue
        for e in ev[1:-1]:
            events[proc].append(dict(**e,case=tag))
    return build,{pid:sorted(lst,key=lambda e:e['frame']) for pid,lst in events.items()},review,hashes


def garage(steps):
    # Each result must come from the same launch. Track identity even when
    # game IDs repeat in different test saves. No guessed default fuel.
    by_id=defaultdict(dict)
    offers={}
    picks={}
    confirmed={}
    mounts={}
    declined={}
    for e in steps:
        what=e['label']
        if what=='long press':
            need(e['menu']==1001 and e['offer']['ref']==e['effect']['ref'] and e['effect']['step']=='confirm',
                 'Missing native repair prompt',e['case'])
            offers[e['case']]=e['effect']['ref']
        if what=='roadside choice':
            picks[e['case']]=e
        if what=='confirm button':
            sel=picks[e['case']]
            need(sel['method']=='controller' and sel['row']==e['row'] and sel['frame']<e['frame']
                 and 100<=e['pressMs']<400 and e['menu']==0,'Menu did not close',e['case'])
            confirmed[e['case']]=e
        if what=='aim at saddle':
            need(100<=e['pressMs']<400,'Unexpected button interval')
            mounts[e['case']]=e['item']
        if what=='machine issued':
            sel=picks[e['case']]
            method=sel.get('method','native')
            if method=='controller':
                need(e['case'] in confirmed and confirmed[e['case']]['frame']<e['frame'],
                     'Missing XR confirmation',e['case'])
            r=e['receipt']
            if sel['selected']=='Leave it':
                # The bike can offer the same interaction again before
                # the inventory queries finish. Check the actual outcome.
                need(r['step'] in ('declined','offer') and e['before']==e['after']
                     and not e['originalSuppressed'] and e['item'] in (0,'00000000')
                     and r['ref'] in (0,offers[e['case']]),'Cancel spent a can or created a bike')
                declined[offers[e['case']]]=dict(case=e['case'],cans=e['after'],method=method)
                continue
            token=e['item']
            need(token.startswith('FF') and int(token,16)==r['vehicle'],'Bike not linked',e['case'])
            row=by_id[token]
            if r['step']=='ready' and e['before']==e['after']+1:
                need(e['originalSuppressed']==1 and r['fuel']==1000 and 'bike' not in row,
                     'First fill not unique',token)
                row.update(startInput=method,declined=declined.get(r['ref']))
                row.update(bike=token,source=f"{r['ref']:08X}",initialFuel=r['fuel'],paid=1,repair=e['case'],start=e['frame'])
            elif r['step']=='ready':
                need(e['before']==e['after'] and e['originalSuppressed']==1,'Retrieve charged twice')
                if 'loadAt' in row:
                    need(row['loadAt']<=e['frame'] and row['fuel']==r['fuel'],'Retrieve lost fuel')
                    row.update(retrieve=e['case'],restoredAt=e['frame'],retrieveInput=method)
            elif r['step']=='stored' and 'bike' in row:
                need(e['before']==e['after'] and e['originalSuppressed']==0 and
                     r['ref']==int(row['source'],16),'Parked with another key')
                row.update(parked=e['case'],parkAt=e['frame'],fuel=r['fuel'],parkInput=method)
        elif what=='seat saved':
            s=e['seat']
            row=by_id[f"{s['ref']:08X}"]
            if 'bike' in row:
                need(e['stored']==s['saved'] and s['cm']!=e['first'] and not s['editing'],'Unverified seat')
                row.update(seat=s['cm'],seatCode=s['saved'],adjust=e['case'],
                           mountInput='controller' if mounts.get(e['case'])==row['bike'] else 'native')
        elif what in ('garage save','garage reload','retrieved'):
            s=e['state']
            row=by_id[s['item']]
            if 'parked' not in row:continue
            need(s['source']==row['source'] and s['fuel']==row['fuel'] and s['seat']==row['seatCode']
                 and s['stored']==(what!='retrieved') and s['cargo']>=11 and s['hp']>0,
                 'Parked contents changed',e['case'])
            if what=='garage save':
                need(row['parkAt']<e['frame'] and min(e['sizes'])>1024,'No save')
                row.update(cargo=s['cargo'],save=e['case'],saveAt=e['frame'],snapshot=s)
            elif what=='garage reload':
                need(row['saveAt']<e['frame'] and row['snapshot']==s and abs(e['prior']-e['between'])>2
                     and abs((e['hour']-e['prior']+12)%24-12)<1,'Incomplete load')
                row.update(loadAt=e['frame'],restoredHour=e['hour'])
            else:
                need(row['restoredAt']<=e['frame'] and row['snapshot']==dict(s,stored=True),
                     'Wrong cargo or fuel after retrieval')
                row.update(returned=e['case'])
        elif what=='restored':
            s=e['seat']
            row=by_id[f"{s['ref']:08X}"]
            if 'returned' in row:
                need(e['stored']==row['seatCode'] and s['cm']==row['seat'] and not s['offer'],'Saddle reset')
                row.update(remount=e['case'],remountedAt=e['frame'],
                           remountInput='controller' if mounts.get(e['case'])==row['bike'] else 'native')
    return [r for r in by_id.values() if 'remount' in r]


def corners(steps,review):
    fit={}
    traces={}
    views={}
    result=[]
    for e in steps:
        if e['label']=='separate camera':
            views[e['case']]=e['view']
        if e['label']=='chassis motion':
            need(e['columns']==['action','ms','x','y','yaw','speed','bar','fork','front','rear',
                                'bank','pitch','throttle','brake','twist'],'Unexpected bike data')
            traces[e['case']]=e['samples']
        if e['label']=='rider contact':
            fit[e['case']]=e
        if e['label']!='corner result':continue
        path=traces[e['case']]
        body=fit.get(e['case'],{})
        joint=body.get('fitMM',[])
        need(body.get('tracked') is True and len(path)+2==body.get('observations')==len(joint) and
             all(len(row)==3 and all(isfinite(d) and 0<=d<8 for d in row) for row in joint) and
             len(body.get('hipAndBootMM',[]))==3 and
             all(abs(max(col)-peak)<=.0006 for col,peak in zip(zip(*joint),body['hipAndBootMM'],strict=True)),
             'No full rider tracking or boots off the pegs',e['case'])
        need(len(path)>23 and all(a[1]<b[1] for a,b in zip(path,path[1:])) and
             all(isfinite(f) for sample in path for f in sample[1:]),'Missing road samples',e['case'])
        travel=sum(dist(a[2:4],b[2:4]) for a,b in zip(path,path[1:]))
        turns=[(b[4]-a[4]+180)%360-180 for a,b in zip(path,path[1:])]
        need(abs(e['travel']-travel)<.11 and e['travel']>90 and
             [round(sum(a for a in turns if sign*a>0),2) for sign in (-1,1)]==e['degrees'] and
             e['degrees'][0]<-1.2 and e['degrees'][1]>1.2,'Not a measured turn')
        need(min(e['palmSamples'])>=25 and min(e['palmMM'])>=0 and max(e['palmMM'])<8 and
             e['hp'][0]==e['hp'][1] and e['fuel'][0]>e['fuel'][1],'Hands, health or fuel')
        for index,field,limit in ((7,'forkRad',.05),(10,'bankRad',.006),(11,'pitchRad',.001)):
            values=[s[index]for s in path]
            need(e[field]==[min(values),max(values)] and min(values)<-limit and max(values)>limit,
                 'Motion did not reverse',field)
        # Keep centreline and total distance separate. Rocks and vehicle
        # contact can move an actor sideways without rotating the tyres.
        # A sliding segment must never qualify as a clean handling pass.
        forward=sideways=0.
        for a,b,delta in zip(path,path[1:],turns):
            angle=radians(a[4]+delta*.5)
            dx,dy=b[2]-a[2],b[3]-a[3]
            forward+=abs(dx*sin(angle)+dy*cos(angle))
            sideways+=abs(dx*cos(angle)-dy*sin(angle))
        need(forward>0,'No forward travel',e['case'])
        radii={1:(27.14663,27.14663),2:(28.87036,28.87036),3:(28.44453,28.31110)}
        wheel_path=[]
        for i,radius in zip((8,9),radii[e['frameType']]):
            arc=[remainder(b[i]-a[i],tau) for a,b in zip(path,path[1:])]
            need(len({round(s[i],2) for s in path})>8 and sum(arc)<0,'Static or reversed wheel',e['case'])
            revolutions=sum(abs(v) for v in arc)/tau
            rolled=revolutions*tau*radius
            error=abs(rolled/travel-1)
            along=abs(rolled/forward-1)
            need(along<.035,'Wheel travel disagrees with forward position',i,e['case'],along)
            wheel_path.append(dict(turns=round(revolutions,3),metres=round(rolled/69.99125,3),
                                   deltaPercent=round(100*error,3),forwardDeltaPercent=round(100*along,3)))
        if any(w['deltaPercent']>=3.5 for w in wheel_path) or abs(1-forward/travel)>=.035:
            review.append(dict(case=e['case'],last='Off-axis travel, excluded from handling passes',
                frameType=e['frameType'],metres=round(travel/69.99125,3),
                forwardMetres=round(forward/69.99125,3),lateralMetres=round(sideways/69.99125,3),
                wheelTravel=wheel_path,trace=path))
            continue
        need(max(t[13] for t in path)>.75 and max(t[12] for t in path)>.06 and
             max(t[5] for t in path)>.3 and abs(path[-1][5])<.06,'Drive/brake')
        braking=next(i for i,s in enumerate(path) if s[0]=='brake' or s[13]>.09)
        at_rest=next(i for i in range(braking,len(path)) if abs(path[i][5])<.06)
        stop=sum(dist(a[2:4],b[2:4]) for a,b in zip(path[braking:at_rest],path[braking+1:at_rest+1]))
        need(stop/69.99125<3 and all(abs(s[5])<.06 for s in path[at_rest:]),'Long stop or rollback')
        trace=[]
        for sample in path:
            phase,ms,x,y,yaw,speed,bar,fork,front,rear,bank,pitch,throttle,brake,twist=sample
            trace.append([ms-path[0][1],phase,speed,fork,bank,pitch,front,rear,throttle,brake,twist])
        result.append(dict(stopSampleMetres=round(stop/69.99125,3),
                           trackingSamples=len(joint),hipAndBootMM=body['hipAndBootMM'],
                           view=views.get(e['case'],'rider'),trace=trace,wheelTravel=wheel_path,
                           brakeWindowMs=path[at_rest][1]-path[braking][1],
                           **{k:v for k,v in e.items()if k not in ('label','t')},
                           samples=len(path),metres=round(travel/69.99125,3)))
    return result


def gears(steps):
    shots=defaultdict(list)
    rides=[]
    result=[]
    for e in steps:
        name=e['case']
        if e['label']=='ride result':
            a,b=e['fuel']
            need(e['creep']<3.5 and (a>b>=0 and e['distance']>13 or a==b==0 and e['distance']<3),
                 'Unconfirmed engine or uncommanded travel')
            rides.append({k:v for k,v in e.items() if k not in ('label','t')})
        if e['label'] in ('transmission','gearbox selected','no clutch','gear change'):
            shots[name].append(e)
    for name,log in shots.items():
        entry=log[0]
        mode=log[1]['mode']
        need(entry['label']=='transmission' and log[1]['label']=='gearbox selected' and
             mode==(entry['mode']+1)%3 and log[1]['gear']==1 and log[1]['held']==[1,1],
             'Wrong mode change',name)
        shifts=[]
        if mode==1:
            need(log[2]['label']=='no clutch' and log[2]['gear']==1 and log[2]['clutch']<.05,
                 'Clutch bypass',name)
            for t in log[3:]:
                need(t['item']==entry['item'] and t['clutch']>.78 and t['held']==[1,1] and
                     abs(t['speed'])<.09 and not t['engine'],'Unexpected motion')
                shifts.append(t['gear'])
            need(shifts==[2,3,4,3,2,1,0,-1,0,1],'Missing shift')
        result.append(dict(case=name,bike=entry['item'],model=entry['model'],mode=mode,shifts=shifts))
    return rides,result


def safety(steps):
    by_name=defaultdict(dict)
    for e in steps:by_name[e['case']][e['label']]=e
    result=[]
    for k,v in by_name.items():
        if 'cutoff result' in v:
            r=v['cutoff result']
            a,b,c=(v[t] for t in ('cutoff motion','cutoff dropped','cutoff stop'))
            name=r['test']
            need(r['mode']=={'manual':1,'trigger':2,'reverse':0}[name] and
                 all(s['item']==r['ref'] and s['mode']==r['mode'] for s in (a,b,c)) and
                 a['throttle']>.15 and abs(a['speed'])>.21 and
                 b['held']==([0,0] if name=='reverse' else [1,0]) and not b['throttle'] and not b['ready'] and
                 c['brake']>.8 and not c['throttle'] and not c['engine'] and abs(c['speed'])<.07 and
                 r['rearmed'] and not r['neutral'] and r['health'][0]==r['health'][1],
                 'Failed stop or neutral interlock',k)
            if name=='trigger':
                t=v['power still held']
                need(t['held']==[1,1] and not t['ready'] and not t['throttle'] and abs(t['speed'])<.06,
                     'Grip restarted a held trigger')
            result.append(dict(case=k,model=b['model'],check=name+' cutoff',rolling=a['speed'],
                               afterRelease=b['throttle'],lever=c['brake'],stopSpeed=c['speed']))
        if 'backing result' in v:
            a,b,c,end=(v[t]for t in ('reverse selected','reverse motion','held through stop','reset throttle'))
            r=v['backing result']
            need(len({s['item'] for s in (a,b,c,end)})==1 and a['gear']==b['gear']==-1 and
                 b['mode']==0 and b['speed']<-.24 and c['gear']==1 and c['twist']>9 and
                 abs(c['speed'])<.06 and not c['ready'] and not c['engine'] and end['ready'] and
                 r['hp'][0]==r['hp'][1] and r['fuel'][0]>r['fuel'][1] and r['creep']<3.5,
                 'Reverse exit did not lock out the throttle',k)
            result.append(dict(case=k,model=r['model'],check='reverse',backedMetres=round(r['reverse']/69.99125,3),
                               twistDeg=c['twist'],stopSpeed=c['speed'],stopEffort=c['engine'],hp=r['hp']))
        if 'relatched' in v and 'throttle dropped' in v:
            a,b,c,end=(v[t]for t in ('release rolling','throttle dropped','left lever','relatched'))
            need(len({s['item'] for s in (a,b,c,end)})==1 and a['speed']>.19 and a['engine']>.1 and
                 b['held']==c['held']==[1,0] and not b['engine'] and not b['ready'] and
                 c['brake']>.7 and abs(c['speed'])<.06 and end['held']==[1,1] and end['ready'] and
                 abs(end['twist'])<1 and not end['engine'] and abs(end['speed'])<.06,
                 'Unsafe grip release',k)
            result.append(dict(case=k,model=b['model'],check='throttle release',rolling=a['speed'],
                               afterRelease=b['engine'],stopSpeed=c['speed'],afterRegrip=end['engine']))
    return result


def collect(finish=False):
    build,sessions,review,hashes=load()
    report=dict(build=build,garage=[],handling=[],drive=[],gearbox=[],safety=[],review=review,receipts=hashes,
                scope='Private XR simulator on a local 8b install. Outdoor riding and seated input only.',
                measured='Distances in metres use 69.99125 world units per metre. Braking starts at the first sample in the brake phase. It can miss the onset between samples.')
    report['traceColumns']=['elapsedMs','action','speedMps','forkRad','bankRad','pitchRad',
                            'frontRad','rearRad','throttle','brake','gripDegrees']
    for pid,events in sessions.items():
        riding,transmission=gears(events)
        for key,sequence in (('drive',riding),('gearbox',transmission),('handling',corners(events,review)),('garage',garage(events)),('safety',safety(events))):
            report[key].extend(dict(pid=pid,**part) for part in sequence)
    if finish:
        need(any(all(r.get(k)=='controller' for k in ('startInput','mountInput','parkInput',
                 'retrieveInput','remountInput')) and (r.get('declined') or {}).get('method')=='controller'
                 for r in report['garage']),'Decline, repair, both mounts, park and retrieve require XR controls')
        need({row['check']for row in report['safety']}=={'reverse','throttle release','manual cutoff','trigger cutoff','reverse cutoff'},'Incomplete guard checks')
        need({row['frameType']for row in report['handling'] if row['view']=='rider'}=={1,2,3},'Ride all three frames')
        need(any(d['fuel']==[0,0] for d in report['drive']),'Empty tank')
        need({d['mode']for d in report['drive'] if d['fuel'][0]>0}=={0,1,2},'Powered rides in all modes')
        need({d['mode']for d in report['gearbox']}=={0,1,2},'Transmission tests')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    report=collect(args.publish)
    print('Garage',len(report['garage']),'rides',len(report['drive']),'modes',len(report['gearbox']),
          'scenarios for review',[(r['case'],r['last']) for r in report['review']])
    for c in report['handling']:
        print(c['case'],c['metres'],'metres',c['degrees'],'deg',c['palmMM'],'mm',
              c['stopSampleMetres'],'m to stop')
    if args.publish:
        path=OUT/'Road-Test.json'
        need(path.resolve()==path and OUT.resolve()==OUT,'Unexpected QA destination')
        path.write_text(json.dumps(report,indent=2),encoding='utf-8')
