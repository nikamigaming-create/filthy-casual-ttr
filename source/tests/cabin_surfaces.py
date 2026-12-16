"""Vertical ray intersections with a local NIF. Emits measurements only."""
import argparse,time
from pathlib import Path
import numpy as np
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N

def geometry(mesh,bird=False):
    data=N.Data()
    with mesh.open('rb') as src:data.read(src)
    for shape in data.get_global_iterator():
        if not isinstance(shape,N.NiGeometry) or not shape.data:continue
        if bird and shape.name!=b'VertibirdHull01:0':continue
        matrix=shape.get_transform(data.roots[0])
        verts=np.array([(v.x,v.y,v.z) for v in (a*matrix for a in shape.data.vertices)])
        if bird:verts=verts*[-.75,-.75,.75]+[0,90,582]
        indices=shape.data.get_triangles()
        if len(indices):yield shape.name.decode('ascii',errors='replace'),verts[np.asarray(indices)]

def surfaces(tri,x,y):
    a,b,c=tri.transpose(1,0,2)
    u,v=b-a,c-a
    den=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    den[abs(den)<1e-7]=np.nan
    t=((x-a[:,0])*v[:,1]-(y-a[:,1])*v[:,0])/den
    r=((y-a[:,1])*u[:,0]-(x-a[:,0])*u[:,1])/den
    return (a[:,2]+t*u[:,2]+r*v[:,2])[(t>=0)&(r>=0)&(r+t<=1)]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mesh',type=Path)
    p.add_argument('xy',type=float,nargs='+')
    p.add_argument('--bird',action='store_true')
    a=p.parse_args()
    if len(a.xy)%2:p.error('Expected X Y coordinate pairs')
    for name,tri in geometry(a.mesh,a.bird):
        for x,y in zip(a.xy[::2],a.xy[1::2]):
            z=surfaces(tri,x,y)
            if len(z):print(name,x,y,np.unique(z.round(2)).tolist())
