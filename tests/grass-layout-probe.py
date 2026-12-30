"""Private bounded read-only grass observation; never changes game memory."""
import importlib.util, json, struct, sys, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('native_reader',root/'tests/rack-native-trace.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
state=json.loads((root/'sim-session/state.json').read_text(encoding='utf-8-sig'))
if not state['sessionRunning']:raise RuntimeError('No isolated test session')
r=module.Reader(state['pid'])
report={'pid':state['pid'],'nodes':0,'grass':[],'errors':0,'nativeCode':{}}
try:
 if r.path!=module.EXE_PATH:raise RuntimeError('Unexpected executable')
 host=next(m for m in r.modules if m['name'].lower()=='ttwvr.dll')
 # MO2 reports the virtual Data path to the loader. Hash the enabled physical
 # mod, then join its PE identity to the loaded module before using offsets.
 source=Path(r'D:\TTWVR\MO2\mods\TTWVR\NVSE\Plugins\TTWVR.dll').read_bytes()
 if hashlib.sha256(source).hexdigest()!='503266c4f4c2350b357c8c15021d8bde28973254745d9302b8e3cfde66489a27':raise RuntimeError('Unknown TTR build')
 if module.pe_identity(source)!=module.pe_identity(r.read(host['base'],4096)):raise RuntimeError('Loaded TTR identity mismatch')
 def dump(a,n=64):
  return {'address':hex(a),'words':[hex(v) for v in struct.unpack('<'+'I'*(n//4),r.read(a,n))]}
 seen=set();stack=[(r.u32(0x11DEB7C),0)]
 while stack and len(seen)<30000:
  a,depth=stack.pop()
  if not a or a in seen or depth>48:continue
  seen.add(a)
  try:
   raw=r.read(a,0xC0);vt=struct.unpack_from('<I',raw)[0]
   prop=struct.unpack_from('<I',raw,0xA8)[0]
   if prop and r.u32(prop)==0x10ADEA8:
    data=r.u32(a+0xB8);entry={'node':dump(a,0xD4),'property':dump(prop,0xC0),'data':dump(data,0x54)}
    extra=r.u32(data+0x30)
    if extra:
     entry['extra']=dump(extra,0x2C)
     for offset in [0x14,0x20]:
      pointer=r.u32(extra+offset)
      if pointer:entry['extra'+hex(offset)]=dump(pointer,128)
     blocks=r.u32(extra+0x20)
     if blocks:
      block=r.u32(blocks);entry['extraBlock']=dump(block,0x10)
      payload=r.u32(block+8)
      if payload:entry['extraPayload']=dump(payload,128)
    for offset in [0x7C,0x84]:
     pointer=r.u32(prop+offset)
     if pointer:entry['prop'+hex(offset)]=dump(pointer,0x80)
    for offset in [0x20,0x2C]:
     pointer=r.u32(data+offset)
     if pointer:entry['data'+hex(offset)]=dump(pointer,256)
    pointer=r.u32(a+0xC0)
    if pointer:entry['nodeC0']=dump(pointer,128)
    entry['vtable']=dump(vt,0x100)
    report['grass'].append(entry)
    if len(report['grass'])>=12:break
   # GetAsNiNode vtable slot returns null via the shared stub for non-nodes.
   nodeFn=r.u32(vt+12)
   if nodeFn==0xACBB70:continue
   count=struct.unpack_from('<H',raw,0xA6)[0];children=struct.unpack_from('<I',raw,0xA0)[0]
   if count and count<=4096 and children:
    stack.extend((p,depth+1) for p in struct.unpack('<'+'I'*count,r.read(children,count*4)) if p)
  except (OSError,ValueError,struct.error):report['errors']+=1
 report['nodes']=len(seen)
 for addr in [0xB60A00,0xBAA600]:report['nativeCode'][hex(addr)]=r.read(addr,16384).hex()
finally:
 r.close()
 (root/'work/grass-layout.json').write_text(json.dumps(report,indent=2))
print('Grass observation:',len(report['grass']),'nodes:',report['nodes'],'read failures:',report['errors'])
