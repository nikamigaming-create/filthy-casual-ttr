import os,sys,json,importlib.util,time
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parents[1]
sdir=Path(os.environ.get('SEATED_TEST_DIR') or str(r/'sim-session'))
spec=importlib.util.spec_from_file_location('pose',r/'tests/pool-equipment-pose.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def read(name):
 for _ in range(20):
  try:return json.loads((sdir/name).read_text())
  except (ValueError,OSError):time.sleep(.015)
 raise ValueError('Current snapshot incomplete: '+name)
s=read('state.json');e=read('pool-equipment.json')
hand=np.array(s['handR']['pos']);angles=s['handR']['ypr']
mode=sys.argv[1]
if mode=='wheel':
 a=read('addon-state.json');item=next(i for i in a['previews'] if i['form']==(int(sys.argv[3],16) if len(sys.argv)>3 else 17222))
 rr,scale,off,_=p.world_tracking_map(e);target=np.array(item['center'])@rr*scale+off
 head=np.array(s['head']['pos']);head[1]+=float(a['heightOffset'])
 toward=head-target;toward[1]=0;toward=p.unit(toward)
 target+=toward*float(sys.argv[2]);position=hand+target-np.array(e['palms'][1])
elif mode in ('rear','shot_rear','bridge','bridge_place','bridge_target'):
 w=read('pool-weapon.json');rr,scale,off,_=p.world_tracking_map(e)
 h=0 if mode.startswith('bridge') else 1;key='handL' if h==0 else 'handR'
 hand=np.array(s[key]['pos']);angles=s[key]['ypr']
 axis=p.unit(w['axis']) if h==0 else p.unit([0,-.06,-1])
 if mode in ('shot_rear','bridge_target'):
  axis=np.array(e['items'][9]['tracking'])-np.array(e['items'][8]['tracking']);axis[1]=0;axis=p.unit(axis);axis=p.unit(axis+np.array([0,-.12,0]))
 up=p.unit(np.array([0,1,0])-axis*axis[1])
 localforward=np.array([.936075128,.087661230,-.340703484]) if h==0 else np.array([.087661230,0,.996150344])
 localup=np.array([.012525810,-.992075087,.125020505]) if h==0 else np.array([-.996150344,0,.087661230])
 localup=p.unit(localup-localforward*float(localup@localforward))
 source=np.column_stack([p.unit(np.cross(localforward,localup)),localforward,localup])
 target=np.column_stack([p.unit(np.cross(axis,up)),axis,up])
 native=rr.T@np.array(w['finalWristRotations'][h]).reshape(3,3)
 calibration=p.rotation(angles).T@native
 angles=p.euler(target@source.T@calibration.T).tolist()
 position=hand
 if mode in ('bridge_place','bridge_target'):
  target=np.array(w['rearSocket'])+axis*(float(sys.argv[2]) if len(sys.argv)>2 else .40)
  position=hand+target-np.array(w['bridgeSocket'])
elif mode=='aim':
 w=read('pool-weapon.json');axis=p.unit(np.array(e['items'][9]['tracking'])-np.array(e['items'][8]['tracking']));axis[1]=0;axis=p.unit(axis)
 rot,_=p.limited_rotation(w['axis'],axis,35);angles=p.euler(rot@p.rotation(angles)).tolist();position=hand
elif mode=='place':
 w=read('pool-weapon.json');axis=p.unit(w['axis']);ball=np.array(e['items'][8]['tracking']);target=ball-axis*float(sys.argv[2]);target[1]+=float(sys.argv[3])
 error=float(np.linalg.norm(target-np.array(w['tip'])));delta=target-np.array(w['tip']);position=hand+delta*min(1.,.12/max(error,1e-8))
else:raise ValueError(mode)
print(json.dumps({'position':position.tolist(),'angles':angles,'error':locals().get('error',0)}))
