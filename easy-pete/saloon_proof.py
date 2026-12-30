"""Save compact receipts only after checking the corresponding final-eye take."""
import csv,json,re,sys
from pathlib import Path
import numpy as np
from rack_report import check_eye,get,report,verify,work
from movie import read,evidence,run,inspect,outputs
import saloon,installer,shutil

def result(mode,pid):
    receipt=get('check-saloon-'+mode+'.json')
    assert receipt['mode']=='saloon-'+mode and receipt['pid']==pid
    assert receipt['completed'] and receipt['profileRestored'] and receipt['savePairUnchanged']
    assert not receipt['forced'] and not receipt['launcherTimeout']
    return receipt

def challenge():
    survey=get('survey.json')
    name=survey['opponent']
    assert survey['visit'] and survey['viaTable'] and not survey.get('prematureCancel')
    assert survey.get('playerContact') and (survey.get('opponentReply') or survey.get('playerRetained') or (work/'pool-result.json').exists())
    t,pid,right=check_eye('right')
    t2,pid2,stereo=check_eye('stereo')
    assert pid==pid2 and abs(t2-t)<.5
    metadata=result(name,pid)
    assert metadata['archive']==installer.digest(saloon.OUTPUT)
    track=list(csv.DictReader((work/'pool-contact.csv').open()))
    impact=[row for row in track if float(row['speed'])>0]
    assert len(impact)==1 and int(impact[0]['latched'])
    sample=impact[0]
    time=int(sample['qpc'])/1e7-t
    assert 0<time<right['duration']
    gap=np.linalg.norm([float(sample['tip'+axis])-float(sample['ball'+axis]) for axis in 'XYZ'])
    assert gap<4.5
    raw=work/'guest-events.csv'
    played=list(csv.reader(raw.open())) if raw.exists() else []
    hits=[(round(int(e[0])/1e7-t,3),int(e[2]),int(e[5])+1) for e in played if e[1]=='hit']
    assert name=='sunny' or len(hits)>=1
    assert all(h[1]==(1 if name=='chet' else 0) for h in hits)
    if survey.get('opponentReply') and name!='sunny':assert hits[-1][0]>time and hits[-1][2]==survey['opponentReply']
    info=dict(run=metadata,**{k:v for k,v in survey.items() if not str(k).isdigit() and k!='camera'},
              right=right,stereo=stereo,contacts=hits,
              timing=[(e[1],round(int(e[0])/1e7-t,3)) for e in played if e[1] in ('unseen','resumed','spot')],
              player=dict(seconds=round(time,3),speedMps=float(sample['speed']),gapUnits=round(float(gap),4)))
    if name=='sunny':
        # The regular Sunny game uses the base pool module's contact logger.
        trace=(work/'survey-log.txt').read_text()
        contacts=re.findall(r'Native cue contact: time=([.\d]+) gap=([.\d-]+) lateral=([.\d-]+)',trace)
        assert len(contacts)>=int(survey['playerContact'])-1+bool(survey.get('opponentReply'))
        info['sunnyCue']=[dict(clock=float(c),gap=float(g),lateral=float(h)) for c,g,h in contacts]
        assert all(4.42<v['clock']<4.95 and abs(v['gap'])<4.5 and abs(v['lateral'])<4.5 for v in info['sunnyCue'])
    if (work/'pool-chalkboard.json').is_file():
        chalk=get('pool-chalkboard.json')
        info['board']={k:chalk.get(k) for k in ['page','guest','ready','label','scores']}
    if any(q[1]=='line' for q in played):
        logs=report(name)
        lines=[q for q in logs['events'] if q['tag']=='line']
        for e in lines:
            if e['key']!=26:assert e.get('correlation',0)>.2 and e['consistent']>=2
        info['lines']=lines
    print('Verified',name,info['player'],hits,info.get('board'),info['timing'])
    label=name+('-human' if not survey['withRobot'] else '')+'-'+survey['controls']
    path=outputs/'EZ-PZ-Challenges-QA.json'
    current=json.loads(path.read_bytes()) if path.exists() else {}
    current[label]=info
    path.write_text(json.dumps(current,indent=2)+'\n')

def stereo_copy(data,path):
    samples=round(data['stereo']['frames']*48000/data['stereo']['fps'])
    delta=round(data['offset']*48000)
    audio=(f'adelay={-delta}S:all=1,' if delta<0 else f'atrim=start_sample={delta},asetpts=PTS-STARTPTS,')
    audio+=f'apad=whole_len={samples},atrim=end_sample={samples}'
    run('-i',work/'stereo.mp4','-i',work/'right.mp4','-map','0:v:0','-map','1:a:0','-c:v','copy',
        '-af',audio,'-c:a','aac','-b:a','192k','-movflags','+faststart',path)

def save(prefix,receipt,data,porch=False):
    files=[prefix+'-Full.mp4',prefix+'-Stereo.mp4']
    staged=work/'proof'
    staged.mkdir(exist_ok=True)
    try:
        shutil.copyfile(work/'right.mp4',staged/files[0])
        stereo_copy(data,staged/files[1])
        data['videos']={}
        for key,name in zip(('right','stereo'),files):
            dest=staged/name
            if porch:
                eye=data[key]
                data['videos'][name]=inspect(dest,eye['width'],eye['height'],eye['frames'])
            else:
                run('-xerror','-i',dest,'-f','null','-')
                data['videos'][name]=dict(sha256=installer.digest(dest),size=dest.stat().st_size)
        for name in files:(staged/name).replace(outputs/name)
        (outputs/receipt).write_text(json.dumps(data,indent=2)+'\n')
    finally:
        for name in files:(staged/name).unlink(missing_ok=True)
        staged.rmdir()
    print(data['videos'])

def porch():
    r,s=read('right'),read('stereo')
    data,stop=evidence(r,s,voice_build=saloon.BUILD/'robot',archive=saloon.OUTPUT,
                       laughs=(4.9664,5.2319,5.4984,5.8671))
    data['run']=result('porch',r['pid'])
    assert data['run']['archive']==data['archive']
    data['offset']=s['t0']-r['t0']
    print(data['lines'])
    save('EZ-PZ-Goodsprings','EZ-PZ-Goodsprings-QA.json',data,True)

def feature():
    data=verify(report())
    data['run']=result('watch',data['run']['pid'])
    assert data['run']['archive']==installer.digest(saloon.OUTPUT)
    survey=get('survey.json')
    assert survey['withRobot'] and survey['viaTable'] and not survey.get('prematureCancel')
    data['source']='Independent spectator using both final compositor eyes of xrsim, game-process sound'
    data['camera']=dict(localAvatarCulled=survey.get('spectatorCull')==1,
                        localAvatarRestored=survey.get('restoredBody'),
                        shots=[(round(t-data['start'],3),label) for t,label,*_ in survey['camera']])
    data['board']=get('pool-chalkboard.json')
    data['released']=survey['released']
    save('EZ-PZ-vs-Sunny','EZ-PZ-Saloon-QA.json',data)

if __name__=='__main__':
    {'challenge':challenge,'watch':feature,'porch':porch}[sys.argv[1]]()
