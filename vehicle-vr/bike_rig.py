"""Build the optional 8b road bike overlays locally. Never publish the output.

The installed meshes, animation files, physics, materials and triangles remain
the owner's. This adds four joints and completes the Standard's cutaway
tyres locally. All inputs come from an exact supported 8b install.
"""
import collections
import hashlib
import io
import math
import re
from pathlib import Path
import time

time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat as N

CHASSIS='c9f1c57e859757b84fc5d1a0541721d336805deae7f0426dc8ba015bf16b7156'
FORMS={
'A':('Motorcycle.nif','d5ff0b88ac8af9ed308ab5826a796b33454e459e52404a7854e28330540363e5',CHASSIS),
'Classic':('MotorcycleClassicBlueR.nif','6bdaa96fa4e70d292dfe5f3e5c1630a00ffa12ac6ca1158cbe1ebf616b0d9866',CHASSIS),
'Chopper':('MotorcycleChopperBlack.nif','07b5e1aa88db5356a6fa836d0d90573189cc1a28d31a36047b5c12e09d8e8654',
           '5cc29c304c4b4605e3c7e16a7c24839364e9e49927d6f4750ba08ced4417e0f0')}
JOINTS=(b'FCBikeFork',b'FCBikeFront',b'FCBikeRear',b'FCBikeFrame')
MESH_ROOT=Path('Meshes/Creatures')
IDLES=('mtidle.kf','mtbackward.kf','mtforward.kf','mtfastforward.kf','mtleft.kf')


def require(test,*what):
    if not test:raise ValueError(what)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def parse(data):
    f=N.Data()
    f.read(io.BytesIO(data))
    return f


def get_node(f,name):
    result,=[b for b in f.blocks if isinstance(b,N.NiNode) and b.name==name]
    return result


def articulate(f,carrier):
    group=get_node(f,carrier)
    children=[]
    for name in JOINTS:
        part=N.NiNode()
        part.name=name
        part.flags=14
        part.rotation.set_identity()
        part.scale=1.
        group.add_child(part)
        children.append(part)
    return children


def instruments(data):
    """Identify entire connected islands after welding UV seams virtually.
    Classify the bar, clamps, both grips, fork, instruments, headlamp, fender
    and axle. Leave the tank, neck and harness attached to the chassis.
    """
    verts=[tuple(round(x,3) for x in v.as_list())for v in data.vertices]
    owner=list(range(len(verts)))
    weld={}
    def leader(i):
        while i!=owner[i]:
            owner[i]=owner[owner[i]]
            i=owner[i]
        return i
    for i,p in enumerate(verts):
        owner[i]=weld.setdefault(p,i)
    triangles=data.get_triangles()
    for i,j,k in triangles:
        owner[leader(i)]=owner[leader(j)]=leader(k)
    islands=collections.defaultdict(list)
    for i in range(len(owner)):islands[leader(i)].append(i)
    is_bar=set()
    for group in islands.values():
        x,y,z=zip(*(verts[i] for i in group))
        # Whole islands only. No interpolation between the tank and bars.
        if min(y)>37.9 or (min(y)>12 and min(z)>79.9):
            is_bar.update(group)
    count=len(is_bar)
    require(count>1200 and len(verts)-count>1600,'Unexpected fork size',count)
    require(all(len({v in is_bar for v in face})==1 for face in data.get_triangles()),'Joint tear')
    require(all(any(verts[i][0]*k>26 and verts[i][2]>80 for i in is_bar)for k in (-1,1)),'Handle geometry absent')
    return is_bar


def split_front(g,fork):
    s=g.skin_instance
    main,=s.data.bone_list
    require(s.num_bones==1 and main.num_vertices==g.data.num_vertices,'Unexpected skin')
    group=instruments(g.data)
    old={v.index:v.weight for v in main.vertex_weights}
    require(all(abs(w-1)<1e-5 for w in old.values()),'Not rigid')
    keep=sorted(old.keys()-group)
    main.num_vertices=len(keep)
    main.vertex_weights.update_size()
    for i,row in zip(keep,main.vertex_weights,strict=True):
        row.index=i
        row.weight=1.
    g.add_bone(fork,{i:1. for i in sorted(group)})
    # Geometry and partition indices are separate. Both must agree on
    # which vertices turn. The donor uses four influence slots, one live.
    partition,=s.skin_partition.skin_partition_blocks
    require(partition.num_bones==1 and partition.num_weights_per_vertex==4 and
            partition.has_vertex_map and partition.has_bone_indices and
            set(partition.vertex_map)==set(old),'Unexpected hardware palette')
    partition.num_bones=2
    partition.bones.update_size()
    partition.bones[1]=1
    for vertex,weights,bones in zip(partition.vertex_map,partition.vertex_weights,partition.bone_indices,strict=True):
        require(abs(weights[0]-1)<1e-5,'Unexpected GPU weights')
        bones[0]=int(vertex in group)
    return len(group)


def wheel_profile(vertices,faces):
    # 8b Standard has two complete 22-spoke hub caps, but the rubber
    # behind each mudguard is absent. A box centre is ~9 units too low.
    import numpy as np
    pos=np.array([v.as_list() for v in vertices])
    fan=collections.Counter(i for face in faces for i in face)
    ends=sorted((pos[i] for i,n in fan.items() if n==22),key=lambda p:p[0])
    require(len(ends)==2,'Missing axle caps')
    origin=(ends[0]+ends[1])*.5
    axis=ends[1]-ends[0]
    axis/=np.linalg.norm(axis)
    rel=pos-origin
    along=rel@axis
    r=np.linalg.norm(rel-along[:,None]*axis,axis=1)
    y=np.cross([0.,0.,1.],axis)
    step=np.rint(np.arctan2(rel@np.cross(axis,y),rel@y)*11/math.pi).astype(int)%22
    # Inner, bead, sidewall and tread profiles have distinct radii.
    # All shoulder samples in 23..25 form one varying sidewall ring.
    band=np.searchsorted([1.,10.,12.,14.5,20.,26.],r)*np.sign(along).astype(int)
    require(abs(max(r)-27.14663)<.001,'Unexpected rolling radius')
    return origin,axis,pos,step,band


def check_round(data):
    import numpy as np
    faces=[tuple(t) for t in data.get_triangles() if len(set(t))==3]
    origin,axis,pos,steps,bands=wheel_profile(data.vertices,faces)
    require(len(faces)==528,'Incomplete tyre',len(faces))
    # Every physical edge (including UV and normal seams) must now have
    # exactly two oppositely wound faces and every tread sector must exist.
    ref={}
    weld=[]
    for i,(step,band) in enumerate(zip(steps,bands)):
        key=(band,step) if band else (0,np.sign((pos[i]-origin)@axis))
        j=ref.setdefault(key,i)
        require(np.linalg.norm(pos[i]-pos[j])<.001,'Open seam',i,j)
        weld.append(j)
    edges=collections.Counter()
    for tri in faces:
        a,b,c=(weld[i] for i in tri)
        edges.update(((a,b),(b,c),(c,a)))
    require(len(ref)==266 and len(edges)==1584 and
            all(a!=b and n==edges[b,a]==1 for (a,b),n in edges.items()),'Open or folded tyre')
    return origin,axis


def close_tyre(g):
    # Complete unseen sectors in the user's local overlay only. No source
    # triangles or UVs are removed. Half-turning the matching band preserves
    # surface winding, normal maps, tread pitch and the original axle rake.
    import numpy as np
    from pyffi.utils.tristrip import stripify
    data=g.data
    faces=[tuple(t) for t in data.get_triangles() if len(set(t))==3]
    origin,axis,pos,steps,bands=wheel_profile(data.vertices,faces)
    sectors=collections.defaultdict(list)
    for face in faces:
        angles={steps[i] for i in face if bands[i]}
        first,=[a for a in angles if (a+1)%22 in angles]
        profile=tuple(sorted({bands[i] for i in face}))
        sectors[profile,first].append(face)
    missing=[face for (profile,s),block in sectors.items()
             if (profile,(s+11)%22) not in sectors for face in block]
    count=data.num_vertices
    extra=sorted({i for face in missing for i in face})
    require((count,len(faces),len(extra),len(missing))==(310,310,216,218),'Unknown cutaway')
    partner={i:count+j for j,i in enumerate(extra)}
    total=count+len(extra)
    data.num_vertices=total
    vectors=(data.vertices,data.normals,data.tangents,data.bitangents)
    for arr in (*vectors,data.vertex_colors,data.uv_sets):
        arr.update_size()
    rot=2*np.outer(axis,axis)-np.eye(3)
    for i,j in partner.items():
        for k,arr in enumerate(vectors):
            q=origin+rot@(pos[i]-origin) if not k else rot@arr[i].as_list()
            arr[j].x,arr[j].y,arr[j].z=map(float,q)
        data.uv_sets[0][j].deepcopy(data.uv_sets[0][i])
        data.vertex_colors[j].deepcopy(data.vertex_colors[i])
    new,=stripify([tuple(partner[i] for i in f) for f in missing],stitchstrips=True)
    # Preserve original order and one strip. Duplicate ends form degenerate
    # stitch faces. Restart the new strip on an even triangle.
    strip=list(data.points[0])
    strip.extend([strip[-1]]*(1+len(strip)%2)+[new[0]]+new)
    data.set_strips([strip])
    check_round(data)
    s=g.skin_instance
    bone,=s.data.bone_list
    part,=s.skin_partition.skin_partition_blocks
    require(part.num_bones==1 and part.num_strips==1 and part.num_vertices==count and
            part.num_weights_per_vertex==4 and bone.num_vertices==count and
            set(part.vertex_map)==set(range(count)),'Wheel palette changed')
    bone.num_vertices=part.num_vertices=total
    for arr in (bone.vertex_weights,part.vertex_map,part.vertex_weights,part.bone_indices):
        arr.update_size()
    for j in range(count,total):
        bone.vertex_weights[j].index=j
        bone.vertex_weights[j].weight=1.
        part.vertex_map[j]=j
        part.vertex_weights[j][0]=1.
        part.bone_indices[j][0]=0
    inverse={index:j for j,index in enumerate(part.vertex_map)}
    part.num_triangles=data.num_triangles
    part.strip_lengths[0]=len(strip)
    part.strips.update_size()
    for j,i in enumerate(strip):part.strips[0][j]=inverse[i]
    data.update_center_radius()
    g.update_skin_center_radius()


def check_bounds(g):
    # The renderer culls each skinned part in its own joint space. Bounds
    # must enclose every weighted vertex even when the axle rotates.
    for bone,weights in zip(g.skin_instance.bones,g.skin_instance.data.bone_list,strict=True):
        relative=weights.get_transform()
        centre=weights.bounding_sphere_offset
        high=max((g.data.vertices[v.index]*relative-centre).norm() for v in weights.vertex_weights)
        require(high<=weights.bounding_sphere_radius+.001,'Stale skin bounds',g.name,bone.name,high)


def bind(raw,body,kind):
    data=parse(raw)
    parent=b'Bip01 Hip' if kind=='A' else b'Bip01 Spine'
    if body and kind=='A':
        # Use the known working Classic carrier, as in fit-motorcycle-local.
        get_node(data,b'Bip01 Spine').name=parent
    fork,front,rear,chassis=articulate(data,parent)
    fork_count=0
    original=[]
    if body:
        for g in data.blocks:
            if not isinstance(g,N.NiGeometry):continue
            if kind=='A' and g.name in (b'Motorbike:21.002',b'Motorbike:21.003'):
                close_tyre(g)
            original.append((g.name,g.data.num_vertices,g.data.num_triangles))
            skin=g.skin_instance
            if kind=='A':
                dest={b'Motorbike:21.001':fork,b'Motorbike:21.002':front,b'Motorbike:21.003':rear}.get(g.name)
                require(skin.num_bones==1 and skin.bones[0].name==parent,'Unexpected rigid bike')
                skin.bones[0]=dest if dest else chassis
                if dest==fork:fork_count=g.data.num_vertices
            elif g.name==b'Motorbike':
                fork_count=split_front(g,fork)
                skin.bones[0]=chassis
                g.update_bind_position()
                source,target=skin.data.bone_list
                target.bounding_sphere_offset.x=source.bounding_sphere_offset.x
                target.bounding_sphere_offset.y=source.bounding_sphere_offset.y
                target.bounding_sphere_offset.z=source.bounding_sphere_offset.z
                target.bounding_sphere_radius=source.bounding_sphere_radius
            elif g.name in (b'TireFront',b'SpokesFront',b'TireRear',b'SpokesRear'):
                require(skin.num_bones==1,'Wheel skin changed')
                skin.bones[0]=front if g.name.endswith(b'Front') else rear
                g.update_bind_position()
                # Front wheels were originally skinned to the stock front
                # axle. Reparenting leaves its old, near-zero sphere 123 or
                # 145 units from the new wheel in joint space.
                g.update_skin_center_radius()
            else:
                require(kind=='Chopper' and g.name==b'Engine' and skin.num_bones==1 and
                        skin.bones[0].name==parent,'Unexpected part',g.name)
                skin.bones[0]=chassis
        require(fork_count>1000,'Missing fork')
    packed=io.BytesIO()
    data.write(packed)
    raw=packed.getvalue()
    verified=parse(raw)
    root=get_node(verified,parent)
    for key in JOINTS:require(get_node(verified,key) in root.children,key)
    if body:
        found=set()
        for g in verified.blocks:
            if not isinstance(g,N.NiGeometry):continue
            require((g.name,g.data.num_vertices,g.data.num_triangles) in original,'Geometry changed')
            original.remove((g.name,g.data.num_vertices,g.data.num_triangles))
            s=g.skin_instance
            if kind=='A' and g.name in (b'Motorbike:21.002',b'Motorbike:21.003'):
                check_round(g.data)
                part,=s.skin_partition.skin_partition_blocks
                require([part.vertex_map[i] for i in part.strips[0]]==list(g.data.points[0]),'GPU strip mismatch')
            check_bounds(g)
            found.update(b.name for b in s.bones)
            assigned={}
            for j,bone in enumerate(s.data.bone_list):
                for row in bone.vertex_weights:
                    require(row.index not in assigned and abs(row.weight-1)<1e-5,'Rigid weights')
                    assigned[row.index]=j
            require(set(assigned)==set(range(g.data.num_vertices)),'Unweighted vertex')
            for part in s.skin_partition.skin_partition_blocks:
                for i,b in zip(part.vertex_map,part.bone_indices,strict=True):
                    require(assigned[i]==part.bones[b[0]],'Different palette')
        require(not original and set(JOINTS)<=found,'Incomplete assembly')
    return raw,fork_count


def variants():
    """One exact body manifest is shared with the boarding filter."""
    result={}
    for row in Path(__file__).with_name('bike_catalog.inl').read_text().splitlines():
        if row.startswith('//'):continue
        match=re.fullmatch(r'FC_BIKE_BODY\(([123]),"(Motorcycle\w*\.nif)","([a-f0-9]{64})",0x([0-9A-F]{6}),0x([0-9A-F]{6})\)',row)
        require(match,'Unknown bike catalog entry')
        group,name,sha,first,second=match.groups()
        kind=('A','Classic','Chopper')[int(group)-1]
        ids=[int(k,16)for k in (first,second)if int(k,16)]
        require(name not in result and ids,'Duplicate or empty body')
        result[name]=kind,sha,ids
    require(len(result)==19 and len({id for _,_,ids in result.values() for id in ids})==32,'Incomplete 8b catalog')
    return result


# Standalone CREA skin parts. Only the Classic scabbard is on the fork.
ACCESSORIES={
    'UmMotorcycleClassic/Holster.nif':'12490e56cdd46ce9fc8a5e643234a140513b0c5a5979ca692dcde4d1818a2255',
    'UmMotorcycleClassic/Machete.nif':'22fd26a0a7e52e8749b4bd1b4e01ce8d64fc6e78fc1f0eab19fd274cc2a07726',
    'UmMotorcycleClassic/Saddlebags.nif':'c67fd1333b07f47ef70a30b20aac61e7aa03318ff3de8fe1745bf5d66cdede57',
    'UmMotorcycleClassic/Shovel.nif':'d62b37e836348aa404395456ae6ee81f65c93619fd544c95e19c7a5ab51f6851',
    'UmMotorcycleChopper/Machete.nif':'76a3ff7e8fa763afd425a9ee40f0499a852f3eb8c438911fef0cd29e1dc7e637',
    'UmMotorcycleChopper/Saddlebags.nif':'b417412e9a84d64cb2ebab3d97fc80c382d50d2ce11b7f5a1b9c760ec8cf20a8',
    'UmMotorcycleChopper/SaddlebagsSmall.nif':'00bf1ed161fcd223ffae42e1523669d9202c7f99f08b7ed67d4e46d82c461c28',
    'UmMotorcycleChopper/SeatExtention.nif':'dec6914f35e414b0ac99d7f93f3e0817ab872ff7c37f7980f4296668daa92b19',
    'UmMotorcycleChopper/SissyBar.nif':'b00d3106f4ac2bc8b9bf55c5fb9669142dfca5460633efda48ea90840f79e072',
    'UmMotorcycleChopper/Stuff.nif':'7d2ec0246c7a2b8c212409949f53a6776dce66c86ff605ff4da072f6b579cffd',
}


def accessory(raw,name):
    require(digest(raw)==ACCESSORIES[name],'Unexpected accessory',name)
    f=parse(raw)
    rigid,=[g for g in f.blocks if isinstance(g,N.NiGeometry)]
    skin=rigid.skin_instance
    require(skin.num_bones==1 and skin.bones[0].name==b'Bip01 Spine' and skin.skin_partition,
            'Unexpected accessory skin',name)
    dest=0 if name=='UmMotorcycleClassic/Holster.nif' else 3
    skin.bones[0]=articulate(f,b'Bip01 Spine')[dest]
    rigid.update_skin_center_radius()
    out=io.BytesIO()
    f.write(out)
    packed=out.getvalue()
    result=parse(packed)
    check,=[g for g in result.blocks if isinstance(g,N.NiGeometry)]
    require(check.skin_instance.bones[0].name==JOINTS[dest],'Accessory detached',name)
    check_bounds(check)
    return packed


def assemble(mod):
    base=mod/MESH_ROOT
    files={}
    for kind,(name,mesh_hash,frame_hash) in FORMS.items():
        name_dir='UmMotorcycle'+kind
        donor=base/('UmMotorcycleClassic' if kind=='A' else name_dir)
        target=MESH_ROOT/name_dir
        if kind=='A':
            for idle in IDLES:files[str((target/idle).as_posix())]=(donor/idle).read_bytes()
        for item,sha,body in ((base/name_dir/name,mesh_hash,True),(donor/'Skeleton.nif',frame_hash,False)):
            data=item.read_bytes()
            require(digest(data)==sha,'Unsupported local material',item)
            raw,n=bind(data,body,kind)
            files[(target/item.name).as_posix()]=raw
            if body:print(kind,n,'fork vertices',flush=True)
    for item,(kind,sha,_) in variants().items():
        target=MESH_ROOT/('UmMotorcycle'+kind)/item
        if target.as_posix() in files:
            require(FORMS[kind][:2]==(item,sha),'Conflicting body',item)
            continue
        raw=(mod/target).read_bytes()
        require(digest(raw)==sha,'Unsupported 8b variant',item)
        fitted,n=bind(raw,True,kind)
        files[target.as_posix()]=fitted
        print(item,n,'fork vertices',flush=True)
    for name in ACCESSORIES:
        target=MESH_ROOT/name
        files[target.as_posix()]=accessory((mod/target).read_bytes(),name)
    require(len(files)==37,'Wrong local files')
    return files
