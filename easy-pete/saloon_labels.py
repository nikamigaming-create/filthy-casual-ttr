"""Five text quads for the existing scoreboard. No copies of the board or its textures."""
import io,sys
from types import SimpleNamespace
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from nif import N,node
from dialogue import ROOT

sys.path.insert(0,str(ROOT/'pool-vr'))
from scoreboard_assets import panel,TEX
mesh='meshes/FilthyCasualPool/SaloonNames.nif'
tags=['PETE','EZ-PZ','CHET']

def vector(point,coords):
    point.x,point.y,point.z=coords

def assets():
    files={}
    api=SimpleNamespace(N=N,vector=vector)
    model=N.Data(version=0x14020007,user_version=11,user_version_2=34)
    model.header.endian_type=1
    model.header.export_info.creator=b'Filthy Casuals'
    root=node('SaloonNames')
    model.roots=[root]
    for i,tag in enumerate(tags):
        name='FCNine_'+tag
        raw=np.random.default_rng(222+i).normal([40,49,41],2,(64,256,3)).clip(0,255)
        im=Image.fromarray(raw.astype('uint8'))
        draw=ImageDraw.Draw(im)
        draw.text((128,32),tag,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',45),
                  anchor='mm',fill=(224,218,189))
        dst=io.BytesIO()
        im.save(dst,format='DDS')
        files[f'textures/{TEX}/{name}.dds']=dst.getvalue()
        for c in ([1] if tag=='CHET' else [-1,1]):
            part=panel(api,'FCNine_'+tag+('L' if c<0 else 'R'),28*c-21,28*c+21,14,22,1.69,name)
            part.flags|=1
            root.add_child(part)
    dst=io.BytesIO()
    model.write(dst)
    files[mesh]=dst.getvalue()
    return files

def paths():
    return [mesh]+[f'textures/{TEX}/FCNine_{tag}.dds' for tag in tags]

if __name__=='__main__':
    for path,buf in assets().items():
        out=ROOT/'build/saloon/pool'/path
        out.parent.mkdir(exist_ok=True,parents=True)
        out.write_bytes(buf)
