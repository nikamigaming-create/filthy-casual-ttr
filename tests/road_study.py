"""Roadster dash temporal measurement, with uncompressed witnesses from the
same final-eye sample. Run on a complete uncropped private stereo probe only.
No change to a frame or to any acceptance record.
"""
import argparse,base64,hashlib,json,re
import cv2
import numpy as np
import qa_terminal_report as qa


def reversal(x):
    """Amplitude of a local bright or dark pulse, discount a continuing ramp."""
    v=np.asarray(x,dtype=float)
    a,b=v[1:-1]-v[:-2],v[1:-1]-v[2:]
    return np.where(a*b>0,np.minimum(abs(a),abs(b)),0)


def stats(x,ids,rate):
    x=np.asarray(x,float)
    peak=reversal(x)
    i=int(peak.argmax()+1)
    return dict(max=round(float(peak.max()),2),frame=ids[i],seconds=round(ids[i]/rate,3),
        samples=np.round(x[i-1:i+2],2).tolist(),above8=int(np.sum(peak>8)),
        p95=round(float(np.percentile(peak,95)),2),mean=round(float(peak.mean()),3))


def analyse(path):
    vid=qa.read(path.with_suffix('.json'))
    take=qa.read(path.with_suffix('.check.json'))
    brightness=qa.read(path.with_suffix('.brightness.json'))
    row=vid['frames']
    fps=vid['fps']
    session=take['session']
    sha=qa.sha(path)
    qa.need(sha==brightness['sha256']==take['videoSha256'] and take['sameSession']
            and session['pid']==vid['pid'] and vid['eye']=='stereo' and not vid['audio']
            and (vid['width'],vid['height'])==(2064,1104) and take['frameCount']==len(row)
            and vid['source']=='private simulator final composited stereo'
            and qa.sha(path.with_suffix('.check.json'))==brightness['check']
            and take['lumaSha256']==brightness['source']==hashlib.sha256(
                 ''.join(r['luma96'] for r in row).encode()).hexdigest(),'Changed source or different setup')
    start=next(r['t'] for r in take['events'] if r['label']=='driver')
    end=next((r['t'] for r in take['events'] if r['label']=='circuit'),start+10.5)
    lo,hi=round((start+.7)*fps),round(min(end-.6,start+10)*fps)
    qa.need(65<=hi-lo<=450 and 0<=lo and hi<=len(row),'Unusable motion interval')
    reader=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    regions={'left':(870,81),'right':(630,58)}
    ids=[]
    samples={k:[] for k in regions}
    prev=-1
    try:
        qa.need(reader.set(cv2.CAP_PROP_POS_FRAMES,lo),'Cannot seek')
        for i in range(lo,hi):
            ok,frame=reader.read()
            qa.need(ok and abs(reader.get(cv2.CAP_PROP_POS_FRAMES)-(i+1))<.1 and row[i]['projectionViews']==2,'Unexpected frame')
            number=row[i]['sourceFrame']
            qa.need(number>=prev,'Frames out of order')
            if number==prev:continue
            prev=number
            ids.append(i)
            raw=np.frombuffer(base64.b64decode(row[i]['luma96'],validate=True),np.uint8).reshape(96,192)
            for j,(key,(x,sx)) in enumerate(regions.items()):
                pos=x+1032*j
                # Outer trim, inside the deep slot, with the metal face above
                # as a same-frame illumination reference. Poses are fixed by
                # the driving exercise. Keep both eyes independent.
                strip=cv2.cvtColor(frame[750:870,pos:pos+66],cv2.COLOR_BGR2GRAY).mean(axis=1)
                # Check the long rail and roof separately. A bright rail
                # during a turn does not by itself establish a flicker.
                cx=j*1032
                rail=cv2.cvtColor(frame[594:648,cx+385:cx+710],cv2.COLOR_BGR2GRAY).mean(axis=1)
                roof=cv2.cvtColor(frame[30:92,cx+325:cx+680],cv2.COLOR_BGR2GRAY).mean()
                samples[key].append((strip,raw[71,96*j+sx:96*j+sx+5].mean(),rail,roof))
    finally:reader.release()
    qa.need(len(ids)>50,'Not enough different frames')
    result=dict(sha256=sha,test=path.stem,first=lo,last=hi-1,repeats=hi-lo-len(ids),
        intervalFrames=len(ids),fps=fps,host=session['host'],runtime=session.get('frameTest'),
        recommendedEye=session.get('recommendedEye',session['frameSize']),
        material=session.get('roadMaterial'),
        display=session['frameSize'],margin=session.get('verticalRenderMarginDeg',0),eyes={})
    for key,values in samples.items():
        a=np.stack([v[0] for v in values])
        raw=[v[1]for v in values]
        rail=np.stack([v[2] for v in values])
        roof=[v[3]for v in values]
        # The lip casts two gradients eight pixels apart. When the lower
        # one is shaded, the upper gradient can briefly be the strongest.
        # Independently verify the bottom of the groove and both sides.
        grad=np.diff(a,axis=1)
        slot=np.argmin(grad[:,71:91],axis=1)+71
        contrast=np.median(a[:,72:78].mean(1)-a[:,81:84].min(1))
        edgeFraction=float(np.mean(abs(slot-79)<6))
        trough=np.argmin(a[:,71:91],axis=1)+71
        depth=a[:,81:84].min(1)
        track=(abs(trough-82)<=2)&(a[:,75:78].mean(1)-depth>9)&(a[:,88:90].mean(1)-depth>9)
        grooveFraction=float(np.mean(track))
        qa.need(contrast>18 and grooveFraction>.95,'Check the framing',key,contrast,grooveFraction)
        hottest=int(np.argmax(np.mean(reversal(a[:,67:90]),axis=0)))+67
        result['eyes'][key]=dict(probeColumn=regions[key][0],peakRow=750+hottest,
            gradientLock=round(edgeFraction,4),grooveLock=round(grooveFraction,4),
            contrast=round(float(contrast),2),strongest=stats(a[:,hottest],ids,fps),
            lip=stats(a[:,71:76].mean(1),ids,fps),surface=stats(a[:,46:54].mean(1),ids,fps),
            crossbar=stats(rail[:,8:19].mean(1),ids,fps),
            railEdge=stats(rail[:,22],ids,fps),door=stats(rail[:,34:48].mean(1),ids,fps),
            roof=stats(roof,ids,fps),preEncode=stats(raw,ids,fps))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('key')
    args=parser.parse_args()
    if not re.fullmatch('road-[a-z0-9-]{1,36}',args.key):parser.error('Use a local road recording')
    path=qa.RAW/(args.key+'.mp4')
    output=path.with_suffix('.dash.json')
    qa.need(path.resolve()==path and output.resolve()==output,'Unexpected probe location')
    cv2.setNumThreads(1)
    r=analyse(path)
    output.write_text(json.dumps(r,indent=1),encoding='utf-8')
    print(r['test'],r['intervalFrames'],'distinct',r['repeats'],'repeats')
    for k,x in r['eyes'].items():
        print(k,x['peakRow'],x['contrast'],[(v,x[v]['max'],x[v]['p95'],x[v]['above8'],x[v]['frame'])
              for v in ('strongest','lip','surface','preEncode','crossbar','railEdge','roof')])


if __name__=='__main__':main()
