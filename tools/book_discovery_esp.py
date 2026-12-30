"""Add four original, persistent, initially-disabled manual references to the book ESP.
Adds REFR records and forwards their parent CELL data unchanged from owned TTW masters. No furniture or quests are altered.
"""
import struct,zlib
from pathlib import Path

def sub(tag,data):return tag.encode()+struct.pack('<H',len(data))+data
def rec(tag,data,fid=0,flags=0):return tag.encode()+struct.pack('<IIIIHH',len(data),flags,fid,0,15,0)+data
def grp(label,kind,data):
 if isinstance(label,int):label=struct.pack('<I',label)
 return b'GRUP'+struct.pack('<I',24+len(data))+label+struct.pack('<IHHHH',kind,0,0,0,0)+data

def owned_cells():
 root=Path(r'D:\TTWVR\Filthy Flashlight\mods\Tale of Two Wastelands 3.4')
 if not (root/'FalloutNV.esm').exists(): root=Path(r'D:\TTWVR\MO2\mods\Tale of Two Wastelands 3.4')
 found={}
 for filename,wanted,source_index,target_index in [('FalloutNV.esm',{0x1057F1,0x103DF9},0,0),('Fallout3.esm',{0x6028138,0x6003A2A},6,1)]:
  blob=(root/filename).read_bytes()
  def walk(a,end):
   while a+24<=end:
    tag=blob[a:a+4];size=struct.unpack_from('<I',blob,a+4)[0]
    if tag==b'GRUP':walk(a+24,a+size);a+=size;continue
    flags,fid=struct.unpack_from('<II',blob,a+8);data=blob[a+24:a+24+size];a+=24+size
    if tag!=b'CELL' or fid not in wanted:continue
    if flags&0x40000:data=zlib.decompress(data[4:]);flags &= ~0x40000
    chunks=[];i=0
    while i<len(data):
     t=data[i:i+4];n=struct.unpack_from('<H',data,i+4)[0];v=data[i+6:i+6+n];i+=6+n
     if t in [b'LTMP',b'XCIM',b'XEZN',b'XOWN',b'XCAS',b'XCMO']:
      assert n==4
      value=struct.unpack('<I',v)[0]
      if source_index and value>>24==source_index:value=(target_index<<24)|(value&0xFFFFFF)
      assert value>>24 in (0,1), (t,value)
      v=struct.pack('<I',value)
     chunks.append(t+struct.pack('<H',len(v))+v)
    resolved=(target_index<<24)|(fid&0xFFFFFF);found[resolved]=rec('CELL',b''.join(chunks),resolved,flags)
  walk(0,len(blob))
 assert len(found)==4
 return found

def with_closed_book(raw):
 # The drawn reader and the loose book need different native interactions.
 # Keep every existing ID. Derive name, world mesh, bounds and icon from 800.
 if raw[:4]!=b'TES4' or raw[24:30]!=b'HEDR\x0c\x00' or raw.count(b'MAST')!=2:
  raise ValueError('Expected the two-master controls book')
 count,next_id=struct.unpack_from('<II',raw,34)
 if next_id!=0x806 or b'FCClosedControlsBook\0' in raw:
  raise ValueError('Unexpected book revision')
 pos=24+struct.unpack_from('<I',raw,4)[0]
 first=pos
 while pos<len(raw) and raw[pos+8:pos+12]!=b'WEAP':
  size=struct.unpack_from('<I',raw,pos+4)[0]
  if raw[pos:pos+4]!=b'GRUP' or size<24:raise ValueError('Unexpected group')
  pos+=size
 start=pos+24
 if raw[start:start+4]!=b'WEAP' or struct.unpack_from('<I',raw,start+12)[0]!=0x02000800:
  raise ValueError('Reader record missing')
 end=start+24+struct.unpack_from('<I',raw,start+4)[0]
 fields={}
 i=start+24
 while i<end:
  n=struct.unpack_from('<H',raw,i+4)[0]
  fields[raw[i:i+4]]=raw[i:i+6+n]
  i+=6+n
 data=sub('EDID',b'FCClosedControlsBook\0')+b''.join(fields[k] for k in (b'OBND',b'FULL',b'MODL',b'ICON'))
 data+=sub('DATA',struct.pack('<If',0,.35))
 return raw[:34]+struct.pack('<II',count+1,0x807)+raw[42:first]+grp(b'MISC',0,rec('MISC',data,0x02000806))+raw[first:]

def add_discovery(raw):
 records={}
 def walk(a,end):
  while a+24<=end:
   tag=raw[a:a+4];size=struct.unpack_from('<I',raw,a+4)[0]
   if tag==b'GRUP':walk(a+24,a+size);a+=size;continue
   records[tag]=raw[a+24:a+24+size];a+=24+size
 walk(0,len(raw))
 # Keep the book's local IDs800/801 stable; adding the FO3 master moves its file-local self index to2.
 weapon=records[b'WEAP'];i=0;chunks=[]
 while i<len(weapon):
  tag=weapon[i:i+4];n=struct.unpack_from('<H',weapon,i+4)[0];data=weapon[i+6:i+6+n];i+=6+n
  if tag==b'WNAM':data=struct.pack('<I',0x02000801)
  chunks.append(tag+struct.pack('<H',len(data))+data)
 header=sub('HEDR',struct.pack('<fII',1.34,10,0x806))+sub('CNAM',b'Filthy Casuals\0')
 for name in ['FalloutNV.esm','Fallout3.esm']:header+=sub('MAST',name.encode()+b'\0')+sub('DATA',bytes(8))
 result=rec('TES4',header)+grp(b'STAT',0,rec('STAT',records[b'STAT'],0x02000801))+grp(b'WEAP',0,rec('WEAP',b''.join(chunks),0x02000800))
 locations=[
  (0x001057F1,0x802,'Goodsprings',(-199.,468.,605.103,0.,0.,0.)),
  (0x00103DF9,0x803,'DocMitchell',(954.,2011.,7408.,0.,0.,1.57079633)),
  (0x01028138,0x804,'Vault101',(-1041.4,137.5215,7744.924,0.,0.,3.14159265)),
  (0x01003A2A,0x805,'Moira',(384.6611,19.2178,-9.689,0.,0.,0.))]
 cells=b'';parents=owned_cells()
 for cell,fid,name,pose in locations:
  data=sub('EDID',('FCManual'+name).encode()+b'\0')+sub('NAME',struct.pack('<I',0x02000800))+sub('XOWN',struct.pack('<I',7))+sub('DATA',struct.pack('<6f',*pose))
  children=grp(cell,6,grp(cell,8,rec('REFR',data,0x02000000|fid,0xC00)))
  cells+=grp((cell&0xFFFFFF)%10,2,grp(((cell&0xFFFFFF)//10)%10,3,parents[cell]+children))
 return with_closed_book(result+grp(b'CELL',0,cells))

if __name__=='__main__':
 from pathlib import Path
 p=Path(__file__).resolve().parents[1]/'build/controls-book/Filthy Casual Controls Book.esp'
 p.write_bytes(add_discovery(p.read_bytes()));print(p)
