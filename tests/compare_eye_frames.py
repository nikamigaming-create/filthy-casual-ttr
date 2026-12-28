"""Compare the composed eyes before compression and after decoding the MP4.

Use installer_take.py --source-check. This is diagnostic only. It never
rewrites a frame, crops a delivery or approves a gameplay attempt.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import cv2
import numpy as np
import qa_terminal_report as qa

def report(path):
    cap=qa.read(path.with_suffix('.json'))
    take=qa.read(path.with_suffix('.check.json'))
    qa.need(qa.sha(path)==take['videoSha256'] and cap['source']=='private simulator final composited stereo'
            and take['sameSession'] and cap['pid']==take['session']['pid'] and not cap['audio']
            and cap['eye'] in ('stereo','right') and not cap['ffmpegExit'], 'Mismatched video')
    rows=cap['frames']
    qa.need(hashlib.sha256(''.join(row['luma96'] for row in rows).encode()).hexdigest()==take['lumaSha256'],
            'Missing original samples')
    samples=[]
    video=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    eyes=2 if cap['eye']=='stereo' else 1
    try:
        for i,r in enumerate(rows):
            raw=np.frombuffer(base64.b64decode(r['luma96'],validate=True),np.uint8).reshape((96,96*eyes))
            ok,bgr=video.read()
            qa.need(ok and r['frame']==i and r['projectionViews']==2,'Incomplete source',i)
            saved=cv2.cvtColor(cv2.resize(bgr,(96*eyes,96),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
            samples.append(np.stack((raw,saved)))
        qa.need(not video.read()[0] and len(samples)==take['frameCount'],'Unexpected frame count')
    finally:video.release()
    result=dict(filename=path.name,sha256=take['videoSha256'],source=take['lumaSha256'],
                pid=cap['pid'],frames=len(rows),fps=cap['fps'],accepted=take['accepted'],
                duplicate=take['duplicates'],eyes={})
    if 'transactionSha256' in take:
        joined=[r['transaction'] for r in rows]
        qa.need(hashlib.sha256(json.dumps(joined,sort_keys=True).encode()).hexdigest()==take['transactionSha256']
                and len({r['epoch'] for r in joined})==1 and
                all(0<r['selected']<=r['latest'] and r['xrDisplayNs']==r['xrSampleNs'] for r in joined),
                'Unmatched display transactions')
        error=np.rad2deg([r['projectionRad'] for r in joined])
        prior=np.rad2deg([r['lagRad'] for r in joined])
        selected=[r['selected'] for r in joined]
        latest=[r['latest'] for r in joined]
        result['pose']=dict(epoch=joined[0]['epoch'],sha256=take['transactionSha256'],
            exact=len(joined),past=sum(a!=b for a,b in zip(selected,latest)),
            maximumDepth=max(b-a for a,b in zip(selected,latest)),
            missesDuring=joined[-1]['misses']-joined[0]['misses'],missesTotal=joined[-1]['misses'],
            peakHeadGapDeg=round(float(prior.max()),4),peakHeadFrame=int(prior.argmax()),
            projectedPeakDeg=[round(float(x),4) for x in error.max(axis=0)],
            projectionErrorCount=int((error.max(axis=1)>.05).sum()))
        if 'verticalRenderMarginDeg' in take['session']:
            expected=take['session']['verticalRenderMarginDeg']
            display=np.rad2deg([r['displayFovRad'] for r in joined])
            submitted=np.rad2deg([r['submittedFovRad'] for r in joined])
            clearance=np.array([r['clearance'] for r in joined])
            qa.need(all(r['renderMarginDeg']==expected for r in joined)
                    and np.allclose(display,[-54,44,55,-55,-44,54,55,-55],atol=.001)
                    and np.allclose(submitted[:,[2,3,6,7]],
                                    np.array([1,-1,1,-1])*(55+expected),atol=.001),
                    'Check actual display or submitted vertical fields')
            result['optics']=dict(requestedExtraDeg=expected,
                display=display[0].round(3).tolist(),rendered=submitted[0].round(3).tolist(),
                minClearance=clearance.min(axis=0).round(6).tolist(),
                uncovered=(clearance<-.00001).sum(axis=0).tolist(),
                uncoveredFrames=np.flatnonzero(clearance.min(axis=1)<-.00001).tolist())
    result['xrRuntime']=take['session']['modules']['bvr_xrsim32.dll']
    result['host']=take['session']['hostSha']
    result['archive']=take['session']['archive']
    result['check']=qa.sha(path.with_suffix('.check.json'))
    data=np.stack(samples)
    for eye,block in zip(['left','right'] if eyes==2 else ['right'],np.split(data,eyes,axis=3)):
        a,b=block[:,0],block[:,1]
        # Preserve both eye metrics. A sudden increase in pixel error after
        # encoding is different from a pulse already in the source.
        mae=np.mean(cv2.absdiff(a.reshape(-1,96),b.reshape(-1,96)).reshape(a.shape),axis=(1,2))
        result['eyes'][eye]=dict(meanError=round(float(np.mean(mae)),3),
            worstError=round(float(np.max(mae)),3),worstFrame=int(np.argmax(mae)),
            meanError99=round(float(np.percentile(mae,99)),3))
        for name,m in [('source',a),('decoded',b)]:
            edge=np.column_stack([np.mean(side<6,axis=(1,2)) for side in
                    (m[:,:4],m[:,-4:],m[:,:,:4],m[:,:,-4:])])
            pop=edge[1:-1]-np.maximum(edge[:-2],edge[2:])
            high=np.max(pop,axis=1)
            cuts=np.abs(np.diff(m.astype(np.int16),axis=0)).mean(axis=(1,2))
            q=result['eyes'][eye][name]=dict()
            q['jumps']=[(int(k+1),round(float(cuts[k]),2)) for k in np.argsort(cuts)[-7:][::-1]]
            q['edgePops']=[(int(k+1),round(float(high[k]),2)) for k in np.flatnonzero(high>.18)]
            for area,d in [('all',m),('upper',m[:,6:40,16:80]),('lower',m[:,52:85,12:84])]:
                avg=d.mean(axis=(1,2))
                down=avg[1:-1]-avg[:-2]
                up=avg[1:-1]-avg[2:]
                pulse=np.where(down*up>0,np.minimum(abs(down),abs(up)),0)
                q[area]=dict(maxPulse=round(float(np.max(pulse)),2),frame=int(1+np.argmax(pulse)),
                             pulsesAbove8=[int(i+1) for i in np.flatnonzero(pulse>8)])
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label')
    key=cli.parse_args().label
    if not re.fullmatch('[a-z0-9-]{2,42}',key):cli.error('Unknown recording name')
    cv2.setNumThreads(1)
    p=qa.RAW/(key+'.mp4')
    result=report(p)
    dest=qa.RAW/(key+'.brightness.json')
    qa.need(dest.resolve()==dest,'Unexpected diagnostic path')
    dest.write_text(json.dumps(result,indent=2))
    print('Frames compared',result['frames'],'accepted by recorder',result['accepted'])
    if 'optics' in result:print('Optics', {k:v for k,v in result['optics'].items() if k!='uncoveredFrames'})
    if 'pose'in result:print('Pose audit',result['pose'])
    for eye,data in result['eyes'].items():
        print(eye,data['meanError'],'mean luma error, 99th',data['meanError99'])
        for v in ('source','decoded'):
            d=data[v]
            print(v,'jumps',d['jumps'][:4],'edges',d['edgePops'][:5],'largest pulse',d['all']['maxPulse'])
