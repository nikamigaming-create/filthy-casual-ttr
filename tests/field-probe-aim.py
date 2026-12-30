"""Solve only simulator controller rotation towards measured native screen pixels."""
import json, math, sys, time
from pathlib import Path
root=Path(r'D:\code\ttwvr-seated-controls')
def read_state(path):
 for attempt in range(20):
  try:return json.loads(path.read_text(encoding='utf-8-sig'))
  except (OSError,ValueError):time.sleep(.02)
 raise RuntimeError('No complete runtime state: '+str(path))
a=read_state(root/'sim-session/enclave-state.json')
s=read_state(root/'sim-session/state.json')
u,v=map(float,sys.argv[1:3])
tl,tr,bl=a['screenCorners']
target=[x+u*(r-x)+v*(b-x) for x,r,b in zip(tl,tr,bl)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a):
 n=math.sqrt(dot(a,a));assert n>1e-5
 return [v/n for v in a]
def mul(a,b):return [[sum(a[i][k]*b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def rot(y,p,r):
 y,p,r=map(math.radians,(y,p,r));cy,sy,cp,sp,cr,sr=math.cos(y),math.sin(y),math.cos(p),math.sin(p),math.cos(r),math.sin(r)
 return mul(mul([[cy,0,sy],[0,1,0],[-sy,0,cy]],[[1,0,0],[0,cp,-sp],[0,sp,cp]]),[[cr,sr,0],[-sr,cr,0],[0,0,1]])
start=norm(a['aimTracking']);end=norm([x-y for x,y in zip(target,a['emitter'])])
v=cross(start,end);c=dot(start,end)
assert c>-.98,'Probe would need a backwards wrist turn'
k=[[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]];k2=mul(k,k)
delta=[[(1 if i==j else 0)+k[i][j]+k2[i][j]/(1+c) for j in range(3)] for i in range(3)]
result=mul(delta,rot(*s['handR']['ypr']));forward=[-row[2] for row in result];up=[row[1] for row in result]
yaw=math.atan2(-forward[0],-forward[2]);pitch=math.asin(max(-1,min(1,forward[1])));right=norm(cross(forward,[0,1,0]));trueup=cross(right,forward);roll=math.atan2(dot(up,right),dot(up,trueup))
print(json.dumps({'position':s['handR']['pos'],'angles':[math.degrees(x) for x in (yaw,pitch,roll)],'target':target,'hovered':a['hovered']}))
