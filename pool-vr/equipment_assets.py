"""Build PRIVATE pool equipment from locally owned Fallout and upstream assets.

Requirements: Python 3, NumPy, PyFFI (the project's existing NIF toolchain).
python -B pool-vr/equipment_assets.py --game-data "D:/.../Fallout New Vegas/Data"
Optional --upstream folder and --output folder. Default output is ignored
work/pool-equipment. Only this source file is redistributable: generated NIFs,
textures and record data derive from the user's installations. No game launch,
MO2 deployment, runtime mutation, downloads, or original-file edits occur here.
"""
from pathlib import Path
import argparse, hashlib, io, json, math, mmap, struct, time, zlib, sys
import numpy as np
time.clock = time.perf_counter
from pyffi.formats.nif import NifFormat as N

ROOT = Path(__file__).resolve().parents[1]
ESP = "Filthy Casual Pool Equipment.esp"
PREFIX = 0x01000000
HAVOK_SCALE = 7.0  # Verified vanilla poolball mesh/shape/inertia units.
CELL = 0x880
TABLE = 0x107D7B
TARGET_CELL = 0x106185
PLAYER_BASE = 7


class BSA:
    def __init__(self, path):
        self.path = Path(path)
        self.f = self.path.open("rb")
        magic, version, offset, self.flags, nf, ni, _, namesize, _ = struct.unpack(
            "<4s8I", self.f.read(36))
        if magic != b"BSA\0" or version != 104:
            raise ValueError(f"Unsupported BSA: {path}")
        self.f.seek(offset)
        folders = [struct.unpack("<QII", self.f.read(16)) for _ in range(nf)]
        entries = []
        for _, count, _ in folders:
            size = self.f.read(1)[0]
            folder = self.f.read(size).rstrip(b"\0").decode("cp1252")
            for _ in range(count):
                _, size, pos = struct.unpack("<QII", self.f.read(16))
                entries.append((folder, size, pos))
        names = self.f.read(namesize).split(b"\0")
        self.entries = {(folder+"\\"+name.decode("cp1252")).lower(): (size, pos)
                        for (folder, size, pos), name in zip(entries, names)}
        if len(self.entries) != ni:
            raise ValueError("BSA directory count mismatch")

    def read(self, name):
        size, pos = self.entries[name.replace("/", "\\").lower()]
        self.f.seek(pos)
        raw = self.f.read(size & 0x3fffffff)
        if self.flags & 0x100:
            raw = raw[raw[0]+1:]
        if bool(self.flags & 4) ^ bool(size & 0x40000000):
            expected = struct.unpack_from("<I", raw)[0]
            raw = zlib.decompress(raw[4:])
            if len(raw) != expected:
                raise ValueError("BSA decompression size mismatch")
        return raw


def subrecords(blob):
    offset = 0
    while offset < len(blob):
        tag, count = struct.unpack_from("<4sH", blob, offset)
        offset += 6
        if tag == b"XXXX":
            if count != 4:
                raise ValueError("Invalid extended subrecord")
            count = struct.unpack_from("<I", blob, offset)[0]
            offset += 4
            tag = blob[offset:offset+4]
            offset += 6
        if offset+count > len(blob):
            raise ValueError("Truncated subrecord")
        yield tag, blob[offset:offset+count]
        offset += count


def master_records(path, wanted):
    result = {}
    with Path(path).open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        offset = 0
        while offset+24 <= len(data):
            tag, size = struct.unpack_from("<4sI", data, offset)
            if tag == b"GRUP":
                offset += 24
                continue
            flags, form = struct.unpack_from("<II", data, offset+8)
            if form in wanted:
                body = data[offset+24:offset+24+size]
                if flags & 0x40000:
                    expected = struct.unpack_from("<I", body)[0]
                    body = zlib.decompress(body[4:])
                    if len(body) != expected:
                        raise ValueError("Master record decompression mismatch")
                result[form] = (tag, dict(subrecords(body)))
            offset += 24+size
    if wanted-result.keys():
        raise ValueError(f"Missing owned base records: {wanted-result.keys()}")
    return result



def owned_cell_record(path, form):
    """Copy only the owned CELL metadata, never its existing child references."""
    with Path(path).open("rb") as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as data:
        offset=0
        while offset+24<=len(data):
            tag,size=struct.unpack_from("<4sI",data,offset)
            if tag==b"GRUP":offset+=24;continue
            if tag==b"CELL" and struct.unpack_from("<I",data,offset+12)[0]==form:
                return bytes(data[offset:offset+24+size])
            offset+=24+size
    raise ValueError("Owned saloon CELL metadata not found")


def read_nif(raw):
    data = N.Data()
    data.read(io.BytesIO(raw))
    if (data.version, data.user_version, data.user_version_2) != (0x14020007, 11, 34):
        raise ValueError("Expected Fallout NV NIF version 20.2.0.7 / 11 / 34")
    return data


def geometry(data):
    verts = []
    for block in data.get_global_iterator():
        if isinstance(block, N.NiTriBasedGeom):
            v = np.array([[p.x, p.y, p.z, 1] for p in block.data.vertices])
            matrix = np.array(block.get_transform(relative_to=data.roots[0]).as_list()).T
            verts.append((matrix @ v.T).T[:, :3])
    if not verts:
        raise ValueError("No original render geometry")
    return np.concatenate(verts)


def physics_fingerprint(data):
    # Populate deterministic block indices before serializing referenced blocks.
    data.write(io.BytesIO())
    chunks=[]
    for block in data.get_global_iterator():
        if type(block).__name__.startswith(("bhk","hk")):
            stream=io.BytesIO();block.write(stream,data)
            chunks.append(type(block).__name__.encode()+stream.getvalue())
    return hashlib.sha256(b"".join(chunks)).hexdigest()


def bake_static_render_translation(data):
    """Remove cancelling raw-center/child-translation without changing root frame."""
    before_vertices=geometry(data)
    before_physics=physics_fingerprint(data)
    changes=[]
    root=data.roots[0]
    for block in data.get_global_iterator():
        if not isinstance(block,N.NiTriBasedGeom):continue
        matrix=np.array(block.get_transform(relative_to=root).as_list()).T
        # This owned rack has only one directly parented, untranslated-scale
        # static shape. Do not silently generalize this into skinned/rotated bake.
        if block not in root.children or block.skin_instance or block.controller:
            raise ValueError("Only direct static rack render geometry may be baked")
        if not np.allclose(matrix[:3,:3],np.eye(3),atol=1e-7):
            raise ValueError("Rack bake expects translation only; preserve direction vectors")
        translation=matrix[:3,3]
        if np.linalg.norm(translation)<1e-7:continue
        directions={name:np.array([[p.x,p.y,p.z]for p in getattr(block.data,name)])
                    for name in ("normals","tangents","bitangents")}
        old_center=[block.data.center.x,block.data.center.y,block.data.center.z]
        old_radius=float(block.data.radius)
        for vertex in block.data.vertices:
            vector(vertex,np.array([vertex.x,vertex.y,vertex.z])+translation)
        vector(block.translation,(0,0,0))
        block.data.update_center_radius()
        for name,old in directions.items():
            current=np.array([[p.x,p.y,p.z]for p in getattr(block.data,name)])
            if not np.array_equal(old,current):raise ValueError("Translation altered shading directions")
        changes.append({"geometry":block.name.decode("cp1252"),
                        "old_translation":translation.tolist(),"old_data_center":old_center,
                        "old_radius":old_radius,"new_data_center":[block.data.center.x,block.data.center.y,block.data.center.z],
                        "new_radius":float(block.data.radius)})
    out=io.BytesIO();data.write(out);reread=read_nif(out.getvalue())
    error=float(np.max(np.abs(geometry(reread)-before_vertices)))
    after_physics=physics_fingerprint(reread)
    if error>1e-5 or before_physics!=after_physics:
        raise ValueError("Rack render-origin bake changed visual shape or serialized collision")
    return {"changes":changes,"max_root_vertex_error":error,
            "collision_sha256_before":before_physics,"collision_sha256_after":after_physics,
            "root_coordinate_system_preserved":True,"shading_directions_unchanged":True}


def vector(dst, value):
    dst.x, dst.y, dst.z = map(float, value)
    if hasattr(dst, "w"):
        dst.w = 0.0


def add_body(data, donor_raw, shape, mass, center, tensor, sphere=False):
    # Retain known-good Fallout clutter filters, callback/deactivation metadata.
    donor = read_nif(donor_raw)
    collision = next(b for b in donor.get_global_iterator() if isinstance(b, N.bhkCollisionObject))
    body = collision.body
    body.shape = shape
    body.mass = mass
    body.motion_system = 2 if sphere else 4
    body.quality_type = 3
    vector(body.center, center)
    vector(body.translation, (0, 0, 0))
    vector(body.linear_velocity, (0, 0, 0))
    vector(body.angular_velocity, (0, 0, 0))
    body.rotation.x = body.rotation.y = body.rotation.z = 0
    body.rotation.w = 1
    body.friction = .35
    body.restitution = .25 if sphere else .02
    body.penetration_depth = .015
    for row in range(3):
        for col in range(4):
            field = f"m_{row+1}{col+1}"
            if not hasattr(body.inertia, field):
                raise ValueError(f"Unsupported PyFFI inertia field: {field}")
            setattr(body.inertia, field, float(tensor[row, col]) if col < 3 else 0.)
    root = data.roots[0]
    for block in data.get_global_iterator():
        if isinstance(block, N.NiAVObject):
            block.collision_object = None
    collision.target = root
    root.collision_object = collision
    flags = next((b for b in root.get_extra_datas() if isinstance(b, N.BSXFlags)), None)
    if flags is None:
        flags = N.BSXFlags()
        flags.name = b"BSX"
        root.add_extra_data(flags)
    flags.integer_data = 66
    return body


def sub(tag, value):
    return tag.encode()+struct.pack("<H", len(value))+value


def z(value):
    return value.encode("cp1252")+b"\0"


def record(tag, form, body, flags=0):
    return struct.pack("<4sIIIIHH", tag.encode(), len(body), flags, form, 0, 15, 0)+body


def group(label, kind, body):
    if isinstance(label, int):
        label = struct.pack("<I", label)
    return struct.pack("<4sI4siHHHH", b"GRUP", len(body)+24, label, kind, 0, 0, 0, 0)+body


def misc(form, editor, name, model, bounds, weight):
    lo, hi = np.floor(bounds[0]).astype(int), np.ceil(bounds[1]).astype(int)
    body = sub("EDID", z(editor))+sub("OBND", struct.pack("<6h", *lo, *hi))
    body += sub("FULL", z(name))+sub("MODL", z(model))
    body += sub("ICON", z("Interface\\Icons\\PipboyImages\\Items\\item_junk.dds"))
    body += sub("DATA", struct.pack("<If", 0, weight))
    return record("MISC", PREFIX+form, body)


def build(game_data, upstream, output):
    game_data, upstream, output = map(lambda p: Path(p).resolve(), (game_data, upstream, output))
    for original in (game_data, upstream):
        if output == original or original in output.parents:
            raise ValueError("Output must be separate from original game/upstream folders")
    output.mkdir(parents=True, exist_ok=True)
    mod = output/"mod"
    meshdir = mod/"meshes/FilthyCasualPool/Equipment"
    meshdir.mkdir(parents=True, exist_ok=True)
    archives = BSA(game_data/"Fallout - Meshes.bsa")
    donor_path = "meshes\\clutter\\billiards\\poolcueball.nif"
    donor_raw = archives.read(donor_path)
    sources = []
    assets = {}
    textures = set()

    def original(path):
        raw = archives.read(path)
        sources.append({"archive": archives.path.name, "entry": path,
                        "sha256": hashlib.sha256(raw).hexdigest()})
        return raw

    def dependency(path):
        p = upstream/path
        raw = p.read_bytes()
        sources.append({"upstream": Path(path).as_posix(), "sha256": hashlib.sha256(raw).hexdigest()})
        return raw

    def save(name, data, metadata):
        path = meshdir/name
        with path.open("wb") as stream:
            data.write(stream)
        reread = read_nif(path.read_bytes())
        verts = geometry(reread)
        for block in reread.get_global_iterator():
            if isinstance(block, N.BSShaderTextureSet):
                textures.update(v.decode("cp1252").replace("\\", "/") for v in block.textures if v)
        bodies = [b for b in reread.get_global_iterator() if isinstance(b, N.bhkRigidBody)]
        if len(bodies) != 1:
            raise ValueError(f"{name}: expected one native body, got {len(bodies)}")
        body = bodies[0]
        inertia = np.array([[getattr(body.inertia, f"m_{r+1}{c+1}")
                             for c in range(3)] for r in range(3)])
        if body.mass > 0 and (not np.isfinite(inertia).all() or np.linalg.eigvalsh(inertia).min() <= 0):
            raise ValueError(f"{name}: invalid serialized dynamic inertia")
        assets[name] = dict(metadata, model="FilthyCasualPool\\Equipment\\"+name,
                           bounds=[verts.min(0).tolist(), verts.max(0).tolist()],
                           body_type=type(body).__name__, shape=type(body.shape).__name__,
                           mass=float(body.mass), motion=int(body.motion_system),
                           quality=int(body.quality_type), layer=int(body.havok_col_filter.layer),
                           sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        return assets[name]

    # Preserve the exact upstream cue visual/root coordinate system used by runtime.
    cue = read_nif(dependency("meshes/Minigames/Pool/PracticeCue.nif"))
    verts = geometry(cue)
    rings = []
    for xx in np.unique(np.round(verts[:, 0], 2)):
        part = verts[np.abs(verts[:, 0]-xx) < .006]
        if len(part) >= 10:
            rings.append((part[:, 0].mean(), (part[:, 2].min()+part[:, 2].max())/2))
    slope, intercept = np.polyfit(np.array(rings)[:, 0], np.array(rings)[:, 1], 1)
    axis = np.array([1., 0., slope]); axis /= np.linalg.norm(axis)
    tip = np.array([0., 0., intercept])
    along = (verts-tip) @ axis
    tail = tip+axis*along.min()
    radial = verts-tip-along[:, None]*axis
    radius = float(np.linalg.norm(radial, axis=1).max())
    first, second = (tail+axis*radius)/HAVOK_SCALE, (tip-axis*radius)/HAVOK_SCALE
    capsule = N.bhkCapsuleShape()
    capsule.material.material = 9  # HAV_MAT_WOOD; overridden below from owned cue.
    vanilla_cue = read_nif(original("meshes\\weapons\\2handmelee\\poolcue.nif"))
    cue_body = next(b for b in vanilla_cue.get_global_iterator() if isinstance(b, N.bhkRigidBody))
    capsule.material.material = cue_body.shape.material.material
    capsule.radius = capsule.radius_1 = capsule.radius_2 = radius/HAVOK_SCALE
    vector(capsule.first_point, first); vector(capsule.second_point, second)
    length = float(np.linalg.norm(second-first)); r = radius/HAVOK_SCALE; mass = .04
    transverse, longitudinal = mass*(length*length/12+r*r/4), mass*r*r/2
    tensor = transverse*np.eye(3)+(longitudinal-transverse)*np.outer(axis, axis)
    add_body(cue, donor_raw, capsule, mass, (tip+tail)/(2*HAVOK_SCALE), tensor)
    save("Cue.nif", cue, {"physics": "dynamic capsule", "tip_root": tip.tolist(),
                         "tail_root": tail.tolist(), "axis_root": axis.tolist(),
                         "length": float(-along.min()), "capsule_radius": radius,
                         "source_to_axis": np.vstack([axis, [0, 1, 0], np.cross(axis, [0, 1, 0])]).tolist(),
                         "visual_geometry_unchanged": True})

    for i in range(16):
        ball = read_nif(dependency(f"meshes/Minigames/Pool/Ball{i:02}.nif"))
        v = geometry(ball)
        radius = float(np.linalg.norm(v, axis=1).max())
        if np.linalg.norm((v.min(0)+v.max(0))/2) > .1 or not 2.5 < radius < 2.8:
            raise ValueError(f"Unexpected upstream ball origin/radius: {i}")
        shape = N.bhkSphereShape()
        donor = read_nif(donor_raw)
        old = next(b for b in donor.get_global_iterator() if isinstance(b, N.bhkRigidBody))
        shape.material.material = old.shape.material.material
        shape.radius = radius/HAVOK_SCALE
        mass = .02
        add_body(ball, donor_raw, shape, mass, np.zeros(3),
                 np.eye(3)*(.4*mass*shape.radius**2), sphere=True)
        save(f"Ball{i:02}.nif", ball, {"physics": "dynamic sphere", "radius": radius, "ball_index": i})

    rack_raw = original("meshes\\clutter\\billiards\\triangle.nif")
    rack = read_nif(rack_raw)
    body = next(b for b in rack.get_global_iterator() if isinstance(b, N.bhkRigidBody))
    if not isinstance(body.shape, N.bhkListShape) or len(body.shape.sub_shapes) != 3:
        raise ValueError("Owned rack must retain three separate open-ring collision pieces")
    # Explicitly reject an accidentally solid central hull.
    for shape in body.shape.sub_shapes:
        if all(normal.w <= 0 for normal in shape.normals):
            raise ValueError("Rack center unexpectedly lies inside a convex collision piece")
    rack_bake=bake_static_render_translation(rack)
    save("Rack.nif", rack, {"physics": "original dynamic three-piece open rack",
                           "render_origin_bake":rack_bake})

    import pool_chalk
    chalk, half_game = pool_chalk.create(sys.modules[__name__], donor_raw, mod)
    center = np.zeros(3)
    half = half_game/HAVOK_SCALE
    shape = N.bhkBoxShape(); shape.material.material = 0
    shape.radius = .015; shape.minimum_size = float(half.min())
    vector(shape.dimensions, half)
    mass = .01
    tensor = np.diag([mass*(half[1]**2+half[2]**2)/3,
                      mass*(half[0]**2+half[2]**2)/3,
                      mass*(half[0]**2+half[1]**2)/3])
    add_body(chalk, donor_raw, shape, mass, np.zeros(3), tensor)
    save("Chalk.nif", chalk, {"physics": "dynamic box", "source_center_removed": center.tolist()})

    save("Case.nif", read_nif(original("meshes\\clutter\\junk\\toolbox01.nif")),
         {"physics": "original native container collision and animation"})
    save("ReturnTray.nif", read_nif(original("meshes\\clutter\\hospital\\surgicaltray02.nif")),
         {"physics": "original fixed supported tray"})
    import cue_storage
    wall_data, wall_metadata = cue_storage.create(sys.modules[__name__],
        original("meshes\\furniture\\table02.nif"), rack_raw)
    save("WallCueRack.nif", wall_data, wall_metadata)
    import scoreboard_assets as score
    board_data,board_meta=score.board(sys.modules[__name__],
        original("meshes\\furniture\\table02.nif"),rack_raw,mod)
    save("Chalkboard.nif",board_data,board_meta)
    save("BoardEraser.nif",score.tool(sys.modules[__name__],donor_raw,mod,True),{"physics":"native dynamic eraser"})
    save("BoardChalk.nif",score.tool(sys.modules[__name__],donor_raw,mod,False),{"physics":"native dynamic chalk"})


    # Only upstream custom textures need copying. Vanilla paths resolve in game BSAs.
    copied_textures = []
    for name in sorted(textures):
        path = upstream/name
        if path.is_file():
            raw = dependency(name)
            dest = mod/name; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(raw)
            copied_textures.append(name)

    master = master_records(game_data/"FalloutNV.esm", {TABLE, 0x4346, 0x2C5F6, 0x2B41F, 0x4525D, 0x107D1A, 0x15832})
    if master[0x4346][0] != b"WEAP" or master[0x4525D][0] != b"CONT":
        raise ValueError("Unexpected vanilla equipment base types")
    table_pose = struct.unpack("<6f", master[TABLE][1][b"DATA"])
    table_position, table_angles = np.array(table_pose[:3]), np.array(table_pose[3:])
    yaw = float(table_angles[2])
    placements = []

    def place(form, base, kind, local, rotation=(0., 0., 0.)):
        lx, ly, lz = local
        world = table_position+np.array([lx*math.cos(yaw)+ly*math.sin(yaw),
                                        -lx*math.sin(yaw)+ly*math.cos(yaw), lz])
        placements.append({"id": form, "base": base, "kind": kind, "local": list(local),
                           "rotation_degrees": list(rotation), "world": world.tolist(),
                           "world_rotation_degrees": [rotation[0], rotation[1], math.degrees(yaw)+rotation[2]]})

    # Existing saloon Table02: original flat Havok top, not sloped pool rail.
    # Its back strip is clear of the original pitcher/glasses; no furniture added.
    support_record = master[0x107D1A][1]
    support_pose = struct.unpack("<6f", support_record[b"DATA"])
    support_scale = struct.unpack("<f", support_record[b"XSCL"])[0]
    if max(abs(a) for a in support_pose[3:]) > .0001:
        raise ValueError("Expected unrotated original saloon cue-support table")
    if struct.unpack("<I", support_record[b"NAME"])[0] != 0x15832:
        raise ValueError("Original saloon support table identity changed")
    support = read_nif(original("meshes\\furniture\\table02.nif"))
    support_body = next(b for b in support.get_global_iterator() if isinstance(b, N.bhkRigidBody))
    if not isinstance(support_body.shape, N.bhkMoppBvTreeShape):
        raise ValueError("Expected original Table02 native collision")
    collision_vertices = np.array([[v.x, v.y, v.z] for v in support_body.shape.shape.data.vertices])*HAVOK_SCALE
    support_top = float(collision_vertices[:, 2].max())*support_scale
    cue_asset = assets["Cue.nif"]
    cue_support = dict(wall_metadata, reference=PREFIX+0x916, base=PREFIX+0x806,
                       model="meshes/FilthyCasualPool/Equipment/WallCueRack.nif",
                       pickup_policy="Native MISC cue ownership; room-facing open slots; no attachment")
    cue_support["cue_poses"] = cue_storage.cue_poses(cue_asset)
    cue_support["static_validation"] = cue_storage.validate(wall_metadata,cue_support["cue_poses"])
    cue_support["room_clearance"] = {"wall_plane_x":496.,"rack_back_x":496.,
        "jukebox_y_min":-55.05,"rack_y_max":-79.,"round_table_y_max":-162.77,"rack_y_min":-121.,
        "window_y_min":-358.19,"window_y_max":-247.84,"rack_z_max":3571.,
        "painting_conservative_z_min":3575.38,"floor_z":3456.,
        "evidence":"Owned saloon reference transforms and local BSA meshes; runtime visual acceptance still required"}
    for i, pose in enumerate(cue_support["cue_poses"]):
        delta = np.array(pose["world_root"])-table_position
        local = [delta[0]*math.cos(yaw)-delta[1]*math.sin(yaw),
                 delta[0]*math.sin(yaw)+delta[1]*math.cos(yaw), delta[2]]
        angles=pose["world_rotation_degrees"]
        place(0x900+i, 0x800, "cue", local, (angles[0],angles[1],angles[2]-math.degrees(yaw)))
        placements[-1]["migrate_from_world"]=[407.50818619760764,-514.-3*i,3524.0634146209727]
        placements[-1]["migration_tolerance"] = 6.
        placements[-1]["migration_policy"] = "Only unheld cues still within old untouched default; preserve moved or held refs"
    delta=cue_storage.WORLD-table_position
    local=[delta[0]*math.cos(yaw)-delta[1]*math.sin(yaw),
           delta[0]*math.sin(yaw)+delta[1]*math.cos(yaw),delta[2]]
    place(0x916,0x806,"cue_storage",local,(0.,0.,-math.degrees(yaw)))
    for ref,base,kind,position,angle in [
        (0x917,0x807,"wall_chalkboard",score.WORLD,180.),
        (0x918,0x808,"board_eraser",score.WORLD+[7.,33.,score.TOOL_Z],90.),
        (0x919,0x809,"board_chalk",score.WORLD+[6.2,45.,score.TOOL_Z],0.)]:
        sx,sy,sz=position-table_position
        place(ref,base,kind,[sx*math.cos(yaw)-sy*math.sin(yaw),sx*math.sin(yaw)+sy*math.cos(yaw),sz],(0.,0.,angle-math.degrees(yaw)))
    # Rack stays off the playing cloth. The existing table's right-front area
    # is clear: original pitcher ends worldX360.233, glass00107C98 ends330.927.
    # Do not use proposedX335/Y-465: the rack's left edge intersects that glass.
    rack_body = next(b for b in rack.get_global_iterator() if isinstance(b, N.bhkRigidBody))
    rack_collision = np.concatenate([np.array([[v.x,v.y,v.z] for v in shape.vertices])
                                     for shape in rack_body.shape.sub_shapes])*HAVOK_SCALE
    rack_world = np.array(support_pose[:3])+[26.,18.,support_top-float(rack_collision[:,2].min())+.03]
    rack_world_bounds = [rack_collision.min(0)+rack_world, rack_collision.max(0)+rack_world]
    support_world_bounds = [collision_vertices.min(0)*support_scale+support_pose[:3],
                            collision_vertices.max(0)*support_scale+support_pose[:3]]
    edge_margins = np.r_[rack_world_bounds[0][:2]-support_world_bounds[0][:2],
                         support_world_bounds[1][:2]-rack_world_bounds[1][:2]]
    if edge_margins.min() < 5:
        raise ValueError("Rack does not fit safely on original equipment table")
    rack_support = {"reference":0x107D1A,"world":rack_world.tolist(),
                    "collision_bounds_world":[v.tolist() for v in rack_world_bounds],
                    "table_edge_min_margin":float(edge_margins.min()),
                    "pitcher_ref":0x107C99,"pitcher_max_world_x":360.23298831,
                    "pitcher_x_clearance":float(rack_world_bounds[0][0]-360.23298831),
                    "placement_policy":"Initial default only; never reset an already player-owned reference"}
    delta = rack_world-table_position
    rack_local = [delta[0]*math.cos(yaw)-delta[1]*math.sin(yaw),
                  delta[0]*math.sin(yaw)+delta[1]*math.cos(yaw),delta[2]]
    place(0x910, 0x801, "rack", rack_local, (0.,0.,-math.degrees(yaw)))
    def table_local(world):
        dx, dy, dz = np.asarray(world) - table_position
        return [dx*math.cos(yaw)-dy*math.sin(yaw), dx*math.sin(yaw)+dy*math.cos(yaw), dz]

    def old_world(local):
        x,y,z = local
        return (table_position + [x*math.cos(yaw)+y*math.sin(yaw),
                                  -x*math.sin(yaw)+y*math.cos(yaw),z]).tolist()

    shelf = next((lo, hi) for name,lo,hi in score.BOXES if name == "BallShelf")
    shelf_top = score.WORLD[2] + shelf[1][2]
    tray_world = score.WORLD + [16.,8.,shelf[1][2]+.08]
    # At 180 degrees the scoreboard's negative X faces into the room.
    for i in range(3):
        chalk_world = [score.WORLD[0]+9.,score.WORLD[1]-32.+5*i,
                       shelf_top-assets["Chalk.nif"]["bounds"][0][2]+.08]
        place(0x911+i, 0x802, "chalk", table_local(chalk_world))
        placements[-1]["migrate_from_world"] = old_world([-90.+8*i,-63.,32.])
    # Keep the floor around the pool table completely clear (no floor toolbox/case clutter).
    place(0x915, 0x805, "return_tray", table_local(tray_world),
          (0.,0.,90.-math.degrees(yaw)))
    place(0x920, 0x810, "ball", (-55., 0., 27.566667))
    i = 1
    for row in range(5):
        for col in range(row+1):
            place(0x920+i, 0x810+i, "ball", (55.+row*4.75, (col-row/2)*5.5, 27.566667))
            i += 1
    # Four-by-four grid in tray axes, rotated with the tray. Always return
    # to the same physical shelf, even when the match starts on an old save.
    pocket_positions = [table_local(tray_world + [-8.25+5.5*(i//4),9.-6*(i%4),3.60])
                        for i in range(16)]
    tray_lo,tray_hi = np.asarray(assets["ReturnTray.nif"]["bounds"])
    for dx in (tray_lo[1],tray_hi[1]):
        for dy in (-tray_lo[0],-tray_hi[0]):
            x,y,_ = tray_world + [dx,dy,0.] - score.WORLD
            if not (shelf[0][0] <= -x <= shelf[1][0] and shelf[0][1] <= -y <= shelf[1][1]):
                raise ValueError("Return tray overhangs its shelf")
    for placement in placements:
        if placement["kind"] in ("chalk","rack","return_tray"):
            x,y,_ = placement["local"]
            if abs(x)<145 and abs(y)<95:
                raise ValueError("Equipment obstructs the cloth or a rail")

    items = []
    for form, name, file, weight in [(0x800, "Pool Cue", "Cue.nif", 1.),
                                    (0x801, "Pool Triangle", "Rack.nif", 1.),
                                    (0x802, "Cue Chalk", "Chalk.nif", .05),
                                    (0x808, "Felt Chalkboard Eraser", "BoardEraser.nif", .15),
                                    (0x809, "Scoreboard Chalk", "BoardChalk.nif", .05)]:
        asset = assets[file]
        items.append(misc(form, f"FCPoolEquipment{form:X}", name, asset["model"], asset["bounds"], weight))
    for i in range(16):
        asset = assets[f"Ball{i:02}.nif"]
        items.append(misc(0x810+i, f"FCPoolEquipmentBall{i:02}",
                          "Cue Ball" if i == 0 else f"{i} Ball", asset["model"], asset["bounds"], .2))
    case = master[0x4525D][1]
    cb = sub("EDID", z("FCPoolEquipmentCase"))+sub("OBND", case[b"OBND"])
    cb += sub("FULL", z("Pool Equipment Case"))+sub("MODL", z(assets["Case.nif"]["model"]))
    cb += sub("CNTO", struct.pack("<II", PREFIX+0x800, 2))+sub("CNTO", struct.pack("<II", PREFIX+0x802, 4))
    cb += sub("DATA", bytes(5))  # Empty native flags: notably NOT respawning.
    cont = record("CONT", PREFIX+0x804, cb)
    def static_bounds(asset):
        lo=np.floor(asset["bounds"][0]).astype(int);hi=np.ceil(asset["bounds"][1]).astype(int)
        return sub("OBND",struct.pack("<6h",*lo,*hi))
    tray = record("STAT", PREFIX+0x805, sub("EDID", z("FCPoolReturnTray"))
                  +static_bounds(assets["ReturnTray.nif"])+sub("MODL", z(assets["ReturnTray.nif"]["model"])))
    wall = record("STAT", PREFIX+0x806, sub("EDID", z("FCPoolWallCueRack"))
                  +static_bounds(assets["WallCueRack.nif"])+sub("MODL", z(assets["WallCueRack.nif"]["model"])))
    board_record=record("STAT",PREFIX+0x807,sub("EDID",z("FCSaloonScoreboard"))
                  +static_bounds(assets["Chalkboard.nif"])+sub("MODL",z(assets["Chalkboard.nif"]["model"])))
    refs = b"";static_refs=b""
    for index, item in enumerate(placements):
        fixed=item["id"] in (0x915,0x916,0x917,0x918,0x919)
        item["authored_in_target_cell"]=fixed
        item["authored_cell"]=TARGET_CELL if fixed else PREFIX+CELL
        item["reference_flags"]=0x400 if fixed else 0xC00
        # STAT cannot be relocated across cells by MoveTo. Author fixed fixtures
        # directly into the saloon, enabled. Loose MISC/CONT keeps staging policy.
        rb = sub("EDID", z(f"FCPoolEquipmentRef{item['id']:X}"))
        rb += sub("NAME", struct.pack("<I", PREFIX+item["base"]))
        rb += sub("XOWN", struct.pack("<I", PLAYER_BASE))
        if fixed:
            angles=np.radians(item["world_rotation_degrees"])
            rb += sub("DATA",struct.pack("<6f",*item["world"],*angles))
            static_refs+=record("REFR",PREFIX+item["id"],rb,0x400)
        else:
            rb += sub("DATA", struct.pack("<6f", index*160., 0., 100., 0., 0., 0.))
            refs += record("REFR", PREFIX+item["id"], rb, 0xC00)
    cell = record("CELL", PREFIX+CELL,
                  sub("EDID", z("FCPoolEquipmentStaging"))+sub("FULL", z("Pool Equipment Staging"))
                  +sub("DATA", b"\x01")+sub("XOWN", struct.pack("<I", PLAYER_BASE)))
    children = group(PREFIX+CELL, 6, group(PREFIX+CELL, 8, refs))
    staging=group(CELL % 10,2,group((CELL//10)%10,3,cell+children))
    saloon=owned_cell_record(game_data/"FalloutNV.esm",TARGET_CELL)
    sources.append({"master":"FalloutNV.esm","cell":TARGET_CELL,"policy":"Exact owned CELL metadata only; no master child REFR copied",
                    "sha256":hashlib.sha256(saloon).hexdigest()})
    static_children=group(TARGET_CELL,6,group(TARGET_CELL,8,static_refs))
    target=group(TARGET_CELL%10,2,group((TARGET_CELL//10)%10,3,saloon+static_children))
    cells=group(b"CELL",0,target+staging)
    record_count = len(items)+4+2+len(placements)
    header = sub("HEDR", struct.pack("<fII", 1.34, record_count, 0x930))
    header += sub("CNAM", z("Nikami"))+sub("MAST", z("FalloutNV.esm"))+sub("DATA", bytes(8))
    plugin = record("TES4", 0, header)+group(b"MISC", 0, b"".join(items))+group(b"CONT", 0, cont)+group(b"STAT", 0, tray+wall+board_record)+cells
    (mod/ESP).write_bytes(plugin)

    manifest = {"schema": 1, "esp": ESP, "placement_version": 8, "asset_revision": 5,
                "target_cell": TARGET_CELL, "table_ref": TABLE, "staging_cell": CELL,
                "owner_npc": PLAYER_BASE, "reference_flags": 0xC00,
                "initially_disabled": True, "requires_once_only_runtime_placement": True, "staging_policy_scope": "Loose items only; fixed fixtures authored enabled in saloon",
                "fixed_references": [0x915,0x916,0x917,0x918,0x919], "target_cell_metadata_copied_unchanged": True,
                "table_master_position": table_position.tolist(),
                "table_master_rotation_degrees": np.degrees(table_angles).tolist(),
                "local_transform": "X=tx+lx*cos(yaw)+ly*sin(yaw);Y=ty-lx*sin(yaw)+ly*cos(yaw);Z=tz+lz",
                "placements": placements, "pocket_positions": pocket_positions,
                "placement_measurements": {
                    "source_table_mesh": "meshes/clutter/billiards/pooltableruin.nif",
                    "cue_support": cue_support,
                    "rack_support": rack_support,
                    "tray_support": "Ball shelf beneath the saloon scoreboard; all four tray corners supported",
                    "tray_world": tray_world.tolist(),
                    "cues_on_separate_existing_table": False, "cues_on_wall_storage": True,
                    "rack_on_playing_cloth": False},
                "assets": assets, "sources": sources, "copied_upstream_textures": copied_textures,
                "vanilla_texture_dependencies": sorted(textures-set(copied_textures)),
                "plugin_sha256": hashlib.sha256(plugin).hexdigest(),
                "record_count": record_count,
                "validation": "Static import/serialization only; native pickup/drop/collision and scene placement require runtime acceptance.",
                "distribution": "SOURCE IMPORTER ONLY. Generated files contain owned and upstream-derived assets; do not distribute."}
    (output/"equipment-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    (output/"PRIVATE-ASSETS.txt").write_text(manifest["distribution"]+"\n", encoding="utf-8")
    print(json.dumps({"mod": str(mod), "manifest": str(output/"equipment-manifest.json"),
                      "models": len(assets), "placed_references": len(placements),
                      "new_records": record_count, "native_runtime_tested": False}, indent=2))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-data", type=Path,
                        default=Path("D:/SteamLibrary/steamapps/common/Fallout New Vegas/Data"))
    parser.add_argument("--upstream", type=Path, default=ROOT/"work/pool-upstream")
    parser.add_argument("--output", type=Path, default=ROOT/"work/pool-equipment")
    args = parser.parse_args()
    build(args.game_data, args.upstream, args.output)


if __name__ == "__main__":
    main()
