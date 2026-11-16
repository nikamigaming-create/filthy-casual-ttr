"""Private QA: bounded controller-only cue address fit against completed poses."""
import importlib.util,json,time,sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];D=R/'sim-session'
spec=importlib.util.spec_from_file_location('p',R/'tests/pool-equipment-pose.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def read(name):
 for _ in range(20):
  try:return json.loads((D/name).read_text())
  except (OSError,ValueError):time.sleep(.02)
 raise RuntimeError(name)
pid=read('state.json')['pid'];history=[]
plan=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')) if len(sys.argv)>1 else None
if plan and plan['pid']!=pid:raise RuntimeError('Shot plan belongs to another session')
def observe():
 s=read('state.json');w=read('pool-weapon.json');e=read('pool-equipment.json')
 if s['pid']!=pid or not s['sessionRunning'] or w['pairedSequence']<=0:raise RuntimeError('Completed native cue session required')
 axis=np.array(plan['worldAxis'])@p.world_tracking_map(e)[0] if plan else np.array(e['items'][9]['tracking'])-np.array(e['items'][8]['tracking']);axis[1]=0;axis=p.unit(axis+np.array([0,-.12*np.linalg.norm(axis),0]))
 length=float(np.linalg.norm(np.array(w['tip'])-np.array(w['rearSocket'])))
 target=np.array(e['items'][8]['tracking'])-(length+.12)*axis
 actual=p.unit(w['axis']);error=np.r_[np.array(w['rearSocket'])-target,(actual-axis)*3.0]
 return s,w,error,axis
def move(q,ms=240):
 s=read('state.json');head=np.array(s['head']['pos'])
 if np.linalg.norm(q[:3]-head)>.85 or not -.1<q[1]<1.7:raise RuntimeError('Controller target exceeds human reach')
 before=s['cmdSeq'];cmd=D/'command.txt'
 cmd.write_text('hand r to grip '+' '.join(f'{x:.6f}' for x in q)+f' {ms}\n')
 deadline=time.perf_counter()+1
 while read('state.json')['cmdSeq']<=before:
  if time.perf_counter()>deadline:raise RuntimeError('XR ack timeout')
  time.sleep(.01)
 time.sleep(ms/1000+.22)
 return observe()
s,w,error,axis=observe();q=np.r_[s['handR']['pos'],s['handR']['ypr']]
try:
 for iteration in range(16):
  s,w,error,axis=move(q,400)
  report={'iteration':iteration,'controller':q.tolist(),'rearError':float(np.linalg.norm(error[:3])),'axisError':float(np.linalg.norm(error[3:])/3),'sequence':w['pairedSequence']};history.append(report);print(json.dumps(report),flush=True)
  if report['rearError']<.003 and report['axisError']<.005:break
  if report['axisError']>.005:
   jac=np.zeros((3,2))
   for col,k in enumerate((3,4)):
    _,_,base,_=move(q,300)
    probe=q.copy();probe[k]+=4;_,_,e,_=move(probe,300);jac[:,col]=(e[3:]-base[3:])/4
   _,_,error,_=move(q,300)
   delta=np.linalg.lstsq(jac,-error[3:],rcond=.01)[0];delta*=min(1.,15/max(np.linalg.norm(delta),1e-8))
   for factor in (1.,.5,.25):
    trial=q.copy();trial[3:5]+=delta*factor;_,_,candidate,_=move(trial,400)
    if np.linalg.norm(candidate[3:])<np.linalg.norm(error[3:]):q=trial;break
   else:raise RuntimeError('Native orientation did not improve at fixed hand position')
  else:
   delta=-error[:3];delta*=min(.75,.10/max(np.linalg.norm(delta),1e-8));q[:3]+=delta
 else:raise RuntimeError('Bounded native cue fit did not converge')
finally:(R/'work/pool-equipment/equipped-controller-fit.json').write_text(json.dumps({'pid':pid,'history':history},indent=2))
