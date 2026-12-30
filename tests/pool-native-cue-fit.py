"""Private QA: bounded controller-only cue address fit against completed poses."""
import os,importlib.util,json,time,sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];D=Path(os.environ.get('SEATED_TEST_DIR') or str(R/'sim-session'))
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
 deadline=time.perf_counter()+2
 while True:
  s=read('state.json');w=read('pool-weapon.json')
  if s['pid']!=pid or not s['sessionRunning']:raise RuntimeError('Live native cue session required')
  if w['pairedSequence']>0:break
  if time.perf_counter()>=deadline:raise RuntimeError(f"No completed cue pose: {w.get('poseState')}; contact passes={w['contactApplications']}")
  time.sleep(.04)
 e=read('pool-equipment.json')
 axis=np.array(plan['worldAxis'])@p.world_tracking_map(e)[0] if plan else np.array(e['items'][9]['tracking'])-np.array(e['items'][8]['tracking']);axis[1]=0;axis=p.unit(axis+np.array([0,-.18*np.linalg.norm(axis),0]))
 length=float(np.linalg.norm(np.array(w['tip'])-np.array(w['rearSocket'])))
 actual=p.unit(w['axis'])
 # Put the displayed tip on the address mark even with small tracking noise.
 target=np.array(e['items'][8]['tracking'])-.12*axis-length*actual
 error=np.r_[np.array(w['rearSocket'])-target,(actual-axis)*3.0]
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
 for iteration in range(28):
  s,w,error,axis=move(q,400)
  report={'iteration':iteration,'controller':q.tolist(),'rearError':float(np.linalg.norm(error[:3])),'axisError':float(np.linalg.norm(error[3:])/3),'sequence':w['pairedSequence']};history.append(report);print(json.dumps(report),flush=True)
  if report['rearError']<.004 and report['axisError']<.015:break
  if report['axisError']>=.015:
   # Tilt around the measured tracking-space axis. Euler yaw and pitch
   # alone become singular when the starting weapon points backwards.
   actual=p.unit(w['axis'])
   delta,_=p.limited_rotation(actual,axis,24)
   basis=delta@p.rotation(q[3:])
   yaw,pitch,negroll=p.euler(basis)
   trial=q.copy();trial[3:]=[yaw,pitch,-negroll]
   _,_,candidate,_=move(trial,400)
   if np.linalg.norm(candidate[3:])<np.linalg.norm(error[3:]):
    q=trial
   elif report['rearError']>.06:
    # An oblique approach can put the free tip against scenery while the
    # hand is still in its weapon-wheel pose. Address the current ball
    # before trying to yaw the cue through that obstruction.
    translation=-error[:3]
    q[:3]+=translation*min(.65,.10/max(np.linalg.norm(translation),1e-8))
   else:
    # Measure local wrist response at this address. Yaw, pitch and roll
    # of the native underhand grip need not align with tracking axes.
    _,_,base,_=move(q)
    columns=[]
    for component in range(3):
     probe=q.copy();probe[3+component]+=4.
     _,_,measured,_=move(probe)
     columns.append((measured[3:]-base[3:])/4.)
    correction=np.linalg.lstsq(np.column_stack(columns),-base[3:],rcond=.08)[0]
    q[3:]+=correction*min(1.,12./max(np.linalg.norm(correction),1e-8))
  else:
   delta=-error[:3];delta*=min(.75,.10/max(np.linalg.norm(delta),1e-8));q[:3]+=delta
 else:raise RuntimeError('Bounded native cue fit did not converge')
finally:
 out=R/'work/pool-equipment/equipped-controller-fit.json'
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps({'pid':pid,'history':history},indent=2))
