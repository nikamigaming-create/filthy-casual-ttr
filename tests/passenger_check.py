"""Fail the recording if a human passenger loses the seat or bobs on a steady seat."""
import numpy as np

def check(session,first=0,expected=None):
    lines=(session/'passenger-pose.csv').read_bytes().splitlines(True)
    data=np.loadtxt([s for s in lines if s.endswith(b'\n')],delimiter=',',ndmin=2)
    data=data[first:]
    if not len(data) or not np.isfinite(data).all():raise RuntimeError('No passenger pose trace')
    # The native trace flushes in batches. Previous occupants can have a
    # partial batch pending when the next uniquely spawned actor boards.
    if expected is not None:
        data=data[data[:,1]==expected]
        if not len(data):raise RuntimeError('Missing passenger in pose trace')
    for actor in np.unique(data[:,1]):
        rows=data[data[:,1]==actor]
        if len(rows)<60:raise RuntimeError('Too few passenger samples')
        error=rows[:,2].max()
        points=rows[:,3:].reshape(len(rows),-1,3)
        jump=np.max(np.linalg.norm(np.diff(points,axis=0),axis=2))
        span=np.ptp(rows[:,5])
        print('Passenger pose',hex(int(actor)),len(rows),'hip error',error,'joint step',round(jump,3),'span',round(span,3),flush=True)
        if error>.25 or jump>.25 or span>.25:raise RuntimeError('Passenger movement outside seat tolerance')
    return len(data)+first

def driver(session,first,vehicle,meta=None):
    lines=(session/'driver-contact.csv').read_bytes().splitlines(True)
    d=np.loadtxt([s for s in lines[first:] if s.endswith(b'\n')],delimiter=',',ndmin=2)
    if not len(d):raise RuntimeError('Missing driver trace')
    d=d[d[:,1]==vehicle]
    if len(d)<60 or not np.isfinite(d).all():raise RuntimeError('Insufficient driver samples')
    peak=np.max(d[:,3:],axis=0)
    print('Driver contact',len(d),'hip spine palms and segment length errors',peak.round(3).tolist(),flush=True)
    if max(peak[:2])>.25:raise RuntimeError('Body escaped the seat')
    if len(peak)!=5 or peak[4]>.05:raise RuntimeError('Changed spine segment length')
    if max(peak[2:4])>3:raise RuntimeError('Seat correction moved a tracked palm')
    steps=np.diff(d[:,0])
    if meta:
        import ctypes,time
        tick=ctypes.windll.kernel32.GetTickCount64
        tick.restype=ctypes.c_ulonglong
        offset=tick()-time.perf_counter()*1000
        qpc=lambda f:offset+1000*f['sourceQpc']/f['qpcFrequency']
        start,stop=map(qpc,(meta['frames'][0],meta['frames'][-1]))
        peak=int(steps.argmax())
        print('Driver peak gap ms',steps[peak],'at',round((d[peak,0]-start)/1000,3),
              's from start, take length',round((stop-start)/1000,3),
              'active peak',steps[(d[:-1,0]<stop)&(d[1:,0]>start)].max(initial=0),flush=True)
    if steps.max()>250:raise RuntimeError('Missing driver contact updates')

if __name__=='__main__':
    from pathlib import Path
    check(Path('work/private-playtest'))
