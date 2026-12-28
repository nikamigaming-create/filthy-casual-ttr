'''Rank footprints in the navigation data before checking native game collision.'''
import json
from pathlib import Path
import collections, math, argparse
import numpy as np
import cv2

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work/release-audit'
STEP=5

def shortlist(row):
    mesh=np.asarray(row['mesh'],np.float32)
    limits=np.ptp(mesh[:,:,2],axis=1)
    floor=mesh[limits<24]
    heights=floor[:,:,2].mean(axis=1)
    if not len(floor):return []
    choices=[]
    known=[]
    for level,n in collections.Counter(np.round(heights/16)*16).most_common():
        if n<4 or any(abs(level-q)<40 for q in known):continue
        layer=floor[np.abs(heights-level)<24]
        known.append(level)
        ctr=layer[:,:,:2].mean(axis=(0,1))
        extent=int(np.ceil(np.linalg.norm(layer[:,:,:2]-ctr,axis=-1).max()/STEP)+65)
        if extent>1500:continue
        height,side=extent*2,extent*2
        mask=np.zeros((height,side),np.uint8)
        for tri in layer:
            cv2.fillConvexPoly(mask,np.rint((tri[:,:2]-ctr)/STEP+extent).astype(np.int32),1)
        for kind,name,x,y,z in row['refs']:
            if not -30<z-level<115 or kind not in ('DOOR','FURN','CONT','ACHR'):continue
            xy=np.rint((np.array([x,y])-ctr)/STEP+extent).astype(int)
            rad={'DOOR':110,'FURN':45,'CONT':34,'ACHR':23}[kind]
            cv2.circle(mask,tuple(xy),round(rad/STEP),0,-1)
        def average(a,w,h):
            return cv2.boxFilter(a,cv2.CV_32F,(w,h),normalize=True,borderType=cv2.BORDER_CONSTANT)
        for yaw in range(0,180,15):
            mat=cv2.getRotationMatrix2D((extent,extent),-yaw,1)
            oriented=cv2.warpAffine(mask,mat,(side,height),flags=cv2.INTER_NEAREST)
            footprint=average(oriented,51,27)
            playable=average(oriented,69,47)
            approach=average(oriented,87,63)
            rank=footprint*.41+playable*.36+approach*.23
            for _ in range(4):
                _,best,_,centre=cv2.minMaxLoc(rank)
                if best<.4:break
                px,py=centre
                cover=[round(float(a[py,px]),3) for a in (footprint,playable,approach)]
                cx,cy=(cv2.invertAffineTransform(mat)@np.array([px,py,1])-extent)*STEP+ctr
                choices.append(dict(x=round(float(cx),2),y=round(float(cy),2),yaw=yaw,floor=round(float(np.median(layer[:,:,2])),1),coverage=cover,score=round(best,4)))
                cv2.circle(rank,centre,32,0,-1)
    chosen=[]
    for p in sorted(choices,key=lambda t:(-t['score'],t['yaw']%90!=0)):
        if any(math.hypot(p['x']-z['x'],p['y']-z['y'])<92 and abs(p['floor']-z['floor'])<38 and
               abs((p['yaw']-z['yaw']+90)%180-90)<45 for z in chosen):continue
        chosen.append(p)
        if len(chosen)>=12:break
    return chosen

def run():
    cv2.setNumThreads(1)
    data=json.loads((WORK/'nav-floors.json').read_text())
    out={}
    for room,row in data.items():
        options=shortlist(row)
        out[room]=dict(title=row['title'],cell=row['key'],options=options)
        print(room,options[0]['coverage'] if options else None)
    dest=WORK/'table-sites.json'
    if dest.resolve()!=dest:raise ValueError('Unexpected scratch target')
    dest.write_text(json.dumps(out,indent=2))

if __name__=='__main__':run()
