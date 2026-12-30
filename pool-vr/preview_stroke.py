"""Private owned-mesh review. Never package these exported meshes."""
import io,json,sys
import numpy as np
import author_sunny_pose as a
import stroke_study as s
parts=[]
paths=[('body',r'meshes\armor\leatherarmor\f\outfitf.nif'),('left',r'meshes\characters\_male\femalelefthand.nif'),('right',r'meshes\characters\_male\femalerighthand.nif'),('head',r'meshes\characters\head\headfemale.nif')]
for label,path in paths:
 n=a.N.Data();n.read(io.BytesIO(a.archive.read(path)))
 for g in n.get_global_iterator():
  if not isinstance(g,a.N.NiTriBasedGeom) or not g.skin_instance:continue
  name=g.name.decode()
  if any(v in name.lower() for v in ['meat','cap','pipboy']):continue
  verts=np.array([[v.x,v.y,v.z,1] for v in g.data.vertices]);tris=np.array(g.data.get_triangles(),dtype=np.int32)
  bones=[]
  for bone,data in zip(g.skin_instance.bones,g.skin_instance.data.bone_list):
   bn=bone.name.decode()
   if bn not in a.bind:raise ValueError(bn)
   ids=np.array([v.index for v in data.vertex_weights]);weights=np.array([v.weight for v in data.vertex_weights])
   bones.append((bn,np.array(data.get_transform().as_list()).T,ids,weights))
  parts.append((label+'_'+name,verts,tris,bones))
motion='--motion' in sys.argv
times=list(np.linspace(0,s.DURATION,145)) if motion else [0,1.4,4.3,4.62,4.8,5.5,7.2]
prefix='motion' if motion else 'study'
poses=[s.pose(t) for t in times]
out={'times':times,'d':110,'x':15,'parts':[],'cue':[s.cue_tip(t,local=p).tolist() for t,p in zip(times,poses)],'slope':s.CUE_SLOPE,'scale':s.ACTOR_SCALE}
arrays={}
for pi,(name,verts,tris,bones) in enumerate(parts):
 posed=[]
 for local in poses:
  vout=np.zeros((len(verts),3))
  for bn,mat,ids,weights in bones:
   if len(ids):vout[ids]+=((a.world(local,bn)@mat@verts[ids].T).T[:,:3])*weights[:,None]
  posed.append(vout*s.ACTOR_SCALE)
 key='p'+str(pi);arrays[key]=np.array(posed);arrays[key+'t']=tris;out['parts'].append({'key':key,'name':name})
np.savez_compressed(a.WORK/(prefix+'-mesh.npz'),**arrays)
(a.WORK/(prefix+'-mesh.json')).write_text(json.dumps(out,indent=2))
print('Exported',len(parts),'owned mesh parts for private inspection',sum(v.nbytes for v in arrays.values()))
