"""Measure the same region of the right-hand page at the two fixed QA poses."""
import json
import math
from PIL import Image


def measure(path):
    with Image.open(path) as image:
        if image.size != (2064,1104):
            raise ValueError('Review page sampling for the new stereo dimensions')
        grey = image.convert('L')
    result={}
    for eye,left in [('left',.655),('right',1.395)]:
        crop = grey.crop((int(left*1032),int(.503*1104),int((left+.158)*1032),int(.672*1104)))
        counts = crop.histogram()
        pixels = sum(counts)
        def percentile(p):
            remaining=math.ceil(pixels*p/100)
            for value,n in enumerate(counts):
                remaining-=n
                if remaining<=0:
                    return value
        result[eye]=dict(p05=percentile(5),median=percentile(50),p95=percentile(95),
                         above248=round(sum(counts[249:])/pixels,4))
    return result


def check(label,metrics):
    # Guard the two reproducible poses only. A black frame, whiteout,
    # missing ink or a one-eye regression is not a usable test sample.
    low,high=(60,115) if label=='inside' else (165,243)
    for data in metrics.values():
        if (not low<=data['median']<=high or data['median']-data['p05']<30 or
                data['p95']>=248 or data['above248']>.01):
            raise RuntimeError('Reader contrast outside expected range '+label)
    if abs(metrics['left']['median']-metrics['right']['median'])>6:
        raise RuntimeError('Inconsistent reader lighting between eyes')


def report(session,balanced):
    for index,label in [(0,'inside'),(5,'daylight')]:
        metrics=measure(session/f'book-{index}.jpg')
        print('Reader light',label,json.dumps(metrics),flush=True)
        if balanced:check(label,metrics)
