"""Generate a disposable contact sheet for a named installer_take recording."""
import re
import cv2,numpy as np, sys, json
from pathlib import Path
d=Path(__file__).resolve().parents[1]/'work/release-audit'
name=sys.argv[1]
if not re.fullmatch(r'[a-z0-9-]+',name):raise ValueError(name)
src=d/f'{name}.mp4'
if not src.exists():src=d.parents[1]/'outputs/FC-1.3.1-Review'/src.name
rec=json.loads((d/f'{name}.check.json').read_text())
meta=rec['capture']
shots={}
for row in rec.get('table',[]):
    if row.get('moving') and row['shots'] not in shots:shots[row['shots']]=row['t']
seconds=meta['wallSeconds']
ts=[float(x) for x in sys.argv[2:]] or [2.5,*shots.values(),seconds-1.25] if shots or len(sys.argv)>2 else list(np.linspace(.6,seconds-.5,12))
cap=cv2.VideoCapture(str(src))
w=(466 if len(ts)>12 else 612) if meta['eye']=='stereo' else 405
h=round(w*meta['height']/meta['width'])
cols=3 if len(ts)>12 or meta['eye']=='right' else 2
out=np.zeros(((h+20)*((len(ts)+cols-1)//cols),w*cols,3),np.uint8)
for i,t in enumerate(ts):
    x=i%cols*w;y=i//cols*(h+20)
    cap.set(cv2.CAP_PROP_POS_FRAMES,round(t*meta['fps']))
    ok,frame=cap.read()
    if not ok:continue
    out[y+20:y+20+h,x:x+w]=cv2.resize(frame,(w,h),interpolation=cv2.INTER_AREA)
    cv2.putText(out,f"{name}   {t:.1f} s   "+("L  /  R" if meta['eye']=='stereo' else "Right"),(x+8,y+15),cv2.FONT_HERSHEY_SIMPLEX,.42,(168,240,168),1,cv2.LINE_AA)
cap.release()
cv2.imwrite(str(d/'review.jpg'),out,[cv2.IMWRITE_JPEG_QUALITY,91])
print(name,seconds,meta['repeatedFrames'],'repeats',rec['stereoPairs'],'of',rec['frameCount'],'pairs',shots)
