"""Reject missing or stale final eyes and bad light measurements."""
import copy
import reader_light
import stereo_window
import numpy as np


def reject(fn,*args):
    try:fn(*args)
    except (RuntimeError,ValueError):return
    raise AssertionError('Unexpected acceptance')


frames=[dict(sourceFrame=i,sourceQpc=i*100,qpcFrequency=1000,projectionViews=2,
             readRetryExhausted=False) for i in range(120)]
sample=dict(pid=35,eye='stereo',source='private simulator final composited stereo',ffmpegExit=0,
            encodedFrames=len(frames),fps=10,frames=frames,repeatedFrames=0)
assert stereo_window.verify(sample,35,10)==(120,0)
markers=[1000*i+110 for i in range(12)]
assert stereo_window.bottle_indices(sample,markers)==list(range(1,120,10))
reject(stereo_window.bottle_indices,sample,markers[:-1])
reject(stereo_window.bottle_indices,sample,markers[:-1]+[14000])
reject(stereo_window.bottle_indices,sample,[110,115]+markers[2:])
reject(stereo_window.verify,dict(sample,frames=[dict(f,sourceQpc=i*10) for i,f in enumerate(frames)]),35,10)
eyes=np.random.default_rng(123).integers(0,256,(12,12,2,10),dtype=np.uint8)
assert min(stereo_window.pixels(eyes))>0
for broken in (0,1):
    black=eyes.copy()
    black[4,:,broken,:]=0
    reject(stereo_window.pixels,black)
    frozen=eyes.copy()
    frozen[:,:,broken,:]=eyes[0,:,broken,:]
    reject(stereo_window.pixels,frozen)
reject(stereo_window.pixels,np.repeat(eyes[:,:,:1,:],2,axis=2))
for changes in [dict(pid=34),dict(eye='right'),dict(source='projection'),dict(ffmpegExit=1),
                dict(encodedFrames=110),dict(fps=20),dict(repeatedFrames=8)]:
    reject(stereo_window.verify,dict(sample,**changes),35,10)
for changes in [dict(sourceFrame=55),dict(sourceFrame=59),dict(sourceQpc=8000),
                dict(readRetryExhausted=True),dict(projectionViews=1)]:
    altered=copy.deepcopy(sample)
    altered['frames'][60].update(changes)
    reject(stereo_window.verify,altered,35,10)
for label,metric in [('inside',dict(p05=22,median=78,p95=83,above248=0)),
                     ('daylight',dict(p05=99,median=238,p95=241,above248=0))]:
    reader_light.check(label,dict(left=metric,right=metric))
    for changes in [dict(p05=metric['median']),dict(median=0),dict(median=metric['median']-10),
                    dict(p95=255),dict(above248=.15)]:
        reject(reader_light.check,label,dict(left=metric,right=dict(metric,**changes)))
print('Stereo timing, eye and lighting checks passed')
