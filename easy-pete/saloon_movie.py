"""A short phone cut of one actual, completed spectator match.

Use every strike and every line, in order. Keep the entire right eye, with
event and caption artwork confined to the surrounding portrait padding.
"""
import json, subprocess as sp, wave, sys
from pathlib import Path
import numpy as np
from saloon_card import banner,caption,w,height,eye_h,title_padding,porch_banner
from sting import score
from rack_report import track,verify,work
from dialogue import ROOT,OPTIONS
from installer import digest

out=ROOT/'outputs'
fps=30
rate=48000
per=rate//fps
names=['EZ-PZ','CHET','SUNNY']
labels=['','ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','EIGHT','NINE']

def cuts(events,total):
    pieces=[]
    for e in events:
        t=e['t']
        if e['tag']=='line':
            t=e['audioTime']
            pieces.append((t-.19,t+e['duration']+.17))
        if e['tag']=='hit':
            lead,trail=(1.85,2.36) if e['shots']==0 else (1.19,1.46)
            if e['shots'] in (2,5,10,12,14):lead=1.71
            pieces.append((t-lead,t+trail))
        if e['tag']=='finish':pieces.append((t-3.0,t+3.11))
    result=[]
    for a,b in sorted(pieces):
        u,v=max(0,round(a*fps)),min(total,round(b*fps))
        if result and u<=result[-1][1]+18:
            result[-1][1]=max(v,result[-1][1])
        elif u<v:result.append([u,v])
    return result

def words(e,t):
    k=e['key']
    dt=t-e['audioTime']
    if k==2:
        if dt<1.96:return 'I’ll build my own Strip!'
        if dt<4.73:return 'With blackjack!|And hookers!'
        return 'Ha ha ha ha!'
    return {5:'I’m not cheating.|I’m calculating.',9:'Rack ’em, Pete.|I’ll break.',
        11:'How much of you|is still Pete?',12:'And sixty percent|hot air!',
        13:'You counting|angles again?',14:'So what happens|if you win?',
        15:'With two caps?|Good luck with that!'}.get(k,e['text'].replace("'",'’'))

def cards(data):
    events=data['events']
    turns=[e for e in events if e['tag']=='turn']
    end=next(e for e in events if e['tag']=='finish')
    talk=[e for e in events if e['tag']=='line']
    hits=[e for e in events if e['tag']=='hit']
    fouls={e['shots'] for e in events if e['tag']=='spot'}
    def render(t):
        current=next((e for e in reversed(turns) if e['t']<=t),None)
        head=banner(0,2)
        title,copy,tone='GOODSPRINGS','THE CHALLENGE',3
        if current:
            n=current['shots']
            head=banner(n+1,current['person'])
            title,copy='ON THE TABLE','THE '+labels[int(current['value'])]+' BALL'
            if not n:title,copy='SUNNY SMILES','THE BREAK'
            elif n in fouls and t<hits[n]['t']+.26:title,copy='AFTER THE FOUL','BALL IN HAND'
            elif current['value']==9:title,copy='FOR THE WIN','THE NINE BALL'
        winner=names[end['person']]+' WINS!'
        if t>=end['t']:title,copy='FINAL   /   %d SHOTS'%end['shots'],winner
        for i,e in enumerate(talk):
            onset=e['audioTime']
            if onset-.16<=t<=onset+e['duration']+.23:
                if i+1<len(talk) and t>=talk[i+1]['audioTime']-.16:continue
                tone=e['person']
                title=names[tone]
                if t>=end['t']:title=winner+'   /   '+title
                copy=words(e,t)
                break
        return head,caption(title,copy,tone)
    return render

def porch_cards(data):
    talk=[]
    for k,tag in enumerate(('back','forty','strip','chair')):
        t=data['lines'][tag]['audioStart']
        path,message=track(k)
        duration=len(audio(path))/rate
        talk.append(dict(tag='line',key=k,text=message,audioTime=t,duration=duration))
    def render(t):
        title,copy,tone='GOODSPRINGS','ON THE PORCH',3
        for k,e in enumerate(talk):
            dt=t-e['audioTime']
            if -1.50<=dt<-.08:
                title,copy,tone='COURIER',OPTIONS[k][1].replace("'",'’'),2
                if k==0:copy='Pete? I thought they|scrapped you.'
                if k==1:copy='How much of you|is still Easy Pete?'
                if k==3:copy='You haven’t even|left that chair.'
            if -.08<=dt<e['duration']+.28:
                title,copy,tone='EZ-PZ',words(e,t),0
                if k==1 and dt>1.95:copy='[ Two knocks ]'
                break
        return porch_banner(),caption(title,copy,tone)
    return render,talk

def audio(path):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','2',
                          '-ar',str(rate),'-f','f32le','pipe:1']),'<f4').reshape(-1,2)

def mix(source,events,intervals,trackfile,opening):
    # Preserve the captured diegetic game mix. Reinforce exactly the lines
    # detected in it, using their own local master at the measured onset.
    samples=audio(source).copy()
    for e in events:
        if e['tag']!='line' or e['key']==26:continue
        v=audio(track(e['key'])[0])
        i=round(rate*e['audioTime'])
        region=samples[i:i+len(v)]
        assert len(v)==len(region)
        def power(x):return max(.001,np.sqrt(np.mean(x*x)))
        voice=power(v)
        ambient=power(region)
        # Aim for dialogue just over the ambient peak, retaining stereo space.
        blend=np.ones((len(v),1),np.float32)
        edge=2400
        blend[:edge,0]=np.linspace(0,1,edge)
        blend[-edge:]=blend[:edge][::-1]
        region*=1-blend*.47
        region+=v*blend*np.clip((.095-.38*ambient)/voice,.09,1.42)
    with wave.open(str(trackfile),'wb') as f:
        f.setparams((2,2,rate,0,'NONE',''))
        if opening:f.writeframes(np.rint(score()*32767).astype('<i2').tobytes())
        edge=1050
        fade=np.linspace(0,1,edge)[:,None]
        for a,b in intervals:
            part=samples[a*per:b*per].copy()
            assert len(part)==(b-a)*per
            part[:edge]*=fade
            part[-edge:]*=fade[::-1]
            f.writeframes((np.tanh(part*1.19)*31200).astype('<i2').tobytes())

def check(path,frames):
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    v,a=meta['streams']
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and v['width']==w and v['height']==height
    assert a['codec_name']=='aac' and a['channels']==2 and int(v['nb_frames'])==frames
    assert abs(float(a['duration'])-frames/fps)<.05 and abs(float(v['duration'])-frames/fps)<.05
    with path.open('rb') as f:head=f.read(1024*1024)
    assert 0<head.find(b'moov')<head.find(b'mdat')
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    print(frames,round(frames/fps,2),'seconds,',path.stat().st_size,'bytes',flush=True)

def opening_frames(writer,porch=False):
    intro=work/('porch-title.mp4' if porch else 'saloon-title.mp4')
    top,bottom=title_padding(porch)
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(intro),'-an','-vf',f'scale={w}:{w}:flags=lanczos',
         '-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    with sp.Popen(cmd,stdout=sp.PIPE) as source:
        try:
            for _ in range(78):
                image=source.stdout.read(w*w*3)
                if len(image)!=w*w*3:raise RuntimeError('Render the Blender title first')
                writer.stdin.write(top)
                writer.stdin.write(image)
                writer.stdin.write(bottom)
            assert not source.stdout.read(1) and source.wait()==0
        finally:
            if source.poll() is None:source.kill()

def reply_shots(events,intervals):
    # An independent second camera take supplies dialogue only. Use the
    # source timestamps of its actual compositor frames, never frame zero
    # plus an assumed constant rate. All strokes stay on the winning rack.
    other=json.loads((work/'rack.json').read_bytes())
    camera=json.loads((work/'survey.json').read_bytes())['camera']
    frames=json.loads((work/'right.json').read_bytes())
    assert frames['pid']==other['run']['pid'] and frames['eye']=='right'
    stamp=np.array([f['sourceQpc']/f['qpcFrequency']-other['start'] for f in frames['frames']])
    matches={e['key']:e for e in other['events'] if e['tag']=='line' and e['key']<=16}
    use={}
    for e in events:
        if e['tag']!='line' or e['key'] not in matches:continue
        key=e['key']
        shot=matches[key]
        assert shot['correlation']>.6 and shot['text']==e['text'] and shot['shots']==e['shots']
        idx=next(i for i,row in enumerate(camera) if row[1]=='reply '+str(key))
        lo=camera[idx][0]-other['start']+.08
        hi=camera[idx+1][0]-other['start']-.035
        bias=shot['audioTime']-e['audioTime']
        for a,b in intervals:
            for n in range(max(a,round((e['audioTime']-.2)*fps)),min(b,round((e['audioTime']+e['duration']+.21)*fps))):
                t=np.clip(n/fps+bias,lo,hi)
                f=int(np.argmin(abs(stamp-t)))
                assert abs(stamp[f]-t)<.055
                use[n]=(f,key)
    indices=sorted(set(f for f,k in use.values()))
    spans=[]
    for f in indices:
        if spans and spans[-1][1]==f-1:spans[-1][1]=f
        else:spans.append([f,f])
    select='+'.join(f'between(n,{a},{b})' for a,b in spans)
    filtergraph=f"select='{select}',setpts=N/30/TB,scale={w}:{eye_h}:flags=lanczos,eq=gamma=1.1:saturation=1.04"
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(work/'right.mp4'),'-an','-vf',filtergraph,
         '-f','rawvideo','-pix_fmt','rgb24','-fps_mode','passthrough','pipe:1']
    return use,indices,cmd,other['run']

def make(data,source,dest,full=False,porch=False):
    total=data['right']['frames']
    assert data['right']['fps']==fps and data['right']['width']==1032 and data['right']['height']==1104
    if porch:
        get,events=porch_cards(data)
        intervals=[[0,min(total,round((events[-1]['audioTime']+events[-1]['duration']+.34)*fps))]]
        title='Easy Peasy | On the porch in Goodsprings'
        view='First-person porch dialogue'
    else:
        events=data['events']
        get=cards(data)
        intervals=[[0,total]] if full else cuts(events,total)
        title='EZ-PZ vs Sunny | Prospector Saloon'
        view='Third-person spectator'
    intro=0 if full else 78
    frames=sum(b-a for a,b in intervals)+intro
    print('Cut',frames/fps,intervals,flush=True)
    snd=work/'phone.wav'
    temp=dest.with_suffix('.partial.mp4')
    take='+'.join(f'between(n,{a},{b-1})' for a,b in intervals)
    filt=f"select='{take}',setpts=N/30/TB,scale={w}:{eye_h}:flags=lanczos,eq=gamma=1.1:saturation=1.04"
    src=['ffmpeg','-v','error','-nostdin','-i',str(source),'-an','-vf',filt,
         '-f','rawvideo','-pix_fmt','rgb24','-fps_mode','passthrough','pipe:1']
    sink=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size',
          f'{w}x{height}','-r',str(fps),'-i','pipe:0','-i',str(snd),'-map','0:v','-map','1:a',
          '-c:v','libx264','-preset','fast','-crf','18','-maxrate','3900k','-bufsize','6M',
          '-profile:v','high','-level','4.0','-pix_fmt','yuv420p','-tag:v','avc1','-c:a','aac',
          '-b:a','160k','-movflags','+faststart','-metadata','title='+title,
          '-metadata','comment='+view+', Fallout New Vegas, OpenXR simulator. Edited game audio with dialogue reinforcement.',str(temp)]
    try:
        mix(source,events,intervals,snd,intro)
        repaired=[]
        inserts={}
        secondary=None
        receipt={}
        if '--replies' in sys.argv and not (full or porch):
            inserts,indices,extra,record=reply_shots(events,intervals)
            secondary=sp.Popen(extra,stdout=sp.PIPE)
            cursor=-1
            receipt=dict(cutawayTake=record,cutawayFrames=len(inserts))
        with sp.Popen(src,stdout=sp.PIPE) as reader, sp.Popen(sink,stdin=sp.PIPE) as writer:
            try:
                if intro:opening_frames(writer,porch)
                last=None
                for a,b in intervals:
                    for frame in range(a,b):
                        eye=reader.stdout.read(w*eye_h*3)
                        assert len(eye)==w*eye_h*3,frame
                        if frame in inserts:
                            wanted,key=inserts[frame]
                            while cursor<0 or indices[cursor]<wanted:
                                cursor+=1
                                alternate=secondary.stdout.read(w*eye_h*3)
                                assert len(alternate)==len(eye)
                            assert indices[cursor]==wanted
                            eye=alternate
                            if key in (11,12,13):
                                from PIL import Image
                                im=Image.frombytes('RGB',(w,eye_h),eye)
                                eye=im.crop((59,100,501,573)).resize((w,eye_h),Image.Resampling.LANCZOS).tobytes()
                        # A large instantaneous change of XR pose occasionally
                        # blanks one sample. Hold the neighboring real eye once.
                        if max(eye[::1021])<10:
                            if last is None or (repaired and frame==repaired[-1]+1):
                                raise ValueError(('Long dropout or no adjacent frame',frame))
                            repaired.append(frame)
                            eye=last
                        last=eye
                        top,bottom=get(frame/fps)
                        writer.stdin.write(top)
                        writer.stdin.write(eye)
                        writer.stdin.write(bottom)
                writer.stdin.close()
                assert not reader.stdout.read(1) and reader.wait()==0 and writer.wait()==0
                if secondary:assert not secondary.stdout.read(1) and secondary.wait()==0
            finally:
                if secondary and secondary.poll() is None:secondary.kill();secondary.wait()
                for p in [reader,writer]:
                    if p.poll() is None:p.kill()
        check(temp,frames)
        temp.replace(dest)
        print('Isolated camera cut holds',repaired,flush=True)
        return dict(name=dest.name,intervals=intervals,opening=intro,frames=frames,heldFrames=repaired,
                    sha256=digest(dest),size=dest.stat().st_size,duration=round(frames/fps,3),**receipt)
    finally:
        snd.unlink(missing_ok=True)
        temp.unlink(missing_ok=True)

if __name__=='__main__':
    porch='--porch' in sys.argv
    full='--full' in sys.argv
    assert not (porch and full)
    name='EZ-PZ-Goodsprings' if porch else 'EZ-PZ-vs-Sunny'
    report=out/('EZ-PZ-Goodsprings-QA.json' if porch else 'EZ-PZ-Saloon-QA.json')
    data=json.loads(report.read_bytes())
    if not porch:verify(data)
    source=out/(name+'-Full.mp4')
    assert digest(source)==data['videos'][source.name]['sha256']
    dest=out/(name+('-Complete' if full else '')+'-Mobile.mp4')
    clip=make(data,source,dest,full,porch)
    data.setdefault('phone',{})[dest.name]=clip
    report.write_text(json.dumps(data,indent=2)+'\n')
