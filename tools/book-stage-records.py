"""Read owned game records to locate an existing counter for the book test."""
import struct, zlib
from pathlib import Path
b=Path(r'D:\SteamLibrary\steamapps\common\Fallout New Vegas\Data\FalloutNV.esm').read_bytes()
records={};cells=[];refs=[]
def subs(d):
 i=0
 while i+6<=len(d):
  t=d[i:i+4];n=struct.unpack_from('<H',d,i+4)[0];i+=6;yield t,d[i:i+n];i+=n
def walk(a,end,parent=None):
 while a+24<=end:
  tag=b[a:a+4];n=struct.unpack_from('<I',b,a+4)[0]
  if tag==b'GRUP':
   kind=struct.unpack_from('<I',b,a+12)[0];label=struct.unpack_from('<I',b,a+8)[0]
   walk(a+24,a+n,label if kind==6 else parent);a+=n;continue
  flags,fid=struct.unpack_from('<II',b,a+8);d=b[a+24:a+24+n];a+=24+n
  if tag not in (b'STAT',b'CELL',b'REFR'):continue
  if flags&0x40000:d=zlib.decompress(d[4:])
  s=dict(subs(d));name=s.get(b'EDID',b'').strip(b'\0').decode('ascii','replace')
  if tag==b'STAT':records[fid]=name
  elif tag==b'CELL' and ('store' in name.lower() or 'general' in name.lower()):cells.append((fid,name))
  elif tag==b'REFR' and b'NAME'in s and b'DATA'in s:refs.append((parent,fid,struct.unpack('<I',s[b'NAME'])[0],struct.unpack('<6f',s[b'DATA'])))
walk(0,len(b))
print(cells)
ids={i for i,n in cells if 'gs' in n.lower() or 'general' in n.lower()}
for cell,ref,base,p in refs:
 name=records.get(base,'')
 if cell in ids and any(w in name.lower() for w in ('counter','table','desk')):print(f'{cell:08X}',f'{ref:08X}',f'{base:08X}',name,p)
