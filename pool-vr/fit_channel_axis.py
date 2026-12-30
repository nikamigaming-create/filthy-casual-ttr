import json,numpy as np
import stroke_study as s
import audit_stroke_contact as ac
base=s.TUNING.copy();best=None
# Keep the raised anatomical thumb pose fixed; fit its channel to the shaft.
for dx in np.linspace(-2,2,41):
 s.TUNING['bridge_x']=base['bridge_x']+dx;s.TUNING['thumb_x']=base['thumb_x']+dx
 for slope in np.linspace(.08,.20,49):
  s.CUE_SLOPE=float(slope);p=s.pose(4.62);v=ac.vertices('left',p);cl,_=ac.clearances('left',v,4.62);neg=np.minimum(cl-.03,0)
  cost=100*float(neg@neg)+.0001*dx*dx+.01*(slope-.1)**2
  if best is None or cost<best[0]:best=(cost,float(dx),float(slope),float(cl.min()))
print('best',best)
s.TUNING.update(base);s.TUNING['bridge_x']+=best[1];s.TUNING['thumb_x']+=best[1]
(ac.a.WORK/'study-channel-fit.json').write_text(json.dumps(dict(tuning=s.TUNING,slope=best[2],clearance=best[3]),indent=2))
