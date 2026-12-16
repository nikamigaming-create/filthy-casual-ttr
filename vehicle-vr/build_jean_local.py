"""Build the optional local Jean pilot patch from the installed Player Vertibird.
A new pilot actor inherits the installed controller without the rotor loop. Never ship the resulting ESP.
"""
from pathlib import Path
import struct,sys
pack=struct.pack

def sub(tag,value):
    return tag+pack('<H',len(value))+value

def record(tag,id,data):
    return pack('<4sIIIIHH',tag,len(data),0,id,0,15,0)+data

def group(tag,body):
    return pack('<4sI4sIII',b'GRUP',24+len(body),tag,0,0,0)+body

def build(master,dest):
    data=master.read_bytes()
    masters=data[24:24+struct.unpack_from('<I',data,4)[0]]
    names=['FalloutNV.esm','HonestHearts.esm','OldWorldBlues.esm','LonesomeRoad.esm','Player Vertibird.esm']
    deps=[sub(b'MAST',n.encode()+b'\0')+sub(b'DATA',bytes(8)) for n in names]
    if not masters.endswith(b''.join(deps[:-1])) or masters.count(b'MAST')!=4:raise ValueError('Unexpected master order')
    key=sub(b'EDID',b'PVHVertibirdCreature\0')
    i=data.index(key)-24
    tag,size,flags,form=struct.unpack_from('<4sIII',data,i)
    if (tag,flags,form)!=(b'CREA',0,0x040045B4):raise ValueError('Unsupported flight actor')
    src=data[i+24:i+24+size]
    rotor=sub(b'CSDT',pack('<I',11))+sub(b'CSDI',pack('<I',0x7865F))+sub(b'CSDC',b'\x64')
    if src.count(rotor)!=1 or src.count(b'CSDT')!=1:raise ValueError('Unexpected flight loop')
    header=record(b'TES4',0,sub(b'HEDR',pack('<fII',1.34,2,0x801))+sub(b'CNAM',b'FC private\0')+b''.join(deps))
    plane=src.replace(rotor,b'').replace(key,sub(b'EDID',b'FCJeanPropPlane\0'))
    result=header+group(b'CREA',record(b'CREA',0x05000800,plane))
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_bytes(result)
    print('Local pilot override',dest,len(result))

if __name__=='__main__':
    build(Path(sys.argv[1]),Path(__file__).resolve().parents[1]/'build/flight-assets/FC Jean Plane.esp')
