"""Keep selected takes from the final right eye in a fixed local review folder.
Requires a passing check, no dropped source sequence, and explicit review by
the operator before publication. These are simulator captures, never headset.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,subprocess,sys
from statistics import mean
from tour_cases import ROOT,people,rooms,require
from installer_take import RAW
OUT=ROOT/'outputs/FC-Pool-Tour'
TAKES=OUT/'film'
SOURCE='private simulator final composited stereo'
CURRENT='08d04824c55be265f0cc062180d0e3121e2d312826588b35711b3c58deff7908'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def read(p):return json.loads(p.read_text(encoding='utf-8'))

def safe(p):
    require(p.resolve()==p and not p.is_symlink(),'Unsafe path '+str(p))
    return p

def probe(p):
    data=subprocess.check_output(['ffprobe','-v','error','-of','json','-show_entries',
          'stream=codec_type,codec_name,width,height,nb_frames,avg_frame_rate,duration',p])
    return json.loads(data)['streams']

def inspect(label):
    require(re.fullmatch('[a-z0-9-]{1,42}',label),'Bad source')
    src=safe(RAW/(label+'.mp4'))
    rec=read(safe(src.with_suffix('.check.json')))
    raw=read(safe(src.with_suffix('.json')))
    frames=raw.pop('frames')
    events=rec['events']
    pid=rec['session']['pid']
    require(rec.get('accepted') and rec['videoSha256']==sha(src) and rec['sameSession'] and
        rec['reply']==[] and rec['label']==label and rec['session']['host']=='1.3.1' and rec['session']['hostSha']==CURRENT and
        len(rec['session']['archive'])==64 and rec['capture']==raw and raw['source']==SOURCE
        and raw['eye']=='right' and not raw.get('audio') and raw['ffmpegExit']==0
        and raw['encodedFrames']==rec['stereoPairs']==rec['frameCount']==len(frames)>30
        and pid==raw['pid']==events[0]['pid'] and events[0]['label']=='begin' and events[-1]['label']=='complete'
        and not rec['gaps'] and all(f['projectionViews']==2 and f['frame']==i for i,f in enumerate(frames)),
        'Incomplete or mismatched composed eye')
    return src,rec,frames

def clip(label,start=None,end=None,poster=None,tag=None,action=None,*,powered=False):
    src,data,frames=inspect(label)
    session=data['session']
    eye=data['capture']
    events=data['events']
    def event(name):
        got,=[e for e in events if e['label']==name]
        return got
    def when(name):return event(name)['t']
    case=data['case']
    fps=eye['fps']
    if case=='pan':
        e=event('entrance')
        k=e['stop']
        require(k in rooms and e['pid']==session['pid'] and e['door'] and event('door')['stop']==k
                and e['outer']==(e['leg']==0),'Missing street or door')
        stem=f'{k}-door-{e["leg"]}'
        meta=dict(kind='exterior' if e['outer'] else 'entry',stop=k,route=e['leg'],door=e['door'],
            fromCell=e['cell'],inside=e['inside'],approach=e['origin'],world=e['world'])
        a,b,c=when('entrance')+.05,when('door')-.2,when('entrance')+3.8
    elif case=='tour' and data['args'][0]=='practice':
        e=event('practice view')
        k=e['stop']
        last=event('practice end')
        status=event('tour practice')
        require(k==data['args'][1]==last['stop'] and rooms[k].enabled and
                status['active']==1 and status['generation']==e['generation']==last['generation']
                and status['seat']['tableRef']==int(e['table'],16) and e['balls']>=10,
                'No live practice rack')
        stem=k+'-practice'
        meta=dict(kind='practice',stop=k,table=e['table'],generation=e['generation'],balls=e['balls'])
        a,b,c=when('practice view')+.3,when('practice end')-.27,when('practice view')+3
    elif case=='tour' and data['args'][0]=='menu':
        e=event('tour terms')
        number=e['number']
        player=people[number-1]
        seat=event('tour activation')
        require(number==int(data['args'][1])==seat['number']==event('tour cancelled')['number']
                and seat['stop']==player.stop and e['opponent']==player.name and session.get('tour')
                and any(r['cue'] in e['terms'] and str(r['caps'])+' caps' in e['terms'] for r in player.prizes)
                and 'First win only' in e['terms'],'Missing menu terms')
        stem=f'{player.stop}-{number:02d}-menu'
        meta=dict(kind='menu',stop=player.stop,number=number,name=player.name,table=seat['table'],terms=e['terms'])
        a,b,c=when('tour terms')-4.85,when('tour terms')+4,when('tour terms')+1.4
    elif case=='tour' and data['args'][0]=='prize':
        e=event('tour owned')
        number=e['number']
        player=people[number-1]
        r=player.reward(e['level'])
        held,eventEnd=map(event,('tour drawn','tour display'))
        require(number==int(data['args'][1])==held['number']==eventEnd['number']
                and held['venue']==player.stop and e['cue']==r['cue'] and session.get('tour')
                and e['form']==held['form']==eventEnd['form'] and e['inventory'][1:]==[1,2]
                and held['weapon']==int(e['form'],16) and held['weapon']&0xffffff==r['form']
                and held['leaf'] and not held['hit'],'Unverified equipment')
        stem=f'{player.stop}-{number:02d}-cue{e["level"]}'
        meta=dict(kind='prize',stop=player.stop,number=number,name=player.name,cue=r['cue'],
            tier=e['level'],form=e['form'],inventory=e['inventory'],key=r['key'])
        a,b,c=when('tour drawn')-1.05,when('tour display')-.1,when('tour drawn')+1.8
        if powered:
            inventory=event('inventory check')
            require(not inventory['fixture'] and inventory['form']==e['form'] and inventory['count']==1 and
                    event('cue drawn')['powered'] and not event('cue away')['powered'] and
                    event('after stow')['cues']==1,'Unverified powered cue')
            a,b=when('inspection ready')-.12,when('inspect 2')+.15
            require(a<when('slide out')<c<b,'Lost the telescoping action')
    elif case=='tour' and data['args'][0] in ('full','finish') and action=='win':
        e=event('tour final')
        number=e['number']
        player=people[number-1]
        game=event('tour match')
        r=player.reward(game['level'])
        require(number==int(data['args'][1])==game['number'] and game['pid']==session['pid']
                and e['winner']==0 and e['finished'] and e['swings'] and e['rival'] and session.get('tour')
                and e['shots']==len(e['swings'])+e['rival'] and e['before'][2]==0 and
                e['after']==e['expected']==[e['before'][0]+r['caps'],max(1,e['before'][1]),2]
                and len(e['settlement'])==1 and e['settlement'][0].endswith('result=1'),'Missing win')
        stem=f'{player.stop}-{number:02d}-win{game["level"]}'
        meta=dict(kind='win',stop=player.stop,number=number,name=player.name,cue=r['cue'],tier=game['level'],
            key=r['key'],before=e['before'],after=e['after'],shots=e['shots'],resumed=e['resumed'],table=game['table'])
        a,b,c=when('tour final')-5.8,when('tour final')+.1,when('tour final')-.6
    elif case=='tour' and data['args'][0] in ('break','full'):
        e=event('tour break')
        number=e['number']
        player=people[number-1]
        choice,seat,ready=map(event,('tour choice','tour start','tour stance'))
        require(number==choice['number']==seat['number']==ready['number']==int(data['args'][1]) and
            e['identity']==ready['identity']==ready['actorRef'] and choice['opponent']==player.name
            and (ready['actorRef']&0xFFFFFF)==player.reference and ready['tableRef']==int(seat['table'],16)
            and ready['generation']==seat['generation'] and seat['balls']==10 and e['shots']==1
            and e['contact'].startswith('Native cue contact:') and ready['aligned'] and ready['started']
            and ready['alignment'] and e['alignedFrames']>=3 and seat['mode']==(4 if number in (2,3) else 2)
            and choice['stop']==player.stop and rooms[player.stop].enabled and session.get('tour'),
            'Actor, table or native contact missing')
        stem=f'{player.stop}-{number:02d}'
        impact=e['t']
        meta=dict(kind='break',stop=player.stop,number=number,name=player.name,actor='%08X'%e['identity'],
            table=seat['table'],generation=seat['generation'],alignedSamples=e['alignedFrames'],contact=e['contact'])
        a,b,c=max(when('tour stance')-.4,impact-4.5),impact+1.9,impact-.7
    else:raise ValueError(('Not a tour take',case,label))
    require(action is None or action==meta['kind'],'Wrong action')
    if start is not None:a=start
    if end is not None:b=end
    if poster is not None:c=poster
    if tag:
        require(re.fullmatch('[a-z0-9]{1,10}',tag),'Bad variant')
        stem+='-'+tag
    require(0<=a<c<b<=eye['wallSeconds'] and 1<b-a<=12,'Invalid in or out')
    if meta['kind']=='break':
        require(impact-a>1 and b-impact>.45,'Keep stance, contact and moving balls')
    first,finish,cover=[min(range(len(frames)),key=lambda i:abs(frames[i]['wallSeconds']-t)) for t in (a,b,c)]
    subset=frames[first:finish]
    ticks=[f['sourceFrame'] for f in subset]
    runs=[1]
    for p,q in zip(ticks,ticks[1:]):
        require(q>=p,'Compositor ran backwards')
        if p==q:runs[-1]+=1
        else:runs.append(1)
    require(len(runs)>=.8*len(ticks) and max(runs)<=.25*fps and
        not any(f['readRetryExhausted'] for f in subset) and len(ticks)>=fps,'Choppy or stalled take')
    meta.update(file=stem+'.mp4',poster=stem+'.jpg',source=SOURCE,eye='right',host='1.3.1',
        hostSha=CURRENT,archive=session['archive'],overlay=session.get('tour'),pid=session['pid'],
        sourceSha=data['videoSha256'],sourceFrames=len(frames),range=[first,finish],
        sourceSpan=[ticks[0],ticks[-1]],unique=len(runs),fps=fps,frames=len(subset),posterFrame=cover-first,
        width=eye['width'],height=eye['height'])
    if meta['kind']=='break':meta.update(strike=round(impact-first/fps,3))
    destination=TAKES
    if powered:
        from addon_evidence import OUT as FIELD,current
        build,entries,_=current()
        require(label in entries and data['session'].get('tour')==build['tour']
                and data['session'].get('bikes')==build['bikes'],'Wrong powered build')
        meta.update(build=build,case=label,receipt=sha(entries[label][0]))
        destination=FIELD/'venues'
    safe(destination).mkdir(exist_ok=True,parents=True)
    movie=safe(destination/meta['file'])
    still=safe(destination/meta['poster'])
    side=safe(movie.with_suffix('.json'))
    temp=[safe(destination/(stem+'.render'+suffix)) for suffix in ('.mp4','.jpg','.json')]
    require(not any(p.exists() for p in temp),'Busy render')
    if side.exists():
        old=read(side)
        require(old['file']==movie.name and old['poster']==still.name and sha(movie)==old['sha'] and sha(still)==old['imageSha'],
                'Prior cut modified externally')
    else:require(not movie.exists() and not still.exists(),'Existing media')
    try:
        subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-threads','2','-i',src,
          '-vf',f'trim=start_frame={first}:end_frame={finish},setpts=PTS-STARTPTS','-an',
          '-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-crf','15','-preset','fast',
          '-movflags','+faststart',temp[0]],check=True)
        v,=probe(temp[0])
        require(v['codec_name']=='h264' and v['width']==eye['width'] and v['height']==eye['height']
                and int(v['nb_frames'])==len(subset) and abs(float(v['duration'])-len(subset)/fps)<.05,'Bad video')
        subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-threads','2','-i',temp[0],
          '-vf',f'select=eq(n\\,{cover-first})','-frames:v','1','-q:v','2','-update','1',temp[1]],check=True)
        meta.update(sha=sha(temp[0]),imageSha=sha(temp[1]))
        temp[2].write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
        for p,target in zip(temp,[movie,still,side]):p.replace(target)
        print(stem,len(subset),'frames',len(runs),'distinct',round(movie.stat().st_size*1e-6,2),'MB')
    finally:
        for p in temp:p.unlink(missing_ok=True)
    return meta

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label',nargs='+')
    parser.add_argument('--start',type=float)
    parser.add_argument('--end',type=float)
    parser.add_argument('--poster',type=float)
    parser.add_argument('--tag')
    parser.add_argument('--action',choices=['break','win'])
    opts=parser.parse_args()
    for item in opts.label:clip(item,opts.start,opts.end,opts.poster,opts.tag,opts.action)
