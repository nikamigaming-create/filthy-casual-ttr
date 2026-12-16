"""Separate the original 8b Jeep rim in a private local override only."""
import time,hashlib,io,sys
from pathlib import Path
import numpy as np
time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N

def load(blob):
    tree=N.Data()
    tree.read(io.BytesIO(blob))
    return tree,next(o for o in tree.roots[0].children if o.name==b'Parts')

def split(source,dest):
    blob=source.read_bytes()
    data,dash=load(blob)
    _,wheel=load(blob)
    vs=np.array([v.as_list() for v in dash.data.vertices],'<f4')
    tris=np.array(list(dash.data.get_triangles()),'<u2')
    if hashlib.sha256(vs.tobytes()+tris.tobytes()).hexdigest()!='5d5913f74ae3557836f78fd92a01fd85dfb843e715689cdba93a7e2d424366b3':
        raise ValueError('Unknown 8b Parts geometry '+str(source))
    # Whole disconnected islands. Keep all original UVs, weights, normals and
    # triangle winding. Collapse unused strip runs to degenerate indices.
    rim=np.zeros(len(vs),bool)
    for lo,hi in [(581,589),(627,639),(1383,1422),(1630,1650),(2508,2527),(2563,2591),(2728,2751)]:
        rim[lo:hi]=True
    assert rim.sum()==149 and (rim[tris].all(1)==rim[tris].any(1)).all()
    for shape,keep in ((wheel,rim),(dash,~rim)):
        skin=shape.skin_instance
        assert len(skin.bones)==1 and skin.bones[0].name==b'Bip01 Spine'
        part,=skin.skin_partition.skin_partition_blocks
        for strip,mask in ((shape.data.points[0],keep),(part.strips[0],keep[list(part.vertex_map)])):
            idx=int(np.argmax(mask))
            for i,v in enumerate(strip):
                if not mask[v]:strip[i]=idx
        assert list(shape.data.get_triangles())==[tuple(t) for t in tris[keep[tris[:,0]]]]
    wheel.name=b'FCJeepRim'
    wheel.skin_instance.bones[0]=dash.skin_instance.bones[0]
    wheel.skin_instance.skeleton_root=dash.skin_instance.skeleton_root
    data.roots[0].add_child(wheel)
    f=io.BytesIO()
    data.write(f)
    result,stationary=load(f.getvalue())
    moving=next(o for o in result.roots[0].children if o.name==b'FCJeepRim')
    assert moving.skin_instance.bones[0] is stationary.skin_instance.bones[0]
    assert moving.skin_instance is not stationary.skin_instance
    dest.parent.mkdir(exist_ok=True,parents=True)
    if source.resolve()==dest.resolve():raise ValueError('Never edit an installed dependency')
    dest.write_bytes(f.getvalue())

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:])
    files=list(source.glob('Jeep*.nif'))
    if not files:raise FileNotFoundError(source)
    for path in files:split(path,dest/path.name)
    print('Separated and verified Jeep rims',len(files))
