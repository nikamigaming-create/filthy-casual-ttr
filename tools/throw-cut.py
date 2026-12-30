"""Chaptered throw reel from complete compositor frames and game sound."""
import re
from collections import deque
from crossing import out,export,copy,movie,compose,cv,np,Image,ImageDraw,ImageFont

labels = {
    'Mini':('Mini nuke','Standard'), 'MiniLow':('Mini nuke','Low yield'),
    'MiniTimed':('Mini nuke','Timed'), 'BigKid':('Mini nuke','Big Kid'),
    'TinyTots':('Mini nuke','Tiny Tots'), 'Prime':('Mini nuke','Prime'),
    'Missile':('Missile','Standard'), 'MissileHE':('Missile','High explosive'),
    'MissileHV':('Missile','High velocity'), 'Hive':('Missile','Hive'),
    'Rocket':('Rocket','Standard'), 'RocketHE':('Rocket','High explosive'),
    'RocketFire':('Rocket','Incendiary'), 'Small':('25 mm','Standard'),
    'SmallHE':('25 mm','High explosive'), 'SmallTimed':('25 mm','Timed'),
    'SmallPulse':('25 mm','Pulse'), 'SmallPlasma':('25 mm','Plasma'),
    'Large':('40 mm','Standard'), 'LargeFire':('40 mm','Incendiary'),
    'LargePulse':('40 mm','Pulse'), 'LargePlasma':('40 mm','Plasma'),
}
order = re.findall(r'FC_THROW\((\w+),',(out.parent/'heavy_throws.def').read_text())
assert set(labels)==set(order+['Prime'])

def replay_badge():
    badge=Image.new('RGB',(142,39),'#133b30')
    pen=ImageDraw.Draw(badge)
    pen.polygon([(12,10),(12,29),(27,19)],fill='#ffb633')
    pen.text((36,18),'REPLAY',font=ImageFont.truetype('C:/Windows/Fonts/FRADMCN.TTF',29),fill='#ffe4a3',anchor='lm')
    return np.asarray(badge)[:,:,::-1]

def picture(k,start,n,other):
    badge=replay_badge()
    history=deque(maxlen=38)
    flash=None
    mini=copy[k][0][2].startswith('Mini nuke')
    for i,frame in enumerate(compose(k,start,n,other)):
        # Same take, same speed. Keep the right side continuous and review the
        # last moment before the screen flash in the lower part of the poster.
        if mini and i>=12:
            if flash is None:
                if i>44 and frame[::16,910::16].mean()>211:
                    flash=i
                else:
                    history.append(frame[272:714,959:1758].copy())
            if flash is not None and i-flash<len(history)+9:
                base=frame.copy()
                j=i-flash
                cv.rectangle(base,(37,552),(864,1015),(23,66,180),-1)
                cv.rectangle(base,(42,557),(859,1010),(56,159,230),-1)
                base[563:1005,51:850]=history[min(len(history)-1,j)]
                base[563:602,51:193]=badge
                t=min(1.,(j+1)/4,(len(history)+9-j)/6)
                frame=cv.addWeighted(frame,1-t,base,t,0)
        if k.endswith('Prime') and i>=n-15:
            yield cv.convertScaleAbs(frame,alpha=(n-1-i)/14)
        else:yield frame

def cut(items,outname):
    timeline=[]
    for i,item in enumerate(items,1):
        kicker='Heavy throws   %02d / %02d'%(i,len(items))
        if item=='Drop':
            key='SteadyThrowDrop'
            copy[key]=[(0,kicker,'Easy|does it','Gentle drop')]
            timeline.append(('Gentle drop',key,0,3.875))
            continue
        family,variant=labels[item]
        key='SteadyThrow'+item
        title=family+' / '+variant
        sub='Firm impact'
        if 'Timed' in item:sub='Impact mode'
        copy[key]=[(0,kicker,family+'|'+variant,sub)]
        seconds=7.75 if item=='Prime' else 6.25 if family=='Mini nuke' else 5.75
        timeline.append((title,key,0,seconds))
    for title,key,t,d in timeline:
        if not movie(key).is_file():raise FileNotFoundError(movie(key))
    export(timeline,outname,visual=picture)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--all',action='store_true')
    parser.add_argument('--drop',action='store_true')
    args=parser.parse_args()
    if args.all:
        # Alternate families to separate the similar flash effects.
        items=['SmallPulse','Missile','RocketHE','LargeFire','MiniLow',
               'Small','MissileHV','LargePlasma','MiniTimed','Rocket',
               'SmallHE','Hive','Large','TinyTots','SmallTimed',
               'MissileHE','LargePulse','BigKid','SmallPlasma','RocketFire','Mini','Prime']
        assert set(items)==set(labels) and len(items)==len(labels)
        cut(items,'Heavy-Throws-All')
    else:
        items=['SmallPulse','MissileHE','Mini','LargePlasma','RocketFire','Prime']
        if args.drop:items.insert(2,'Drop')
        cut(items,'Heavy-Impact' if args.drop else 'Heavy-Throws')
