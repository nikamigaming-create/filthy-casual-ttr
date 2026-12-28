"""The original talk screen of Fallout 1, put together from the player's own files, for a picture of then beside now.

python -B tests/old_heads.py killian 115,50,"Who are you?" 123,50,"What's it to you?" 162,51,
Each line is its message number, how it is taken (49 pleased, 50 even, 51 annoyed) and the reply picked after it. Writes
work/versus/old-<who>.mp4 and .json (when each line begins). Nothing of it may be put in the mod.
"""
import json,struct,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from wastes.classic import owned
G='fallout-1'
OUT=ROOT/'work/versus'
RATE=22050
FPS=24
WHO={'killian':('killn',47,'junktown'),'gizmo':('gizmo',44,'junktown')}
# Which of the nine mouths of a head goes with each sound, in the order the lip files number them.
MOUTH=(0,3,1,1,3,1,1,1,7,8,7,3,1,8,1,7,7,6,6,2,2,2,2,4,4,5,5,2,2,2,2,2,6,2,2,5,8,2,2,2,2,8)


def palette():
    return np.minimum(255,np.frombuffer(owned.read(G,'color.pal')[:768],'u1').reshape(256,3).astype(int)*4).astype('u1')


def frm(name):
    b=owned.read(G,name)
    count=struct.unpack_from('>H',b,8)[0]
    sx,sy=struct.unpack_from('>h',b,10)[0],struct.unpack_from('>h',b,22)[0]
    p=62
    out=[]
    for _ in range(count):
        w,h,size,x,y=struct.unpack_from('>HHIhh',b,p)
        out.append((np.frombuffer(b,'u1',w*h,p+12).reshape(h,w),sx+x,sy+y))
        p+=12+size
    return out


def font(name):
    b=owned.read(G,name)
    assert b[:4]==b'AAFF'
    tall,gap,word,line=struct.unpack_from('>4h',b,4)
    out={}
    for n in range(256):
        w,h,off=struct.unpack_from('>HHI',b,12+n*8)
        g=np.zeros((tall,w))
        g[tall-h:]=np.frombuffer(b,'u1',w*h,0x80c+off).reshape(h,w)/9 if w*h else 0
        out[chr(n)]=g
    return out,tall+line,gap,word


def write(im,text,x,y,width,rows,colour,face):
    glyphs,line,gap,word=face
    w=lambda s:sum(word+gap if c==' ' else glyphs[c].shape[1]+gap for c in s)
    lines=['']
    
    for one in text.encode('cp1252','replace').decode('latin1').split():
        if lines[-1] and w(lines[-1]+' '+one)>width:
            lines.append('')
        lines[-1]=(lines[-1]+' '+one).strip()
    for n,s in enumerate(lines[:rows]):
        at=x
        for c in s:
            if c==' ':
                at+=word+gap
                continue
            g=glyphs[c]
            box=im[y+n*line:y+n*line+g.shape[0],at:at+g.shape[1]]
            a=np.clip(g[:box.shape[0],:box.shape[1],None],0,1)
            box[:]=box*(1-a)+np.array(colour)*a
            at+=g.shape[1]+gap


def voice(path):
    # The old files call themselves stereo, yet hold one voice at 22050 a second.
    got=subprocess.run(['ffmpeg','-nostdin','-v','error','-f','acm','-i','pipe:0','-f','s16le','pipe:1'],input=owned.read(G,path),capture_output=True)
    return np.frombuffer(got.stdout,'<i2').astype(float)/32768


def lips(path,length):
    """[(second, mouth)] from the game's own timing."""
    b=owned.read(G,path)
    assert struct.unpack_from('>I',b)[0]==2
    whole,sounds,_,marks=struct.unpack_from('>4I',b,16)
    p=44
    said=b[p:p+sounds]
    p+=sounds
    at=[struct.unpack_from('>iI',b,p+8*n)[1] for n in range(marks)]
    return [(a/max(1,whole)*length,MOUTH[s] if s<len(MOUTH) else 0) for a,s in zip(at,said)]


def main(who,*lines):
    head,number,ground=WHO[who]
    pal=palette()
    OUT.mkdir(parents=True,exist_ok=True)
    face=font('font1.aaf') if owned.read(G,'font1.aaf') else font('font0.aaf')
    raw=owned.read(G,f'text\\english\\dialog\\{who}.msg').decode('cp1252','replace')
    import re
    said={int(a):(b.strip(),' '.join(c.split())) for a,b,c in re.findall(r'\{(\d+)\}\s*\{([^}]*)\}\s*\{([^}]*)\}',raw)}
    art=lambda n:frm(f'art\\heads\\{head}{n}.frm')
    back=frm(f'art\\backgrnd\\{ground}.frm')[0][0]
    screen=pal[frm('art\\intrface\\alltlk.frm')[0][0]].astype(float)
    panel=pal[frm('art\\intrface\\di_talk.frm')[0][0]].astype(float)
    mood={49:'g',50:'n',51:'b'}
    now='n'
    frames=[]
    sound=[]
    begins=[]
    rng=np.random.default_rng(3)
    t=0.
    def picture(cell,x,y,text,options):
        view=back.copy()
        h,w=cell.shape
        left=(388-w)//2+x
        top=200-h+y
        ys,xs=np.nonzero(cell)
        ys2,xs2=ys+top,xs+left
        ok=(ys2>=0)&(ys2<200)&(xs2>=0)&(xs2<388)
        view[ys2[ok],xs2[ok]]=cell[ys[ok],xs[ok]]
        im=screen.copy()
        im[14:214,126:514]=pal[view]
        im[290:480]=panel
        write(im,text,135,229,379,4,(60,248,0),face)
        for n,o in enumerate(options):
            write(im,'\u2022 '+o,140,342+n*26,370,2,(60,248,0) if n else (252,252,124),face)
        return im.clip(0,255).astype('u1')
    def show(cell,text,options,seconds):
        im=picture(*cell,text,options)
        for _ in range(max(1,round(seconds*FPS))):
            frames.append(im)
    fidget=lambda:[c for n in (1,2,3) for c in art(f'{now}f{n}')]
    for one in lines:
        n,taken,pick=one.split(',',2)
        n=int(n)
        want=mood[int(taken)]
        name,text=said[n]
        y=voice(f'sound\\speech\\{head}\\{name}.acm')
        while now!=want:
            # The heads only go from pleased to annoyed by way of even.
            step={'g':'gn','b':'bn'}.get(now) or 'n'+want
            for c in art(step):
                show(c,text if False else '',[],1/12)
            now=step[1]
        begins.append(dict(message=n,text=text,at=round(len(frames)/FPS,3),seconds=round(len(y)/RATE,3)))
        gap=len(frames)*RATE//FPS-sum(map(len,sound))
        sound+=[np.zeros(max(0,gap)),y]
        cues=lips(f'sound\\speech\\{head}\\{name}.lip',len(y)/RATE)
        cells=art(now+'p')
        for f in range(round(len(y)/RATE*FPS)):
            s=f/FPS
            m=[v for a,v in cues if a<=s]
            frames.append(picture(*cells[m[-1] if m else 0],text,[]))
        still=fidget()
        show(still[0],text,[pick] if pick else [],.35)
        for c in (still[1:4] if len(still)>3 else still):
            show(c,text,[pick] if pick else [],.18)
        show(still[0],text,[pick] if pick else [],.3)
    y=np.concatenate(sound+[np.zeros(max(0,len(frames)*RATE//FPS-sum(map(len,sound))))])
    wav=OUT/f'old-{who}.wav'
    import wave
    with wave.open(str(wav),'wb') as w:
        w.setparams((1,2,RATE,0,'NONE',''))
        w.writeframes((y.clip(-1,1)*32767).astype('<i2').tobytes())
    p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','640x480','-r',str(FPS),'-i','pipe:0','-i',str(wav),'-vf','scale=1440:1080:flags=neighbor','-c:v','libx264','-crf','14','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest',str(OUT/f'old-{who}.mp4')],stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(f.tobytes())
    p.stdin.close()
    assert p.wait()==0
    wav.unlink()
    (OUT/f'old-{who}.json').write_text(json.dumps(begins,indent=1),encoding='utf8')
    print(who,round(len(frames)/FPS,1),'s',begins)


if __name__=='__main__':
    main(*sys.argv[1:])
