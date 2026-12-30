import json,numpy as np
import stroke_study as s
import audit_stroke_contact as ac
bounds={'bridge_x':(-1.5,.4),'bridge_z':(.15,.5),'thumb_x':(0,2.5),'thumb_z':(-.7,.8),'grip_x':(-.5,2.5),'grip_z':(-1,2),'grip_flex':(-24,3),'grip_thumb_x':(-1.8,1.8),'grip_thumb_z':(-1.8,1.8)}
s.TUNING["thumb_z"]=-.7
initial=s.TUNING.copy()
def score(side):
 p=s.pose(4.62);v=ac.vertices(side,p);cl,_=ac.clearances(side,v,4.62)
 pen=np.minimum(cl-.035,0);cost=float(pen@pen)*100
 if side=='left':cost+=1000*np.minimum(v[:,2]-53.85,0).dot(np.minimum(v[:,2]-53.85,0))
 return cost,cl.min()
for side,keys in [('left',['bridge_x','bridge_z','thumb_x','thumb_z']),('right',['grip_x','grip_z','grip_flex','grip_thumb_x','grip_thumb_z'])]:
 for iteration in range(7):
  for key in keys:
   lo,hi=bounds[key];center=s.TUNING[key];span=(hi-lo)/(2**iteration)
   options=sorted(set([center,*np.linspace(max(lo,center-span),min(hi,center+span),9)]));best=None
   for val in options:
    s.TUNING[key]=float(val);cost,clear=score(side);cost+=.0001*sum((s.TUNING[k]-initial[k])**2 for k in keys)
    if best is None or cost<best[0]:best=(cost,val,clear)
   s.TUNING[key]=float(best[1])
  print(side,iteration,score(side),s.TUNING,flush=True)
(ac.a.WORK/'study-contact-tuning.json').write_text(json.dumps(s.TUNING,indent=2))
