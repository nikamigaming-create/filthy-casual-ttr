"""Cut the long playthrough: whole takes from the player's eye, in order, with the voice over the game's own sound.

    python -B tools/playthrough_cut.py [part ...]

Takes come from work/race-showcase/shots/<take>.mp4 and the voice from work/voice/<part>-<n>.wav. A missing take is named, never papered over.
"""
import json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHOTS=ROOT/'work/race-showcase/shots'
VOICE=ROOT/'work/voice'
WORK=ROOT/'work/playthrough-cut'
OUT=ROOT/'outputs/T4WVR-Playthrough.mp4'
# part: (takes, seconds into the part where each spoken line starts)
PARTS=dict(
    hello=(['play-hello'],[.6,3.6]),
    guns=(['play-guns'],[.6,12.2]),
    drink=(['play-drink'],[1.0]),
    bow=(['archer-eye'],[.8]),
    pool=(['play-pool-sunny-0','play-pool-2'],[.8,9.6]),
    pony=(['play-pony'],[.6,9.5]),
    robot=(['play-robot'],[1.0]),
    mutant=(['play-mutant'],[1.0]),
    night=(['play-night-wrist','play-night-head'],[.8,10.0]),
    road=(['play-road'],[1.2]))
# Leave the road before the painted wall further on can be read, and the table once the balls are still.
ENDS={'play-road':10.0,'play-pool-sunny-0':9.0,'play-pool-2':11.0}
FADE=.30


def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type','-of','json',str(p)]))


def length(p):
    return float(probe(p)['format']['duration'])


def sound(p):
    return any(s['codec_type']=='audio' for s in probe(p)['streams'])


def ff(*a):
    r=subprocess.run(['ffmpeg','-v','error','-y',*map(str,a)],capture_output=True,text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])


def part(name):
    takes,starts=PARTS[name]
    files=[SHOTS/(t+'.mp4') for t in takes]
    lines=sorted(VOICE.glob(name+'-*.wav'))
    inputs=[]
    g=[]
    n=0
    total=0.
    for i,f in enumerate(files):
        d=min(length(f),ENDS.get(f.stem,1e9))
        inputs+=['-i',f]
        total+=d
        n+=1
        # The simulator's eye is 4:3. Pad it for a widescreen player, never crop or stretch it.
        g.append(f'[{i}:v]trim=0:{d:.3f},setpts=PTS-STARTPTS,fps=30,scale=1440:1080,pad=1920:1080:(ow-iw)/2:0:black,setsar=1,format=yuv420p[v{i}]')
        g.append((f'[{i}:a]' if sound(f) else f'anullsrc=r=48000:cl=stereo,atrim=0:{d:.3f},')+f'aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{d:.3f},afade=t=in:d=0.08,afade=t=out:st={d-.12:.3f}:d=0.12[a{i}]')
    g.append(''.join(f'[v{i}][a{i}]' for i in range(n))+f'concat=n={n}:v=1:a=1[v][game]')
    said=[]
    for k,(w,at) in enumerate(zip(lines,starts)):
        inputs+=['-i',w]
        end=at+length(w)
        if end>total+.05:
            print(f'{name}: line {k+1} runs {end-total:.1f}s past the picture',flush=True)
        g.append(f'[{n+k}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(at*1000)}:all=1[s{k}]')
        said.append(f'[s{k}]')
    if said:
        g.append(''.join(said)+f'amix=inputs={len(said)}:normalize=0,apad,atrim=0:{total:.3f},asplit[say][key]')
        g.append('[game][key]sidechaincompress=threshold=0.02:ratio=7:attack=60:release=420[low]')
        g.append('[low][say]amix=inputs=2:normalize=0:weights=0.8 1.25[a]')
    else:
        g.append('[game]anull[a]')
    out=WORK/(name+'.mp4')
    ff(*inputs,'-filter_complex',';'.join(g),'-map','[v]','-map','[a]','-c:v','h264_nvenc','-preset','p5','-cq','19','-c:a','aac','-b:a','192k','-t',f'{total:.3f}',out)
    return name,out,total,len(lines)


def main(names):
    missing=[t for n in names for t in PARTS[n][0] if not (SHOTS/(t+'.mp4')).is_file()]
    if missing:
        raise SystemExit('Not filmed yet: '+', '.join(missing))
    WORK.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        made=list(pool.map(part,names))
    g=[]
    at=0.
    v,a='0:v','0:a'
    for i in range(1,len(made)):
        at+=made[i-1][2]-FADE
        g.append(f'[{v}][{i}:v]xfade=transition=fade:duration={FADE}:offset={at:.3f}[x{i}]')
        g.append(f'[{a}][{i}:a]acrossfade=d={FADE}[y{i}]')
        v,a=f'x{i}',f'y{i}'
    total=at+made[-1][2]
    g.append(f'[{v}]fade=t=in:d=0.4,fade=t=out:st={total-.7:.3f}:d=0.7[v]')
    g.append(f'[{a}]loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st={total-.7:.3f}:d=0.7[a]')
    ff(*[x for m in made for x in ('-i',m[1])],'-filter_complex',';'.join(g),'-map','[v]','-map','[a]','-c:v','h264_nvenc','-preset','p6','-cq','20','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',OUT)
    t=0.
    for n,_,d,k in made:
        print(f'{int(t//60)}:{t%60:04.1f}  {n:8} {d:5.1f}s  {k} lines')
        t+=d-FADE
    print(OUT,round(length(OUT),1),'s',round(OUT.stat().st_size/1e6),'MB')


if __name__=='__main__':
    main(sys.argv[1:] or list(PARTS))
