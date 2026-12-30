"""Read-only owned table collider surface query for private recording planning."""
from pathlib import Path
import functools, importlib.util, json, math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

@functools.lru_cache(maxsize=1)
def load_surface():
    spec=importlib.util.spec_from_file_location("pool_equipment_assets",ROOT/"pool-vr/equipment_assets.py")
    assets=importlib.util.module_from_spec(spec);spec.loader.exec_module(assets)
    archive=assets.BSA(Path(r"D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data/Fallout - Meshes.bsa"))
    data=assets.read_nif(archive.read(r"meshes/clutter/billiards/pooltableruin.nif"));archive.f.close()
    bodies=[n for n in data.get_global_iterator() if isinstance(n,assets.N.bhkRigidBody)]
    if len(bodies)!=1 or not isinstance(bodies[0],assets.N.bhkRigidBodyT):raise ValueError("Owned table body identity changed")
    body=bodies[0]
    q=body.rotation
    if max(abs(q.x),abs(q.y),abs(q.z),abs(q.w-1))>1e-6:raise ValueError("Unexpected body rotation")
    packed=[n for n in data.get_global_iterator() if isinstance(n,assets.N.hkPackedNiTriStripsData)]
    if len(packed)!=1:raise ValueError("Unexpected table collider topology")
    packed=packed[0]
    verts=np.array([[v.x,v.y,v.z] for v in packed.vertices])*7
    verts+=np.array([body.translation.x,body.translation.y,body.translation.z])*7
    manifest=json.loads((ROOT/"work/pool-equipment/equipment-manifest.json").read_text())
    yaw=math.radians(manifest["table_master_rotation_degrees"][2]);c,s=math.cos(yaw),math.sin(yaw)
    rotation=np.array([[c,s,0],[-s,c,0],[0,0,1]])
    verts=verts@rotation.T+np.array(manifest["table_master_position"])
    indices=np.array([[t.triangle.v_1,t.triangle.v_2,t.triangle.v_3] for t in packed.triangles])
    return verts[indices]

def surface_at(x,y):
    hits=[]
    for index,triangle in enumerate(load_surface()):
        a,b,c=triangle;ab,ac=b-a,c-a
        matrix=np.column_stack([ab[:2],ac[:2]])
        if abs(np.linalg.det(matrix))<1e-8:continue
        uv=np.linalg.solve(matrix,np.array([x,y])-a[:2])
        if min(uv)<-1e-7 or sum(uv)>1+1e-7:continue
        z=float(a[2]+uv@np.array([ab[2],ac[2]]))
        normal=np.cross(ab,ac);normal/=np.linalg.norm(normal)
        if normal[2]<0:normal=-normal
        hits.append({"z":z,"normal":normal.tolist(),"triangle":index,
                     "cloth":abs(z-3509.85805)<.02,"rail":3513.0<z<3515.2})
    if not hits:return {"valid":False,"world":[float(x),float(y),None]}
    top=max(hits,key=lambda h:h["z"])
    return {"valid":True,"world":[float(x),float(y),top["z"]],**top}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("x",type=float);p.add_argument("y",type=float);a=p.parse_args()
    print(json.dumps(surface_at(a.x,a.y)))
