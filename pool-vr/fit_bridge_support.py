import json,numpy as np
import stroke_study as s
import audit_stroke_contact as ac
side='left';verts,bones,tris=ac.PARTS[side]
masks=[]
for f in range(1,5):
 w=np.zeros(len(verts))
 for name,mat,ids,weights in bones:
  if ('L Finger'+str(f)) in name:w[ids]+=weights
 masks.append(w>.55)
for i in range(4):
 key='bridge_flex'+str(i+1);best=None
 for angle in np.linspace(-20,40,241):
  s.TUNING[key]=float(angle);v=ac.vertices(side,s.pose(4.62));low=v[masks[i],2].min();cost=abs(low-53.92)
  if best is None or cost<best[0]:best=(cost,angle,low)
 s.TUNING[key]=float(best[1]);print(key,best)
print('CONTACT',ac.audit());print(s.TUNING)
(ac.a.WORK/'study-contact-tuning.json').write_text(json.dumps(s.TUNING,indent=2))
