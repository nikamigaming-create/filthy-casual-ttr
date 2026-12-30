"""Edit selected live rack intervals using frame IDs shared with the simulator.

Each cut must contain a named event in a completed rack from that same PID,
kit and archive. Keep 20 fps and every pixel of the right eye. The harness
can reposition the test player between strokes. Keep cuts within a stance.
"""
import argparse
from pathlib import Path
import re

from addon_evidence import current, need, sha, qa
import qa_terminal_reel as film
from local_playtest_kit import KIT, RECEIPT

RATE=20
RAW, OUT = qa.RAW, qa.OUT


def source(chapter, entries):
    key=chapter['case']
    p,r,events=entries[key]
    take=chapter['take']
    need(re.fullmatch('[a-z0-9-]{1,40}',take) and qa.check_record(r), 'Rack or source missing',key)
    clip=RAW/(take+'.mp4')
    session=qa.read(clip.with_suffix('.session.json'))
    need(session==r['session'] and session.get('kit')==qa.read(RECEIPT)['sha256']==sha(KIT)
         and events[0]['case']=='tour' and events[0]['args'][0] in ('full','finish','continue')
         and events[0]['args'][1]=='3' and events[-1]['label']=='complete',
         'Different game or opponent',key)
    meta=qa.read(clip.with_suffix('.json'))
    streams=film.probe(clip)
    need(clip.resolve()==clip and len(streams)==1 and streams[0]['codec_name']=='h264'
         and meta['eye']=='right' and meta['pid']==session['pid'] and not meta['audio']
         and not meta['ffmpegExit'] and meta['source']=='private simulator final composited stereo'
         and meta['encodedFrames']==len(meta['frames'])==int(streams[0]['nb_frames'])
         and (meta['width'],meta['height'],meta['fps'])==(1032,1104,RATE)
         and streams[0]['avg_frame_rate']=='20/1'
         and (streams[0]['width'],streams[0]['height'])==(1032,1104), 'Invalid composed-eye feed')
    start,stop=map(lambda x:round(x*RATE),chapter['interval'])
    kept=meta['frames'][start:stop]
    need(0<=start<stop<=len(meta['frames']) and len(kept)>=RATE and
         all(x['frame']==n and x['projectionViews']==2 and x['qpcFrequency']>0
             for n,x in enumerate(kept,start)), 'Incomplete stereo source')
    lag=max(abs(x['wallSeconds']-x['frame']/RATE) for x in kept)
    steps=list(zip(kept,kept[1:]))
    repeats=sum(a['sourceFrame']==b['sourceFrame'] for a,b in steps)
    gap=max((b['sourceQpc']-a['sourceQpc'])/b['qpcFrequency'] for a,b in steps)
    need(lag<.20 and repeats<=len(kept)*.06 and gap<.275 and
         all(b['sourceFrame']>=a['sourceFrame'] and b['sourceQpc']>=a['sourceQpc']
             for a,b in steps), 'Retake at normal speed',take,lag,repeats,gap)
    first,last=kept[0]['sourceFrame'],kept[-1]['sourceFrame']
    need(events[0]['frame']<=first<last<=events[-1]['frame'], 'Cut crosses rack boundary',key)
    points=[(e['label'],e['frame']) for e in events if first<=e['frame']<=last]
    need(chapter['events'] and set(chapter['events'])<=set(k for k,_ in points),
         'Missing expected gameplay',take,points)
    end,=[e for e in events if e['label']=='tour final']
    need(end['number']==3 and end['shots']==end['rival']+len(end['swings']) and
         end['finished'] and end['after']==end['expected'], 'Unconfirmed result',key)
    return clip,dict(label=take,case=key,sourceFirst=start,sourceStop=stop,frames=stop-start,
                     xrStart=first,xrEnd=last,events=points,repeats=repeats,maxCaptureLag=round(lag,4),
                     maxFrameInterval=round(gap,4),sha256=sha(clip),receipt=sha(p),session=session['pid'],
                     before=end['before'],after=end['after'],winner=end['winner'],shots=end['shots'],
                     guestPatch=session.get('challenge'),manifest=sha(clip.with_suffix('.json')))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('result',choices=('loss','recovery','win'))
    ap.add_argument('--plan',action='store_true')
    ap.add_argument('--patched',action='store_true')
    args=ap.parse_args()
    build,entries,_=current(challenge=args.patched)
    chapters=qa.read(RAW/('chapters-'+args.result+'.json'))['chapters']
    for chapter in chapters:chapter['badge']='rack'
    def validate(timeline):
        need(len({row['case'] for row in timeline})==1,'Use one verified rack')
        key=timeline[0]['case']
        events=entries[key][2]
        for a,b in zip(timeline,timeline[1:]):
            need(a['xrEnd']<b['xrStart'],'Do not repeat or reverse shots')
        labels={label for row in timeline for label,_ in row['events']}
        result=timeline[0]
        if args.result=='loss':
            need(result['winner']==1 and result['before']==result['after'] and
                 'tour final' in labels,'Show a real loss')
        elif args.result=='win':
            before=result['before']
            need(result['winner']==0 and before[1:]==[0,0] and
                 result['after']==[before[0]+150,1,2] and 'tour final' in labels,
                 'Show the first win and verify one award')
        else:
            need(args.patched and 'turn returned' in labels and 'tour swing' in labels
                 and any(e['label']=='guest yields' for e in events),'Show a missed guest shot')
            returned=next(e for e in events if e['label']=='turn returned')
            need(returned['unchanged'] and returned['balls']>=10 and
                 any(e['label']=='tour swing' and e['shot']==returned['shots']+1
                     and e['frame']>returned['frame'] for e in events),
                 'Need unchanged balls and the next human-side swing')
    if args.plan:validate([source(c,entries)[1] for c in chapters])
    stem='Prospector-'+args.result
    film.render(chapters,entries,build,OUT,stem,stem+'-manifest','Chet at the Prospector',
                validate,args.plan,matched_source=source,rate=RATE)


if __name__=='__main__':
    main()
