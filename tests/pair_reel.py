"""Join two current, individually verified right eyes on their common QPC clock."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image,ImageDraw

from installer_loadout import paired_result,check_linked_game
from pair_eyes import RAW,SIZE
import qa_terminal_reel as reel
from qa_terminal_reel import BRASS,LIME,IVORY,HUSH,INK,DASH,face,FPS,W,H
from qa_terminal_report import OUT,ROOT,HOST,need,sha,read
from current_set import build

RECEIPT=RAW.parent/'pair-coop-film.json'
ORIGINS=(132,1056)
TOP=118
VIEW=(860,920)  # 43:46, the same aspect as 774 by 828


def panel(shot,total,active,upnext,again):
    image=Image.new('RGB',(W,H),'#112825')
    d=ImageDraw.Draw(image)
    def label(x,y,text,pt,color=IVORY,font='mono',anchor='lm',width=1820):
        f=face(pt,font)
        need(d.textlength(text,font=f)<=width,'Oversize label',text)
        d.text((x,y),text,fill=color,font=f,anchor=anchor)
    d.rectangle((0,0,W,94),fill='#091b19')
    d.rectangle((0,92,W,96),fill=DASH)
    label(72,48,'FILTHY CASUALS',41,LIME,'heavy')
    title='Opening break' if shot==1 else 'Plays again' if again else 'Return shot'
    label(W//2,48,f'{title}   /   {shot:02} OF {total:02}',38,IVORY,'poster','mm',804)
    label(W-72,48,'TTWVR 1.3.1   /   XR SIM',28,BRASS,'mono','rm')
    for i,x in enumerate(ORIGINS):
        c=LIME if active==i else BRASS
        d.rounded_rectangle((x-9,TOP-9,x+VIEW[0]+8,TOP+VIEW[1]+8),11,fill='#050f0e',outline=c,width=3)
        for y in range(TOP+16,TOP+VIEW[1],21):
            sx=x-43 if i==0 else x+VIEW[0]+33
            d.line((sx,y,sx+14,y),fill=DASH,width=3)
        seat=('HOST','GUEST')[i]
        label(x,1083,seat,32,c,'heavy')
        label(x+131,1083,'AT THE TABLE' if active==i else 'WATCHING',26,IVORY)
        label(x+VIEW[0],1083,'RIGHT EYE',24,HUSH,'mono','rm')
    label(W//2,1125,'16 balls matched on rest   /   Remote cue alignment unverified   /   Next turn   '+('HOST','GUEST')[upnext],24,IVORY,'mono','mm')
    return image


def timeline():
    current=build()
    data=read(RECEIPT)
    live=dict(archive=current['packages']['archive']['sha256'],tour=current['packages']['powered']['sha256'],
              hostSha=HOST['hostSha'])
    need(paired_result(ROOT,data,live,'coop') and data.get('sharedRack') and data.get('reconnected'),
         'Require two live clients, shared gameplay and a successful reconnect')
    pids=[row['pid'] for row in data['clients']]
    obs=data['observations']
    n=check_linked_game(obs,pids)
    from pair_inventory import verify as verify_inventories
    need(verify_inventories(obs,pids)["addresses"]==n,'Check inventories and both players’ cues')
    need(n>=3,'Three confirmed contacts are required')
    def one(label):
        row,=[r for r in obs if r['label']==label]
        return row
    out=[]
    for i in range(1,min(3,n)+1):
        shot=one({1:'shared opening shot',2:'shared second shot'}.get(i,f'continuing shot {i}'))
        clip=one('paired eyes '+str(i))
        need(clip['shooter']==shot['actor'] and clip['rack']==shot['rack'] and clip['turn']==i
             and shot['site']==clip['site'] and len(clip['views'])==2,'Wrong shot')
        views=clip['views']
        start=max(v['start'] for v in views)+.75
        lead=[round((start-v['start'])*FPS) for v in views]
        count=min(v['n']-cut for v,cut in zip(views,lead))
        channels=clip.get('offsetsUs',[])
        need(len(channels)==2 and all(len(t)==count and t==sorted(t) and
             start+t[0]*1e-6<=clip['begin']<clip['end']<=start+t[-1]*1e-6+.2 for t in channels),
             'Missing paired source clock or incomplete stroke')
        diffs=sorted(abs(a-b)*.001 for a,b in zip(*channels,strict=True))
        need(round(diffs[-1],3)==clip['maxMs'] and round(diffs[int((len(diffs)-1)*.95)],3)==clip['p95Ms'],
             'Clock values changed')
        need(count==clip['overlap'] and 0<=clip['p95Ms']<=clip['maxMs']<=250 and clip['p95Ms']<=80,
             'Excessive time offset between source views')
        need(start<=clip['begin']<clip['end']<=start+count/FPS+.09 and count>2*FPS,'No overlapping play')
        for seat,(v,pid) in enumerate(zip(views,pids,strict=True),1):
            name=f'shot{i}-seat{seat}.mp4'
            p=RAW/name
            need(v['pid']==pid and v['file']==name and p.resolve()==p and sha(p)==v['sha256'] and
                 v['eye']=='right' and not v['audio'] and v['fps']==FPS and (v['width'],v['height'])==SIZE and
                 v['source']=='private simulator final composited stereo','Wrong source')
            info,=reel.probe(p)
            need(int(info['nb_frames'])==v['n'] and (info['width'],info['height'])==SIZE and
                 info['codec_type']=='video' and abs(float(info['duration'])-v['n']/FPS)<.05,'Wrong source length')
        active=pids.index(shot['actor'])
        out.append(dict(number=i,active=active,upnext=shot['turn'],again=bool(out and active==out[-1]['active']),
                        frames=count,skip=lead,sources=views,matched=shot['states'][0],serial=shot['serial'],
                        site=shot['site'],maxMs=clip['maxMs'],p95Ms=clip['p95Ms']))
    return live,out


def render(plan=False):
    live,shots=timeline()
    duration=sum(c['frames'] for c in shots)
    print(len(shots),'shots,',duration,'frames',round(duration/FPS,1),'seconds')
    if plan:return
    need(OUT.resolve()==OUT and RAW.resolve()==RAW,'Invalid output folder')
    dest=OUT/'Shared-table.mp4'
    manifest=dest.with_suffix('.json')
    need(dest.resolve()==dest and manifest.resolve()==manifest,'Unexpected destination')
    with TemporaryDirectory(dir=RAW) as tmp:
        d=Path(tmp)
        pieces=[]
        for c in shots:
            file=d/f"rack{c['number']}.mp4"
            art=d/'frame.png'
            panel(c['number'],len(shots),c['active'],c['upnext'],c['again']).save(art)
            cut=''.join(f'[{j+1}:v]trim=start_frame={s}:end_frame={s+c["frames"]},setpts=PTS-STARTPTS,'
                        f'scale={VIEW[0]}:{VIEW[1]}:flags=lanczos,setsar=1[s{j}];' for j,s in enumerate(c['skip']))
            cut+=(f'[0:v][s0]overlay={ORIGINS[0]}:{TOP}:shortest=1[a];[a][s1]overlay={ORIGINS[1]}:{TOP}:shortest=1,format=yuv420p[v]')
            reel.call('-loop',1,'-framerate',FPS,'-i',art,'-i',RAW/c['sources'][0]['file'],'-i',RAW/c['sources'][1]['file'],
                      '-filter_complex',cut,'-map','[v]','-an','-map_metadata','-1','-frames:v',c['frames'],
                      '-c:v','libx264','-preset','veryfast','-threads',4,'-crf',16,'-maxrate','10M','-bufsize','16M',
                      '-video_track_timescale',24000,file)
            reel.verify_movie(file,c['frames'])
            pieces.append("file '"+file.name+"'")
        index=d/'shots.txt'
        index.write_text('\n'.join(pieces)+'\n',encoding='ascii')
        joined=d/'combined.mp4'
        reel.call('-f','concat','-safe',1,'-i',index,'-map','0:v:0','-an','-c:v','copy','-movflags','+faststart',joined)
        reel.verify_movie(joined,duration)
        reel.call('-xerror','-threads',2,'-i',joined,'-f','null','-')
        joined.replace(dest)
    manifest.write_text(json.dumps(dict(sha256=sha(dest),versions=live,test=sha(RECEIPT),clips=shots,
               originX=ORIGINS,originY=TOP,view=VIEW,frames=duration,frameRate=FPS,
               scope='Two local games with simulated controllers. Each right eye aligned by recorder start. Per-shot timing differences in milliseconds.'),
               indent=2),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',action='store_true')
    render(parser.parse_args().plan)
