"""Generate original shard-pattern variants, not edits of another artist's image.
The original approved pattern remains variant zero. New shapes are seeded,
irregular polygons with transparent gaps; native decals own projection/fading.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import math,random,struct
root=Path(__file__).resolve().parents[1]
out=root/'build/glass-assets';tex=out/'textures/FilthyCasual/Glass';tex.mkdir(parents=True,exist_ok=True)
for variant in (1,2):
 rng=random.Random(0xFC601+variant)
 image=Image.new('RGBA',(512,512));draw=ImageDraw.Draw(image)
 for i in range(18 if variant==1 else 29):
  angle=rng.uniform(0,math.tau);radius=rng.uniform(15,186)
  x=256+math.cos(angle)*radius;y=256+math.sin(angle)*radius
  length=rng.uniform(18,64)*(1.15 if variant==1 else .8);width=rng.uniform(8,26)
  turn=rng.uniform(0,math.tau);c=math.cos(turn);s=math.sin(turn)
  local=[(-length*.5,-width*.4),(length*.5,-width*.2),(length*.15,width*.65)]
  points=[(round(x+a*c-b*s),round(y+a*s+b*c)) for a,b in local]
  alpha=rng.randrange(130,210);draw.polygon(points,fill=(155,188,168,alpha))
  draw.line([points[0],points[1]],fill=(230,244,232,min(255,alpha+45)),width=2)
  draw.line([points[1],points[2]],fill=(73,105,89,alpha),width=2)
 image.save(tex/f'glass-impact-v{variant+1}.dds')
 image.save(out/f'glass-pattern-{variant}.png')
def sub(t,b):return t.encode()+struct.pack('<H',len(b))+b
def record(t,b,form=0):return t.encode()+struct.pack('<IIIIHH',len(b),0,form,0,15,0)+b
header=sub('HEDR',struct.pack('<fII',1.34,3,0x803))+sub('CNAM',b'Filthy Casuals\0')+sub('MAST',b'FalloutNV.esm\0')+sub('DATA',bytes(8))
records=b''
for i in range(3):
 b=sub('EDID',f'FCGlassImpactTextureSet{i}'.encode()+b'\0')+sub('OBND',bytes(12))+sub('TX00',f'FilthyCasual\\Glass\\glass-impact-v{i+1}.dds'.encode()+b'\0')+sub('TX01',b'FilthyCasual\\Glass\\glass-flat_n.dds\0')+sub('DNAM',struct.pack('<H',0))
 records+=record('TXST',b,0x01000800+i)
group=b'GRUP'+struct.pack('<I',24+len(records))+b'TXST'+struct.pack('<IHHHH',0,0,0,0,0)+records
(out/'Filthy Casual Glass.esp').write_bytes(record('TES4',header)+group)
print('Three glass TXST records; two new original patterns; original pattern preserved')
