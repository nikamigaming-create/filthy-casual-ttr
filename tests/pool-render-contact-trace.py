"""Read-only bounded held-cue root/render-leaf contact trace; no input or hooks.
Exact 7EB72860 host only. Samples are asynchronous: root/leaf identity and root stability are recorded.
"""
import argparse, ctypes as C, importlib.util, json, struct, time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("racktrace",Path(__file__).with_name("rack-native-trace.py"))
trace=importlib.util.module_from_spec(spec);spec.loader.exec_module(trace)
HOST_SHA='7eb72860d209d9b9bdd774607220ee63323367aa9fa525f6eb1b23184f30f91e'
HOST_FILE=Path('D:/TTWVR/MO2/mods/TTWVR Latest - Compatibility Test/NVSE/Plugins/TTWVR.dll')
SLOTS=((0x1416775,0x1417410,0x1417414),(0x1416844,0x141684C,0x1416850))
SIGNATURES=((0x1AEEC0,bytes.fromhex('e88b71feff84c0')),(0x1A86BC,bytes.fromhex('b001c332c0c3')))
SLOT_OPERANDS=((0x1A8692,SLOTS[0][0]),(0x1A869B,SLOTS[1][0]),(0x1A86A3,SLOTS[1][1]),(0x1A86A9,SLOTS[0][1]),(0x1A86B0,SLOTS[1][2]),(0x1A86B6,SLOTS[0][2]))
def host_contract(path):
 if trace.digest(path)!=HOST_SHA:raise ValueError('Unknown host build')
 identity=trace.pe_identity(path.read_bytes()[:4096])
 if identity['machine']!=0x14c or identity['magic']!=0x10b or identity['timestamp']!=0x6AF60DF2:
  raise ValueError('Host PE mismatch')
 return identity
TIP=np.array([0.,0.,-.015941106])
AXIS=np.array([.9984994567551126,0.,-.054761618490917145])
def transform(raw):
 a=np.array(struct.unpack('<13f',raw));return a[:9].reshape(3,3),a[9:12],a[12]
def point(raw,p):
 rot,pos,scale=transform(raw);return (pos+rot@p*scale).tolist()
def leaf(r,root):
 if r.u32(root) not in (0x109B5AC,0x10A8F90):return None
 count=struct.unpack('<H',r.read(root+0xA6,2))[0]
 if count!=1:return None
 child=r.u32(r.u32(root+0xA0));return child if r.u32(child) in (0x109CD44,0x109D454) else None
def inspect(r,ref):
 render=r.u32(ref+0x64);root=r.u32(render+0x14);child=leaf(r,root)
 out={'reference':ref,'refID':r.refid(ref),'root':root,'leaf':child}
 if not child:return out
 rw=r.read(root+0x68,52);lw=r.read(child+0x68,52)
 out.update(rootWorld=list(struct.unpack('<13f',rw)),leafWorld=list(struct.unpack('<13f',lw)),leafLocal=list(struct.unpack('<13f',r.read(child+0x34,52))))
 data=r.u32(child+0xB8);count=struct.unpack('<H',r.read(data+8,2))[0]
 if count==266:
  verts=np.frombuffer(r.read(r.u32(data+0x20),count*12),dtype='<f4').reshape(-1,3)
  end=verts[np.abs(verts[:,0]-verts[:,0].max())<.01].mean(axis=0)
  tail=verts[np.abs(verts[:,0]-verts[:,0].min())<.01].mean(axis=0)
  out.update(rootTip=point(rw,TIP),leafTip=point(lw,end),leafTail=point(lw,tail),rawTip=end.tolist(),rawTail=tail.tolist())
 else:out.update(rootCenter=point(rw,np.zeros(3)),leafCenter=point(lw,np.zeros(3)))
 out['rootStable']=rw==r.read(root+0x68,52)
 out['identityStable']=r.u32(render+0x14)==root and leaf(r,root)==child
 return out
def ball_ref(r,wanted):
 player=r.u32(0x11DEA3C);node=r.u32(player+0x40)+0xAC;seen=set()
 for _ in range(8192):
  if not node or node in seen:break
  seen.add(node);ref=r.u32(node)
  if ref and r.refid(ref)==wanted:return ref
  node=r.u32(node+4)
 return None
def main():
 p=argparse.ArgumentParser();p.add_argument('--seconds',type=float,default=10);p.add_argument('--hz',type=float,default=30);p.add_argument('--out',type=Path,default=ROOT/'evidence/pool-render-contact-trace.json');p.add_argument('--host-file',type=Path,default=HOST_FILE);p.add_argument('--ball-ref',type=lambda v:int(v,0));p.add_argument('--selftest',action='store_true');a=p.parse_args()
 if a.selftest:
  import pefile
  host_contract(a.host_file);pe=pefile.PE(str(a.host_file))
  for rva,want in SIGNATURES:assert pe.get_data(rva,len(want))==want
  for operand,want in SLOT_OPERANDS:
   assert struct.unpack('<I',pe.get_data(operand,4))[0]==pe.OPTIONAL_HEADER.ImageBase+want
  print('PASS: exact new host, native signatures and both slot identities; no process opened');return
 if not 0<a.seconds<=30 or not 1<=a.hz<=60:raise ValueError('Bounded trace only')
 state=trace.source_json(ROOT/'sim-session/state.json')
 if not state or time.time()-(ROOT/'sim-session/state.json').stat().st_mtime>5:raise ValueError('Fresh simulator PID required')
 expected=host_contract(a.host_file);pid=state['pid'];r=trace.Reader(pid)
 try:
  host=next(m for m in r.modules if m['name'].lower()=='ttwvr.dll')
  if r.path.resolve()!=trace.EXE_PATH.resolve() or trace.digest(r.path)!=trace.EXE_SHA:raise ValueError('Unknown game build')
  base=host['base']
  if trace.pe_identity(r.read(base,4096))!=expected:raise ValueError('Loaded PE mismatch')
  for rva,want in SIGNATURES:
   if r.read(base+rva,len(want))!=want:raise ValueError('Loaded signature mismatch')
  for operand,want in SLOT_OPERANDS:
   if r.u32(base+operand)!=base+want:raise ValueError('Loaded slot layout mismatch')
  mapped=Path(host['path'])
  # MO2's virtual module path can shadow another profile's physical file.
  # Exact owned host SHA, loaded PE, instructions and slot operands gate reads.
  physical_hash=trace.digest(mapped) if mapped.is_file() else None
  equipment=trace.source_json(ROOT/'sim-session/pool-equipment.json') or {}
  items=equipment.get('items',[]);wanted=a.ball_ref or (items[8].get('ref',0) if len(items)>8 else 0)
  ball=ball_ref(r,wanted) if wanted else None;rows=[];start=time.perf_counter()
  frequency=C.c_longlong();r.k.QueryPerformanceFrequency(C.byref(frequency))
  print('Read-only render trace ready, PID',pid,flush=True)
  while time.perf_counter()-start<a.seconds:
   counter=C.c_longlong();r.k.QueryPerformanceCounter(C.byref(counter))
   row={'elapsed':time.perf_counter()-start,'qpc':counter.value}
   try:
    row['heldRenderFlags']=list(r.read(base+0x141748E,2))
    row['slots']=[]
    for flag,ref,node in SLOTS:
     if not r.read(base+flag,1)[0]:continue
     ptr=r.u32(base+ref);entry=inspect(r,ptr);entry['heldNode']=r.u32(base+node);row['slots'].append(entry)
    if ball:row['ball']=inspect(r,ball)
    current=trace.source_json(ROOT/'sim-session/state.json');row['frame']=current.get('frame');row['pid']=current.get('pid')
    row['controllerState']={key:current.get(key)for key in ['handL','handR','head','controls']}
    equipment=trace.source_json(ROOT/'sim-session/pool-equipment.json')
    if equipment:
     row['mainLoopEquipment']={'held':[item for item in equipment['items'][:4]if item['held']], 'ball':equipment['items'][8], 'fileAge':time.time()-(ROOT/'sim-session/pool-equipment.json').stat().st_mtime}
    if row['pid']!=pid:raise ValueError('Session changed')
   except (OSError,ValueError) as e:row['error']=str(e)
   rows.append(row);time.sleep(1/a.hz)
  a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps({'pid':pid,'atomic':False,'readOnly':True,'hostSHA256':HOST_SHA,'hostFile':str(a.host_file),'mappedVirtualPath':str(mapped),'physicalPathSHA256':physical_hash,'ballRefID':wanted,'qpcFrequency':frequency.value,'rows':rows},indent=2))
  print('Wrote',a.out,'samples',len(rows),'heldSamples',sum(bool(x.get('slots'))for x in rows))
 finally:r.close()
if __name__=='__main__':main()
