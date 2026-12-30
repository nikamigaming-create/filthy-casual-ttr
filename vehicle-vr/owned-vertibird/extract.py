import sys,struct,json,zlib,hashlib
from pathlib import Path
sys.path.insert(0,r'D:\code\fnvvr\local\pydeps')
from bethesda_structs.archive.btdx import BTDXArchive as B
DATA=Path(r'D:\SteamLibrary\steamapps\common\Fallout 4 VR\Data')
OUT=Path(__file__).resolve().parents[2]/'work/vertibird/fo4'
def entries(path):
 with path.open('rb') as f:
  h=B.header_struct.parse_stream(f)
  assert h.magic==b'BTDX' and h.version==1,(path,h)
  rec=[]
  for i in range(h.file_count):rec.append((B.file_struct if h.type=='GNRL' else B.tex_struct).parse_stream(f))
  f.seek(h.names_offset)
  names=[f.read(struct.unpack('<H',f.read(2))[0]).decode('utf8').replace('\\','/') for i in rec]
 return h,list(zip(names,rec))
def extract(path,h,name,r):
 dst=OUT/'Data'/name.lower();dst.parent.mkdir(parents=True,exist_ok=True)
 with path.open('rb') as f:
  if h.type=='GNRL':
   f.seek(r.offset);b=f.read(r.packed_size or r.unpacked_size)
   if r.packed_size:b=zlib.decompress(b)
   assert len(b)==r.unpacked_size
  else:
   hdr,dx=B._build_dds_headers(None,r);b=b'DDS '+hdr+(dx or b'')
   for c in r.chunks:
    f.seek(c.offset);raw=f.read(c.packed_size or c.unpacked_size)
    if c.packed_size:raw=zlib.decompress(raw)
    assert len(raw)==c.unpacked_size
    b+=raw
 dst.write_bytes(b)
 return {'archive':path.name,'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
if __name__=='__main__':
 report=[]
 for path in sorted(DATA.glob('Fallout4 - *.ba2')):
  if not any(k in path.name for k in ['Meshes','Materials','Textures']):continue
  h,items=entries(path)
  matches=[(n,r) for n,r in items if 'vertibird' in n.lower()]
  print(path.name,len(matches),flush=True)
  for n,r in matches:
   report.append(extract(path,h,n,r))
   if not 'Textures' in path.name:print(n,flush=True)
 (OUT/'extraction.json').write_text(json.dumps(report,indent=2))
 print('Extracted',len(report),'files',sum(x['bytes'] for x in report),'bytes')
