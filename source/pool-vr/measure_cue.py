"""Measure the locally owned upstream cue; output stays in ignored work/."""
import numpy as np,json
import author_sunny_pose as a
n=a.N.Data()
with (a.ROOT/'work/pool-upstream/meshes/Minigames/Pool/PracticeCue.nif').open('rb') as f:n.read(f)
g=next(g for g in n.get_global_iterator() if isinstance(g,a.N.NiTriBasedGeom))
m=np.array(g.get_transform(relative_to=n.roots[0]).as_list()).T;v=(m@np.array([[p.x,p.y,p.z,1] for p in g.data.vertices]).T).T[:,:3]
rings=[]
for xx in np.unique(np.round(v[:,0],2)):
 q=v[np.abs(v[:,0]-xx)<.006]
 if len(q)>=10:rings.append([q[:,0].mean(),(q[:,2].min()+q[:,2].max())/2])
slope,intercept=np.polyfit(np.array(rings)[:,0],np.array(rings)[:,1],1)
fwd=a.unit([1,0,slope]);side=np.array([0,1,0]);up=np.cross(fwd,side);basis=np.vstack([fwd,side,up]);tip=np.array([0,0,intercept]);aligned=(basis@(v-tip).T).T
profile=[]
for xx in np.unique(np.round(v[:,0],2)):
 q=aligned[np.abs(v[:,0]-xx)<.006]
 if len(q)>=10:profile.append([float(-q[:,0].mean()),float(np.linalg.norm(q[:,1:],axis=1).max())])
profile.sort();report=dict(source_tip=tip.tolist(),source_to_axis=basis.tolist(),length=float(-aligned[:,0].min()),profile=profile,ball_radius=2.66666675)
np.savez_compressed(a.WORK/'cue-mesh.npz',vertices=aligned,triangles=np.array(g.data.get_triangles()))
(a.WORK/'cue-contract.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
