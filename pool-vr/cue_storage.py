"""Private local-import wall cue rack. Original geometry, owned wood material.
Generated NIFs contain owned shader references; distribute this source only.
"""
import math
import numpy as np

WORLD=np.array([485.,-100.,3460.])
SLOTS=(-12.,-4.,4.,12.)
LEAN_DEGREES=4.

# Table02.dds is an atlas: the oval tabletop fills its upper portion.
# Its uninterrupted lower brown grain strip is x8..247/y234..251.
# Stay inset from every atlas seam, including bilinear filtering, and retain
# the same texel density on all boards. The horizontal grain follows the
# longest dimension of each face. No extra faces or collision changes.
WOOD_UV_CENTER=np.array([128.,242.5])/256.
WOOD_TEXELS_PER_UNIT=.4

def board_uvs(corners,lo,hi,face_axes):
    along,across=sorted(face_axes,key=lambda axis:hi[axis]-lo[axis],reverse=True)
    center=(lo+hi)/2
    return [tuple(WOOD_UV_CENTER+np.array([q[along]-center[along],q[across]-center[across]])*WOOD_TEXELS_PER_UNIT/256.) for q in corners]


def create(assets,wood_raw,hull_raw,boxes_override=None):
    N=assets.N
    wood=assets.read_nif(wood_raw);hulls=assets.read_nif(hull_raw)
    donor=next(n for n in wood.get_global_iterator() if isinstance(n,N.NiTriBasedGeom))
    collision=next(n for n in wood.get_global_iterator() if isinstance(n,N.bhkCollisionObject))
    prototype=next(n for n in hulls.get_global_iterator() if isinstance(n,N.bhkConvexVerticesShape))
    root=N.BSFadeNode();root.name=b"FCPoolWallCueStorage";root.flags=14
    root.scale=1;root.rotation.set_identity();wood.roots=[root]
    boxes=[("Backboard",(6.,-20.,0.),(8.,20.,110.)),
           ("FootTray",(-8.,-20.,0.),(6.,20.,2.)),
           ("TopCap",(4.,-21.,108.),(9.,21.,111.)),
           ("LowerWallSpacer",(8.,-16.,12.),(11.,16.,20.)),
           ("UpperWallSpacer",(8.,-16.,88.),(11.,16.,96.))]
    for j,y in enumerate((-16.,-8.,0.,8.,16.)):
        boxes.append((f"FootDivider{j}",(-6.,y-.8,2.),(6.,y+.8,6.)))
        boxes.append((f"OpenGuide{j}",(-1.,y-.8,76.),(6.,y+.8,80.)))
    if boxes_override is not None: boxes=boxes_override
    shapes=[]
    for name,lo,hi in boxes:
        lo=np.array(lo);hi=np.array(hi)
        sh=N.NiTriShape();sh.name=name.encode();sh.flags=14;sh.scale=1;sh.rotation.set_identity()
        for prop in donor.properties:sh.add_property(prop)
        dat=N.NiTriShapeData();sh.data=dat
        vertices=[];normals=[];uvs=[];triangles=[]
        for axis in range(3):
            for sign in (-1,1):
                normal=np.zeros(3);normal[axis]=sign
                other=[i for i in range(3) if i!=axis]
                corners=[]
                for u,v in ((0,0),(1,0),(1,1),(0,1)):
                    q=lo.copy();q[axis]=hi[axis] if sign>0 else lo[axis]
                    q[other[0]]=hi[other[0]] if u else lo[other[0]];q[other[1]]=hi[other[1]] if v else lo[other[1]]
                    corners.append(q)
                if np.cross(corners[1]-corners[0],corners[2]-corners[0])@normal<0:corners.reverse()
                start=len(vertices);vertices.extend(corners);normals.extend([normal]*4)
                uvs.extend(board_uvs(corners,lo,hi,other));triangles.extend([(start,start+1,start+2),(start,start+2,start+3)])
        dat.num_vertices=len(vertices);dat.has_vertices=True;dat.vertices.update_size();dat.has_normals=True;dat.normals.update_size()
        dat.num_uv_sets=1;dat.has_uv=True;dat.uv_sets.update_size()
        for i,(v,n,uv) in enumerate(zip(vertices,normals,uvs)):
            assets.vector(dat.vertices[i],v);assets.vector(dat.normals[i],n);dat.uv_sets[0][i].u,dat.uv_sets[0][i].v=uv
        dat.set_triangles(triangles);dat.update_center_radius();sh.update_tangent_space();root.add_child(sh)
        hull=next(n for n in assets.read_nif(hull_raw).get_global_iterator() if isinstance(n,N.bhkConvexVerticesShape));hull.radius=.01;hull.num_vertices=8;hull.vertices.update_size()
        for i in range(8):assets.vector(hull.vertices[i],np.where([(i>>j)&1 for j in range(3)],hi,lo)/7)
        hull.num_normals=6;hull.normals.update_size()
        for axis in range(3):
            for side,sign in enumerate((-1,1)):
                plane=hull.normals[axis*2+side];n=np.zeros(3);n[axis]=sign;assets.vector(plane,n);plane.w=float(lo[axis]/7 if sign<0 else -hi[axis]/7)
        shapes.append(hull)
    compound=N.bhkListShape();compound.material.material=prototype.material.material
    compound.num_sub_shapes=len(shapes);compound.sub_shapes.update_size()
    for dst,shape in enumerate(shapes):compound.sub_shapes[dst]=shape
    body=collision.body;body.shape=compound
    # Inherit verified native STATIC/FIXED/quality-fixed zero-mass Table02 body.
    assert int(body.motion_system)==7 and int(body.havok_col_filter.layer)==1 and body.mass==0
    assets.vector(body.translation,(0,0,0));assets.vector(body.center,(0,0,0));body.rotation.x=body.rotation.y=body.rotation.z=0;body.rotation.w=1
    collision.target=root;root.collision_object=collision
    flags=N.BSXFlags();flags.name=b"BSX";flags.integer_data=2;root.add_extra_data(flags)
    return wood,{"physics":"fixed compound wood boards, open-front cue guides", "board_boxes":[{"name":n,"lo":list(lo),"hi":list(hi)}for n,lo,hi in boxes],"slot_y":list(SLOTS),"open_direction":[-1,0,0],"world":WORLD.tolist(),"lean_degrees":LEAN_DEGREES}

def cue_poses(cue):
    # Game clockwise Y: +93.139deg maps the measured source axis vertically up.
    angle=math.atan2(-cue["axis_root"][2],cue["axis_root"][0])+math.pi/2-math.radians(LEAN_DEGREES)
    c,s=math.cos(angle),math.sin(angle);R=np.array([[c,0,-s],[0,1,0],[s,0,c]])
    axis=R@np.array(cue["axis_root"]);r=cue["capsule_radius"]
    tail=R@np.array(cue["tail_root"]);tip=R@np.array(cue["tip_root"])
    # Butt is supported by the floor; top leans gently onto the rear board.
    # Capsule endpoints are inset by r. Clear the floor by .12gu, including the fixed hull .07gu margin.
    butt_z=2.+r-r*axis[2]+.12
    positions=[]
    for y in SLOTS:
        butt=np.array([-2.45,y,butt_z]);origin=WORLD+butt-tail
        first=origin+tail+axis*r;second=origin+tip-axis*r
        if min(first[2],second[2])-r < WORLD[2]+2:raise ValueError("Cue penetrates rack floor")
        if abs((origin+tip-WORLD)[1])>16:raise ValueError("Cue outside slot")
        positions.append({"world_root":origin.tolist(),"world_rotation_degrees":[0.,math.degrees(angle),0.],"axis":axis.tolist(),"capsule_first":first.tolist(),"capsule_second":second.tolist(),"capsule_radius":r})
    return positions


def validate(metadata,poses):
    """Exact segment/AABB distance against every physical support board."""
    def distance(a,b,lo,hi):
        delta=b-a;cuts=[0.,1.]
        for j in range(3):
            if abs(delta[j])>1e-9:
                cuts.extend(t for t in ((lo[j]-a[j])/delta[j],(hi[j]-a[j])/delta[j]) if 0<t<1)
        cuts=sorted(cuts);best=float("inf")
        for low,high in zip(cuts,cuts[1:]):
            mid=a+delta*((low+high)/2);mask=(mid<lo)|(mid>hi)
            fixed=np.where(mid<lo,lo,np.where(mid>hi,hi,mid))
            d=delta*mask;v=(a-fixed)*mask;den=d@d
            t=float(np.clip(-(d@v)/den,low,high)) if den else low
            for at in (low,high,t):
                q=a+delta*at;best=min(best,float(np.linalg.norm(q-np.clip(q,lo,hi))))
        return best
    results=[]
    for i,p in enumerate(poses):
        first=np.array(p["capsule_first"])-WORLD;second=np.array(p["capsule_second"])-WORLD
        clearance=[]
        for box in metadata["board_boxes"]:
            gap=distance(first,second,np.array(box["lo"]),np.array(box["hi"]))-p["capsule_radius"]-.07
            if gap < -.001:raise ValueError(f"Cue {i} intersects storage {box['name']}: {gap}")
            clearance.append((gap,box["name"]))
        # Native removal toward the room must not pass through a closed upper slot.
        for travel in (2.,5.,10.,16.):
            shift=np.array([-travel,0,1.])
            for box in metadata["board_boxes"]:
                gap=distance(first+shift,second+shift,np.array(box["lo"]),np.array(box["hi"]))-p["capsule_radius"]-.07
                if gap < -.001:raise ValueError(f"Cue {i} blocked by {box['name']} on open pickup path")
        results.append({"cue":i,"minimum_clearance_game_units":min(clearance)[0],"nearest_board":min(clearance)[1]})
    return {"initial_capsules_clear":True,"upper_slots_open_towards_room":True,"native_pickup_requires_lift_over_toe_lip":False,"cues":results}
