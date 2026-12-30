"""Generate the optional private vault cell. All geometry resolves from FalloutNV.esm."""
from pathlib import Path
import math,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pool-vr'))
from equipment_assets import group,record,sub,z

def build(dest):
    u=lambda n:struct.pack('<I',n)
    base=0x01000800
    ed=lambda s:sub('EDID',z(s))
    ambient=bytes([130,142,148,0,110,115,112,0,60,65,68,0])+struct.pack('<ffiifff',500.,4200.,30,25,.6,4500.,1.)
    cell=record('CELL',base,ed('FCVaultWorkshop')+sub('FULL',z('Private vault'))+sub('DATA',b'\x01')+sub('XCLL',ambient))
    hatch=record('DOOR',base+6,ed('FCVaultDoor')+sub('OBND',struct.pack('<6h',-53,-59,-9,53,59,7))+sub('FULL',z('Private vault hatch'))+sub('MODL',z(r'architecture\HooverDam\NVHooverDamSecurityCheckpointHatch.NIF'))+sub('FNAM',bytes(1)))
    def ref(i,obj,x,y,h,yaw=0,name=''):
        return record('REFR',base+i,(ed(name) if name else b'')+sub('NAME',u(obj))+sub('DATA',struct.pack('<6f',x,y,h,0,0,math.radians(yaw))),0x400 if name else 0)
    tiles=[]
    for y in (-1,0,1):
        for x in range(-2,3):
            if abs(x)==2 and y:
                obj=0x1ea25
                angle={(-2,-1):0,(-2,1):90,(2,1):180,(2,-1):270}[x,y]
            elif y or abs(x)==2:
                obj=0x1ea1a
                angle=(0 if y<0 else 180) if y else (90 if x<0 else 270)
            else:obj,angle=0x1ea1f,0
            tiles.append(ref(10+len(tiles),obj,256*x,256*y,0,angle))
    entry=ref(2,0x34,0,-180,12,0,'FCVaultArrival')
    entry+=ref(7,base+6,0,-290,6,180,'FCVaultExit')
    for index,name in enumerate(('Left','Center','Right')):
        entry+=ref(3+index,0x34,(index-1)*380,170,1,0,'FCVault'+name)
    children=group(base,6,group(base,8,entry)+group(base,9,b''.join(tiles)))
    cells=group(b'CELL',0,group(8,2,group(4,3,cell+children)))
    header=record('TES4',0,sub('HEDR',struct.pack('<fII',1.34,29,0x820))+sub('CNAM',z('FC'))+sub('MAST',z('FalloutNV.esm'))+sub('DATA',bytes(8)))
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'FC Private Vault.esp').write_bytes(header+group(b'DOOR',0,hatch)+cells)

if __name__=='__main__':build(Path(__file__).resolve().parents[1]/'build/city-qa')
