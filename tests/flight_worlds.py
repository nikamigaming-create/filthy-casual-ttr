"""Read the installed master to distinguish skyline geography from playable cells."""
from pathlib import Path
import sys,mmap,struct,zlib
file=Path(sys.argv[1])
worlds,cells={},{}
destinations={'StripLucky38','StripGomorrah','StripTops','StripStation','StripUltraLuxe','StripVault21'}
with file.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
 def scan(i,end,world=''):
  while i+24<=end:
   tag,n,flags,form=struct.unpack_from('<4sIII',m,i)
   if tag==b'GRUP':
    if form!=0 or m[i+8:i+12]==b'WRLD':scan(i+24,i+n,world)
    i+=n
    continue
   if tag in (b'WRLD',b'CELL'):
    d=m[i+24:i+24+n]
    if flags&0x40000:d=zlib.decompress(d[4:])
    ed=d[6:].split(b'\0')[0].decode('latin1') if d[:4]==b'EDID' else ''
    if tag==b'WRLD':
     world=ed
     worlds[ed]=form
    if tag==b'CELL' and ed in destinations:cells[ed]=world
   i+=24+n
 scan(0,len(m))

assert worlds['WastelandNV']!=worlds['TheStripWorldNew']
assert set(cells)==destinations and set(cells.values())=={'TheStripWorldNew'}
print('Mojave',hex(worlds['WastelandNV']),'Strip',hex(worlds['TheStripWorldNew']),cells)
