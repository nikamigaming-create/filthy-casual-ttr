"""Reject missing or stale final eyes and bad light measurements."""
import copy
import reader_light
import stereo_window


def reject(fn,*args):
    try:fn(*args)
    except (RuntimeError,ValueError):return
    raise AssertionError('Unexpected acceptance')


frames=[dict(sourceFrame=i,sourceQpc=i*100,qpcFrequency=1000,projectionViews=2,
             readRetryExhausted=False) for i in range(120)]
sample=dict(pid=35,eye='stereo',source='private simulator final composited stereo',ffmpegExit=0,
            encodedFrames=len(frames),fps=10,frames=frames,repeatedFrames=0)
assert stereo_window.verify(sample,35,10)==(120,0)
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
