"""Compare independently recorded right eyes. Left-side defects are historical.
Only the corrected, current, fully timed final-eye runs count for acceptance.
"""
import argparse
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw
from addon_evidence import current,RAW,OUT,need,read,sha
import qa_terminal_reel as film

# The historical session identities are part of this negative control.
OLD='8a7a3bb1ec97c96772d3a4b3fd5269707746f8663caa78360846eec41fe360c5'
CUT='0b09cea76ebea740319c1038cd96c148aeb527419af35d167e421c022ce0a16b'
PAIRS=(
    ('Standard','vista-wheel','Hub swings clear of the fork','Hub stays in the fork',6.5,15.5),
    ('Classic','hub-nose2','Tire and spokes cut out','Tire stays in view',2.25,12.25),
    ('Chopper','hub-nose3','Watch the empty fork','Wheel stays in view',5,15.5),
)


def plate(n,name,before,after):
    img=Image.new('RGB',(film.W,film.H),'#081815')
    draw=ImageDraw.Draw(img)
    def word(x,y,text,size,colour,style='mono',anchor='lm',width=2048):
        font=film.face(size,style)
        need(draw.textlength(text,font)<width,'Label too long',text)
        draw.text((x,y),text,font=font,fill=colour,anchor=anchor)
    for x in (0,1955):
        for y in range(22,film.H,18):
            draw.line((x,y,x+90,y),fill='#183129',width=1)
    word(132,40,'FILTHY CASUALS   /   ROADSIDE',28,film.BRASS)
    word(1916,40,'FORK TEST    0%d / 03'%n,28,film.HUSH,anchor='rm')
    for i,(badge,col,text) in enumerate([('BEFORE',film.AMBER,before),('RETEST',film.LIME,after)]):
        x=132+i*924
        draw.rounded_rectangle((x,78,x+144,123),radius=4,fill=col)
        word(x+72,101,badge,27,film.INK,anchor='mm')
        word(x+172,99,text,37,film.IVORY,'body',width=683)
        draw.rectangle((x-3,139,x+862,1065),outline=col,width=3)
    word(132,1108,name.upper(),36,film.IVORY,'poster',width=460)
    word(1916,1108,'TTWVR 1.3.1   /   XR SIM   /   SEPARATE OUTSIDE VIEWS   /   REAL TIME',
         25,film.HUSH,anchor='rm')
    return img


def control(tag,kind,code):
    p=RAW/(tag+'.check.json')
    r=read(p)
    movie=OUT/(code+'.mp4')
    s=r['session']
    need(s['bikes']==(OLD if kind==1 else CUT) and r['accepted'] and r['sameSession'] and
         r['reply']==[] and movie.resolve()==movie and sha(movie)==r['videoSha256'] and
         r['capture']['source']=='private simulator final composited stereo' and
         r['capture']['fps']==24 and r['capture']['eye']=='right' and
         r['frameCount']==r['stereoPairs'] and r['capture']['pid']==s['pid'] and
         r['capture']['ffmpegExit']==0 and not r['gaps'] and len(film.probe(movie))==1,'Bad control',tag)
    return movie,r,dict(label=tag,session=s['pid'],build=s['bikes'],sha256=r['videoSha256'],receipt=sha(p))


def wheel_score(movie,ref):
    """A conservative screen for the conspicuous wheel dropout. Qualify with
    an actual failed recording from the same side and inspect low scores."""
    import cv2 as cv
    cv.setNumThreads(2)
    def open_movie(p):
        src=cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
        need(int(src.get(cv.CAP_PROP_FPS))==24,'Unexpected rate')
        return src
    def eye(img):
        return cv.resize(cv.cvtColor(img,cv.COLOR_BGR2GRAY),(208,222),interpolation=cv.INTER_AREA)
    base=open_movie(ref)
    base.set(cv.CAP_PROP_POS_FRAMES,215)
    ok,frame=base.read()
    base.release()
    need(ok,'Missing reference')
    kernel=eye(frame)[129:176,51:135]
    tilts=[cv.resize(kernel,None,fx=a,fy=a) for a in (.9,1,1.08,1.16)]
    stream=open_movie(movie)
    try:
        scores=[]
        for k in range(445):
            ok,img=stream.read()
            need(ok,'Short wheel view')
            if k<60:continue
            patch=eye(img)[108:200,23:163]
            scores.append(round(max(cv.minMaxLoc(cv.matchTemplate(
                patch,t,cv.TM_CCOEFF_NORMED))[1] for t in tilts),4))
        return scores
    finally:stream.release()


def render(tag,plan,standard=None,review=None):
    build,entries,_=current()
    pairs=[]
    scratch=RAW/'wheels-render.mp4'
    cards=[RAW/f'wheel-plate-{n}.png' for n in range(1,4)]
    need(OUT.resolve()==OUT and all(p.resolve()==p and not p.exists() for p in (*cards,scratch)),
         'Busy output')
    total=0
    sources=[]
    filters=[]
    for n,(model,failed,left,right,start,stop) in enumerate(PAIRS,1):
        old,rec,hist=control(failed,n,['Hub-before','Classic-before','Chopper-before'][n-1])
        key=standard if standard and n==1 else tag+'-nose'+str(n)
        new,meta=film.source(dict(source=key,start=start,stop=stop,events=[]),entries)
        fresh=entries[key][1]
        need(all(rec['session'].get(k)==v for k,v in build.items() if k!='bikes'),'Mismatched base')
        for r in (rec,fresh):
            ev={e['label']:e for e in r['events']}
            need(ev['corner result']['frameType']==n and ev['separate camera']['t']<start<stop<
                ev['headset view restored']['t']-.9 and r['args'][1]=='profile','Not the same wheel',n)
        plate(n,model,left,right)
        first=int(start*24)
        last=int(stop*24)
        sources.append((old,new))
        screen={}
        if n>1:
            threshold=.37 if n==2 else .55
            for p,name in ((old,'before'),(new,'retest')):
                scores=wheel_score(p,old)
                weak=[i+60 for i,v in enumerate(scores) if v<threshold]
                print(model,name,'frames',len(scores),'weak',len(weak),'minimum',min(scores),weak[:12],flush=True)
                screen[name]=dict(firstFrame=60,threshold=threshold,minimum=min(scores),flagged=weak,count=len(scores))
            need(screen['before']['flagged'],'Failed negative control',model)
            if screen['retest']['flagged']:
                # A low score requires per-frame review of this exact
                # recording. Do not relax thresholds to fit the result.
                keyframe=meta['sha256']
                reason=(read(review) if review else {}).get(keyframe,{})
                flagged=screen['retest']['flagged']
                need(set(reason)==set(map(str,flagged)) and all(reason.values()),
                     'Inspect wheel visibility',model,keyframe,flagged)
                screen['retest']['review']=reason
        pairs.append(dict(model=model,before=hist,retest=meta,firstFrame=first,stopFrame=last,
                          wheelScreen=screen))
        total+=last-first
        print(model,last-first,'frames',flush=True)
    if plan:return
    try:
        inputs=[]
        for j,((old,new),pair) in enumerate(zip(sources,pairs)):
            a,b=pair['firstFrame'],pair['stopFrame']
            model,_,before,after,*_=PAIRS[j]
            plate(j+1,model,before,after).save(cards[j])
            for i,movie in enumerate((old,new)):
                inputs+=['-threads',2,'-i',movie]
                filters.append(f'[{3*j+i}:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,scale=860:920:flags=lanczos,setsar=1[w{j}{i}]')
            inputs+=['-loop',1,'-framerate',24,'-i',cards[j]]
            filters.append(f'[{3*j+2}:v][w{j}0]overlay=132:142:shortest=1[tmp{j}]')
            filters.append(f'[tmp{j}][w{j}1]overlay=1056:142:shortest=1,format=yuv420p[v{j}]')
        filters.append('[v0][v1][v2]concat=n=3:v=1:a=0[out]')
        film.call('-n',*inputs,'-filter_complex',';'.join(filters),'-map','[out]','-an','-frames:v',total,
                  '-c:v','libx264','-threads',3,'-crf',16,'-preset','fast','-movflags','+faststart',scratch)
        film.verify_movie(scratch,total)
        movie=OUT/'Wheels.mp4'
        receipt=movie.with_suffix('.json')
        need(movie.resolve()==movie and receipt.resolve()==receipt,'Unsafe delivery')
        scratch.replace(movie)
        receipt.write_text(json.dumps(dict(build=build,frames=total,sha256=sha(movie),
            views='Independent simulated external cameras, final composed right eyes. Left is historical.',
            pairs=pairs),indent=2)+'\n')
    finally:
        for p in (*cards,scratch):p.unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('prefix')
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--standard')
    parser.add_argument('--review',type=Path)
    args=parser.parse_args()
    render(args.prefix,args.plan,args.standard,args.review)
