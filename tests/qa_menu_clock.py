"""Repeat a Pip-Boy route with no movie. Time simulator frame progression.

The control thread reports at a lower rate than the renderer. Measure the
windows between distinct frame counters and separately report individual
frame observations. A window with multiple frames is only an upper bound.
This is a local simulator diagnostic and cannot measure headset latency.
"""
import argparse
import hashlib
import json
import statistics
import threading
import time

import installer_checks as qa


def trace(view, mode, label):
    path = qa.SESSION / 'state.json'
    start = qa.read(path)
    qa.require(start.get('runtime') == 'bvr-xrsim' and start['paceMode'] == 'free',
               'Use the isolated free-running simulator')
    rows = []
    stop = threading.Event()

    def sample():
        while not stop.is_set():
            try:
                state = json.loads(path.read_bytes())
                if state.get('pid') == start['pid'] and state['paceMode'] == 'free':
                    values = (state['frame'], state['uptimeMs'], state['framesDiscarded'])
                    if not rows or rows[-1][0] != values[0]:
                        rows.append(values)
            except (OSError, ValueError, KeyError):
                pass
            time.sleep(.005)

    worker = threading.Thread(target=sample)
    worker.start()
    try:
        receipt = qa.run(f'navigate {view} {mode} tracked', label, 135)
    finally:
        stop.set()
        worker.join()
    qa.require(receipt['session']['pid'] == start['pid'], 'Different game')
    markers = receipt['markers']
    begin = next(e['frame'] for e in markers if e['label']=='entry')
    end = next(e['frame'] for e in markers if e['label']==('back' if mode=='editor' else 'complete'))
    return summarize(rows, begin, end, markers)


def summarize(rows, begin, end, markers):
    times = [(a[0], b[0]-a[0], b[1]-a[1]) for a,b in zip(rows, rows[1:])
             if a[0] < end and b[0] >= begin]
    adjacent = [(f,t) for f,n,t in times if n == 1]
    qa.require(len(times)>30 and all(t>=0 and n>0 for f,n,t in times),
               'Need advancing simulator time and frame count')
    gaps = sorted([(t,n) for f,n,t in times if n>1], reverse=True)
    stalls = []
    for frame,n,ms in times:
        if ms>=120:
            prev = next((e['label'] for e in reversed(markers) if e['frame']<=frame), 'begin')
            stalls.append(dict(frame=frame,frames=n,ms=ms,after=prev))
    return dict(first=begin,last=end,windows=len(times),consecutive=len(adjacent),
                discarded=rows[-1][2]-rows[0][2],medianWindowMs=statistics.median(t for f,n,t in times),
                maxWindowMs=max(t for f,n,t in times),maxSingleMs=max((t for f,t in adjacent),default=None),
                stalls=stalls,missing=sum(n-1 for t,n in gaps),longestGap=gaps[0] if gaps else None)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('view',choices=('arm','full'))
    parser.add_argument('mode',choices=('editor','tabs'))
    parser.add_argument('--label',required=True)
    args=parser.parse_args()
    result=trace(args.view,args.mode,args.label)
    source=qa.RAW/(args.label+'.diag.json')
    result['source']=hashlib.sha256(source.read_bytes()).hexdigest()
    output=qa.RAW/(args.label+'.clock.json')
    qa.require(output.resolve()==output,'Unexpected output')
    output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('Timing', {k:v for k,v in result.items() if k not in ('source','stalls')},
          'hitches',len(result['stalls']),result['stalls'][:6])
