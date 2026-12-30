from pathlib import Path
import time,math,json
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N
r=Path(__file__).resolve().parents[1];count=0
for name in ['controls-book.nif','controls-book-world.nif']:
 d=N.Data()
 with (r/'build/controls-book/meshes/FilthyCasual'/name).open('rb') as f:d.read(f)
 for s in d.get_global_iterator():
  if not isinstance(s,N.NiTriShape):continue
  count+=1
  for t in s.data.get_triangles():
   a,b,c=[s.data.vertices[i] for i in t];u=(b.x-a.x,b.y-a.y,b.z-a.z);v=(c.x-a.x,c.y-a.y,c.z-a.z);n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);length=math.sqrt(sum(q*q for q in n));assert length>0
   for i in t:
    vn=s.data.normals[i];dot=sum(x*y for x,y in zip(n,(vn.x,vn.y,vn.z)))/length;assert dot>.999,(name,s.name,dot)
 d2=N.Data()
with (r/'build/wrist-light-assets/meshes/FilthyCasual/wrist-beam.nif').open('rb') as f:d2.read(f)
names={getattr(s,'name',b'') for s in d2.get_global_iterator()}
assert b'FCGloveBand' not in names and b'Glove lamp retaining band' not in names
assert all(n in names for n in [b'FCLampGear',b'FCLampMount',b'FCLampPlug'])
assert len([n for n in names if n.startswith(b'FCLampCable')])==64
print(f'PASS: {count} book surfaces, outward normals, no ring, housing/socket/plug and 64 cable segments retained')
