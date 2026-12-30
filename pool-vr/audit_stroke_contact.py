"""Owned hand-mesh contact audit; extracted geometry remains private."""
import io,json
import numpy as np
import author_sunny_pose as a
import stroke_study as s
PARTS={}
for side in ['left','right']:
 n=a.N.Data();n.read(io.BytesIO(a.archive.read('meshes\\characters\\_male\\female'+side+'hand.nif')))
 for g in n.get_global_iterator():
  if not isinstance(g,a.N.NiTriBasedGeom) or not g.skin_instance:continue
  verts=np.array([[v.x,v.y,v.z,1] for v in g.data.vertices]);bones=[]
  for bone,dat in zip(g.skin_instance.bones,g.skin_instance.data.bone_list):
   ids=np.array([v.index for v in dat.vertex_weights]);w=np.array([v.weight for v in dat.vertex_weights])
   bones.append((bone.name.decode(),np.array(dat.get_transform().as_list()).T,ids,w))
  PARTS[side]=(verts,bones,np.array(g.data.get_triangles()))
def vertices(side,p):
 verts,bones,tris=PARTS[side];out=np.zeros((len(verts),3))
 for name,mat,ids,w in bones:
  if len(ids):out[ids]+=((a.world(p,name)@mat@verts[ids].T).T[:,:3])*w[:,None]
 return out*s.ACTOR_SCALE


CONTRACT=json.loads((a.WORK/'cue-contract.json').read_text())
PROFILE=np.array(CONTRACT['profile'])*s.ACTOR_SCALE
def clearances(side,v,t):
 tri=v[PARTS[side][2]];tip=s.cue_tip(t)
 # Exact nearest projected point on every triangle edge, not just vertices.
 uv=np.stack([tri[:,:,0]-tip[0],(tri[:,:,2]-tip[2]+(tri[:,:,1]-tip[1])*s.CUE_SLOPE)/np.sqrt(1+s.CUE_SLOPE**2)],axis=2)
 points=[v];cross=[]
 for i,j in [(0,1),(1,2),(2,0)]:
  a0=uv[:,i];b0=uv[:,j];delta=b0-a0
  u=np.clip(-np.sum(a0*delta,axis=1)/np.maximum(1e-12,np.sum(delta*delta,axis=1)),0,1)
  points.append(tri[:,i]+u[:,None]*(tri[:,j]-tri[:,i]))
  cross.append(a0[:,0]*b0[:,1]-a0[:,1]*b0[:,0])
 pts=np.concatenate(points);rel=pts-tip
 radial=np.sqrt(rel[:,0]**2+((rel[:,2]+rel[:,1]*s.CUE_SLOPE)/np.sqrt(1+s.CUE_SLOPE**2))**2)
 behind=(-rel[:,1]+rel[:,2]*s.CUE_SLOPE)/np.sqrt(1+s.CUE_SLOPE**2)
 radius=np.interp(behind,PROFILE[:,0],PROFILE[:,1]);cl=radial-radius
 c=np.array(cross);inside=(np.min(c,axis=0)>1e-9)|(np.max(c,axis=0)<-1e-9)
 if inside.any():cl=np.append(cl,-np.ones(inside.sum()))
 return cl,pts

def audit(t=4.62,triangles=True):
 p=s.pose(t);out={}
 for side in PARTS:
  v=vertices(side,p);cl,pts=clearances(side,v,t)
  out[side]=dict(clearance=float(cl.min()),inside=int(sum(cl<-.03)),floor=float(v[:,2].min()))
 return out
if __name__=='__main__':
 report={str(t):audit(t) for t in [1.4,4.3,4.62,4.88,5.5]};print(json.dumps(report,indent=2));(a.WORK/'study-contact.json').write_text(json.dumps(report,indent=2))
