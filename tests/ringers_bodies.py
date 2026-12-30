"""Everybody on the Dead Ringers roster boxes on their own skeleton, without the game: python -B tests/ringers_bodies.py [sheet.png]

Skeletons are read from the player's own installed game, used once and thrown away. With a file name, it also draws what
everybody looks like in their guard, in the middle of their silly move, and when they have won.
"""
import re,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from wastes.crosscountry import records as R
from wastes.cinematic.crossing_assets import BSA
GAME=Path('D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data');MODS=Path('D:/TTWVR/Filthy Flashlight/mods')
U=struct.unpack_from


def bones(raw):
    """Named nodes of a skeleton, parents first: name, parent, place, turn, size."""
    p=raw.index(b'\n')+10;n,=U('<I',raw,p);p+=8
    for _ in range(3):p+=1+raw[p]
    k,=U('<H',raw,p);p+=2;kinds=[]
    for _ in range(k):l,=U('<I',raw,p);kinds.append(raw[p+4:p+4+l]);p+=4+l
    kind=U(f'<{n}H',raw,p);p+=2*n;size=U(f'<{n}I',raw,p);p+=4*n;s,_=U('<II',raw,p);p+=8;words=[]
    for _ in range(s):l,=U('<I',raw,p);words.append(raw[p+4:p+4+l].decode('latin1'));p+=4+l
    g,=U('<I',raw,p);p+=4+4*g;nodes={}
    for i in range(n):
        q=p;p+=size[i]
        if not kinds[kind[i]&0x7fff].endswith(b'Node'):continue
        word,extra=U('<iI',raw,q);q+=16+4*extra;move=U('<13f',raw,q);q+=52;props,=U('<I',raw,q);q+=8+4*props;c,=U('<I',raw,q)
        nodes[i]=(words[word] if 0<=word<len(words) else '',move,U(f'<{c}i',raw,q+4))
    out=[];inside={c for _,_,ch in nodes.values() for c in ch}
    def walk(i,parent):
        name,move,children=nodes[i];out.append((name,parent,move));me=len(out)-1
        for c in children:
            if c in nodes:walk(c,me)
    walk(next(i for i in nodes if i not in inside),-1);return out


def roster():
    """Name, plugin and number of everybody who can fight, as the add-on itself lists them."""
    text=(ROOT/'dead-ringers/bodies.hpp').read_text(encoding='utf-8')
    return [(a,b,int(c,16)) for a,b,c in re.findall(r'\{"([^"]+)","([^"]+\.esm)",0x([0-9A-F]+),&',text)]


def skeletons(people):
    want={(f.lower(),i):n for n,f,i in people};models={}
    for src in R.sources():
        for tag in (b'CREA',b'NPC_'):
            for i,row in src.named(tag):
                key=(src.name.lower(),i&0xffffff)
                if key in want:models[want[key]]=(dict(row[::-1])[b'MODL'].split(b'\0')[0].decode().lower() if tag==b'CREA' else 'characters\\_male\\skeleton.nif',dict(row))
    archives=[]
    for p in [*GAME.glob('*Mesh*.bsa'),*GAME.glob('* - Main*.bsa'),*(p for p in MODS.glob('*/*.bsa') if re.search('mesh|main|taleoftwo',p.name.lower()))]:
        try:archives.append(BSA(p))
        except Exception as e:print('passed over',p.name,e)
    out={}
    for name,_,_ in people:
        if name not in models:print('NOT IN THE GAME',name);continue
        path='meshes/'+models[name][0].replace('\\','/');home=next((a for a in archives if path in a.index),None)
        if home:
            b=bones(home.read(path));size=struct.unpack('<f',models[name][1].get(b'BNAM',b'\0\0\x80?'))[0];b[0]=(b[0][0],-1,(*b[0][2][:12],size));out[name]=b
        else:print('NO MODEL',name,path)
    return out


def sheet(rows,path):
    """Stick figures from the side and the front, gloves and all."""
    from PIL import Image,ImageDraw
    names=list(dict.fromkeys(r[1] for r in rows));W,H=330,215;im=Image.new('RGB',(W*6,H*((len(names)+1)//2)),(18,18,20));d=ImageDraw.Draw(im)
    for tag,name,*v in rows:
        k=names.index(name);x0=(k%2)*3*W+{'guard':0,'show':1,'cheer':2}[tag]*W;y0=k//2*H;p=[tuple(float(t) for t in q.split()) for q in v];joints,extra=p[:-9],p[-9:];c=extra[2]
        for view in (0,1):
            f=lambda q,view=view:(x0+90+view*155+((q[1]-c[1]) if view==0 else (q[0]-c[0]))*.85,y0+H-12-q[2]*.85)
            d.line([(x0,y0+H-12),(x0+W,y0+H-12)],fill=(90,70,40))
            for q in joints:
                if q[3]>3 and abs(q[0]-c[0])<260:d.line([f(joints[int(q[3])]),f(q)],fill=(150,200,150),width=2)
            for q,r,col in ((extra[0],11.5*extra[8][0]*extra[8][1],(230,210,90)),(extra[3],6*extra[8][0],(80,140,255)),(extra[4],6*extra[8][0],(80,140,255)),(extra[7],4,(80,255,90))):X,Y=f(q);r*=.85;d.ellipse([X-r,Y-r,X+r,Y+r],outline=col,width=2)
        d.text((x0+4,y0+3),f'{name} {tag}',fill=(255,255,255))
    im.save(path);print(path,im.size)


if __name__=='__main__':
    standalone=sys.argv[1:]==['--standalone']
    exe=ROOT/('build/feature-checks/ringers-bodies.exe' if standalone else 'build/dead-ringers/bodies.exe')
    people=roster();print(len(people),'on the roster');found=skeletons(people)
    if not people or len(found)!=len(people):sys.exit('Incomplete skeleton fixture')
    with tempfile.TemporaryDirectory() as t:
        given,drawn=Path(t)/'in.txt',Path(t)/'out.txt'
        given.write_text(''.join(f'== {n}\n'+''.join(f"{a}\t{p} {' '.join(f'{v:.6g}' for v in m)}\n" for a,p,m in b) for n,b in found.items()),encoding='latin1')
        code=subprocess.run([exe,given,drawn],timeout=110).returncode
        if not standalone and len(sys.argv)>1:sheet([l.split('\t') for l in drawn.read_text(encoding='latin1').splitlines()],sys.argv[1])
    sys.exit(code)
