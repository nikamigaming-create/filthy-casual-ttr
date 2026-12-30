"""Check all 19 local motorcycle bodies against the x86 wheel solver. No game needed."""
from pathlib import Path
import json
import subprocess
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from roadside_bikes import UM,BUILD,LOCAL,STAMP,check,sha,verify_install
from bike_rig import FORMS,MESH_ROOT,JOINTS,N,parse,variants,ACCESSORIES,check_round,check_bounds


def measure():
    verify_install()
    proof=json.loads(STAMP.read_bytes())
    for name,digest in proof['source'].items():
        check(sha((ROOT/name).read_bytes())==digest,'Rebuild needed',name)
    probe=BUILD/'bike-axles.exe'
    check(probe.resolve()==probe and probe.stat().st_mtime_ns>=max(
        (ROOT/k).stat().st_mtime_ns for k in ('vehicle-vr/bike_geometry.hpp','tests/bike-axles.cpp')),
        'Run vehicle-vr/build.cmd')
    subprocess.run([probe],check=True)
    fit=np.fromstring(subprocess.check_output([probe,'--measure']),sep=' ').reshape(3,2,7)
    bodies=variants()
    for name,(key,source_hash,base_ids) in bodies.items():
        index=list(FORMS).index(key)
        path=MESH_ROOT/('UmMotorcycle'+key)/name
        before=(UM/path).read_bytes()
        after=(LOCAL/path).read_bytes()
        check(sha(before)==source_hash and sha(after)==proof['files'][path.as_posix()],'Changed mesh',key)
        # PyFFI skin roots are weak references. Retain both complete files.
        donor,overlay=parse(before),parse(after)
        src={g.name:g for g in donor.blocks if isinstance(g,N.NiGeometry)}
        dst={g.name:g for g in overlay.blocks if isinstance(g,N.NiGeometry)}
        check(src.keys()==dst.keys(),'Lost part',key)
        for part,g in dst.items():
            def vertices(block):
                return np.array([v.as_list() for v in block.get_skin_deformation()[0]])
            check_bounds(g)
            old=vertices(src[part])
            points=vertices(g)
            check(np.max(np.linalg.norm(points[:len(old)]-old,axis=1))<.001,'Disturbed bind',part)
            if part not in (b'Motorbike:21.002',b'Motorbike:21.003',b'TireRear',b'TireFront'):continue
            wheel=int(part.endswith((b'Rear',b'003')))
            check(g.skin_instance.bones[0].name==JOINTS[wheel+1],'Wrong axle',part)
            if key=='A':
                centre,axis=check_round(g.data)
            else:
                centre=(points.max(0)+points.min(0))*.5
                spokes=vertices(dst[part.replace(b'Tire',b'Spokes')])
                check(np.linalg.norm((spokes.max(0)+spokes.min(0))*.5-centre)<.001,'Spoke centre',key)
                axis=np.array([1.,0.,0.])
            radius=np.max(np.linalg.norm(np.cross(points-centre,axis),axis=1))
            actual=np.r_[centre,axis,radius]
            check(np.max(np.abs(actual-fit[index,wheel]))<.001,'Wheel pivot or radius',key,actual)
            print(name,['front','rear'][wheel],'centre',centre.round(3),'radius',round(radius,4))
        check(len([k for k in dst if k.startswith((b'Motorbike:21.00',b'Tire')) and k!=b'Motorbike:21.001'])==2,'Wheel count')
    for item,h in ACCESSORIES.items():
        path=MESH_ROOT/item
        before=(UM/path).read_bytes()
        after=(LOCAL/path).read_bytes()
        check(sha(before)==h and sha(after)==proof['files'][path.as_posix()],'Changed accessory',item)
        old,new=parse(before),parse(after)
        a,b=[next(g for g in f.blocks if isinstance(g,N.NiGeometry)) for f in (old,new)]
        check_bounds(b)
        check(np.max(np.linalg.norm(vertices(a)-vertices(b),axis=1))<.001 and
              a.data.get_triangles()==b.data.get_triangles() and
              b.skin_instance.bones[0].name==JOINTS[0 if item.endswith('Holster.nif') else 3],
              'Accessory fit',item)
    print('PASS 19 bodies, 10 accessories, 38 wheels, cap and spoke centres, tyre topology, skin bounds and original bind positions')


if __name__=='__main__':
    measure()
