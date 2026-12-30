"""Link each mark on the simulator's actual reader to its button press.

The first demo is a complete stereo diagnostic. All other excerpts keep
the full final right eye. Never use a key press to infer a gameplay pass.
"""
from fractions import Fraction
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import qa_terminal_report as audit
from qa_terminal_reel import probe

OUT = audit.OUT / 'checks'
need = audit.need


def verify_stream(path,fps,frames,eye):
    video,=probe(path)
    width=2064 if eye=='stereo' else 1032
    need(video['codec_name']=='h264' and int(video['nb_frames'])==frames and
         (video['width'],video['height'])==(width,1104) and
         Fraction(video['avg_frame_rate'])==fps and
         abs(float(video['duration'])-frames/fps)<.06,'Unexpected eye, cadence or duration',path)


def identity(n, last, entries):
    tag = last['receipt']
    receipt, record, events = entries[tag]
    need(audit.check_record(record) and record['sameSession'] and
         record.get('videoSha256') and audit.sha(receipt)==last['receiptSha256'],
         'No successful filmed key press', tag)
    i, = (i for i,x in enumerate(events) if x['label']=='graded' and x['check']==n and
          x['frame']==last['sourceFrame'])
    key = events[i-1]
    need(key['label']=='key '+last['key'] and key['frame']==last['keyFrame'],'Different key')
    c = record['capture']
    fps=c['fps']
    need(c['source']=='private simulator final composited stereo' and c['transportVersion']==2 and
         c['pid']==record['session']['pid'] and c['ffmpegExit']==0 and not c['audio'] and
         c['eye']==('stereo' if tag=='q-rail' else 'right') and fps in (16,18,20,24,30) and
         record['frameCount']==record['stereoPairs'],'Wrong eye or capture',tag)
    start = max(0,round(fps*max(key['t']-6,min(key['t']-3.2,events[i-2]['t']-.4))))
    stop = min(record['frameCount'],round(fps*(events[i]['t']+1.5)))
    need(start<key['t']*fps<=events[i]['t']*fps<stop,'Missing key interval')
    movie='Handling-stereo.mp4' if tag=='q-rail' else f'checks/{n+1:02}.mp4'
    if tag=='q-rail':start,stop=0,record['frameCount']
    return dict(file=movie,source=tag,receipt=last['receiptSha256'],original=record['videoSha256'],
                eye=c['eye'],start=start,stop=stop,fps=fps,frame=key['frame'],press=last['key'])


def index(n, last, entries):
    expected=identity(n,last,entries)
    path=audit.OUT/expected['file']
    if expected['eye']=='stereo':
        need(audit.sha(path)==expected['original'],'Different stereo video')
        verify_stream(path,expected['fps'],expected['stop'],'stereo')
        return dict(expected,sha256=expected['original'])
    proof=audit.read(path.with_suffix('.json'))
    need(proof==dict(expected,sha256=audit.sha(path)),'Unverified key excerpt',n)
    return proof


def render(n, last, entries):
    info=identity(n,last,entries)
    if info['eye']=='stereo':return index(n,last,entries)
    need(OUT.resolve()==OUT,'Output location')
    OUT.mkdir(exist_ok=True)
    path=audit.OUT/info['file']
    stamp=path.with_suffix('.json')
    tag=info['source']
    need(re.fullmatch('[a-z0-9-]+',tag),'Unexpected source name')
    source=audit.RAW/(tag+'.mp4')
    tmp=path.with_suffix('.stage.mp4')
    note=stamp.with_suffix('.stage.json')
    for f in (path,stamp,source,tmp,note):need(f.resolve()==f and not f.is_symlink(),'Unexpected path')
    if stamp.exists() and path.exists() and audit.read(stamp).get('receipt')==info['receipt']:
        return index(n,last,entries)
    need(audit.sha(source)==info['original'],'Changed source',tag)
    verify_stream(source,info['fps'],entries[tag][1]['frameCount'],'right')
    frames=info['stop']-info['start']
    try:
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-threads','2','-i',str(source),
                        '-vf',f"trim=start_frame={info['start']}:end_frame={info['stop']},setpts=PTS-STARTPTS",
                        '-map','0:v:0','-an','-map_metadata','-1','-c:v','libx264','-threads','3',
                        '-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],check=True)
        verify_stream(tmp,info['fps'],frames,'right')
        proof=dict(info,sha256=audit.sha(tmp))
        note.write_text(json.dumps(proof,indent=2),encoding='utf-8')
        os.replace(tmp,path)
        os.replace(note,stamp)
    finally:
        tmp.unlink(missing_ok=True)
        note.unlink(missing_ok=True)
    return index(n,last,entries)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--publish',action='store_true')
    args=cli.parse_args()
    _,entries=audit.receipts()
    sheet,actions=audit.ledger(entries)
    for n,changes in actions.items():
        (render if args.publish else index)(n,changes[-1],entries)
    print(len(actions),'filmed marks on the current sheet')
