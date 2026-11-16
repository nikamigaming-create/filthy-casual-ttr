import json, math, sys, time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
def read(name):
 for _ in range(15):
  try:return json.loads((R/'sim-session'/name).read_text(encoding='utf-8-sig'))
  except (ValueError,OSError):time.sleep(.03)
 raise RuntimeError(name)
e=read('pool-equipment.json');a=read('addon-state.json');s=read('state.json')
hand=int(sys.argv[1]);index=int(sys.argv[2]);g=a['gloves'][hand]
start=np.array(g['forward']);start/=np.linalg.norm(start)
end=np.array(e['items'][index]['tracking'])-g['origin'];end/=np.linalg.norm(end)
v=np.cross(start,end);c=float(start@end)
if c<-.999:raise RuntimeError('Turn toward object first')
k=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
d=np.eye(3)+k+k@k/(1+c)
y,p,r=np.radians(s['handR' if hand else 'handL']['ypr'])
cy,sy,cp,sp,cr,sr=math.cos(y),math.sin(y),math.cos(p),math.sin(p),math.cos(r),math.sin(r)
cur=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]])@np.array([[cr,sr,0],[-sr,cr,0],[0,0,1]])
result=d@cur;f=-result[:,2];up=result[:,1]
yaw=math.atan2(-f[0],-f[2]);pitch=math.asin(float(np.clip(f[1],-1,1)))
right=np.cross(f,[0,1,0]);right/=np.linalg.norm(right);trueup=np.cross(right,f)
roll=math.atan2(float(up@right),float(up@trueup))
print(json.dumps(np.degrees([yaw,pitch,roll]).tolist()))
