import json,numpy as np
import stroke_study as s
import audit_stroke_contact as ac
bounds={'bridge_x':(-.8,-.2),'thumb_x':(0,.8),'thumb_z':(-1.3,-.5)}
s.TUNING['thumb_z']=-.9;s.TUNING['thumb_x']=.4
for it in range(5):
 for key,(lo,hi) in bounds.items():
  best=None;center=s.TUNING[key];span=(hi-lo)/(2**it)
  for val in sorted(set([center,*np.linspace(max(lo,center-span),min(hi,center+span),11)])):
   s.TUNING[key]=float(val);p=s.pose(4.62);v=ac.vertices('left',p);cl,_=ac.clearances('left',v,4.62);neg=np.minimum(cl-.045,0);cost=float(neg@neg)
   # Preserve anatomical thumb/index proximity; no lateral escape.
   tip=ac.a.world(p,'Bip01 L Thumb12')[:3,3];knuckle=ac.a.world(p,'Bip01 L Finger1')[:3,3]
   cost+=max(0,abs(tip[0]-knuckle[0])-3.8)**2*10
   if best is None or cost<best[0]:best=(cost,val,cl.min(),tip[0]-knuckle[0])
  s.TUNING[key]=float(best[1])
 print(it,best,flush=True)
print(s.TUNING);(ac.a.WORK/'study-contact-tuning.json').write_text(json.dumps(s.TUNING,indent=2))
