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
 seen=set();stack=[(r.u32(0x11DEB7C),0)];groups={};examples=[]
 while stack and len(seen)<30000:
  a,depth=stack.pop()
  if not a or a in seen or depth>48:continue
  seen.add(a)
  try:
   raw=r.read(a,0xC0);vt=struct.unpack_from('<I',raw)[0]
   geometryFn=r.u32(vt+28)
   if geometryFn!=0xACBB70:
    prop=r.u32(a+0xA8);data=r.u32(a+0xB8)
    if prop and data:
     typ=r.u32(prop+0x1C);flags=r.u32(prop+0x24);name=''
     try:name=r.read(r.u32(a+8),80).split(bytes([0]))[0].decode('ascii',errors='replace')
     except (OSError,ValueError):pass
     key=f'{typ:x}:{flags:x}';groups[key]=groups.get(key,0)+1
     if typ<32 and (flags&6 or typ==2) and sum(e['flags2']==flags for e in examples)<6 and len(examples)<18:
      bound=r.u32(a+0x20);xyz=struct.unpack('<4f',r.read(bound,16));entry={'name':name,'type':typ,'flags2':flags,'bound':xyz,'nodeFlags':r.u32(a+0x30),'vtable':hex(vt),'nodeAddress':hex(a),'dataAddress':hex(data),'dataWords':[hex(v) for v in struct.unpack('<21I',r.read(data,84))],'propertyVtable':hex(r.u32(prop)),'alpha':struct.unpack('<f',r.read(prop+0x28,4))[0],'fns':[hex(r.u32(vt+i*4)) for i in [3,7,8,9]],'parents':[]}
      buf=r.u32(data+0x34)
      if buf:
       words=struct.unpack('<21I',r.read(buf,84));entry['bufferWords']=[hex(v) for v in words]
       streams=words[8]
       if 0<streams<=4:
        entry['strides']=list(struct.unpack('<'+'I'*streams,r.read(words[9],streams*4)))
        chips=struct.unpack('<'+'I'*streams,r.read(words[10],streams*4))
        entry['chips']=[[hex(v) for v in struct.unpack('<8I',r.read(chip,32))] for chip in chips if chip]
      examples.append(entry)
      parent=r.u32(a+0x18)
      for level in range(8):
       if not parent:break
       try:pname=r.read(r.u32(parent+8),100).split(bytes([0]))[0].decode('ascii',errors='replace')
       except (OSError,ValueError):pname=''
       entry['parents'].append({'name':pname,'flags':r.u32(parent+0x30),'vtable':hex(r.u32(parent))});parent=r.u32(parent+0x18)
   if r.u32(vt+12)==0xACBB70:continue
   count=struct.unpack_from('<H',raw,0xA6)[0];children=struct.unpack_from('<I',raw,0xA0)[0]
   if count and count<=4096 and children:stack.extend((p,depth+1) for p in struct.unpack('<'+'I'*count,r.read(children,count*4)) if p)
  except (OSError,ValueError,struct.error):report['errors']+=1
 report['nodes']=len(seen);report['groups']=groups;report['lodExamples']=examples
finally:
 r.close()
 (root/'work/scene-layout.json').write_text(json.dumps(report,indent=2))
print('Scene observation:',report['nodes'],'nodes; LOD examples:',len(report.get('lodExamples',[])))
