"""Filthy Casuals. Build an exterior-first reel from the private right-eye tour."""
import argparse
import json
import subprocess
import cv2
from addon_evidence import OUT, current, need, read, sha
from tour_cut import safe, probe
from tour_gallery import export
from tour_preview import backing, board


FPS=24
WIDTH,HEIGHT=2048,1152
LEFT,TOP=508,24
ORDER=('gs','meg','nine','wrangler','king','tops','riv','ten')


def wrap(text):
    words=text.split()
    if len(text)<10 or len(words)==1:return text
    i=min(range(1,len(words)),key=lambda j:abs(len(' '.join(words[:j]))-len(' '.join(words[j:]))))
    return ' '.join(words[:i])+'|'+' '.join(words[i:])


def edits(guide,all_players=False):
    """Never include an interior from another venue or start with the table."""
    index={v['stop']:v for v in guide["roster"]}
    shots=[]
    def add(m,secs,title,caption,bottom,badge,center=None):
        need(m['stop']==k and m['fps']==FPS,'Missing entrance or different venue or rate')
        need((m['width'],m['height'])==(1032,1104),'Unexpected view resolution')
        count=min(m['frames'],round(FPS*secs))
        offset=m.get('posterFrame',m['frames']//2) if center is None else center
        start=max(0,min(m['frames']-count,round(offset-.53*count)))
        need(start<=offset<start+count and count>=FPS,'Short or mistimed shot')
        shots.append(dict(file=m["file"],stop=k,kind=m["kind"],first=start,frames=count,sha=m['sha'],
                          pid=m["pid"],number=m.get("number"),receipt=m['receipt'],
                          board=[venue['region'].upper(),wrap(title),caption,bottom,badge]))
    for k in dict.fromkeys((*ORDER,*index)):
        if k not in index:continue
        venue=index[k]
        players=[p for p in venue['players'] if p['shot']]
        if not players and not (all_players and venue.get('practice')):continue
        need(venue['steps'] and all(venue['steps']),'No complete exterior sequence')
        if not all_players and k not in ORDER and len(shots)>=10:continue
        title=venue['title'].split(' / ')[-1]
        for i,m in enumerate(venue['steps']):
            need(m['route']==i and m['kind']==('entry' if i else 'exterior'),'Unmatched entrance')
            place=venue['title'].split(' / ')[0] if i==0 else m['inside']
            add(m,1.9 if i else 3.15,place,'INSIDE' if i else 'FROM OUTSIDE',title,
                f"{venue['tables']} TABLE"+('S' if venue['tables']!=1 else ''))
        if not players:
            m=venue["practice"]
            add(m,3.3,'Open table',title,'No local challenge','PRACTICE')
            continue
        if not all_players:
            players.sort(key=lambda p: (not any(r['shot'] for r in p['prizes']),p['number']!=3))
            players=players[:2 if k in ('gs','meg','nine') else 1]
        for p in players:
            shot=p['shot']
            need(shot['number']==p['number'] and shot['kind']=='break','Mismatch in roster')
            r=next((x for x in p['prizes'] if x['shot']),p['prizes'][0])
            add(shot,3.75 if all_players else 4.15,p['name'],title,r['cue'],
                f"+{r['caps']} CAPS",round(shot['strike']*FPS))
            if r['shot']:
                add(r['shot'],4.15,r['cue'],'CUE PREVIEW',p['name'],f"+{r['caps']} CAPS")
    return shots


def canvas(base,panel):
    # Scale the card stock, leave every game pixel at its recorded size.
    image=cv2.resize(board(base,*panel),(WIDTH,HEIGHT),interpolation=cv2.INTER_CUBIC)
    for pad,color in ((8,(30,70,98)),(5,(82,188,255)),(3,(28,35,9)),(1,(41,91,96))):
        cv2.rectangle(image,(LEFT-pad,TOP-pad),(WIDTH-LEFT+pad-1,HEIGHT-TOP+pad-1),color,2)
    return image



def make(roster=False,plan=False):
    export(True)
    live,_,_=current()
    guide=read(OUT/'tour.json')
    need(guide["build"]==live,'Guide is stale')
    shots=edits(guide,roster)
    need(shots and shots[0]["kind"]=="exterior",'Shoot the street first')
    people=[s["number"] for s in shots if s["kind"]=="break"]
    need(len(people)==len(set(people)),'Repeated player')
    if roster:need(len(people)==guide['stats']['filmed'],'Missing filmed challenger')
    root=safe(OUT/'venues')
    frames=sum(s["frames"] for s in shots)
    stem='Players' if roster else 'Table-Tour'
    print(stem,len(people),'players',len(shots),'cuts',round(frames/FPS,1),'seconds')
    if plan:
        print(' '.join(s["file"][:-4] for s in shots))
        return
    base=backing()
    target=safe(OUT/(stem+'.mp4'))
    meta=safe(target.with_suffix('.json'))
    tmp=safe(OUT/(stem+'.render.mp4'))
    proof=safe(OUT/(stem+'.writing.json'))
    if target.exists():need(meta.is_file() and read(meta)['sha']==sha(target),'Unmanaged cut')
    need(not tmp.exists() and not proof.exists(),'Another render')
    cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-video_size',f'{WIDTH}x{HEIGHT}',
         '-framerate',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','4','-crf','17',
         '-pix_fmt','yuv420p','-preset','veryfast','-movflags','+faststart','-metadata',
         'title=Filthy Casuals | Table Tour | TTWVR simulator',tmp]
    t=0
    try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            try:
                for shot in shots:
                    shot['frame']=t
                    panel=canvas(base,shot['board'])
                    movie=safe(root/shot["file"])
                    need(sha(movie)==shot['sha'],'Different cut')
                    stream=cv2.VideoCapture(str(movie))
                    try:
                        for _ in range(shot['first']):need(stream.grab(),'Truncated source')
                        for _ in range(shot['frames']):
                            ok,eye=stream.read()
                            need(ok and eye.shape==(1104,1032,3),'Missing eye frame')
                            panel[TOP:-TOP,LEFT:-LEFT]=eye
                            cv2.line(panel,(LEFT,HEIGHT-10),(LEFT+int(1031*(t+1)/frames),HEIGHT-10),(198,226,127),3)
                            proc.stdin.write(memoryview(panel))
                            t+=1
                    finally:stream.release()
            finally:proc.stdin.close()
            need(proc.wait()==0,'Encoder failed')
        v,=probe(tmp)
        need(t==frames==int(v['nb_frames']) and v['codec_name']=='h264' and
             (v['width'],v['height'])==(WIDTH,HEIGHT) and abs(t/FPS-float(v['duration']))<.05,'Bad export')
        proof.write_text(json.dumps(dict(sha=sha(tmp),build=live,source="simulator final composed right",
                         fps=FPS,count=t,sound=False,players=people,takes=shots),indent=2),encoding='utf8')
        tmp.replace(target)
        proof.replace(meta)
    finally:
        tmp.unlink(missing_ok=True)
        proof.unlink(missing_ok=True)
    export(True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument('--roster',action='store_true')
    parser.add_argument('--plan',action='store_true')
    args=parser.parse_args()
    make(args.roster,args.plan)
