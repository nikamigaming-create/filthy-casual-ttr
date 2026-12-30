"""Build temporary projection geometry from the private installation."""
from pathlib import Path
import io
import numpy as np
from threshold_rig import read,N

def prepare(d):
    root=Path(__file__).resolve().parents[1]
    def part(key,span,x=0,y=0,z=0):
        if key=='Jeep':
            raw=(root/'build/vehicle-vr/jeep-local/Jeep.nif').read_bytes()
            data=N.Data()
            data.read(io.BytesIO(raw))
        else:data=read(key)
        verts=[];faces=[]
        for m in data.get_global_iterator():
            if not isinstance(m,N.NiTriBasedGeom) or not m.data:continue
            if any(k in m.name.lower() for k in (b'shadow',b'blood',b'fx',b'glass',b'lightbeam')):continue
            if m.name==b'pooltable:1':continue
            tris=list(m.data.get_triangles())
            if not tris:continue
            faces.extend(np.array(tris)+len(verts))
            pts=np.array([v.as_list()+[1] for v in m.data.vertices])
            verts.extend((pts@np.array(m.get_transform().as_list()))[:,:3])
        unique,indices=np.unique(faces,return_inverse=True)
        v=np.array(verts)[unique]
        v-=(v.min(0)+v.max(0))/2
        v[:,2]-=v[:,2].min()
        v*=span/np.ptp(v,axis=0).max()
        return v+[x,y,z],indices.reshape(-1,3)
    parts={}
    def group(idx,*items):
        n=0;verts=[];faces=[]
        for v,f in items:
            verts.extend(v);faces.extend(f+n);n+=len(v)
        parts['v'+str(idx)]=np.asarray(verts)
        parts['f'+str(idx)]=np.asarray(faces)
    group(0,part('Jeep',1.42))
    group(1,part(r'architecture\ncr\ncr_guardtower01.nif',.97,.39,-.12),
        part(r'architecture\wasteland\woodshack01.nif',.76,-.28,0),
        *[part(r'clutter\sandbag\sandbag_straight01.nif',.4,i*.39,.34) for i in (-1,0,1)])
    group(2,part(r'clutter\billiards\pooltable.nif',1.42))
    group(3,part(r'vehicles\vertibirdground01.nif',1.65))
    np.savez(d/'props.npz',**parts)
