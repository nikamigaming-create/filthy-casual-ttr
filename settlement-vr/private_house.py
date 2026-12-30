"""Optional bungalow interior. References only FalloutNV.esm building pieces."""
from pathlib import Path
import math,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pool-vr'))
from equipment_assets import group,record,sub,z

def build(dest):
    base=0x01000800
    u=lambda n:struct.pack('<I',n)
    ed=lambda name:sub('EDID',z(name))
    light=bytes([188,175,153,0,108,103,94,0,60,60,58,0])+struct.pack('<ffiifff',500.,4200.,30,25,.6,4500.,1.)
    cell=record('CELL',base,ed('FCHomeInterior')+sub('FULL',z('Private bungalow'))+sub('DATA',b'\x01')+sub('XCLL',light))
    def ref(i,obj,x,y,h,yaw=0,name='',hidden=False):
        data=(ed(name) if name else b'')+sub('NAME',u(obj))+sub('DATA',struct.pack('<6f',x,y,h,0,0,math.radians(yaw)))
        return record('REFR',base+i,data,(0x400 if name else 0)|(0x800 if hidden else 0))
    tiles=[]
    for y in (-1,0,1):
        for x in (-1,0,1):
            if x and y:
                obj=0x107b10
                yaw={(-1,-1):180,(-1,1):270,(1,1):0,(1,-1):90}[x,y]
            elif x or y:
                obj=0x107b0c if x==-1 else 0x107b09
                yaw=270 if x<0 else 90 if x else 0 if y>0 else 180
            else:obj,yaw=0x134aaf,0
            tiles.append(ref(10+len(tiles),obj,x*256,y*256,0,yaw))
    fixed=ref(1,0xb3e4d,-375,0,0,0,'FCHomeExit')
    fixed+=ref(2,0x8d345,110,225,1,90,'FCHomeBed',True)
    fixed+=ref(3,0x26158,120,-230,1,90,'FCHomeLocker',True)
    fixed+=ref(4,0x16c3d1,130,0,1,0,'FCHomeTable',True)
    children=group(base,6,group(base,8,fixed)+group(base,9,b''.join(tiles)))
    cells=group(b'CELL',0,group(8,2,group(4,3,cell+children)))
    header=record('TES4',0,sub('HEDR',struct.pack('<fII',1.34,20,0x820))+sub('CNAM',z('FC'))+sub('MAST',z('FalloutNV.esm'))+sub('DATA',bytes(8)))
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'FC Private House.esp').write_bytes(header+cells)

if __name__=='__main__':build(Path(__file__).resolve().parents[1]/'build/city-qa')
