"""Original deterministic, worn instrument maps for New Vegas native lighting."""
import hashlib
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

def write_materials(out, materials):
 size=512
 y,x=np.mgrid[0:size,0:size].astype(float)/(size-1)
 edge=np.minimum.reduce((x,1-x,y,1-y))
 bases={'olive':(66,73,48),'cream':(150,139,107),'steel':(71,73,67),'rubber':(30,27,23),'brass':(113,87,46),'glass':(5,13,8),'green':(31,147,44),'red':(102,32,20)}
 for name in materials:
  rng=np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8],'little'))
  def noise(n):
   return np.asarray(Image.fromarray(rng.integers(0,256,(n,n),dtype=np.uint8)).resize((size,size),Image.Resampling.BICUBIC),float)/255
  broad=noise(9);fine=noise(160);micro=noise(512)
  rgb=np.array(bases[name])[None,None,:]*(.70+.30*broad+.14*fine)[:,:,None]
  height=.14*fine+.025*micro
  spec=np.full((size,size),45. if name in ('steel','brass') else 12.)
  if name in ('olive','cream','red','steel','brass'):
   # Worn perimeter, isolated chips, dust collected at recess boundaries.
   wear=(edge < .045+.04*(broad-.5)) & (fine>.39)
   scratches=Image.new('L',(size,size),0);draw=ImageDraw.Draw(scratches)
   for _ in range(90):
    sx,sy=rng.integers(0,size,2);length=int(rng.integers(2,26))
    draw.line((int(sx),int(sy),int(sx+length),int(sy+rng.integers(-4,5))),fill=int(rng.integers(35,110)),width=1)
   scratch=np.asarray(scratches,float)/255
   wear=np.maximum(wear.astype(float)*.75,scratch)
   bare=np.array((94,88,73)) if name not in ('steel','brass') else np.array((118,111,91))
   rgb=rgb*(1-wear[:,:,None])+bare*wear[:,:,None]
   grime=np.exp(-((edge-.065)/.020)**2)*(.12+.22*broad)
   rgb*=1-grime[:,:,None]
   height-=wear*.15+grime*.07;spec+=wear*35
  if name=='rubber':
   ribs=(np.sin(y*160*np.pi)>.65)*.06
   height+=ribs;rgb*=1+ribs[:,:,None]
  if name in ('green','glass'):
   rgb=np.broadcast_to(np.array(bases[name]),(size,size,3)).copy();height*=.02;spec[:]=60
  rgba=np.concatenate((np.clip(rgb,0,255).astype('uint8'),np.full((size,size,1),255,dtype='uint8')),axis=2)
  Image.fromarray(rgba).save(out/(name+'.dds'))
  dy,dx=np.gradient(height);normal=np.dstack((-dx*7,dy*7,np.ones_like(dx)));normal/=np.linalg.norm(normal,axis=2)[:,:,None]
  normal=np.clip((normal+1)*127.5,0,255).astype('uint8')
  normal=np.dstack((normal,np.clip(spec,0,255).astype('uint8')))
  Image.fromarray(normal).save(out/(name+'_n.dds'))
